"""RF-14/15: recomendaciones personalizadas (reglas simples, sin ML)."""
from django.db.models import Count, Q
from django.utils import timezone

from .models import Producto


def promociones_vigentes(tenant):
    """Promociones activas y dentro de fechas del tenant, de mayor a menor descuento."""
    from apps.promotions.models import Promocion
    ahora = timezone.now()
    return list(
        Promocion.objects.filter(tenant=tenant, activa=True, fecha_inicio__lte=ahora)
        .filter(Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=ahora))
        .order_by("-porcentaje_descuento")
    )


def attach_promociones(productos, tenant):
    """
    Deja en cada producto su mejor promoción vigente con UNA sola consulta
    (la misma que usa Producto.mejor_promocion), para listados sin N+1.
    """
    productos = list(productos)
    promos = promociones_vigentes(tenant) if tenant else []
    for producto in productos:
        producto._mejor_promo = next(
            (
                pr for pr in promos
                if pr.producto_id == producto.id
                or (pr.producto_id is None and pr.categoria_id and pr.categoria_id == producto.categoria_id)
            ),
            None,
        )
    return productos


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
