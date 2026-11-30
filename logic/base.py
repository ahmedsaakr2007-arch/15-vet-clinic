"""Shared helpers for the PawsCare logic mixins."""

from __future__ import annotations

from typing import Any

from data.database import Database
from logic import core
from logic.exceptions import ValidationError


class BaseMixin:
    db: Database

    def need(self, ok: bool, message: str, rule: str | None = None) -> None:
        if not ok:
            raise ValidationError(message, rule)

    def log(self, actor: int | None, action: str, subject: str = "", detail: str = "") -> None:
        self.db.insert("activity_log", {"at": core.stamp(), "actor_id": actor, "action": action, "subject": subject, "detail": detail})

    def notify(self, user_id: int, title: str, body: str = "", link: str = "") -> None:
        self.db.insert("notifications", {"user_id": user_id, "title": title, "body": body, "link": link, "created": core.stamp(), "read": 0})

    def setting(self, key: str, default: str = "") -> str:
        return str(self.db.value("SELECT value FROM settings WHERE key = ?", [key], default))

    def user(self, uid: int) -> dict[str, Any]:
        row = self.db.row("SELECT * FROM users WHERE id = ?", [uid])
        self.need(row is not None, "Person not found.")
        assert row is not None
        return row

    def role(self, uid: int) -> str:
        return str(self.db.value("SELECT role FROM users WHERE id = ?", [uid], ""))

    def is_staff(self, uid: int) -> bool:
        return self.role(uid) in ("vet", "reception", "admin")

    def is_vet(self, uid: int) -> bool:
        return self.role(uid) in ("vet", "admin")

    def is_admin(self, uid: int) -> bool:
        return self.role(uid) == "admin"

    def pet(self, pid: int) -> dict[str, Any]:
        row = self.db.row("SELECT * FROM pets WHERE id = ?", [pid])
        self.need(row is not None, "Pet not found.")
        assert row is not None
        return row

    def can_see_pet(self, uid: int, pet: dict[str, Any]) -> bool:
        return self.is_staff(uid) or pet["owner_id"] == uid

    def last_weight(self, pid: int) -> float:
        return float(self.db.value("SELECT kg FROM weights WHERE pet_id = ? ORDER BY on_date DESC, id DESC LIMIT 1", [pid], 0.0))
