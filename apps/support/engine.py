"""
Motor de conversación de Micelio.

Reglas + catálogo real: puntúa intenciones por frases y palabras (tolerando tildes, plurales y
errores de tipeo), reconoce productos y hongos mencionados, recuerda de qué se estaba hablando y
responde con datos vivos de la tienda (precio con promoción, stock, estado del pedido). Nunca
inventa precios ni dosis. Si no entiende, ofrece alternativas y, si hay clave, consulta un modelo
de lenguaje (llm.py) con reglas estrictas.
"""
import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from django.core.cache import cache
from django.utils import timezone
from django.urls import reverse

from apps.catalog.models import Categoria, Producto
from apps.catalog import services as catalogo
from apps.storefront import contacto
from apps.storefront.templatetags.tienda import cop, optimizada

from . import knowledge as K

STOPWORDS = set(
    "a al algo algun alguna alguno asi aun con como cual cuales cuando cuanto cuanta de del el ella ellos en es esa ese eso esta este "
    "esto la las le les lo los me mi mis mas muy no nos o para pero por que quiero quisiera se si sin sobre su sus te tengo tiene tienen tu "
    "tus un una uno unos unas y ya yo hay puedo puede pueden favor porfa quiere necesito saber informacion info dime decir dar".split()
)

GENERICAS = {
    "hongo", "producto", "kit", "natural", "organico", "bioma", "polvo", "extracto", "capsula", "infusion",
    "fresco", "seco", "deshidratado", "premium", "gramo", "gramos", "frasco", "bolsa",
}

CONFIANZA_MINIMA = 2


def normalizar(texto):
    """Minúsculas, sin tildes ni signos: 'Envíos?' -> 'envios'."""
    texto = unicodedata.normalize("NFD", str(texto or "").lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9#]+", " ", texto)).strip()


def _singular(token):
    return token[:-1] if len(token) > 4 and token.endswith("s") else token


_CONFUNDIBLES = {
    frozenset({"cuando", "cuanto"}), frozenset({"pedido", "pedir"}), frozenset({"precio", "preciso"}),
}
# Familias de palabras que se parecen pero significan otra cosa: "entrenar" no es "entregar".
_PREFIJOS_CONFUNDIBLES = (("entren", "entreg"),)


def _parecido(a, b):
    """Igualdad tolerante a errores de tipeo (misma letra inicial y 80 % de parecido), solo en palabras de 5+ letras."""
    if a == b:
        return True
    if min(len(a), len(b)) < 5 or a[0] != b[0] or frozenset({a, b}) in _CONFUNDIBLES:
        return False
    for x, y in _PREFIJOS_CONFUNDIBLES:
        if (a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)):
            return False
    return SequenceMatcher(None, a, b).ratio() >= 0.8


@dataclass
class Respuesta:
    texto: str
    tarjetas: list = field(default_factory=list)
    sugerencias: list = field(default_factory=list)
    accion: dict | None = None
    intencion: str = ""
    confianza: float = 0.0

    def a_dict(self):
        return {"texto": self.texto, "tarjetas": self.tarjetas, "sugerencias": self.sugerencias, "accion": self.accion}


