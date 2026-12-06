"""Pedido por WhatsApp: stock atómico, cupones, estados, permisos y mensaje."""
from datetime import timedelta
from decimal import Decimal
from urllib.parse import parse_qs, unquote, urlparse

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import Producto, ProductoVariante
from apps.orders import services, whatsapp
from apps.orders.models import Pedido
from apps.promotions.models import Cupon
from apps.tenants.models import Tenant

pytestmark = pytest.mark.django_db

DATOS = {"nombre": "Ana Pérez", "telefono": "300 123 4567", "email": "ana@example.com", "ciudad": "Medellín",
         "direccion": "Calle 10 # 20-30", "notas": "Portería", "acepto_terminos": "1"}


@pytest.fixture
def tenant():
    return Tenant.objects.create(nombre="Bioma", slug="bioma", dominio="testserver", whatsapp="3001234567")


@pytest.fixture
def prod(tenant):
    return Producto.objects.create(tenant=tenant, nombre="Reishi", slug="reishi", precio=Decimal("80000"), stock=5)


@pytest.fixture
def var(tenant):
    p = Producto.objects.create(tenant=tenant, nombre="Melena", slug="melena", precio=Decimal("60000"), stock=0)
    v = ProductoVariante.objects.create(producto=p, nombre="Presentación", valor="50 g", stock=4, precio=Decimal("60000"))
    return p, v


@pytest.fixture
def usuario():
    return User.objects.create_user(username="ana", password="clave-segura-123", email="ana@example.com")


@pytest.fixture
def cliente(client, usuario):
    client.force_login(usuario)
    return client


def llenar(client, producto, cantidad=1, **extra):
    return client.post(reverse("cart:agregar", args=[producto.id]), {"cantidad": cantidad, **extra}, HTTP_X_REQUESTED_WITH="XMLHttpRequest")


def test_checkout_exige_sesion(client, prod):
    llenar(client, prod)
    r = client.get(reverse("orders:checkout"))
    assert r.status_code == 302 and "login" in r["Location"]


def test_carrito_vacio_no_deja_pagar(cliente, tenant):
    assert cliente.get(reverse("orders:checkout")).status_code == 302


def test_flujo_completo_crea_pedido_y_descuenta_stock(cliente, prod, usuario):
    llenar(cliente, prod, 2)
    r = cliente.post(reverse("orders:checkout"), DATOS)
    pedido = Pedido.objects.get()
    assert r.status_code == 302 and r["Location"] == f"{reverse('orders:confirmacion', args=[pedido.id])}?nuevo=1"
    assert pedido.usuario == usuario and pedido.estado == Pedido.Estado.PENDIENTE_PAGO and pedido.metodo_pago == "whatsapp"
    assert pedido.total == Decimal("160000") and pedido.acepto_terminos and pedido.items.count() == 1
    prod.refresh_from_db()
    assert prod.stock == 3
    assert "carrito está vacío" in cliente.get(reverse("cart:ver_carrito")).content.decode()   # carrito vaciado


def test_pantalla_de_confirmacion_ofrece_whatsapp_una_sola_vez(cliente, prod):
    llenar(cliente, prod)
    cliente.post(reverse("orders:checkout"), DATOS)
    pedido = Pedido.objects.get()
    nuevo = cliente.get(reverse("orders:confirmacion", args=[pedido.id]), {"nuevo": "1"}).content.decode()
    assert "data-abrir-solo" in nuevo and "https://wa.me/573001234567?text=" in nuevo
    recarga = cliente.get(reverse("orders:confirmacion", args=[pedido.id])).content.decode()
    assert "data-abrir-solo" not in recarga          # recargar la página no vuelve a abrir WhatsApp solo


def test_mensaje_de_whatsapp_contiene_el_pedido(cliente, prod):
    llenar(cliente, prod, 2)
    cliente.post(reverse("orders:checkout"), DATOS)
    pedido = Pedido.objects.get()
    url = whatsapp.url_pedido(pedido, pedido.tenant)
    texto = unquote(parse_qs(urlparse(url).query)["text"][0])
    assert f"#{pedido.id}" in texto and "Ana Pérez" in texto and "2x Reishi" in texto and "$160.000" in texto and "Calle 10" in texto
    assert urlparse(url).path == "/573001234567"          # número de 10 dígitos normalizado con el indicativo 57


