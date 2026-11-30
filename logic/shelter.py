"""Adoption pipeline, fosters and boarding."""

from __future__ import annotations

from typing import Any

from logic import core
from logic.billing import BillingMixin
from logic.care import CareMixin

ACTIVE_APP = ("submitted", "screening", "home_check", "approved", "on_hold")


class ShelterMixin(CareMixin, BillingMixin):
    def browse(self, uid: int, species: str = "", size: str = "", energy: str = "", q: str = "", kids: bool = False) -> list[dict[str, Any]]:
        sql = """SELECT p.id, p.name, p.species, p.breed, p.sex, p.birth_date, p.size, p.neutered, p.shelter_status, l.headline, l.energy, l.good_kids, l.good_dogs, l.good_cats, l.needs_yard, l.fee, l.featured, l.intake_on
                 FROM pets p JOIN listings l ON l.pet_id = p.id WHERE p.shelter_status IN ('available','pending')"""
        args: list[Any] = []
        for col, val in (("p.species", species), ("p.size", size), ("l.energy", energy)):
            if val:
                sql += f" AND {col} = ?"
                args.append(val)
        if q:
            sql += " AND (p.name LIKE ? OR p.breed LIKE ?)"
            args += [f"%{q}%", f"%{q}%"]
        if kids:
            sql += " AND l.good_kids = 1"
        rows = self.db.rows(sql + " ORDER BY l.featured DESC, l.intake_on DESC", args)
        home = self.db.row("SELECT * FROM users WHERE id = ?", [uid]) or {}
        favs = {r["pet_id"] for r in self.db.rows("SELECT pet_id FROM favorites WHERE user_id = ?", [uid])}
        for r in rows:
            r["age"] = core.age_label(r["birth_date"])
            r["stage"] = core.life_stage(r["species"], r["birth_date"])
            r["fit"] = core.fit_score(r, home) if home.get("role") == "owner" else None
            r["fee_total"] = core.adoption_fee(r["fee"], r["species"], r["birth_date"], bool(r["neutered"]))
            r["fav"] = r["id"] in favs
        return rows

    def listing(self, uid: int, pid: int) -> dict[str, Any]:
        p = self.pet(pid)
        l = self.db.row("SELECT * FROM listings WHERE pet_id = ?", [pid])
        self.need(l is not None, "This pet is not listed.")
        assert l is not None
        home = self.user(uid)
        l.update({"pet": p, "age": core.age_label(p["birth_date"]), "stage": core.life_stage(p["species"], p["birth_date"]), "warnings": core.compat(l, home), "fit": core.fit_score(l, home),
                  "fee_total": core.adoption_fee(l["fee"], p["species"], p["birth_date"], bool(p["neutered"])), "vaccines": self.vaccine_card(pid)["schedule"], "weights": self.db.rows("SELECT on_date, kg FROM weights WHERE pet_id = ? ORDER BY on_date", [pid]),
                  "mine": self.db.row("SELECT id, stage FROM applications WHERE pet_id = ? AND applicant_id = ? AND stage IN ('submitted','screening','home_check','approved','on_hold')", [pid, uid])})
        return l

    def toggle_fav(self, uid: int, pid: int) -> dict[str, Any]:
        if self.db.row("SELECT 1 AS x FROM favorites WHERE user_id = ? AND pet_id = ?", [uid, pid]):
            self.db.run("DELETE FROM favorites WHERE user_id = ? AND pet_id = ?", [uid, pid])
            return {"fav": False}
        self.db.insert("favorites", {"user_id": uid, "pet_id": pid})
        return {"fav": True}

    def apply(self, uid: int, pid: int, why: str, experience: str = "") -> int:
        self.need(self.role(uid) == "owner", "Only pet parents apply.")
        p = self.pet(pid)
        self.need(p["shelter_status"] == "available", "This pet is not available.", "R15")
        self.need(not self.db.row("SELECT 1 AS x FROM applications WHERE pet_id = ? AND applicant_id = ? AND stage IN ('submitted','screening','home_check','approved','on_hold')", [pid, uid]), "You already have an active application for this pet.", "R15")
        n = int(self.db.value("SELECT COUNT(*) FROM applications WHERE applicant_id = ? AND stage IN ('submitted','screening','home_check','approved','on_hold')", [uid], 0))
        self.need(n < 3, "You can have at most 3 active applications.", "R15")
        self.need(len(why.strip()) >= 15, "Tell us why in at least 15 characters.", "R15")
        l = self.db.row("SELECT * FROM listings WHERE pet_id = ?", [pid])
        home = self.user(uid)
        warns = core.compat(l or {}, home)
        aid = self.db.insert("applications", {"pet_id": pid, "applicant_id": uid, "submitted_on": core.today().isoformat(), "why": why.strip(), "experience": experience.strip(), "score": core.fit_score(l or {}, home), "warnings": "; ".join(warns)})
        for s in self.db.rows("SELECT id FROM users WHERE role IN ('admin','reception') AND active = 1"):
            self.notify(s["id"], "New adoption application", f"{p['name']} from {home['name']}", "applications")
        self.log(uid, "application", p["name"])
        return aid

    def applications(self, uid: int, stage: str = "") -> list[dict[str, Any]]:
        sql = "SELECT a.*, p.name AS pet_name, p.species, u.name AS applicant FROM applications a JOIN pets p ON p.id = a.pet_id JOIN users u ON u.id = a.applicant_id WHERE 1=1"
        args: list[Any] = []
        if not self.is_staff(uid):
            sql += " AND a.applicant_id = ?"
            args.append(uid)
        if stage:
            sql += " AND a.stage = ?"
            args.append(stage)
        return self.db.rows(sql + " ORDER BY a.submitted_on DESC, a.id DESC", args)

    def advance(self, uid: int, app_id: int, stage: str, note: str = "", when: str = "", ok: bool | None = None) -> dict[str, Any]:
        self.need(self.is_staff(uid) and self.role(uid) != "vet" or self.is_admin(uid), "Only the shelter team moves applications.")
        a = self.db.row("SELECT * FROM applications WHERE id = ?", [app_id])
        self.need(a is not None, "Application not found.")
        assert a is not None
        p = self.pet(a["pet_id"])
        cur = a["stage"]
        self.need(cur in ACTIVE_APP, "This application is closed.", "R16")
        vals: dict[str, Any] = {"decided_by": uid, "decision_note": note.strip()}
        if stage == "screening":
            self.need(cur == "submitted", "Screening comes after submitted.", "R16")
        elif stage == "home_check":
            self.need(cur == "screening", "Screen the application first.", "R16")
            self.need(bool(when), "Pick a home check date.", "R16")
            vals["home_check_on"] = when
        elif stage == "approved":
            self.need(cur == "home_check", "Do the home check first.", "R16")
            self.need(ok is True or a["home_check_ok"] == 1, "The home check must pass.", "R16")
            self.need(p["shelter_status"] == "available", "The pet is no longer available.", "R16")
            vals["home_check_ok"] = 1
            self.db.update("pets", p["id"], {"shelter_status": "pending"})
            for o in self.db.rows("SELECT id, applicant_id FROM applications WHERE pet_id = ? AND id <> ? AND stage IN ('submitted','screening','home_check')", [p["id"], app_id]):
                self.db.update("applications", o["id"], {"stage": "on_hold"})
                self.notify(o["applicant_id"], "Application on hold", f"{p['name']} has another approved applicant.", "applications")
        elif stage == "declined":
            vals["home_check_ok"] = 0 if cur == "home_check" else a["home_check_ok"]
            if cur == "approved":
                self.db.update("pets", p["id"], {"shelter_status": "available"})
        else:
            self.need(False, "Unknown stage.", "R16")
        self.db.update("applications", app_id, {"stage": stage, **vals})
        self.notify(a["applicant_id"], f"Application: {stage.replace('_', ' ')}", p["name"], "applications")
        self.log(uid, f"application {stage}", p["name"])
        if stage == "declined":
            self.release_holds(p["id"])
        return {"stage": stage}

    def release_holds(self, pid: int) -> None:
        if self.db.row("SELECT 1 AS x FROM applications WHERE pet_id = ? AND stage = 'approved'", [pid]):
            return
        for o in self.db.rows("SELECT id FROM applications WHERE pet_id = ? AND stage = 'on_hold'", [pid]):
            self.db.update("applications", o["id"], {"stage": "screening"})

    def withdraw(self, uid: int, app_id: int) -> dict[str, Any]:
        a = self.db.row("SELECT * FROM applications WHERE id = ?", [app_id])
        self.need(a is not None and a["applicant_id"] == uid, "Not your application.")
        assert a is not None
        self.need(a["stage"] in ACTIVE_APP, "This application is closed.")
        self.db.update("applications", app_id, {"stage": "withdrawn"})
        if a["stage"] == "approved":
            self.db.update("pets", a["pet_id"], {"shelter_status": "available"})
        self.release_holds(a["pet_id"])
        return {"withdrawn": True}

    def adoption_invoice(self, uid: int, app_id: int) -> int:
        self.need(self.is_staff(uid), "Only the shelter team can bill.")
        a = self.db.row("SELECT * FROM applications WHERE id = ?", [app_id])
        self.need(a is not None and a["stage"] == "approved", "Only an approved application is billed.", "R17")
        assert a is not None
        if a["invoice_id"]:
            return int(a["invoice_id"])
        p = self.pet(a["pet_id"])
        l = self.db.row("SELECT fee FROM listings WHERE pet_id = ?", [p["id"]])
        fee = core.adoption_fee(float(l["fee"]) if l else 0.0, p["species"], p["birth_date"], bool(p["neutered"]))
        iid = self.make_invoice(uid, a["applicant_id"], p["id"], "adoption", [{"description": f"Adoption fee: {p['name']}", "qty": 1, "unit_price": fee}])
        self.db.update("applications", app_id, {"invoice_id": iid})
        return iid

    def complete_adoption(self, uid: int, app_id: int) -> dict[str, Any]:
        self.need(self.is_staff(uid), "Only the shelter team can hand over a pet.")
        a = self.db.row("SELECT * FROM applications WHERE id = ?", [app_id])
        self.need(a is not None and a["stage"] == "approved", "Only an approved application can be completed.", "R16")
        assert a is not None
        p = self.pet(a["pet_id"])
        inv = self.db.row("SELECT status FROM invoices WHERE id = ?", [a["invoice_id"]]) if a["invoice_id"] else None
        self.need(inv is not None and inv["status"] == "paid", "The adoption fee must be paid first.", "R16")
        missing = self.core_missing(p["id"])
        self.need(not missing, "Core vaccines missing or overdue: " + ", ".join(missing), "R16")
        self.db.update("pets", p["id"], {"owner_id": a["applicant_id"], "origin": "shelter", "shelter_status": "adopted"})
        self.db.update("applications", app_id, {"stage": "completed"})
        self.db.run("UPDATE fosters SET status = 'ended', end_on = ? WHERE pet_id = ? AND status = 'active'", [core.today().isoformat(), p["id"]])
        self.notify(a["applicant_id"], "Welcome home " + p["name"], "The adoption is complete.", "pets")
        self.log(uid, "adoption completed", p["name"])
        return {"owner_id": a["applicant_id"]}

    def core_missing(self, pid: int) -> list[str]:
        card = self.vaccine_card(pid)["schedule"]
        return [r["name"] for r in card if r["core"] and r["status"] in ("never", "overdue")]

    # ------------------------------------------------------------ fosters
    def start_foster(self, uid: int, pid: int, foster_id: int, note: str = "") -> int:
        self.need(self.is_staff(uid), "Only the shelter team assigns fosters.")
        p = self.pet(pid)
        self.need(p["origin"] == "shelter" and p["shelter_status"] in ("intake", "available", "medical_hold"), "Only a shelter pet waiting for a home can be fostered.", "R19")
        n = int(self.db.value("SELECT COUNT(*) FROM fosters WHERE foster_id = ? AND status = 'active'", [foster_id], 0))
        self.need(n < 2, "This foster already has 2 pets.", "R19")
        self.need(self.role(foster_id) == "owner", "Choose a pet parent as foster.")
        fid = self.db.insert("fosters", {"pet_id": pid, "foster_id": foster_id, "start_on": core.today().isoformat(), "note": note.strip()})
        self.db.update("pets", pid, {"shelter_status": "fostered"})
        self.notify(foster_id, "Foster placement", p["name"], "pets")
        return fid

    def end_foster(self, uid: int, fid: int) -> dict[str, Any]:
        self.need(self.is_staff(uid), "Only the shelter team ends fosters.")
        f = self.db.row("SELECT * FROM fosters WHERE id = ? AND status = 'active'", [fid])
        self.need(f is not None, "Foster not found.")
        assert f is not None
        self.db.update("fosters", fid, {"status": "ended", "end_on": core.today().isoformat()})
        self.db.update("pets", f["pet_id"], {"shelter_status": "available"})
        return {"ended": True}

    # ------------------------------------------------------------ boarding
    def kennels_free(self, check_in: str, check_out: str, pet_id: int) -> list[dict[str, Any]]:
        p = self.pet(pet_id)
        out = []
        for k in self.db.rows("SELECT * FROM kennels ORDER BY code"):
            if p["species"] not in k["species"].split(","):
                continue
            if core.SIZE_ORDER[k["size"]] < core.SIZE_ORDER[p["size"]]:
                continue
            busy = self.db.row("SELECT 1 AS x FROM stays WHERE kennel_id = ? AND status IN ('booked','in') AND check_in < ? AND check_out > ?", [k["id"], check_out, check_in])
            if not busy:
                out.append(k)
        return out

    def book_stay(self, uid: int, pet_id: int, kennel_id: int, check_in: str, check_out: str, notes: str = "") -> int:
        p = self.pet(pet_id)
        self.need(self.can_see_pet(uid, p), "This is not your pet.")
        self.need(core.pday(check_out) > core.pday(check_in), "Check-out must be after check-in.", "R20")
        self.need(core.pday(check_in) >= core.today(), "Check-in cannot be in the past.", "R20")
        missing = self.core_missing(pet_id)
        self.need(not missing, "Core vaccines missing or overdue: " + ", ".join(missing), "R20")
        free = {k["id"] for k in self.kennels_free(check_in, check_out, pet_id)}
        self.need(kennel_id in free, "That kennel is not free or too small for this pet.", "R20")
        self.need(not self.db.row("SELECT 1 AS x FROM stays WHERE pet_id = ? AND status IN ('booked','in') AND check_in < ? AND check_out > ?", [pet_id, check_out, check_in]), "This pet already has a stay on these dates.", "R20")
        return self.db.insert("stays", {"pet_id": pet_id, "kennel_id": kennel_id, "check_in": check_in, "check_out": check_out, "notes": notes.strip()})

    def stay_step(self, uid: int, stay_id: int, action: str) -> dict[str, Any]:
        s = self.db.row("SELECT s.*, k.rate FROM stays s JOIN kennels k ON k.id = s.kennel_id WHERE s.id = ?", [stay_id])
        self.need(s is not None, "Stay not found.")
        assert s is not None
        p = self.pet(s["pet_id"])
        if action == "cancel":
            self.need(self.can_see_pet(uid, p) and s["status"] == "booked", "Only a booked stay can be cancelled.", "R20")
            self.db.update("stays", stay_id, {"status": "cancelled"})
        elif action == "in":
            self.need(self.is_staff(uid) and s["status"] == "booked", "Check-in is done by the clinic for a booked stay.", "R20")
            self.db.update("stays", stay_id, {"status": "in"})
        elif action == "out":
            self.need(self.is_staff(uid) and s["status"] == "in", "Check-out needs a pet that is in.", "R20")
            n = max(1, core.nights(s["check_in"], s["check_out"]))
            iid = 0
            if p["owner_id"]:
                iid = self.make_invoice(uid, p["owner_id"], p["id"], "boarding", [{"description": f"Boarding {p['name']} ({n} nights)", "qty": n, "unit_price": s["rate"]}])
            self.db.update("stays", stay_id, {"status": "out", "invoice_id": iid or None})
        else:
            self.need(False, "Unknown step.")
        return {"status": action}
