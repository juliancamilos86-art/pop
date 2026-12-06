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


# ----------------------------------------------------------------------------------------------
# Catálogo v2: filtros, orden por calificación, "Ver más", sugerencias, tarjeta y ficha
# ----------------------------------------------------------------------------------------------
from django.utils import timezone  # noqa: E402
from django.utils.text import slugify  # noqa: E402

from apps.catalog.models import Categoria, ProductoImagen  # noqa: E402
from apps.promotions.models import Promocion  # noqa: E402


def _crear(tenant, nombre, precio, stock=5, **extra):
    return Producto.objects.create(tenant=tenant, nombre=nombre, slug=slugify(nombre), precio=Decimal(precio), stock=stock, **extra)


def _nombres_en_orden(respuesta):
    return [p.nombre for p in respuesta.context["page_obj"]]


def test_filtro_por_rango_de_precio(client, tenant):
    _crear(tenant, "Barato", 10000)
    _crear(tenant, "Medio", 50000)
    _crear(tenant, "Caro", 90000)
    url = reverse("catalog:producto_lista")
    r = client.get(url, {"min": 20000, "max": 60000})
    assert _nombres_en_orden(r) == ["Medio"]
    assert [f["etiqueta"] for f in r.context["filtros_activos"]] == ["Desde $20.000", "Hasta $60.000"]
    # Si el mínimo es mayor que el máximo se corrige en vez de mostrar una lista vacía
    assert _nombres_en_orden(client.get(url, {"min": 60000, "max": 20000})) == ["Medio"]
    # "Hasta 0" es un filtro válido: nada cuesta 0
    assert _nombres_en_orden(client.get(url, {"max": 0})) == []


def test_filtros_con_valores_basura_no_rompen_la_pagina(client, tenant):
    _crear(tenant, "Medio", 50000)
    url = reverse("catalog:producto_lista")
    for params in ({"min": "abc"}, {"max": "-5"}, {"min": "1e99"}, {"min": "", "max": ""}, {"page": "xyz"}, {"orden": "inventado"}):
        assert client.get(url, params).status_code == 200


def test_filtro_solo_disponibles_considera_presentaciones(client, tenant):
    _crear(tenant, "Con stock", 10000, stock=2)
    _crear(tenant, "Agotado", 10000, stock=0)
    con_variante = _crear(tenant, "Solo presentacion", 10000, stock=0)
    ProductoVariante.objects.create(producto=con_variante, nombre="Tamaño", valor="100 g", stock=4)
    url = reverse("catalog:producto_lista")
    assert len(_nombres_en_orden(client.get(url))) == 3
    r = client.get(url, {"disponible": "1"})
    assert sorted(_nombres_en_orden(r)) == ["Con stock", "Solo presentacion"]
    assert r.context["filtros_activos"][0]["etiqueta"] == "Disponibles"


def test_filtro_solo_ofertas_incluye_oferta_manual_y_promociones(client, tenant):
    categoria = Categoria.objects.create(tenant=tenant, nombre="Polvos", slug="polvos")
    _crear(tenant, "Normal", 10000)
    _crear(tenant, "Oferta manual", 10000, precio_oferta=Decimal("8000"))
    _crear(tenant, "Oferta falsa", 10000, precio_oferta=Decimal("12000"))      # oferta mayor que el precio: no cuenta
    por_producto = _crear(tenant, "Con promo", 10000)
    _crear(tenant, "En categoria", 10000, categoria=categoria)
    Promocion.objects.create(tenant=tenant, nombre="P1", producto=por_producto, porcentaje_descuento=10, fecha_inicio=timezone.now() - timezone.timedelta(days=1))
    Promocion.objects.create(tenant=tenant, nombre="P2", categoria=categoria, porcentaje_descuento=15, fecha_inicio=timezone.now() - timezone.timedelta(days=1))
    Promocion.objects.create(tenant=tenant, nombre="Vencida", producto=Producto.objects.get(nombre="Normal"), porcentaje_descuento=50,
                             fecha_inicio=timezone.now() - timezone.timedelta(days=5), fecha_fin=timezone.now() - timezone.timedelta(days=1))
    r = client.get(reverse("catalog:producto_lista"), {"oferta": "1"})
    assert sorted(_nombres_en_orden(r)) == ["Con promo", "En categoria", "Oferta manual"]


