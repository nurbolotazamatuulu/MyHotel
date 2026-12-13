import os
import secrets

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import Membership, Property, Role, Tenant, User
from apps.core import rls
from apps.inventory.models import RatePlan, Room, RoomType, Zone
from apps.inventory.pilot import PILOT
from apps.inventory.services import add_bed

MODE_NAMES = {"per_unit": "За номер", "per_place": "За место"}


class Command(BaseCommand):
    help = "Завести пилотный отель: номера, кровати, места, тарифы, зоны и владельца. Повторный запуск ничего не меняет."

    def add_arguments(self, parser):
        parser.add_argument("--owner-phone", default=os.environ.get("SEED_OWNER_PHONE"))
        parser.add_argument("--owner-name", default=os.environ.get("SEED_OWNER_NAME", "Владелец"))
        parser.add_argument("--owner-password", default=os.environ.get("SEED_OWNER_PASSWORD"))

    @transaction.atomic
    def handle(self, *args, owner_phone, owner_name, owner_password, **opts):
        if not owner_phone:
            raise CommandError("Укажите --owner-phone или SEED_OWNER_PHONE")
        with rls.bypass():
            if Property.objects.filter(name=PILOT["property"]).exists():
                self.stdout.write("Пилотный отель уже заведён, ничего не меняю.")
                return
            tenant = Tenant.objects.create(name=PILOT["tenant"])
            prop = Property.objects.create(tenant=tenant, name=PILOT["property"], currency="KGS")
            self._inventory(prop)
            generated = None
            user = User.objects.filter(phone=owner_phone).first()
            if user is None:
                if not owner_password:
                    owner_password = generated = secrets.token_urlsafe(9)
                user = User.objects.create_user(owner_phone, owner_password, name=owner_name)
            Membership.objects.create(user=user, property=prop, role=Role.OWNER)
        self.stdout.write(self.style.SUCCESS(f"Заведён отель «{prop.name}» (id={prop.id}), владелец {owner_phone}"))
        if generated:
            self.stdout.write(f"Сгенерированный пароль владельца: {generated}  — смените после первого входа.")

    def _inventory(self, prop):
        for sort, rt in enumerate(PILOT["room_types"]):
            room_type = RoomType.objects.create(
                property=prop, name=rt["name"], description=rt["description"], allow_sharing=rt["allow_sharing"], sort=sort
            )
            for mode, value in rt["rates"].items():
                price, pair = (value, None) if mode == "per_unit" else value
                RatePlan.objects.create(
                    property=prop, room_type=room_type, name=MODE_NAMES[mode], price_mode=mode, currency=prop.currency,
                    price=price * 100, pair_price=None if pair is None else pair * 100,
                )
            for r_sort, r in enumerate(rt["rooms"]):
                room = Room.objects.create(
                    property=prop, room_type=room_type, number=r["number"], floor=r["floor"], sort=sort * 10 + r_sort
                )
                for label, bed_type in r["beds"]:
                    add_bed(room, label, bed_type)
        for name in PILOT["zones"]:
            Zone.objects.create(property=prop, name=name)
