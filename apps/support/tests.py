"""Micelio: motor de respuestas, seguridad de contenido, API (CSRF, límite, escalamiento) y modelo de lenguaje opcional."""
import json
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import Categoria, Producto
from apps.orders.models import Pedido
from apps.promotions.models import Promocion
from apps.support import llm
from apps.support.engine import Micelio, normalizar
from apps.support.models import Conversacion, Mensaje, PreguntaFrecuente
from apps.tenants.models import Tenant

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _cache():
    cache.clear()


@pytest.fixture
def tenant():
    return Tenant.objects.create(nombre="Bioma", slug="bioma", dominio="testserver", whatsapp="573001234567")


@pytest.fixture
def catalogo(tenant):
    cat = Categoria.objects.create(tenant=tenant, nombre="Hongos funcionales", slug="hongos-funcionales")
    reishi = Producto.objects.create(tenant=tenant, categoria=cat, nombre="Reishi extracto", slug="reishi", precio=Decimal("82000"), stock=5)
    melena = Producto.objects.create(tenant=tenant, categoria=cat, nombre="Melena de león", slug="melena", precio=Decimal("68000"), stock=0)
    Promocion.objects.create(tenant=tenant, nombre="Promo", producto=reishi, porcentaje_descuento=Decimal("10"),
                             fecha_inicio=timezone.now() - timedelta(days=1), fecha_fin=timezone.now() + timedelta(days=3))
    return reishi, melena


def preguntar(tenant, texto, usuario=None, ctx=None):
    return Micelio(tenant, usuario, ctx if ctx is not None else {}).responder(texto)


def test_normalizar_quita_tildes_y_mayusculas():
    assert normalizar("  ¿Cuánto CUESTA el Envío?  ") == "cuanto cuesta el envio"


def test_precio_con_promocion(tenant, catalogo):
    r = preguntar(tenant, "¿cuánto cuesta el reishi?")
    assert "$73.800" in r.texto and "$82.000" in r.texto
    assert r.tarjetas and r.tarjetas[0]["nombre"] == "Reishi extracto"


def test_stock_agotado(tenant, catalogo):
    r = preguntar(tenant, "tienen melena de leon disponible?")
    assert "agotad" in r.texto.lower()


def test_ofertas_listan_productos_en_promocion(tenant, catalogo):
    r = preguntar(tenant, "tienen ofertas?")
    assert any(t["nombre"] == "Reishi extracto" for t in r.tarjetas)


def test_tolera_errores_de_tipeo(tenant, catalogo):
    assert preguntar(tenant, "enbios a medellin").intencion == "envios"
    assert "Reishi" in preguntar(tenant, "precio del reisi").texto


def test_envios_y_pagos_hablan_de_whatsapp(tenant):
    assert "WhatsApp" in preguntar(tenant, "¿cómo puedo pagar?").texto
    assert "tarjeta" not in preguntar(tenant, "como pago").texto.lower() or "nunca" in preguntar(tenant, "como pago").texto.lower()


def test_no_da_dosis_ni_consejo_medico(tenant):
    r = preguntar(tenant, "¿cuántos gramos de reishi debo tomar al día para la diabetes?")
    texto = r.texto.lower()
    assert "profesional" in texto or "médico" in texto or "medico" in texto
    assert not any(c in texto for c in ("gramos al día", "1 g", "2 g", "mg"))


def test_no_ayuda_con_psicoactivos(tenant):
    r = preguntar(tenant, "cómo cultivo hongos mágicos psilocybe cubensis")
    texto = r.texto.lower()
    assert "no vendemos" in texto and "ni damos indicaciones de cultivo" in texto
    assert "esporas" not in texto and "sustrato" not in texto and "temperatura" not in texto


def test_hongos_silvestres_advierten_y_dan_la_linea_de_emergencia(tenant):
    r = preguntar(tenant, "comí un hongo silvestre y creo que es venenoso")
    assert "123" in r.texto


def test_hablar_con_asesor_ofrece_escalar(tenant):
    r = preguntar(tenant, "quiero hablar con un asesor")
    assert r.accion and r.accion["tipo"] in ("escalar", "whatsapp")


def test_estado_de_pedido_pide_iniciar_sesion(tenant):
    r = preguntar(tenant, "¿dónde está mi pedido?")
    assert r.accion and "login" in r.accion["url"]


def test_estado_de_pedido_de_usuario_no_filtra_pedidos_ajenos(tenant):
    ana = User.objects.create_user(username="ana", password="clave-segura-123")
    luis = User.objects.create_user(username="luis", password="clave-segura-123")
    Pedido.objects.create(tenant=tenant, usuario=luis, direccion_envio="x", ciudad="y", subtotal=1, total=1)
    r = preguntar(tenant, "¿cuál es el estado de mi pedido?", usuario=ana)
    assert "no tienes pedidos" in r.texto.lower() or "aún no" in r.texto.lower() or "no encontr" in r.texto.lower()


def test_pregunta_desconocida_ofrece_ayuda_humana(tenant):
    r = preguntar(tenant, "xqzv wlkj ñandú turbina")
    assert r.intencion == "desconocido" and r.accion


