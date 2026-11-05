from django.core.management.base import BaseCommand

from apps.payments import services
from apps.payments.models import Pago


class Command(BaseCommand):
    help = "Consulta en Nequi el estado de los cobros pendientes y actualiza pagos y pedidos."

    def handle(self, *args, **options):
        pendientes = Pago.objects.filter(pasarela="nequi", estado=Pago.Estado.PENDIENTE)
        total = aprobados = cerrados = 0
        for pago in pendientes:
            total += 1
            resultado = services.sincronizar_pago(pago, forzar=True)
            if resultado.estado == Pago.Estado.APROBADO:
                aprobados += 1
            elif resultado.estado != Pago.Estado.PENDIENTE:
                cerrados += 1
        self.stdout.write(self.style.SUCCESS(
            f"Pagos revisados: {total}. Aprobados: {aprobados}. Cerrados sin pago: {cerrados}."
        ))