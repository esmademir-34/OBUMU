"""Google için site haritası ve robots.txt.

Bunlar frontend'in adresinden (https://obumu.com.tr/sitemap.xml) açılır:
render.yaml'daki frontend yönlendirmesi istekleri buraya iletir. Bağlantılar
SITE_URL'e (sitenin kendi adresi) göre yazılır, backend adresine göre değil.
"""
from xml.sax.saxutils import escape

from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.cache import cache_page
from django.views.decorators.http import require_GET

from restaurants.models import Restaurant

# Herkese açık, Google'da çıkması istenen sayfalar (frontend yolları).
STATIC_PAGES = ("/", "/restoranlar", "/karsilastirma", "/kampanyalar")


def _site():
    return settings.SITE_URL.rstrip("/")


@require_GET
@cache_page(60 * 60)
def sitemap_xml(request):
    site = _site()
    entries = [(f"{site}{path}", None) for path in STATIC_PAGES]
    for pk, updated in (Restaurant.objects.filter(is_active=True)
                        .order_by("pk").values_list("pk", "updated_at")):
        entries.append((f"{site}/restoran/{pk}", updated))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, updated in entries:
        lastmod = f"<lastmod>{updated.date().isoformat()}</lastmod>" if updated else ""
        lines.append(f"  <url><loc>{escape(loc)}</loc>{lastmod}</url>")
    lines.append("</urlset>")
    return HttpResponse("\n".join(lines) + "\n", content_type="application/xml; charset=utf-8")


@require_GET
def robots_txt(request):
    body = "\n".join([
        "User-agent: *",
        # Kişisel ve yönetim sayfaları aranmasın.
        "Disallow: /profil",
        "Disallow: /isletme",
        "Disallow: /giris",
        "Disallow: /admin/",
        f"Sitemap: {_site()}/sitemap.xml",
        "",
    ])
    return HttpResponse(body, content_type="text/plain; charset=utf-8")