def test_mensaje_largo_se_recorta_para_wa_me(tenant, usuario):
    pedido = Pedido.objects.create(tenant=tenant, usuario=usuario, direccion_envio="x", ciudad="y", subtotal=1, total=1, notas="n" * 50)
    for i in range(80):
        p = Producto.objects.create(tenant=tenant, nombre=f"Producto largo número {i}", slug=f"p{i}", precio=1000, stock=1)
        pedido.items.create(producto=p, nombre_producto=p.nombre, precio_unitario=1000, cantidad=1)
    assert len(whatsapp.url_pedido(pedido, tenant)) <= 1800


def test_validaciones_del_formulario(cliente, prod):
    llenar(cliente, prod)
    for quitar in ("nombre", "telefono", "ciudad", "direccion", "acepto_terminos"):
        datos = {k: v for k, v in DATOS.items() if k != quitar}
        assert cliente.post(reverse("orders:checkout"), datos).status_code == 200      # vuelve a mostrar el formulario
    assert Pedido.objects.count() == 0
    assert cliente.post(reverse("orders:checkout"), {**DATOS, "telefono": "12"}).status_code == 200
    prod.refresh_from_db()
    assert prod.stock == 5                                                            # no se descontó nada


def test_stock_insuficiente_al_confirmar_no_crea_pedido_ni_descuenta(cliente, prod):
    llenar(cliente, prod, 3)
    Producto.objects.filter(pk=prod.pk).update(stock=1)          # alguien más compró mientras tanto
    r = cliente.post(reverse("orders:checkout"), DATOS)
    assert r.status_code == 302 and Pedido.objects.count() == 0
    prod.refresh_from_db()
    assert prod.stock == 1


def test_compra_con_presentacion_descuenta_la_presentacion(cliente, var):
    p, v = var
    llenar(cliente, p, 3, variante_id=v.id)
    cliente.post(reverse("orders:checkout"), DATOS)
    v.refresh_from_db()
    assert v.stock == 1
    assert Pedido.objects.get().items.get().variante_nombre == "Presentación: 50 g"


def test_la_ultima_unidad_no_se_vende_dos_veces(tenant, prod, usuario):
    from apps.cart.cart import Carrito
    Producto.objects.filter(pk=prod.pk).update(stock=1)

    class Sesion(dict):
        modified = False

    class Peticion:
        def __init__(self): self.session = Sesion(); self.tenant = tenant
    a, b = Peticion(), Peticion()
    prod.refresh_from_db()
    Carrito(a).agregar(prod, 1); Carrito(b).agregar(prod, 1)
    datos = {"nombre": "A", "telefono": "3001112233", "ciudad": "C", "direccion": "D"}
    services.crear_pedido(tenant=tenant, usuario=usuario, carrito=Carrito(a), datos=datos)
    with pytest.raises(services.PedidoInvalido):
        services.crear_pedido(tenant=tenant, usuario=usuario, carrito=Carrito(b), datos=datos)
    assert Pedido.objects.count() == 1 and Producto.objects.get(pk=prod.pk).stock == 0


def test_cupon_porcentaje_y_conteo_de_usos(cliente, prod, tenant):
    Cupon.objects.create(tenant=tenant, codigo="HONGO10", tipo="porcentaje", valor=10)
    llenar(cliente, prod, 1)
    cliente.post(reverse("orders:checkout"), {"aplicar_cupon": "1", "codigo_cupon": "hongo10"})
    cliente.post(reverse("orders:checkout"), DATOS)
    pedido = Pedido.objects.get()
    assert pedido.descuento == Decimal("8000") and pedido.total == Decimal("72000") and pedido.cupon_codigo == "HONGO10"
    assert Cupon.objects.get(codigo="HONGO10").usos_actuales == 1


