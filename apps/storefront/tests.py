"""Pruebas de la tienda: páginas, contenido editable, boletín, robots/sitemap y errores."""
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.urls import reverse

from apps.accounts.models import User
from apps.catalog.models import Categoria, Producto, ProductoVariante
from apps.promotions.models import Promocion
from apps.storefront.models import ConfiguracionTienda, PaginaInformativa, Suscriptor
from apps.tenants.models import Tenant
from django.core.management import call_command
from django.utils import timezone
from datetime import timedelta

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _cache():
    cache.clear()


@pytest.fixture
def tenant():
    return Tenant.objects.create(nombre="Bioma", slug="bioma", dominio="testserver", activo=True, whatsapp="573001234567")


@pytest.fixture
def catalogo(tenant):
    cat = Categoria.objects.create(tenant=tenant, nombre="Hongos funcionales", slug="hongos-funcionales")
    p1 = Producto.objects.create(tenant=tenant, categoria=cat, nombre="Reishi extracto", slug="reishi-extracto", precio=Decimal("82000"),
                                 stock=5, destacado=True, descripcion="Extracto de Ganoderma lucidum", modo_uso="Conservar en lugar fresco.")
    p2 = Producto.objects.create(tenant=tenant, categoria=cat, nombre="Melena de león", slug="melena-de-leon", precio=Decimal("68000"), stock=0)
    ProductoVariante.objects.create(producto=p2, nombre="Presentación", valor="50 g", stock=3, precio=Decimal("68000"))
    ProductoVariante.objects.create(producto=p2, nombre="Presentación", valor="100 g", stock=0, precio=Decimal("115000"))
    return {"cat": cat, "reishi": p1, "melena": p2}


def test_home_sin_tienda_no_rompe(client):
    r = client.get("/")
    assert r.status_code in (200, 404)


def test_home_con_contenido_por_defecto(client, tenant, catalogo):
    r = client.get(reverse("catalog:home"))
    assert r.status_code == 200
    html = r.content.decode()
    assert "Conecta con la naturaleza" in html          # texto original de BIOMA conservado
    assert "bg-particles" in html                        # las partículas siguen presentes
    assert "https://wa.me/573001234567" in html          # botón de WhatsApp con el número de la tienda
    assert "Reishi extracto" in html


def test_home_sin_numero_de_whatsapp_no_muestra_enlace_roto(client, tenant, catalogo):
    tenant.whatsapp = ""
    tenant.save()
    html = client.get(reverse("catalog:home")).content.decode()
    assert "wa.me/?text" not in html and "wa.me/None" not in html


def test_listado_busqueda_y_categoria(client, tenant, catalogo):
    r = client.get(reverse("catalog:producto_lista"), {"q": "reishi"})
    assert r.status_code == 200 and "Reishi extracto" in r.content.decode() and "Melena" not in r.content.decode()
    r = client.get(reverse("catalog:categoria_detalle", args=["hongos-funcionales"]))
    assert r.status_code == 200 and "Melena de león" in r.content.decode()
    assert client.get(reverse("catalog:categoria_detalle", args=["no-existe"])).status_code == 404


def test_orden_invalido_cae_al_orden_por_defecto(client, tenant, catalogo):
    assert client.get(reverse("catalog:producto_lista"), {"orden": "'; DROP TABLE"}).status_code == 200


def test_detalle_producto_con_presentaciones(client, tenant, catalogo):
    r = client.get(catalogo["melena"].get_absolute_url())
    html = r.content.decode()
    assert r.status_code == 200
    assert "50 g" in html and "100 g" in html
    assert "application/ld+json" in html and '"@type": "Product"' in html
    assert "no es un medicamento" in html.lower()        # aviso de salud visible en la ficha


def test_producto_inexistente_o_de_otra_tienda_da_404(client, tenant):
    otra = Tenant.objects.create(nombre="Otra", slug="otra", dominio="otra.test")
    p = Producto.objects.create(tenant=otra, nombre="Ajeno", slug="ajeno", precio=1000, stock=1)
    assert client.get(p.get_absolute_url()).status_code == 404


def test_promocion_vigente_aplica_precio_y_etiqueta(client, tenant, catalogo):
    Promocion.objects.create(tenant=tenant, nombre="Black Friday", producto=catalogo["reishi"], porcentaje_descuento=Decimal("25"),
                             fecha_inicio=timezone.now() - timedelta(days=1), fecha_fin=timezone.now() + timedelta(days=2))
    p = Producto.objects.get(pk=catalogo["reishi"].pk)
    assert p.precio_actual == Decimal("61500")
    html = client.get(reverse("catalog:home")).content.decode()
    assert "$61.500" in html and "-25%" in html
    assert "cuenta-regresiva" in html                    # cuenta regresiva en portada


def test_promocion_vencida_no_aplica(tenant, catalogo):
    Promocion.objects.create(tenant=tenant, nombre="Vieja", producto=catalogo["reishi"], porcentaje_descuento=Decimal("50"),
                             fecha_inicio=timezone.now() - timedelta(days=5), fecha_fin=timezone.now() - timedelta(days=1))
    assert Producto.objects.get(pk=catalogo["reishi"].pk).precio_actual == Decimal("82000")


