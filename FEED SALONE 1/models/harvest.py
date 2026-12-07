"""Harvest model for the Feed Salone Crop Yield System."""
from datetime import date

from models.farmer import Farmer
from models.crop import Crop


class Harvest:
    """A harvest links one farmer to one crop (composition)."""

    def __init__(self, farmer, crop, yield_kg, harvest_date=None):
        if not isinstance(farmer, Farmer):
            raise TypeError("farmer must be a Farmer object.")
        if not isinstance(crop, Crop):
            raise TypeError("crop must be a Crop object.")
        self.farmer = farmer
        self.crop = crop
        self._yield_kg = 0.0
        self.yield_kg = yield_kg
        if harvest_date is None:
            harvest_date = date.today()
        elif isinstance(harvest_date, str):
            harvest_date = date.fromisoformat(harvest_date)  # YYYY-MM-DD
        self.harvest_date = harvest_date

    @property
    def yield_kg(self):
        return self._yield_kg

    @yield_kg.setter
    def yield_kg(self, value):
        if value <= 0:
            raise ValueError("Yield must be greater than zero.")
        self._yield_kg = float(value)

    def calculate_income(self):
        """Income in SLE = yield (kg) x crop price per kg."""
        return round(self.yield_kg * self.crop.price_per_kg, 2)

    def __str__(self):
        return (f"{self.harvest_date}: {self.farmer.name} harvested "
                f"{self.yield_kg} kg of {self.crop.name} "
                f"-> SLE {self.calculate_income()} "
                f"[{self.crop.get_yield_status(self.yield_kg)}]")