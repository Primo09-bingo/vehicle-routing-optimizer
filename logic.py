import networkx as nx
from ortools.constraint_solver import routing_enums_pb2
from ortools.constraint_solver import pywrapcp
import random
from math import radians, cos, sin, asin, sqrt

# Import conditionnel d'OSMnx pour ne pas ralentir l'app si on utilise OSRM
ox = None 

# Import du client OSRM
try:
    from osrm_client import OSRMClient
except ImportError:
    OSRMClient = None

def haversine(lon1, lat1, lon2, lat2):
    """Distance à vol d'oiseau (fallback ultime)"""
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    return c * 6371 * 1000  # En mètres

def get_road_network(center_lat, center_lon, dist=5000):
    """Charge le graphe OSM seulement si nécessaire."""
    global ox
    if ox is None:
        import osmnx as ox
        ox.settings.timeout = 180
        ox.settings.use_cache = True
    
    try:
        print(f"🌍 Téléchargement OSM (Backup)...")
        G = ox.graph_from_point((center_lat, center_lon), dist=dist, network_type="drive")
        G = ox.add_edge_speeds(G)
        G = ox.add_edge_travel_times(G)
        return G
    except Exception as e:
        return str(e)

def calculate_distance_matrix(locations, G=None):
    """
    Logique prioritaire : 
    1. OSRM (Rapide & Précis)
    2. NetworkX (Lent & Backup)
    3. Haversine (Secours ultime)
    """
    client_instance = None
    
    # --- 1. Tentative OSRM ---
    if OSRMClient:
        client = OSRMClient()
        if client.is_alive():
            matrix, status = client.table(locations)
            if matrix:
                # Nettoyage diagonale (juste au cas où)
                for i in range(len(matrix)):
                    matrix[i][i] = 0
                return matrix, "OSRM", client
        else:
            print("⚠️ OSRM non détecté. Passage au mode secours.")

    # --- 2. Tentative NetworkX ---
    if G is not None and not isinstance(G, str):
        global ox
        if ox is None: import osmnx as ox
        
        print("utilisation de NetworkX...")
        try:
            nodes = [ox.nearest_nodes(G, X=loc['lon'], Y=loc['lat']) for loc in locations]
            size = len(nodes)
            matrix = [[0] * size for _ in range(size)]
            
            for i in range(size):
                for j in range(size):
                    if i != j:
                        try:
                            # Utilisation du temps ou de la longueur
                            length = nx.shortest_path_length(G, nodes[i], nodes[j], weight='length')
                            matrix[i][j] = int(length)
                        except nx.NetworkXNoPath:
                            # Fallback Haversine local
                            dist_vol = haversine(locations[i]['lon'], locations[i]['lat'],
                                               locations[j]['lon'], locations[j]['lat'])
                            matrix[i][j] = int(dist_vol * 1.4) # Facteur de détour
            return matrix, "NetworkX", None
        except Exception as e:
            return None, f"Erreur NX: {e}", None

    # --- 3. Échec ---
    return None, "NeedMap", None

def solve_vrp(distance_matrix, num_vehicles, depot_indices, vehicle_starts, vehicle_ends,
              max_locations_per_vehicle, demands, vehicle_capacities,
              optimization_objective, vitesse_moyenne, cout_km, time_windows):
    
    # Sécurité: conversion en int
    vehicle_capacities = [int(c) for c in vehicle_capacities] if vehicle_capacities else []
    demands = [int(d) for d in demands] if demands else []

    try:
        manager = pywrapcp.RoutingIndexManager(
            len(distance_matrix), num_vehicles, vehicle_starts, vehicle_ends
        )
        routing = pywrapcp.RoutingModel(manager)

        def distance_callback(from_index, to_index):
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return distance_matrix[from_node][to_node]

        transit_callback_index = routing.RegisterTransitCallback(distance_callback)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

        # Contrainte Capacité
        if demands and vehicle_capacities:
            def demand_callback(from_index):
                from_node = manager.IndexToNode(from_index)
                return demands[from_node]
            
            demand_callback_index = routing.RegisterUnaryTransitCallback(demand_callback)
            routing.AddDimensionWithVehicleCapacity(
                demand_callback_index, 0, vehicle_capacities, True, 'Capacity'
            )

        # Contrainte Max Arrêts (Optionnelle)
        if max_locations_per_vehicle:
            def count_callback(from_index):
                from_node = manager.IndexToNode(from_index)
                return 0 if from_node in depot_indices else 1
            
            count_callback_index = routing.RegisterUnaryTransitCallback(count_callback)
            routing.AddDimension(
                count_callback_index, 0, max_locations_per_vehicle, True, "StopCount"
            )

        # Contrainte Fenêtres Horaires (Avancé)
        if time_windows:
            def time_callback(from_index, to_index):
                from_node = manager.IndexToNode(from_index)
                to_node = manager.IndexToNode(to_index)
                dist = distance_matrix[from_node][to_node]
                # Conversion Distance -> Temps (minutes)
                travel_time = int((dist / 1000) / vitesse_moyenne * 60)
                service_time = 15 # Temps fixe de déchargement
                return travel_time + service_time

            time_callback_index = routing.RegisterTransitCallback(time_callback)
            routing.AddDimension(
                time_callback_index, 
                10000, # Slack (marge d'attente autorisée très large pour éviter échecs)
                10000, # Horizon (durée max tournée)
                False, 
                'Time'
            )
            time_dimension = routing.GetDimensionOrDie('Time')
            
            # Application des fenêtres
            for location_idx, time_window in enumerate(time_windows):
                if location_idx < len(time_windows): # Sécurité index
                    index = manager.NodeToIndex(location_idx)
                    # On s'assure que les fenêtres sont valides
                    start = int(time_window[0])
                    end = int(time_window[1])
                    if end > start: 
                        time_dimension.CumulVar(index).SetRange(start, end)

        # Paramètres de recherche
        search_parameters = pywrapcp.DefaultRoutingSearchParameters()
        search_parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        search_parameters.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        search_parameters.time_limit.seconds = 5 # Rapide pour l'UI

        solution = routing.SolveWithParameters(search_parameters)
        return solution, routing, manager
    except Exception as e:
        return None, None, str(e)