# --------------------------------------------------------------------------------------
# Intenciones: (nombre, frases (peso 3), palabras (peso 2))
# --------------------------------------------------------------------------------------
INTENCIONES = [
    ("humano", ["hablar con un asesor", "hablar con una persona", "hablar con alguien", "persona real", "atencion al cliente",
                "agente humano", "quiero un asesor", "pasame con un asesor", "hablar con un humano", "con un asesor"],
     ["asesor", "humano", "agente", "operador", "representante"]),
    ("psicoactivos", ["hongos magicos", "hongo magico", "setas magicas", "psilocybe", "psilocibina", "cubensis"],
     ["psicodelico", "alucinogeno", "alucinogenos", "psicoactivo", "psilocibina", "trip", "viaje", "lsd", "magico", "magicos"]),
    ("amanita", ["amanita muscaria", "hongo rojo", "matamoscas"], ["amanita", "muscaria"]),
    ("silvestres", ["hongos silvestres", "hongos venenosos", "es venenoso", "es toxico", "oronja verde", "ante la duda",
                    "en el campo", "en el bosque", "en el monte", "en el potrero", "en el pasto", "en el jardin", "en mi jardin",
                    "en el patio", "encontre unos hongos", "encontre un hongo", "encontre hongos", "recogi unos hongos",
                    "salieron unos hongos", "salio un hongo", "crecieron unos hongos", "crecio un hongo"],
     ["venenoso", "venenosos", "toxico", "toxicos", "intoxicacion", "envenenamiento", "phalloides", "silvestre", "silvestres", "peligroso",
      "recolectar", "recolecte"]),
    ("salud", ["que dosis", "cuanta dosis", "cuanto debo tomar", "cuanto tomar", "cuantos gramos", "puedo tomar", "puedo consumir",
               "estoy embarazada", "estoy en lactancia", "tomo medicamentos", "tengo diabetes", "tengo cancer", "presion alta", "me cura", "sirve para curar"],
     ["dosis", "dosificacion", "embarazo", "embarazada", "lactancia", "medicamento", "medicamentos", "enfermedad", "cancer", "diabetes",
      "hipertension", "contraindicaciones", "contraindicacion", "efectos secundarios", "alergia", "alergico", "tratamiento", "curar"]),
    ("pedido", ["mi pedido", "estado de mi pedido", "estado del pedido", "donde esta mi pedido", "seguimiento de mi pedido", "mis pedidos",
                "numero de guia", "ya envian mi pedido", "cuando llega mi pedido"],
     ["pedido", "pedidos", "orden", "guia", "rastreo", "seguimiento", "rastrear"]),
    ("pagos", ["como pago", "como pagar", "medios de pago", "metodos de pago", "formas de pago", "puedo pagar", "se paga", "pago por whatsapp",
               "pagan contra entrega", "contra entrega", "pago contra entrega"],
     ["pago", "pagos", "pagar", "nequi", "tarjeta", "pse", "transferencia", "daviplata", "efectivo", "bancolombia"]),
    ("envios", ["cuanto demora", "cuanto tarda", "cuanto se demora", "tiempo de entrega", "costo de envio", "valor del envio",
                "envian a", "hacen envios", "envios a todo el pais"],
     ["envio", "envios", "enviar", "entrega", "entregan", "domicilio", "despacho", "despachan", "llega", "transportadora", "flete", "demora", "tarda"]),
    ("devoluciones", ["cambios y devoluciones", "quiero devolver", "politica de devolucion", "derecho de retracto", "producto defectuoso", "llego danado"],
     ["devolucion", "devoluciones", "devolver", "cambio", "cambios", "garantia", "reembolso", "retracto", "reclamo", "queja", "danado"]),
    ("ofertas", ["en oferta", "tienen ofertas", "hay descuentos", "codigo de descuento", "algun descuento", "producto barato"],
     ["oferta", "ofertas", "descuento", "descuentos", "promocion", "promociones", "rebaja", "rebajas", "cupon", "cupones", "barato", "baratos", "promo"]),
    ("precio", ["cuanto cuesta", "cuanto vale", "que precio", "cual es el precio", "precio de", "cuanto es", "a como", "cuanto sale"],
     ["precio", "precios", "cuesta", "cuestan", "valor", "costo", "cuanto"]),
    ("stock", ["hay disponible", "tienen disponible", "queda en stock", "esta disponible", "hay existencias", "hay stock"],
     ["disponible", "disponibles", "disponibilidad", "stock", "agotado", "agotados", "existencia", "existencias", "inventario", "quedan"]),
    ("recomendar", ["que me recomiendas", "que hongo me conviene", "cual me recomiendas", "que hongo es mejor", "para que sirve", "para que sirven",
                    "que hongo tomar", "cual es mejor", "no se que comprar", "ayudame a elegir", "que me sirve para"],
     ["recomienda", "recomiendas", "recomendacion", "recomendar", "sugieres", "sugerencia", "conviene", "elegir", "propiedades", "beneficios", "sirve"]),
    ("catalogo", ["que productos tienen", "que venden", "que ofrecen", "ver productos", "ver catalogo", "que hay", "que tienen", "lista de productos",
                  "que tienen a la venta"],
     ["producto", "productos", "catalogo", "variedades", "variedad", "venden", "tienen", "tienda", "comprar", "lista", "inventario"]),
    ("cultivo", ["cultivar hongos", "como cultivar", "cultivo en casa", "kit de cultivo", "sembrar hongos", "como se siembra"],
     ["cultivar", "cultivo", "sustrato", "esporas", "micelio", "sembrar", "siembra", "inocular", "inoculacion", "fructificar"]),
    ("conservacion", ["como se guardan", "como guardar", "como conservar", "como almacenar", "cuanto dura", "fecha de vencimiento", "se puede congelar"],
     ["conservar", "conservacion", "guardar", "almacenar", "nevera", "refrigerar", "congelar", "vence", "vencimiento", "caduca"]),
    ("cuenta", ["crear cuenta", "crear una cuenta", "olvide mi contrasena", "no puedo entrar", "iniciar sesion", "registrarme", "eliminar mi cuenta"],
     ["cuenta", "registro", "registrarme", "contrasena", "clave", "login", "sesion", "perfil", "usuario"]),
    ("contacto", ["donde estan", "donde quedan", "cual es su direccion", "numero de telefono", "horario de atencion", "a que hora", "como los contacto",
                  "redes sociales", "su whatsapp", "su instagram"],
     ["contacto", "contactar", "telefono", "celular", "whatsapp", "direccion", "ubicacion", "horario", "horarios", "instagram", "facebook", "tiktok", "correo", "email"]),
    ("mayorista", ["por mayor", "al por mayor", "al mayor", "compra por volumen", "por volumen", "precio mayorista", "para mi negocio",
                   "para mi restaurante", "para mi tienda", "trabajan con restaurantes", "para revender", "para un evento", "pedido grande",
                   "cantidades grandes"],
     ["mayorista", "mayoristas", "volumen", "reventa", "revender", "distribuidor", "distribuidores", "distribuir", "cotizar", "cotizacion",
      "restaurante", "restaurantes", "catering"]),
    ("como_comprar", ["como compro", "como comprar", "como hago un pedido", "como hacer un pedido", "como pido", "quiero comprar", "como se compra"],
     ["comprar", "compro", "pedir", "ordenar"]),
    ("capacidades", ["que puedes hacer", "en que me ayudas", "como funcionas", "que sabes hacer", "quien eres", "que eres"],
     ["ayuda", "ayudar", "ayudame", "funciones"]),
    ("gracias", ["muchas gracias", "te agradezco", "eso es todo", "nada mas", "hasta luego", "buen dia para ti"],
     ["gracias", "chao", "adios", "listo", "perfecto", "genial", "excelente", "chevere", "vale", "ok", "okay", "bye"]),
    ("saludo", ["buenos dias", "buenas tardes", "buenas noches", "buen dia", "que tal", "como estas", "como vas"],
     ["hola", "buenas", "hey", "saludos", "ola", "hi", "hello", "holi"]),
]
_NOMBRES_INTENCION = [n for n, *_ in INTENCIONES]
# En empate gana la intención que aparece primero en la lista (más específica / más sensible).


