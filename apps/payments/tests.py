import json
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.orders.models import Pedido
from apps.tenants.models import Tenant

from . import nequi, services
from .models import Pago

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _limpiar_cache():
    cache.clear()


@pytest.fixture
def tenant():
    return Tenant.objects.create(nombre="Bioma", slug="bioma", dominio="testserver", activo=True)


@pytest.fixture
def usuario():
    return User.objects.create_user(username="cliente", password="clave-segura-123")


@pytest.fixture
def pedido(tenant, usuario):
    return Pedido.objects.create(
        tenant=tenant, usuario=usuario, direccion_envio="Calle 1 # 2-3", ciudad="Madrid",
        subtotal=Decimal("50000"), total=Decimal("50000"), moneda="COP",
    )


@pytest.fixture
def cliente(client, usuario):
    client.force_login(usuario)
    return client


def test_normalizar_telefono():
    assert nequi.normalizar_telefono("300 123 4567") == "3001234567"
    assert nequi.normalizar_telefono("+57 300 123 4567") == "3001234567"
    assert nequi.normalizar_telefono("2001234567") is None
    assert nequi.normalizar_telefono("30012345") is None
    assert nequi.normalizar_telefono("") is None


def test_mapear_estado_solo_aprueba_con_el_codigo_configurado():
    assert nequi.mapear_estado("35") == nequi.APROBADO
    assert nequi.mapear_estado("33") == nequi.PENDIENTE
    with override_settings(NEQUI_STATUS_RECHAZADO=["71"]):
        assert nequi.mapear_estado("71") == nequi.RECHAZADO


def test_monto_entero_redondea_pesos():
    assert services.monto_entero(Decimal("50000.40")) == 50000
    assert services.monto_entero(Decimal("50000.50")) == 50001


def test_mock_no_se_habilita_fuera_de_desarrollo():
    with override_settings(NEQUI_MODE="mock", DEBUG=False, TESTING=False):
        assert nequi.habilitado() is False
    with override_settings(NEQUI_MODE="disabled"):
        assert nequi.habilitado() is False


def test_cobro_aprobado_confirma_el_pedido(pedido):
    pago = services.crear_cobro(pedido, "3001234567")
    assert pago.estado == Pago.Estado.PENDIENTE
    assert pago.transaccion_id.startswith("MOCK-")
    pago = services.sincronizar_pago(pago, forzar=True)
    pedido.refresh_from_db()
    assert pago.estado == Pago.Estado.APROBADO
    assert pedido.estado == Pedido.Estado.CONFIRMADO


def test_sincronizar_es_idempotente(pedido):
    pago = services.crear_cobro(pedido, "3001234567")
    services.sincronizar_pago(pago, forzar=True)
    services.sincronizar_pago(pago, forzar=True)
    assert Pago.objects.filter(estado=Pago.Estado.APROBADO).count() == 1


def test_cobro_rechazado_no_confirma_el_pedido(pedido):
    pago = services.crear_cobro(pedido, "3001234560")
    pago = services.sincronizar_pago(pago, forzar=True)
    pedido.refresh_from_db()
    assert pago.estado == Pago.Estado.RECHAZADO
    assert pedido.estado == Pedido.Estado.PENDIENTE_PAGO


@override_settings(NEQUI_MOCK_DELAY=3600)
def test_cobro_pendiente_expira(pedido):
    pago = services.crear_cobro(pedido, "3001234567")
    Pago.objects.filter(pk=pago.pk).update(creado_en=timezone.now() - timedelta(minutes=46))
    pago = services.sincronizar_pago(pago, forzar=True)
    assert pago.estado == Pago.Estado.EXPIRADO


@override_settings(NEQUI_MOCK_DELAY=3600)
def test_nuevo_cobro_cancela_el_pendiente_anterior(pedido):
    primero = services.crear_cobro(pedido, "3001234567")
    segundo = services.crear_cobro(pedido, "3109876543")
    primero.refresh_from_db()
    assert primero.estado == Pago.Estado.CANCELADO
    assert segundo.estado == Pago.Estado.PENDIENTE


def test_pago_aprobado_tarde_no_resucita_un_pedido_cancelado(pedido):
    pago = services.crear_cobro(pedido, "3001234567")
    Pedido.objects.filter(pk=pedido.pk).update(estado=Pedido.Estado.CANCELADO)
    services.sincronizar_pago(pago, forzar=True)
    pedido.refresh_from_db()
    assert pedido.estado == Pedido.Estado.CANCELADO


