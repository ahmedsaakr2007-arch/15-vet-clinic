"""Invoices and payments."""

from __future__ import annotations

from typing import Any

from logic import core
from logic.base import BaseMixin


class BillingMixin(BaseMixin):
    def make_invoice(self, uid: int, owner_id: int, pet_id: int | None, kind: str, lines: list[dict[str, Any]]) -> int:
        self.need(len(lines) > 0, "An invoice needs at least one line.", "R12")
        sub = 0.0
        clean = []
        for ln in lines:
            qty = float(ln.get("qty", 1) or 1)
            price = float(ln.get("unit_price", 0) or 0)
            self.need(qty > 0 and price >= 0, "Quantity and price must be positive.", "R12")
            amt = core.money(qty * price)
            sub += amt
            clean.append((str(ln.get("description", "")).strip() or "Item", qty, price, amt))
        sub = core.money(sub)
        tax = core.tax_of(sub)
        n = int(self.db.value("SELECT COUNT(*) FROM invoices", [], 0)) + 1001
        iid = self.db.insert("invoices", {"number": f"PC-{n}", "owner_id": owner_id, "pet_id": pet_id, "kind": kind, "issued_on": core.today().isoformat(), "subtotal": sub, "tax": tax, "total": core.money(sub + tax)})
        for d, q, p, a in clean:
            self.db.insert("invoice_lines", {"invoice_id": iid, "description": d, "qty": q, "unit_price": p, "amount": a})
        self.notify(owner_id, "New invoice", f"PC-{n}: {core.money(sub + tax)}", "invoices")
        self.log(uid, "invoice", f"PC-{n}", kind)
        return iid

    def invoice_visit(self, uid: int, visit_id: int) -> int:
        self.need(self.is_staff(uid), "Only the clinic can bill.")
        v = self.db.row("SELECT v.*, a.type_id FROM visits v LEFT JOIN appointments a ON a.id = v.appointment_id WHERE v.id = ?", [visit_id])
        self.need(v is not None, "Visit not found.")
        assert v is not None
        pet = self.pet(v["pet_id"])
        self.need(pet["owner_id"] is not None, "This pet has no owner to bill.")
        lines: list[dict[str, Any]] = []
        if v["type_id"]:
            t = self.db.row("SELECT * FROM appointment_types WHERE id = ?", [v["type_id"]])
            if t:
                lines.append({"description": t["name"], "qty": 1, "unit_price": t["price"]})
        for rx in self.db.rows("SELECT rx.quantity, m.name, m.price FROM prescriptions rx JOIN medications m ON m.id = rx.medication_id WHERE rx.visit_id = ?", [visit_id]):
            lines.append({"description": rx["name"], "qty": rx["quantity"], "unit_price": rx["price"]})
        for lo in self.db.rows("SELECT t.name, t.price FROM lab_orders o JOIN lab_tests t ON t.id = o.test_id WHERE o.visit_id = ?", [visit_id]):
            lines.append({"description": "Lab: " + lo["name"], "qty": 1, "unit_price": lo["price"]})
        return self.make_invoice(uid, pet["owner_id"], pet["id"], "clinic", lines)

    def invoice(self, uid: int, iid: int) -> dict[str, Any]:
        inv = self.db.row("SELECT i.*, u.name AS owner_name, p.name AS pet_name FROM invoices i JOIN users u ON u.id = i.owner_id LEFT JOIN pets p ON p.id = i.pet_id WHERE i.id = ?", [iid])
        self.need(inv is not None, "Invoice not found.")
        assert inv is not None
        self.need(inv["owner_id"] == uid or self.is_staff(uid), "Not allowed.")
        inv["lines"] = self.db.rows("SELECT * FROM invoice_lines WHERE invoice_id = ?", [iid])
        return inv

    def pay(self, uid: int, iid: int, method: str) -> dict[str, Any]:
        inv = self.invoice(uid, iid)
        self.need(inv["status"] == "open", "This invoice is already " + inv["status"] + ".", "R12")
        self.need(method in ("card", "cash", "transfer", "insurance"), "Choose a payment method.", "R13")
        self.db.update("invoices", iid, {"status": "paid", "paid_on": core.today().isoformat(), "method": method})
        self.log(uid, "payment", inv["number"], method)
        return {"paid": inv["total"]}

    def void_invoice(self, uid: int, iid: int) -> dict[str, Any]:
        self.need(self.is_admin(uid), "Only an admin voids invoices.", "R12")
        inv = self.db.row("SELECT status FROM invoices WHERE id = ?", [iid])
        self.need(inv is not None and inv["status"] == "open", "Only an open invoice can be voided.", "R12")
        self.db.update("invoices", iid, {"status": "void"})
        return {"voided": True}

    def invoices(self, uid: int, owner: int | None = None, status: str = "") -> list[dict[str, Any]]:
        sql = "SELECT i.*, u.name AS owner_name, p.name AS pet_name FROM invoices i JOIN users u ON u.id = i.owner_id LEFT JOIN pets p ON p.id = i.pet_id WHERE 1=1"
        args: list[Any] = []
        if not self.is_staff(uid):
            sql += " AND i.owner_id = ?"
            args.append(uid)
        elif owner:
            sql += " AND i.owner_id = ?"
            args.append(owner)
        if status:
            sql += " AND i.status = ?"
            args.append(status)
        return self.db.rows(sql + " ORDER BY i.issued_on DESC, i.id DESC", args)
