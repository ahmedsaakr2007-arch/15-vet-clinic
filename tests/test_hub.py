# pyright: reportOptionalSubscript=false
"""Business rule tests of PawsCare (R1-R20). Run: python -m unittest discover -s tests -v"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database  # noqa: E402
from data.seed import seed  # noqa: E402
from logic import core  # noqa: E402
from logic.exceptions import ValidationError  # noqa: E402
from logic.hub import PawsCareHub  # noqa: E402


class HubTest(unittest.TestCase):
    path: str
    hub: PawsCareHub

    @classmethod
    def setUpClass(cls):
        cls.path = os.path.join(tempfile.mkdtemp(), "t.db")
        seed(cls.path)
        cls.hub = PawsCareHub(Database(cls.path))

    def setUp(self):
        self.db = self.hub.db
        self.vet = self.db.value("SELECT id FROM users WHERE role='vet' ORDER BY id LIMIT 1")
        self.desk = self.db.value("SELECT id FROM users WHERE role='reception' LIMIT 1")
        self.admin = self.db.value("SELECT id FROM users WHERE role='admin' LIMIT 1")
        self.owner = self.db.value("SELECT id FROM users WHERE role='owner' ORDER BY id LIMIT 1")
        self.pet = self.db.value("SELECT id FROM pets WHERE owner_id = ? AND species='dog' ORDER BY id LIMIT 1", [self.owner])
        self.res = self.db.value("SELECT id FROM resources WHERE kind='vet' ORDER BY id DESC LIMIT 1")
        self.typ = self.db.value("SELECT id FROM appointment_types WHERE code='consult'")

    def bad(self, rule, fn, *a):
        with self.assertRaises(ValidationError) as cm:
            fn(*a)
        if rule:
            self.assertEqual(getattr(cm.exception, "rule", None), rule)

    def slot(self, days=40, hour=9, minute=0):
        d = datetime.now() + timedelta(days=days)
        while d.weekday() == 6:
            d += timedelta(days=1)
        return d.replace(hour=hour, minute=minute, second=0, microsecond=0)

    def test_core_helpers(self):
        self.assertEqual(core.vaccine_status((core.today() - timedelta(days=1)).isoformat()), "overdue")
        self.assertEqual(core.vaccine_status((core.today() + timedelta(days=10)).isoformat()), "due_soon")
        self.assertEqual(core.vaccine_status((core.today() + timedelta(days=90)).isoformat()), "current")
        self.assertEqual(core.lab_flag(5, 10, 20), "low")
        self.assertEqual(core.lab_flag(25, 10, 20), "high")
        self.assertEqual(core.dose_mg(0.5, 10), 5.0)
        self.assertEqual(core.tax_of(100), 14.0)

    def test_r1_hours_and_overlap(self):
        s = self.slot(41, 7)
        self.bad("R1", self.hub.book, self.owner, self.pet, self.typ, self.res, core.stamp(s))
        s = self.slot(42, 17, 45)
        self.bad("R1", self.hub.book, self.owner, self.pet, self.typ, self.res, core.stamp(s))
        s = self.slot(43, 10)
        self.hub.book(self.owner, self.pet, self.typ, self.res, core.stamp(s))
        other = self.db.value("SELECT id FROM pets WHERE owner_id = ? AND id <> ? LIMIT 1", [self.owner, self.pet]) or self.pet
        self.bad("R1", self.hub.book, self.owner, other, self.typ, self.res, core.stamp(s + timedelta(minutes=15)))

    def test_r2_grid_and_future(self):
        self.bad("R2", self.hub.book, self.owner, self.pet, self.typ, self.res, core.stamp(self.slot(44, 10, 7)))
        self.bad("R2", self.hub.book, self.owner, self.pet, self.typ, self.res, core.stamp(datetime.now() - timedelta(days=2)))

    def test_r3_pet_not_double_booked(self):
        s = self.slot(45, 11)
        self.hub.book(self.owner, self.pet, self.typ, self.res, core.stamp(s))
        res2 = self.db.value("SELECT id FROM resources WHERE kind='vet' ORDER BY id LIMIT 1")
        self.bad("R3", self.hub.book, self.owner, self.pet, self.typ, res2, core.stamp(s))

    def test_r4_status_flow_and_late_cancel(self):
        s = self.slot(46, 12)
        aid = self.hub.book(self.owner, self.pet, self.typ, self.res, core.stamp(s))
        self.bad("R4", self.hub.move_status, self.desk, aid, "completed")
        self.bad("R4", self.hub.move_status, self.desk, aid, "no_show")
        self.assertFalse(self.hub.move_status(self.owner, aid, "cancelled")["late_cancel"])
        soon = datetime.now() + timedelta(hours=1)
        row = self.db.row("SELECT id FROM appointments WHERE status='booked' AND start_at > ? LIMIT 1", [core.stamp()])
        self.assertIsNotNone(row)
        self.db.update("appointments", row["id"], {"start_at": core.stamp(soon), "end_at": core.stamp(soon + timedelta(minutes=30))})
        owner = self.db.value("SELECT p.owner_id FROM appointments a JOIN pets p ON p.id = a.pet_id WHERE a.id = ?", [row["id"]])
        self.assertTrue(self.hub.move_status(owner, row["id"], "cancelled")["late_cancel"])

    def test_r5_vaccine_species_and_repeat(self):
        cat = self.db.value("SELECT id FROM pets WHERE species='cat' AND owner_id IS NOT NULL LIMIT 1")
        dhpp = self.db.value("SELECT id FROM vaccines WHERE name='DHPP'")
        self.bad("R5", self.hub.give_vaccine, self.vet, cat, dhpp, core.today().isoformat())
        fvrcp = self.db.value("SELECT id FROM vaccines WHERE name='FeLV'")
        self.db.run("DELETE FROM vaccinations WHERE pet_id = ? AND vaccine_id = ?", [cat, fvrcp])
        self.hub.give_vaccine(self.vet, cat, fvrcp, core.today().isoformat(), "T1")
        self.bad("R5", self.hub.give_vaccine, self.vet, cat, fvrcp, core.today().isoformat())
        row = self.db.row("SELECT * FROM vaccinations WHERE pet_id = ? AND vaccine_id = ?", [cat, fvrcp])
        self.assertEqual(core.pday(row["next_due"]) - core.pday(row["given_on"]), timedelta(days=365))
        self.bad("R5", self.hub.give_vaccine, self.vet, cat, fvrcp, (core.today() + timedelta(days=3)).isoformat())

    def test_r7_r8_r9_r10_medication(self):
        pid = self.db.value("SELECT id FROM pets WHERE species='dog' AND owner_id IS NOT NULL AND allergies = '' LIMIT 1")
        amox = self.db.value("SELECT id FROM medications WHERE name LIKE 'Amoxicillin%'")
        self.db.run("UPDATE medications SET stock = 500 WHERE id = ?", [amox])
        out = self.hub.prescribe(self.vet, pid, amox, None, 2, 7, 1)
        kg = self.hub.last_weight(pid)
        self.assertAlmostEqual(out["dose_mg"], round(12.5 * kg, 1), places=1)
        self.bad("R8", self.hub.prescribe, self.vet, pid, amox, None, 2, 99, 0)
        ctrl = self.db.value("SELECT id FROM medications WHERE controlled = 1 AND species LIKE '%dog%' LIMIT 1")
        self.bad("R8", self.hub.prescribe, self.vet, pid, ctrl, None, 1, 7, 2)
        self.bad("R9", self.hub.stock_move, self.vet, amox, -10000, "x")
        self.bad("R9", self.hub.stock_move, self.desk, ctrl, -1, "x")
        allergic = self.db.value("SELECT id FROM pets WHERE allergies = 'penicillin' AND species IN ('dog','cat') LIMIT 1")
        pen = self.db.value("SELECT id FROM medications WHERE name LIKE 'Amoxicillin%'")
        self.db.run("UPDATE pets SET allergies = 'amoxicillin' WHERE id = ?", [allergic])
        self.bad("R10", self.hub.prescribe, self.vet, allergic, pen, None, 1, 5, 0)

    def test_r8_refill_rules(self):
        rx = self.db.row("SELECT rx.id, p.owner_id FROM prescriptions rx JOIN pets p ON p.id = rx.pet_id JOIN medications m ON m.id = rx.medication_id WHERE m.controlled = 0 AND rx.refills_allowed > 0 AND p.owner_id IS NOT NULL LIMIT 1")
        self.assertIsNotNone(rx)
        self.db.run("UPDATE prescriptions SET issued_on = ?, refills_used = 0, active = 1 WHERE id = ?", [(core.today() - timedelta(days=1)).isoformat(), rx["id"]])
        self.db.run("UPDATE prescriptions SET days = 30 WHERE id = ?", [rx["id"]])
        self.bad("R8", self.hub.request_refill, rx["owner_id"], rx["id"])
        self.db.run("UPDATE prescriptions SET issued_on = ? WHERE id = ?", [(core.today() - timedelta(days=29)).isoformat(), rx["id"]])
        self.db.run("DELETE FROM refill_requests WHERE prescription_id = ?", [rx["id"]])
        rid = self.hub.request_refill(rx["owner_id"], rx["id"])
        self.bad("R8", self.hub.request_refill, rx["owner_id"], rx["id"])
        self.db.run("UPDATE medications SET stock = stock + 500 WHERE id = (SELECT medication_id FROM prescriptions WHERE id = ?)", [rx["id"]])
        self.assertTrue(self.hub.answer_refill(self.vet, rid, True)["approved"])

    def test_r11_sign_needs_all_parts(self):
        pid = self.pet
        aid = self.hub.book(self.owner, pid, self.typ, self.res, core.stamp(self.slot(47, 9)))
        self.db.update("appointments", aid, {"start_at": core.stamp(datetime.now() - timedelta(minutes=30)), "end_at": core.stamp(datetime.now())})
        vid = self.hub.open_visit(self.vet, aid)
        self.bad("R11", self.hub.sign_visit, self.vet, vid)
        self.hub.save_visit(self.vet, vid, {"subjective": "s", "objective": "o", "assessment": "a", "plan": "p"})
        self.bad("R11", self.hub.sign_visit, self.vet, vid)
        self.hub.save_visit(self.vet, vid, {"weight_kg": 12.5})
        self.hub.sign_visit(self.vet, vid)
        self.bad("R11", self.hub.save_visit, self.vet, vid, {"plan": "changed"})
        self.assertEqual(self.db.value("SELECT status FROM appointments WHERE id = ?", [aid], ""), "completed")

    def test_r12_r13_invoice(self):
        iid = self.hub.make_invoice(self.desk, self.owner, self.pet, "clinic", [{"description": "A", "qty": 2, "unit_price": 100}])
        inv = self.hub.invoice(self.desk, iid)
        self.assertEqual((inv["subtotal"], inv["tax"], inv["total"]), (200.0, 28.0, 228.0))
        self.bad("R12", self.hub.make_invoice, self.desk, self.owner, self.pet, "clinic", [])
        self.bad("R13", self.hub.pay, self.owner, iid, "bitcoin")
        self.hub.pay(self.owner, iid, "card")
        self.bad("R12", self.hub.pay, self.owner, iid, "card")
        self.bad("R12", self.hub.void_invoice, self.admin, iid)
        i2 = self.hub.make_invoice(self.desk, self.owner, self.pet, "clinic", [{"description": "B", "qty": 1, "unit_price": 10}])
        self.bad("R12", self.hub.void_invoice, self.desk, i2)
        self.assertTrue(self.hub.void_invoice(self.admin, i2)["voided"])

    def test_r14_lab_flag(self):
        t = self.db.row("SELECT * FROM lab_tests WHERE code='ALT'")
        oid = self.hub.order_lab(self.vet, self.pet, t["id"], None)
        self.assertEqual(self.hub.result_lab(self.vet, oid, 400)["flag"], "high")
        self.bad(None, self.hub.result_lab, self.vet, oid, 50)

    def adopter(self, n):
        return self.db.value("SELECT id FROM users WHERE role='owner' ORDER BY id LIMIT 1 OFFSET ?", [n])

    def test_r15_application_limits(self):
        pets = [r["id"] for r in self.db.rows("SELECT id FROM pets WHERE shelter_status='available'")]
        who = self.db.value("SELECT id FROM users WHERE role='owner' AND id NOT IN (SELECT applicant_id FROM applications) LIMIT 1")
        self.bad("R15", self.hub.apply, who, pets[0], "short")
        self.hub.apply(who, pets[0], "We love animals and have a home ready.")
        self.bad("R15", self.hub.apply, who, pets[0], "We love animals and have a home ready.")
        self.hub.apply(who, pets[1], "We love animals and have a home ready.")
        self.hub.apply(who, pets[2], "We love animals and have a home ready.")
        self.bad("R15", self.hub.apply, who, pets[3], "We love animals and have a home ready.")
        fost = self.db.value("SELECT id FROM pets WHERE shelter_status='fostered'")
        self.bad("R15", self.hub.apply, who, fost, "We love animals and have a home ready.")

    def test_r16_approval_flow_and_completion(self):
        pet = self.db.value("SELECT p.id FROM pets p WHERE p.shelter_status='available' AND p.id NOT IN (SELECT pet_id FROM applications) LIMIT 1")
        a1, a2 = self.adopter(8), self.adopter(9)
        x = self.hub.apply(a1, pet, "We would give this pet a loving home.")
        y = self.hub.apply(a2, pet, "We would give this pet a loving home too.")
        self.bad("R16", self.hub.advance, self.admin, x, "approved")
        self.hub.advance(self.admin, x, "screening")
        self.bad("R16", self.hub.advance, self.admin, x, "approved")
        self.hub.advance(self.admin, x, "home_check", "", core.today().isoformat())
        self.hub.advance(self.admin, x, "approved", "", "", True)
        self.assertEqual(self.db.value("SELECT shelter_status FROM pets WHERE id = ?", [pet], ""), "pending")
        self.assertEqual(self.db.value("SELECT stage FROM applications WHERE id = ?", [y], ""), "on_hold")
        self.bad("R16", self.hub.complete_adoption, self.admin, x)
        iid = self.hub.adoption_invoice(self.admin, x)
        self.bad("R16", self.hub.complete_adoption, self.admin, x)
        self.hub.pay(a1, iid, "card")
        for v in self.db.rows("SELECT id, species, interval_days FROM vaccines WHERE core = 1"):
            sp = self.db.value("SELECT species FROM pets WHERE id = ?", [pet], "")
            if sp in self.db.value("SELECT species FROM vaccines WHERE id = ?", [v["id"]], ""):
                self.db.run("DELETE FROM vaccinations WHERE pet_id = ? AND vaccine_id = ?", [pet, v["id"]])
                self.db.insert("vaccinations", {"pet_id": pet, "vaccine_id": v["id"], "given_on": core.today().isoformat(), "next_due": (core.today() + timedelta(days=300)).isoformat()})
        self.hub.complete_adoption(self.admin, x)
        self.assertEqual(self.db.value("SELECT owner_id FROM pets WHERE id = ?", [pet], 0), a1)

    def test_r17_fee(self):
        young = (core.today() - timedelta(days=100)).isoformat()
        old = (core.today() - timedelta(days=365 * 12)).isoformat()
        self.assertEqual(core.adoption_fee(100, "dog", young, True), 125.0)
        self.assertEqual(core.adoption_fee(100, "dog", old, True), 70.0)
        self.assertEqual(core.adoption_fee(100, "dog", old, False), 110.0)

    def test_r18_compat(self):
        w = core.compat({"good_kids": 0, "good_dogs": 1, "good_cats": 1, "needs_yard": 1, "energy": "high"}, {"home_kids": 1, "yard": 0, "home_type": "flat"})
        self.assertEqual(len(w), 3)
        self.assertEqual(core.fit_score({"good_kids": 1, "good_dogs": 1, "good_cats": 1}, {}), 100)

    def test_r19_foster_limit(self):
        foster = self.adopter(10)
        pets = [r["id"] for r in self.db.rows("SELECT id FROM pets WHERE origin='shelter' AND shelter_status IN ('intake','available')")]
        self.hub.start_foster(self.admin, pets[0], foster)
        self.hub.start_foster(self.admin, pets[1], foster)
        self.bad("R19", self.hub.start_foster, self.admin, pets[2], foster)
        self.bad("R19", self.hub.start_foster, self.admin, self.pet, self.adopter(11))

    def test_r20_boarding(self):
        pid = self.db.value("SELECT id FROM pets WHERE species='dog' AND size='medium' AND owner_id IS NOT NULL LIMIT 1")
        owner = self.db.value("SELECT owner_id FROM pets WHERE id = ?", [pid])
        for v in self.db.rows("SELECT id FROM vaccines WHERE core = 1 AND species LIKE '%dog%'"):
            self.db.run("DELETE FROM vaccinations WHERE pet_id = ? AND vaccine_id = ?", [pid, v["id"]])
        a, b = (core.today() + timedelta(days=60)).isoformat(), (core.today() + timedelta(days=63)).isoformat()
        self.bad("R20", self.hub.book_stay, owner, pid, 4, a, b)
        for v in self.db.rows("SELECT id FROM vaccines WHERE core = 1 AND species LIKE '%dog%'"):
            self.db.insert("vaccinations", {"pet_id": pid, "vaccine_id": v["id"], "given_on": core.today().isoformat(), "next_due": (core.today() + timedelta(days=200)).isoformat()})
        self.bad("R20", self.hub.book_stay, owner, pid, 4, b, a)
        free = self.hub.kennels_free(a, b, pid)
        self.assertTrue(all(k["size"] != "small" for k in free))
        sid = self.hub.book_stay(owner, pid, free[0]["id"], a, b)
        self.assertNotIn(free[0]["id"], [k["id"] for k in self.hub.kennels_free(a, b, pid)])
        self.bad("R20", self.hub.stay_step, self.desk, sid, "out")
        self.hub.stay_step(self.desk, sid, "in")
        self.hub.stay_step(self.desk, sid, "out")
        inv = self.db.row("SELECT * FROM invoices WHERE kind='boarding' ORDER BY id DESC LIMIT 1")
        self.assertEqual(inv["subtotal"], 3 * free[0]["rate"])

    def test_dashboards_load(self):
        self.assertTrue(self.hub.today_board(self.desk)["appointments"] is not None)
        self.assertIn("revenue", self.hub.reports(self.admin))
        self.assertTrue(len(self.hub.browse(self.owner)) > 3)
        self.bad(None, self.hub.reports, self.owner)
        self.assertIn("pets", self.hub.owner_home(self.owner))


if __name__ == "__main__":
    unittest.main()