def test_reverso_cancela_el_pedido(pedido):
    pago = services.crear_cobro(pedido, "3001234567")
    services.sincronizar_pago(pago, forzar=True)
    pago = services.reversar_pago(pago)
    pedido.refresh_from_db()
    assert pago.estado == Pago.Estado.REVERSADO
    assert pedido.estado == Pedido.Estado.CANCELADO


@override_settings(NEQUI_MOCK_DELAY=3600)
def test_vista_iniciar_crea_cobro_y_muestra_espera(cliente, pedido):
    url = reverse("payments:iniciar", args=[pedido.id])
    resp = cliente.post(url, {"telefono": "300 123 4567"})
    assert resp.status_code == 302
    pago = Pago.objects.get(pedido=pedido)
    assert pago.estado == Pago.Estado.PENDIENTE and pago.telefono == "3001234567"
    resp = cliente.get(url)
    assert resp.status_code == 200
    body = resp.content.decode()
    assert "***4567" in body and "3001234567" not in body


def test_vista_iniciar_rechaza_telefono_invalido(cliente, pedido):
    resp = cliente.post(reverse("payments:iniciar", args=[pedido.id]), {"telefono": "12345"})
    assert resp.status_code == 302
    assert Pago.objects.count() == 0


def test_vista_pedido_ajeno_da_404(client, pedido):
    otro = User.objects.create_user(username="otro", password="clave-segura-123")
    client.force_login(otro)
    assert client.get(reverse("payments:iniciar", args=[pedido.id])).status_code == 404
    assert client.get(reverse("payments:estado", args=[pedido.id])).status_code == 404


@override_settings(NEQUI_MODE="disabled")
def test_vista_con_pasarela_apagada_no_cobra(cliente, pedido):
    resp = cliente.post(reverse("payments:iniciar", args=[pedido.id]), {"telefono": "3001234567"})
    assert resp.status_code == 200
    assert Pago.objects.count() == 0


def test_vista_estado_devuelve_json_y_confirma(cliente, pedido):
    services.crear_cobro(pedido, "3001234567")
    resp = cliente.get(reverse("payments:estado", args=[pedido.id]))
    assert resp.json()["estado"] == "APPROVED"
    pedido.refresh_from_db()
    assert pedido.estado == Pedido.Estado.CONFIRMADO


@override_settings(NEQUI_MOCK_DELAY=3600)
def test_vista_cancelar(cliente, pedido):
    pago = services.crear_cobro(pedido, "3001234567")
    resp = cliente.post(reverse("payments:cancelar", args=[pedido.id]))
    assert resp.status_code == 302
    pago.refresh_from_db()
    assert pago.estado == Pago.Estado.CANCELADO
    assert cliente.get(reverse("payments:cancelar", args=[pedido.id])).status_code == 405


def test_webhook_rechaza_token_invalido(client, tenant):
    url = reverse("payments:webhook_nequi", args=["token-incorrecto"])
    assert client.post(url, "{}", content_type="application/json").status_code == 404


@override_settings(NEQUI_WEBHOOK_TOKEN="")
def test_webhook_deshabilitado_sin_token(client, tenant):
    url = reverse("payments:webhook_nequi", args=["cualquiera"])
    assert client.post(url, "{}", content_type="application/json").status_code == 404


def test_webhook_solo_acepta_post(client, tenant):
    assert client.get(reverse("payments:webhook_nequi", args=["token-de-prueba"])).status_code == 405


def test_webhook_json_invalido(client, tenant):
    url = reverse("payments:webhook_nequi", args=["token-de-prueba"])
    assert client.post(url, "no-es-json", content_type="application/json").status_code == 400
    assert client.post(url, "[1, 2]", content_type="application/json").status_code == 400


def test_webhook_verifica_con_el_servidor_antes_de_confirmar(client, pedido):
    pago = services.crear_cobro(pedido, "3001234567")
    url = reverse("payments:webhook_nequi", args=["token-de-prueba"])
    cuerpo = {"phoneNumber": "3001234567", "value": "50000", "paymentStatus": "DENIED"}
    assert client.post(url, json.dumps(cuerpo), content_type="application/json").status_code == 200
    pago.refresh_from_db()
    assert pago.estado == Pago.Estado.APROBADO


@override_settings(NEQUI_MOCK_DELAY=3600)
def test_webhook_no_confirma_un_pago_que_nequi_no_aprobo(client, pedido):
    pago = services.crear_cobro(pedido, "3001234567")
    url = reverse("payments:webhook_nequi", args=["token-de-prueba"])
    cuerpo = {"phoneNumber": "3001234567", "value": "50000", "paymentStatus": "SUCCESS"}
    client.post(url, json.dumps(cuerpo), content_type="application/json")
    pago.refresh_from_db()
    pedido.refresh_from_db()
    assert pago.estado == Pago.Estado.PENDIENTE
    assert pedido.estado == Pedido.Estado.PENDIENTE_PAGO


