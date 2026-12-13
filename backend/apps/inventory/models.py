"""Номерной фонд: категория → номер → кровать → место.

Место — минимальная продаваемая единица (двуспальная кровать = 2 места, односпальная = 1).
Бронь номера целиком на этапе 1 займёт все места номера; поэтому одна модель
покрывает и обычные номера, и хостел, и поместную продажу номеров.

Деньги — целые числа в минорных единицах валюты отеля (тыйын), никогда не float.
"""
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import PropertyScoped


def _same_property(obj, *related):
    for rel in related:
        if rel is not None and rel.property_id != obj.property_id:
            raise ValidationError("Связанные объекты должны принадлежать тому же отелю")


class RoomType(PropertyScoped):
    name = models.CharField("название", max_length=100)
    description = models.TextField("описание", blank=True)
    allow_sharing = models.BooleanField(
        "подселение чужих", default=False, help_text="Хостел — да; обычный номер занимает одна компания гостей"
    )
    sort = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "категория"
        verbose_name_plural = "категории"
        ordering = ["sort", "id"]
        constraints = [models.UniqueConstraint(fields=["property", "name"], name="uniq_room_type_name")]

    def __str__(self):
        return self.name


class HousekeepingStatus(models.TextChoices):
    CLEAN = "clean", "чистый"
    DIRTY = "dirty", "грязный"
    CLEANING = "cleaning", "в уборке"
    INSPECTED = "inspected", "проверен"
    OUT_OF_ORDER = "out_of_order", "не работает"


class Room(PropertyScoped):
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name="rooms", verbose_name="категория")
    number = models.CharField("номер", max_length=20)
    floor = models.SmallIntegerField("этаж", null=True, blank=True)
    housekeeping_status = models.CharField(
        "статус уборки", max_length=20, choices=HousekeepingStatus.choices, default=HousekeepingStatus.CLEAN
    )
    is_active = models.BooleanField("в продаже", default=True)
    sort = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "номер"
        verbose_name_plural = "номера"
        ordering = ["sort", "number"]
        constraints = [models.UniqueConstraint(fields=["property", "number"], name="uniq_room_number")]

    def __str__(self):
        return self.number

    def clean(self):
        _same_property(self, self.room_type)


class BedType(models.TextChoices):
    SINGLE = "single", "односпальная"
    DOUBLE = "double", "двуспальная"


BED_CAPACITY = {BedType.SINGLE: 1, BedType.DOUBLE: 2}


class Bed(PropertyScoped):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="beds", verbose_name="номер")
    label = models.CharField("обозначение", max_length=20)
    bed_type = models.CharField("тип", max_length=10, choices=BedType.choices)

    class Meta:
        verbose_name = "кровать"
        verbose_name_plural = "кровати"
        ordering = ["room", "label"]
        constraints = [models.UniqueConstraint(fields=["room", "label"], name="uniq_bed_label")]

    def __str__(self):
        return f"{self.room.number}/{self.label}"

    @property
    def capacity(self) -> int:
        return BED_CAPACITY[self.bed_type]

    def clean(self):
        _same_property(self, self.room)


class Place(PropertyScoped):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="places", verbose_name="номер")
    bed = models.ForeignKey(Bed, on_delete=models.CASCADE, related_name="places", verbose_name="кровать")
    label = models.CharField("обозначение", max_length=20)

    class Meta:
        verbose_name = "место"
        verbose_name_plural = "места"
        ordering = ["room", "label"]
        constraints = [models.UniqueConstraint(fields=["property", "label"], name="uniq_place_label")]

    def __str__(self):
        return self.label

    def clean(self):
        _same_property(self, self.room, self.bed)
        if self.bed_id and self.room_id and self.bed.room_id != self.room_id:
            raise ValidationError("Кровать из другого номера")


class PriceMode(models.TextChoices):
    PER_UNIT = "per_unit", "за номер"
    PER_PLACE = "per_place", "за место"


class RatePlan(PropertyScoped):
    """Тариф категории. На категорию — максимум один активный тариф каждого режима (MVP).

    per_unit: price — цена номера за ночь.
    per_place: price — цена места за ночь для одного человека;
               pair_price — цена с человека, когда пара занимает одну двуспальную кровать.
    Правило «не дороже номера» (min(места, номер)) считает модуль броней на этапе 1.
    """

    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name="rate_plans", verbose_name="категория")
    name = models.CharField("название", max_length=100)
    price_mode = models.CharField("режим", max_length=10, choices=PriceMode.choices)
    currency = models.CharField("валюта", max_length=3, default="KGS")
    price = models.BigIntegerField("цена, тыйын", help_text="6000 сом = 600000")
    pair_price = models.BigIntegerField("цена с человека для пары на двуспальной, тыйын", null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "тариф"
        verbose_name_plural = "тарифы"
        ordering = ["room_type", "price_mode"]
        constraints = [
            models.UniqueConstraint(
                fields=["room_type", "price_mode"], condition=models.Q(is_active=True), name="uniq_active_rate_per_mode"
            ),
            models.CheckConstraint(condition=models.Q(price__gte=0), name="rate_price_non_negative"),
            models.CheckConstraint(
                condition=models.Q(pair_price__isnull=True) | models.Q(price_mode="per_place"),
                name="pair_price_only_per_place",
            ),
        ]

    def __str__(self):
        return f"{self.room_type} — {self.get_price_mode_display()}"

    def clean(self):
        _same_property(self, self.room_type)


class Zone(PropertyScoped):
    """Общая зона (кухня, душ хостела): для задач уборки по расписанию на этапе 3."""

    name = models.CharField("название", max_length=100)

    class Meta:
        verbose_name = "общая зона"
        verbose_name_plural = "общие зоны"
        constraints = [models.UniqueConstraint(fields=["property", "name"], name="uniq_zone_name")]

    def __str__(self):
        return self.name
