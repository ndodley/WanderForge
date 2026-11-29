from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("trips", "0003_day_weather"),
    ]

    operations = [
        migrations.AddField(
            model_name="trip",
            name="planned_with",
            field=models.CharField(blank=True, max_length=200),
        ),
    ]
