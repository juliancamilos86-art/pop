"""
Comando idempotente para dejar la app usable en un plan Free de Render,
donde no hay acceso a Shell. Crea (o actualiza) el Tenant principal y un
superusuario a partir de variables de entorno. Seguro de correr en cada
build: si ya existen, solo los actualiza sin fallar.
"""
from decouple import config
from django.core.management.base import BaseCommand
from apps.tenants.models import Tenant


class Command(BaseCommand):
    help = "Crea el Tenant principal y el superusuario si no existen (usa variables de entorno)."

    def handle(self, *args, **options):
        dominio = config("BIOMA_TENANT_DOMINIO", default="")
        if dominio:
            nombre = config("BIOMA_TENANT_NOMBRE", default="BIOMA")
            tenant, creado = Tenant.objects.update_or_create(
                dominio=dominio,
                defaults={
                    "nombre": nombre,
                    "slug": nombre.lower().replace(" ", "-"),
                    "activo": True,
                },
            )
            accion = "creado" if creado else "ya existía (actualizado)"
            self.stdout.write(self.style.SUCCESS(f"Tenant '{tenant.nombre}' ({dominio}) {accion}."))
        else:
            self.stdout.write(self.style.WARNING(
                "BIOMA_TENANT_DOMINIO no está configurada: no se creó ningún Tenant."
            ))

        username = config("DJANGO_SUPERUSER_USERNAME", default="")
        email = config("DJANGO_SUPERUSER_EMAIL", default="")
        password = config("DJANGO_SUPERUSER_PASSWORD", default="")
        if username and password:
            from apps.accounts.models import User
            user, creado = User.objects.get_or_create(
                username=username, defaults={"email": email, "is_staff": True, "is_superuser": True}
            )
            if creado:
                user.set_password(password)
                user.is_staff = True
                user.is_superuser = True
                user.save()
                self.stdout.write(self.style.SUCCESS(f"Superusuario '{username}' creado."))
            else:
                self.stdout.write(self.style.WARNING(f"Superusuario '{username}' ya existía, no se modificó."))
        else:
            self.stdout.write(self.style.WARNING(
                "DJANGO_SUPERUSER_USERNAME/PASSWORD no configuradas: no se creó superusuario."
            ))
