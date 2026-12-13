from django.db import transaction
from django.utils import timezone

from audit.utils import log_admin_action
from restaurants.models import Restaurant

from .models import BusinessApplication, RestaurantManager


class ApplicationError(Exception):
    pass


@transaction.atomic
def approve_application(application, admin):
    """Başvuruyu onaylar; başvuranı restoranın işletme hesabı yapar.

    Restoran seçilmemişse başvurudaki bilgilerle yeni (konumsuz) restoran açılır.
    """
    application = BusinessApplication.objects.select_for_update().get(pk=application.pk)

    if application.status != BusinessApplication.STATUS_PENDING:
        raise ApplicationError(f"{application}: yalnızca bekleyen başvuru onaylanır.")
    if not application.phone_verified:
        raise ApplicationError(
            f"{application}: önce telefonla doğrulayıp 'Telefonla doğrulandı'yı işaretleyin."
        )

    restaurant = application.restaurant
    created = restaurant is None
    if created:
        restaurant = Restaurant.objects.create(
            name=application.restaurant_name,
            address=application.address,
            phone=application.phone,
            description=application.description or None,
        )
        application.restaurant = restaurant

    manager, _ = RestaurantManager.objects.get_or_create(
        user=application.applicant, restaurant=restaurant
    )
    if not manager.is_active:
        manager.is_active = True
        manager.save(update_fields=["is_active"])

    application.status = BusinessApplication.STATUS_APPROVED
    application.reviewed_by = admin
    application.reviewed_at = timezone.now()
    application.save()

    log_admin_action(
        admin, "approve", application,
        changes={
            "status": {"old": "pending", "new": "approved"},
            "restaurant": {"old": None, "new": restaurant.pk},
            "manager": {"old": None, "new": application.applicant.username},
        },
        note="Yeni restoran açıldı." if created else "Mevcut restorana bağlandı.",
    )
    return application


@transaction.atomic
def reject_application(application, admin):
    application = BusinessApplication.objects.select_for_update().get(pk=application.pk)

    if application.status != BusinessApplication.STATUS_PENDING:
        raise ApplicationError(f"{application}: yalnızca bekleyen başvuru reddedilir.")

    application.status = BusinessApplication.STATUS_REJECTED
    application.reviewed_by = admin
    application.reviewed_at = timezone.now()
    application.save()

    log_admin_action(admin, "reject", application,
                     changes={"status": {"old": "pending", "new": "rejected"}},
                     note=application.admin_note)
    return application
