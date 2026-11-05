import os

from django.apps import apps
from django.conf import settings
from django.core.files import File
from django.core.files.storage import FileSystemStorage
from django.core.management.base import BaseCommand, CommandError
from django.db import models


class Command(BaseCommand):
    help = "Sube a Cloudinary las imagenes locales de MEDIA_ROOT y actualiza la base de datos."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Solo muestra lo que se subiria.")

    def handle(self, *args, **options):
        dry = options["dry_run"]
        if not dry and not getattr(settings, "CLOUDINARY_URL", ""):
            raise CommandError("CLOUDINARY_URL no esta configurada: no hay destino para subir las imagenes.")
        origen = FileSystemStorage(location=settings.MEDIA_ROOT)
        subidas = faltantes = 0
        for modelo in apps.get_models():
            for campo in modelo._meta.get_fields():
                if not isinstance(campo, models.ImageField):
                    continue
                filtro = {f"{campo.name}__isnull": False}
                for obj in modelo._base_manager.filter(**filtro).exclude(**{campo.name: ""}):
                    archivo = getattr(obj, campo.name)
                    nombre = archivo.name
                    if not origen.exists(nombre):
                        faltantes += 1
                        self.stdout.write(f"  sin archivo local: {modelo.__name__}#{obj.pk} {nombre}")
                        continue
                    if dry:
                        self.stdout.write(f"  se subiria: {modelo.__name__}#{obj.pk} {nombre}")
                        subidas += 1
                        continue
                    with origen.open(nombre) as f:
                        archivo.save(os.path.basename(nombre), File(f), save=False)
                    modelo._base_manager.filter(pk=obj.pk).update(**{campo.name: archivo.name})
                    subidas += 1
                    self.stdout.write(f"  subida: {modelo.__name__}#{obj.pk} -> {archivo.name}")
        self.stdout.write(self.style.SUCCESS(
            f"{'Por subir' if dry else 'Subidas'}: {subidas}. Sin archivo local: {faltantes}."
        ))