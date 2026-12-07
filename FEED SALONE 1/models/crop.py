"""Crop models for the Feed Salone Crop Yield System."""
from abc import ABC, abstractmethod


class Crop(ABC):
    """Abstract base class for all crops."""

    def __init__(self, name, price_per_kg):
        self.name = name
        self._price_per_kg = 0.0
        self.price_per_kg = price_per_kg   # validated setter

    @property
    def price_per_kg(self):
        return self._price_per_kg

    @price_per_kg.setter
    def price_per_kg(self, value):
        if value <= 0:
            raise ValueError("Price per kg must be greater than zero.")
        self._price_per_kg = float(value)

    @abstractmethod
    def get_yield_status(self, yield_kg):
        """Return a status text for a harvest of yield_kg."""

    def __str__(self):
        return f"{self.name} (SLE {self.price_per_kg}/kg)"


class RiceCrop(Crop):
    """Hierarchical inheritance: Rice is a Crop."""

    TARGET_KG = 2000          # sample benchmark per harvest, adjust as needed

    def __init__(self, variety="Local Rice", price_per_kg=12.0):
        super().__init__("Rice", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - rice target reached"
        if ratio >= 0.7:
            return "Good - close to the rice target"
        return "Low - rice yield below 70% of target"


class CassavaCrop(Crop):
    """Hierarchical inheritance: Cassava is a Crop."""

    TARGET_KG = 8000          # sample benchmark per harvest, adjust as needed

    def __init__(self, variety="Local Cassava", price_per_kg=3.5):
        super().__init__("Cassava", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - cassava target reached"
        if ratio >= 0.6:
            return "Good - close to the cassava target"
        return "Low - cassava yield below 60% of target"

class GroundnutCrop(Crop):
    """Hierarchical inheritance: Groundnut is a Crop."""

    TARGET_KG = 1200          # sample benchmark per harvest

    def __init__(self, variety="Local Groundnut", price_per_kg=15.0):
        super().__init__("Groundnut", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - groundnut target reached"
        if ratio >= 0.7:
            return "Good - close to the groundnut target"
        return "Low - groundnut yield below 70% of target"


class SweetPotatoCrop(Crop):
    """Hierarchical inheritance: Sweet potato is a Crop."""

    TARGET_KG = 6000          # sample benchmark per harvest

    def __init__(self, variety="Local Sweet Potato", price_per_kg=4.0):
        super().__init__("Sweet Potato", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - sweet potato target reached"
        if ratio >= 0.6:
            return "Good - close to the sweet potato target"
        return "Low - sweet potato yield below 60% of target"


class OnionCrop(Crop):
    """Hierarchical inheritance: Onion is a Crop."""

    TARGET_KG = 5000          # sample benchmark per harvest

    def __init__(self, variety="Local Onion", price_per_kg=10.0):
        super().__init__("Onion", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - onion target reached"
        if ratio >= 0.75:
            return "Good - close to the onion target"
        return "Low - onion yield below 75% of target"


class PepperCrop(Crop):
    """Hierarchical inheritance: Pepper is a Crop."""

    TARGET_KG = 800           # sample benchmark per harvest

    def __init__(self, variety="Hot Pepper", price_per_kg=20.0):
        super().__init__("Pepper", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - pepper target reached"
        if ratio >= 0.65:
            return "Good - close to the pepper target"
        return "Low - pepper yield below 65% of target"


class OkraCrop(Crop):
    """Hierarchical inheritance: Okra is a Crop."""

    TARGET_KG = 1500          # sample benchmark per harvest

    def __init__(self, variety="Local Okra", price_per_kg=8.0):
        super().__init__("Okra", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - okra target reached"
        if ratio >= 0.7:
            return "Good - close to the okra target"
        return "Low - okra yield below 70% of target"

class GroundnutCrop(Crop):
    """Hierarchical inheritance: Groundnut is a Crop."""

    TARGET_KG = 1200          # sample benchmark per harvest

    def __init__(self, variety="Local Groundnut", price_per_kg=15.0):
        super().__init__("Groundnut", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - groundnut target reached"
        if ratio >= 0.7:
            return "Good - close to the groundnut target"
        return "Low - groundnut yield below 70% of target"


class SweetPotatoCrop(Crop):
    """Hierarchical inheritance: Sweet potato is a Crop."""

    TARGET_KG = 6000          # sample benchmark per harvest

    def __init__(self, variety="Local Sweet Potato", price_per_kg=4.0):
        super().__init__("Sweet Potato", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - sweet potato target reached"
        if ratio >= 0.6:
            return "Good - close to the sweet potato target"
        return "Low - sweet potato yield below 60% of target"


class OnionCrop(Crop):
    """Hierarchical inheritance: Onion is a Crop."""

    TARGET_KG = 5000          # sample benchmark per harvest

    def __init__(self, variety="Local Onion", price_per_kg=10.0):
        super().__init__("Onion", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - onion target reached"
        if ratio >= 0.75:
            return "Good - close to the onion target"
        return "Low - onion yield below 75% of target"


class PepperCrop(Crop):
    """Hierarchical inheritance: Pepper is a Crop."""

    TARGET_KG = 800           # sample benchmark per harvest

    def __init__(self, variety="Hot Pepper", price_per_kg=20.0):
        super().__init__("Pepper", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - pepper target reached"
        if ratio >= 0.65:
            return "Good - close to the pepper target"
        return "Low - pepper yield below 65% of target"


class OkraCrop(Crop):
    """Hierarchical inheritance: Okra is a Crop."""

    TARGET_KG = 1500          # sample benchmark per harvest

    def __init__(self, variety="Local Okra", price_per_kg=8.0):
        super().__init__("Okra", price_per_kg)
        self.variety = variety

    def get_yield_status(self, yield_kg):
        ratio = yield_kg / self.TARGET_KG
        if ratio >= 1:
            return "Excellent - okra target reached"
        if ratio >= 0.7:
            return "Good - close to the okra target"
        return "Low - okra yield below 70% of target"

class MaizeCrop(Crop):
        TARGET_KG = 3000  # sample value, replace with a real benchmark

        def __init__(self, variety="Local Maize", price_per_kg=6.0):
            super().__init__("Maize", price_per_kg)
            self.variety = variety

        def get_yield_status(self, yield_kg):
            ratio = yield_kg / self.TARGET_KG
            if ratio >= 1:
                return "Excellent - maize target reached"
            if ratio >= 0.65:
                return "Good - close to the maize target"
            return "Low - maize yield below 65% of target"