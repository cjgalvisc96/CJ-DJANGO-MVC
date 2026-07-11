"""factory_boy factories for the users app."""

import factory

from apps.users.models import Role, User


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
        django_get_or_create = ("email",)

    email = factory.Sequence(lambda n: f"user{n}@example.com")
    username = factory.Sequence(lambda n: f"user{n}")
    keycloak_id = factory.Sequence(lambda n: f"kc-{n}")
    roles = factory.LazyFunction(lambda: [Role.MEMBER.value])
    is_active = True
