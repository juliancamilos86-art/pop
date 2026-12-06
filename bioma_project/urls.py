from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "BIOMA · Administración"
admin.site.site_title = "BIOMA"
admin.site.index_title = "Panel de la tienda"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),  # RF-38: /i18n/setlang/
    path("cuenta/", include("apps.accounts.urls")),
    path("carrito/", include("apps.cart.urls")),
    path("pedidos/", include("apps.orders.urls")),
    path("pagos/", include("apps.payments.urls")),
    path("soporte/", include("apps.support.urls")),
    # robots.txt, sitemap.xml y páginas informativas viven en storefront; las rutas legales en catalog
    path("", include("apps.storefront.urls")),
    path("", include("apps.catalog.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "apps.storefront.views.error_404"
handler500 = "apps.storefront.views.error_500"
