"""JSON routes of the PawsCare web app. The signed-in person is passed as ?u=ID."""

from __future__ import annotations

from typing import Any, Callable

from logic.hub import PawsCareHub

Route = Callable[[dict, dict], Any]


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _f(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def build_routes(hub: PawsCareHub) -> dict[str, Route]:
    def me(q: dict, b: dict) -> int:
        return _int(q.get("u", b.get("u")), 0)

    def opt(v: Any) -> int | None:
        n = _int(v)
        return n or None

    def signin(q: dict, b: dict) -> Any:

        """The demo account the listing hands out. Nothing changes here."""

        hub.need(str(b.get("user", "")).strip().lower() == "demo" and str(b.get("pass", "")) == "demo1234",

                 "Wrong username or password.")

        return {"ok": True}


    routes: dict[str, Route] = {
        "/api/who": lambda q, b: hub.who(),

        "/api/signin": signin,
        "/api/lookups": lambda q, b: hub.lookups(),
        "/api/search": lambda q, b: hub.search(me(q, b), q.get("q", "")),
        "/api/notifications": lambda q, b: hub.notifications(me(q, b)),
        "/api/notifications/read": lambda q, b: hub.read_all(me(q, b)),
        # pet parent
        "/api/owner/home": lambda q, b: hub.owner_home(me(q, b)),
        "/api/pets": lambda q, b: hub.my_pets(me(q, b)),
        "/api/pet": lambda q, b: hub.pet_detail(me(q, b), _int(q.get("id"))),
        "/api/pet/save": lambda q, b: hub.save_pet(me(q, b), b),
        "/api/appointments": lambda q, b: hub.my_appointments(me(q, b)),
        "/api/slots": lambda q, b: hub.slots(_int(q.get("resource")), _int(q.get("type")), q.get("day", "")),
        "/api/book": lambda q, b: hub.book(me(q, b), _int(b.get("pet")), _int(b.get("type")), _int(b.get("resource")), str(b.get("start", "")), str(b.get("reason", ""))),
        "/api/appointment/confirmation": lambda q, b: hub.booking_confirmation(me(q, b), _int(q.get("id"))),
        "/api/appointment/status": lambda q, b: hub.move_status(me(q, b), _int(b.get("id")), str(b.get("status", ""))),
        "/api/meds": lambda q, b: hub.my_meds(me(q, b)),
        "/api/refill/request": lambda q, b: hub.request_refill(me(q, b), _int(b.get("id")), str(b.get("note", ""))),
        "/api/invoices": lambda q, b: hub.invoices(me(q, b), opt(q.get("owner")), q.get("status", "")),
        "/api/invoice": lambda q, b: hub.invoice(me(q, b), _int(q.get("id"))),
        "/api/invoice/pay": lambda q, b: hub.pay(me(q, b), _int(b.get("id")), str(b.get("method", ""))),
        "/api/thread": lambda q, b: hub.thread(me(q, b), opt(q.get("owner"))),
        "/api/message": lambda q, b: hub.send_message(me(q, b), str(b.get("body", "")), opt(b.get("owner")), opt(b.get("pet"))),
        # adoption browse (all signed-in people)
        "/api/adopt": lambda q, b: hub.browse(me(q, b), q.get("species", ""), q.get("size", ""), q.get("energy", ""), q.get("q", ""), q.get("kids") == "1"),
        "/api/adopt/pet": lambda q, b: hub.listing(me(q, b), _int(q.get("id"))),
        "/api/adopt/fav": lambda q, b: hub.toggle_fav(me(q, b), _int(b.get("id"))),
        "/api/adopt/apply": lambda q, b: hub.apply(me(q, b), _int(b.get("pet")), str(b.get("why", "")), str(b.get("experience", ""))),
        "/api/applications": lambda q, b: hub.applications(me(q, b), q.get("stage", "")),
        "/api/application/withdraw": lambda q, b: hub.withdraw(me(q, b), _int(b.get("id"))),
        "/api/boarding": lambda q, b: hub.boarding(me(q, b)),
        "/api/boarding/free": lambda q, b: hub.kennels_free(q.get("in", ""), q.get("out", ""), _int(q.get("pet"))),
        "/api/boarding/book": lambda q, b: hub.book_stay(me(q, b), _int(b.get("pet")), _int(b.get("kennel")), str(b.get("check_in", "")), str(b.get("check_out", "")), str(b.get("notes", ""))),
        "/api/boarding/step": lambda q, b: hub.stay_step(me(q, b), _int(b.get("id")), str(b.get("action", ""))),
        # clinic
        "/api/today": lambda q, b: hub.today_board(me(q, b)),
        "/api/calendar": lambda q, b: hub.calendar(q.get("day", "")),
        "/api/patients": lambda q, b: hub.patients(me(q, b), q.get("q", ""), q.get("species", "")),
        "/api/visit/open": lambda q, b: hub.open_visit(me(q, b), _int(b.get("appointment"))),
        "/api/visit": lambda q, b: hub.visit(me(q, b), _int(q.get("id"))),
        "/api/visit/save": lambda q, b: hub.save_visit(me(q, b), _int(b.get("id")), b),
        "/api/visit/diagnosis": lambda q, b: hub.add_diagnosis(me(q, b), _int(b.get("id")), str(b.get("name", "")), bool(b.get("chronic"))),
        "/api/visit/sign": lambda q, b: hub.sign_visit(me(q, b), _int(b.get("id"))),
        "/api/visit/invoice": lambda q, b: hub.invoice_visit(me(q, b), _int(b.get("id"))),
        "/api/vaccine/give": lambda q, b: hub.give_vaccine(me(q, b), _int(b.get("pet")), _int(b.get("vaccine")), str(b.get("date", "")), str(b.get("batch", ""))),
        "/api/rx": lambda q, b: hub.prescribe(me(q, b), _int(b.get("pet")), _int(b.get("med")), opt(b.get("visit")), _int(b.get("per_day"), 1), _int(b.get("days"), 7), _int(b.get("refills")), str(b.get("instructions", ""))),
        "/api/pharmacy": lambda q, b: hub.pharmacy(me(q, b)),
        "/api/pharmacy/stock": lambda q, b: hub.stock_move(me(q, b), _int(b.get("med")), _int(b.get("delta")), str(b.get("reason", "restock")) or "restock"),
        "/api/refill/answer": lambda q, b: hub.answer_refill(me(q, b), _int(b.get("id")), bool(b.get("approve")), str(b.get("note", ""))),
        "/api/labs": lambda q, b: hub.labs(me(q, b)),
        "/api/lab/order": lambda q, b: hub.order_lab(me(q, b), _int(b.get("pet")), _int(b.get("test")), opt(b.get("visit"))),
        "/api/lab/result": lambda q, b: hub.result_lab(me(q, b), _int(b.get("id")), _f(b.get("value"))),
        "/api/inbox": lambda q, b: hub.inbox(me(q, b)),
        "/api/people": lambda q, b: hub.people(me(q, b)),
        # shelter and admin
        "/api/shelter": lambda q, b: hub.shelter(me(q, b)),
        "/api/shelter/status": lambda q, b: hub.set_shelter_status(me(q, b), _int(b.get("id")), str(b.get("status", ""))),
        "/api/listing/save": lambda q, b: hub.save_listing(me(q, b), _int(b.get("pet")), b),
        "/api/application/advance": lambda q, b: hub.advance(me(q, b), _int(b.get("id")), str(b.get("stage", "")), str(b.get("note", "")), str(b.get("when", "")), b.get("ok")),
        "/api/application/invoice": lambda q, b: hub.adoption_invoice(me(q, b), _int(b.get("id"))),
        "/api/application/complete": lambda q, b: hub.complete_adoption(me(q, b), _int(b.get("id"))),
        "/api/foster/start": lambda q, b: hub.start_foster(me(q, b), _int(b.get("pet")), _int(b.get("foster")), str(b.get("note", ""))),
        "/api/foster/end": lambda q, b: hub.end_foster(me(q, b), _int(b.get("id"))),
        "/api/reports": lambda q, b: hub.reports(me(q, b)),
        "/api/activity": lambda q, b: hub.activity(me(q, b)),
        "/api/invoice/void": lambda q, b: hub.void_invoice(me(q, b), _int(b.get("id"))),
        "/api/service/save": lambda q, b: hub.save_service(me(q, b), str(b.get("name", "")), str(b.get("category", "")), _f(b.get("price"))),
        "/api/services": lambda q, b: hub.db.rows("SELECT * FROM services ORDER BY category, name"),
    }
    return routes
