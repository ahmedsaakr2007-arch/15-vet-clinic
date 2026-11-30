"""Pure business rules of PawsCare (no database here, so they are easy to test).

Rules R1-R20 live next to the code that enforces them:
  R1  an appointment must sit inside clinic hours (Mon-Sat 08:00-18:00) and cannot overlap another one on the same vet or room
  R2  an appointment starts in the future on a 15-minute grid and lasts as long as its type
  R3  one pet cannot be booked twice at the same time
  R4  status flow: booked > checked_in > in_progress > completed; a cancel under 4 hours before start is a late cancel; no_show only after the start time
  R5  a vaccine must fit the species; the next due date is given date + the vaccine interval; the same vaccine cannot be given twice within 14 days
  R6  vaccine status: current, due soon (30 days) or overdue
  R7  a dose is mg per kg of the latest weight; the amount is checked against the medication dose range (+-25%)
  R8  a refill needs an active prescription with refills left, not controlled, and at least 80% of the days used
  R9  stock never goes below 0; a controlled medication can only be given by a vet; low stock flag at the reorder level
  R10 a medication whose name matches a pet allergy is blocked
  R11 a SOAP note can be signed only with all four parts and a weight; a signed note is locked
  R12 an invoice is lines + 14% tax; a paid invoice is locked; only an admin voids
  R13 an invoice is paid in full with one method
  R14 a lab value outside the reference range is flagged low or high
  R15 one active application per pet and person, at most 3 active per person, only for an available pet
  R16 approving an application puts the pet on pending and puts other applications on hold
  R17 the adoption fee depends on age (puppy or kitten +25%, senior -30%) and neutered status
  R18 compatibility warnings: kids, dogs, cats, yard, energy; each adds to the review notes
  R19 a person fosters at most 2 pets; only a shelter pet that is not adopted can be fostered
  R20 boarding needs current core vaccines, a free kennel of the right size, and the checkout creates an invoice (nights x rate)
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

OPEN_HOUR = 8
CLOSE_HOUR = 18
GRID = 15
LATE_CANCEL_HOURS = 4
TAX_RATE = 0.14
SOON_DAYS = 30
STAGES = ["submitted", "screening", "home_check", "approved", "completed"]
STATUS_FLOW = {"booked": ["checked_in", "cancelled", "no_show"], "checked_in": ["in_progress", "cancelled"], "in_progress": ["completed"], "completed": [], "cancelled": [], "no_show": []}
SPECIES = ["dog", "cat", "rabbit", "bird", "other"]
SIZE_ORDER = {"small": 0, "medium": 1, "large": 2}


def now() -> datetime:
    return datetime.now()


def stamp(dt: datetime | None = None) -> str:
    return (dt or now()).strftime("%Y-%m-%d %H:%M:%S")


def today() -> date:
    return date.today()


def parse(text: str) -> datetime:
    t = str(text)
    if len(t) > 16:
        return datetime.strptime(t[:19], "%Y-%m-%d %H:%M:%S")
    if len(t) > 10:
        return datetime.strptime(t[:16], "%Y-%m-%d %H:%M")
    return datetime.strptime(t[:10], "%Y-%m-%d")


def pday(text: str) -> date:
    return datetime.strptime(str(text)[:10], "%Y-%m-%d").date()


def age_years(birth: str, ref: date | None = None) -> float:
    return round(((ref or today()) - pday(birth)).days / 365.25, 1)


def age_label(birth: str) -> str:
    d = (today() - pday(birth)).days
    if d < 60:
        return f"{d} d"
    if d < 730:
        return f"{d // 30} mo"
    return f"{d // 365} y"


def life_stage(species: str, birth: str) -> str:
    y = age_years(birth)
    senior = {"dog": 8, "cat": 10, "rabbit": 6, "bird": 10}.get(species, 8)
    if y < 1:
        return "baby"
    if y >= senior:
        return "senior"
    return "adult"


def in_hours(start: datetime, end: datetime) -> bool:
    """R1."""
    if start.weekday() == 6 or start.date() != end.date():
        return False
    return start.hour >= OPEN_HOUR and (end.hour < CLOSE_HOUR or (end.hour == CLOSE_HOUR and end.minute == 0))


def on_grid(start: datetime) -> bool:
    """R2."""
    return start.minute % GRID == 0 and start.second == 0


def overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end


def vaccine_status(next_due: str, ref: date | None = None) -> str:
    """R6."""
    d = (pday(next_due) - (ref or today())).days
    if d < 0:
        return "overdue"
    if d <= SOON_DAYS:
        return "due_soon"
    return "current"


def money(x: float) -> float:
    return round(x + 1e-9, 2)


def tax_of(subtotal: float) -> float:
    return money(subtotal * TAX_RATE)


def dose_mg(mg_per_kg: float, kg: float) -> float:
    """R7."""
    return round(mg_per_kg * kg, 1)


def dose_ok(given: float, mg_per_kg: float, kg: float) -> bool:
    ref = mg_per_kg * kg
    return ref * 0.75 <= given <= ref * 1.25


def lab_flag(value: float, low: float, high: float) -> str:
    """R14."""
    if value < low:
        return "low"
    if value > high:
        return "high"
    return "normal"


def adoption_fee(base: float, species: str, birth: str, neutered: bool) -> float:
    """R17."""
    stage = life_stage(species, birth)
    fee = base
    if stage == "baby":
        fee *= 1.25
    elif stage == "senior":
        fee *= 0.7
    if not neutered:
        fee += 40
    return money(fee)


def compat(listing: dict, home: dict) -> list[str]:
    """R18: warnings when the home does not match the pet profile."""
    out: list[str] = []
    if home.get("home_kids") and not listing.get("good_kids"):
        out.append("not recommended with kids")
    if home.get("home_dogs") and not listing.get("good_dogs"):
        out.append("not recommended with other dogs")
    if home.get("home_cats") and not listing.get("good_cats"):
        out.append("not recommended with cats")
    if listing.get("needs_yard") and not home.get("yard"):
        out.append("needs a yard")
    if listing.get("energy") == "high" and home.get("home_type") == "flat":
        out.append("high energy in a flat")
    return out


def fit_score(listing: dict, home: dict) -> int:
    return max(0, 100 - 20 * len(compat(listing, home)))


def nights(check_in: str, check_out: str) -> int:
    return (pday(check_out) - pday(check_in)).days


def next_slots(day: date, minutes: int, busy: list[tuple[datetime, datetime]], after: datetime | None = None) -> list[str]:
    """Free start times on a day for one resource."""
    out: list[str] = []
    t = datetime(day.year, day.month, day.day, OPEN_HOUR)
    end_day = datetime(day.year, day.month, day.day, CLOSE_HOUR)
    while t + timedelta(minutes=minutes) <= end_day:
        e = t + timedelta(minutes=minutes)
        if (after is None or t > after) and not any(overlaps(t, e, b0, b1) for b0, b1 in busy):
            out.append(t.strftime("%H:%M"))
        t += timedelta(minutes=GRID)
    return out
