"""Seed demo users mirroring the Keycloak realm (idempotent)."""

from dataclasses import dataclass
from typing import Any

from asgiref.sync import async_to_sync
from django.core.management.base import BaseCommand

from apps.users.models import Role, User
from apps.users.services import user_create, user_update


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
            user = User.objects.filter(email=demo.email).first()
            verb = "Exists" if user else "Created"
            if user is None:
                user = async_to_sync(user_create)(
                    email=demo.email, username=demo.username, roles=demo.roles
                )
            else:
                user = async_to_sync(user_update)(user=user, data={"roles": demo.roles})
            self.stdout.write(f"{verb}: {user.email} {user.roles}")
