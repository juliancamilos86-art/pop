"""
Base de conocimiento de Micelio (datos puros, sin lógica).

Los textos sobre hongos son informativos y prudentes: describen usos tradicionales y estudios
preliminares, nunca prometen curas. Los datos del negocio (precios, stock, envíos, contacto)
NO viven aquí: salen de la base de datos de cada tienda.
"""

AVISO_SALUD = (
    "Esta información es general y no reemplaza el consejo de un profesional de la salud. "
    "Si tomas medicamentos, estás embarazada o en lactancia, o tienes una condición médica, consulta antes de consumir."
)

# alias: se comparan sin tildes ni mayúsculas.
HONGOS = {
    "melena-de-leon": {
        "nombre": "Melena de León",
        "cientifico": "Hericium erinaceus",
        "alias": ["melena de leon", "melena", "hericium", "erinaceus", "lion s mane", "lions mane"],
        "resumen": (
            "La Melena de León es de los hongos más estudiados para la mente. Estudios preliminares la relacionan con el "
            "factor de crecimiento nervioso (NGF) y tradicionalmente se usa para apoyar la memoria, la concentración y la claridad mental."
        ),
        "metas": ["memoria", "concentracion", "enfoque", "cerebro", "estudio", "claridad"],
    },
    "reishi": {
        "nombre": "Reishi",
        "cientifico": "Ganoderma lucidum",
        "alias": ["reishi", "ganoderma", "lingzhi"],
        "resumen": (
            "El Reishi es conocido como el hongo de la inmortalidad en la medicina tradicional asiática. Se usa como adaptógeno: "
            "se asocia con el equilibrio del sistema inmune, el manejo del estrés y un mejor descanso."
        ),
        "metas": ["estres", "sueno", "dormir", "descanso", "inmune", "defensas", "relajacion", "ansiedad"],
    },
    "cordyceps": {
        "nombre": "Cordyceps",
        "cientifico": "Cordyceps militaris / sinensis",
        "alias": ["cordyceps", "cordiceps", "cordycep"],
        "resumen": (
            "El Cordyceps es el aliado de quienes entrenan: se asocia con la producción de ATP, la oxigenación y la resistencia, "
            "y se usa para apoyar la energía y combatir la fatiga física."
        ),
        "metas": ["energia", "deporte", "resistencia", "fatiga", "cansancio", "rendimiento", "entrenar", "gimnasio"],
    },
    "chaga": {
        "nombre": "Chaga",
        "cientifico": "Inonotus obliquus",
        "alias": ["chaga"],
        "resumen": (
            "El Chaga crece principalmente en abedules de climas fríos y es muy rico en antioxidantes. Se consume tradicionalmente "
            "como infusión para apoyar las defensas y la respuesta antiinflamatoria del cuerpo."
        ),
        "metas": ["antioxidante", "inflamacion", "defensas", "inmune"],
    },
    "maitake": {
        "nombre": "Maitake",
        "cientifico": "Grifola frondosa",
        "alias": ["maitake", "gallo del bosque", "grifola"],
        "resumen": (
            "El Maitake, o gallo del bosque, es un hongo comestible y funcional. Se investiga por su relación con el metabolismo "
            "de la glucosa y el apoyo inmunológico."
        ),
        "metas": ["azucar", "glucosa", "metabolismo", "inmune"],
    },
    "shiitake": {
        "nombre": "Shiitake",
        "cientifico": "Lentinula edodes",
        "alias": ["shiitake", "shitake", "shiitaque"],
        "resumen": (
            "El Shiitake es un manjar de sabor umami profundo. Además de ser delicioso en la cocina, contiene lentinano, "
            "un compuesto estudiado por su apoyo al sistema inmune."
        ),
        "metas": ["cocina", "sabor", "umami", "recetas", "comer", "inmune"],
    },
    "ostra": {
        "nombre": "Hongo Ostra",
        "cientifico": "Pleurotus ostreatus",
        "alias": ["ostra", "pleurotus", "orellana"],
        "resumen": (
            "El hongo Ostra es suave, versátil y fácil de cocinar. Es uno de los más sencillos de cultivar en casa, "
            "por eso es un gran punto de partida para quien empieza con hongos."
        ),
        "metas": ["cocina", "cultivo", "principiante", "comer"],
    },
    "cola-de-pavo": {
        "nombre": "Cola de Pavo",
        "cientifico": "Trametes versicolor",
        "alias": ["cola de pavo", "turkey tail", "trametes", "coriolus"],
        "resumen": (
            "La Cola de Pavo es un hongo de colores que se usa en infusión. Tradicionalmente se asocia con el apoyo de las "
            "defensas y la salud digestiva."
        ),
        "metas": ["defensas", "inmune", "digestion", "intestino"],
    },
}

