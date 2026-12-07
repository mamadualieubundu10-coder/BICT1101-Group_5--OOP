"""Farmer models for the Feed Salone Crop Yield System."""
import re


class Farmer:
    """Parent class: a farmer who can be registered in the system."""

    _total_farmers = 0  # class attribute shared by all farmers

    def __init__(self, name, district, phone):
        self.name = name
        self.district = district
        self.__phone = None            # private attribute (name-mangled)
        self.phone = phone             # goes through the validated setter
        self._registered = False

    # ---------- Encapsulation: getter/setter for the private phone ----------
    @property
    def phone(self):
        """Getter for the private phone number."""
        return self.__phone

    @phone.setter
    def phone(self, value):
        """Setter: only stores a valid Sierra Leone phone number."""
        if not Farmer.validate_phone(value):
            raise ValueError(
                f"Invalid phone number: {value!r}. "
                "Use +232XXXXXXXX or 0XXXXXXXX."
            )
        self.__phone = Farmer._normalise_phone(value)

    # ---------- Instance method ----------
    def register(self):
        """Register this farmer (only counts once)."""
        if self._registered:
            return f"{self.name} is already registered."
        self._registered = True
        Farmer._total_farmers += 1
        return f"{self.name} from {self.district} registered successfully."

    # ---------- Class method ----------
    @classmethod
    def total_farmers(cls):
        """Return how many farmers have been registered."""
        return cls._total_farmers

    # ---------- Static methods ----------
    @staticmethod
    def _normalise_phone(phone):
        """Remove spaces, dashes and brackets from a phone number."""
        return re.sub(r"[\s\-()]", "", str(phone))

    @staticmethod
    def validate_phone(phone):
        """Return True for +232/232/0 followed by 8 digits."""
        return re.fullmatch(r"(?:\+232|232|0)\d{8}",
                            Farmer._normalise_phone(phone)) is not None

    # ---------- Polymorphism-friendly method ----------
    def describe(self):
        return f"Farmer {self.name} ({self.district})"

    def __str__(self):
        return self.describe()


class CooperativeFarmer(Farmer):
    """Child class (single inheritance): a farmer in a cooperative."""

    def __init__(self, name, district, phone, cooperative):
        super().__init__(name, district, phone)
        self.cooperative = cooperative

    def describe(self):  # method overriding
        return f"{super().describe()} - Cooperative: {self.cooperative}"