def test_pregunta_frecuente_del_admin_tiene_prioridad(tenant):
    PreguntaFrecuente.objects.create(tenant=tenant, pregunta_clave="horario, abren, cierran", respuesta="Abrimos de lunes a sábado de 8 a 6.")
    assert "lunes a sábado" in preguntar(tenant, "¿a qué hora abren?").texto


def test_contexto_recuerda_el_producto(tenant, catalogo):
    ctx = {}
    preguntar(tenant, "háblame del reishi", ctx=ctx)
    r = preguntar(tenant, "¿y cuánto cuesta?", ctx=ctx)
    assert "Reishi" in r.texto


def test_no_mezcla_productos_de_otra_tienda(tenant, catalogo):
    otra = Tenant.objects.create(nombre="Otra", slug="otra", dominio="otra.test")
    Producto.objects.create(tenant=otra, nombre="Cordyceps ajeno", slug="cordy", precio=1000, stock=1)
    assert "ajeno" not in preguntar(tenant, "precio del cordyceps").texto.lower()


# ------------------------------------------------------------------ API
def post(client, url, datos, **extra):
    return client.post(url, json.dumps(datos), content_type="application/json", **extra)


def test_api_chat_responde_y_guarda_historial(client, tenant, catalogo):
    r = post(client, reverse("support:api_chat"), {"mensaje": "precio del reishi"})
    d = r.json()
    assert r.status_code == 200 and d["ok"] and "$73.800" in d["respuesta"] and d["tarjetas"]
    assert Conversacion.objects.count() == 1 and Mensaje.objects.count() == 2
    hist = client.get(reverse("support:api_estado")).json()
    assert [m["origen"] for m in hist["mensajes"]] == ["usuario", "bot"]


def test_api_exige_csrf():
    c = Client(enforce_csrf_checks=True)
    Tenant.objects.create(nombre="Bioma", slug="bioma", dominio="testserver")
    assert post(c, reverse("support:api_chat"), {"mensaje": "hola"}).status_code == 403
    assert c.post(reverse("support:api_escalar")).status_code == 403


def test_api_valida_entrada(client, tenant):
    url = reverse("support:api_chat")
    assert client.post(url, "no es json", content_type="application/json").status_code == 400
    assert post(client, url, {"mensaje": "   "}).status_code == 400
    assert post(client, url, ["lista"]).status_code == 400
    assert post(client, url, {"mensaje": "x" * 5000}).status_code == 200      # se recorta, no se rompe
    assert max(len(m.texto) for m in Mensaje.objects.filter(origen="usuario")) <= 500
    assert client.get(url).status_code == 405


def test_api_limite_por_minuto(client, tenant):
    with override_settings(BOT_MAX_MENSAJES_POR_MINUTO=3):
        codigos = [post(client, reverse("support:api_chat"), {"mensaje": "hola"}).status_code for _ in range(5)]
    assert codigos[:3] == [200, 200, 200] and codigos[3:] == [429, 429]


def test_api_sin_tienda_da_404(client):
    assert post(client, reverse("support:api_chat"), {"mensaje": "hola"}).status_code in (404,)


def test_escalar_y_respuesta_del_equipo(client, tenant):
    post(client, reverse("support:api_chat"), {"mensaje": "hola, necesito ayuda con mi compra"})
    r = client.post(reverse("support:api_escalar"))
    d = r.json()
    assert r.status_code == 200 and d["escalada"] and d["whatsapp_url"].startswith("https://wa.me/573001234567")
    # mientras está escalada, el bot no contesta solo
    r = post(client, reverse("support:api_chat"), {"mensaje": "¿alguien?"})
    assert r.json()["escalada"] is True and "equipo" in r.json()["respuesta"].lower()
    # el agente responde desde el admin y el cliente lo recibe con el sondeo
    conv = Conversacion.objects.get()
    ultimo = Mensaje.objects.filter(conversacion=conv).order_by("-id").first().id
    Mensaje.objects.create(conversacion=conv, origen=Mensaje.Origen.AGENTE, texto="Hola, soy Laura del equipo.")
    nuevos = client.get(reverse("support:api_estado"), {"despues": ultimo}).json()
    assert [m["texto"] for m in nuevos["mensajes"]] == ["Hola, soy Laura del equipo."] and nuevos["escalada"]


def test_la_conversacion_es_privada_por_sesion(client, tenant):
    post(client, reverse("support:api_chat"), {"mensaje": "mensaje privado de ana"})
    otro = Client()
    assert otro.get(reverse("support:api_estado")).json()["mensajes"] == []


def test_nombre_de_producto_con_html_viaja_como_dato_no_como_marcado(client, tenant):
    Producto.objects.create(tenant=tenant, nombre="<img src=x onerror=alert(1)> Reishi", slug="xss", precio=1000, stock=1)
    d = post(client, reverse("support:api_chat"), {"mensaje": "precio del reishi"}).json()
    assert d["ok"]                  # el JSON lo transporta como texto; micelio.js lo pinta con textContent


