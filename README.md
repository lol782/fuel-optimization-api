# Fuel Optimization API

[▶️ Watch the Demo Video](https://www.loom.com/share/e95c7877d241454eb4db0b87d543d0dc)

A Django REST API that calculates fuel-optimized driving routes across the USA. It uses a **Greedy Algorithm** to minimize fuel costs while ensuring the vehicle never exceeds its 500-mile range limit.

## Features

- **Route Optimization**: Calculates driving distance (not just straight-line) using OSRM.
- **Cost Minimization**: Identifies optimal fuel stops based on retail price.
- **Range Logic**: Handles multi-stop legs for long-distance trips (e.g., NYC to LA).
- **Free Architecture**: Integrated with **OpenStreetMap (OSRM)** and **Nominatim** to avoid paid API limits.
- **Interactive Docs**: Auto-generated Swagger UI available at `/api/docs/`.

## Tech Stack

- **Framework**: Django 4.2 + Django REST Framework (DRF)
- **Database**: PostgreSQL + PostGIS (for spatial queries)
- **Routing**: OSRM Public API
- **Geocoding**: Geopy (Nominatim)
- **Documentation**: drf-spectacular

## Dataset Strategy

The project utilizes the `fuel-prices-for-be-assessment.xlsx` dataset containing **8,151 fuel stations**.

* **Challenge**: The source data utilized highway exit numbers rather than coordinates.
* **Solution**: Implemented a custom management command with a **3-tier Fallback Strategy** (Site Name → Address → City Center) to geocode stations efficiently.
* **Demo Limit**: To respect Nominatim's strict rate limits (1 request/sec), the demo database is seeded with a validated sample of ~200 stations covering the primary demo route.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run migrations
python manage.py migrate

# 3. Import fuel stations (Seeds the DB with geocoded data)
python manage.py import_stations --limit 200

# 4. Start the server
python manage.py runserver
