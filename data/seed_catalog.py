"""Static catalog for the PawsCare demo data."""

# code, name, minutes, color (ezyVet-style appointment type colors), price
APPT_TYPES = [
    ("consult", "Consultation", 30, "#2E86DE", 350.0), ("vaccine", "Vaccination", 15, "#26A65B", 220.0), ("checkup", "Wellness exam", 30, "#17A2B8", 400.0),
    ("dental", "Dental cleaning", 60, "#8E44AD", 1500.0), ("surgery", "Surgery", 90, "#D63031", 4200.0), ("followup", "Recheck", 15, "#F39C12", 150.0),
    ("groom", "Grooming", 45, "#E84393", 300.0), ("emergency", "Emergency", 45, "#B71C1C", 900.0),
]
# name, species, core, interval days, price
VACCINES = [
    ("Rabies", "dog,cat", 1, 365, 250.0), ("DHPP", "dog", 1, 365, 320.0), ("Bordetella", "dog", 0, 180, 200.0), ("Leptospirosis", "dog", 0, 365, 260.0),
    ("FVRCP", "cat", 1, 365, 300.0), ("FeLV", "cat", 0, 365, 280.0), ("Myxomatosis", "rabbit", 1, 365, 240.0), ("RHDV2", "rabbit", 1, 365, 240.0),
]
# name, form, species, mg/kg, unit mg, stock, reorder, price, controlled
MEDS = [
    ("Amoxicillin 250 mg", "tablet", "dog,cat", 12.5, 250, 240, 40, 6.0, 0), ("Meloxicam 1.5 mg", "tablet", "dog", 0.1, 1.5, 120, 30, 9.0, 0),
    ("Metronidazole 250 mg", "tablet", "dog,cat", 15, 250, 18, 30, 5.0, 0), ("Prednisolone 5 mg", "tablet", "dog,cat", 0.5, 5, 90, 25, 4.0, 0),
    ("Cephalexin 500 mg", "capsule", "dog,cat", 22, 500, 150, 30, 8.0, 0), ("Gabapentin 100 mg", "capsule", "dog,cat", 10, 100, 60, 20, 12.0, 1),
    ("Tramadol 50 mg", "tablet", "dog", 3, 50, 45, 20, 14.0, 1), ("Famotidine 10 mg", "tablet", "dog,cat", 0.5, 10, 100, 20, 3.0, 0),
    ("Enrofloxacin 50 mg", "tablet", "dog,cat,rabbit", 5, 50, 70, 20, 10.0, 0), ("Fenbendazole 150 mg", "tablet", "dog,cat,rabbit", 50, 150, 12, 25, 7.0, 0),
]
# code, name, unit, low, high, price
LABS = [
    ("ALT", "ALT (liver)", "U/L", 10, 100, 180.0), ("CREA", "Creatinine (kidney)", "mg/dL", 0.5, 1.8, 180.0), ("GLU", "Glucose", "mg/dL", 70, 143, 120.0),
    ("WBC", "White blood cells", "x10^9/L", 5.5, 16.9, 160.0), ("HCT", "Hematocrit", "%", 37, 55, 140.0), ("T4", "Thyroid T4", "ug/dL", 1.0, 4.0, 320.0),
]
SERVICES = [("Microchip implant", "procedure", 450.0), ("Nail trim", "grooming", 90.0), ("X-ray", "imaging", 700.0), ("Ultrasound", "imaging", 950.0), ("Health certificate", "paperwork", 250.0), ("Euthanasia and aftercare", "procedure", 800.0)]
# code, size, species, nightly rate
KENNELS = [("S1", "small", "cat,rabbit,dog", 140.0), ("S2", "small", "cat,rabbit,dog", 140.0), ("S3", "small", "cat,rabbit", 140.0), ("M1", "medium", "dog,cat", 200.0), ("M2", "medium", "dog,cat", 200.0), ("L1", "large", "dog", 280.0), ("L2", "large", "dog", 280.0)]
# name, kids, dogs, cats, home type, yard
OWNERS = [("Nour El-Din", 1, 0, 0, "house", 1), ("Hana Mostafa", 0, 1, 0, "flat", 0), ("Youssef Samir", 1, 1, 1, "house", 1), ("Dalia Farouk", 0, 0, 1, "flat", 0), ("Tamer Ashraf", 0, 0, 0, "flat", 0),
          ("Rania Khaled", 1, 0, 0, "house", 1), ("Mostafa Gaber", 0, 1, 1, "house", 1), ("Heba Ismail", 0, 0, 0, "house", 1), ("Sherif Wahba", 1, 0, 0, "flat", 0), ("Mariam Zaki", 0, 0, 1, "flat", 0),
          ("Adel Fouad", 0, 1, 0, "house", 1), ("Reem Tawfik", 1, 1, 0, "house", 1)]
