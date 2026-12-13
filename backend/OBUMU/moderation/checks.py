"""Yorum metni kontrolü: yasaklı kelimeler ve spam (madde 6).

Kurallar bilerek sade tutuldu; olumsuz eleştiri engellenmez:
- Yasaklı kelime listesindeki bir ifadeyle *başlayan* kelime varsa reddedilir
  (Türkçe ekleri de yakalamak için). Karşılaştırma Türkçe karakter ve
  büyük/küçük harften bağımsızdır.
- Bağlantı (http, www, alan adı) reklam/spam sayılır.
- Aynı kullanıcı aynı metni 24 saat içinde tekrar gönderirse spam sayılır.
"""
import re
from datetime import timedelta

from django.utils import timezone

from restaurants.filters import fold_text

LINK_PATTERN = re.compile(
    r"(https?://|www\.|\b[a-z0-9-]+\.(com|net|org|info|biz|tr|io|co|xyz|site|online)\b)",
    re.IGNORECASE,
)
DUPLICATE_WINDOW = timedelta(hours=24)

BANNED_MESSAGE = ("Yorumunda uygunsuz bir ifade var. Eleştiri yazabilirsin, "
                  "ama hakaret, küfür ve argo kullanma.")
LINK_MESSAGE = "Yorumlarda bağlantı (link) paylaşılamaz."
DUPLICATE_MESSAGE = "Bu yorumu kısa süre önce zaten gönderdin."


def _folded_words(text):
    return re.findall(r"[a-z0-9]+", fold_text(text))


def find_banned_word(text):
    """Metinde yasaklı ifade varsa onu döner, yoksa None."""
    from .models import BannedWord

    folded = " " + " ".join(_folded_words(text)) + " "
    for word in BannedWord.objects.values_list("word", flat=True):
        needle = " ".join(_folded_words(word))
        if needle and f" {needle}" in folded:
            return word
    return None


def comment_problem(text, *, user=None, exclude_review_id=None):
    """Yorum metnindeki sorunu (kullanıcıya gösterilecek mesaj) döner; yoksa None."""
    if find_banned_word(text):
        return BANNED_MESSAGE
    if LINK_PATTERN.search(text):
        return LINK_MESSAGE

    if user is not None and user.is_authenticated:
        from reviews.models import Review

        recent = Review.objects.filter(
            user=user, created_at__gte=timezone.now() - DUPLICATE_WINDOW
        ).exclude(pk=exclude_review_id)
        target = " ".join(_folded_words(text))
        if any(" ".join(_folded_words(c)) == target
               for c in recent.values_list("comment", flat=True)):
            return DUPLICATE_MESSAGE
    return None