def _respuesta(cuerpo, status=200):
    r = mock.Mock()
    r.status_code = status
    r.json.return_value = cuerpo
    return r


def _ok(rs_nombre, rs):
    return {"ResponseMessage": {
        "ResponseHeader": {"Status": {"StatusCode": "0", "StatusDesc": "SUCCESS"}},
        "ResponseBody": {"any": {rs_nombre: rs}},
    }}


SANDBOX = dict(
    NEQUI_MODE="sandbox", NEQUI_CLIENT_ID="123456", NEQUI_CLIENT_SECRET="secreto-de-prueba",
    NEQUI_API_KEY="llave-de-prueba", NEQUI_CODE="NIT_1",
    NEQUI_AUTH_URI="https://oauth.sandbox.nequi.com/token",
    NEQUI_API_BASE_PATH="https://api.sandbox.nequi.com/payments/v2",
)


@override_settings(**SANDBOX)
def test_sandbox_envia_push_con_el_formato_de_nequi():
    respuestas = [
        _respuesta({"access_token": "tok-123", "expires_in": 3599}),
        _respuesta(_ok("unregisteredPaymentRS", {"transactionId": "350-3001234567-1234-5678"})),
    ]
    with mock.patch("apps.payments.nequi.requests.post", side_effect=respuestas) as post:
        resultado = nequi.enviar_push("3001234567", 50000, "BIOMA-1-abc", "Pedido 1", message_id="1234567890")
    assert resultado == {"transaction_id": "350-3001234567-1234-5678", "message_id": "1234567890"}
    envio = post.call_args_list[1]
    assert envio.args[0] == "https://api.sandbox.nequi.com/payments/v2/-services-paymentservice-unregisteredpayment"
    assert envio.kwargs["headers"]["Authorization"] == "Bearer tok-123"
    rq = envio.kwargs["json"]["RequestMessage"]["RequestBody"]["any"]["unregisteredPaymentRQ"]
    assert rq == {"phoneNumber": "3001234567", "code": "NIT_1", "value": "50000",
                  "reference1": "BIOMA-1-abc", "reference2": "Pedido 1", "reference3": ""}


@override_settings(**SANDBOX)
def test_sandbox_reutiliza_el_token():
    respuestas = [
        _respuesta({"access_token": "tok-123", "expires_in": 3599}),
        _respuesta(_ok("getStatusPaymentRS", {"status": "35"})),
        _respuesta(_ok("getStatusPaymentRS", {"status": "33"})),
    ]
    with mock.patch("apps.payments.nequi.requests.post", side_effect=respuestas) as post:
        assert nequi.consultar_estado("350-1") == nequi.APROBADO
        assert nequi.consultar_estado("350-1") == nequi.PENDIENTE
    assert post.call_count == 3


@override_settings(**SANDBOX)
def test_sandbox_reverso_usa_el_message_id_original():
    respuestas = [_respuesta({"access_token": "tok-123", "expires_in": 3599}), _respuesta(_ok("reversionRS", {}))]
    with mock.patch("apps.payments.nequi.requests.post", side_effect=respuestas) as post:
        nequi.reversar("3001234567", 50000, "1234567890")
    rq = post.call_args_list[1].kwargs["json"]["RequestMessage"]["RequestBody"]["any"]["reversionRQ"]
    assert rq["messageId"] == "1234567890"


@override_settings(**SANDBOX)
def test_sandbox_error_de_nequi_se_propaga_como_nequierror():
    error = {"ResponseMessage": {"ResponseHeader": {"Status": {"StatusCode": "20-07A", "StatusDesc": "Falla"}}}}
    respuestas = [_respuesta({"access_token": "t", "expires_in": 3599}), _respuesta(error)]
    with mock.patch("apps.payments.nequi.requests.post", side_effect=respuestas):
        with pytest.raises(nequi.NequiError):
            nequi.enviar_push("3001234567", 1000, "ref")


@override_settings(**{**SANDBOX, "NEQUI_CLIENT_SECRET": ""})
def test_sandbox_sin_credenciales_falla_con_mensaje_claro():
    with pytest.raises(nequi.NequiError) as exc:
        nequi.enviar_push("3001234567", 1000, "ref")
    assert "NEQUI_CLIENT_SECRET" in str(exc.value)


@override_settings(**{**SANDBOX, "NEQUI_MODE": "production"})
def test_produccion_no_acepta_urls_de_sandbox():
    with pytest.raises(nequi.NequiError):
        nequi.enviar_push("3001234567", 1000, "ref")