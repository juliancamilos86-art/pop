"""
Carga el contenido base de cada tienda: configuración de portada y páginas informativas
(políticas, envíos, cambios, cómo pagar). Es idempotente: nunca pisa lo que ya editaste en el admin.

    python manage.py seed_contenido            # todas las tiendas activas
    python manage.py seed_contenido --demo     # además crea una tienda y productos de ejemplo (solo desarrollo)

Los textos legales son una plantilla base conforme a la Ley 1480 de 2011 (Estatuto del Consumidor) y la
Ley 1581 de 2012 (Habeas Data). Deben ser revisados por quien asesore legalmente al negocio antes de publicar.
"""
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from apps.storefront.models import ConfiguracionTienda, PaginaInformativa
from apps.tenants.models import Tenant

PAGINAS = [
    ("Cómo pagar (WhatsApp)", "como-pagar", """En BIOMA el pedido y el pago se coordinan por WhatsApp, directamente con una persona del equipo.

1. Elige tus productos y agrégalos al carrito.
2. Inicia sesión o crea tu cuenta y completa tus datos de entrega.
3. Al confirmar, se abre WhatsApp con el resumen de tu pedido ya escrito. Solo debes enviarlo.
4. Un asesor confirma la disponibilidad, te indica el costo del envío y las opciones de pago, y deja tu pedido confirmado.

Tu pedido solo queda confirmado cuando el asesor lo aprueba en la conversación. Nunca te pediremos datos de tarjetas ni contraseñas por este sitio ni por el chat."""),
    ("Envíos y entregas", "envios-y-entregas", """Despachamos mediante transportadoras aliadas. El costo y el tiempo de entrega dependen de la ciudad de destino y del peso del pedido, y te los confirma un asesor por WhatsApp antes de que pagues.

Cuando tu pedido sea despachado recibirás el número de guía para seguirlo. Revisa que tu dirección y tu teléfono estén correctos: la transportadora los usará para contactarte.

Si al recibir el paquete notas daños en el empaque, hazlo constar con la transportadora y escríbenos de inmediato."""),
    ("Cambios y devoluciones", "cambios-y-devoluciones", """Si tu pedido llegó con algún problema (producto equivocado, defectuoso o en mal estado), escríbenos por WhatsApp dentro de los 5 días siguientes a la entrega con tu número de pedido y una foto. Lo resolvemos con un cambio o con la devolución del dinero, y el costo del envío de reposición lo asumimos nosotros.

Derecho de retracto: en compras a distancia puedes retractarte dentro de los 5 días hábiles siguientes a la entrega, conforme a la Ley 1480 de 2011, siempre que el producto esté sin abrir, con su empaque y sellos originales. Te reintegramos el dinero por el mismo medio de pago dentro de los 30 días calendario siguientes.

Por razones de salud e higiene no aplican cambios ni retracto en productos abiertos, ni en productos perecederos o frescos que ya fueron entregados en buen estado."""),
    ("Garantías", "garantias", """Todos los productos cuentan con la garantía legal de calidad e idoneidad del Estatuto del Consumidor (Ley 1480 de 2011).

Si un producto no cumple con lo ofrecido, escríbenos con tu número de pedido, fotos del producto y de la etiqueta o lote. Evaluaremos el caso y, si procede, lo cambiaremos o te reintegraremos el valor pagado.

La garantía no cubre daños por mal almacenamiento o mal uso, ni el consumo contrario a las indicaciones de la etiqueta."""),
    ("Política de privacidad y tratamiento de datos", "politica-de-privacidad", """Esta política describe cómo tratamos los datos personales que recopilamos en la tienda, en cumplimiento de la Ley 1581 de 2012 y del Decreto 1377 de 2013 (Habeas Data).

Datos que recopilamos: nombre, correo electrónico, teléfono, dirección de entrega e historial de pedidos. Los usamos únicamente para procesar y entregar tus compras, atender solicitudes de soporte, cambios y garantías, y, si te suscribes, enviarte novedades y ofertas.

Tus derechos: puedes conocer, actualizar, rectificar y solicitar la supresión de tus datos, y revocar tu autorización, escribiéndonos por los canales de contacto del sitio o desde tu perfil con la opción "Eliminar mi cuenta".

No vendemos tus datos. Solo los compartimos con quienes son necesarios para completar tu compra, como la transportadora."""),
    ("Términos y condiciones", "terminos-y-condiciones", """Al comprar en esta tienda aceptas estos términos. Los precios se expresan en pesos colombianos (COP) y pueden cambiar sin previo aviso; aplica el precio vigente al momento de confirmar tu pedido con el asesor.

La disponibilidad está sujeta a inventario. Si un producto no estuviera disponible después de tu pedido, te lo informaremos y podrás elegir un cambio o la devolución total del dinero.

Los pagos se acuerdan por WhatsApp con un asesor; este sitio no almacena datos de tarjetas. Nuestros productos son complementos naturales y alimentos: no son medicamentos ni sustituyen el consejo de un profesional de la salud. Para peticiones, quejas, reclamos o sugerencias (PQR) escríbenos por nuestros canales de contacto."""),
    ("Política de cookies", "politica-de-cookies", """Las cookies son pequeños archivos que el navegador guarda para que el sitio funcione y recuerde tus preferencias.

Cookies necesarias: mantienen tu sesión iniciada, guardan tu carrito, protegen los formularios (CSRF) y recuerdan tu ubicación de envío si así lo eliges. Sin ellas la tienda no puede funcionar.

Almacenamiento local: guardamos en tu navegador tu preferencia de modo claro u oscuro, tu elección de cookies y el estado del chat de ayuda.

Servicios de terceros: cargamos librerías de diseño desde proveedores externos. Hoy no usamos cookies de análisis ni de publicidad; si algún día las activamos, solo se cargarán con tu consentimiento.

Puedes cambiar tu elección con el enlace "Configuración de cookies" del pie de página y borrar o bloquear cookies desde tu navegador."""),
    ("Datos de contacto", "datos-de-contacto", """Estamos para ayudarte con tu pedido, cambios, garantías o cualquier duda.

El canal más rápido es WhatsApp; el enlace y nuestras redes están en el pie de página. También puedes usar el chat de ayuda con Micelio, que te atiende al instante y te conecta con una persona cuando lo necesites.

Para peticiones, quejas y reclamos (PQR), indícanos tu nombre, tu número de pedido y el detalle de tu solicitud."""),
]

