from django.db import migrations

from exercises.names_ko import apply_names_ko


def fill_names_ko(apps, schema_editor):
    # names_ko.py에 더한 대체 후보 45개를 이미 import한 DB에 채운다. 0002에서 넣은 76개는 그대로다.
    apply_names_ko(apps.get_model("exercises", "Exercise"))


class Migration(migrations.Migration):

    dependencies = [
        ("exercises", "0002_fill_names_ko"),
    ]

    operations = [
        migrations.RunPython(fill_names_ko, migrations.RunPython.noop),
    ]
