"""
Red de micelio: vitrina de hongos de la portada que se recorre con el scroll.

Autor: Julián Camilo Quintero Martínez · Junior Infrastructure Engineer · 2026-12-06

Cada especie tiene textos prudentes (sabor, uso y momento, sin promesas de salud) y su paleta. Los nombres
científicos y el resumen salen de la base de conocimiento de Micelio para no repetir información. Si la tienda
tiene un producto cuyo nombre coincide con la especie, la vitrina muestra su precio y el botón para agregarlo;
si no, ofrece buscarlo en el catálogo o preguntarlo por WhatsApp. Así funciona con cualquier inventario.
"""
import unicodedata
from urllib.parse import urlencode

from django.urls import reverse

from apps.support.knowledge import HONGOS

from . import services
from .models import Producto

# La primera escena es el emblema de la capa psicodélica de BIOMA: es solo ilustración ("arte"), no se vende ni
# se enlaza a un producto. Las demás son los hongos funcionales y comestibles de la tienda.
# Orden de aparición. "uso" va de 0 (bienestar) a 100 (cocina) y mueve la aguja del medidor.
ESPECIES = [
    {
        "clave": "psilocybe", "simbolo": "psilocybe", "palabra": "Psilocybe", "busqueda": "", "alias": [], "arte": True,
        "fondo": "#150c2b", "acento": "#37e0c4", "tinta": "#f3ecff", "oscuro": True, "uso": 0,
        "tipo": "Ilustración", "sabor": "", "como": "", "momento": "",
        "nombre": "El hongo que abre la red", "cientifico": "Psilocybe, el icono psicodélico",
        "resumen": "Es el emblema visual de la capa psicodélica de BIOMA: un guiño al lado más místico del reino fungi. "
                   "Aquí es solo arte; en la tienda encuentras hongos funcionales y comestibles.",
    },
    {
        "clave": "melena-de-leon", "simbolo": "melena", "palabra": "Melena", "busqueda": "melena",
        "alias": ["melena", "hericium", "lion"],
        "fondo": "#efe5cf", "acento": "#a87a22", "tinta": "#2c2412", "uso": 38,
        "tipo": "Hongo funcional", "sabor": "Suave, recuerda a los mariscos", "como": "En polvo, en café o batidos",
        "momento": "En la mañana",
    },
    {
        "clave": "reishi", "simbolo": "reishi", "palabra": "Reishi", "busqueda": "reishi",
        "alias": ["reishi", "ganoderma", "lingzhi"],
        "fondo": "#f2d8cd", "acento": "#9b2a1c", "tinta": "#3a120c", "uso": 8,
        "tipo": "Hongo funcional", "sabor": "Amargo y terroso", "como": "En infusión o extracto",
        "momento": "En la noche",
    },
    {
        "clave": "cordyceps", "simbolo": "cordyceps", "palabra": "Cordyceps", "busqueda": "cordyceps",
        "alias": ["cordyceps", "cordiceps", "militaris"],
        "fondo": "#fde0c2", "acento": "#d65a12", "tinta": "#3b1a06", "uso": 18,
        "tipo": "Hongo funcional", "sabor": "Suave y ligeramente dulce", "como": "En polvo o extracto",
        "momento": "Antes de entrenar",
    },
    {
        "clave": "shiitake", "simbolo": "shiitake", "palabra": "Shiitake", "busqueda": "shiitake",
        "alias": ["shiitake", "shitake", "lentinula"],
        "fondo": "#e9dccb", "acento": "#6b3d1c", "tinta": "#2b1a0d", "uso": 82,
        "tipo": "Hongo comestible", "sabor": "Umami profundo", "como": "Salteado, en caldos o ramen",
        "momento": "Almuerzo o cena",
    },
    {
        "clave": "ostra", "simbolo": "ostra", "palabra": "Ostra", "busqueda": "ostra",
        "alias": ["ostra", "pleurotus", "orellana"],
        "fondo": "#dce6eb", "acento": "#4f6f80", "tinta": "#15242c", "uso": 92,
        "tipo": "Hongo comestible", "sabor": "Delicado y versátil", "como": "A la plancha, en tacos o arepas",
        "momento": "Cuando quieras cocinar",
    },
    {
        "clave": "cola-de-pavo", "simbolo": "pavo", "palabra": "Trametes", "busqueda": "cola de pavo",
        "alias": ["cola de pavo", "trametes", "turkey"],
        "fondo": "#e2e0f1", "acento": "#4b4884", "tinta": "#1b1a36", "uso": 20,
        "tipo": "Hongo funcional", "sabor": "Terroso y suave", "como": "En infusión",
        "momento": "Después de comer",
    },
]


def _normalizar(texto):
    texto = unicodedata.normalize("NFKD", (texto or "").lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


def _producto_para(especie, productos):
    """Mejor producto de la tienda para la especie: primero los disponibles y destacados."""
    candidatos = [p for p in productos if any(a in _normalizar(p.nombre) for a in especie["alias"])]
    candidatos.sort(key=lambda p: (not p.disponible, not p.destacado, p.nombre))
    return candidatos[0] if candidatos else None


def especies_para(request):
    """Lista lista para la plantilla. Una sola consulta de productos para todas las especies."""
    tenant = getattr(request, "tenant", None)
    productos = []
    if tenant:
        productos = list(
            Producto.objects.filter(tenant=tenant, activo=True)
            .select_related("categoria").prefetch_related("imagenes", "variantes")
        )
    elegidos = {e["clave"]: _producto_para(e, productos) for e in ESPECIES if not e.get("arte")}
    con_promos = services.attach_promociones([p for p in elegidos.values() if p], tenant) if tenant else []
    por_id = {p.id: p for p in con_promos}
    lista_url = reverse("catalog:producto_lista")

    resultado = []
    for n, e in enumerate(ESPECIES, start=1):
        base = HONGOS.get(e["clave"], {})
        producto = elegidos.get(e["clave"])
        producto = por_id.get(producto.id, producto) if producto else None
        resultado.append({
            **e,
            "numero": n,
            "nombre": e.get("nombre") or base.get("nombre", e["palabra"]),
            "cientifico": e.get("cientifico") or base.get("cientifico", ""),
            "resumen": e.get("resumen") or base.get("resumen", ""),
            "producto": producto,
            "agregar_rapido": bool(producto and producto.disponible and not producto.presentaciones),
            "buscar_url": f"{lista_url}?{urlencode({'q': e['busqueda']})}" if e["busqueda"] else lista_url,
            "url": producto.get_absolute_url() if producto else (f"{lista_url}?{urlencode({'q': e['busqueda']})}" if e["busqueda"] else lista_url),
            "tienda_url": lista_url,
        })
    return resultado
