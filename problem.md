Here is the complete project specification in a single Markdown file. You can save this as `REQUIREMENTS.md` and use it to guide GitHub Copilot or any AI coding assistant.

```markdown
# Project Specification: Fuel Optimization Route Planner API

## 1. Executive Summary
**Assignment Goal:** Build a Django-based REST API that calculates a driving route between two locations in the USA.
**Core Feature:** The API must optimize the route by selecting gas stations from a provided CSV dataset (`fuel-prices-for-be-assessment.csv`). The objective is to minimize fuel costs while ensuring the vehicle never exceeds its maximum range of 500 miles between refueling.

---

## 2. Technical Stack & Constraints
* **Framework:** Django (Latest Stable).
* **Database:** PostgreSQL with **PostGIS** extension (Required for efficient spatial queries).
* **External Map API:** Use a free tier API (Recommended: **Mapbox** or **OpenRouteService**) for geocoding and fetching route geometry.
* **Input Data:** `fuel-prices-for-be-assessment.csv` (contains Address, City, State, Price, but **NO coordinates**).
* **Vehicle Constraints:**
    * **Max Range:** 500 miles per full tank.
    * **Fuel Efficiency:** 10 MPG (Miles Per Gallon).
* **Performance Constraints:**
    * **API Limits:** Minimize calls to the external routing API (Target: 1 call per user request).
    * **Latency:** The API must return results quickly. This implies we cannot geocode stations in real-time; they must be pre-processed.

---

## 3. Data Pre-Processing (The "Hidden" Challenge)
**Problem:** The provided CSV contains street addresses but no Latitude/Longitude.
**Constraint:** Real-time geocoding of thousands of stations during a route request is too slow and will hit API rate limits immediately.

**Solution: Data Seeding Script (One-Time Setup)**
Before the API can serve requests, we must ingest the CSV data into the database and convert addresses to coordinates.

**Requirement for AI Assistant:**
1.  Create a Django Management Command (e.g., `python manage.py import_stations`).
2.  Read the CSV file using `pandas` or Python's `csv` module.
3.  Construct a full address string for each row (e.g., `"Address, City, State, USA"`).
4.  Use a Geocoding API (e.g., Mapbox Geocoding) to fetch Lat/Lon for each station.
5.  Save the data into a Django Model with a `PointField`.
    * *Note:* Implement error handling to skip invalid addresses and a delay to respect API rate limits during import.

---

## 4. Architecture & Logic

### A. Database Model (`models.py`)
We need a spatially aware model to store the fuel prices.

```python
from django.contrib.gis.db import models

class FuelStation(models.Model):
    opis_id = models.IntegerField(unique=True)
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=20)
    retail_price = models.FloatField()  # Cost per gallon
    location = models.PointField(srid=4326) # Stores Lat/Lon

```

### B. Route Logic (The Algorithm)

Since we must minimize API calls, we cannot ask the external map API to "find gas stations along the route." We must do this internally using PostGIS.

**Workflow:**

1. **Receive Request:** User sends `start="New York, NY"`, `finish="Austin, TX"`.
2. **Geocode Endpoints:** Convert start/finish strings to coordinates.
3. **Fetch Route:** Call Mapbox Directions API **once**.
* Get the `geometry` (LineString/Polyline of the road).
* Get the `distance` (Total miles).


4. **Filter Candidates (Spatial Query):**
* Use PostGIS `dwithin` logic to find all `FuelStation` objects within a buffer (e.g., 2-5 miles) of the route LineString.


5. **Optimize Stops (Greedy Algorithm):**
* *Initialize:* `current_location` = Start, `fuel_in_tank` = 500 miles (assuming full start).
* *Simulation Loop:*
1. From `current_location`, look ahead along the route.
2. Identify all stations from the "Filtered Candidates" list that are reachable (distance <= `fuel_in_tank`).
3. **Optimization Rule:** Pick the station in range with the **lowest `retail_price**`.
4. *Calculate Cost:* `(Distance to Station / 10 MPG) * Station Price`.
5. *Update State:* Move `current_location` to that station. Reset `fuel_in_tank` to 500. Add cost to total.
6. Repeat until the Distance to Destination <= 500 miles.





---

## 5. API Response Structure

The API should return a JSON response compatible with the requirements:

```json
{
  "route_geometry": "encoded_polyline_string_or_geojson",
  "total_distance_miles": 1540.5,
  "total_fuel_cost": 450.25,
  "fuel_stops": [
    {
      "name": "Station A",
      "address": "123 Main St, City, ST",
      "coordinates": {"lat": 35.12, "lng": -90.45},
      "price_per_gallon": 3.50,
      "distance_from_previous_stop": 480
    },
    {
      "name": "Station B",
      "address": "456 Oak Rd, City, ST",
      "coordinates": {"lat": 32.77, "lng": -96.79},
      "price_per_gallon": 3.20,
      "distance_from_previous_stop": 450
    }
  ]
}

```

---

## 6. Implementation Steps (Prompting Guide)

**Step 1: Environment Setup**

> "Create a Dockerized Django project with PostGIS support. Configure `settings.py` for GeoDjango and add `rest_framework`."

**Step 2: Models**

> "Create a `FuelStation` model in `api/models.py` matching the CSV columns and including a GeoDjango `PointField`."

**Step 3: Data Import Script**

> "Write a custom management command `import_stations.py`. It should read the CSV file. For each row, combine address fields, call the Mapbox Geocoding API to get coordinates, and save the record to the database."

**Step 4: The Logic Service**

> "Create a service file `route_planner.py`. Implement a function `calculate_route(start, finish)`. It should fetch the route from Mapbox, query the DB for stations within a 5-mile buffer of the route, and run a greedy algorithm to pick the cheapest stops within a 500-mile range."

**Step 5: The API View**

> "Create a Django Rest Framework View that accepts GET parameters `start` and `finish`, calls the logic service, and returns the JSON response."

---

## 7. Mathematical Formulas

* **Fuel Consumed per Leg:** `Distance Traveled (miles) / 10`
* **Cost of Leg:** `Fuel Consumed * Station Price`
* **Total Cost:** Sum of all leg costs.
* **Range Limit:** 500 miles.

```

```