def test_quitar_filtro_conserva_el_resto(client, tenant):
    _crear(tenant, "Uno", 30000)
    r = client.get(reverse("catalog:producto_lista"), {"q": "uno", "min": 1000, "disponible": 1, "page": 3})
    quitar_min = next(f["quitar"] for f in r.context["filtros_activos"] if f["etiqueta"].startswith("Desde"))
    assert "min=" not in quitar_min and "disponible=1" in quitar_min and "q=uno" in quitar_min and "page=" not in quitar_min
    assert "min=" not in r.context["limpiar_filtros"] and "disponible=" not in r.context["limpiar_filtros"] and "q=uno" in r.context["limpiar_filtros"]


def test_orden_por_mejor_calificados(client, tenant, usuario):
    otra = User.objects.create_user(username="beto", password="clave-segura-123")
    sin_resenas = _crear(tenant, "Sin resenas", 10000)
    regular = _crear(tenant, "Regular", 10000)
    excelente = _crear(tenant, "Excelente", 10000)
    Resena.objects.create(producto=regular, usuario=usuario, puntuacion=3, comentario="ok", aprobada=True)
    Resena.objects.create(producto=excelente, usuario=usuario, puntuacion=5, comentario="top", aprobada=True)
    Resena.objects.create(producto=excelente, usuario=otra, puntuacion=5, comentario="top 2", aprobada=True)
    Resena.objects.create(producto=sin_resenas, usuario=usuario, puntuacion=5, comentario="sin aprobar", aprobada=False)
    r = client.get(reverse("catalog:producto_lista"), {"orden": "valorados"})
    assert _nombres_en_orden(r) == ["Excelente", "Regular", "Sin resenas"]
    primero = next(iter(r.context["page_obj"]))
    assert primero.rating_n == 2 and float(primero.rating_prom) == 5.0


def test_paginacion_de_24_con_boton_ver_mas(client, tenant):
    for i in range(30):
        _crear(tenant, f"Producto {i:02d}", 1000 + i)
    url = reverse("catalog:producto_lista")
    r1 = client.get(url, {"orden": "nombre"})
    html = r1.content.decode()
    assert html.count('<article class="producto-card') == 24 and "Mostrando <b data-ver-mas-mostrados>24</b> de 30" in html
    assert "data-ver-mas" in html and "page=2" in html
    r2 = client.get(url, {"orden": "nombre", "page": 2})
    assert r2.content.decode().count('<article class="producto-card') == 6
    assert "data-ver-mas " not in r2.content.decode().replace("data-ver-mas-mostrados", "")      # en la última página no hay más


def test_categoria_aplica_los_mismos_filtros(client, tenant):
    categoria = Categoria.objects.create(tenant=tenant, nombre="Polvos", slug="polvos")
    _crear(tenant, "Polvo barato", 10000, categoria=categoria)
    _crear(tenant, "Polvo caro", 90000, categoria=categoria)
    _crear(tenant, "Fuera de categoria", 12000)
    r = client.get(reverse("catalog:categoria_detalle", args=[categoria.slug]), {"max": 20000, "orden": "precio_asc"})
    assert _nombres_en_orden(r) == ["Polvo barato"]
    assert r.context["rango_min"] == 10000 and r.context["rango_max"] == 90000
    assert 'id="cat-bar"' in r.content.decode()


def test_sugerencias_de_busqueda(client, tenant):
    otra_tienda = Tenant.objects.create(nombre="Otra", slug="otra", dominio="otra.example")
    categoria = Categoria.objects.create(tenant=tenant, nombre="Melena de leon", slug="melena")
    _crear(tenant, "Melena de leon polvo", 50000, categoria=categoria)
    _crear(tenant, "Reishi", 40000)
    _crear(tenant, "Melena oculta", 1000, activo=False)
    _crear(otra_tienda, "Melena de otra tienda", 1000)
    url = reverse("catalog:sugerencias")
    assert client.get(url, {"q": "m"}).json() == {"productos": [], "categorias": []}            # menos de 2 letras: nada
    datos = client.get(url, {"q": "melena"}).json()
    assert [p["nombre"] for p in datos["productos"]] == ["Melena de leon polvo"]               # sin inactivos ni de otra tienda
    assert datos["productos"][0]["precio"] == "$50.000" and datos["productos"][0]["url"].startswith("/productos/")
    assert [c["nombre"] for c in datos["categorias"]] == ["Melena de leon"]
    assert client.post(url).status_code in (200, 405)    # nunca falla con un 500