def _puntuar(frases, palabras, texto_pad, tokens):
    puntos = 0
    for frase in frases:
        if f" {frase} " in texto_pad:
            puntos += 3
    vistos = set()
    for palabra in palabras:
        pal = _singular(palabra)
        if pal in vistos:
            continue
        if any(_parecido(t, pal) for t in tokens):
            puntos += 2
            vistos.add(pal)
    return puntos


class Micelio:
    """Una instancia por mensaje. `ctx` es el dict de contexto de la sesión (se actualiza in situ)."""

    def __init__(self, tenant, usuario=None, ctx=None):
        self.tenant = tenant
        self.usuario = usuario if getattr(usuario, "is_authenticated", False) else None
        self.ctx = ctx if ctx is not None else {}

    # ------------------------------------------------------------------ datos de la tienda
    @property
    def nombre_tienda(self):
        return getattr(self.tenant, "nombre", "BIOMA")

    def _whatsapp(self, mensaje=""):
        return contacto.url_whatsapp(contacto.whatsapp_de(self.tenant), mensaje or f"Hola {self.nombre_tienda}, necesito ayuda con un pedido.")

    def _productos_activos(self):
        return (
            Producto.objects.filter(tenant=self.tenant, activo=True)
            .select_related("categoria", "tenant").prefetch_related("imagenes", "variantes")
        )

    def _indice_productos(self):
        clave = f"micelio:indice:{getattr(self.tenant, 'id', 0)}"
        indice = cache.get(clave)
        if indice is None:
            indice = []
            for pid, nombre, marca in self._productos_activos().values_list("id", "nombre", "marca"):
                tokens = {_singular(t) for t in normalizar(f"{nombre} {marca}").split() if t not in STOPWORDS and len(t) > 2}
                indice.append((pid, normalizar(nombre), tokens))
            cache.set(clave, indice, 60)
        return indice

    # ------------------------------------------------------------------ entidades
    def _producto_mencionado(self, texto_norm, tokens):
        """Producto del catálogo nombrado en el mensaje (nombre completo o palabras distintivas)."""
        if not self.tenant:
            return None
        utiles = {_singular(t) for t in tokens if t not in STOPWORDS and len(t) > 2}
        mejor, mejor_puntos = None, 0.0
        for pid, nombre_norm, tokens_prod in self._indice_productos():
            if nombre_norm and f" {nombre_norm} " in f" {texto_norm} ":
                puntos = 10 + len(nombre_norm) / 10
            else:
                # Palabras como "hongo" o "polvo" aparecen en muchos productos: no identifican a ninguno.
                distintivos = (tokens_prod - GENERICAS) or tokens_prod
                comunes = sum(1 for t in (utiles - GENERICAS) if any(_parecido(t, d) for d in distintivos))
                if not comunes:
                    continue
                puntos = comunes / len(distintivos) + comunes * 0.5
            if puntos > mejor_puntos:
                mejor, mejor_puntos = pid, puntos
        if mejor is None or mejor_puntos < 0.9:
            return None
        producto = self._productos_activos().filter(pk=mejor).first()
        return catalogo.attach_promociones([producto], self.tenant)[0] if producto else None

    def _hongo_mencionado(self, texto_pad, tokens):
        for clave, h in K.HONGOS.items():
            for alias in h["alias"]:
                if f" {normalizar(alias)} " in texto_pad:
                    return clave
        for clave, h in K.HONGOS.items():
            for alias in h["alias"]:
                a = normalizar(alias)
                if " " not in a and len(a) >= 6 and any(_parecido(t, a) for t in tokens):
                    return clave
        return None

    def _metas(self, tokens):
        encontradas = []
        for t in tokens:
            s = _singular(t)
            for meta in K.METAS:
                if _parecido(s, meta) and meta not in encontradas:
                    encontradas.append(meta)
            for raiz, meta in K.RAICES_METAS.items():
                if s.startswith(raiz) and meta not in encontradas:
                    encontradas.append(meta)
        return encontradas

    # ------------------------------------------------------------------ presentación
    def tarjeta(self, p):
        if not hasattr(p, "_mejor_promo"):
            catalogo.attach_promociones([p], self.tenant)
        img = p.imagen_principal
        return {
            "id": p.id,
            "nombre": p.nombre,
            "url": p.get_absolute_url(),
            "imagen": optimizada(img.imagen, 240) if img else "",
            "precio": cop(p.precio_actual),
            "precio_antes": cop(p.precio) if p.tiene_descuento else "",
            "descuento": p.porcentaje_descuento,
            "agotado": not p.disponible,
        }

    def _linea_producto(self, p):
        precio = cop(p.precio_actual)
        if p.tiene_descuento:
            precio += f" (antes {cop(p.precio)}, -{p.porcentaje_descuento}%)"
        return f"{p.nombre}: {precio}" + ("" if p.disponible else " · agotado")

    def _actualizar_contexto(self, producto=None, hongo=None, intencion=None):
        if producto is not None:
            self.ctx["producto_id"] = producto.id
        if hongo:
            self.ctx["hongo"] = hongo
        if intencion:
            self.ctx["intencion"] = intencion

    def _producto_contexto(self):
        pid = self.ctx.get("producto_id")
        if pid and self.tenant:
            p = self._productos_activos().filter(pk=pid).first()
            return catalogo.attach_promociones([p], self.tenant)[0] if p else None
        return None

    def _productos_de_hongo(self, clave, limite=3):
        """Productos del catálogo cuyo nombre o descripción mencionan el hongo."""
        if not self.tenant:
            return []
        from django.db.models import Q
        filtro = Q()
        for alias in K.HONGOS[clave]["alias"][:4]:
            filtro |= Q(nombre__icontains=alias) | Q(descripcion__icontains=alias)
        productos = list(self._productos_activos().filter(filtro)[:limite])
        return catalogo.attach_promociones(productos, self.tenant)

    # ------------------------------------------------------------------ preguntas frecuentes del admin
    def _faq(self, texto_pad, tokens):
        if not self.tenant:
            return None
        from .models import PreguntaFrecuente
        mejor, mejor_puntos = None, 0
        for faq in PreguntaFrecuente.objects.filter(tenant=self.tenant, activa=True):
            claves = [normalizar(c) for c in faq.pregunta_clave.split(",") if c.strip()]
            puntos = sum(3 if " " in c and f" {c} " in texto_pad else 2 for c in claves if c and (f" {c} " in texto_pad or any(_parecido(_singular(t), _singular(c)) for t in tokens if " " not in c)))
            if puntos > mejor_puntos:
                mejor, mejor_puntos = faq, puntos
        return mejor if mejor_puntos >= 2 else None

    # ------------------------------------------------------------------ API principal
    def responder(self, mensaje):
        texto_norm = normalizar(mensaje)
        texto_pad = f" {texto_norm} "
        tokens = [_singular(t) for t in texto_norm.split()]
        if not tokens:
            return self._inicio()

        producto = self._producto_mencionado(texto_norm, tokens)
        hongo = self._hongo_mencionado(texto_pad, tokens)
        puntos = {n: _puntuar(f, w, texto_pad, tokens) for n, f, w in INTENCIONES}
        mejor = max(_NOMBRES_INTENCION, key=lambda n: (puntos[n], -_NOMBRES_INTENCION.index(n)))
        puntaje = puntos[mejor]

        # Saludos y cortesías solo cuando el mensaje es corto (si no, mandan las otras intenciones).
        if mejor in ("saludo", "gracias") and len(tokens) > 5:
            puntos[mejor] = 0
            mejor = max(_NOMBRES_INTENCION, key=lambda n: (puntos[n], -_NOMBRES_INTENCION.index(n)))
            puntaje = puntos[mejor]

        # "¿Cuánto vale el envío?" pregunta por el envío, no por el precio de un producto.
        if mejor == "precio" and not producto and not hongo and puntos["envios"] >= CONFIANZA_MINIMA:
            mejor, puntaje = "envios", puntos["envios"]

        # Seguridad primero: estos temas nunca se mezclan con venta ni cultivo.
        for sensible in ("psicoactivos", "amanita", "silvestres", "salud"):
            if puntos[sensible] >= CONFIANZA_MINIMA:
                return self._tema(sensible, producto, hongo)

        # Un producto o hongo nombrado sin otra intención clara: mostrar su ficha.
        if puntaje < CONFIANZA_MINIMA or mejor in ("saludo", "gracias", "catalogo", "capacidades") and (producto or hongo) and puntaje <= 3:
            if producto:
                return self._ficha_producto(producto)
            if hongo:
                return self._info_hongo(hongo)
            faq = self._faq(texto_pad, tokens)
            if faq:
                return Respuesta(faq.respuesta, intencion="faq", confianza=1, sugerencias=["Ver productos", "Hablar con un asesor"])
            metas = self._metas(tokens)
            if metas:
                return self._recomendar(metas, tokens)

        if puntaje >= CONFIANZA_MINIMA:
            faq = self._faq(texto_pad, tokens)
            # Lo que el negocio escribió en el admin tiene prioridad sobre las respuestas genéricas.
            if faq and mejor not in ("pedido", "precio", "stock", "ofertas", "humano"):
                return Respuesta(faq.respuesta, intencion="faq", confianza=1, sugerencias=["Ver productos", "Hablar con un asesor"])
            # "¿Qué hongo me ayuda a concentrarme?" o "tienen algo para dormir?": el objetivo manda sobre la intención genérica.
            metas = self._metas(tokens)
            if metas and not producto and not hongo and (
                mejor in ("capacidades", "saludo", "gracias")
                or (mejor in ("catalogo", "stock") and any(m not in K.METAS_COCINA for m in metas))
            ):
                return self._recomendar(metas, tokens)
            return self._tema(mejor, producto, hongo, tokens)

        faq = self._faq(texto_pad, tokens)
        if faq:
            return Respuesta(faq.respuesta, intencion="faq", confianza=1)
        return self._no_entendi()

    # ------------------------------------------------------------------ manejadores
    def _inicio(self):
        return Respuesta(
            "Hola, soy Micelio, tu guía en el mundo fungi de BIOMA. Pregúntame por productos, precios, hongos o tu pedido.",
            sugerencias=K.SUGERENCIAS_INICIALES, intencion="saludo", confianza=1,
        )

    def _no_entendi(self):
        return Respuesta(
            "Interesante pregunta, pero no estoy seguro de entenderla bien. Puedo contarte sobre nuestros productos y precios, "
            "las propiedades de cada hongo, envíos, pagos o el estado de tu pedido. ¿Por dónde empezamos?",
            sugerencias=K.SUGERENCIAS_INICIALES, intencion="desconocido", confianza=0,
            accion={"tipo": "escalar", "etiqueta": "Hablar con un asesor"},
        )

    def _tema(self, tema, producto=None, hongo=None, tokens=()):
        self.ctx["intencion"] = tema
        metodo = getattr(self, f"_t_{tema}", None)
        if metodo is None:
            return self._no_entendi()
        r = metodo(producto, hongo, list(tokens))
        r.intencion = tema
        r.confianza = max(r.confianza, 1)
        return r

    def _t_saludo(self, producto, hongo, tokens):
        return self._inicio()

    def _t_gracias(self, producto, hongo, tokens):
        return Respuesta("¡Con mucho gusto! Si necesitas algo más sobre productos, hongos o tu pedido, aquí estoy.",
                         sugerencias=["Ver productos", "Ofertas"])

    def _t_capacidades(self, producto, hongo, tokens):
        return Respuesta(K.TEXTOS["capacidades"], sugerencias=K.SUGERENCIAS_INICIALES)

    def _t_humano(self, producto, hongo, tokens):
        return Respuesta(
            "Claro, te conecto con una persona del equipo. Puedes dejar tu caso aquí para que te respondan en este chat, "
            "o escribirnos directo por WhatsApp.",
            accion={"tipo": "escalar", "etiqueta": "Hablar con un asesor"},
        )

    def _t_catalogo(self, producto, hongo, tokens):
        if producto:
            return self._ficha_producto(producto)
        if hongo:
            return self._info_hongo(hongo)
        if not self.tenant:
            return self._no_entendi()
        base = self._productos_activos()
        # ¿Pidió una categoría?
        for cat in Categoria.objects.filter(tenant=self.tenant, activa=True):
            if any(_parecido(_singular(t), _singular(normalizar(cat.nombre))) for t in tokens if t not in STOPWORDS and len(t) > 3):
                lista = catalogo.attach_promociones(base.filter(categoria=cat)[:4], self.tenant)
                if lista:
                    return Respuesta(f"Esto hay en {cat.nombre}:\n" + "\n".join(f"• {self._linea_producto(p)}" for p in lista),
                                     tarjetas=[self.tarjeta(p) for p in lista],
                                     accion={"tipo": "enlace", "url": cat.get_absolute_url(), "etiqueta": f"Ver todo {cat.nombre}"})
        lista = catalogo.attach_promociones(base.order_by("-destacado", "-creado_en")[:4], self.tenant)
        if not lista:
            return Respuesta("Estamos actualizando el inventario. Escríbenos por WhatsApp y te contamos qué hay disponible.",
                             accion={"tipo": "whatsapp", "url": self._whatsapp(), "etiqueta": "Escribir por WhatsApp"})
        total = base.count()
        extra = f"\n\nTenemos {total} productos en total." if total > len(lista) else ""
        return Respuesta("Estas son algunas de nuestras variedades actuales en BIOMA:\n" + "\n".join(f"• {self._linea_producto(p)}" for p in lista) + extra,
                         tarjetas=[self.tarjeta(p) for p in lista],
                         sugerencias=["Ofertas", "¿Qué hongo me conviene?"],
                         accion={"tipo": "enlace", "url": reverse("catalog:producto_lista"), "etiqueta": "Ver todo el catálogo"})

    def _ficha_producto(self, p):
        self._actualizar_contexto(producto=p)
        partes = [f"{p.nombre}: {cop(p.precio_actual)}"]
        if p.tiene_descuento:
            partes[0] += f" (antes {cop(p.precio)}, -{p.porcentaje_descuento}% de descuento)"
        pres = p.presentaciones
        if pres:
            partes.append("Presentaciones: " + ", ".join(f"{v.valor} ({cop(v.precio_actual)})" + ("" if v.disponible else " agotada") for v in pres))
        partes.append("Disponible." if p.disponible else "Por ahora está agotado; escríbenos por WhatsApp y te avisamos cuando vuelva.")
        return Respuesta("\n".join(partes), tarjetas=[self.tarjeta(p)],
                         sugerencias=["¿Cómo compro?", "Envíos y pagos", "Ver más productos"],
                         accion={"tipo": "enlace", "url": p.get_absolute_url(), "etiqueta": "Ver producto"}, intencion="producto", confianza=1)

    def _info_hongo(self, clave):
        h = K.HONGOS[clave]
        self._actualizar_contexto(hongo=clave)
        productos = self._productos_de_hongo(clave)
        texto = f"{h['resumen']}\n\n{K.AVISO_SALUD}"
        if productos:
            texto += "\n\nEn la tienda tenemos:\n" + "\n".join(f"• {self._linea_producto(p)}" for p in productos)
            self._actualizar_contexto(producto=productos[0])
        else:
            texto += f"\n\nPor ahora no veo un producto de {h['nombre']} en el catálogo; un asesor puede decirte si pronto estará disponible."
        return Respuesta(texto, tarjetas=[self.tarjeta(p) for p in productos], sugerencias=["Ver productos", "¿Qué hongo me conviene?"],
                         intencion="hongo", confianza=1)

    def _t_precio(self, producto, hongo, tokens):
        producto = producto or self._producto_contexto()
        if producto:
            return self._ficha_producto(producto)
        if hongo:
            productos = self._productos_de_hongo(hongo)
            if productos:
                return Respuesta(f"Estos son los precios de {K.HONGOS[hongo]['nombre']}:\n" + "\n".join(f"• {self._linea_producto(p)}" for p in productos),
                                 tarjetas=[self.tarjeta(p) for p in productos])
        return self._pedir_producto("¿De qué producto quieres saber el precio?")

    def _t_stock(self, producto, hongo, tokens):
        producto = producto or self._producto_contexto()
        if producto:
            self._actualizar_contexto(producto=producto)
            pres = producto.presentaciones
            if producto.disponible and pres:
                detalle = ", ".join(f"{v.valor}: {'disponible' if v.disponible else 'agotada'}" for v in pres)
                texto = f"Sí, {producto.nombre} está disponible. Por presentación: {detalle}."
            elif producto.disponible:
                texto = f"Sí, {producto.nombre} está disponible ({producto.stock_total} unidades)." if producto.stock_total <= 10 else f"Sí, {producto.nombre} está disponible."
            else:
                texto = f"Por ahora {producto.nombre} está agotado. Escríbenos por WhatsApp y te avisamos cuando vuelva."
            return Respuesta(texto, tarjetas=[self.tarjeta(producto)])
        return self._pedir_producto("¿De qué producto quieres saber si hay disponibilidad?")

    def _pedir_producto(self, pregunta):
        nombres = []
        if self.tenant:
            nombres = list(self._productos_activos().order_by("-destacado", "-creado_en").values_list("nombre", flat=True)[:4])
        return Respuesta(pregunta, sugerencias=nombres or ["Ver productos"])

    def _t_ofertas(self, producto, hongo, tokens):
        if not self.tenant:
            return self._no_entendi()
        vigentes = catalogo.promociones_vigentes(self.tenant)
        productos = [p for p in catalogo.attach_promociones(self._productos_activos()[:60], self.tenant) if p.tiene_descuento][:4]
        if not productos and not vigentes:
            return Respuesta("Por ahora no hay promociones activas, pero suelen salir pronto. Suscríbete al boletín del pie de página para enterarte primero.",
                             sugerencias=["Ver productos"])
        texto = "Estas son las ofertas vigentes:\n" + "\n".join(f"• {self._linea_producto(p)}" for p in productos) if productos else \
            "Tenemos promociones activas: " + ", ".join(f"{v.nombre} (-{v.porcentaje_descuento:.0f}%)" for v in vigentes[:3]) + "."
        fin = next((v.fecha_fin for v in vigentes if v.fecha_fin), None)
        if fin:
            texto += f"\n\nVálidas hasta el {timezone.localtime(fin).strftime('%d/%m/%Y')}."
        return Respuesta(texto, tarjetas=[self.tarjeta(p) for p in productos], sugerencias=["Ver productos"])

    def _t_recomendar(self, producto, hongo, tokens):
        if hongo:
            return self._info_hongo(hongo)
        metas = self._metas(tokens)
        if metas:
            return self._recomendar(metas, tokens)
        return Respuesta(
            "Con gusto te oriento. Cuéntame qué buscas: memoria y concentración, manejar el estrés o dormir mejor, energía para entrenar, "
            "defensas, o cocinar con hongos.",
            sugerencias=["Memoria y concentración", "Estrés y descanso", "Energía y deporte", "Defensas", "Cocina"],
        )

    def _recomendar(self, metas, tokens):
        # Primero el hongo principal de cada objetivo y luego los demás, para que "defensas y digestión" cubra ambos.
        claves = []
        for nivel in range(3):
            for m in metas:
                opciones = K.METAS.get(m, [])
                if nivel < len(opciones) and opciones[nivel] not in claves:
                    claves.append(opciones[nivel])
        claves = claves[:2]
        if not claves:
            return self._t_recomendar(None, None, [])
        partes, productos = [], []
        for c in claves:
            h = K.HONGOS[c]
            partes.append(f"{h['nombre']}: {h['resumen']}")
            productos += [p for p in self._productos_de_hongo(c, 2) if p not in productos]
        self._actualizar_contexto(hongo=claves[0])
        texto = "\n\n".join(partes) + f"\n\n{K.AVISO_SALUD}"
        if productos:
            texto += "\n\nPuedes verlos aquí:\n" + "\n".join(f"• {self._linea_producto(p)}" for p in productos[:3])
            self._actualizar_contexto(producto=productos[0])
        return Respuesta(texto, tarjetas=[self.tarjeta(p) for p in productos[:3]], sugerencias=["Ver productos", "Hablar con un asesor"],
                         intencion="recomendar", confianza=1)

    def _t_envios(self, producto, hongo, tokens):
        tel = " Si quieres, un asesor te confirma el valor para tu ciudad por WhatsApp." if contacto.whatsapp_de(self.tenant) else ""
        return Respuesta(
            "El costo y el tiempo de envío dependen de tu ciudad y del peso del pedido. Al confirmar tu pedido, un asesor te dice el valor exacto "
            f"del envío y la fecha estimada antes de que pagues; el envío no se cobra hasta que lo apruebes.{tel}",
            sugerencias=["¿Cómo pago?", "¿Cómo compro?"],
            accion={"tipo": "whatsapp", "url": self._whatsapp(f"Hola {self.nombre_tienda}, quiero saber el costo de envío a mi ciudad."), "etiqueta": "Consultar envío por WhatsApp"}
            if contacto.whatsapp_de(self.tenant) else None,
        )

    def _t_mayorista(self, producto, hongo, tokens):
        texto = "Sí, atendemos compras por volumen para restaurantes, tiendas naturistas y eventos, con entrega programada."
        if self.tenant:
            from apps.storefront.context_processors import configuracion_de
            conf = configuracion_de(self.tenant)
            if conf and conf.mayorista_texto:
                texto = conf.mayorista_texto
        texto += " Cuéntale a un asesor qué productos y cantidades necesitas y te envía una cotización."
        wa = contacto.whatsapp_de(self.tenant)
        return Respuesta(
            texto,
            sugerencias=["Ver productos", "Envíos y pagos"],
            accion={"tipo": "whatsapp", "etiqueta": "Cotizar por WhatsApp",
                    "url": self._whatsapp(f"Hola {self.nombre_tienda}, quiero una cotización por volumen.")} if wa
            else {"tipo": "escalar", "etiqueta": "Hablar con un asesor"},
        )

    def _t_pagos(self, producto, hongo, tokens):
        instr = ""
        if self.tenant:
            from apps.storefront.context_processors import configuracion_de
            instr = configuracion_de(self.tenant).instrucciones_pago
        return Respuesta(
            "El pago se coordina por WhatsApp. " + (instr or "Al confirmar tu pedido se abre WhatsApp con el resumen y un asesor te indica cómo pagar.")
            + " Así confirmamos disponibilidad y envío antes de cobrarte, y nunca se te pide pagar dentro de este chat.",
            sugerencias=["¿Cómo compro?", "Envíos"],
        )

    def _t_devoluciones(self, producto, hongo, tokens):
        url = ""
        if self.tenant:
            from apps.storefront.models import PaginaInformativa
            pag = PaginaInformativa.objects.filter(tenant=self.tenant, activa=True, slug__in=["cambios-y-devoluciones", "garantias"]).first()
            url = pag.get_absolute_url() if pag else ""
        return Respuesta(
            "Si tu producto llegó con algún problema o quieres un cambio, escríbenos por WhatsApp con tu número de pedido y una foto, "
            "y lo gestionamos. Por ser alimentos y productos de consumo, los cambios dependen de que el empaque esté sellado y en buen estado; "
            "si el producto llegó defectuoso lo resolvemos sin costo para ti.",
            accion={"tipo": "enlace", "url": url, "etiqueta": "Ver política de cambios"} if url else
            ({"tipo": "whatsapp", "url": self._whatsapp(), "etiqueta": "Escribir por WhatsApp"} if contacto.whatsapp_de(self.tenant) else None),
        )

    def _t_como_comprar(self, producto, hongo, tokens):
        r = Respuesta(K.TEXTOS["como_comprar"], sugerencias=["Ver productos", "Medios de pago"])
        if producto:
            r.tarjetas = [self.tarjeta(producto)]
        return r

    def _t_cuenta(self, producto, hongo, tokens):
        return Respuesta(
            "Para comprar necesitas una cuenta: puedes crearla en un minuto y así ves el estado de tus pedidos y guardas favoritos. "
            "Si olvidaste tu contraseña o tu cuenta tiene problemas, escríbele a un asesor.",
            accion={"tipo": "enlace", "url": reverse("accounts:registro"), "etiqueta": "Crear cuenta"},
        )

    def _t_contacto(self, producto, hongo, tokens):
        t = self.tenant
        lineas = []
        if getattr(t, "horario_atencion", ""):
            lineas.append(f"Horario: {t.horario_atencion}")
        if getattr(t, "direccion", ""):
            lineas.append(f"Dirección: {t.direccion}")
        if getattr(t, "telefono", ""):
            lineas.append(f"Teléfono: {t.telefono}")
        if getattr(t, "email_contacto", ""):
            lineas.append(f"Correo: {t.email_contacto}")
        redes = [n for n, v in (("Instagram", getattr(t, "instagram", "")), ("Facebook", getattr(t, "facebook", "")), ("TikTok", getattr(t, "tiktok", ""))) if v]
        if redes:
            lineas.append("Redes: " + ", ".join(redes) + " (enlaces al final de la página)")
        numero = contacto.whatsapp_de(t)
        texto = "Así puedes contactarnos:\n" + "\n".join(f"• {l}" for l in lineas) if lineas else "El canal más rápido es WhatsApp."
        return Respuesta(texto, accion={"tipo": "whatsapp", "url": self._whatsapp(f"Hola {self.nombre_tienda}, tengo una consulta."), "etiqueta": "Escribir por WhatsApp"} if numero else None)

    def _t_pedido(self, producto, hongo, tokens):
        if not self.usuario:
            return Respuesta("Para consultar tu pedido inicia sesión: así protegemos tus datos y te muestro solo tus compras.",
                             accion={"tipo": "enlace", "url": reverse("accounts:login"), "etiqueta": "Iniciar sesión"})
        from apps.orders.models import Pedido
        pedidos = Pedido.objects.filter(usuario=self.usuario, tenant=self.tenant)
        m = re.search(r"#?\b(\d{1,9})\b", " ".join(tokens))
        if m:
            p = pedidos.filter(id=int(m.group(1))).first()
            if p:
                return Respuesta(f"Tu pedido #{p.id} está en estado: {p.get_estado_display()}. Total de productos: {cop(p.total)}.",
                                 accion={"tipo": "enlace", "url": reverse("orders:detalle_pedido", args=[p.id]), "etiqueta": "Ver detalle del pedido"})
            return Respuesta(f"No encuentro el pedido #{m.group(1)} en tu cuenta. Revisa el número en 'Mis pedidos'.",
                             accion={"tipo": "enlace", "url": reverse("orders:mis_pedidos"), "etiqueta": "Mis pedidos"})
        ultimos = list(pedidos.order_by("-creado_en")[:3])
        if not ultimos:
            return Respuesta("Aún no tienes pedidos en tu cuenta. Cuando hagas uno, aquí podré decirte cómo va.", sugerencias=["Ver productos"])
        return Respuesta("Tus últimos pedidos:\n" + "\n".join(f"• #{p.id} · {p.get_estado_display()} · {cop(p.total)}" for p in ultimos)
                         + "\n\nEscríbeme el número (por ejemplo, 'pedido 12') para ver uno en detalle.",
                         accion={"tipo": "enlace", "url": reverse("orders:mis_pedidos"), "etiqueta": "Mis pedidos"})

    def _t_cultivo(self, producto, hongo, tokens):
        return Respuesta(K.TEXTOS["cultivo"], sugerencias=["Ver productos", "Hongo Ostra"])

    def _t_conservacion(self, producto, hongo, tokens):
        return Respuesta(K.TEXTOS["conservacion"])

    def _t_psicoactivos(self, producto, hongo, tokens):
        return Respuesta(K.TEXTOS["psicoactivos"], sugerencias=["Melena de León", "Ver productos"])

    def _t_amanita(self, producto, hongo, tokens):
        return Respuesta(K.TEXTOS["amanita"])

    def _t_silvestres(self, producto, hongo, tokens):
        return Respuesta(K.TEXTOS["silvestres"])

    def _t_salud(self, producto, hongo, tokens):
        r = Respuesta(K.TEXTOS["salud"], sugerencias=["Ver productos"])
        if contacto.whatsapp_de(self.tenant):
            r.accion = {"tipo": "whatsapp", "url": self._whatsapp(f"Hola {self.nombre_tienda}, tengo una consulta sobre un producto."), "etiqueta": "Hablar con un asesor"}
        return r
