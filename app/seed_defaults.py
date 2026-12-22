"""Shared reference data (skills & Karnataka localities) auto-seeded on app startup."""

SKILLS = [
    ("Plumber", "ಪ್ಲಂಬರ್", "plumber", 650, 1100),
    ("Electrician", "ಎಲೆಕ್ಟ್ರಿಷಿಯನ್", "electrician", 700, 1200),
    ("Painter", "ಪೇಂಟರ್", "painter", 600, 1000),
    ("Carpenter", "ಬಡಗಿ", "carpenter", 700, 1200),
    ("Mason", "ಗಾರೆ ಕೆಲಸಗಾರ", "mason", 650, 1100),
    ("Cleaner", "ಸ್ವಚ್ಛತಾ ಕೆಲಸಗಾರ", "cleaner", 400, 700),
    ("Driver", "ಚಾಲಕ", "driver", 600, 1100),
    ("Gardener", "ತೋಟಗಾರ", "gardener", 450, 800),
    ("Helper / Labourer", "ಸಹಾಯಕ / ಕೂಲಿ", "helper", 450, 750),
    ("Welder", "ವೆಲ್ಡರ್", "welder", 700, 1250),
    ("Tiles Worker", "ಟೈಲ್ಸ್ ಕೆಲಸಗಾರ", "tiles", 700, 1200),
    ("AC / Appliance Tech", "ಎಸಿ ತಂತ್ರಜ್ಞ", "appliance", 750, 1400),
]

LOCATIONS = [
    ("Hebbal", "ಹೆಬ್ಬಾಳ", "Bengaluru North", "Bengaluru", 13.0358, 77.5970),
    ("Yelahanka", "ಯಲಹಂಕ", "Bengaluru North", "Bengaluru", 13.1007, 77.5963),
    ("Jakkur", "ಜಕ್ಕೂರು", "Bengaluru North", "Bengaluru", 13.0772, 77.6062),
    ("RT Nagar", "ಆರ್‌ಟಿ ನಗರ", "Bengaluru North", "Bengaluru", 13.0213, 77.5970),
    ("Mathikere", "ಮತ್ತೀಕೆರೆ", "Bengaluru North", "Bengaluru", 13.0324, 77.5579),
    ("Yeshwanthpur", "ಯಶವಂತಪುರ", "Bengaluru North", "Bengaluru", 13.0285, 77.5406),
    ("Malleshwaram", "ಮಲ್ಲೇಶ್ವರಂ", "Bengaluru North", "Bengaluru", 13.0031, 77.5643),
    ("Rajajinagar", "ರಾಜಾಜಿನಗರ", "Bengaluru West", "Bengaluru", 12.9982, 77.5530),
    ("Peenya", "ಪೀಣ್ಯ", "Bengaluru North", "Bengaluru", 13.0329, 77.5273),
    ("Indiranagar", "ಇಂದಿರಾನಗರ", "Bengaluru East", "Bengaluru", 12.9784, 77.6408),
    ("KR Puram", "ಕೆಆರ್ ಪುರಂ", "Bengaluru East", "Bengaluru", 13.0075, 77.6959),
    ("Whitefield", "ವೈಟ್‌ಫೀಲ್ಡ್", "Bengaluru East", "Bengaluru", 12.9698, 77.7500),
    ("Marathahalli", "ಮಾರತ್ತಹಳ್ಳಿ", "Bengaluru East", "Bengaluru", 12.9591, 77.6974),
    ("Koramangala", "ಕೋರಮಂಗಲ", "Bengaluru South", "Bengaluru", 12.9352, 77.6245),
    ("Jayanagar", "ಜಯನಗರ", "Bengaluru South", "Bengaluru", 12.9250, 77.5938),
    ("BTM Layout", "ಬಿಟಿಎಂ ಲೇಔಟ್", "Bengaluru South", "Bengaluru", 12.9166, 77.6101),
    ("Electronic City", "ಎಲೆಕ್ಟ್ರಾನಿಕ್ ಸಿಟಿ", "Anekal", "Bengaluru", 12.8399, 77.6770),
    ("Kengeri", "ಕೆಂಗೇರಿ", "Bengaluru South", "Bengaluru", 12.9081, 77.4857),
    ("Banashankari", "ಬನಶಂಕರಿ", "Bengaluru South", "Bengaluru", 12.9255, 77.5468),
    ("HSR Layout", "ಎಚ್‌ಎಸ್‌ಆರ್ ಲೇಔಟ್", "Bengaluru South", "Bengaluru", 12.9121, 77.6446),
    ("Vijayanagar", "ವಿಜಯನಗರ", "Bengaluru West", "Bengaluru", 12.9719, 77.5302),
    ("Banaswadi", "ಬಾಣಸವಾಡಿ", "Bengaluru East", "Bengaluru", 13.0124, 77.6512),
    ("Kuvempunagar", "ಕುವೆಂಪುನಗರ", "Mysuru", "Mysuru", 12.2852, 76.6251),
    ("Vijayanagar Mysuru", "ವಿಜಯನಗರ ಮೈಸೂರು", "Mysuru", "Mysuru", 12.3324, 76.6119),
    ("Hebbal Mysuru", "ಹೆಬ್ಬಾಳ ಮೈಸೂರು", "Mysuru", "Mysuru", 12.3532, 76.6114),
    ("Nanjangud", "ನಂಜನಗೂಡು", "Nanjangud", "Mysuru", 12.1190, 76.6820),
    ("Kadri", "ಕದ್ರಿ", "Mangaluru", "Dakshina Kannada", 12.8886, 74.8558),
    ("Surathkal", "ಸುರತ್ಕಲ್", "Mangaluru", "Dakshina Kannada", 13.0108, 74.7943),
    ("Vidyanagar Hubballi", "ವಿದ್ಯಾನಗರ ಹುಬ್ಬಳ್ಳಿ", "Hubballi", "Dharwad", 15.3647, 75.1240),
    ("Gokul Road", "ಗೋಕುಲ್ ರಸ್ತೆ", "Hubballi", "Dharwad", 15.3522, 75.0955),
    ("Saptapur", "ಸಪ್ತಾಪುರ", "Dharwad", "Dharwad", 15.4589, 75.0078),
    ("Tilakwadi", "ತಿಲಕವಾಡಿ", "Belagavi", "Belagavi", 15.8390, 74.5041),
    ("Shivamogga Town", "ಶಿವಮೊಗ್ಗ ನಗರ", "Shivamogga", "Shivamogga", 13.9299, 75.5681),
    ("Tumakuru Town", "ತುಮಕೂರು ನಗರ", "Tumakuru", "Tumakuru", 13.3379, 77.1173),
    ("Devanahalli", "ದೇವನಹಳ್ಳಿ", "Devanahalli", "Bengaluru Rural", 13.2473, 77.7124),
]

