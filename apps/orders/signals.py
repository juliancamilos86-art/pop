"""RF-37: notifica al cliente por correo cuando cambia el estado de su pedido."""
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.core.mail import send_mail
from .models import Pedido


@receiver(pre_save, sender=Pedido)
def notificar_cambio_estado(sender, instance: Pedido, **kwargs):
    if not instance.pk:
        return  # pedido nuevo, no hay "cambio" que notificar
    anterior = Pedido.objects.filter(pk=instance.pk).values_list("estado", flat=True).first()
    if anterior and anterior != instance.estado and instance.usuario and instance.usuario.email:
        send_mail(
            subject=f"Tu pedido #{instance.pk} cambió de estado",
            message=(
                f"Hola {instance.usuario.first_name or instance.usuario.username},\n\n"
                f"Tu pedido #{instance.pk} ahora está: {instance.get_estado_display()}.\n\n"
                f"Gracias por comprar en BIOMA."
            ),
            from_email=None,
            recipient_list=[instance.usuario.email],
            fail_silently=True,
        )