DEMO = {
    "categorias": ["Hongos funcionales", "Cocina", "Cultivo en casa"],
    "productos": [
        ("Melena de León en polvo", "Hongos funcionales", 68000, 12, "Hericium erinaceus en polvo, cultivado con conciencia. Tradicionalmente usado para apoyar la memoria y la concentración.", True),
        ("Reishi extracto", "Hongos funcionales", 82000, 8, "Extracto de Reishi (Ganoderma lucidum), el hongo adaptógeno de la medicina tradicional asiática.", True),
        ("Cordyceps militaris", "Hongos funcionales", 74000, 6, "Cordyceps para acompañar tu energía y tu entrenamiento.", False),
        ("Shiitake fresco", "Cocina", 18000, 20, "Shiitake fresco de sabor umami profundo, ideal para saltear, sopas y risottos.", False),
        ("Hongo Ostra fresco", "Cocina", 15000, 25, "Hongo ostra suave y versátil, cultivado en Colombia.", False),
        ("Kit de cultivo Ostra", "Cultivo en casa", 59000, 10, "Todo para cosechar tus propios hongos ostra en casa en pocas semanas.", True),
    ],
}


class Command(BaseCommand):
    help = "Carga configuración y páginas informativas por defecto (idempotente). Con --demo crea datos de ejemplo."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Crea una tienda y productos de ejemplo (solo desarrollo).")

    def handle(self, *args, **options):
        if options["demo"]:
            self._demo()
        tenants = Tenant.objects.filter(activo=True)
        if not tenants:
            self.stdout.write(self.style.WARNING("No hay tiendas activas; crea una (bootstrap_bioma) y vuelve a ejecutar."))
            return
        for tenant in tenants:
            _, creada = ConfiguracionTienda.objects.get_or_create(tenant=tenant)
            nuevas = 0
            for orden, (titulo, slug, contenido) in enumerate(PAGINAS):
                _, nueva = PaginaInformativa.objects.get_or_create(
                    tenant=tenant, slug=slug, defaults={"titulo": titulo, "contenido": contenido, "orden": orden}
                )
                nuevas += nueva
            self.stdout.write(f"{tenant.nombre}: configuración {'creada' if creada else 'ya existía'}, {nuevas} página(s) nuevas.")
        self.stdout.write(self.style.SUCCESS("Listo."))

    def _demo(self):
        from apps.catalog.models import Categoria, Producto, ProductoVariante
        tenant, _ = Tenant.objects.get_or_create(
            dominio="localhost", defaults={"nombre": "BIOMA", "slug": "bioma", "whatsapp": "573001234567",
                                           "horario_atencion": "Lunes a sábado, 8:00 a. m. a 6:00 p. m.", "direccion": "Colombia"},
        )
        cats = {}
        for n in DEMO["categorias"]:
            cats[n], _ = Categoria.objects.get_or_create(tenant=tenant, slug=slugify(n), defaults={"nombre": n})
        for nombre, cat, precio, stock, desc, destacado in DEMO["productos"]:
            p, nuevo = Producto.objects.get_or_create(
                tenant=tenant, slug=slugify(nombre),
                defaults={"nombre": nombre, "categoria": cats[cat], "precio": precio, "stock": 0 if nombre.endswith("polvo") or "extracto" in nombre else stock,
                          "descripcion": desc, "destacado": destacado, "modo_uso": "Conservar en un lugar fresco y seco. Seguir la indicación de la etiqueta."},
            )
            if nuevo and (nombre.endswith("polvo") or "extracto" in nombre):
                for i, (valor, extra) in enumerate((("50 g", 0), ("100 g", 1.7))):
                    ProductoVariante.objects.create(producto=p, nombre="Presentación", valor=valor, stock=stock, precio=int(precio * (extra or 1)), orden=i)
        self.stdout.write(self.style.SUCCESS("Datos de demostración listos (tienda 'localhost')."))
