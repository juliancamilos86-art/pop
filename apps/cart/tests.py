"""Carrito de sesión: claves por presentación, límites de stock y precios siempre desde la base de datos."""
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.catalog.models import Producto, ProductoVariante
from apps.tenants.models import Tenant

pytestmark = pytest.mark.django_db


@pytest.fixture
def tenant():
    return Tenant.objects.create(nombre="Bioma", slug="bioma", dominio="testserver", whatsapp="573001234567")


@pytest.fixture
def prod(tenant):
    return Producto.objects.create(tenant=tenant, nombre="Reishi", slug="reishi", precio=Decimal("80000"), stock=3)


@pytest.fixture
def prod_var(tenant):
    p = Producto.objects.create(tenant=tenant, nombre="Melena", slug="melena", precio=Decimal("60000"), stock=0)
    v1 = ProductoVariante.objects.create(producto=p, nombre="Presentación", valor="50 g", stock=4, precio=Decimal("60000"))
    v2 = ProductoVariante.objects.create(producto=p, nombre="Presentación", valor="100 g", stock=0, precio=Decimal("110000"))
    return p, v1, v2


def agregar(client, producto, **datos):
    return client.post(reverse("cart:agregar", args=[producto.id]), datos, HTTP_X_REQUESTED_WITH="XMLHttpRequest")


def test_agregar_responde_json_y_cuenta_unidades(client, prod):
    r = agregar(client, prod, cantidad=2)
    assert r.status_code == 200 and r.json()["ok"] and r.json()["cantidad"] == 2
    r = agregar(client, prod, cantidad=1)
    assert r.json()["cantidad"] == 3


def test_no_permite_superar_el_stock(client, prod):
    r = agregar(client, prod, cantidad=99)
    assert r.json()["ok"] and r.json()["cantidad"] == 3 and "disponible" in r.json()["mensaje"]
    assert agregar(client, prod, cantidad=1).json()["cantidad"] == 3


def test_cantidades_invalidas_no_rompen(client, prod):
    assert agregar(client, prod, cantidad="abc").json()["cantidad"] == 1
    assert agregar(client, prod, cantidad="-5").json()["ok"]
    assert agregar(client, prod, cantidad="0").json()["ok"]


def test_producto_con_presentaciones_exige_elegir(client, prod_var):
    p, v1, v2 = prod_var
    r = agregar(client, p, cantidad=1)
    assert r.status_code == 400 and "presentación" in r.json()["mensaje"].lower()
    r = agregar(client, p, cantidad=1, variante_id=v2.id)         # agotada
    assert r.status_code == 400 and "agotada" in r.json()["mensaje"]
    r = agregar(client, p, cantidad=2, variante_id=v1.id)
    assert r.status_code == 200 and r.json()["cantidad"] == 2


def test_variante_de_otro_producto_se_rechaza(client, prod, prod_var):
    _, v1, _ = prod_var
    r = agregar(client, prod, cantidad=1, variante_id=v1.id)       # presentación ajena a este producto
    assert r.status_code == 200                                    # el producto no tiene presentaciones: se ignora el id


def test_producto_de_otra_tienda_da_404(client, tenant):
    otra = Tenant.objects.create(nombre="Otra", slug="otra", dominio="otra.test")
    ajeno = Producto.objects.create(tenant=otra, nombre="Ajeno", slug="ajeno", precio=1000, stock=5)
    assert client.post(reverse("cart:agregar", args=[ajeno.id]), {"cantidad": 1}).status_code == 404


def test_el_precio_se_lee_de_la_base_de_datos(client, prod):
    agregar(client, prod, cantidad=1, precio="1")                  # un precio enviado por el cliente se ignora
    html = client.get(reverse("cart:ver_carrito")).content.decode()
    assert "$80.000" in html and "$1<" not in html


def test_actualizar_y_eliminar(client, prod):
    agregar(client, prod, cantidad=1)
    key = f"{prod.id}:0"
    client.post(reverse("cart:actualizar", args=[key]), {"cantidad": 3})
    assert "$240.000" in client.get(reverse("cart:ver_carrito")).content.decode()
    client.post(reverse("cart:actualizar", args=[key]), {"cantidad": 50})      # se limita al stock
    assert "$240.000" in client.get(reverse("cart:ver_carrito")).content.decode()
    client.post(reverse("cart:eliminar", args=[key]))
    assert "carrito está vacío" in client.get(reverse("cart:ver_carrito")).content.decode()


def test_clave_antigua_y_claves_basura_no_rompen(client, prod):
    sesion = client.session
    sesion["cart"] = {str(prod.id): {"cantidad": 2}, "basura": {"cantidad": 1}, "999999:0": {"cantidad": 1}}
    sesion.save()
    r = client.get(reverse("cart:ver_carrito"))
    assert r.status_code == 200 and "$160.000" in r.content.decode()


def test_producto_inactivo_desaparece_del_carrito(client, prod):
    agregar(client, prod, cantidad=1)
    Producto.objects.filter(pk=prod.pk).update(activo=False)
    assert "carrito está vacío" in client.get(reverse("cart:ver_carrito")).content.decode()


def test_requiere_post(client, prod):
    assert client.get(reverse("cart:agregar", args=[prod.id])).status_code == 405
