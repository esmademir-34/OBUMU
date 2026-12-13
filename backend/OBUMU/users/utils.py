import re

# Boşluk, tire, nokta ve parantezler biçimlendirme sayılır ve atılır.
_PHONE_SEPARATORS = re.compile(r'[\s\-().]')
# İsteğe bağlı baştaki "+" ve en az 10 rakam. Üst sınır UserProfile.phone
# alanının max_length=15 değeriyle birlikte ayrıca denetlenir.
_PHONE_PATTERN = re.compile(r'^\+?\d{10,}$')
PHONE_MAX_LENGTH = 15


def normalize_phone(value):
    """Telefon numarasını biçimlendirmeden arındırır.

    "0555 111 22 33" -> "05551112233". Geçersizse ``None`` döner.
    Bu yalnızca temel bir tutarlılık denetimidir; ülkeye özel doğrulama değildir.
    """
    if not isinstance(value, str):
        return None

    cleaned = _PHONE_SEPARATORS.sub('', value.strip())

    if len(cleaned) > PHONE_MAX_LENGTH or not _PHONE_PATTERN.match(cleaned):
        return None

    return cleaned
