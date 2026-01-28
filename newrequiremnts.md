3. The New Requirements File
Save this as REQUIREMENTS_NO_CARD.md. Give this file to Copilot to generate your project.

Markdown

# Project Specification: Fuel Optimization API (No Credit Card Version)

## 1. Executive Summary
**Goal:** Build a Django-based REST API that calculates a driving route and finds optimal gas stops.
**Constraints:** Must use **strictly free, open-source APIs** that do not require a credit card or API key.

## 2. Tech Stack
* **Framework:** Django (Latest)
* **Database:** PostgreSQL + PostGIS (Required for spatial queries)
* **Geocoding (Data Import):** `geopy` library using **Nominatim** provider.
* **Routing (Map):** **OSRM Public API** (Project Open Source Routing Machine).

## 3. Implementation Steps

### Step A: The Model
Create a `FuelStation` model with a `PointField`.
```python
from django.contrib.gis.db import models
class FuelStation(models.Model):
    # ... fields from CSV ...
    location = models.PointField(srid=4326)
Step B: The Import Script (Crucial!)
Create a management command import_stations.py.

Read the CSV file.

For each row, construct the address string.

Use geopy.geocoders.Nominatim to fetch coordinates.

IMPORTANT: You must include time.sleep(1.1) inside the loop. Nominatim has a strict "1 request per second" policy. If you spam it, you get banned.

Save to the database.

Step C: The Route Logic
Create a view that accepts start and finish locations.

Geocode the start/finish inputs using geopy.

Call the OSRM Public API to get the route path (GeoJSON LineString) and total distance.

Endpoint: http://router.project-osrm.org/route/v1/driving/{lon},{lat};{lon},{lat}?overview=full&geometries=geojson

Database Query: Use PostGIS __dwithin to find stations within ~5 miles (approx 8000 meters) of the route line.

Algorithm:

Calculate fuel range (500 miles).

Greedy approach: Find all stations in range. Pick the cheapest one. Move there. Repeat.

Return the list of stops and total cost.

Step D: Response Format
Return JSON:

JSON

{
  "route": "GeoJSON LineString...",
  "stops": [{"name": "Station X", "cost": 45.00, "lat": 12.3, "lon": 45.6}],
  "total_cost": 150.25
}
4. Special Instructions for AI Assistant
Do not use Google Maps or Mapbox.

Ensure the import script includes a 1.1 second delay loop.

Use django.contrib.gis for all distance calculations (e.g., location__distance_lte).