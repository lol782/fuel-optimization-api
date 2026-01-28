from django.db import models


class FuelStation(models.Model):
    """
    Model representing a fuel station with geographic data.
    Stores information from the fuel prices dataset.
    Note: Using lat/lon fields instead of GeoDjango for simplicity.
    """
    opis_id = models.IntegerField(unique=True, help_text="Unique OPIS identifier")
    name = models.CharField(max_length=255, help_text="Station name or brand")
    address = models.CharField(max_length=255, help_text="Street address")
    city = models.CharField(max_length=100, help_text="City name")
    state = models.CharField(max_length=20, help_text="State abbreviation")
    retail_price = models.FloatField(help_text="Retail price per gallon in USD")
    latitude = models.FloatField(help_text="Latitude coordinate")
    longitude = models.FloatField(help_text="Longitude coordinate")
    
    class Meta:
        db_table = 'fuel_stations'
        indexes = [
            models.Index(fields=['state']),
            models.Index(fields=['retail_price']),
        ]
        ordering = ['retail_price']
    
    def __str__(self):
        return f"{self.name} - {self.city}, {self.state} (${self.retail_price}/gal)"
