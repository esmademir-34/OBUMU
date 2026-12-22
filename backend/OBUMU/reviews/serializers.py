from django.conf import settings
from django.db import transaction
from rest_framework import serializers

from users.serializers import get_profile

from .models import MAX_PHOTOS_PER_REVIEW, SCORE_FIELDS, Review, ReviewPhoto


def validate_review_photo_size(value):
    max_bytes = settings.REVIEW_PHOTO_MAX_BYTES

    if value.size > max_bytes:
        raise serializers.ValidationError(
            f"Her fotoğraf en fazla {max_bytes / (1024 * 1024):g} MB olabilir."
        )

    return value


class ReviewPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReviewPhoto
        fields = ["id", "image"]


class ReviewAuthorSerializer(serializers.Serializer):
    """Yorumu yazanın herkese açık bilgileri (telefon/e-posta asla dönmez)."""

    def to_representation(self, user):
        profile = get_profile(user)
        photo = None

        if profile is not None and profile.profile_photo:
            request = self.context.get("request")
            photo = profile.profile_photo.url
            if request is not None:
                photo = request.build_absolute_uri(photo)

        # Giriş yapmamış ziyaretçiler (ve Google) soyadının yalnızca baş harfini görür.
        request = self.context.get("request")
        last_name = user.last_name
        if last_name and not (request and request.user.is_authenticated):
            last_name = f"{last_name[0]}."

        return {
            "username": user.username,
            "first_name": user.first_name,
            "last_name": last_name,
            "profile_photo": photo,
        }


class ReviewSerializer(serializers.ModelSerializer):
    """Okuma: yorum + puanlar + fotoğraflar.

    Yazma (JSON veya multipart): comment, score_* alanları (1–5),
    photos (dosya listesi, en fazla 5), düzenlemede remove_photo_ids.
    """

    restaurant = serializers.SerializerMethodField()
    user = ReviewAuthorSerializer(read_only=True)
    average_score = serializers.DecimalField(
        max_digits=3, decimal_places=2, coerce_to_string=False, read_only=True
    )
    photos = ReviewPhotoSerializer(many=True, read_only=True)
    is_mine = serializers.SerializerMethodField()

    new_photos = serializers.ListField(
        child=serializers.ImageField(validators=[validate_review_photo_size]),
        write_only=True,
        required=False,
        source="photos_to_add",
    )
    remove_photo_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
    )

    class Meta:
        model = Review
        fields = [
            "id",
            "restaurant",
            "user",
            "comment",
            *[name for name, _ in SCORE_FIELDS],
            "average_score",
            "photos",
            "is_mine",
            "created_at",
            "updated_at",
            "new_photos",
            "remove_photo_ids",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def to_internal_value(self, data):
        # Frontend dosyaları "photos" adıyla gönderir; okuma alanıyla
        # çakışmasın diye içeride new_photos olarak işlenir.
        if hasattr(data, "getlist") and "photos" in data and "new_photos" not in data:
            data = data.copy()
            data.setlist("new_photos", data.getlist("photos"))
        elif isinstance(data, dict) and "photos" in data and "new_photos" not in data:
            data = {**data, "new_photos": data["photos"]}

        return super().to_internal_value(data)

    def get_restaurant(self, review):
        return {"id": review.restaurant_id, "name": review.restaurant.name}

    def get_is_mine(self, review):
        request = self.context.get("request")
        return bool(request and request.user.is_authenticated
                    and review.user_id == request.user.id)

    def validate_comment(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Yorum boş olamaz.")

        # Yasaklı kelime ve spam kontrolü (madde 6).
        from moderation.checks import comment_problem

        request = self.context.get("request")
        problem = comment_problem(
            value,
            user=getattr(request, "user", None),
            exclude_review_id=getattr(self.instance, "pk", None),
        )
        if problem:
            raise serializers.ValidationError(problem)
        return value

    def validate(self, attrs):
        new_photos = attrs.get("photos_to_add", [])
        remove_ids = set(attrs.get("remove_photo_ids", []))

        if self.instance is None:
            if remove_ids:
                raise serializers.ValidationError({
                    "remove_photo_ids": "Yeni yorumda silinecek fotoğraf olmaz."
                })
            existing_ids = set()
        else:
            existing_ids = set(self.instance.photos.values_list("id", flat=True))
            unknown = remove_ids - existing_ids
            if unknown:
                raise serializers.ValidationError({
                    "remove_photo_ids": f"Bu yoruma ait olmayan fotoğraf: {sorted(unknown)}"
                })

        total = len(existing_ids - remove_ids) + len(new_photos)
        if total > MAX_PHOTOS_PER_REVIEW:
            raise serializers.ValidationError({
                "photos": f"Bir yorumda en fazla {MAX_PHOTOS_PER_REVIEW} fotoğraf olabilir."
            })

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        new_photos = validated_data.pop("photos_to_add", [])
        validated_data.pop("remove_photo_ids", None)

        review = Review.objects.create(**validated_data)
        for image in new_photos:
            ReviewPhoto.objects.create(review=review, image=image)

        return review

    @transaction.atomic
    def update(self, review, validated_data):
        new_photos = validated_data.pop("photos_to_add", [])
        remove_ids = validated_data.pop("remove_photo_ids", [])

        for field, value in validated_data.items():
            setattr(review, field, value)
        review.save()

        # Tek tek silinir ki dosya silme sinyali her fotoğraf için çalışsın.
        for photo in review.photos.filter(id__in=remove_ids):
            photo.delete()

        for image in new_photos:
            ReviewPhoto.objects.create(review=review, image=image)

        return review
