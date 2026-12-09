"""Clinic care: calendar, visits (SOAP), vaccines, medications, labs."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from logic import core
from logic.base import BaseMixin


class CareMixin(BaseMixin):
    # ------------------------------------------------------------ calendar
    def calendar(self, day: str) -> dict[str, Any]:
        d = core.pday(day)
        res = self.db.rows("SELECT r.*, u.name AS person FROM resources r LEFT JOIN users u ON u.id = r.user_id WHERE r.active = 1 ORDER BY r.kind, r.id")
        appts = self.db.rows("""SELECT a.*, t.name AS type_name, t.color, t.code, p.name AS pet_name, p.species, u.name AS owner_name
            FROM appointments a JOIN appointment_types t ON t.id = a.type_id JOIN pets p ON p.id = a.pet_id LEFT JOIN users u ON u.id = p.owner_id
            WHERE substr(a.start_at, 1, 10) = ? AND a.status <> 'cancelled' ORDER BY a.start_at""", [d.isoformat()])
        return {"day": d.isoformat(), "open": core.OPEN_HOUR, "close": core.CLOSE_HOUR, "resources": res, "appointments": appts, "closed": d.weekday() == 6}

    def slots(self, resource_id: int, type_id: int, day: str) -> list[str]:
        t = self.db.row("SELECT minutes FROM appointment_types WHERE id = ?", [type_id])
        self.need(t is not None, "Appointment type not found.")
        assert t is not None
        d = core.pday(day)
        if d.weekday() == 6:
            return []
        busy = [(core.parse(r["start_at"]), core.parse(r["end_at"])) for r in self.db.rows("SELECT start_at, end_at FROM appointments WHERE resource_id = ? AND substr(start_at,1,10) = ? AND status NOT IN ('cancelled','no_show')", [resource_id, d.isoformat()])]
        return core.next_slots(d, int(t["minutes"]), busy, core.now())

    def book(self, uid: int, pet_id: int, type_id: int, resource_id: int, start: str, reason: str = "") -> int:
        pet = self.pet(pet_id)
        self.need(self.can_see_pet(uid, pet), "This is not your pet.")
        t = self.db.row("SELECT * FROM appointment_types WHERE id = ?", [type_id])
        self.need(t is not None, "Choose an appointment type.")
        assert t is not None
        res = self.db.row("SELECT * FROM resources WHERE id = ? AND active = 1", [resource_id])
        self.need(res is not None, "Choose a vet or room.")
        s = core.parse(start)
        e = s + timedelta(minutes=int(t["minutes"]))
        self.need(s > core.now(), "Pick a time in the future.", "R2")
        self.need(core.on_grid(s), "Start times use a 15-minute grid.", "R2")
        self.need(core.in_hours(s, e), "The clinic is open Mon-Sat 08:00-18:00 and the visit must end before closing.", "R1")
        for a in self.db.rows("SELECT * FROM appointments WHERE resource_id = ? AND status NOT IN ('cancelled','no_show') AND substr(start_at,1,10) = ?", [resource_id, s.date().isoformat()]):
            self.need(not core.overlaps(s, e, core.parse(a["start_at"]), core.parse(a["end_at"])), "That vet or room is busy at this time.", "R1")
        for a in self.db.rows("SELECT * FROM appointments WHERE pet_id = ? AND status NOT IN ('cancelled','no_show') AND substr(start_at,1,10) = ?", [pet_id, s.date().isoformat()]):
            self.need(not core.overlaps(s, e, core.parse(a["start_at"]), core.parse(a["end_at"])), "This pet already has an appointment at this time.", "R3")
        aid = self.db.insert("appointments", {"pet_id": pet_id, "type_id": type_id, "resource_id": resource_id, "start_at": core.stamp(s), "end_at": core.stamp(e), "status": "booked", "reason": reason.strip(), "booked_by": uid, "created": core.stamp()})
        self.log(uid, "appointment booked", pet["name"], f"{t['name']} {core.stamp(s)[:16]}")
        if pet["owner_id"] and pet["owner_id"] != uid:
            self.notify(pet["owner_id"], "Appointment booked", f"{pet['name']}: {t['name']} on {core.stamp(s)[:16]}", "appointments")
        return aid

    def booking_confirmation(self, uid: int, appt_id: int) -> dict[str, Any]:
        """E16: the confirmation shown after booking, carrying the vaccine or visit that is due for that pet."""
        a = self.db.row("SELECT a.*, t.name AS type_name, r.name AS resource_name, p.name AS pet_name, p.species, p.id AS pet_id, u.name AS owner_name "
                        "FROM appointments a JOIN appointment_types t ON t.id = a.type_id JOIN resources r ON r.id = a.resource_id "
                        "JOIN pets p ON p.id = a.pet_id LEFT JOIN users u ON u.id = p.owner_id WHERE a.id = ?", [appt_id])
        self.need(a is not None, "Appointment not found.")
        assert a is not None
        self.need(self.can_see_pet(uid, self.pet(a["pet_id"])), "This is not your pet.")
        due = self.db.row("SELECT v.name, x.next_due FROM vaccinations x JOIN vaccines v ON v.id = x.vaccine_id WHERE x.pet_id = ? "
                          "AND x.given_on = (SELECT MAX(given_on) FROM vaccinations y WHERE y.pet_id = x.pet_id AND y.vaccine_id = x.vaccine_id) "
                          "ORDER BY x.next_due LIMIT 1", [a["pet_id"]])
        rem = self.db.row("SELECT text, due_on FROM reminders WHERE pet_id = ? AND done = 0 ORDER BY due_on LIMIT 1", [a["pet_id"]])
        line = ""
        if due and due["next_due"]:
            late = core.pday(due["next_due"]) < core.today()
            line = f"{a['pet_name']} is {'overdue for' if late else 'due for'} the {due['name']} vaccine on {due['next_due']}."
        elif rem:
            line = f"{a['pet_name']}: {rem['text']} on {rem['due_on']}."
        a["reminder"] = line
        return a

    def move_status(self, uid: int, appt_id: int, status: str) -> dict[str, Any]:
        a = self.db.row("SELECT a.*, p.owner_id, p.name AS pet_name FROM appointments a JOIN pets p ON p.id = a.pet_id WHERE a.id = ?", [appt_id])
        self.need(a is not None, "Appointment not found.")
        assert a is not None
        staff = self.is_staff(uid)
        self.need(staff or a["owner_id"] == uid, "Not allowed.")
        self.need(status in core.STATUS_FLOW.get(a["status"], []), f"A {a['status'].replace('_', ' ')} appointment cannot become {status.replace('_', ' ')}.", "R4")
        if status != "cancelled":
            self.need(staff, "Only the clinic can do this step.", "R4")
        late = 0
        start = core.parse(a["start_at"])
        if status == "cancelled" and (start - core.now()).total_seconds() < core.LATE_CANCEL_HOURS * 3600:
            late = 1
        if status == "no_show":
            self.need(core.now() > start, "A no-show is possible only after the start time.", "R4")
        self.db.update("appointments", appt_id, {"status": status, "late_cancel": late})
        self.log(uid, f"appointment {status}", a["pet_name"])
        return {"status": status, "late_cancel": bool(late)}

    # ------------------------------------------------------------ visits
    def open_visit(self, uid: int, appt_id: int) -> int:
        self.need(self.is_vet(uid), "Only a vet opens a visit.")
        a = self.db.row("SELECT * FROM appointments WHERE id = ?", [appt_id])
        self.need(a is not None, "Appointment not found.")
        assert a is not None
        v = self.db.row("SELECT id FROM visits WHERE appointment_id = ?", [appt_id])
        if v:
            return int(v["id"])
        if a["status"] == "booked":
            self.move_status(uid, appt_id, "checked_in")
        if a["status"] in ("booked", "checked_in"):
            self.move_status(uid, appt_id, "in_progress")
        return self.db.insert("visits", {"appointment_id": appt_id, "pet_id": a["pet_id"], "vet_id": uid, "on_date": a["start_at"][:10]})

    def visit(self, uid: int, vid: int) -> dict[str, Any]:
        v = self.db.row("SELECT v.*, u.name AS vet_name FROM visits v JOIN users u ON u.id = v.vet_id WHERE v.id = ?", [vid])
        self.need(v is not None, "Visit not found.")
        assert v is not None
        pet = self.pet(v["pet_id"])
        self.need(self.can_see_pet(uid, pet), "Not allowed.")
        v["pet"] = pet
        v["diagnoses"] = self.db.rows("SELECT * FROM diagnoses WHERE visit_id = ?", [vid])
        v["prescriptions"] = self.db.rows("SELECT rx.*, m.name AS med FROM prescriptions rx JOIN medications m ON m.id = rx.medication_id WHERE rx.visit_id = ?", [vid])
        v["labs"] = self.db.rows("SELECT o.*, t.name, t.unit, t.low, t.high FROM lab_orders o JOIN lab_tests t ON t.id = o.test_id WHERE o.visit_id = ?", [vid])
        return v

    def save_visit(self, uid: int, vid: int, data: dict[str, Any]) -> dict[str, Any]:
        v = self.db.row("SELECT * FROM visits WHERE id = ?", [vid])
        self.need(v is not None, "Visit not found.")
        assert v is not None
        self.need(self.is_vet(uid), "Only a vet writes the record.")
        self.need(not v["signed"], "A signed note is locked.", "R11")
        vals: dict[str, Any] = {k: str(data.get(k, v[k]) or "").strip() for k in ("subjective", "objective", "assessment", "plan")}
        for k in ("weight_kg", "temp_c", "heart_rate"):
            raw = data.get(k)
            if raw not in (None, ""):
                vals[k] = float(raw) if k != "heart_rate" else int(float(raw))
        self.db.update("visits", vid, vals)
        if vals.get("weight_kg"):
            self.db.run("DELETE FROM weights WHERE pet_id = ? AND on_date = ?", [v["pet_id"], v["on_date"]])
            self.db.insert("weights", {"pet_id": v["pet_id"], "on_date": v["on_date"], "kg": vals["weight_kg"]})
        return {"ok": True}

    def add_diagnosis(self, uid: int, vid: int, name: str, chronic: bool) -> int:
        v = self.db.row("SELECT * FROM visits WHERE id = ?", [vid])
        self.need(v is not None and self.is_vet(uid), "Only a vet can do this.")
        assert v is not None
        self.need(not v["signed"], "A signed note is locked.", "R11")
        self.need(bool(name.strip()), "Write the diagnosis.")
        return self.db.insert("diagnoses", {"visit_id": vid, "pet_id": v["pet_id"], "name": name.strip(), "chronic": 1 if chronic else 0})

    def sign_visit(self, uid: int, vid: int) -> dict[str, Any]:
        v = self.db.row("SELECT * FROM visits WHERE id = ?", [vid])
        self.need(v is not None and self.is_vet(uid), "Only a vet can sign.")
        assert v is not None
        self.need(not v["signed"], "Already signed.", "R11")
        for k, label in (("subjective", "S (history)"), ("objective", "O (exam)"), ("assessment", "A (assessment)"), ("plan", "P (plan)")):
            self.need(bool(str(v[k]).strip()), f"Fill the {label} part first.", "R11")
        self.need(bool(v["weight_kg"]), "Record the weight before signing.", "R11")
        self.db.update("visits", vid, {"signed": 1, "signed_at": core.stamp()})
        if v["appointment_id"]:
            a = self.db.row("SELECT status FROM appointments WHERE id = ?", [v["appointment_id"]])
            if a and a["status"] == "in_progress":
                self.db.update("appointments", v["appointment_id"], {"status": "completed"})
        pet = self.pet(v["pet_id"])
        if pet["owner_id"]:
            self.notify(pet["owner_id"], "Visit summary ready", f"{pet['name']}: visit note signed.", f"visit/{vid}")
        self.log(uid, "visit signed", pet["name"])
        return {"signed": True}

    # ------------------------------------------------------------ vaccines
    def vaccinations(self, pid: int) -> list[dict[str, Any]]:
        rows = self.db.rows("SELECT x.*, v.name, v.core FROM vaccinations x JOIN vaccines v ON v.id = x.vaccine_id WHERE x.pet_id = ? ORDER BY x.given_on DESC", [pid])
        seen: set[int] = set()
        for r in rows:
            r["latest"] = r["vaccine_id"] not in seen
            seen.add(r["vaccine_id"])
            r["status"] = core.vaccine_status(r["next_due"]) if r["latest"] else "history"
        return rows

    def vaccine_card(self, pid: int) -> dict[str, Any]:
        pet = self.pet(pid)
        done = self.vaccinations(pid)
        latest = {r["vaccine_id"]: r for r in done if r["latest"]}
        todo = []
        for v in self.db.rows("SELECT * FROM vaccines ORDER BY core DESC, name"):
            if pet["species"] not in v["species"].split(","):
                continue
            r = latest.get(v["id"])
            todo.append({"vaccine_id": v["id"], "name": v["name"], "core": v["core"], "status": r["status"] if r else "never", "next_due": r["next_due"] if r else ""})
        return {"given": done, "schedule": todo}

    def give_vaccine(self, uid: int, pid: int, vaccine_id: int, given_on: str, batch: str = "") -> int:
        self.need(self.is_vet(uid), "Only a vet records a vaccine.")
        pet = self.pet(pid)
        v = self.db.row("SELECT * FROM vaccines WHERE id = ?", [vaccine_id])
        self.need(v is not None, "Choose a vaccine.")
        assert v is not None
        self.need(pet["species"] in v["species"].split(","), f"{v['name']} is not for a {pet['species']}.", "R5")
        g = core.pday(given_on)
        self.need(g <= core.today(), "The date cannot be in the future.", "R5")
        last = self.db.row("SELECT given_on FROM vaccinations WHERE pet_id = ? AND vaccine_id = ? ORDER BY given_on DESC LIMIT 1", [pid, vaccine_id])
        if last:
            self.need(abs((g - core.pday(last["given_on"])).days) >= 14, "The same vaccine was given less than 14 days ago.", "R5")
        due = g + timedelta(days=int(v["interval_days"]))
        vid = self.db.insert("vaccinations", {"pet_id": pid, "vaccine_id": vaccine_id, "given_on": g.isoformat(), "next_due": due.isoformat(), "batch": batch.strip(), "vet_id": uid})
        self.db.run("DELETE FROM reminders WHERE pet_id = ? AND kind = ? AND done = 0", [pid, "vaccine:" + v["name"]])
        self.db.insert("reminders", {"pet_id": pid, "kind": "vaccine:" + v["name"], "due_on": due.isoformat(), "text": f"{v['name']} booster"})
        self.log(uid, "vaccine given", pet["name"], v["name"])
        return vid

    # ------------------------------------------------------------ medications
    def prescribe(self, uid: int, pid: int, med_id: int, visit_id: int | None, per_day: int, days: int, refills: int, instructions: str = "") -> dict[str, Any]:
        self.need(self.is_vet(uid), "Only a vet can prescribe.")
        pet = self.pet(pid)
        m = self.db.row("SELECT * FROM medications WHERE id = ?", [med_id])
        self.need(m is not None, "Choose a medication.")
        assert m is not None
        self.need(pet["species"] in m["species"].split(","), f"{m['name']} is not for a {pet['species']}.", "R7")
        allergy = [a.strip().lower() for a in str(pet["allergies"]).replace(";", ",").split(",") if a.strip()]
        self.need(not any(a in m["name"].lower() for a in allergy), f"{pet['name']} is allergic to {m['name']}.", "R10")
        kg = self.last_weight(pid)
        self.need(kg > 0, "Record a weight first, the dose depends on it.", "R7")
        self.need(per_day in (1, 2, 3, 4), "Doses per day: 1 to 4.")
        cap = 14 if m["controlled"] else 30
        self.need(1 <= days <= cap, f"Days must be 1 to {cap} for this medication.", "R8")
        self.need(0 <= refills <= (0 if m["controlled"] else 3), "Controlled medication has no refills." if m["controlled"] else "Refills: 0 to 3.", "R8")
        dose = core.dose_mg(float(m["dose_mg_per_kg"]), kg)
        qty = max(1, round(dose / float(m["unit_mg"]) * per_day * days + 0.49))
        self.need(m["stock"] >= qty, f"Only {m['stock']} left in stock, {qty} needed.", "R9")
        rid = self.db.insert("prescriptions", {"visit_id": visit_id, "pet_id": pid, "medication_id": med_id, "vet_id": uid, "dose_mg": dose, "per_day": per_day, "days": days, "quantity": qty, "refills_allowed": refills, "issued_on": core.today().isoformat(), "instructions": instructions.strip()})
        self.stock_move(uid, med_id, -qty, f"dispensed to {pet['name']}")
        self.log(uid, "prescription", pet["name"], m["name"])
        return {"id": rid, "dose_mg": dose, "quantity": qty}

    def stock_move(self, uid: int, med_id: int, delta: int, reason: str) -> int:
        m = self.db.row("SELECT * FROM medications WHERE id = ?", [med_id])
        self.need(m is not None, "Medication not found.")
        assert m is not None
        self.need(m["stock"] + delta >= 0, "Stock cannot go below 0.", "R9")
        if m["controlled"] and delta < 0:
            self.need(self.is_vet(uid), "Only a vet can give controlled medication.", "R9")
        self.db.update("medications", med_id, {"stock": m["stock"] + delta})
        return self.db.insert("inventory_moves", {"medication_id": med_id, "delta": delta, "reason": reason, "at": core.stamp(), "user_id": uid})

    def request_refill(self, uid: int, rx_id: int, note: str = "") -> int:
        rx = self.db.row("SELECT rx.*, p.owner_id, m.controlled FROM prescriptions rx JOIN pets p ON p.id = rx.pet_id JOIN medications m ON m.id = rx.medication_id WHERE rx.id = ?", [rx_id])
        self.need(rx is not None, "Prescription not found.")
        assert rx is not None
        self.need(rx["owner_id"] == uid or self.is_staff(uid), "Not your pet.")
        self.need(rx["active"] == 1, "This prescription is closed.", "R8")
        self.need(not rx["controlled"], "Controlled medication needs a new visit.", "R8")
        self.need(rx["refills_used"] < rx["refills_allowed"], "No refills left.", "R8")
        used = (core.today() - core.pday(rx["issued_on"])).days + rx["refills_used"] * 0
        self.need(used >= rx["days"] * 0.8, "Too early: you can ask for a refill after 80% of the days.", "R8")
        self.need(not self.db.row("SELECT 1 AS x FROM refill_requests WHERE prescription_id = ? AND status = 'pending'", [rx_id]), "A request is already waiting.", "R8")
        rid = self.db.insert("refill_requests", {"prescription_id": rx_id, "requested_by": uid, "requested_at": core.stamp(), "note": note.strip()})
        for v in self.db.rows("SELECT id FROM users WHERE role = 'vet' AND active = 1"):
            self.notify(v["id"], "Refill request", f"Prescription #{rx_id}", "pharmacy")
        return rid

    def answer_refill(self, uid: int, req_id: int, approve: bool, note: str = "") -> dict[str, Any]:
        self.need(self.is_vet(uid), "Only a vet answers refills.")
        r = self.db.row("SELECT * FROM refill_requests WHERE id = ?", [req_id])
        self.need(r is not None and r["status"] == "pending", "Request already answered.")
        assert r is not None
        rx = self.db.row("SELECT * FROM prescriptions WHERE id = ?", [r["prescription_id"]])
        assert rx is not None
        if approve:
            self.stock_move(uid, rx["medication_id"], -rx["quantity"], f"refill rx #{rx['id']}")
            self.db.update("prescriptions", rx["id"], {"refills_used": rx["refills_used"] + 1, "issued_on": core.today().isoformat()})
        self.db.update("refill_requests", req_id, {"status": "approved" if approve else "declined", "note": note.strip()})
        self.notify(r["requested_by"], "Refill " + ("approved" if approve else "declined"), note, "meds")
        return {"approved": approve}

    # ------------------------------------------------------------ labs
    def order_lab(self, uid: int, pid: int, test_id: int, visit_id: int | None) -> int:
        self.need(self.is_vet(uid), "Only a vet orders labs.")
        self.pet(pid)
        self.need(self.db.row("SELECT 1 AS x FROM lab_tests WHERE id = ?", [test_id]) is not None, "Choose a test.")
        return self.db.insert("lab_orders", {"pet_id": pid, "visit_id": visit_id, "test_id": test_id, "ordered_by": uid, "ordered_at": core.stamp()})

    def result_lab(self, uid: int, order_id: int, value: float) -> dict[str, Any]:
        self.need(self.is_staff(uid), "Only the clinic enters results.")
        o = self.db.row("SELECT o.*, t.low, t.high FROM lab_orders o JOIN lab_tests t ON t.id = o.test_id WHERE o.id = ?", [order_id])
        self.need(o is not None and o["status"] == "ordered", "Already resulted.")
        assert o is not None
        flag = core.lab_flag(value, o["low"], o["high"])
        self.db.update("lab_orders", order_id, {"status": "resulted", "value": value, "flag": flag, "resulted_at": core.stamp()})
        if flag != "normal":
            pet = self.pet(o["pet_id"])
            if pet["owner_id"]:
                self.notify(pet["owner_id"], "Lab result needs attention", f"{pet['name']}: {flag}", "pet/%d" % pet["id"])
        return {"flag": flag}
