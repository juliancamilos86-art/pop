from django.http import Http404
from django.utils.deprecation import MiddlewareMixin
from .models import Tenant


class TenantMiddleware(MiddlewareMixin):
    """
    Resuelve la tienda (Tenant) activa según el host de la petición y la
    expone en request.tenant. En desarrollo, si no hay match, usa la primera
    tienda activa (o None) para no bloquear el trabajo local.
    """

    def process_request(self, request):
        host = request.get_host().split(":")[0].lower()
        tenant = Tenant.objects.filter(dominio__iexact=host, activo=True).first()
        if tenant is None:
            from django.conf import settings
            if settings.DEBUG:
                tenant = Tenant.objects.filter(activo=True).first()
            else:
                raise Http404("Tienda no encontrada para este dominio.")
        request.tenant = tenant
