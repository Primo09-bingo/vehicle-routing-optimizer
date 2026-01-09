import requests
import json
from typing import List, Dict, Tuple, Optional

class OSRMClient:
    def __init__(self, base_url: str = "http://localhost:5000") -> None:
        self.base_url = base_url.rstrip("/")

    def is_alive(self) -> bool:
        """Vérifie si le serveur OSRM répond rapidement."""
        try:
            # On teste juste la racine ou une requête simple
            requests.get(self.base_url, timeout=1)
            return True
        except requests.exceptions.ConnectionError:
            return False
        except Exception:
            return False

    def _format_coords(self, locations: List[Dict]) -> str:
        # Format OSRM: lon,lat;lon,lat
        return ";".join([f"{loc['lon']},{loc['lat']}" for loc in locations])

    def table(self, locations: List[Dict]) -> Tuple[Optional[list], str]:
        if not locations or len(locations) < 2:
            return None, "Erreur: Pas assez de points pour une matrice."
        
        coords = self._format_coords(locations)
        # annotations=distance,duration pour être complet si besoin plus tard
        url = f"{self.base_url}/table/v1/driving/{coords}?annotations=distance"
        
        try:
            response = requests.get(url, timeout=30) # Timeout plus long pour grosses matrices
            if response.status_code == 200:
                data = response.json()
                if 'distances' in data:
                    # Conversion explicite en int (mètres) et gestion des nulls
                    matrix = []
                    for row in data['distances']:
                        # Si OSRM ne trouve pas de route, il renvoie None. On met une distance infinie.
                        clean_row = [int(d) if d is not None else 99999999 for d in row]
                        matrix.append(clean_row)
                    return matrix, "OK"
            return None, f"Erreur API OSRM: {response.status_code}"
        except Exception as e:
            return None, f"Exception OSRM: {str(e)}"

    def get_route(self, coords: List[Tuple[float, float]]) -> Tuple[Optional[List[Tuple[float, float]]], float, float]:
        """Récupère la géométrie précise pour le tracé sur la carte."""
        if len(coords) < 2:
            return None, 0, 0
            
        # OSRM attend lon,lat
        lonlat_str = ";".join([f"{lon},{lat}" for lat, lon in coords])
        url = f"{self.base_url}/route/v1/driving/{lonlat_str}?overview=full&geometries=geojson"
        
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                if data.get('routes'):
                    route = data['routes'][0]
                    geometry = route['geometry']['coordinates'] # [lon, lat]
                    # Conversion en [lat, lon] pour Folium
                    route_points = [(p[1], p[0]) for p in geometry]
                    return route_points, route['distance'], route['duration']
            return None, 0, 0
        except Exception:
            return None, 0, 0