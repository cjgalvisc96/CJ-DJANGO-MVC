"""Rows created by the old ``seed_demo`` have a blank password, which fails
``full_clean`` in ``user_update``. Mark those passwords unusable, as services do."""

from django.contrib.auth.hashers import make_password
from django.db import migrations


def set_unusable_passwords(apps, schema_editor):
    User = apps.get_model("users", "User")
    blank = User.objects.using(schema_editor.connection.alias).filter(password="")  # nosec B106
    blank.update(password=make_password(None))


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0002_user_created_at_index"),
    ]

    operations = [
        migrations.RunPython(set_unusable_passwords, migrations.RunPython.noop),
    ]
