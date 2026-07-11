"""Seed demo users mirroring the Keycloak realm (idempotent)."""

from dataclasses import dataclass
from typing import Any

from django.core.management.base import BaseCommand

from apps.users.models import Role, User


@dataclass(frozen=True)
class DemoUser:
    email: str
    username: str
    roles: list[str]


DEMO_USERS = [
    DemoUser("admin@example.com", "admin", [Role.ADMIN.value]),
    DemoUser("member@example.com", "member", [Role.MEMBER.value]),
]


class Command(BaseCommand):
    help = "Create demo users (admin@example.com / member@example.com)."

    def handle(self, *args: Any, **options: Any) -> None:
        for demo in DEMO_USERS:
            user, created = User.objects.get_or_create(
                email=demo.email,
                defaults={"username": demo.username, "roles": demo.roles},
            )
            if not created and user.roles != demo.roles:
                user.roles = demo.roles
                user.save(update_fields=["roles", "updated_at"])
            verb = "Created" if created else "Exists"
            self.stdout.write(f"{verb}: {user.email} {user.roles}")
