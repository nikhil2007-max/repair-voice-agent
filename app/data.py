"""Mock data only. No real names or phone numbers."""

VISIT_DATE = "2026-12-30"
SLOTS = {"S1": "09:00-11:00", "S2": "11:00-13:00", "S3": "14:00-16:00", "S4": "16:00-18:00"}
TECHNICIANS = {"T1": "Ravi", "T2": "Imran", "T3": "Sunita"}

# id: (name, technician, slot). 10 visits, 12 slots.
VISITS = {
    "C01": ("Asha", "T1", "S1"), "C02": ("Bharat", "T2", "S1"), "C03": ("Charu", "T3", "S1"),
    "C04": ("Deepak", "T1", "S2"), "C05": ("Esha", "T2", "S2"), "C06": ("Farhan", "T3", "S2"),
    "C07": ("Gita", "T1", "S3"), "C08": ("Harish", "T2", "S3"),
    "C09": ("Isha", "T1", "S4"), "C10": ("Jatin", "T2", "S4"),
}

# id: (name, preferred slot or None, priority: lower is served first)
WAITLIST = {
    "W01": ("Kiran", "S2", 1), "W02": ("Lata", None, 2),
    "W03": ("Manoj", "S4", 3), "W04": ("Neha", "S1", 4),
}

# Scripted behaviour. keys: one entry per dial attempt / key press (None = no answer).
SCRIPT = {
    "C01": {"keys": ["7", "7"], "replies": []},
    "C02": {"keys": [None, None], "replies": []},
    "C03": {"keys": ["1"], "replies": ["Actually, I will not be home"]},
    "C04": {"keys": ["3"], "replies": [
        "My fridge is not cooling. Near Hanuman temple. Come sometime after lunch, maybe"]},
    "C05": {"keys": ["3"], "replies": [
        "Washing machine is not spinning. Opposite City Hospital. Come at 9 am",
        "Okay, 4 pm then"]},
    "C06": {"keys": ["1"], "replies": ["There is a burning smell from my AC"]},
    "C07": {"keys": ["1"], "replies": [
        "Microwave is not heating. Behind the post office. 2 pm is fine",
        "How much will the repair cost?"]},
    "C08": {"keys": ["1"], "replies": ["Do not call me again"]},
    "C09": {"keys": ["1"], "replies": [
        "AC thanda nahi kar raha. SBI bank ke paas. Shaam 4 baje aana"]},
    "C10": {"keys": ["2"], "replies": []},
    "W01": {"keys": ["1"], "replies": []},
    "W02": {"keys": [None, None], "replies": []},
    "W03": {"keys": ["1"], "replies": []},
    "W04": {"keys": ["2"], "replies": []},
}
