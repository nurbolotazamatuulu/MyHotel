from django.core.management import call_command
from django.db import ProgrammingError, transaction
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import Membership, Property, Role, Tenant, User
from apps.core import rls
from apps.inventory.models import Place, RatePlan, Room, RoomType
from apps.inventory.services import add_bed


def make_other_hotel():
    """Второй отель другого клиента с одним номером на 2 места."""
    with rls.bypass():
        tenant = Tenant.objects.create(name="Другой клиент")
        prop = Property.objects.create(tenant=tenant, name="Чужой отель")
        rt = RoomType.objects.create(property=prop, name="Чужая категория")
        room = Room.objects.create(property=prop, room_type=rt, number="999")
        add_bed(room, "1", "double")
        RatePlan.objects.create(property=prop, room_type=rt, name="x", price_mode="per_unit", price=100)
        user = User.objects.create_user("+996000000099", "otherpass123", name="Чужой")
        Membership.objects.create(user=user, property=prop, role=Role.OWNER)
    return prop, user


class PilotSeedTest(TestCase):
    def setUp(self):
        call_command("seed_pilot", owner_phone="+996000000001", owner_password="testpass123", stdout=open("/dev/null", "w"))
        self.prop = Property.objects.get(name="MiniHotel (пилот)")

    def test_inventory_matches_owner_description(self):
        with rls.as_property(self.prop.id):
            self.assertEqual(Room.objects.count(), 4)
            self.assertEqual(Place.objects.count(), 17)
            caps = {r.number: r.places.count() for r in Room.objects.all()}
            self.assertEqual(caps, {"201": 3, "202": 3, "101": 4, "Х": 7})
            self.assertTrue(RoomType.objects.get(name="Хостел").allow_sharing)
            self.assertFalse(RoomType.objects.get(name="Стандарт").allow_sharing)
            std = {rp.price_mode: rp for rp in RatePlan.objects.filter(room_type__name="Стандарт")}
            self.assertEqual(std["per_unit"].price, 600000)
            self.assertEqual((std["per_place"].price, std["per_place"].pair_price), (250000, 200000))
            hostel = RatePlan.objects.get(room_type__name="Хостел")
            self.assertEqual((hostel.price_mode, hostel.price, hostel.pair_price), ("per_place", 150000, 150000))
            self.assertFalse(RatePlan.objects.filter(room_type__name="Хостел", price_mode="per_unit").exists())

    def test_seed_is_idempotent(self):
        call_command("seed_pilot", owner_phone="+996000000001", stdout=open("/dev/null", "w"))
        with rls.bypass():
            self.assertEqual(Property.objects.count(), 1)
            self.assertEqual(Place.objects.count(), 17)


class RlsTest(TestCase):
    def setUp(self):
        call_command("seed_pilot", owner_phone="+996000000001", owner_password="testpass123", stdout=open("/dev/null", "w"))
        self.pilot = Property.objects.get(name="MiniHotel (пилот)")
        self.other, _ = make_other_hotel()

    def test_no_context_sees_nothing(self):
        rls.reset()
        self.assertEqual(Room.objects.count(), 0)
        self.assertEqual(Place.objects.count(), 0)

    def test_hotel_sees_only_own_rows(self):
        with rls.as_property(self.other.id):
            self.assertEqual(list(Room.objects.values_list("number", flat=True)), ["999"])
            self.assertEqual(Place.objects.count(), 2)
        with rls.as_property(self.pilot.id):
            self.assertFalse(Room.objects.filter(number="999").exists())

    def test_cannot_write_into_other_hotel(self):
        with rls.as_property(self.pilot.id):
            rt = RoomType.objects.first()
            with self.assertRaises(ProgrammingError), transaction.atomic():
                # строка с чужим property_id отклоняется политикой WITH CHECK
                Room.objects.create(property=self.other, room_type=rt, number="hack")


class ApiTest(TestCase):
    def setUp(self):
        call_command("seed_pilot", owner_phone="+996000000001", owner_password="testpass123", stdout=open("/dev/null", "w"))
        self.pilot = Property.objects.get(name="MiniHotel (пилот)")
        self.other, self.other_user = make_other_hotel()
        self.owner = User.objects.get(phone="+996000000001")
        self.admin = User.objects.create_user("+996000000002", "adminpass123", name="Админ")
        self.maid = User.objects.create_user("+996000000003", "maidpass123", name="Горничная")
        Membership.objects.create(user=self.admin, property=self.pilot, role=Role.ADMIN)
        Membership.objects.create(user=self.maid, property=self.pilot, role=Role.HOUSEKEEPER)
        self.client = APIClient()

    def login(self, phone, password):
        r = self.client.post("/api/auth/login/", {"phone": phone, "password": password}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def test_login_wrong_password(self):
        r = self.client.post("/api/auth/login/", {"phone": "+996000000001", "password": "nope"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_anonymous_has_no_access(self):
        self.assertEqual(self.client.get("/api/inventory/").status_code, 403)

    def test_owner_sees_full_inventory(self):
        me = self.login("+996000000001", "testpass123")
        self.assertEqual(me["memberships"][0]["role"], "owner")
        data = self.client.get("/api/inventory/").json()
        self.assertEqual(data["totals"], {"rooms": 4, "places": 17})
        self.assertEqual(len(data["rate_plans"]), 5)
        self.assertNotIn("999", [r["number"] for r in data["rooms"]])

    def test_housekeeper_sees_no_prices(self):
        self.login("+996000000003", "maidpass123")
        data = self.client.get("/api/inventory/").json()
        self.assertNotIn("rate_plans", data)
        self.assertEqual(data["totals"]["places"], 17)
        self.assertEqual(self.client.get("/api/rate-plans/1/").status_code, 403)

    def test_other_hotel_user_cannot_pick_pilot(self):
        self.login("+996000000099", "otherpass123")
        r = self.client.get("/api/inventory/", HTTP_X_PROPERTY_ID=str(self.pilot.id))
        self.assertEqual(r.status_code, 403)
        data = self.client.get("/api/inventory/").json()
        self.assertEqual([r["number"] for r in data["rooms"]], ["999"])

    def test_only_owner_changes_prices(self):
        with rls.as_property(self.pilot.id):
            rp = RatePlan.objects.get(room_type__name="Стандарт", price_mode="per_unit")
        self.login("+996000000002", "adminpass123")
        self.assertEqual(self.client.patch(f"/api/rate-plans/{rp.id}/", {"price": 1}, format="json").status_code, 403)
        self.login("+996000000001", "testpass123")
        r = self.client.patch(f"/api/rate-plans/{rp.id}/", {"price": 650000}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        with rls.as_property(self.pilot.id):
            rp.refresh_from_db()
        self.assertEqual(rp.price, 650000)

    def test_owner_cannot_touch_other_hotel_rate(self):
        with rls.as_property(self.other.id):
            foreign = RatePlan.objects.get()
        self.login("+996000000001", "testpass123")
        r = self.client.patch(f"/api/rate-plans/{foreign.id}/", {"price": 1}, format="json")
        self.assertEqual(r.status_code, 404)
