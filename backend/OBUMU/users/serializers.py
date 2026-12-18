from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction

from rest_framework import serializers

from .models import LegalConsent, UserProfile, terms_status
from .utils import normalize_phone

TERMS_REQUIRED_ERROR = (
    "Aydınlatma Metni'ni okuduğunu ve Kullanım Koşulları'nı kabul ettiğini onaylamalısın."
)

PHONE_FORMAT_ERROR = (
    "Geçerli bir telefon numarası gir (en az 10 rakam, istersen başında +)."
)


def get_profile(user):
    """Kullanıcının UserProfile kaydını döndürür; yoksa None.

    `createsuperuser` veya yönetim panelinden açılan kullanıcıların profili
    olmayabilir; bu durum 500 hatasına yol açmamalı.
    """
    try:
        return user.profile
    except UserProfile.DoesNotExist:
        return None


def validate_photo_size(value):
    max_bytes = settings.PROFILE_PHOTO_MAX_BYTES

    if value is not None and value.size > max_bytes:
        max_mb = max_bytes / (1024 * 1024)
        raise serializers.ValidationError(
            f"Profil fotoğrafı en fazla {max_mb:g} MB olabilir."
        )

    return value


class RegisterSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(
        required=True,
        allow_blank=False,
        max_length=30,  # biçimlendirmeli giriş için; normalize sonrası <= 15
        write_only=True
    )

    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    # KVKK onay kutusu. LEGAL_TERMS_VERSION ayarlıysa zorunlu.
    accept_terms = serializers.BooleanField(required=False, write_only=True)

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'password',
            'first_name',
            'last_name',
            'phone',
            'accept_terms',
        ]
        extra_kwargs = {
            # Doğrulama e-postası ve e-posta ile giriş için e-posta zorunlu.
            'email': {'required': True, 'allow_blank': False},
        }

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                "Bu kullanıcı adı zaten kullanılıyor."
            )
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "Bu e-posta adresi zaten kullanılıyor."
            )
        return value

    def validate_phone(self, value):
        phone = normalize_phone(value)

        if phone is None:
            raise serializers.ValidationError(PHONE_FORMAT_ERROR)

        if UserProfile.objects.filter(phone=phone).exists():
            raise serializers.ValidationError(
                "Bu telefon numarası zaten kullanılıyor."
            )
        return phone

    def validate(self, attrs):
        if settings.LEGAL_TERMS_VERSION and not attrs.get('accept_terms'):
            raise serializers.ValidationError({'accept_terms': [TERMS_REQUIRED_ERROR]})

        # Parola doğrulaması kullanıcı bilgileriyle birlikte yapılır; böylece
        # parolanın kullanıcı adı/e-posta/ada benzerliği de denetlenir.
        candidate = User(
            username=attrs.get('username', ''),
            email=attrs.get('email', ''),
            first_name=attrs.get('first_name', ''),
            last_name=attrs.get('last_name', ''),
        )

        try:
            validate_password(attrs['password'], candidate)
        except DjangoValidationError as error:
            raise serializers.ValidationError({'password': error.messages})

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        phone = validated_data.pop('phone')
        accepted = validated_data.pop('accept_terms', False)

        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            is_active=False
        )

        UserProfile.objects.create(
            user=user,
            phone=phone
        )

        if accepted and settings.LEGAL_TERMS_VERSION:
            LegalConsent.objects.create(user=user, version=settings.LEGAL_TERMS_VERSION)

        return user


class UserProfileSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    username = serializers.CharField(read_only=True)
    email = serializers.EmailField(read_only=True)

    first_name = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=150
    )

    last_name = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=150
    )

    phone = serializers.CharField(
        required=False,
        max_length=30
    )

    profile_photo = serializers.ImageField(
        required=False,
        allow_null=True,
        validators=[validate_photo_size]
    )

    def to_representation(self, instance):
        profile = get_profile(instance)

        photo_url = None
        if profile is not None and profile.profile_photo:
            photo_url = self.context['request'].build_absolute_uri(
                profile.profile_photo.url
            )

        return {
            'id': instance.id,
            'username': instance.username,
            'email': instance.email,
            'first_name': instance.first_name,
            'last_name': instance.last_name,
            'phone': profile.phone if profile is not None else None,
            'profile_photo': photo_url,
            'terms': terms_status(instance),
        }

    def validate_phone(self, value):
        user = self.context['request'].user
        phone = normalize_phone(value)

        if phone is None:
            raise serializers.ValidationError(PHONE_FORMAT_ERROR)

        if UserProfile.objects.filter(
            phone=phone
        ).exclude(user=user).exists():
            raise serializers.ValidationError(
                "Bu telefon numarası başka bir kullanıcıya ait."
            )

        return phone

    def validate(self, attrs):
        user = self.instance

        # Profil kaydı yoksa fotoğraf tek başına yüklenemez: UserProfile
        # oluşturmak için telefon zorunlu ve telefon uydurulmaz.
        if (
            user is not None
            and get_profile(user) is None
            and attrs.get('profile_photo') is not None
            and 'phone' not in attrs
        ):
            raise serializers.ValidationError({
                'phone': "Profil fotoğrafı yüklemeden önce telefon numarası eklemelisin."
            })

        return attrs

    @transaction.atomic
    def update(self, instance, validated_data):
        instance.first_name = validated_data.get(
            'first_name',
            instance.first_name
        )

        instance.last_name = validated_data.get(
            'last_name',
            instance.last_name
        )

        instance.save(update_fields=['first_name', 'last_name'])

        profile = get_profile(instance)
        old_photo_name = None

        try:
            with transaction.atomic():
                if profile is None:
                    if 'phone' not in validated_data:
                        return instance

                    profile = UserProfile(
                        user=instance,
                        phone=validated_data['phone']
                    )
                elif 'phone' in validated_data:
                    profile.phone = validated_data['phone']

                if 'profile_photo' in validated_data:
                    if profile.profile_photo:
                        old_photo_name = profile.profile_photo.name
                    profile.profile_photo = validated_data['profile_photo']

                profile.save()
        except IntegrityError:
            # Eşzamanlı istekte aynı telefon başkasına geçmiş olabilir.
            raise serializers.ValidationError({
                'phone': "Bu telefon numarası başka bir kullanıcıya ait."
            })

        # Yeni kayıt başarıyla yazıldıktan sonra eski dosyayı diskten sil.
        # (FieldFile.delete() kullanılmaz: bellekteki alanı da sıfırlar.)
        if old_photo_name and old_photo_name != profile.profile_photo.name:
            profile.profile_photo.storage.delete(old_photo_name)

        return instance


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)

    new_password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    def validate_old_password(self, value):
        user = self.context['request'].user

        if not user.check_password(value):
            raise serializers.ValidationError(
                "Mevcut şifren yanlış."
            )

        return value

    def validate_new_password(self, value):
        user = self.context['request'].user

        try:
            validate_password(value, user)
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages)

        return value
