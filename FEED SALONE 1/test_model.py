"""Quick test for the models. Run from the project root: python test_models.py"""
from models.farmer import Farmer, CooperativeFarmer
from models.crop import Crop, RiceCrop, CassavaCrop
from models.harvest import Harvest

f1 = Farmer("Aminata Kamara", "Bo", "+23276123456")
f2 = CooperativeFarmer("Mohamed Sesay", "Kenema", "077123456", "Kenema Growers")
print(f1.register())
print(f2.register())
print(f1.register())  # already registered
print("Total farmers:", Farmer.total_farmers())
print(f1)
print(f2)

rice = RiceCrop("NERICA")
cassava = CassavaCrop()
h1 = Harvest(f1, rice, 2200, "2026-11-20")
h2 = Harvest(f2, cassava, 3000)
for h in (h1, h2):
    print(h)

# --- checks ---
assert Farmer.total_farmers() == 2
assert Farmer.validate_phone("+23276123456") and not Farmer.validate_phone("12345")
assert h1.calculate_income() == 2200 * 12.0
assert "Excellent" in rice.get_yield_status(2200)
assert "Low" in cassava.get_yield_status(3000)
for bad in (lambda: Crop("x", 1), lambda: Farmer("A", "Bo", "123"),
            lambda: Harvest(f1, rice, -5)):
    try:
        bad()
    except (TypeError, ValueError) as e:
        print("Caught expected error:", e)
    else:
        raise AssertionError("expected an error")
try:
    f1.__phone
except AttributeError:
    print("Private __phone is hidden; use f1.phone ->", f1.phone)
print("ALL TESTS PASSED")