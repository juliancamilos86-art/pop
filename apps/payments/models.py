from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.orders.models import Pedido


class Pago(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "PENDING", "Pendiente"
        APROBADO = "APPROVED", "Aprobado"
        RECHAZADO = "DECLINED", "Rechazado"
        ERROR = "ERROR", "Error"
        EXPIRADO = "EXPIRED", "Expirado"
        CANCELADO = "CANCELED", "Cancelado"
        REVERSADO = "REVERSED", "Reversado"

    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="pagos")
    pasarela = models.CharField(max_length=20, default="nequi")
    referencia = models.CharField(max_length=100, db_index=True)
    transaccion_id = models.CharField(max_length=100, blank=True)
    message_id = models.CharField(max_length=40, blank=True)
    metodo = models.CharField(max_length=40, default="NEQUI_PUSH", blank=True)
    telefono = models.CharField(max_length=15, blank=True)
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    moneda = models.CharField(max_length=3, default="COP")
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE)
    detalle = models.CharField(max_length=255, blank=True)
    intentos = models.PositiveIntegerField(default=1)
    ultima_consulta = models.DateTimeField(null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Pago {self.referencia} - {self.estado}"

    @property
    def expira_en(self):
        return self.creado_en + timedelta(minutes=settings.NEQUI_PUSH_TTL_MIN)

    def expirado(self, ahora=None):
        return (ahora or timezone.now()) >= self.expira_en

    @property
    def telefono_enmascarado(self):
        return f"***{self.telefono[-4:]}" if self.telefono else ""