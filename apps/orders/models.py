from django.db import models
from apps.tenants.models import TenantAwareModel
from apps.catalog.models import Producto, ProductoVariante


class Pedido(TenantAwareModel):
    class Estado(models.TextChoices):
        PENDIENTE_PAGO = "pendiente_pago", "Pendiente de pago (WhatsApp)"
        CONFIRMADO = "confirmado", "Confirmado"
        EN_PREPARACION = "en_preparacion", "En preparación"
        ENVIADO = "enviado", "Enviado"
        ENTREGADO = "entregado", "Entregado"
        CANCELADO = "cancelado", "Cancelado"

    class MetodoPago(models.TextChoices):
        WHATSAPP = "whatsapp", "Pago y confirmación por WhatsApp"

    usuario = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="pedidos")
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE_PAGO)
    metodo_pago = models.CharField(max_length=20, choices=MetodoPago.choices, default=MetodoPago.WHATSAPP)

    # Contacto de quien recibe (el asesor lo escribe por WhatsApp)
    nombre_contacto = models.CharField(max_length=150, blank=True)
    telefono = models.CharField(max_length=30, blank=True)
    email_contacto = models.EmailField(blank=True)
    notas = models.TextField(blank=True)
    acepto_terminos = models.BooleanField(default=False)

    # Envío (RF-27/28)
    direccion_envio = models.TextField()
    ciudad = models.CharField(max_length=100)
    costo_envio = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    descuento = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # RF-21/22/23
    cupon_codigo = models.CharField(max_length=40, blank=True)
    impuestos = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    moneda = models.CharField(max_length=3, default="COP")

    referencia_pago = models.CharField(max_length=100, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Pedido #{self.pk} - {self.get_estado_display()}"

    def recalcular_totales(self):
        self.subtotal = sum(i.subtotal for i in self.items.all())
        self.total = self.subtotal + self.impuestos + self.costo_envio


class PedidoItem(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="items")
    producto = models.ForeignKey(Producto, on_delete=models.SET_NULL, null=True)
    variante = models.ForeignKey(ProductoVariante, on_delete=models.SET_NULL, null=True, blank=True)
    variante_nombre = models.CharField(max_length=100, blank=True)
    nombre_producto = models.CharField(max_length=200)
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    cantidad = models.PositiveIntegerField()

    @property
    def subtotal(self):
        return self.precio_unitario * self.cantidad