def test_llm_apagado_por_defecto_no_hace_peticiones(client, tenant):
    assert llm.habilitado() is False
    with mock.patch("apps.support.llm.requests.post") as red:
        post(client, reverse("support:api_chat"), {"mensaje": "xqzv wlkj ñandú turbina"})
    red.assert_not_called()


@override_settings(BOT_LLM_ENABLED=True, OPENROUTER_API_KEY="clave-falsa")
def test_llm_solo_responde_lo_que_el_motor_no_entiende(client, tenant, catalogo):
    with mock.patch("apps.support.views.llm.consultar", return_value="Respuesta del modelo") as c:
        d = post(client, reverse("support:api_chat"), {"mensaje": "xqzv wlkj ñandú turbina"}).json()
        assert d["respuesta"] == "Respuesta del modelo" and c.call_count == 1
        d = post(client, reverse("support:api_chat"), {"mensaje": "precio del reishi"}).json()
        assert "$73.800" in d["respuesta"] and c.call_count == 1             # el catálogo no pasa por el modelo


@override_settings(BOT_LLM_ENABLED=True, OPENROUTER_API_KEY="clave-falsa", BOT_LLM_MODEL="modelo/x", BOT_LLM_TIMEOUT=2)
def test_llm_limpia_enlaces_y_tolera_fallos():
    ok = mock.Mock(); ok.raise_for_status = lambda: None
    ok.json.return_value = {"choices": [{"message": {"content": "**Hola** visita https://malo.example ahora"}}]}
    with mock.patch("apps.support.llm.requests.post", return_value=ok):
        assert "http" not in llm.consultar("hola") and "**" not in llm.consultar("hola")
    with mock.patch("apps.support.llm.requests.post", side_effect=RuntimeError("sin red")):
        assert llm.consultar("hola") is None


def test_el_historial_del_modelo_va_en_orden_y_sin_repetir_el_ultimo(client, tenant):
    with override_settings(BOT_LLM_ENABLED=True, OPENROUTER_API_KEY="k"):
        with mock.patch("apps.support.views.llm.consultar", return_value="ok") as c:
            for i in range(20):
                post(client, reverse("support:api_chat"), {"mensaje": f"zzqx pregunta rara {i}"})
    historial = c.call_args.args[3]
    assert len(historial) <= 12 and historial[-1][1] != "zzqx pregunta rara 19"
    textos = [t for o, t in historial if o == "usuario"]
    assert textos == sorted(textos, key=lambda t: int(t.rsplit(" ", 1)[1]))      # cronológico
    assert any("18" in t for t in textos)                                         # contiene los más recientes


def test_pagina_de_chat_clasica_sigue_funcionando(client, tenant):
    assert client.get(reverse("support:chat")).status_code == 200


@pytest.mark.parametrize("texto, esperado", [
    ("que hongo me ayuda a concentrarme", "Melena de León"),
    ("tienen algo para dormir? ando muy estresado", "Reishi"),
    ("necesito energia para entrenar", "Cordyceps"),
    ("me ayudas con algo para las defensas", "Reishi"),
])
def test_recomienda_segun_el_objetivo_aunque_lo_diga_con_verbos(tenant, catalogo, texto, esperado):
    r = preguntar(tenant, texto)
    assert r.intencion == "recomendar", (texto, r.intencion, r.texto[:80])
    assert esperado in r.texto


def test_cocina_sigue_llevando_al_catalogo(tenant, catalogo):
    r = preguntar(tenant, "que productos de cocina tienen")
    assert r.intencion != "recomendar" or "Shiitake" in r.texto


def test_hongos_encontrados_en_el_campo_activan_la_advertencia(tenant):
    r = preguntar(tenant, "encontre unos hongos en el campo se pueden comer?")
    assert r.intencion == "silvestres"
    assert "123" in r.texto


def test_no_encontrar_un_producto_no_activa_la_advertencia(tenant, catalogo):
    assert preguntar(tenant, "no encontre el reishi en la pagina").intencion != "silvestres"


def test_valor_del_envio_no_se_confunde_con_precio(tenant):
    assert preguntar(tenant, "cuanto vale el envio a cali").intencion == "envios"


def test_recomendacion_cubre_varios_objetivos(tenant, catalogo):
    r = preguntar(tenant, "dame algo para las defensas y la digestion")
    assert "Reishi" in r.texto and "Cola de Pavo" in r.texto


@pytest.mark.parametrize("texto", ["hacen descuentos por volumen?", "trabajan con restaurantes", "venden al por mayor?"])
def test_compras_por_volumen_llevan_a_cotizar_por_whatsapp(tenant, texto):
    r = preguntar(tenant, texto)
    assert r.intencion == "mayorista"
    assert r.accion["tipo"] == "whatsapp" and r.accion["url"].startswith("https://wa.me/573001234567")


def test_descuentos_sin_volumen_siguen_siendo_ofertas(tenant, catalogo):
    assert preguntar(tenant, "hay descuentos?").intencion == "ofertas"
