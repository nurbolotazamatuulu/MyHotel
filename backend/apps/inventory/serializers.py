from rest_framework import serializers

from .models import Bed, Place, RatePlan, Room, RoomType, Zone


class PlaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Place
        fields = ["id", "label"]


class BedSerializer(serializers.ModelSerializer):
    places = PlaceSerializer(many=True, read_only=True)
    bed_type_display = serializers.CharField(source="get_bed_type_display", read_only=True)

    class Meta:
        model = Bed
        fields = ["id", "label", "bed_type", "bed_type_display", "places"]


class RoomSerializer(serializers.ModelSerializer):
    beds = BedSerializer(many=True, read_only=True)
    capacity = serializers.SerializerMethodField()
    housekeeping_status_display = serializers.CharField(source="get_housekeeping_status_display", read_only=True)

    class Meta:
        model = Room
        fields = [
            "id", "number", "floor", "room_type", "housekeeping_status", "housekeeping_status_display",
            "is_active", "capacity", "beds",
        ]

    def get_capacity(self, room):
        return sum(len(bed.places.all()) for bed in room.beds.all())


class RatePlanSerializer(serializers.ModelSerializer):
    price_mode_display = serializers.CharField(source="get_price_mode_display", read_only=True)

    class Meta:
        model = RatePlan
        fields = ["id", "room_type", "name", "price_mode", "price_mode_display", "currency", "price", "pair_price", "is_active"]
        read_only_fields = ["room_type", "price_mode", "currency"]

    def validate(self, attrs):
        price = attrs.get("price", getattr(self.instance, "price", 0))
        pair = attrs.get("pair_price", getattr(self.instance, "pair_price", None))
        if price is not None and price < 0:
            raise serializers.ValidationError({"price": "Цена не может быть отрицательной"})
        if pair is not None:
            if self.instance and self.instance.price_mode != "per_place":
                raise serializers.ValidationError({"pair_price": "Цена для пары — только у тарифа «за место»"})
            if pair < 0:
                raise serializers.ValidationError({"pair_price": "Цена не может быть отрицательной"})
        return attrs


class RoomTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomType
        fields = ["id", "name", "description", "allow_sharing", "sort"]


class ZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zone
        fields = ["id", "name"]
