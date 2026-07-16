from django.db import models
from apps.orders.models import Pedido


class Pago(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "PENDING", "Pendiente"
        APROBADO = "APPROVED", "Aprobado"
        RECHAZADO = "DECLINED", "Rechazado"
        ERROR = "ERROR", "Error"

    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="pagos")
    pasarela = models.CharField(max_length=20, default="wompi")
    referencia = models.CharField(max_length=100)          # referencia interna BIOMA
    transaccion_id = models.CharField(max_length=100, blank=True)  # id de Wompi
    metodo = models.CharField(max_length=40, blank=True)   # CARD, PSE, NEQUI, ...
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    moneda = models.CharField(max_length=3, default="COP")
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE)
    intentos = models.PositiveIntegerField(default=1)  # RF-33: reintentos
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Pago {self.referencia} - {self.estado}"
