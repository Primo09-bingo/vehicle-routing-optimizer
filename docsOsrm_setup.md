# 🐳 Guide d'Installation OSRM avec Docker

**Open Source Routing Machine** - Moteur de routage haute performance pour le Planificateur Logistique Pro

---

## 📋 Table des Matières

- [Introduction](#-introduction)
- [Prérequis](#-prérequis)
- [Installation Rapide](#-installation-rapide)
- [Installation Détaillée](#-installation-détaillée)
- [Vérification](#-vérification)
- [Dépannage](#-dépannage)
- [Optimisation](#-optimisation)

---

## 🎯 Introduction

### Qu'est-ce qu'OSRM ?

OSRM (Open Source Routing Machine) est un moteur de routage **ultra-rapide** basé sur les données OpenStreetMap. Il calcule les itinéraires réels sur le réseau routier.

### Pourquoi utiliser OSRM ?

| Critère | Sans OSRM | Avec OSRM |
|---------|-----------|-----------|
| **Vitesse** | 20-30 secondes | 1-3 secondes |
| **Précision** | Approximative (Haversine) | Routage réel sur routes |
| **Performance** | NetworkX lent | API optimisée C++ |
| **Qualité** | Distance à vol d'oiseau | Distance routière exacte |

### Architecture

```
Données OSM → OSRM (Docker) → API REST (port 5000) → Application Streamlit
```

---

## 🔧 Prérequis

### 1. Docker Installé

**Vérifiez l'installation :**
```bash
docker --version
# Devrait afficher : Docker version 20.x.x ou supérieur
```

**Pas Docker ? Installez-le :**
- **Windows/macOS** : [Docker Desktop](https://www.docker.com/products/docker-desktop)
- **Linux** : 
  ```bash
  curl -fsSL https://get.docker.com -o get-docker.sh
  sudo sh get-docker.sh
  ```

### 2. Espace Disque Requis

| Région | Taille fichier OSM | Espace après traitement | Total recommandé |
|--------|-------------------|------------------------|------------------|
| Maroc | ~150 MB | ~400 MB | **1 GB** |
| France | ~3.8 GB | ~10 GB | **15 GB** |
| Europe | ~25 GB | ~70 GB | **100 GB** |

### 3. RAM Minimale

- **Petites régions** (Maroc, Tunisie) : 4 GB RAM
- **Grandes régions** (France, Allemagne) : 8 GB RAM
- **Continents** (Europe) : 16+ GB RAM

---

## ⚡ Installation Rapide

### Pour le Maroc (Recommandé pour tester)

```bash
# 1. Créer un dossier de travail
mkdir osrm-maroc
cd osrm-maroc

# 2. Télécharger les données
wget https://download.geofabrik.de/africa/morocco-latest.osm.pbf

# 3. Récupérer l'image Docker
docker pull ghcr.io/project-osrm/osrm-backend

# 4. Extraire les données (5-10 min)
docker run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-extract -p /opt/car.lua /data/morocco-latest.osm.pbf

# 5. Partitionner (2-5 min)
docker run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-partition /data/morocco-latest.osrm

# 6. Personnaliser (1-2 min)
docker run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-customize /data/morocco-latest.osrm

# 7. Lancer le serveur
docker run -t -i -p 5000:5000 -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-routed --algorithm mld /data/morocco-latest.osrm
```

**Temps total** : 10-20 minutes

---

## 📚 Installation Détaillée

### Étape 1 : Télécharger les Données OSM

#### Sources de Données Recommandées

**Geofabrik** (Mise à jour quotidienne)
- Site : https://download.geofabrik.de/
- Régions disponibles : Monde entier
- Formats : `.osm.pbf` (compressé, recommandé)

#### Exemples de Téléchargement

**Maroc :**
```bash
wget https://download.geofabrik.de/africa/morocco-latest.osm.pbf
```

**France :**
```bash
wget https://download.geofabrik.de/europe/france-latest.osm.pbf
```

**Casablanca uniquement (extrait personnalisé)** :
1. Aller sur https://extract.bbbike.org/
2. Sélectionner la zone de Casablanca
3. Format : `OSM XML .osm.pbf`
4. Recevoir le lien par email

#### Alternative : cURL

```bash
curl -O https://download.geofabrik.de/africa/morocco-latest.osm.pbf
```

### Étape 2 : Récupérer l'Image OSRM

```bash
docker pull ghcr.io/project-osrm/osrm-backend
```

**Vérification :**
```bash
docker images | grep osrm
# Devrait afficher : ghcr.io/project-osrm/osrm-backend
```

### Étape 3 : Extraction (osrm-extract)

Cette étape transforme les données OSM brutes en format OSRM.

**Commande générique :**
```bash
docker run -t -v "${PWD}:/data" \
  ghcr.io/project-osrm/osrm-backend \
  osrm-extract -p /opt/car.lua /data/FICHIER.osm.pbf
```

**Exemples par OS :**

#### Linux / macOS
```bash
docker run -t -v "${PWD}:/data" \
  ghcr.io/project-osrm/osrm-backend \
  osrm-extract -p /opt/car.lua /data/morocco-latest.osm.pbf
```

#### Windows (PowerShell)
```powershell
docker run -t -v ${PWD}:/data `
  ghcr.io/project-osrm/osrm-backend `
  osrm-extract -p /opt/car.lua /data/morocco-latest.osm.pbf
```

#### Windows (CMD)
```cmd
docker run -t -v "%cd%":/data ghcr.io/project-osrm/osrm-backend osrm-extract -p /opt/car.lua /data/morocco-latest.osm.pbf
```

#### Chemin absolu (Windows)
```powershell
docker run -t -v C:/Users/VotreNom/osrm-data:/data `
  ghcr.io/project-osrm/osrm-backend `
  osrm-extract -p /opt/car.lua /data/morocco-latest.osm.pbf
```

**Profils disponibles :**
- `/opt/car.lua` - Voitures (par défaut) ✅
- `/opt/bicycle.lua` - Vélos
- `/opt/foot.lua` - Piétons

**Durée** : 5-30 minutes selon la taille

### Étape 4 : Partitionnement (osrm-partition)

Optimise le graphe pour un routage rapide.

```bash
docker run -t -v "${PWD}:/data" \
  ghcr.io/project-osrm/osrm-backend \
  osrm-partition /data/morocco-latest.osrm
```

**Durée** : 2-10 minutes

### Étape 5 : Personnalisation (osrm-customize)

Prépare les métadonnées pour l'algorithme MLD.

```bash
docker run -t -v "${PWD}:/data" \
  ghcr.io/project-osrm/osrm-backend \
  osrm-customize /data/morocco-latest.osrm
```

**Durée** : 1-5 minutes

### Étape 6 : Lancer le Serveur (osrm-routed)

Démarre l'API REST sur le port 5000.

**Commande complète :**
```bash
docker run -t -i -p 5000:5000 -v "${PWD}:/data" \
  ghcr.io/project-osrm/osrm-backend \
  osrm-routed --algorithm mld /data/morocco-latest.osrm
```

**Options utiles :**
```bash
docker run -t -i -p 5000:5000 -v "${PWD}:/data" \
  --name osrm-morocco \
  -d \
  ghcr.io/project-osrm/osrm-backend \
  osrm-routed --algorithm mld /data/morocco-latest.osrm
```

| Option | Description |
|--------|-------------|
| `-d` | Mode détaché (arrière-plan) |
| `--name osrm-morocco` | Nom du conteneur |
| `-p 5000:5000` | Mapping du port |
| `--algorithm mld` | Algorithme Multi-Level Dijkstra (recommandé) |

**Mode arrière-plan recommandé :**
```bash
# Lancer en arrière-plan
docker run -d -p 5000:5000 -v "${PWD}:/data" \
  --name osrm-morocco \
  ghcr.io/project-osrm/osrm-backend \
  osrm-routed --algorithm mld /data/morocco-latest.osrm

# Voir les logs
docker logs osrm-morocco

# Arrêter
docker stop osrm-morocco

# Redémarrer
docker start osrm-morocco
```

---

## ✅ Vérification

### 1. Test via Navigateur

Ouvrez dans votre navigateur :
```
http://localhost:5000/route/v1/driving/-7.5898,33.5731;-7.6100,33.5900?overview=false
```

**Résultat attendu :**
```json
{
  "code": "Ok",
  "routes": [{
    "distance": 4521.3,
    "duration": 458.2
  }]
}
```

### 2. Test via cURL

```bash
curl "http://localhost:5000/route/v1/driving/-7.5898,33.5731;-7.6100,33.5900?overview=false"
```

### 3. Test via Python

```python
import requests

url = "http://localhost:5000/route/v1/driving/-7.5898,33.5731;-7.6100,33.5900"
response = requests.get(url)
print(response.json())
```

### 4. Test dans l'Application

Lancez `streamlit run app.py` et vérifiez la sidebar :
- ✅ **OSRM Connecté** → Tout fonctionne !
- ❌ **OSRM Déconnecté** → Voir dépannage ci-dessous

---

## 🔍 Dépannage

### Problème 1 : Port 5000 déjà utilisé

**Symptôme :**
```
Error starting userland proxy: listen tcp4 0.0.0.0:5000: bind: address already in use
```

**Solution 1 - Utiliser un autre port :**
```bash
docker run -d -p 5001:5000 -v "${PWD}:/data" \
  ghcr.io/project-osrm/osrm-backend \
  osrm-routed --algorithm mld /data/morocco-latest.osrm
```

Puis modifiez `osrm_client.py` :
```python
class OSRMClient:
    def __init__(self, base_url: str = "http://localhost:5001"):
        ...
```

**Solution 2 - Tuer le processus :**
```bash
# Trouver le processus
sudo lsof -i :5000

# Arrêter le conteneur Docker existant
docker ps
docker stop <container_id>
```

### Problème 2 : Erreur "No such file or directory"

**Symptôme :**
```
Error: /data/morocco-latest.osm.pbf: No such file or directory
```

**Cause :** Le volume Docker ne pointe pas vers le bon dossier.

**Solution :**
```bash
# Vérifier le chemin absolu
pwd  # Linux/macOS
cd  # Windows

# Utiliser le chemin absolu complet
docker run -t -v /chemin/absolu/vers/dossier:/data ...
```

### Problème 3 : RAM insuffisante

**Symptôme :**
```
Killed
```

**Solution :**
- Augmenter la RAM allouée à Docker Desktop (Paramètres → Ressources → Memory)
- Ou utiliser un extrait plus petit (ville uniquement au lieu du pays entier)

### Problème 4 : Extraction très lente

**Solution :**
- Augmenter les CPU alloués à Docker (Paramètres → Ressources → CPUs)
- Attendre patiemment (normal pour de grandes régions)

### Problème 5 : Données corrompues

**Symptôme :**
```
Error: Invalid file format
```

**Solution :**
```bash
# Retélécharger le fichier
rm morocco-latest.osm.pbf
wget https://download.geofabrik.de/africa/morocco-latest.osm.pbf

# Vérifier l'intégrité (optionnel)
wget https://download.geofabrik.de/africa/morocco-latest.osm.pbf.md5
md5sum -c morocco-latest.osm.pbf.md5
```

---

## ⚙️ Optimisation

### 1. Conteneur avec Redémarrage Automatique

```bash
docker run -d -p 5000:5000 -v "${PWD}:/data" \
  --name osrm-morocco \
  --restart unless-stopped \
  ghcr.io/project-osrm/osrm-backend \
  osrm-routed --algorithm mld /data/morocco-latest.osrm
```

### 2. Limiter les Ressources

```bash
docker run -d -p 5000:5000 -v "${PWD}:/data" \
  --memory="2g" \
  --cpus="2.0" \
  ghcr.io/project-osrm/osrm-backend \
  osrm-routed --algorithm mld /data/morocco-latest.osrm
```

### 3. Mise à Jour des Données

Les données Geofabrik sont mises à jour **quotidiennement**.

**Procédure de mise à jour :**
```bash
# 1. Arrêter le serveur
docker stop osrm-morocco

# 2. Télécharger les nouvelles données
wget -N https://download.geofabrik.de/africa/morocco-latest.osm.pbf

# 3. Retraiter
docker run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-extract -p /opt/car.lua /data/morocco-latest.osm.pbf
docker run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-partition /data/morocco-latest.osrm
docker run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-customize /data/morocco-latest.osrm

# 4. Relancer
docker start osrm-morocco
```

### 4. Docker Compose (Avancé)

Créez `docker-compose.yml` :

```yaml
version: '3.8'

services:
  osrm:
    image: ghcr.io/project-osrm/osrm-backend
    container_name: osrm-morocco
    ports:
      - "5000:5000"
    volumes:
      - ./osrm-data:/data
    command: osrm-routed --algorithm mld /data/morocco-latest.osrm
    restart: unless-stopped
    mem_limit: 2g
    cpus: 2.0
```

**Utilisation :**
```bash
docker-compose up -d
docker-compose logs -f
docker-compose down
```

---

## 📊 Comparaison des Profils

| Profil | Vitesse Moy. | Routes Autorisées | Usage |
|--------|--------------|-------------------|-------|
| **car.lua** | 40-130 km/h | Routes + Autoroutes | Livraison standard ✅ |
| **bicycle.lua** | 15-30 km/h | Pistes cyclables | Livraison vélo |
| **foot.lua** | 4-6 km/h | Trottoirs + Sentiers | Livraison piéton |

---

## 🌍 Autres Régions Utiles

### Afrique du Nord
```bash
# Tunisie
wget https://download.geofabrik.de/africa/tunisia-latest.osm.pbf

# Algérie
wget https://download.geofabrik.de/africa/algeria-latest.osm.pbf

# Égypte
wget https://download.geofabrik.de/africa/egypt-latest.osm.pbf
```

### Europe
```bash
# France
wget https://download.geofabrik.de/europe/france-latest.osm.pbf

# Espagne
wget https://download.geofabrik.de/europe/spain-latest.osm.pbf

# Belgique
wget https://download.geofabrik.de/europe/belgium-latest.osm.pbf
```

### Villes Spécifiques (Plus Rapide)

**Paris seulement :**
```bash
wget https://download.geofabrik.de/europe/france/ile-de-france-latest.osm.pbf
```

**Casablanca/Rabat :**
Utilisez https://extract.bbbike.org/ pour extraire uniquement la zone Grand Casablanca.

---

## 📖 Ressources Supplémentaires

- **Documentation OSRM** : https://project-osrm.org/
- **API Reference** : http://project-osrm.org/docs/v5.24.0/api/
- **GitHub** : https://github.com/Project-OSRM/osrm-backend
- **Geofabrik** : https://download.geofabrik.de/
- **BBBike Extracts** : https://extract.bbbike.org/

---

## ✅ Checklist Finale

- [ ] Docker installé et fonctionnel
- [ ] Données OSM téléchargées
- [ ] Extraction réussie (`.osrm` créé)
- [ ] Partition et customization complétées
- [ ] Serveur OSRM lancé sur port 5000
- [ ] Test navigateur OK
- [ ] Application Streamlit détecte OSRM
- [ ] Première optimisation de route réussie

---

**Prêt à optimiser vos tournées avec OSRM ! 🚀**

Pour toute question : voir la section Dépannage ou ouvrir une issue sur GitHub.