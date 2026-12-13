from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra):
        if not phone:
            raise ValueError("Телефон обязателен")
        user = self.model(phone=phone, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self.create_user(phone, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    """Сотрудник отеля. Вход по телефону. is_superuser — оператор платформы, не сотрудник отеля."""

    phone = models.CharField("телефон", max_length=20, unique=True, help_text="В формате E.164: +996555123456")
    name = models.CharField("имя", max_length=150)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self):
        return f"{self.name} ({self.phone})"


class Tenant(models.Model):
    """Клиент SaaS: владелец одного или нескольких объектов."""

    name = models.CharField("название", max_length=200)
    status = models.CharField(max_length=20, default="active", choices=[("active", "активен"), ("suspended", "приостановлен")])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "клиент"
        verbose_name_plural = "клиенты"

    def __str__(self):
        return self.name


class Property(models.Model):
    """Объект размещения (отель). Все операционные данные привязаны к нему и изолированы RLS."""

    tenant = models.ForeignKey(Tenant, on_delete=models.PROTECT, related_name="properties")
    name = models.CharField("название", max_length=200)
    address = models.CharField("адрес", max_length=300, blank=True)
    timezone = models.CharField("часовой пояс", max_length=50, default="Asia/Bishkek")
    currency = models.CharField("валюта", max_length=3, default="KGS")
    checkin_time = models.TimeField("заезд с", default="14:00")
    checkout_time = models.TimeField("выезд до", default="12:00")

    class Meta:
        verbose_name = "отель"
        verbose_name_plural = "отели"

    def __str__(self):
        return self.name


class Role(models.TextChoices):
    OWNER = "owner", "владелец"
    ADMIN = "admin", "администратор"
    HOUSEKEEPER = "housekeeper", "горничная"
    ACCOUNTANT = "accountant", "бухгалтер"


class Membership(models.Model):
    """Роль пользователя в конкретном отеле. Один человек может работать в нескольких отелях."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField("роль", max_length=20, choices=Role.choices)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "доступ к отелю"
        verbose_name_plural = "доступы к отелям"
        constraints = [models.UniqueConstraint(fields=["user", "property"], name="uniq_membership")]

    def __str__(self):
        return f"{self.user} — {self.property}: {self.get_role_display()}"