def test_deseos_responde_json_sin_recargar(client, prod, usuario):
    client.force_login(usuario)
    url = reverse("catalog:alternar_deseo", args=[prod.id])
    r = client.post(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
    assert r.status_code == 200 and r.json()["activo"] is True and ListaDeseos.objects.count() == 1
    r = client.post(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
    assert r.json()["activo"] is False and ListaDeseos.objects.count() == 0


def test_tarjeta_corazon_agregado_rapido_y_presentaciones(client, tenant, usuario):
    simple = _crear(tenant, "Simple", 10000)
    con_variantes = _crear(tenant, "Con presentaciones", 20000, stock=0)
    ProductoVariante.objects.create(producto=con_variantes, nombre="Tamaño", valor="50 g", stock=3)
    agotado = _crear(tenant, "Agotado", 5000, stock=0)
    url = reverse("catalog:producto_lista")
    anonimo = client.get(url).content.decode()
    assert "Inicia sesión para guardar" in anonimo and "data-deseo" not in anonimo        # sin sesión: enlace al login, no formulario
    assert anonimo.count("data-agregar-rapido") == 1                                       # solo el producto simple y disponible
    assert "Elegir presentación de Con presentaciones" in anonimo
    assert reverse("cart:agregar", args=[agotado.id]) not in anonimo
    ListaDeseos.objects.create(usuario=usuario, producto=simple)
    client.force_login(usuario)
    logueado = client.get(url).content.decode()
    assert logueado.count('aria-pressed="true"') == 1 and "bi-heart-fill" in logueado
    assert "Quitar Simple de deseos" in logueado and "Guardar Agotado en deseos" in logueado


def test_tarjeta_muestra_segunda_imagen_y_stock_bajo(client, tenant):
    p = _crear(tenant, "Con fotos", 10000, stock=2)
    ProductoImagen.objects.create(producto=p, imagen="productos/a.jpg", orden=1)
    ProductoImagen.objects.create(producto=p, imagen="productos/b.jpg", orden=2)
    sola = _crear(tenant, "Una foto", 10000, stock=1)
    ProductoImagen.objects.create(producto=sola, imagen="productos/c.jpg", orden=1)
    html = client.get(reverse("catalog:producto_lista")).content.decode()
    assert html.count("producto-card__img--2") == 1 and "productos/b.jpg" in html
    assert "Quedan 2" in html and "Última unidad" in html


def test_lista_de_deseos_marca_todos_los_corazones(client, tenant, usuario):
    a, b = _crear(tenant, "Uno", 1000), _crear(tenant, "Dos", 2000)
    ListaDeseos.objects.create(usuario=usuario, producto=a)
    ListaDeseos.objects.create(usuario=usuario, producto=b)
    client.force_login(usuario)
    html = client.get(reverse("catalog:lista_deseos")).content.decode()
    assert html.count('aria-pressed="true"') == 2


def test_ficha_resumen_de_resenas_y_datos_estructurados(client, tenant, usuario):
    p = _crear(tenant, "Con opiniones", 30000)
    sin = _crear(tenant, "Sin opiniones", 30000)
    for i, nota in enumerate((5, 5, 4)):
        u = User.objects.create_user(username=f"u{i}", password="clave-segura-123")
        Resena.objects.create(producto=p, usuario=u, puntuacion=nota, comentario=f"c{i}", aprobada=True)
    Resena.objects.create(producto=p, usuario=usuario, puntuacion=1, comentario="pendiente", aprobada=False)
    r = client.get(p.get_absolute_url())
    resumen = r.context["resumen_resenas"]
    assert resumen["total"] == 3 and resumen["promedio"] == 4.7
    assert [d["cantidad"] for d in resumen["distribucion"]] == [2, 1, 0, 0, 0]
    html = r.content.decode()
    assert '"aggregateRating"' in html and '"reviewCount": "3"' in html and "pendiente" not in html
    assert "aggregateRating" not in client.get(sin.get_absolute_url()).content.decode()
    assert "Sin reseñas todavía" in client.get(sin.get_absolute_url()).content.decode()


def test_ficha_con_video_galeria_y_barra_de_compra(client, tenant):
    p = _crear(tenant, "Con video", 30000, video_url="https://youtu.be/abc123XYZ_-")
    ProductoImagen.objects.create(producto=p, imagen="productos/a.jpg", orden=1)
    ProductoImagen.objects.create(producto=p, imagen="productos/b.jpg", orden=2)
    assert p.video_miniatura == "https://i.ytimg.com/vi/abc123XYZ_-/hqdefault.jpg"
    html = client.get(p.get_absolute_url()).content.decode()
    assert "miniatura--video" in html and 'data-video="https://www.youtube-nocookie.com/embed/abc123XYZ_-' in html
    assert "<iframe" not in html.split("<noscript>")[0]          # el video se carga al hacer clic, no con la página
    assert 'id="barra-compra"' in html and 'id="datos-vista"' in html and "data-galeria-sig" in html
    agotado = _crear(tenant, "Sin stock", 1000, stock=0)
    assert 'id="barra-compra"' not in client.get(agotado.get_absolute_url()).content.decode()
    vimeo = _crear(tenant, "Vimeo", 1000, video_url="https://vimeo.com/12345")
    assert vimeo.video_miniatura == ""


def test_ficha_datos_para_vistos_recientemente_son_seguros(client, tenant):
    p = _crear(tenant, 'Hongo "raro" </script>', 12000)
    html = client.get(p.get_absolute_url()).content.decode()
    datos = html.split('id="datos-vista" type="application/json">')[1].split("</script>")[0]
    assert "</script>" not in datos and "\\u003C/script\\u003E" in datos          # json_script escapa el cierre de etiqueta


# ---------------------------------------------------------------- Red de micelio (portada con scroll)

def test_portada_incluye_la_red_de_micelio(client, tenant):
    r = client.get("/")
    assert r.status_code == 200
    html = r.content.decode()
    assert "data-red-micelio" in html
    assert html.count('<article class="rm-esc') == 7
    assert 'id="rm-sym-psilocybe"' in html and "rm-g-psilo" in html  # el sprite viaja una sola vez
    assert html.count('<svg class="rm-sprite"') == 1


def test_la_escena_psilocybe_es_solo_arte(client, tenant):
    from apps.catalog import red_micelio
    # Aunque exista un producto con ese nombre, la escena de arte nunca se enlaza ni se vende.
    Producto.objects.create(tenant=tenant, nombre="Psilocybe cubensis", slug="psilocybe-x", precio=Decimal("1000"), stock=5)
    request = client.get("/").wsgi_request
    especies = red_micelio.especies_para(request)
    arte = especies[0]
    assert arte["clave"] == "psilocybe" and arte["arte"] is True
    assert arte["producto"] is None and arte["agregar_rapido"] is False
    html = client.get("/").content.decode()
    seccion = html[html.index("data-red-micelio"):html.index("</section>", html.index("data-red-micelio"))]
    assert "psilocybe-x" not in seccion  # el producto puede salir en otras vitrinas, nunca en la escena de arte


def test_la_red_muestra_precio_y_agrega_el_producto_que_coincide(client, tenant, prod):
    html = client.get("/").content.decode()
    assert "$80.000" in html
    assert reverse("cart:agregar", args=[prod.id]) in html


def test_la_red_ofrece_buscar_cuando_no_hay_producto(client, tenant):
    from apps.catalog import red_micelio
    especies = red_micelio.especies_para(client.get("/").wsgi_request)
    ostra = next(e for e in especies if e["clave"] == "ostra")
    assert ostra["producto"] is None
    assert ostra["buscar_url"].endswith("?q=ostra")


def test_la_red_prefiere_producto_disponible(tenant):
    from apps.catalog import red_micelio
    agotado = Producto.objects.create(tenant=tenant, nombre="Reishi agotado", slug="reishi-a", precio=Decimal("10"), stock=0)
    libre = Producto.objects.create(tenant=tenant, nombre="Reishi extracto", slug="reishi-b", precio=Decimal("20"), stock=4)
    esp = next(e for e in red_micelio.ESPECIES if e["clave"] == "reishi")
    assert red_micelio._producto_para(esp, [agotado, libre]).id == libre.id


def test_la_red_normaliza_acentos_y_mayusculas(tenant):
    from apps.catalog import red_micelio
    melena = Producto.objects.create(tenant=tenant, nombre="MELENA de León en polvo", slug="m", precio=Decimal("10"), stock=2)
    esp = next(e for e in red_micelio.ESPECIES if e["clave"] == "melena-de-leon")
    assert red_micelio._producto_para(esp, [melena]).id == melena.id

