"""Catálogo: lista de deseos, reseñas (moderación y permisos) y precios con presentaciones."""
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.catalog.models import ListaDeseos, Producto, ProductoVariante, Resena
from apps.tenants.models import Tenant

pytestmark = pytest.mark.django_db


@pytest.fixture
def tenant():
    return Tenant.objects.create(nombre="Bioma", slug="bioma", dominio="testserver")


@pytest.fixture
def prod(tenant):
    return Producto.objects.create(tenant=tenant, nombre="Reishi", slug="reishi", precio=Decimal("80000"), stock=3)


@pytest.fixture
def usuario():
    return User.objects.create_user(username="ana", password="clave-segura-123")


def test_deseos_requiere_sesion_y_alterna(client, prod, usuario):
    assert client.post(reverse("catalog:alternar_deseo", args=[prod.id])).status_code == 302
    assert ListaDeseos.objects.count() == 0
    client.force_login(usuario)
    client.post(reverse("catalog:alternar_deseo", args=[prod.id]))
    assert ListaDeseos.objects.count() == 1
    client.post(reverse("catalog:alternar_deseo", args=[prod.id]))
    assert ListaDeseos.objects.count() == 0
    assert client.get(reverse("catalog:alternar_deseo", args=[prod.id])).status_code == 405


def test_deseos_no_redirige_a_sitios_externos(client, prod, usuario):
    client.force_login(usuario)
    r = client.post(reverse("catalog:alternar_deseo", args=[prod.id]), HTTP_REFERER="https://malo.example/robo")
    assert r.status_code == 302 and "malo.example" not in r["Location"]


def test_resena_de_cliente_pasa_por_moderacion(client, prod, usuario):
    client.force_login(usuario)
    client.post(reverse("catalog:crear_resena", args=[prod.slug]), {"puntuacion": 5, "comentario": "Excelente"})
    r = Resena.objects.get()
    assert r.aprobada is False
    assert prod.calificacion_promedio == 0                        # una reseña sin aprobar no suma a la calificación
    assert "Excelente" not in client.get(prod.get_absolute_url()).content.decode()    # no se muestra hasta que se apruebe
    r.aprobada = True; r.save()
    assert prod.calificacion_promedio == 5
    assert "Excelente" in client.get(prod.get_absolute_url()).content.decode()


def test_una_resena_por_usuario_y_puntuacion_valida(client, prod, usuario):
    client.force_login(usuario)
    url = reverse("catalog:crear_resena", args=[prod.slug])
    client.post(url, {"puntuacion": 9, "comentario": "x"})
    assert Resena.objects.count() == 0
    client.post(url, {"puntuacion": 4, "comentario": "bien"})
    client.post(url, {"puntuacion": 1, "comentario": "otra"})
    assert Resena.objects.count() == 1


def test_resena_del_staff_se_publica_directo(client, prod):
    staff = User.objects.create_user(username="admin2", password="clave-segura-123", is_staff=True)
    client.force_login(staff)
    client.post(reverse("catalog:crear_resena", args=[prod.slug]), {"puntuacion": 5, "comentario": "ok"})
    assert Resena.objects.get().aprobada is True


def test_resena_requiere_post_y_sesion(client, prod):
    assert client.get(reverse("catalog:crear_resena", args=[prod.slug])).status_code in (302, 405)
    assert client.post(reverse("catalog:crear_resena", args=[prod.slug]), {"puntuacion": 5, "comentario": "x"}).status_code == 302
    assert Resena.objects.count() == 0


def test_precio_de_oferta_manual_y_presentacion(tenant):
    p = Producto.objects.create(tenant=tenant, nombre="Oferta", slug="oferta", precio=Decimal("100000"), precio_oferta=Decimal("75000"), stock=2)
    assert p.precio_actual == Decimal("75000") and p.tiene_descuento and p.porcentaje_descuento == 25
    v = ProductoVariante.objects.create(producto=p, nombre="Presentación", valor="1 kg", stock=1, precio=Decimal("200000"))
    assert v.precio_base == Decimal("200000") and v.disponible
    assert p.stock_total == 2          # con stock propio mayor que cero no se suman las presentaciones


def test_precio_oferta_mayor_que_el_precio_se_ignora(tenant):
    p = Producto.objects.create(tenant=tenant, nombre="Raro", slug="raro", precio=Decimal("50000"), precio_oferta=Decimal("90000"), stock=1)
    assert p.precio_actual == Decimal("50000") and not p.tiene_descuento


def test_busqueda_por_varias_palabras_y_sin_resultados(client, tenant, prod):
    Producto.objects.create(tenant=tenant, nombre="Reishi extracto", slug="reishi-ext", precio=1, stock=1, descripcion="calma")
    url = reverse("catalog:producto_lista")
    assert "reishi-ext" in client.get(url, {"q": "reishi calma"}).content.decode()
    assert "No encontramos productos" in client.get(url, {"q": "zzzz inexistente"}).content.decode()


def test_inactivos_no_se_listan_ni_se_abren(client, tenant):
    p = Producto.objects.create(tenant=tenant, nombre="Oculto", slug="oculto", precio=1, stock=1, activo=False)
    assert "Oculto" not in client.get(reverse("catalog:producto_lista")).content.decode()
    assert client.get(p.get_absolute_url()).status_code == 404