def test_promocion_de_otra_tienda_no_se_filtra(tenant, catalogo):
    otra = Tenant.objects.create(nombre="Otra", slug="otra", dominio="otra.test")
    Promocion.objects.create(tenant=otra, nombre="Ajena", categoria=None, porcentaje_descuento=Decimal("90"),
                             fecha_inicio=timezone.now() - timedelta(days=1))
    assert Producto.objects.get(pk=catalogo["reishi"].pk).precio_actual == Decimal("82000")


def test_paginas_informativas_y_seed_idempotente(client, tenant):
    call_command("seed_contenido")
    n = PaginaInformativa.objects.filter(tenant=tenant).count()
    assert n >= 6
    call_command("seed_contenido")
    assert PaginaInformativa.objects.filter(tenant=tenant).count() == n
    r = client.get(reverse("storefront:pagina", args=["envios-y-entregas"]))
    assert r.status_code == 200 and "Envíos" in r.content.decode()


def test_seed_no_pisa_lo_editado(tenant):
    call_command("seed_contenido")
    p = PaginaInformativa.objects.get(tenant=tenant, slug="garantias")
    p.contenido = "Texto propio del negocio"
    p.save()
    call_command("seed_contenido")
    assert PaginaInformativa.objects.get(pk=p.pk).contenido == "Texto propio del negocio"


def test_paginas_legales_usan_la_editable_o_el_respaldo(client, tenant):
    assert client.get(reverse("catalog:privacidad")).status_code == 200   # plantilla estática de respaldo
    call_command("seed_contenido")
    assert "Habeas Data" in client.get(reverse("catalog:privacidad")).content.decode()


def test_boletin_guarda_email_y_rechaza_robots(client, tenant):
    r = client.post(reverse("storefront:newsletter"), {"email": "ana@example.com"})
    assert r.status_code in (200, 302) and Suscriptor.objects.filter(tenant=tenant, email="ana@example.com").count() == 1
    client.post(reverse("storefront:newsletter"), {"email": "ana@example.com"})   # duplicado: no falla ni duplica
    assert Suscriptor.objects.filter(tenant=tenant).count() == 1
    client.post(reverse("storefront:newsletter"), {"email": "bot@example.com", "website": "http://spam"})
    assert not Suscriptor.objects.filter(email="bot@example.com").exists()
    client.post(reverse("storefront:newsletter"), {"email": "no-es-correo"})
    assert Suscriptor.objects.count() == 1


def test_robots_y_sitemap(client, tenant, catalogo):
    robots = client.get("/robots.txt")
    assert robots.status_code == 200 and "Disallow: /admin/" in robots.content.decode() and "Sitemap:" in robots.content.decode()
    sm = client.get("/sitemap.xml")
    assert sm.status_code == 200 and "reishi-extracto" in sm.content.decode()
    assert "application/xml" in sm["Content-Type"] or "text/xml" in sm["Content-Type"]


def test_mapa_del_sitio_y_ubicacion(client, tenant, catalogo):
    assert client.get(reverse("storefront:mapa")).status_code == 200
    assert client.get(reverse("storefront:ubicacion")).status_code == 200
    r = client.post(reverse("storefront:ubicacion"), {"departamento": "Antioquia", "ciudad": "Medellín", "next": "https://malo.example/"})
    assert r.status_code == 302 and "malo.example" not in r["Location"]       # sin redirección abierta
    assert client.session["ubicacion"]["ciudad"] == "Medellín"
    r = client.post(reverse("storefront:ubicacion"), {"departamento": "Inventado", "ciudad": "X"})
    assert r.status_code == 200 and "ubicacion" in client.session


def test_404_personalizado(client, tenant):
    r = client.get("/esta-ruta-no-existe/")
    assert r.status_code == 404


def test_pagina_500_es_independiente(client):
    from django.template.loader import render_to_string
    html = render_to_string("500.html")
    assert "Algo salió mal" in html and "<script" not in html


def test_paginas_de_cuenta_renderizan(client, tenant):
    for nombre in ("accounts:login", "accounts:registro"):
        r = client.get(reverse(nombre))
        assert r.status_code == 200 and "auth-caja" in r.content.decode()


def test_tema_oscuro_y_modo_viaje_hooks_presentes(client, tenant):
    html = client.get(reverse("catalog:home")).content.decode()
    assert "data-tema-toggle" in html and "data-viaje-toggle" in html and "bioma-tema" in html
    assert "micelio-fab" in html and "pie-noche" in html


def test_configuracion_se_crea_con_valores_por_defecto(tenant):
    c, creada = ConfiguracionTienda.objects.get_or_create(tenant=tenant)
    assert creada and c.hero_titulo == "Conecta con la naturaleza" and "WhatsApp" in c.instrucciones_pago


def test_exportar_suscriptores_csv_desde_el_admin(client, tenant):
    Suscriptor.objects.create(tenant=tenant, email="ana@correo.com")
    Suscriptor.objects.create(tenant=tenant, email="luis@correo.com")
    admin_user = User.objects.create_superuser(username="jefe", email="jefe@correo.com", password="clave-segura-123")
    client.force_login(admin_user)
    ids = list(Suscriptor.objects.values_list("pk", flat=True))
    r = client.post(reverse("admin:storefront_suscriptor_changelist"),
                    {"action": "exportar_csv", "_selected_action": ids})
    assert r.status_code == 200
    assert r["Content-Type"].startswith("text/csv")
    contenido = r.content.decode("utf-8-sig")
    assert contenido.splitlines()[0] == "correo,tienda,fecha"
    assert "ana@correo.com,Bioma," in contenido and "luis@correo.com" in contenido
