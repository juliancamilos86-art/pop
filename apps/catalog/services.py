"""RF-14/15: recomendaciones personalizadas (reglas simples, sin ML)."""
from django.db.models import Count
from .models import Producto


def recomendados_para_usuario(request, limite=8):
    tenant = getattr(request, "tenant", None)
    if not tenant:
        return Producto.objects.none()

    base = Producto.objects.filter(tenant=tenant, activo=True)

    if request.user.is_authenticated:
        # Categorías más compradas por el usuario
        from apps.orders.models import PedidoItem
        categorias_frecuentes = (
            PedidoItem.objects.filter(pedido__usuario=request.user, pedido__tenant=tenant)
            .values("producto__categoria")
            .annotate(total=Count("id"))
            .order_by("-total")
        )
        ids_categoria = [c["producto__categoria"] for c in categorias_frecuentes if c["producto__categoria"]]
        if ids_categoria:
            comprados_ids = PedidoItem.objects.filter(
                pedido__usuario=request.user, pedido__tenant=tenant
            ).values_list("producto_id", flat=True)
            recomendados = base.filter(categoria_id__in=ids_categoria).exclude(id__in=comprados_ids)[:limite]
            if recomendados:
                return recomendados

    # Visitante o sin historial: productos más vendidos (populares)
    from apps.orders.models import PedidoItem
    populares_ids = (
        PedidoItem.objects.filter(pedido__tenant=tenant)
        .values("producto")
        .annotate(total=Count("id"))
        .order_by("-total")
        .values_list("producto", flat=True)[:limite]
    )
    if populares_ids:
        return base.filter(id__in=list(populares_ids))
    return base.order_by("-creado_en")[:limite]
