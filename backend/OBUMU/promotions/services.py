from django.db import transaction
from django.utils import timezone

from audit.utils import log_admin_action

from .models import Campaign, SponsorApplication, Sponsorship


class PromotionError(Exception):
    pass


def _review(obj, admin, status):
    old = obj.status
    obj.status = status
    obj.reviewed_by = admin
    obj.reviewed_at = timezone.now()
    return old


@transaction.atomic
def approve_campaign(campaign, admin):
    campaign = Campaign.objects.select_for_update().get(pk=campaign.pk)
    if campaign.status != "pending":
        raise PromotionError(f"{campaign}: yalnızca onay bekleyen kampanya onaylanır.")
    if campaign.ends_at <= timezone.now():
        raise PromotionError(f"{campaign}: bitiş tarihi geçmiş, onaylanamaz.")
    old = _review(campaign, admin, "approved")
    campaign.save()
    log_admin_action(admin, "approve", campaign,
                     changes={"status": {"old": old, "new": "approved"}})


@transaction.atomic
def reject_campaign(campaign, admin):
    campaign = Campaign.objects.select_for_update().get(pk=campaign.pk)
    if campaign.status != "pending":
        raise PromotionError(f"{campaign}: yalnızca onay bekleyen kampanya reddedilir.")
    old = _review(campaign, admin, "rejected")
    campaign.save()
    log_admin_action(admin, "reject", campaign,
                     changes={"status": {"old": old, "new": "rejected"}})


@transaction.atomic
def remove_campaign(campaign, admin):
    """Onaylı kampanyayı süresi dolmadan yayından kaldırır."""
    campaign = Campaign.objects.select_for_update().get(pk=campaign.pk)
    if campaign.status != "approved":
        raise PromotionError(f"{campaign}: yalnızca onaylı kampanya kaldırılır.")
    campaign.status = "removed"
    campaign.removed_at = timezone.now()
    campaign.save()
    log_admin_action(admin, "update", campaign, note="Kampanya erken kaldırıldı.",
                     changes={"status": {"old": "approved", "new": "removed"}})


@transaction.atomic
def approve_sponsor(application, admin):
    application = SponsorApplication.objects.select_for_update().get(pk=application.pk)
    if application.status != "pending":
        raise PromotionError(f"{application}: yalnızca bekleyen başvuru onaylanır.")
    old = _review(application, admin, "approved")
    application.save()

    sponsorship, _ = Sponsorship.objects.get_or_create(restaurant=application.restaurant)
    sponsorship.is_active = True
    sponsorship.started_at = timezone.now()
    sponsorship.ended_at = None
    sponsorship.save()

    log_admin_action(admin, "approve", application,
                     changes={"status": {"old": old, "new": "approved"},
                              "sponsored": {"old": False, "new": True}})


@transaction.atomic
def reject_sponsor(application, admin):
    application = SponsorApplication.objects.select_for_update().get(pk=application.pk)
    if application.status != "pending":
        raise PromotionError(f"{application}: yalnızca bekleyen başvuru reddedilir.")
    old = _review(application, admin, "rejected")
    application.save()
    log_admin_action(admin, "reject", application,
                     changes={"status": {"old": old, "new": "rejected"}})


@transaction.atomic
def end_sponsorship(sponsorship, admin):
    sponsorship = Sponsorship.objects.select_for_update().get(pk=sponsorship.pk)
    if not sponsorship.is_active:
        return
    sponsorship.is_active = False
    sponsorship.ended_at = timezone.now()
    sponsorship.save()
    log_admin_action(admin, "update", sponsorship, note="Sponsorluk sonlandırıldı.",
                     changes={"is_active": {"old": True, "new": False}})
