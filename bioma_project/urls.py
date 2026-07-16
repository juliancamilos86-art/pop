from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),  # RF-38: /i18n/setlang/
    path("cuenta/", include("apps.accounts.urls")),
    path("carrito/", include("apps.cart.urls")),
    path("pedidos/", include("apps.orders.urls")),
    path("pagos/", include("apps.payments.urls")),
    path("soporte/", include("apps.support.urls")),
    path("legal/privacidad/", TemplateView.as_view(template_name="legal/privacidad.html"), name="privacidad"),
    path("legal/terminos/", TemplateView.as_view(template_name="legal/terminos.html"), name="terminos"),
    path("", include("apps.catalog.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
