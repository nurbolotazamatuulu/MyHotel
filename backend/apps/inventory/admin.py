from django.contrib import admin

from .models import Bed, Place, RatePlan, Room, RoomType, Zone


class BedInline(admin.TabularInline):
    model = Bed
    extra = 0


@admin.register(RoomType)
class RoomTypeAdmin(admin.ModelAdmin):
    list_display = ["name", "property", "allow_sharing", "sort"]
    list_filter = ["property"]


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ["number", "room_type", "floor", "housekeeping_status", "is_active", "property"]
    list_filter = ["property", "room_type"]
    inlines = [BedInline]


@admin.register(Place)
class PlaceAdmin(admin.ModelAdmin):
    list_display = ["label", "room", "bed", "property"]
    list_filter = ["property"]


@admin.register(RatePlan)
class RatePlanAdmin(admin.ModelAdmin):
    list_display = ["name", "room_type", "price_mode", "price", "pair_price", "currency", "is_active", "property"]
    list_filter = ["property", "price_mode"]


@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    list_display = ["name", "property"]
    list_filter = ["property"]
