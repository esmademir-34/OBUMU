from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def api_root(request):
    """GET / — "Not Found" yerine: bu bir API'dir, adresler şunlardır."""
    def url(path):
        return request.build_absolute_uri(path)

    return Response({
        "name": "OBUMU API",
        "message": "Bu adres OBUMU'nun arka tarafıdır (API). Site değildir; "
                   "veriler aşağıdaki adreslerden alınır.",
        "endpoints": {
            "restoranlar": url("/api/restaurants/"),
            "one_cikanlar": url("/api/restaurants/featured/"),
            "kampanyalar": url("/api/campaigns/"),
            "kullanicilar": url("/api/users/"),
            "yonetici_paneli": url("/admin/"),
        },
        "docs": "https://github.com/esmademir-34/OBUMU/blob/main/backend/README.md",
    })