# Objetivos que la gente menciona -> hongos relacionados (en orden de relevancia).
METAS = {
    "memoria": ["melena-de-leon"], "concentracion": ["melena-de-leon"], "enfoque": ["melena-de-leon", "cordyceps"],
    "cerebro": ["melena-de-leon"], "estudio": ["melena-de-leon"], "claridad": ["melena-de-leon"],
    "estres": ["reishi"], "ansiedad": ["reishi"], "sueno": ["reishi"], "dormir": ["reishi"], "descanso": ["reishi"],
    "relajacion": ["reishi"], "energia": ["cordyceps"], "deporte": ["cordyceps"], "gimnasio": ["cordyceps"],
    "entrenar": ["cordyceps"], "fatiga": ["cordyceps"], "cansancio": ["cordyceps", "reishi"], "resistencia": ["cordyceps"],
    "rendimiento": ["cordyceps"], "defensas": ["reishi", "chaga", "cola-de-pavo"], "inmune": ["reishi", "shiitake", "maitake"],
    "antioxidante": ["chaga"], "inflamacion": ["chaga"], "digestion": ["cola-de-pavo"], "intestino": ["cola-de-pavo"],
    "azucar": ["maitake"], "glucosa": ["maitake"], "cocina": ["shiitake", "ostra"], "sabor": ["shiitake"],
    "umami": ["shiitake"], "recetas": ["shiitake", "ostra"], "principiante": ["ostra"],
}

# Raíces de palabras que también apuntan a un objetivo: verbos y adjetivos como "concentrarme", "duermo", "estresado".
RAICES_METAS = {
    "concentr": "concentracion", "memori": "memoria", "enfoc": "enfoque", "estudi": "estudio",
    "duerm": "dormir", "dormi": "dormir", "insomn": "sueno", "descans": "descanso", "relaj": "relajacion",
    "estres": "estres", "ansios": "ansiedad", "nervios": "estres",
    "energ": "energia", "entren": "entrenar", "cansad": "cansancio", "agotad": "cansancio", "fatig": "fatiga",
    "deport": "deporte", "ejercic": "deporte",
    "defens": "defensas", "inmun": "inmune", "resfri": "defensas", "gripa": "defensas",
    "digest": "digestion", "intestin": "intestino", "estomag": "digestion",
    "antioxid": "antioxidante", "inflam": "inflamacion",
}
# Objetivos de cocina: no deben desviar una búsqueda de la categoría Cocina hacia una recomendación.
METAS_COCINA = {"cocina", "sabor", "umami", "recetas", "principiante"}

# --------------------------------------------------------------------------------------
# Respuestas fijas por tema. Las que dependen del negocio se completan en el motor.
# --------------------------------------------------------------------------------------
TEXTOS = {
    "cultivo": (
        "Para cultivar hongos comestibles en casa necesitas cuatro cosas: semilla (micelio), un sustrato adecuado "
        "(paja, café o aserrín, según la especie), humedad alta y buena ventilación con poca luz directa. "
        "La higiene es la clave: la mayoría de los fracasos son contaminación. El hongo Ostra es el más fácil para empezar."
    ),
    "conservacion": (
        "Los hongos frescos se guardan en la nevera dentro de una bolsa de papel (no de plástico) y duran unos días. "
        "Los deshidratados y los extractos se guardan en un lugar fresco, seco y oscuro, bien cerrados. "
        "Sigue siempre la indicación de conservación de la etiqueta de cada producto."
    ),
    "silvestres": (
        "Con los hongos silvestres la regla de oro es: ante la duda, no lo comas. Muchas especies tóxicas se parecen a las "
        "comestibles y la Amanita phalloides (oronja verde) puede ser mortal. Identifícalos siempre con un experto local. "
        "Si alguien los consumió y hay síntomas, llama a la línea de emergencias (123 en Colombia) o ve de inmediato a urgencias."
    ),
    "psicoactivos": (
        "En BIOMA no vendemos hongos psicoactivos ni damos indicaciones de cultivo, consumo o dosis. "
        "Es un tema con riesgos reales y una regulación que cambia según el lugar. Si quieres informarte, busca fuentes de "
        "reducción de riesgos y de salud pública confiables, y nunca los mezcles con medicamentos o alcohol. "
        "Si lo tuyo es el bienestar y la mente, mira nuestros hongos funcionales como la Melena de León."
    ),
    "amanita": (
        "La Amanita muscaria es el famoso hongo rojo con puntos blancos de los cuentos. Es tóxica y no es un alimento seguro; "
        "en BIOMA no la vendemos ni damos indicaciones de consumo. Si alguien la ingirió, busca atención médica de inmediato."
    ),
    "salud": (
        "No puedo indicarte dosis ni decirte si un producto es adecuado para una condición médica: eso depende de cada persona. "
        "Lo más seguro es seguir la etiqueta del producto y consultarlo con tu médico o nutricionista, sobre todo si tomas "
        "medicamentos, estás embarazada o en lactancia. Si quieres, un asesor puede orientarte sobre el producto en sí."
    ),
    "como_comprar": (
        "Comprar es sencillo: 1) elige tu producto y la presentación, 2) agrégalo al carrito, 3) inicia sesión o crea tu cuenta y "
        "completa tus datos de entrega, 4) confirma: se abre WhatsApp con el resumen de tu pedido y un asesor confirma disponibilidad, "
        "costo de envío y cómo pagar."
    ),
    "capacidades": (
        "Puedo ayudarte con: ver el catálogo y los precios, saber si hay stock, encontrar ofertas, recomendarte un hongo según lo que "
        "buscas, resolver dudas de envíos, pagos y cambios, consultar el estado de tu pedido y conectarte con un asesor por WhatsApp."
    ),
}

SUGERENCIAS_INICIALES = ["Ver productos", "Ofertas", "¿Qué hongo me conviene?", "Envíos y pagos", "Hablar con un asesor"]
