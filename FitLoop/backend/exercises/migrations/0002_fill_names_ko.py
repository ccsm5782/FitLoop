from django.db import migrations

from exercises.names_ko import apply_names_ko


def fill_names_ko(apps, schema_editor):
    # 이미 운동 데이터를 import한 DB에 한글 이름을 채운다. 빈 DB면 아무것도 하지 않는다.
    apply_names_ko(apps.get_model("exercises", "Exercise"))


class Migration(migrations.Migration):

    dependencies = [
        ("exercises", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(fill_names_ko, migrations.RunPython.noop),
    ]