DISTRICT_CENTERS = {
    "Bengaluru": (12.9716, 77.5946),
    "Bengaluru Rural": (13.2473, 77.7124),
    "Mysuru": (12.2958, 76.6394),
    "Dakshina Kannada": (12.9141, 74.8560),
    "Dharwad": (15.3647, 75.1240),
    "Belagavi": (15.8497, 74.4977),
    "Shivamogga": (13.9299, 75.5681),
    "Tumakuru": (13.3409, 77.1010),
}


def ensure_reference_data() -> None:
    """Insert default skills and Karnataka localities if missing (idempotent)."""
    from app.extensions import db
    from app.models import Location, Skill

    changed = False
    if Skill.query.count() == 0:
        for name_en, name_kn, icon, lo, hi in SKILLS:
            db.session.add(
                Skill(
                    name_en=name_en,
                    name_kn=name_kn,
                    icon=icon,
                    typical_min_wage=lo,
                    typical_max_wage=hi,
                    is_active=True,
                )
            )
        changed = True

    if Location.query.count() == 0:
        for area, area_kn, taluk, district, lat, lng in LOCATIONS:
            db.session.add(
                Location(
                    area_name=area,
                    area_name_kn=area_kn,
                    taluk=taluk,
                    district=district,
                    latitude=lat,
                    longitude=lng,
                )
            )
        changed = True

    if changed:
        db.session.commit()


def resolve_or_create_location(location_id_raw: str | None, custom_area: str | None, custom_district: str | None):
    """Return an existing Location or create one when the user picks 'Other'."""
    from app.extensions import db
    from app.models import Location
    from app.services.validators import clean_text, parse_positive_int

    if location_id_raw == "other":
        area = clean_text(custom_area, 100)
        district = clean_text(custom_district, 80) or "Bengaluru"
        if len(area) < 2:
            return None, "Please type your locality / village name."
        existing = Location.query.filter(
            db.func.lower(Location.area_name) == area.lower(),
            db.func.lower(Location.district) == district.lower(),
        ).first()
        if existing:
            return existing, None
        lat, lng = DISTRICT_CENTERS.get(district, (12.9716, 77.5946))
        loc = Location(
            area_name=area,
            area_name_kn=area,
            taluk=district,
            district=district,
            latitude=lat,
            longitude=lng,
        )
        db.session.add(loc)
        db.session.flush()
        return loc, None

    loc_id = parse_positive_int(location_id_raw, 1, 100000)
    if not loc_id:
        return None, "Please choose your locality."
    loc = db.session.get(Location, loc_id)
    if not loc:
        return None, "Please choose a valid locality from the list."
    return loc, None
