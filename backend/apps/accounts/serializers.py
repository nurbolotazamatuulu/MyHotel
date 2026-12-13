from rest_framework import serializers

from .models import Membership


class MembershipSerializer(serializers.ModelSerializer):
    property_id = serializers.IntegerField(source="property.id")
    property_name = serializers.CharField(source="property.name")
    currency = serializers.CharField(source="property.currency")
    role_display = serializers.CharField(source="get_role_display")

    class Meta:
        model = Membership
        fields = ["property_id", "property_name", "currency", "role", "role_display"]
