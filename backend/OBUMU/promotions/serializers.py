from django.utils import timezone
from rest_framework import serializers

from business.serializers import validate_image_size

from .models import Campaign, SponsorApplication


class CampaignSerializer(serializers.ModelSerializer):
    """İşletmenin kendi kampanyaları (durum ve yönetici notu dahil)."""

    image = serializers.ImageField(required=False, allow_null=True,
                                   validators=[validate_image_size])
    is_live = serializers.BooleanField(read_only=True)

    class Meta:
        model = Campaign
        fields = ["id", "title", "description", "image", "starts_at", "ends_at",
                  "status", "is_live", "admin_note", "created_at"]
        read_only_fields = ["id", "status", "admin_note", "created_at"]

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Boş olamaz.")
        return value

    def validate(self, attrs):
        if attrs["ends_at"] <= attrs["starts_at"]:
            raise serializers.ValidationError(
                {"ends_at": "Bitiş, başlangıçtan sonra olmalı."})
        if attrs["ends_at"] <= timezone.now():
            raise serializers.ValidationError({"ends_at": "Bitiş geçmişte olamaz."})
        return attrs


class PublicCampaignSerializer(serializers.ModelSerializer):
    """Ana sayfadaki kampanyalar alanı."""

    restaurant = serializers.SerializerMethodField()

    class Meta:
        model = Campaign
        fields = ["id", "title", "description", "image", "starts_at", "ends_at",
                  "restaurant"]

    def get_restaurant(self, campaign):
        return {"id": campaign.restaurant_id, "name": campaign.restaurant.name}


class SponsorApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SponsorApplication
        fields = ["id", "message", "status", "admin_note", "created_at"]
        read_only_fields = ["id", "status", "admin_note", "created_at"]
