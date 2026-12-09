"""Demo data for PawsCare: clinic staff, pet parents, patients, a shelter with adoptables, a month of history."""

from __future__ import annotations

import os
import random
import sys
from datetime import date, datetime, timedelta

from data.database import Database
from data.seed_catalog import (APPT_TYPES, BREEDS, DIAGNOSES, KENNELS, LABS, MEDS, OWNERS, PET_NAMES, SERVICES, SHELTER, STORIES, VACCINES)
from logic import core
from logic.exceptions import ValidationError  # noqa: E402
from logic.hub import PawsCareHub

MESSAGES = ["Hi, Biscuit is scratching his ears a lot. Can we book something this week?", "Thank you for the reminder, we will come on Saturday.", "Is it fine to give the tablet with food?", "She is eating well again, thank you doctor!"]



SKIPPED: list[str] = []


def skip(step: str, exc: Exception) -> None:
    """A demo step the business rules refused is fine to skip. Anything else is a bug, so re-raise it."""
    if not isinstance(exc, ValidationError):
        raise exc
    SKIPPED.append(step + ": " + str(exc))


def report_skips() -> None:
    if SKIPPED:
        print("seed: " + str(len(SKIPPED)) + " demo step(s) skipped by the business rules")
        for line in SKIPPED[:5]:
            print("  - " + line)

