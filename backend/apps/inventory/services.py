from django.db import transaction

from .models import BED_CAPACITY, Bed, Place, Room

SUFFIXES = "абвгд"


@transaction.atomic
def add_bed(room: Room, label: str, bed_type: str) -> Bed:
    """Создать кровать и её места: двуспальная «1» → места «201-1а», «201-1б»; односпальная «2» → «201-2»."""
    bed = Bed(property_id=room.property_id, room=room, label=label, bed_type=bed_type)
    bed.full_clean()
    bed.save()
    capacity = BED_CAPACITY[bed_type]
    prefix = f"{room.number}-{label}"
    labels = [prefix] if capacity == 1 else [prefix + SUFFIXES[i] for i in range(capacity)]
    for place_label in labels:
        Place.objects.create(property_id=room.property_id, room=room, bed=bed, label=place_label)
    return bed
