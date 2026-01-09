"""
Module d'export complet
Doit être nommé: exporters.py
"""
import pandas as pd
from datetime import datetime
from io import BytesIO

def export_to_csv(results_df):
    """Export simple CSV"""
    return results_df.to_csv(index=False).encode('utf-8')

def export_to_excel(results_df, all_locations, orders_df, depot_df, params):
    """Export Excel multi-feuilles Riche"""
    output = BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # 1. Synthèse
        results_df.to_excel(writer, sheet_name='Synthèse Tournées', index=False)
        
        # 2. Détail par arrêt
        detail_rows = []
        for _, row in results_df.iterrows():
            if row['Chemin']:
                stops = row['Chemin'].split(' -> ')
                for i, stop in enumerate(stops, 1):
                    detail_rows.append({
                        'Véhicule': row['Véhicule'],
                        'Ordre': i,
                        'Arrêt': stop,
                        'Estimation Dist.': f"~{round(row['Distance (km)']/max(len(stops)-1,1)*i, 2)} km"
                    })
        if detail_rows:
            pd.DataFrame(detail_rows).to_excel(writer, sheet_name='Détail Séquence', index=False)
        
        # 3. Commandes Brutes
        if orders_df is not None:
            orders_df.to_excel(writer, sheet_name='Données Commandes', index=False)
            
        # 4. Paramètres utilisés
        p_df = pd.DataFrame(list(params.items()), columns=['Paramètre', 'Valeur'])
        p_df.to_excel(writer, sheet_name='Paramètres Optim', index=False)
    
    output.seek(0)
    return output.getvalue()

def create_gps_instructions(results_df, all_locations):
    """Génère un fichier texte avec liens Google Maps"""
    lines = []
    lines.append(f"PLAN DE TRANSPORT - {datetime.now().strftime('%d/%m/%Y')}")
    lines.append("="*50)
    
    for _, row in results_df.iterrows():
        lines.append(f"\n🚛 VÉHICULE {row['Véhicule']}")
        lines.append(f"Charge: {row['Charge']} kg | Distance: {row['Distance (km)']} km")
        lines.append("-" * 30)
        
        stops = row['Chemin'].split(' -> ')
        for i, stop_name in enumerate(stops, 1):
            # Recherche des coordonnées pour le lien
            loc = all_locations[all_locations['nom'] == stop_name]
            if not loc.empty:
                lat = loc.iloc[0]['lat']
                lon = loc.iloc[0]['lon']
                gmaps_link = f"https://www.google.com/maps/dir/?api=1&destination={lat},{lon}"
                lines.append(f"  {i}. {stop_name}")
                lines.append(f"     🔗 {gmaps_link}")
            else:
                lines.append(f"  {i}. {stop_name}")
        lines.append("\n")
        
    return "\n".join(lines)

def calculate_kpis(results_df, params):
    """Calcul des indicateurs de performance pour le Dashboard"""
    if results_df.empty: return {}
    
    total_dist = results_df['Distance (km)'].sum()
    total_load = results_df['Charge'].sum()
    cap = params.get('vehicle_capacity', 1)
    
    return {
        'num_vehicles': len(results_df),
        'total_distance': round(total_dist, 2),
        'total_cost': round(results_df['Coût'].sum(), 2),
        'total_stops': results_df['Arrêts'].sum(),
        'avg_load': round(total_load / len(results_df), 1),
        'capacity_utilization': round((total_load / (len(results_df) * cap)) * 100, 1),
        'cost_per_stop': round(results_df['Coût'].sum() / max(results_df['Arrêts'].sum(), 1), 2)
    }

def export_summary_pdf_html(results_df, kpis, params):
    """Génère un rapport HTML simple"""
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: sans-serif; padding: 20px; }}
            h1 {{ color: #2E86C1; }}
            .kpi {{ background: #eee; padding: 10px; margin: 5px; display: inline-block; border-radius: 5px; }}
            table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            th {{ background-color: #2E86C1; color: white; }}
        </style>
    </head>
    <body>
        <h1>Rapport d'Optimisation</h1>
        <p>Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}</p>
        
        <div>
            <div class="kpi"><strong>Véhicules:</strong> {kpis.get('num_vehicles')}</div>
            <div class="kpi"><strong>Coût Total:</strong> {kpis.get('total_cost')} MAD</div>
            <div class="kpi"><strong>Distance Totale:</strong> {kpis.get('total_distance')} km</div>
            <div class="kpi"><strong>Remplissage:</strong> {kpis.get('capacity_utilization')}%</div>
        </div>
        
        <h2>Détail des Tournées</h2>
        {results_df.to_html(index=False)}
    </body>
    </html>
    """
    return html