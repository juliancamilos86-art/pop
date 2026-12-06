from decimal import Decimal
from django.db import models
from django.utils import timezone
from apps.tenants.models import TenantAwareModel


class Cupon(TenantAwareModel):
    """RF-21/22/23: cupones de descuento por porcentaje o valor fijo."""
    class Tipo(models.TextChoices):
        PORCENTAJE = "porcentaje", "Porcentaje"
        FIJO = "fijo", "Valor fijo"

    codigo = models.CharField(max_length=40)
    tipo = models.CharField(max_length=15, choices=Tipo.choices, default=Tipo.PORCENTAJE)
    valor = models.DecimalField(max_digits=10, decimal_places=2, help_text="% (0-100) o valor fijo según el tipo")
    activo = models.BooleanField(default=True)
    fecha_inicio = models.DateTimeField(default=timezone.now)
    fecha_fin = models.DateTimeField(null=True, blank=True)
    usos_maximos = models.PositiveIntegerField(null=True, blank=True)
    usos_actuales = models.PositiveIntegerField(default=0)
    monto_minimo = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        unique_together = ("tenant", "codigo")

    def __str__(self):
        return self.codigo

    def es_valido(self, subtotal: Decimal) -> tuple[bool, str]:
        ahora = timezone.now()
        if not self.activo:
            return False, "Este cupón no está activo."
        if self.fecha_fin and ahora > self.fecha_fin:
            return False, "Este cupón ya expiró."
        if ahora < self.fecha_inicio:
            return False, "Este cupón aún no es válido."
        if self.usos_maximos and self.usos_actuales >= self.usos_maximos:
            return False, "Este cupón agotó sus usos disponibles."
        if subtotal < self.monto_minimo:
            return False, f"El pedido debe ser mínimo ${self.monto_minimo:.0f} para usar este cupón."
        return True, ""

    def calcular_descuento(self, subtotal: Decimal) -> Decimal:
        if self.tipo == self.Tipo.PORCENTAJE:
            return (subtotal * self.valor / Decimal(100)).quantize(Decimal("0.01"))
        return min(self.valor, subtotal)


class Promocion(TenantAwareModel):
    """RF-24: descuentos automáticos por categoría/producto, sin necesidad de código."""
    nombre = models.CharField(max_length=150)
    categoria = models.ForeignKey("catalog.Categoria", on_delete=models.CASCADE, null=True, blank=True, related_name="promociones")
    producto = models.ForeignKey("catalog.Producto", on_delete=models.CASCADE, null=True, blank=True, related_name="promociones")
    porcentaje_descuento = models.DecimalField(max_digits=5, decimal_places=2)
    fecha_inicio = models.DateTimeField(default=timezone.now)
    fecha_fin = models.DateTimeField(null=True, blank=True)
    activa = models.BooleanField(default=True)
    mostrar_cuenta_regresiva = models.BooleanField(
        default=True, help_text="Muestra una cuenta regresiva en la portada (requiere fecha de fin)."
    )

    class Meta:
        verbose_name = "Promoción"
        verbose_name_plural = "Promociones"
        ordering = ["-fecha_inicio"]

    def vigente(self):
        ahora = timezone.now()
        if not self.activa:
            return False
        if self.fecha_fin and ahora > self.fecha_fin:
            return False
        return ahora >= self.fecha_inicio

    def __str__(self):
        return self.nombre
