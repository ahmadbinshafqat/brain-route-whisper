from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("planner", "0002_shareable_trip_links"),
    ]

    operations = [
        migrations.AddField(
            model_name="stop",
            name="label",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="stop",
            name="note",
            field=models.CharField(blank=True, max_length=280),
        ),
    ]
