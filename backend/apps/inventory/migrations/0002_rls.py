from django.db import migrations

from apps.core.rls import EnableRls


class Migration(migrations.Migration):
    dependencies = [("inventory", "0001_initial")]

    operations = [EnableRls(m) for m in ["RoomType", "Room", "Bed", "Place", "RatePlan", "Zone"]]
