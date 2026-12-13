from django.db import models


class PropertyScoped(models.Model):
    """База для всех данных отеля. Таблица наследника обязана получить EnableRls в миграции."""

    property = models.ForeignKey("accounts.Property", on_delete=models.PROTECT, related_name="+")

    class Meta:
        abstract = True
