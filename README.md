# AGRI-PREDICT Morocco

Plateforme d'aide a la decision agricole basee sur le Machine Learning et une architecture MLOps de bout en bout.

## Objectif

Estimer le rendement et la production agricole au Maroc a partir de donnees agricoles et de scenarios climatiques historiques.

## Fonctionnalites

- Estimation du rendement agricole par region, province et culture.
- Application web Django.
- Application mobile React Native avec Expo.
- Authentification et gestion des comptes.
- Historique des estimations dans PostgreSQL.
- Cartographie agricole interactive.
- Dashboard administrateur MLOps.
- Comparaison et explicabilite des modeles.

## Sources de donnees

- Haut-Commissariat au Plan (HCP)
- FAOSTAT
- NASA POWER
- Natural Earth pour la cartographie

## Architecture

React Native / Django Web
          |
Django REST Framework
          |
    FastAPI + PostgreSQL
          |
Random Forest optimise avec FLAML

## Technologies

| Domaine | Technologies |
|---|---|
| Data Engineering | Python, Pandas, NumPy |
| Machine Learning | Random Forest, XGBoost, CatBoost |
| AutoML | FLAML, H2O |
| Data Mining | Orange |
| Explicabilite | SHAP, LIME |
| Versionnement | Git, GitHub, DVC |
| Experimentation | MLflow |
| Orchestration | Prefect |
| API | FastAPI, Django REST Framework |
| Tests | Pytest |
| Conteneurisation | Docker |
| Orchestration des conteneurs | Kubernetes, Kind |
| Integration continue | GitHub Actions |
| Base de donnees | PostgreSQL |
| Web | Django, HTML, CSS, JavaScript |
| Mobile | React Native, Expo |
| Cartographie | Leaflet, Natural Earth, React Native SVG |

## Resultats du modele final

Modele retenu : Random Forest optimise avec FLAML.

| Indicateur | Resultat |
|---|---|
| R2 global sur le test | 0.8125 |
| RMSE | 3.2705 t/ha |
| MAE | 1.3907 t/ha |
| Tests automatises API | 16/16 |

Les performances globales ne garantissent pas une precision equivalente pour chaque culture.

## Lancement local

Prerequis : Python 3.11, Docker Desktop, Node.js et npm.

Le dataset reel est versionne avec DVC et conserve dans un stockage local.
Il doit etre restaure avant le lancement de l'API.

### API Machine Learning

    docker build -t agri-predict-api:v1 .
    docker start agri-predict-container

Swagger : http://localhost:8001/docs

### Base de donnees

    docker start agri-predict-db

### Application web

Configurer les variables DB_NAME, DB_USER, DB_PASSWORD,
DB_HOST, DB_PORT et DJANGO_SECRET_KEY dans un fichier .env local.

    pip install -r requirements-web.txt
    cd web
    python manage.py migrate
    python manage.py runserver 8000

Web : http://localhost:8000

### Application mobile

    cd mobile
    npm install
    npx expo start --web

Mobile : http://localhost:8081

## Integration continue

GitHub Actions automatise les tests Pytest, la construction Docker et la verification de disponibilite de l'API.

Des donnees synthetiques sont utilisees uniquement pour les tests CI afin de ne pas publier le dataset reel.

## Limites et perspectives

- Prototype academique non valide pour des decisions agronomiques individuelles.
- Performances limitees a l'echelle de chaque culture.
- Utilisation de scenarios climatiques historiques.
- Absence de donnees detaillees sur les sols et l'irrigation.
- Budget insuffisant pour souscrire a un service cartographique avance.
- Cartographie gratuite sans imagerie satellite ni details routiers.
- Monitoring Evidently prevu comme amelioration future.
- Deploiement cloud et livraison continue a envisager.
- Test sur smartphone physique et securisation de production a finaliser.

## Statut

Prototype universitaire fonctionnel developpe dans le cadre d'un projet MLOps.