def seed(path: str) -> None:
    if os.path.exists(path):
        os.remove(path)
    db = Database(path)
    db.init_schema()
    rnd = random.Random(15)
    today = date.today()
    ts = core.stamp
    for k, v in (("clinic_name", "PawsCare Veterinary Clinic"), ("phone", "+20 2 5555 0100"), ("address", "12 Garden Street, Cairo")):
        db.insert("settings", {"key": k, "value": v})
    staff = [("Dr. Layla Hassan", "vet", "Chief veterinarian", "#0482B4"), ("Dr. Omar Nabil", "vet", "Surgeon", "#7A3FB5"), ("Dr. Mina Fathy", "vet", "Exotics and dentistry", "#1C8C5E"),
             ("Salma Reda", "reception", "Front desk", "#D9822B"), ("Karim Adel", "admin", "Practice and shelter manager", "#6504B5")]
    ids: dict[str, int] = {}
    for n, r, t, c in staff:
        ids[n] = db.insert("users", {"name": n, "role": r, "title": t, "color": c, "email": n.split()[-1].lower() + "@pawscare.example", "phone": "+20 100 %07d" % rnd.randint(1000000, 9999999), "created": ts()})
    vets = [ids["Dr. Layla Hassan"], ids["Dr. Omar Nabil"], ids["Dr. Mina Fathy"]]
    res = []
    for i, n in enumerate(["Dr. Layla Hassan", "Dr. Omar Nabil", "Dr. Mina Fathy"]):
        res.append(db.insert("resources", {"name": n, "kind": "vet", "user_id": ids[n], "color": staff[i][3]}))
    for n in ("Exam room 1", "Surgery suite", "Dental room"):
        res.append(db.insert("resources", {"name": n, "kind": "room", "color": "#4D4751"}))
    types = {}
    for code, name, mins, color, price in APPT_TYPES:
        types[code] = db.insert("appointment_types", {"code": code, "name": name, "minutes": mins, "color": color, "price": price})
    vac = {}
    for name, sp, core_, days, price in VACCINES:
        vac[name] = (db.insert("vaccines", {"name": name, "species": sp, "core": core_, "interval_days": days, "price": price}), sp, days)
    meds = {}
    for name, form, sp, dpk, unit, stock, lvl, price, ctrl in MEDS:
        meds[name] = db.insert("medications", {"name": name, "form": form, "species": sp, "dose_mg_per_kg": dpk, "unit_mg": unit, "stock": stock, "reorder_level": lvl, "price": price, "controlled": ctrl})
    tests = {}
    for code, name, unit, lo, hi, price in LABS:
        tests[code] = (db.insert("lab_tests", {"code": code, "name": name, "unit": unit, "low": lo, "high": hi, "price": price}), lo, hi)
    for n, c, p in SERVICES:
        db.insert("services", {"name": n, "category": c, "price": p})
    for code, size, sp, rate in KENNELS:
        db.insert("kennels", {"code": code, "size": size, "species": sp, "rate": rate})
    owners = []
    for i, (n, kids, dogs, cats, home, yard) in enumerate(OWNERS):
        owners.append(db.insert("users", {"name": n, "role": "owner", "email": n.split()[0].lower() + "@mail.example", "phone": "+20 111 %07d" % rnd.randint(1000000, 9999999), "home_kids": kids, "home_dogs": dogs, "home_cats": cats, "home_type": home, "yard": yard, "created": ts()}))
    # client pets
    pets: list[int] = []
    for i, (name, sp) in enumerate(PET_NAMES):
        owner = owners[i % len(owners)]
        birth = today - timedelta(days=rnd.randint(120, 5000 if sp != "rabbit" else 2500))
        allergies = "penicillin" if i % 9 == 4 else ""
        pid = db.insert("pets", {"owner_id": owner, "name": name, "species": sp, "breed": rnd.choice(BREEDS[sp]), "sex": rnd.choice("MF"), "birth_date": birth.isoformat(), "color": rnd.choice(["brown", "black", "white", "grey", "ginger", "spotted"]),
                                 "microchip": "9410%011d" % rnd.randint(0, 10**11), "neutered": rnd.randint(0, 1), "allergies": allergies, "size": "large" if sp == "dog" and i % 3 == 0 else ("small" if sp in ("cat", "rabbit") else "medium"), "created": ts()})
        pets.append(pid)
        kg = {"dog": rnd.uniform(6, 32), "cat": rnd.uniform(3, 6), "rabbit": rnd.uniform(1.2, 2.6), "bird": 0.4, "other": 1.0}[sp]
        for m in range(5, -1, -1):
            db.insert("weights", {"pet_id": pid, "on_date": (today - timedelta(days=m * 45)).isoformat(), "kg": round(kg + rnd.uniform(-0.4, 0.4) * (6 - m) / 3, 2)})
    # vaccinations, with some overdue and some soon
    for i, pid in enumerate(pets):
        sp = db.value("SELECT species FROM pets WHERE id = ?", [pid], "")
        for name, (vid, spp, days) in vac.items():
            if sp not in spp.split(",") or rnd.random() < 0.15:
                continue
            ago = days - rnd.choice([-60, -5, 10, 20, 90, 200]) if i % 4 else days - rnd.randint(40, 300)
            ago = max(5, min(ago, days + 120))
            g = today - timedelta(days=ago)
            db.insert("vaccinations", {"pet_id": pid, "vaccine_id": vid, "given_on": g.isoformat(), "next_due": (g + timedelta(days=days)).isoformat(), "batch": "B%05d" % rnd.randint(0, 99999), "vet_id": vets[0]})
    # history of appointments and signed visits over the last 30 days, then upcoming ones
    soap = [("Owner reports %s.", "Alert, BCS 5/9, mucous membranes pink, CRT < 2 s.", "%s, mild.", "Treat, recheck in 2 weeks.")]
    complaints = ["itchy ears", "vomiting twice yesterday", "limping on the right hind leg", "loss of appetite", "annual check", "coughing at night", "skin redness", "dental smell"]
    rep = {}
    for day_back in range(30, 0, -1):
        d = today - timedelta(days=day_back)
        if d.weekday() == 6:
            continue
        for slot in range(rnd.randint(3, 6)):
            pid = rnd.choice(pets)
            tcode = rnd.choice(["consult", "consult", "vaccine", "checkup", "dental", "surgery", "followup"])
            t = db.row("SELECT * FROM appointment_types WHERE id = ?", [types[tcode]]) or {}
            r = res[rnd.randint(0, 2)]
            start = datetime(d.year, d.month, d.day, 8 + slot * 2, rnd.choice([0, 15, 30]))
            end = start + timedelta(minutes=int(t["minutes"]))
            if any(core.overlaps(start, end, core.parse(a["start_at"]), core.parse(a["end_at"])) for a in db.rows("SELECT start_at, end_at FROM appointments WHERE resource_id = ? AND substr(start_at,1,10) = ?", [r, d.isoformat()])):
                continue
            if any(core.overlaps(start, end, core.parse(a["start_at"]), core.parse(a["end_at"])) for a in db.rows("SELECT start_at, end_at FROM appointments WHERE pet_id = ? AND substr(start_at,1,10) = ?", [pid, d.isoformat()])):
                continue
            status = rnd.choices(["completed", "no_show", "cancelled"], [88, 6, 6])[0]
            aid = db.insert("appointments", {"pet_id": pid, "type_id": types[tcode], "resource_id": r, "start_at": ts(start), "end_at": ts(end), "status": status, "late_cancel": 1 if status == "cancelled" and rnd.random() < 0.4 else 0, "booked_by": ids["Salma Reda"], "created": ts(start - timedelta(days=3))})
            if status != "completed":
                continue
            vet = vets[0] if r == res[0] else (vets[1] if r == res[1] else vets[2])
            kg = db.value("SELECT kg FROM weights WHERE pet_id = ? ORDER BY on_date DESC LIMIT 1", [pid], 1.0)
            c = rnd.choice(complaints)
            vid = db.insert("visits", {"appointment_id": aid, "pet_id": pid, "vet_id": vet, "on_date": d.isoformat(), "subjective": f"Owner reports {c}.", "objective": "Alert and responsive, body condition 5/9, mucous membranes pink, capillary refill under 2 s, no pain on palpation.",
                                      "assessment": rnd.choice(DIAGNOSES)[0], "plan": "Treat as prescribed and recheck in two weeks if signs continue.", "weight_kg": kg, "temp_c": round(rnd.uniform(38.0, 39.2), 1), "heart_rate": rnd.randint(70, 160),
                                      "signed": 1 if day_back > 1 else 0, "signed_at": ts(end) if day_back > 1 else ""})
            db.insert("diagnoses", {"visit_id": vid, "pet_id": pid, "name": rnd.choice(DIAGNOSES)[0], "chronic": 1 if rnd.random() < 0.12 else 0})
            rep[vid] = pid
    hub = PawsCareHub(db)
    # prescriptions, labs and invoices from signed visits
    vlist = db.rows("SELECT v.id, v.pet_id, v.vet_id, v.on_date, p.species, p.allergies FROM visits v JOIN pets p ON p.id = v.pet_id WHERE v.signed = 1")
    for v in vlist:
        if rnd.random() < 0.5:
            cand = [n for n in meds if v["species"] in db.value("SELECT species FROM medications WHERE name = ?", [n], "").split(",") and not db.value("SELECT controlled FROM medications WHERE name = ?", [n], 0)]
            if cand and not v["allergies"]:
                m = rnd.choice(cand)
                try:
                    out = hub.prescribe(v["vet_id"], v["pet_id"], meds[m], v["id"], rnd.choice([1, 2]), rnd.choice([5, 7, 10, 14]), rnd.choice([0, 1, 2]), "Give with food.")
                    db.run("UPDATE prescriptions SET issued_on = ? WHERE id = ?", [v["on_date"], out["id"]])
                except Exception as exc:
                    skip("prescription for visit " + str(v["id"]), exc)
        if rnd.random() < 0.3:
            code = rnd.choice(list(tests))
            oid = hub.order_lab(v["vet_id"], v["pet_id"], tests[code][0], v["id"])
            _, lo, hi = tests[code]
            hub.result_lab(v["vet_id"], oid, round(rnd.uniform(lo * 0.7, hi * 1.3), 1))
        pet = db.row("SELECT owner_id FROM pets WHERE id = ?", [v["pet_id"]])
        if pet and pet["owner_id"] and rnd.random() < 0.9:
            iid = hub.invoice_visit(ids["Salma Reda"], v["id"])
            db.run("UPDATE invoices SET issued_on = ? WHERE id = ?", [v["on_date"], iid])
            if core.pday(v["on_date"]) < today - timedelta(days=4) or rnd.random() < 0.5:
                hub.pay(ids["Salma Reda"], iid, rnd.choice(["card", "cash", "card", "transfer"]))
                db.run("UPDATE invoices SET paid_on = ? WHERE id = ?", [v["on_date"], iid])
    db.run("DELETE FROM notifications")
    # upcoming appointments
    for day_ahead in range(0, 8):
        d = today + timedelta(days=day_ahead)
        if d.weekday() == 6:
            continue
        for slot in range(rnd.randint(4, 7)):
            pid = rnd.choice(pets)
            tcode = rnd.choice(["consult", "vaccine", "checkup", "dental", "surgery", "followup", "consult"])
            t = db.row("SELECT * FROM appointment_types WHERE id = ?", [types[tcode]]) or {}
            r = res[rnd.randint(0, 5)]
            start = datetime(d.year, d.month, d.day, 8 + slot, rnd.choice([0, 15, 30, 45]))
            if start <= core.now() and day_ahead == 0:
                start = start.replace(hour=max(start.hour, 9))
            try:
                if start <= core.now():
                    raise ValueError("past")
                hub.book(ids["Salma Reda"], pid, types[tcode], r, ts(start), rnd.choice(complaints))
            except ValueError:
                continue          # the deliberate "past" sentinel above: this slot is behind us
            except Exception as exc:
                skip("booking " + str(pid) + " on " + str(start), exc)
                continue
    # today's: mark some as checked in
    for a in db.rows("SELECT id FROM appointments WHERE substr(start_at,1,10) = ? AND status = 'booked' ORDER BY start_at LIMIT 2", [today.isoformat()]):
        db.update("appointments", a["id"], {"status": "checked_in"})
    # shelter pets and listings
    shelter_ids = []
    for i, (name, sp, breed, sex, days, size, energy, k, dg, ct, yard, fee, head, neut, status) in enumerate(SHELTER):
        pid = db.insert("pets", {"owner_id": None, "name": name, "species": sp, "breed": breed, "sex": sex, "birth_date": (today - timedelta(days=days)).isoformat(), "color": rnd.choice(["tan", "black", "grey", "tabby", "cream"]),
                                 "microchip": "9410%011d" % rnd.randint(0, 10**11), "neutered": neut, "origin": "shelter", "shelter_status": status, "size": size, "created": ts()})
        shelter_ids.append(pid)
        kg = {"dog": 4 + days / 120 if days < 700 else 18, "cat": 1 + days / 300 if days < 700 else 4.2, "rabbit": 1.8}.get(sp, 1)
        db.insert("weights", {"pet_id": pid, "on_date": (today - timedelta(days=20)).isoformat(), "kg": round(min(kg, 30), 1)})
        db.insert("listings", {"pet_id": pid, "headline": head, "story": STORIES[i % len(STORIES)].replace("{n}", name), "energy": energy, "good_kids": k, "good_dogs": dg, "good_cats": ct, "needs_yard": yard, "fee": fee, "intake_on": (today - timedelta(days=rnd.randint(3, 60))).isoformat(), "featured": 1 if i < 3 else 0})
        for vn, (vid, spp, vdays) in vac.items():
            if sp in spp.split(",") and (status != "intake" or rnd.random() < 0.3):
                g = today - timedelta(days=rnd.randint(10, 100))
                db.insert("vaccinations", {"pet_id": pid, "vaccine_id": vid, "given_on": g.isoformat(), "next_due": (g + timedelta(days=vdays)).isoformat(), "batch": "S%05d" % rnd.randint(0, 99999), "vet_id": vets[0]})
    # applications at several stages
    avail = [p for p in shelter_ids if db.value("SELECT shelter_status FROM pets WHERE id = ?", [p], "") == "available"]
    plan = ["submitted", "submitted", "screening", "screening", "home_check", "home_check", "declined", "submitted"]
    for i, stage in enumerate(plan):
        pid = avail[i % len(avail)]
        who = owners[(i * 3 + 1) % len(owners)]
        try:
            aid = hub.apply(who, pid, "We have wanted a companion for a long time and have time and space at home.", "Had pets before.")
        except Exception as exc:
            skip("application for pet " + str(pid), exc)
            continue
        try:
            if stage in ("screening", "home_check", "declined"):
                hub.advance(ids["Karim Adel"], aid, "screening", "Documents checked.")
            if stage == "home_check":
                hub.advance(ids["Karim Adel"], aid, "home_check", "Visit planned.", (today + timedelta(days=3)).isoformat())
            if stage == "declined":
                hub.advance(ids["Karim Adel"], aid, "declined", "Not a good fit for this pet.")
        except Exception as exc:
            skip("application stages for pet " + str(pid), exc)
    # approved application with invoice, a fostered pet, a boarding stay
    done = [p for p in shelter_ids if db.value("SELECT shelter_status FROM pets WHERE id = ?", [p], "") == "pending"]
    for i, pid in enumerate(done[:1]):
        who = owners[5]
        aid = hub.apply(who, pid, "Looking for a calm friend for our family; experienced owners.", "")
        db.run("UPDATE pets SET shelter_status = 'available' WHERE id = ?", [pid])
        hub.advance(ids["Karim Adel"], aid, "screening")
        hub.advance(ids["Karim Adel"], aid, "home_check", "", (today - timedelta(days=1)).isoformat())
        hub.advance(ids["Karim Adel"], aid, "approved", "Great home.", "", True)
        hub.adoption_invoice(ids["Karim Adel"], aid)
    fost = [p for p in shelter_ids if db.value("SELECT shelter_status FROM pets WHERE id = ?", [p], "") == "fostered"]
    for p in fost:
        db.insert("fosters", {"pet_id": p, "foster_id": owners[7], "start_on": (today - timedelta(days=12)).isoformat(), "note": "Needs quiet room."})
    for i in range(4):
        pid = pets[i * 3]
        if hub.core_missing(pid):
            continue
        k = hub.kennels_free((today + timedelta(days=i)).isoformat(), (today + timedelta(days=i + 4)).isoformat(), pid)
        if k:
            sid = hub.book_stay(owners[0], pid, k[0]["id"], (today + timedelta(days=i)).isoformat(), (today + timedelta(days=i + 4)).isoformat(), "Eats twice a day.")
            if i == 0:
                db.update("stays", sid, {"status": "in"})
    # extra demo states: pending refills, one approved adoption with invoice, more stays
    try:
        n = 0
        for rx in db.rows("SELECT rx.id, p.owner_id FROM prescriptions rx JOIN pets p ON p.id = rx.pet_id JOIN medications m ON m.id = rx.medication_id WHERE rx.active = 1 AND m.controlled = 0 AND rx.refills_used < rx.refills_allowed ORDER BY rx.id DESC"):
            if n >= 3:
                break
            if db.value("SELECT COUNT(*) FROM refill_requests WHERE prescription_id = ?", [rx["id"]], 0):
                continue
            db.insert("refill_requests", {"prescription_id": rx["id"], "requested_by": rx["owner_id"], "requested_at": ts(), "note": "Running low, please refill."})
            n += 1
    except Exception as exc:
        skip("refill requests", exc)
    try:
        free = [p for p in avail if not db.value("SELECT COUNT(*) FROM applications WHERE pet_id = ?", [p], 0)]
        if len(free) > 2:
            aid = hub.apply(owners[3], free[0], "We have a garden and time at home; our last dog lived 14 years.", "Two dogs before")
            hub.advance(ids["Karim Adel"], aid, "screening")
            hub.advance(ids["Karim Adel"], aid, "home_check", "", (today - timedelta(days=1)).isoformat())
            hub.advance(ids["Karim Adel"], aid, "approved", "Lovely home.", "", True)
            hub.adoption_invoice(ids["Karim Adel"], aid)
    except Exception as exc:
        skip("approved application", exc)
    made = 0
    for pid in pets:
        if made >= 5:
            break
        try:
            if hub.core_missing(pid):
                continue
            ow = db.value("SELECT owner_id FROM pets WHERE id = ?", [pid], 0)
            ci, co = today + timedelta(days=2 + made * 2), today + timedelta(days=5 + made * 2)
            k = hub.kennels_free(ci.isoformat(), co.isoformat(), pid)
            if k:
                sid = hub.book_stay(ow, pid, k[0]["id"], ci.isoformat(), co.isoformat(), "Needs medication at night.")
                if made == 0:
                    db.update("stays", sid, {"status": "in", "check_in": today.isoformat()})
                made += 1
        except Exception:
            pass
    # messages, reminders, favorites
    for i, o in enumerate(owners[:6]):
        hub.send_message(o, MESSAGES[i % 4])
        hub.send_message(ids["Salma Reda"], "Hello! We have noted it and will call you today.", o)
    for pid in pets[:20]:
        db.insert("reminders", {"pet_id": pid, "kind": "checkup", "due_on": (today + timedelta(days=rnd.randint(-5, 40))).isoformat(), "text": "Yearly health check"})
    for o in owners[:6]:
        for pid in rnd.sample(avail, 3):
            db.run("INSERT OR IGNORE INTO favorites (user_id, pet_id) VALUES (?, ?)", [o, pid])
    db.run("DELETE FROM notifications")
    for o in owners[:8]:
        hub.notify(o, "Vaccine reminder", "A booster is due soon", "pets")
    report_skips()
    db.close()


if __name__ == "__main__":
    seed(sys.argv[1] if len(sys.argv) > 1 else Database().path)
    print("Demo data written.")
