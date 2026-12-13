from django.db import transaction
from django.utils import timezone

from audit.utils import log_admin_action
from reviews.models import Review

from .models import ReviewReport


@transaction.atomic
def remove_review(review, admin, note=""):
    """Yorumu gizler (silmez) ve bekleyen şikâyetlerini 'kaldırıldı' yapar."""
    review = Review.objects.select_for_update().get(pk=review.pk)
    if not review.is_removed:
        review.is_removed = True
        review.removed_at = timezone.now()
        review.save()  # sinyal restoran puanını yeniden hesaplar
        log_admin_action(admin, "update", review, note=note or "Yorum kaldırıldı.",
                         changes={"is_removed": {"old": False, "new": True}})
    _close_reports(review, admin, ReviewReport.STATUS_REMOVED)


@transaction.atomic
def keep_review(review, admin, note=""):
    """Yorum kurallara uygun: bekleyen şikâyetleri 'bırakıldı' yapar."""
    count = _close_reports(review, admin, ReviewReport.STATUS_KEPT)
    if count:
        log_admin_action(admin, "other", review, note=note or "Yorum bırakıldı.",
                         changes={"reports_closed": count})


@transaction.atomic
def restore_review(review, admin):
    review = Review.objects.select_for_update().get(pk=review.pk)
    if review.is_removed:
        review.is_removed = False
        review.removed_at = None
        review.save()
        log_admin_action(admin, "update", review, note="Yorum geri yüklendi.",
                         changes={"is_removed": {"old": True, "new": False}})


def _close_reports(review, admin, status):
    return ReviewReport.objects.filter(
        review=review, status=ReviewReport.STATUS_PENDING
    ).update(status=status, reviewed_by=admin, reviewed_at=timezone.now())
