import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
from folium.plugins import MarkerCluster
import plotly.express as px
import plotly.graph_objects as go

# Imports locaux
from logic import get_road_network, calculate_distance_matrix, haversine, solve_vrp
from exporters import (
    export_to_csv, export_to_excel, create_gps_instructions, 
    calculate_kpis, export_summary_pdf_html
)
from osrm_client import OSRMClient

st.set_page_config(layout="wide", page_title="Planificateur Logistique Pro")
st.title("🚛 Planificateur Logistique Pro")
st.markdown("### Optimisez vos tournées de livraison en quelques clics")
st.markdown("""
---
**📋 Guide rapide :**
- **Fichier Dépôt** : colonnes requises → `nom`, `lat`, `lon`
- **Fichier Commandes** : colonnes requises → `nom`, `lat`, `lon`, `poids` (optionnel : `heure_debut`, `heure_fin`)
- Formats acceptés : CSV avec séparateur virgule
- Les coordonnées doivent être en décimal (ex: 33.5731, -7.5898)
""")
st.markdown("---")

# --- INITIALISATION SESSION ---
if 'optimization_done' not in st.session_state: st.session_state.optimization_done = False
if 'results_df' not in st.session_state: st.session_state.results_df = None
if 'G_network' not in st.session_state: st.session_state.G_network = None
if 'params' not in st.session_state: st.session_state.params = {}
if 'all_locs' not in st.session_state: st.session_state.all_locs = None # Initialisation importante

# --- UTILITAIRES ---
def time_to_minutes(t):
    if pd.isna(t): return 0
    try:
        if isinstance(t, str):
            h, m = map(int, t.split(':'))
            return h * 60 + m
    except:
        return 0
    return 0

# --- SIDEBAR ---
st.sidebar.title("🚛 Paramètres")

# Check OSRM
osrm_client = OSRMClient()
if osrm_client.is_alive():
    st.sidebar.success("✅ OSRM Connecté")
    st.sidebar.caption("Mode haute performance actif")
else:
    st.sidebar.error("❌ OSRM Déconnecté")
    st.sidebar.info("Docker requis pour la performance.")

# Uploads
uploaded_orders = st.sidebar.file_uploader("Commandes (CSV)", type=["csv"])
uploaded_depot = st.sidebar.file_uploader("Dépôt (CSV)", type=["csv"])

st.sidebar.markdown("---")
num_vehicles = st.sidebar.slider("Nombre de véhicules", 1, 20, 5)
vehicle_capacity = st.sidebar.number_input("Capacité (kg)", 100, 20000, 2000)
cout_km = st.sidebar.number_input("Coût au km (MAD)", 1.0, 20.0, 3.5)
vitesse = st.sidebar.slider("Vitesse Moyenne (km/h)", 20, 90, 40)

# Gestion Données
orders_df = None
depot_df = None
demo_active = False

if uploaded_orders and uploaded_depot:
    orders_df = pd.read_csv(uploaded_orders)
    depot_df = pd.read_csv(uploaded_depot)
    
    # Normalisation des données
    if 'heure_debut' not in orders_df.columns: orders_df['heure_debut'] = "08:00"
    if 'heure_fin' not in orders_df.columns: orders_df['heure_fin'] = "18:00"
    
else:
    demo_active = st.sidebar.checkbox("Charger exemple Démo")
    if demo_active:
        depot_df = pd.DataFrame([{"nom": "Dépôt Central", "lat": 33.5731, "lon": -7.5898}]) # Casa
        orders_df = pd.DataFrame([
            {"nom": "Client A", "lat": 33.5900, "lon": -7.6100, "poids": 500},
            {"nom": "Client B", "lat": 33.5600, "lon": -7.6300, "poids": 300},
            {"nom": "Client C", "lat": 33.5500, "lon": -7.5500, "poids": 700},
        ])
        orders_df['heure_debut'] = "08:00"
        orders_df['heure_fin'] = "18:00"

    else:
        st.info("👋 Chargez vos fichiers CSV ou cochez Charger exemple Démo dans les paramètres.")

