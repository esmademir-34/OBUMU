from rest_framework import serializers

from .models import Feedback


class FeedbackSerializer(serializers.ModelSerializer):
    category = serializers.ChoiceField(
        choices=Feedback.CATEGORY_CHOICES,
        error_messages={
            "required": "Kategori seçin.",
            "invalid_choice": "Kategori bug, suggestion, complaint ya da other olmalı.",
        },
    )
    message = serializers.CharField(
        min_length=Feedback.MESSAGE_MIN,
        max_length=Feedback.MESSAGE_MAX,
        error_messages={
            "required": "Mesaj yazın.",
            "blank": "Mesaj yazın.",
            "min_length": f"Mesaj en az {Feedback.MESSAGE_MIN} karakter olmalı.",
            "max_length": f"Mesaj en fazla {Feedback.MESSAGE_MAX} karakter olabilir.",
        },
    )
    email = serializers.EmailField(
        required=False, allow_blank=True,
        error_messages={"invalid": "Geçerli bir e-posta adresi girin."},
    )
    page_url = serializers.CharField(
        required=False, allow_blank=True, max_length=500,
        error_messages={"max_length": "Sayfa adresi en fazla 500 karakter olabilir."},
    )

    class Meta:
        model = Feedback
        fields = ["id", "category", "message", "email", "page_url", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_message(self, value):
        value = value.strip()
        if len(value) < Feedback.MESSAGE_MIN:
            raise serializers.ValidationError(
                f"Mesaj en az {Feedback.MESSAGE_MIN} karakter olmalı."
            )
        return value