PET_NAMES = [("Biscuit", "dog"), ("Luna", "cat"), ("Max", "dog"), ("Cleo", "cat"), ("Rocky", "dog"), ("Mimi", "cat"), ("Coco", "rabbit"), ("Simba", "cat"), ("Bella", "dog"), ("Oreo", "cat"), ("Buddy", "dog"), ("Nala", "cat"),
             ("Zeus", "dog"), ("Lola", "dog"), ("Pepper", "rabbit"), ("Shadow", "cat"), ("Toby", "dog"), ("Daisy", "dog"), ("Milo", "cat"), ("Ginger", "cat"), ("Bruno", "dog"), ("Chloe", "cat"), ("Archie", "dog"), ("Tiger", "cat"),
             ("Hazel", "dog"), ("Snowy", "rabbit"), ("Rex", "dog"), ("Fluffy", "cat"), ("Sandy", "dog"), ("Leo", "cat"), ("Maya", "dog"), ("Felix", "cat"), ("Sky", "bird"), ("Jack", "dog"), ("Misty", "cat"), ("Charlie", "dog")]
BREEDS = {"dog": ["Labrador", "German Shepherd", "Golden Retriever", "Beagle", "Baladi mix", "Husky", "Poodle", "Rottweiler"], "cat": ["Domestic shorthair", "Persian", "Siamese", "Baladi mix", "Maine Coon", "British Shorthair"],
          "rabbit": ["Holland Lop", "Mini Rex", "Dutch"], "bird": ["Cockatiel", "Budgie"], "other": ["Mixed"]}
DIAGNOSES = [("Otitis externa", 0), ("Gastroenteritis", 0), ("Dermatitis", 0), ("Osteoarthritis", 1), ("Dental disease grade 2", 0), ("Upper respiratory infection", 0), ("Healthy, routine exam", 0), ("Obesity", 1), ("Urinary tract infection", 0), ("Ear mites", 0)]
# name, species, breed, sex, age days, size, energy, kids, dogs, cats, yard, base fee, headline, neutered, status
SHELTER = [
    ("Rusty", "dog", "Baladi mix", "M", 900, "medium", "high", 1, 1, 0, 1, 300.0, "Ball chaser who loves long walks", 1, "available"),
    ("Snow", "cat", "Domestic shorthair", "F", 400, "small", "low", 1, 0, 1, 0, 150.0, "A lap cat with a soft purr", 1, "available"),
    ("Ziggy", "dog", "Beagle", "M", 180, "small", "high", 1, 1, 1, 1, 350.0, "Puppy full of curiosity", 0, "available"),
    ("Olive", "cat", "Siamese", "F", 2900, "small", "low", 0, 0, 1, 0, 150.0, "Gentle senior looking for quiet days", 1, "available"),
    ("Thor", "dog", "German Shepherd", "M", 1300, "large", "high", 0, 0, 0, 1, 400.0, "Loyal and smart, needs a job", 1, "available"),
    ("Poppy", "rabbit", "Mini Rex", "F", 500, "small", "medium", 1, 0, 1, 0, 100.0, "Chatty bunny who loves herbs", 1, "available"),
    ("Mango", "cat", "Domestic shorthair", "M", 90, "small", "high", 1, 1, 1, 0, 150.0, "Kitten with endless zoomies", 0, "available"),
    ("Bear", "dog", "Labrador", "M", 3300, "large", "low", 1, 1, 1, 1, 300.0, "Sweet old gentleman", 1, "available"),
    ("Daisy", "dog", "Poodle", "F", 700, "small", "medium", 1, 1, 0, 0, 350.0, "Smart and cuddly", 1, "available"),
    ("Smokey", "cat", "Baladi mix", "M", 1100, "small", "medium", 0, 0, 0, 0, 150.0, "Independent but loving", 1, "fostered"),
    ("Pearl", "dog", "Husky", "F", 60, "medium", "high", 1, 1, 0, 1, 450.0, "Tiny snow puppy just in", 0, "intake"),
    ("Tux", "cat", "British Shorthair", "M", 1500, "small", "low", 1, 0, 1, 0, 180.0, "Needs a medical check first", 1, "medical_hold"),
]
STORIES = [
    "{n} was found by the roadside and has been with our team for a few weeks. Healthy, vaccinated and ready to learn the rules of a new home.",
    "{n} came in from a family who could not keep a pet any more. Loves attention, eats well and is used to people.",
    "{n} is playful in the morning and calm in the evening. A patient owner who likes routine would be a perfect match.",
    "Our vets checked {n} from nose to tail. Good with strangers, great on a leash or in a carrier.",
]
