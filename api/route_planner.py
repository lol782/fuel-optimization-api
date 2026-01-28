import requests
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError
from api.models import FuelStation
import math


class RoutePlannerService:
    """
    Service for calculating fuel-optimized routes.
    Implements greedy algorithm to minimize fuel costs.
    """
    
    MAX_RANGE_MILES = 500  # Maximum range per full tank
    MPG = 10  # Miles per gallon
    BUFFER_MILES = 5  # Buffer distance to search for stations along route
    OSRM_API_URL = "http://router.project-osrm.org"
    
    def __init__(self):
        self.geolocator = Nominatim(user_agent="fuel_planner_app")
    
    def calculate_route(self, start, finish):
        """
        Calculate optimized route with fuel stops.
        
        Args:
            start: Start location (address string)
            finish: Finish location (address string)
            
        Returns:
            dict: Route information with geometry, distance, cost, and stops
        """
        # Step 1: Geocode start and finish
        start_coords = self.geocode(start)
        finish_coords = self.geocode(finish)
        
        if not start_coords or not finish_coords:
            raise ValueError("Could not geocode start or finish location")
        
        # Step 2: Fetch route from Mapbox
        route_data = self.fetch_route(start_coords, finish_coords)
        
        if not route_data:
            raise ValueError("Could not fetch route from mapping service")
        
        route_geometry = route_data['geometry']
        total_distance = route_data['distance']  # in miles
        
        # Step 3: Find candidate stations along route
        candidate_stations = self.find_stations_along_route(route_geometry)
        
        if not candidate_stations:
            raise ValueError("No fuel stations found along the route")
        
        # Step 4: Optimize fuel stops
        optimized_stops = self.optimize_fuel_stops(
            start_coords,
            finish_coords,
            total_distance,
            route_geometry,
            candidate_stations
        )
        
        # Step 5: Calculate total cost
        total_cost = sum(stop['cost_at_stop'] for stop in optimized_stops)
        
        # Simplify route geometry to just start and end coordinates
        full_coordinates = route_geometry['coordinates']
        simplified_geometry = {
            'type': 'LineString',
            'coordinates': [full_coordinates[0], full_coordinates[-1]]
        }
        
        return {
            'route_geometry': simplified_geometry,
            'total_distance_miles': round(total_distance, 2),
            'total_fuel_cost': round(total_cost, 2),
            'fuel_stops': optimized_stops
        }
    
    def geocode(self, address):
        """Geocode an address using Nominatim (OpenStreetMap)."""
        try:
            location = self.geolocator.geocode(address, timeout=10, country_codes=['us'])
            
            if location:
                return {'longitude': location.longitude, 'latitude': location.latitude}
        except (GeocoderTimedOut, GeocoderServiceError) as e:
            print(f"Geocoding timeout/error: {e}")
        except Exception as e:
            print(f"Geocoding error: {e}")
        
        return None
    
    def fetch_route(self, start_coords, finish_coords):
        """Fetch route from OSRM Public API (free, no API key needed)."""
        coordinates = f"{start_coords['longitude']},{start_coords['latitude']};" \
                     f"{finish_coords['longitude']},{finish_coords['latitude']}"
        
        url = f"{self.OSRM_API_URL}/route/v1/driving/{coordinates}"
        params = {
            'overview': 'full',
            'geometries': 'geojson'
        }
        
        try:
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            if data.get('routes'):
                route = data['routes'][0]
                # Convert meters to miles
                distance_miles = route['distance'] * 0.000621371
                
                return {
                    'geometry': route['geometry'],
                    'distance': distance_miles
                }
        except Exception as e:
            print(f"Route fetch error: {e}")
        
        return None
    
    def find_stations_along_route(self, route_geometry):
        """
        Find fuel stations within buffer distance of route.
        
        Args:
            route_geometry: GeoJSON geometry of the route
            
        Returns:
            QuerySet: FuelStation objects along the route
        """
        # Get all stations and filter by distance (simplified for demo)
        # In production with PostGIS, use spatial queries
        stations = FuelStation.objects.all().order_by('retail_price')
        
        # For demo: filter stations that are reasonably along the route
        # by checking distance from route points
        route_coords = route_geometry['coordinates']
        candidate_stations = []
        
        for station in stations[:1000]:  # Limit for performance
            station_lat = station.latitude
            station_lon = station.longitude
            
            # Check if station is near any point on the route
            min_distance = float('inf')
            for coord in route_coords[::10]:  # Sample every 10th point for performance
                lon, lat = coord
                distance = self.haversine_distance(lat, lon, station_lat, station_lon)
                min_distance = min(min_distance, distance)
                
                if min_distance <= self.BUFFER_MILES:
                    break
            
            if min_distance <= self.BUFFER_MILES:
                candidate_stations.append(station)
        
        return candidate_stations
    
    def haversine_distance(self, lat1, lon1, lat2, lon2):
        """Calculate distance in miles between two lat/lon points"""
        lon1, lat1, lon2, lat2 = map(math.radians, [lon1, lat1, lon2, lat2])
        dlon = lon2 - lon1
        dlat = lat2 - lat1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        r = 3959  # Earth radius in miles
        return c * r
    
    def optimize_fuel_stops(self, start_coords, finish_coords, total_distance, 
                           route_geometry, candidate_stations):
        """
        Greedy algorithm to select optimal fuel stops.
        Continues finding stations until destination is reachable.
        
        Args:
            start_coords: Starting coordinates
            finish_coords: Finish coordinates
            total_distance: Total route distance in miles
            route_geometry: Route geometry
            candidate_stations: List of candidate stations
            
        Returns:
            list: Optimized fuel stops with details
        """
        # Preprocess: Calculate distance from start for each station
        dest_lat = finish_coords['latitude']
        dest_lon = finish_coords['longitude']
        start_lat = start_coords['latitude']
        start_lon = start_coords['longitude']
        
        stations_with_distance = []
        for station in candidate_stations:
            distance_from_start = self.haversine_distance(
                start_lat, start_lon, station.latitude, station.longitude
            )
            stations_with_distance.append({
                'station': station,
                'distance_from_start': distance_from_start
            })
        
        # Sort stations by distance from start
        stations_with_distance.sort(key=lambda x: x['distance_from_start'])
        
        # Initialize
        stops = []
        current_mile = 0  # Current position in miles from start
        fuel_range = self.MAX_RANGE_MILES  # 500 miles
        
        # Calculate distance to finish from start
        distance_to_finish = self.haversine_distance(
            start_lat, start_lon, dest_lat, dest_lon
        )
        
        # Main loop: Continue until destination is within range
        while distance_to_finish - current_mile > fuel_range:
            # Find all reachable stations from current position
            reachable_stations = []
            
            for item in stations_with_distance:
                station_mile = item['distance_from_start']
                
                # Station must be:
                # 1. Ahead of current position
                # 2. Within fuel range (current_mile + 500)
                if current_mile < station_mile <= current_mile + fuel_range:
                    reachable_stations.append(item)
            
            if not reachable_stations:
                # No reachable stations found - try to use any station we haven't used
                # This handles edge cases
                break
            
            # Select the cheapest station from reachable ones
            cheapest = min(reachable_stations, key=lambda x: x['station'].retail_price)
            selected_station = cheapest['station']
            station_mile = cheapest['distance_from_start']
            
            # Calculate cost for this leg
            miles_traveled = station_mile - current_mile
            gallons_consumed = miles_traveled / self.MPG
            leg_cost = gallons_consumed * selected_station.retail_price
            
            # Add to stops list
            stops.append({
                'name': selected_station.name,
                'address': selected_station.address,
                'city': selected_station.city,
                'state': selected_station.state,
                'retail_price': round(selected_station.retail_price, 3),
                'latitude': selected_station.latitude,
                'longitude': selected_station.longitude,
                'distance_from_start': round(station_mile, 2),
                'cost_at_stop': round(leg_cost, 2)
            })
            
            # Update current location and reset fuel range
            current_mile = station_mile
            fuel_range = self.MAX_RANGE_MILES  # Refuel to full tank (500 miles)
            
            # Remove this station from candidates to avoid selecting it again
            stations_with_distance.remove(cheapest)
        
        # Final leg: Calculate cost from last stop (or start) to destination
        if stops:
            # We have stops, calculate from last stop to destination
            last_stop = stops[-1]
            last_lat = last_stop['latitude']
            last_lon = last_stop['longitude']
            final_distance = self.haversine_distance(
                last_lat, last_lon, dest_lat, dest_lon
            )
        else:
            # No stops needed, calculate from start to destination
            final_distance = distance_to_finish
        
        # Add final leg cost to the last stop (or create a final entry)
        if final_distance > 0:
            final_gallons = final_distance / self.MPG
            # Use the last station's price for the final leg
            if stops:
                final_leg_cost = final_gallons * stops[-1]['retail_price']
                # Add final leg cost to last stop's cost
                stops[-1]['cost_at_stop'] = round(stops[-1]['cost_at_stop'] + final_leg_cost, 2)
        
        return stops
    
    def calculate_distance(self, lat1, lon1, lat2, lon2):
        """
        Calculate distance between two points in miles.
        Uses Haversine formula for accuracy.
        
        Args:
            lat1, lon1: First point coordinates
            lat2, lon2: Second point coordinates
            
        Returns:
            float: Distance in miles
        """
        return self.haversine_distance(lat1, lon1, lat2, lon2)