# --- MAIN LOGIC ---
if orders_df is not None and depot_df is not None:
    st.title("Optimisation de Tournées")
    
    if st.button("🚀 Lancer le Calcul", type="primary"):
        with st.spinner("Calcul des itinéraires en cours..."):
            
            # Préparation
            depot_df['poids'] = 0
            # On crée all_locs ici
            all_locs = pd.concat([depot_df, orders_df]).reset_index(drop=True)
            locations = all_locs[['lat', 'lon', 'nom']].to_dict('records')
            
            # 1. Matrice
            matrix, method, client = calculate_distance_matrix(locations, st.session_state.G_network)
            
            # Gestion cas "NeedMap"
            if method == "NeedMap" and not demo_active:
                st.warning("⚠️ OSRM indisponible. Téléchargement carte OSM nécessaire...")
                center_lat = all_locs['lat'].mean()
                center_lon = all_locs['lon'].mean()
                st.session_state.G_network = get_road_network(center_lat, center_lon, dist=10000)
                # Retry
                matrix, method, _ = calculate_distance_matrix(locations, st.session_state.G_network)

            if demo_active and not matrix:
                matrix = [
                    [round(1.4 * haversine(a["lon"], a["lat"], b["lon"], b["lat"])) for b in locations]
                    for a in locations
                ]
                method = "Haversine (distances estimées)"
                st.info("Démo Casablanca : distances estimées à vol d’oiseau × 1,4.")

            if matrix:
                # 2. VRP
                demands = all_locs['poids'].fillna(0).tolist()
                
                # Gestion temps
                time_windows = [[0, 24*60]] * len(depot_df)
                for _, row in orders_df.iterrows():
                    d = time_to_minutes(row.get('heure_debut', '08:00'))
                    f = time_to_minutes(row.get('heure_fin', '18:00'))
                    time_windows.append([d, f])

                solution, routing, manager = solve_vrp(
                    matrix, num_vehicles, list(range(len(depot_df))), 
                    [0]*num_vehicles, [0]*num_vehicles,
                    20, demands, [vehicle_capacity]*num_vehicles,
                    "Distance", vitesse, cout_km, time_windows
                )

                if solution:
                    # Extraction Résultats
                    results = []
                    
                    for v_id in range(num_vehicles):
                        index = routing.Start(v_id)
                        route_name = []
                        route_load = 0
                        route_cost = 0
                        route_coords = []
                        
                        while not routing.IsEnd(index):
                            node = manager.IndexToNode(index)
                            loc = locations[node]
                            route_name.append(loc['nom'])
                            route_load += demands[node]
                            route_coords.append((loc['lat'], loc['lon']))
                            
                            prev_index = index
                            index = solution.Value(routing.NextVar(index))
                            route_cost += routing.GetArcCostForVehicle(prev_index, index, v_id)
                        
                        # Dernier point (retour dépôt)
                        node = manager.IndexToNode(index)
                        loc = locations[node]
                        route_name.append(loc['nom'])
                        route_coords.append((loc['lat'], loc['lon']))
                        
                        if len(route_name) > 2: # Si le véhicule a bougé
                            dist_km = route_cost / 1000
                            results.append({
                                "Véhicule": v_id + 1,
                                "Distance (km)": round(dist_km, 2),
                                "Coût": round(dist_km * cout_km, 2),
                                "Charge": route_load,
                                "Arrêts": len(route_name) - 2,
                                "Chemin": " -> ".join(route_name),
                                "Coords": route_coords
                            })

                    # Sauvegarde dans la Session State
                    st.session_state.results_df = pd.DataFrame(results)
                    st.session_state.params = {'vehicle_capacity': vehicle_capacity}
                    st.session_state.all_locs = all_locs  # <--- ON SAUVEGARDE ICI
                    st.session_state.optimization_done = True
                    st.success(f"✅ Optimisation terminée via {method} !")
                else:
                    st.error("❌ Aucune solution trouvée. Vérifiez Capacités ou Fenêtres horaires.")
            else:
                st.error("❌ Échec calcul matrice distances.")

    # --- AFFICHAGE RÉSULTATS ---
    if st.session_state.optimization_done and st.session_state.results_df is not None:
        
        # RÉCUPÉRATION DEPUIS LA MÉMOIRE (La correction est ici)
        df = st.session_state.results_df
        all_locs = st.session_state.all_locs 
        
        kpis = calculate_kpis(df, st.session_state.params)

        # 1. KPIs dans un conteneur
        with st.container():
            st.subheader("📊 Indicateurs Clés")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Km", kpis.get('total_distance', 0))
            c2.metric("Coût Total", f"{kpis.get('total_cost', 0)} MAD")
            c3.metric("Taux Remplissage", f"{kpis.get('capacity_utilization', 0)}%")
            c4.metric("Arrêts Livrés", kpis.get('total_stops', 0))
            st.markdown("---")
        
        # 2. Onglets Analyse
        tab_map, tab_charts, tab_data, tab_export = st.tabs(["🗺️ Carte", "📊 Graphiques", "📋 Données", "💾 Exports"])
        
        with tab_map:
            if all_locs is not None:
                # Carte Folium
                center = [all_locs['lat'].mean(), all_locs['lon'].mean()]
                m = folium.Map(
                    location=center, 
                    zoom_start=11,
                    tiles='CartoDB positron',  # Fond de carte clair et propre
                    attr='CartoDB'
                )
                    # Légende
                legend_html = '''
                <div style="position: fixed; bottom: 50px; left: 50px; width: 220px; 
                    background-color: white; border:2px solid grey; z-index:9999; font-size:14px;
                    padding: 10px; border-radius: 5px;">
                    <p style="margin:0; font-weight:bold;">🗺️ Légende</p>
                    <p style="margin:5px 0;"><i class="fa fa-home" style="color:black"></i> Dépôt</p>
                    <p style="margin:5px 0;"><i class="fa fa-box" style="color:blue"></i> Clients</p>
                    <hr style="margin:8px 0;">
                    <p style="margin:5px 0;"><span style="background:red; padding:3px 8px; color:white;">━━</span> Véhicule 1</p>
                    <p style="margin:5px 0;"><span style="background:blue; padding:3px 8px; color:white;">━━</span> Véhicule 2</p>
                    <p style="margin:5px 0;"><span style="background:green; padding:3px 8px; color:white;">━━</span> Véhicule 3</p>
                    <p style="margin:5px 0; font-size:12px; color:gray;">+ autres véhicules...</p>
                </div>
                '''
                m.get_root().html.add_child(folium.Element(legend_html))
                
                colors = ['red', 'blue', 'green', 'purple', 'orange', 'darkred', 'cadetblue']
                
                from folium.plugins import MarkerCluster

                # Clustering pour les clients
                marker_cluster = MarkerCluster(name="Clients").add_to(m)

                # Marqueurs
                for _, row in all_locs.iterrows():
                    is_depot = row['poids'] == 0
                    icon = folium.Icon(color='black' if is_depot else 'blue', 
                                        icon='home' if is_depot else 'box', prefix='fa')
    
                    if is_depot:
                        # Dépôt: toujours visible (pas de cluster)
                        folium.Marker([row['lat'], row['lon']], popup=row['nom'], icon=icon).add_to(m)
                    else:
                        # Clients: dans le cluster
                        folium.Marker([row['lat'], row['lon']], popup=row['nom'], icon=icon).add_to(marker_cluster)
                
                # Tracés
                for _, row in df.iterrows():
                    color = colors[int(row['Véhicule']) % len(colors)]
                    coords = row['Coords']
                    
                    # Si OSRM dispo, on demande le tracé exact
                    real_path = coords
                    if osrm_client.is_alive():
                       osrm_geo, _, _ = osrm_client.get_route(coords)
                       if osrm_geo: real_path = osrm_geo
                    
                    folium.PolyLine(real_path, color=color, weight=4, opacity=0.8, tooltip=f"Véhicule {row['Véhicule']}").add_to(m)
                    
                st_folium(m, width=1200, height=600)
            else:
                st.warning("Données de localisation manquantes pour la carte.")

        with tab_charts:
            c_chart1, c_chart2 = st.columns(2)
            with c_chart1:
                # Trier par charge décroissante
                df_sorted = df.sort_values('Charge', ascending=False)
        
                # Calculer le % d'utilisation par véhicule
                df_sorted['Utilisation %'] = (df_sorted['Charge'] / vehicle_capacity * 100).round(1)
        
                # Graphique avec palette bleue
                fig1 = px.bar(
                    df_sorted, 
                    x='Véhicule', 
                    y='Charge', 
                    title="Charge par Véhicule (triée)",
                    color='Charge',
                    color_continuous_scale='Blues',  # Palette cohérente
                    text='Utilisation %'  # Afficher le % sur les barres
                )
        
                # Ligne capacité max
                fig1.add_hline(
                    y=vehicle_capacity, 
                    line_dash="dash", 
                    line_color="red",
                    annotation_text=f"Capacité Max ({vehicle_capacity} kg)",
                    annotation_position="right"
                )
        
                # Format du texte sur les barres
                fig1.update_traces(texttemplate='%{text}%', textposition='outside')
                fig1.update_layout(showlegend=False)
        
                st.plotly_chart(fig1, use_container_width=True)
        
            with c_chart2:
                # Pie chart avec palette bleue
                fig2 = px.pie(
                    df, 
                    values='Distance (km)', 
                    names='Véhicule', 
                    title="Répartition des Km",
                    color_discrete_sequence=px.colors.sequential.Blues_r  # Palette cohérente
                )
                fig2.update_traces(textposition='inside', textinfo='percent+label')
                st.plotly_chart(fig2, use_container_width=True)

        with tab_data:
            st.dataframe(df.drop(columns=['Coords']), use_container_width=True)

        with tab_export:
            st.write("### Téléchargements")
            c_ex1, c_ex2, c_ex3, c_ex4 = st.columns(4)
            
            with c_ex1:
                st.download_button("Excel Complet", 
                                 export_to_excel(df, all_locs, orders_df, depot_df, st.session_state.params), 
                                 "planning.xlsx")
            with c_ex2:
                st.download_button("Instructions GPS", 
                                 create_gps_instructions(df, all_locs), 
                                 "route_gps.txt")
            with c_ex3:
                st.download_button("Rapport HTML", 
                                 export_summary_pdf_html(df, kpis, st.session_state.params), 
                                 "rapport.html", mime="text/html")