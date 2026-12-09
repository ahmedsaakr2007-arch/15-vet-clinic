"""PawsCareHub: one object that the web routes call. Business rules sit in the mixins and in core.py."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from data.database import Database
from logic import core
from logic.shelter import ShelterMixin


class PawsCareHub(ShelterMixin):
    def __init__(self, db: Database):
        self.db = db

    # ------------------------------------------------------------ identity and lookups
    def who(self) -> dict[str, Any]:
        users = self.db.rows("SELECT id, name, role, title, color FROM users WHERE active = 1 ORDER BY id")
        return {"owners": [u for u in users if u["role"] == "owner"], "vets": [u for u in users if u["role"] == "vet"], "reception": [u for u in users if u["role"] == "reception"], "admins": [u for u in users if u["role"] == "admin"]}

    def lookups(self) -> dict[str, Any]:
        return {"types": self.db.rows("SELECT * FROM appointment_types ORDER BY name"), "resources": self.db.rows("SELECT * FROM resources WHERE active = 1 ORDER BY kind, id"),
                "vaccines": self.db.rows("SELECT * FROM vaccines ORDER BY name"), "meds": self.db.rows("SELECT id, name, species, controlled, stock, price FROM medications ORDER BY name"),
                "tests": self.db.rows("SELECT * FROM lab_tests ORDER BY name"), "kennels": self.db.rows("SELECT * FROM kennels ORDER BY code"), "species": core.SPECIES,
                "settings": {k: self.setting(k) for k in ("clinic_name", "phone", "address")}, "now": core.stamp(), "tax": core.TAX_RATE}

    def search(self, uid: int, q: str) -> dict[str, Any]:
        like = f"%{q.strip()}%"
        if self.is_staff(uid):
            pets = self.db.rows("SELECT p.id, p.name, p.species, p.breed, u.name AS owner FROM pets p LEFT JOIN users u ON u.id = p.owner_id WHERE p.name LIKE ? OR p.microchip LIKE ? OR u.name LIKE ? LIMIT 10", [like, like, like])
            people = self.db.rows("SELECT id, name, phone FROM users WHERE role = 'owner' AND (name LIKE ? OR phone LIKE ?) LIMIT 6", [like, like])
        else:
            pets = self.db.rows("SELECT id, name, species, breed FROM pets WHERE owner_id = ? AND name LIKE ?", [uid, like])
            people = []
        return {"pets": pets, "people": people}

    # ------------------------------------------------------------ pets
    def my_pets(self, uid: int) -> list[dict[str, Any]]:
        rows = self.db.rows("SELECT * FROM pets WHERE owner_id = ? AND deceased = 0 ORDER BY name", [uid])
        for p in rows:
            self.decorate(p)
        return rows

    def decorate(self, p: dict[str, Any]) -> None:
        p["age"] = core.age_label(p["birth_date"])
        p["stage"] = core.life_stage(p["species"], p["birth_date"])
        p["weight"] = self.last_weight(p["id"])
        card = self.vaccine_card(p["id"])["schedule"]
        p["vacc_overdue"] = sum(1 for r in card if r["core"] and r["status"] in ("overdue", "never"))
        p["vacc_soon"] = sum(1 for r in card if r["status"] == "due_soon")
        nxt = self.db.row("SELECT a.start_at, t.name FROM appointments a JOIN appointment_types t ON t.id = a.type_id WHERE a.pet_id = ? AND a.status IN ('booked','checked_in') AND a.start_at >= ? ORDER BY a.start_at LIMIT 1", [p["id"], core.stamp()])
        p["next_appt"] = nxt

    def patients(self, uid: int, q: str = "", species: str = "") -> list[dict[str, Any]]:
        self.need(self.is_staff(uid), "Only the clinic opens the patient list.")
        sql = "SELECT p.*, u.name AS owner_name, u.phone AS owner_phone FROM pets p LEFT JOIN users u ON u.id = p.owner_id WHERE p.deceased = 0"
        args: list[Any] = []
        if q:
            sql += " AND (p.name LIKE ? OR u.name LIKE ? OR p.microchip LIKE ?)"
            args += [f"%{q}%"] * 3
        if species:
            sql += " AND p.species = ?"
            args.append(species)
        rows = self.db.rows(sql + " ORDER BY p.name LIMIT 120", args)
        for p in rows:
            self.decorate(p)
        return rows

    def pet_detail(self, uid: int, pid: int) -> dict[str, Any]:
        p = self.pet(pid)
        self.need(self.can_see_pet(uid, p), "This is not your pet.")
        self.decorate(p)
        p["owner"] = self.db.row("SELECT id, name, phone, email FROM users WHERE id = ?", [p["owner_id"]]) if p["owner_id"] else None
        p["weights"] = self.db.rows("SELECT on_date, kg FROM weights WHERE pet_id = ? ORDER BY on_date", [pid])
        p["visits"] = self.db.rows("SELECT v.id, v.on_date, v.signed, v.assessment, v.weight_kg, u.name AS vet FROM visits v JOIN users u ON u.id = v.vet_id WHERE v.pet_id = ? ORDER BY v.on_date DESC", [pid])
        p["diagnoses"] = self.db.rows("SELECT d.*, v.on_date FROM diagnoses d JOIN visits v ON v.id = d.visit_id WHERE d.pet_id = ? ORDER BY v.on_date DESC", [pid])
        p["vaccines"] = self.vaccine_card(pid)
        p["rx"] = self.db.rows("SELECT rx.*, m.name AS med, m.controlled, (SELECT status FROM refill_requests r WHERE r.prescription_id = rx.id ORDER BY r.id DESC LIMIT 1) AS refill_status FROM prescriptions rx JOIN medications m ON m.id = rx.medication_id WHERE rx.pet_id = ? ORDER BY rx.issued_on DESC", [pid])
        p["labs"] = self.db.rows("SELECT o.*, t.name, t.unit, t.low, t.high FROM lab_orders o JOIN lab_tests t ON t.id = o.test_id WHERE o.pet_id = ? ORDER BY o.ordered_at DESC", [pid])
        p["appointments"] = self.db.rows("SELECT a.id, a.start_at, a.status, t.name AS type_name, t.color, r.name AS resource FROM appointments a JOIN appointment_types t ON t.id = a.type_id JOIN resources r ON r.id = a.resource_id WHERE a.pet_id = ? ORDER BY a.start_at DESC LIMIT 20", [pid])
        p["stays"] = self.db.rows("SELECT s.*, k.code FROM stays s JOIN kennels k ON k.id = s.kennel_id WHERE s.pet_id = ? ORDER BY s.check_in DESC", [pid])
        p["reminders"] = self.db.rows("SELECT * FROM reminders WHERE pet_id = ? AND done = 0 ORDER BY due_on", [pid])
        return p

    def save_pet(self, uid: int, data: dict[str, Any]) -> int:
        owner = int(data.get("owner_id") or 0) or (uid if self.role(uid) == "owner" else 0)
        self.need(self.is_staff(uid) or owner == uid, "Not allowed.")
        name = str(data.get("name", "")).strip()
        self.need(bool(name), "Write the pet name.")
        self.need(data.get("species") in core.SPECIES, "Choose a species.")
        birth = str(data.get("birth_date", ""))
        self.need(len(birth) == 10 and core.pday(birth) <= core.today(), "Birth date must be a past date.")
        row = {"owner_id": owner or None, "name": name, "species": data["species"], "breed": str(data.get("breed", "")).strip(), "sex": data.get("sex", "F"), "birth_date": birth,
               "color": str(data.get("color", "")).strip(), "microchip": str(data.get("microchip", "")).strip(), "neutered": 1 if data.get("neutered") else 0,
               "allergies": str(data.get("allergies", "")).strip(), "size": data.get("size", "medium"), "created": core.stamp()}
        pid = int(data.get("id") or 0)
        if pid:
            row.pop("created")
            self.db.update("pets", pid, row)
        else:
            pid = self.db.insert("pets", row)
        self.log(uid, "pet saved", name)
        return pid

    # ------------------------------------------------------------ dashboards
    def today_board(self, uid: int) -> dict[str, Any]:
        self.need(self.is_staff(uid), "Only the clinic.")
        d = core.today().isoformat()
        appts = self.db.rows("SELECT a.id, a.start_at, a.status, a.reason, t.name AS type_name, t.color, p.id AS pet_id, p.name AS pet_name, p.species, p.allergies, u.name AS owner_name, r.name AS resource FROM appointments a JOIN appointment_types t ON t.id = a.type_id JOIN pets p ON p.id = a.pet_id LEFT JOIN users u ON u.id = p.owner_id JOIN resources r ON r.id = a.resource_id WHERE substr(a.start_at,1,10) = ? AND a.status <> 'cancelled' ORDER BY a.start_at", [d])
        return {"date": d, "appointments": appts, "waiting": [a for a in appts if a["status"] == "checked_in"], "unsigned": self.db.rows("SELECT v.id, v.on_date, p.name AS pet_name, u.name AS vet FROM visits v JOIN pets p ON p.id = v.pet_id JOIN users u ON u.id = v.vet_id WHERE v.signed = 0 ORDER BY v.on_date"),
                "refills": self.db.rows("SELECT r.id, r.requested_at, p.name AS pet_name, m.name AS med FROM refill_requests r JOIN prescriptions rx ON rx.id = r.prescription_id JOIN pets p ON p.id = rx.pet_id JOIN medications m ON m.id = rx.medication_id WHERE r.status = 'pending'"),
                "labs": self.db.rows("SELECT o.id, p.name AS pet_name, t.name FROM lab_orders o JOIN pets p ON p.id = o.pet_id JOIN lab_tests t ON t.id = o.test_id WHERE o.status = 'ordered'"),
                "low_stock": self.db.rows("SELECT id, name, stock, reorder_level FROM medications WHERE stock <= reorder_level ORDER BY stock"),
                "boarding_in": self.db.rows("SELECT s.id, s.check_in, s.check_out, s.status, p.name AS pet_name, k.code FROM stays s JOIN pets p ON p.id = s.pet_id JOIN kennels k ON k.id = s.kennel_id WHERE s.status IN ('booked','in') AND s.check_in <= ? AND s.check_out >= ? ORDER BY s.check_in", [d, d]),
                "vacc_due": self.db.rows("SELECT p.id AS pet_id, p.name AS pet_name, u.name AS owner_name, v.name AS vaccine, x.next_due FROM vaccinations x "
                                         "JOIN vaccines v ON v.id = x.vaccine_id JOIN pets p ON p.id = x.pet_id LEFT JOIN users u ON u.id = p.owner_id "
                                         "WHERE x.given_on = (SELECT MAX(given_on) FROM vaccinations y WHERE y.pet_id = x.pet_id AND y.vaccine_id = x.vaccine_id) "
                                         "AND x.next_due <= ? ORDER BY x.next_due", [(core.today() + timedelta(days=30)).isoformat()]),
                "overdue_vacc": int(self.db.value("SELECT COUNT(DISTINCT x.pet_id) FROM vaccinations x WHERE x.next_due < ? AND x.given_on = (SELECT MAX(given_on) FROM vaccinations y WHERE y.pet_id = x.pet_id AND y.vaccine_id = x.vaccine_id)", [d], 0))}

    def pharmacy(self, uid: int) -> dict[str, Any]:
        self.need(self.is_staff(uid), "Only the clinic.")
        meds = self.db.rows("SELECT * FROM medications ORDER BY name")
        for m in meds:
            m["low"] = m["stock"] <= m["reorder_level"]
        return {"meds": meds, "moves": self.db.rows("SELECT i.*, m.name FROM inventory_moves i JOIN medications m ON m.id = i.medication_id ORDER BY i.id DESC LIMIT 30"),
                "refills": self.db.rows("SELECT r.*, p.name AS pet_name, m.name AS med, rx.refills_used, rx.refills_allowed FROM refill_requests r JOIN prescriptions rx ON rx.id = r.prescription_id JOIN pets p ON p.id = rx.pet_id JOIN medications m ON m.id = rx.medication_id ORDER BY r.status = 'pending' DESC, r.id DESC LIMIT 30")}

    def labs(self, uid: int) -> list[dict[str, Any]]:
        self.need(self.is_staff(uid), "Only the clinic.")
        return self.db.rows("SELECT o.*, t.name, t.unit, t.low, t.high, p.name AS pet_name FROM lab_orders o JOIN lab_tests t ON t.id = o.test_id JOIN pets p ON p.id = o.pet_id ORDER BY o.status = 'ordered' DESC, o.id DESC LIMIT 80")

    def boarding(self, uid: int) -> dict[str, Any]:
        stays = self.db.rows("SELECT s.*, p.name AS pet_name, p.species, k.code, k.size FROM stays s JOIN pets p ON p.id = s.pet_id JOIN kennels k ON k.id = s.kennel_id WHERE s.status <> 'cancelled' ORDER BY s.check_in DESC LIMIT 80")
        if not self.is_staff(uid):
            mine = {r["id"] for r in self.db.rows("SELECT id FROM pets WHERE owner_id = ?", [uid])}
            stays = [s for s in stays if s["pet_id"] in mine]
        return {"stays": stays, "kennels": self.db.rows("SELECT * FROM kennels ORDER BY code")}

    def shelter(self, uid: int) -> dict[str, Any]:
        self.need(self.is_staff(uid), "Only the shelter team.")
        pets = self.db.rows("SELECT p.*, l.fee, l.featured FROM pets p LEFT JOIN listings l ON l.pet_id = p.id WHERE p.origin = 'shelter' AND p.shelter_status <> '' ORDER BY p.shelter_status, p.name")
        for p in pets:
            p["age"] = core.age_label(p["birth_date"])
            p["core_missing"] = self.core_missing(p["id"])
        return {"pets": pets, "fosters": self.db.rows("SELECT f.*, p.name AS pet_name, u.name AS foster_name FROM fosters f JOIN pets p ON p.id = f.pet_id JOIN users u ON u.id = f.foster_id ORDER BY f.status, f.start_on DESC")}

    def reports(self, uid: int) -> dict[str, Any]:
        self.need(self.is_admin(uid), "Only admins open reports.")
        d0 = (core.today() - timedelta(days=29)).isoformat()
        rev = self.db.rows("SELECT issued_on AS day, ROUND(SUM(total),2) AS total FROM invoices WHERE status = 'paid' AND issued_on >= ? GROUP BY issued_on ORDER BY issued_on", [d0])
        return {"revenue": rev, "by_kind": self.db.rows("SELECT kind, ROUND(SUM(total),2) AS total, COUNT(*) AS n FROM invoices WHERE status <> 'void' GROUP BY kind"),
                "open_total": float(self.db.value("SELECT SUM(total) FROM invoices WHERE status = 'open'", [], 0)), "paid_total": float(self.db.value("SELECT SUM(total) FROM invoices WHERE status = 'paid'", [], 0)),
                "by_type": self.db.rows("SELECT t.name, t.color, COUNT(*) AS n FROM appointments a JOIN appointment_types t ON t.id = a.type_id WHERE a.status <> 'cancelled' GROUP BY t.id ORDER BY n DESC"),
                "by_species": self.db.rows("SELECT species, COUNT(*) AS n FROM pets WHERE deceased = 0 GROUP BY species ORDER BY n DESC"),
                "no_shows": int(self.db.value("SELECT COUNT(*) FROM appointments WHERE status = 'no_show'", [], 0)), "late_cancels": int(self.db.value("SELECT COUNT(*) FROM appointments WHERE late_cancel = 1", [], 0)),
                "adoptions": int(self.db.value("SELECT COUNT(*) FROM applications WHERE stage = 'completed'", [], 0)), "funnel": self.db.rows("SELECT stage, COUNT(*) AS n FROM applications GROUP BY stage"),
                "pets": int(self.db.value("SELECT COUNT(*) FROM pets WHERE deceased = 0", [], 0)), "clients": int(self.db.value("SELECT COUNT(*) FROM users WHERE role = 'owner'", [], 0)),
                "top_meds": self.db.rows("SELECT m.name, SUM(rx.quantity) AS n FROM prescriptions rx JOIN medications m ON m.id = rx.medication_id GROUP BY m.id ORDER BY n DESC LIMIT 6")}

    def activity(self, uid: int) -> list[dict[str, Any]]:
        self.need(self.is_admin(uid), "Only admins open the log.")
        return self.db.rows("SELECT l.*, u.name AS who FROM activity_log l LEFT JOIN users u ON u.id = l.actor_id ORDER BY l.id DESC LIMIT 120")

    def people(self, uid: int) -> list[dict[str, Any]]:
        self.need(self.is_staff(uid), "Only the clinic.")
        return self.db.rows("SELECT u.*, (SELECT COUNT(*) FROM pets p WHERE p.owner_id = u.id) AS pets, (SELECT COALESCE(SUM(total),0) FROM invoices i WHERE i.owner_id = u.id AND i.status = 'open') AS owed FROM users u ORDER BY u.role, u.name")

    def owner_home(self, uid: int) -> dict[str, Any]:
        pets = self.my_pets(uid)
        return {"pets": pets, "upcoming": self.db.rows("SELECT a.id, a.start_at, a.status, t.name AS type_name, t.color, p.name AS pet_name, r.name AS resource FROM appointments a JOIN appointment_types t ON t.id = a.type_id JOIN pets p ON p.id = a.pet_id JOIN resources r ON r.id = a.resource_id WHERE p.owner_id = ? AND a.status IN ('booked','checked_in') AND a.start_at >= ? ORDER BY a.start_at", [uid, core.stamp()]),
                "reminders": self.db.rows("SELECT r.*, p.name AS pet_name FROM reminders r JOIN pets p ON p.id = r.pet_id WHERE p.owner_id = ? AND r.done = 0 ORDER BY r.due_on LIMIT 10", [uid]),
                "open_invoices": self.invoices(uid, None, "open"), "apps": self.applications(uid), "unread": int(self.db.value("SELECT COUNT(*) FROM messages WHERE owner_id = ? AND sender_id <> ? AND read = 0", [uid, uid], 0))}

    def my_appointments(self, uid: int) -> list[dict[str, Any]]:
        return self.db.rows("SELECT a.id, a.start_at, a.end_at, a.status, a.late_cancel, a.reason, t.name AS type_name, t.color, p.name AS pet_name, r.name AS resource FROM appointments a JOIN appointment_types t ON t.id = a.type_id JOIN pets p ON p.id = a.pet_id JOIN resources r ON r.id = a.resource_id WHERE p.owner_id = ? ORDER BY a.start_at DESC LIMIT 60", [uid])

    def my_meds(self, uid: int) -> list[dict[str, Any]]:
        return self.db.rows("SELECT rx.*, m.name AS med, m.controlled, p.name AS pet_name, (SELECT status FROM refill_requests r WHERE r.prescription_id = rx.id ORDER BY r.id DESC LIMIT 1) AS refill_status FROM prescriptions rx JOIN medications m ON m.id = rx.medication_id JOIN pets p ON p.id = rx.pet_id WHERE p.owner_id = ? ORDER BY rx.issued_on DESC", [uid])

    # ------------------------------------------------------------ messages and notifications
    def thread(self, uid: int, owner_id: int | None = None) -> list[dict[str, Any]]:
        oid = owner_id if (owner_id and self.is_staff(uid)) else uid
        rows = self.db.rows("SELECT m.*, u.name AS sender, u.role AS sender_role FROM messages m JOIN users u ON u.id = m.sender_id WHERE m.owner_id = ? ORDER BY m.id", [oid])
        self.db.run("UPDATE messages SET read = 1 WHERE owner_id = ? AND sender_id <> ?", [oid, uid])
        return rows

    def inbox(self, uid: int) -> list[dict[str, Any]]:
        self.need(self.is_staff(uid), "Only the clinic.")
        return self.db.rows("SELECT u.id, u.name, (SELECT body FROM messages m WHERE m.owner_id = u.id ORDER BY m.id DESC LIMIT 1) AS last, (SELECT COUNT(*) FROM messages m WHERE m.owner_id = u.id AND m.sender_id = u.id AND m.read = 0) AS unread FROM users u WHERE u.role = 'owner' AND EXISTS (SELECT 1 FROM messages m WHERE m.owner_id = u.id) ORDER BY unread DESC, u.name")

    def send_message(self, uid: int, body: str, owner_id: int | None = None, pet_id: int | None = None) -> int:
        self.need(bool(body.strip()), "Write a message.")
        oid = owner_id if (owner_id and self.is_staff(uid)) else uid
        self.need(self.role(oid) == "owner", "Messages go to pet parents.")
        mid = self.db.insert("messages", {"owner_id": oid, "sender_id": uid, "pet_id": pet_id, "body": body.strip(), "at": core.stamp()})
        if oid != uid:
            self.notify(oid, "New message from the clinic", body.strip()[:80], "messages")
        return mid

    def notifications(self, uid: int) -> list[dict[str, Any]]:
        return self.db.rows("SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 40", [uid])

    def read_all(self, uid: int) -> dict[str, Any]:
        self.db.run("UPDATE notifications SET read = 1 WHERE user_id = ?", [uid])
        return {"ok": True}

    def save_service(self, uid: int, name: str, category: str, price: float) -> int:
        self.need(self.is_admin(uid), "Only admins edit the price list.")
        self.need(bool(name.strip()) and price >= 0, "Name and a price of 0 or more are needed.")
        row = self.db.row("SELECT id FROM services WHERE name = ?", [name.strip()])
        if row:
            self.db.update("services", row["id"], {"category": category, "price": price})
            return int(row["id"])
        return self.db.insert("services", {"name": name.strip(), "category": category or "exam", "price": price})

    def save_listing(self, uid: int, pid: int, data: dict[str, Any]) -> int:
        self.need(self.is_staff(uid) and self.role(uid) != "vet" or self.is_admin(uid), "Only the shelter team edits listings.")
        p = self.pet(pid)
        self.need(p["origin"] == "shelter", "Only shelter pets are listed.")
        fee = float(data.get("fee") or 0)
        self.need(fee >= 0, "The fee cannot be negative.")
        row = {"headline": str(data.get("headline", "")).strip(), "story": str(data.get("story", "")).strip(), "energy": data.get("energy", "medium"), "good_kids": 1 if data.get("good_kids") else 0,
               "good_dogs": 1 if data.get("good_dogs") else 0, "good_cats": 1 if data.get("good_cats") else 0, "needs_yard": 1 if data.get("needs_yard") else 0, "fee": fee, "featured": 1 if data.get("featured") else 0}
        ex = self.db.row("SELECT id FROM listings WHERE pet_id = ?", [pid])
        if ex:
            self.db.update("listings", ex["id"], row)
            return int(ex["id"])
        return self.db.insert("listings", {"pet_id": pid, "intake_on": core.today().isoformat(), **row})

    def set_shelter_status(self, uid: int, pid: int, status: str) -> dict[str, Any]:
        self.need(self.is_staff(uid), "Only the shelter team.")
        self.need(status in ("intake", "available", "medical_hold"), "Pick intake, available or medical hold.")
        p = self.pet(pid)
        self.need(p["shelter_status"] in ("intake", "available", "medical_hold"), "This pet has an open adoption or foster.")
        if status == "available":
            self.need(self.db.row("SELECT 1 AS x FROM listings WHERE pet_id = ?", [pid]) is not None, "Create the listing first.")
        self.db.update("pets", pid, {"shelter_status": status})
        return {"status": status}