def test_cupon_invalido_agotado_o_expirado(cliente, prod, tenant):
    Cupon.objects.create(tenant=tenant, codigo="AGOTADO", valor=10, usos_maximos=1, usos_actuales=1)
    Cupon.objects.create(tenant=tenant, codigo="VIEJO", valor=10, fecha_fin=timezone.now() - timedelta(days=1))
    Cupon.objects.create(tenant=tenant, codigo="MINIMO", valor=10, monto_minimo=Decimal("500000"))
    llenar(cliente, prod)
    for codigo in ("NOEXISTE", "AGOTADO", "VIEJO", "MINIMO"):
        cliente.post(reverse("orders:checkout"), {"aplicar_cupon": "1", "codigo_cupon": codigo})
        assert "cupon_codigo" not in cliente.session
    cliente.post(reverse("orders:checkout"), DATOS)
    assert Pedido.objects.get().descuento == 0


def test_cupon_de_otra_tienda_no_aplica(cliente, prod):
    otra = Tenant.objects.create(nombre="Otra", slug="otra", dominio="otra.test")
    Cupon.objects.create(tenant=otra, codigo="AJENO", valor=50)
    llenar(cliente, prod)
    cliente.post(reverse("orders:checkout"), {"aplicar_cupon": "1", "codigo_cupon": "AJENO"})
    assert "cupon_codigo" not in cliente.session


def test_cancelar_devuelve_stock_y_reactivar_no_lo_infla(cliente, prod):
    llenar(cliente, prod, 2)
    cliente.post(reverse("orders:checkout"), DATOS)
    pedido = Pedido.objects.get()
    prod.refresh_from_db(); assert prod.stock == 3
    pedido.estado = Pedido.Estado.CANCELADO; pedido.save()
    prod.refresh_from_db(); assert prod.stock == 5
    pedido.estado = Pedido.Estado.PENDIENTE_PAGO; pedido.save()
    prod.refresh_from_db(); assert prod.stock == 3
    pedido.estado = Pedido.Estado.CANCELADO; pedido.save()
    prod.refresh_from_db(); assert prod.stock == 5


def test_cambios_de_estado_distintos_de_cancelar_no_tocan_el_stock(cliente, prod):
    llenar(cliente, prod, 1)
    cliente.post(reverse("orders:checkout"), DATOS)
    pedido = Pedido.objects.get()
    for estado in (Pedido.Estado.CONFIRMADO, Pedido.Estado.ENVIADO, Pedido.Estado.ENTREGADO):
        pedido.estado = estado; pedido.save()
    prod.refresh_from_db()
    assert prod.stock == 4


def test_un_cliente_no_ve_pedidos_ajenos(client, prod, usuario, tenant):
    otro = User.objects.create_user(username="otro", password="clave-segura-123")
    pedido = Pedido.objects.create(tenant=tenant, usuario=usuario, direccion_envio="x", ciudad="y", subtotal=1, total=1)
    client.force_login(otro)
    assert client.get(reverse("orders:detalle_pedido", args=[pedido.id])).status_code == 404
    assert client.get(reverse("orders:confirmacion", args=[pedido.id])).status_code == 404
    client.force_login(usuario)
    assert client.get(reverse("orders:detalle_pedido", args=[pedido.id])).status_code == 200
    assert client.get(reverse("orders:mis_pedidos")).status_code == 200


def test_reporte_de_ventas_solo_staff_y_cuenta_ventas_confirmadas(client, tenant, usuario):
    Pedido.objects.create(tenant=tenant, usuario=usuario, direccion_envio="x", ciudad="y", subtotal=100, total=100, estado=Pedido.Estado.CONFIRMADO)
    Pedido.objects.create(tenant=tenant, usuario=usuario, direccion_envio="x", ciudad="y", subtotal=900, total=900, estado=Pedido.Estado.PENDIENTE_PAGO)
    client.force_login(usuario)
    assert client.get(reverse("orders:reporte_ventas")).status_code == 302
    staff = User.objects.create_user(username="admin2", password="clave-segura-123", is_staff=True)
    client.force_login(staff)
    r = client.get(reverse("orders:reporte_ventas"))
    assert r.status_code == 200 and "$100" in r.content.decode() and "$1.000" not in r.content.decode()
