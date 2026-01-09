# 🚛 Planificateur Logistique Pro

Application web professionnelle d'optimisation de tournées de livraison basée sur Streamlit et OR-Tools. Calculez automatiquement les itinéraires les plus efficaces pour votre flotte en quelques clics.


---

## 📋 Table des Matières

- [Fonctionnalités](#-fonctionnalités)
- [Démo Visuelle](#-démo-visuelle)
- [Prérequis](#-prérequis)
- [Installation](#-installation)
- [Utilisation](#-utilisation)
- [Configuration OSRM](#-configuration-osrm-optionnel)
- [Format des Fichiers](#-format-des-fichiers-dentrée)
- [Architecture](#-architecture)
- [Dépannage](#-dépannage)
- [Contribuer](#-contribuer)

---

## ✨ Fonctionnalités

### 🎯 Optimisation Avancée
- **Algorithme OR-Tools** : Résolution du problème VRP (Vehicle Routing Problem)
- **3 modes de calcul** : OSRM (rapide), NetworkX (backup), Haversine (secours)
- **Contraintes multiples** : capacités véhicules, fenêtres horaires, nombre d'arrêts

### 📊 Analyse Complète
- **KPIs en temps réel** : distance totale, coûts, taux de remplissage
- **Visualisation cartographique** : carte interactive avec clustering des points
- **Graphiques analytiques** : répartition des charges, distances par véhicule

### 💾 Exports Professionnels
- **Excel multi-feuilles** : synthèse, séquences détaillées, paramètres
- **Instructions GPS** : liens Google Maps pour chaque arrêt
- **Rapport HTML** : document de synthèse imprimable

### 🔧 Interface Intuitive
- **Mode démo intégré** : testez sans fichiers
- **Validation en temps réel** : détection des erreurs de format
- **Responsive design** : compatible desktop/tablette

---

## 🎬 Démo Visuelle

### Interface Principale
```
┌─────────────────────────────────────────────┐
│  🚛 Planificateur Logistique Pro           │
├─────────────────────────────────────────────┤
│  📊 Indicateurs Clés                        │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐      │
│  │250 km│ │875 MAD│ │ 78% │ │ 12  │      │
│  └──────┘ └──────┘ └──────┘ └──────┘      │
├─────────────────────────────────────────────┤
│  🗺️ Carte | 📊 Graphiques | 📋 Données    │
└─────────────────────────────────────────────┘
```

---

## 🔧 Prérequis

### Logiciels Requis
- **Python** : 3.10 ou supérieur
- **pip** : gestionnaire de paquets Python
- **Docker** (optionnel) : pour OSRM haute performance

### Systèmes d'Exploitation
- ✅ Windows 10/11
- ✅ macOS 11+
- ✅ Linux (Ubuntu 20.04+, Debian 11+)

---

## 📦 Installation

### 1. Cloner le Projet
```bash
git clone https://github.com/votre-username/planificateur-logistique.git
cd planificateur-logistique
```

### 2. Créer un Environnement Virtuel
**Windows :**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux :**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Installer les Dépendances
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Contenu de `requirements.txt` :**
```txt
streamlit>=1.32.0
pandas>=2.0.0
folium>=0.15.0
streamlit-folium>=0.16.0
plotly>=5.18.0
ortools>=9.8.0
networkx>=3.2
osmnx>=1.8.0
requests>=2.31.0
openpyxl>=3.1.0
```

### 4. Lancer l'Application
```bash
streamlit run app.py
```

L'application s'ouvrira automatiquement dans votre navigateur à l'adresse :
```
http://localhost:8501
```

---

## 🚀 Utilisation

### Étape 1 : Préparer vos Fichiers CSV

#### Fichier Dépôt (`depot.csv`)
```csv
nom,lat,lon
Dépôt Central,33.5731,-7.5898
```

#### Fichier Commandes (`commandes.csv`)
```csv
nom,lat,lon,poids,heure_debut,heure_fin
Client A,33.5900,-7.6100,500,08:00,18:00
Client B,33.5600,-7.6300,300,09:00,17:00
Client C,33.5500,-7.5500,700,08:30,16:00
```

### Étape 2 : Configuration

Dans la barre latérale, ajustez :
- **Nombre de véhicules** : 1-20
- **Capacité par véhicule** : en kg
- **Coût au kilomètre** : en MAD ou votre devise
- **Vitesse moyenne** : 20-90 km/h

### Étape 3 : Lancer l'Optimisation

1. Cliquez sur **🚀 Lancer le Calcul**
2. Attendez le calcul (5-30 secondes selon le volume)
3. Consultez les résultats dans les onglets

### Étape 4 : Exporter les Résultats

Depuis l'onglet **💾 Exports** :
- **Excel Complet** : toutes les données structurées
- **Instructions GPS** : fichier texte avec liens
- **Rapport HTML** : document de synthèse

---

## 🐳 Configuration OSRM (Optionnel)

OSRM offre des calculs **10x plus rapides** et **plus précis** que les alternatives.

### Installation avec Docker

#### 1. Télécharger les Données OSM
Choisissez votre région sur [Geofabrik](https://download.geofabrik.de/) :

**Exemple Maroc :**
```bash
wget https://download.geofabrik.de/africa/morocco-latest.osm.pbf
```

#### 2. Prétraiter les Données
```bash
docker run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-extract \
  -p /opt/car.lua /data/morocco-latest.osm.pbf

docker run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-partition \
  /data/morocco-latest.osrm

docker run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-customize \
  /data/morocco-latest.osrm
```

#### 3. Lancer le Serveur
```bash
docker run -t -i -p 5000:5000 -v "${PWD}:/data" \
  ghcr.io/project-osrm/osrm-backend osrm-routed \
  --algorithm mld /data/morocco-latest.osrm
```

#### 4. Vérifier l'Installation
Ouvrez dans votre navigateur :
```
http://localhost:5000/route/v1/driving/-7.5898,33.5731;-7.6100,33.5900
```

Vous devriez voir une réponse JSON.

### Sans Docker (Mode Dégradé)

L'application fonctionnera automatiquement en mode **NetworkX** (plus lent) ou **Haversine** (approximatif).

---

## 📄 Format des Fichiers d'Entrée

### Spécifications Techniques

#### Colonnes Obligatoires

| Colonne | Type | Description | Exemple |
|---------|------|-------------|---------|
| `nom` | Texte | Identifiant unique | "Client A" |
| `lat` | Décimal | Latitude (WGS84) | 33.5731 |
| `lon` | Décimal | Longitude (WGS84) | -7.5898 |
| `poids` | Entier | Charge en kg (commandes seulement) | 500 |

#### Colonnes Optionnelles (Commandes)

| Colonne | Format | Description | Par défaut |
|---------|--------|-------------|------------|
| `heure_debut` | HH:MM | Début fenêtre horaire | 08:00 |
| `heure_fin` | HH:MM | Fin fenêtre horaire | 18:00 |

### Règles de Validation

✅ **Formats acceptés** : CSV avec séparateur virgule  
✅ **Encodage** : UTF-8 (recommandé) ou Latin-1  
✅ **Coordonnées** : format décimal (pas de degrés/minutes/secondes)  
❌ **Coordonnées manquantes** : lignes ignorées  
❌ **Poids négatif** : erreur de validation  

### Exemple Complet

**depot.csv**
```csv
nom,lat,lon
Entrepôt Principal,33.5731,-7.5898
```

**commandes.csv**
```csv
nom,lat,lon,poids,heure_debut,heure_fin
Supermarché Atlas,33.5900,-7.6100,450,08:00,12:00
Restaurant Le Pacha,33.5600,-7.6300,200,10:00,14:00
Hôtel Riad,33.5500,-7.5500,650,08:30,18:00
Pharmacie Centrale,33.5850,-7.6050,150,09:00,17:00
```

---

## 🏗️ Architecture

### Structure du Projet

```
planificateur-logistique/
│
├── app.py                 # Interface Streamlit principale
├── logic.py              # Moteur d'optimisation VRP
├── osrm_client.py        # Client API OSRM
├── exporters.py          # Générateurs d'exports
├── config.toml           # Configuration thème
├── requirements.txt      # Dépendances Python
├── README.md            # Documentation
│
├── .streamlit/          # Configuration Streamlit
│   └── config.toml
│
└── data/                # Fichiers exemples (optionnel)
    ├── depot.csv
    └── commandes.csv
```

### Flux de Données

```
CSV Upload → Validation → Distance Matrix → VRP Solver → Résultats
                              ↓                  ↓
                          OSRM/NX          OR-Tools
```

### Technologies Clés

| Composant | Technologie | Rôle |
|-----------|-------------|------|
| Interface | Streamlit | UI web interactive |
| Optimisation | OR-Tools | Résolution VRP |
| Calcul distances | OSRM | Routage haute performance |
| Backup distances | OSMnx + NetworkX | Graphes routiers OSM |
| Visualisation | Folium + Plotly | Cartes et graphiques |
| Exports | Pandas + openpyxl | Fichiers Excel/CSV |

---

## 🔍 Dépannage

### Problèmes Courants

#### ❌ "OSRM Déconnecté"
**Cause** : Docker non lancé ou port 5000 occupé  
**Solution** :
```bash
# Vérifier le statut
docker ps

# Relancer OSRM
docker restart <container_id>
```

#### ❌ "Aucune solution trouvée"
**Causes possibles** :
- Capacités véhicules trop faibles
- Fenêtres horaires incompatibles
- Trop peu de véhicules

**Solution** : Augmentez les capacités ou le nombre de véhicules

#### ❌ "Erreur calcul matrice distances"
**Cause** : Coordonnées hors zone OSRM  
**Solution** : Téléchargez les données OSM de la bonne région

#### ❌ Module `osmnx` lent
**Cause** : Premier téléchargement OSM  
**Solution** : Patientez 2-5 min, le cache accélèrera les suivants

### Logs de Débogage

Lancez avec verbose :
```bash
streamlit run app.py --logger.level=debug
```

---

## 🤝 Contribuer

Les contributions sont les bienvenues !

### Process

1. **Fork** le projet
2. Créez une branche : `git checkout -b feature/NouvelleFonction`
3. Committez : `git commit -m "Ajout fonction X"`
4. Push : `git push origin feature/NouvelleFonction`
5. Ouvrez une **Pull Request**

### Règles de Code

- Format PEP 8
- Docstrings pour toutes les fonctions
- Tests unitaires si possible
- Mise à jour du README

---

## 📝 Licence

MIT License - Voir fichier `LICENSE`

---

## 👥 Auteurs

Développé avec ❤️ pour optimiser la logistique

---

## 📞 Support

- **Issues** : https://github.com/Primo09-bingo/planificateur-logistique/issues
- **Documentation** : Ce README
- **Email** : 963akram963@gmail.com

---

## 🗺️ Roadmap

- [ ] Support multi-dépôts
- [ ] API REST pour intégration externe
- [ ] Export PDF avancé avec cartes
- [ ] Intégration Google Maps API
- [ ] Mode temps réel avec suivi GPS
- [ ] Support PostgreSQL/PostGIS

---

## ⭐ Star History

Si ce projet vous aide, n'hésitez pas à lui donner une étoile ! ⭐

---

**Version** : 1.0.0  
**Dernière mise à jour** : Janvier 2026