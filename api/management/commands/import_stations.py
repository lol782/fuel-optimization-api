import os
import time
import pandas as pd
from django.core.management.base import BaseCommand
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError
from api.models import FuelStation


class Command(BaseCommand):
    help = 'Import fuel stations from Excel file with fuzzy geocoding (3-try strategy)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default='fuel-prices-for-be-assessment.xlsx',
            help='Path to the Excel file with fuel prices'
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=None,
            help='Limit number of stations to import (for testing)'
        )

    def handle(self, *args, **options):
        file_path = options['file']
        limit = options['limit']
        
        # Check if file exists
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR(f'File not found: {file_path}'))
            return
        
        # Read Excel file
        self.stdout.write(f'Reading data from {file_path}...')
        try:
            df = pd.read_excel(file_path)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error reading Excel file: {e}'))
            return
        
        # Apply limit if specified
        if limit:
            df = df.head(limit)
            self.stdout.write(f'Limited to {limit} stations for testing')
        
        self.stdout.write(f'Found {len(df)} stations to import')
        
        # Setup geocoder with unique user agent
        geolocator = Nominatim(user_agent="fuel_optimization_api_v1_2026")
        
        # Import stations
        success_count = 0
        error_count = 0
        skipped_count = 0
        fallback_count = 0
        
        for index, row in df.iterrows():
            try:
                # Extract data from row
                opis_id = int(row.get('OPIS Truckstop ID', row.get('opis_id', 0)))
                name = str(row.get('Truckstop Name', row.get('name', 'Unknown')))
                address = str(row.get('Address', row.get('address', '')))
                city = str(row.get('City', row.get('city', '')))
                state = str(row.get('State', row.get('state', '')))
                retail_price = float(row.get('Retail Price', row.get('retail_price', 0)))
                
                # Check if station already exists
                if FuelStation.objects.filter(opis_id=opis_id).exists():
                    skipped_count += 1
                    if index % 50 == 0:
                        self.stdout.write(f'Progress: {index + 1}/{len(df)} (Skipped existing)')
                    continue
                
                location = None
                used_fallback = False
                
                # --- STRATEGY: 3 Tries to find it ---
                
                # Try 1: Specific Place Name (Best for known locations)
                query_1 = f"{name}, {city}, {state}, USA"
                try:
                    location = geolocator.geocode(query_1, timeout=10, country_codes=['us'])
                    if location:
                        self.stdout.write(self.style.SUCCESS(f'  ✅ Method 1 (Name): {name}'))
                except (GeocoderTimedOut, GeocoderServiceError):
                    pass
                
                # Try 2: Address (Handles messy "Exit" strings)
                if not location:
                    time.sleep(1.1)  # Respect rate limit
                    query_2 = f"{address}, {city}, {state}, USA"
                    try:
                        location = geolocator.geocode(query_2, timeout=10, country_codes=['us'])
                        if location:
                            self.stdout.write(self.style.SUCCESS(f'  ✅ Method 2 (Address): {name}'))
                    except (GeocoderTimedOut, GeocoderServiceError):
                        pass
                
                # Try 3: City Center Fallback (Guaranteed to work)
                if not location:
                    time.sleep(1.1)  # Respect rate limit
                    query_3 = f"{city}, {state}, USA"
                    try:
                        location = geolocator.geocode(query_3, timeout=10, country_codes=['us'])
                        if location:
                            used_fallback = True
                            fallback_count += 1
                            self.stdout.write(self.style.WARNING(f'  ⚠️  Method 3 (City Fallback): {name} in {city}, {state}'))
                    except (GeocoderTimedOut, GeocoderServiceError):
                        pass
                
                # --- SAVE RESULT ---
                if location:
                    FuelStation.objects.create(
                        opis_id=opis_id,
                        name=name,
                        address=address,
                        city=city,
                        state=state,
                        retail_price=retail_price,
                        latitude=location.latitude,
                        longitude=location.longitude
                    )
                    success_count += 1
                    
                    # Progress indicator
                    if (index + 1) % 10 == 0:
                        self.stdout.write(
                            self.style.SUCCESS(
                                f'Progress: {index + 1}/{len(df)} '
                                f'(✅ Success: {success_count}, ⚠️  Fallback: {fallback_count}, '
                                f'❌ Failed: {error_count}, Skipped: {skipped_count})'
                            )
                        )
                else:
                    error_count += 1
                    self.stdout.write(
                        self.style.ERROR(f'  ❌ FAILED completely: {name} in {city}, {state}')
                    )
                
                # CRITICAL: Nominatim rate limit (1 request per second)
                time.sleep(1.2)
                
            except Exception as e:
                error_count += 1
                self.stdout.write(
                    self.style.ERROR(f'Error processing row {index + 1}: {str(e)}')
                )
        
        # Summary
        self.stdout.write(self.style.SUCCESS('\n' + '='*70))
        self.stdout.write(self.style.SUCCESS('Import Complete!'))
        self.stdout.write(self.style.SUCCESS('='*70))
        self.stdout.write(self.style.SUCCESS(f'✅ Successfully imported: {success_count}'))
        self.stdout.write(self.style.WARNING(f'⚠️  Used city fallback: {fallback_count}'))
        self.stdout.write(self.style.WARNING(f'Skipped (already exist): {skipped_count}'))
        self.stdout.write(self.style.ERROR(f'❌ Failed: {error_count}'))
        self.stdout.write(self.style.SUCCESS('='*70))
