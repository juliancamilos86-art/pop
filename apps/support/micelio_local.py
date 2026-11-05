import random
import re

# ==========================================
# BASE DE CONOCIMIENTO DE MICELIO
# ==========================================
CONOCIMIENTO = {
    "saludo": [
        "Hola, soy Micelio, el experto en hongos de BIOMA. ¿Qué te gustaría saber sobre el reino fungi hoy?",
        "Bienvenido al bosque. Soy Micelio. ¿Buscas algún hongo en especial o tienes alguna duda?",
        "Hola. Mis raíces están conectadas a la tierra y listas para ayudarte. ¿De qué hongo hablamos hoy?"
    ],
    "despedida": [
        "Que el micelio te acompañe. ¡Vuelve pronto!",
        "Hasta luego. Recuerda que en el bosque siempre hay algo nuevo que aprender.",
        "Adiós. Espero que tu viaje sea tan profundo como las raíces de un hongo."
    ],
    "melena_de_leon": [
        "La Melena de León (Hericium erinaceus) es famosa por su capacidad para estimular el Factor de Crecimiento Nervioso (NGF). Es excelente para la memoria, la concentración y la salud cerebral.",
        "La Melena de León tiene un sabor similar al marisco. Es muy estudiada por sus propiedades neuroprotectoras y para aliviar síntomas de ansiedad y depresión."
    ],
    "reishi": [
        "El Reishi (Ganoderma lucidum) es conocido como el 'hongo de la inmortalidad'. Es un potente adaptógeno que regula el sistema inmunológico, reduce el estrés y mejora el sueño.",
        "El Reishi es un hongo medicinal muy valorado en la medicina tradicional china. Ayuda a modular el sistema inmune y a combatir el insomnio."
    ],
    "cordyceps": [
        "El Cordyceps es un hongo parásito famoso por aumentar la energía y la resistencia física. Es ideal para deportistas y para combatir la fatiga.",
        "El Cordyceps mejora la oxigenación de la sangre y la producción de ATP en las células. Es un gran aliado para el rendimiento físico."
    ],
    "psilocybe": [
        "Los hongos del género Psilocybe (hongos mágicos) contienen psilocibina. Se han usado en rituales ancestrales y hoy en día se estudian para tratar la depresión resistente y el estrés postraumático.",
        "Los hongos psicoactivos requieren un respeto absoluto. Su uso debe ser siempre en entornos seguros y con supervisión, dado su potencial efecto en la percepción."
    ],
    "hongo_magico": [
        "Los 'hongos mágicos' (como el Psilocybe cubensis) contienen psilocibina. No los vendemos en BIOMA, pero podemos hablar de su historia, su uso cultural y la reducción de daños.",
        "El reino de los hongos psicoactivos es fascinante. Recuerda que siempre es crucial informarse bien y respetar la legalidad de cada país antes de interactuar con ellos."
    ],
    "comestibles": [
        "Tenemos hongos comestibles como el Portobello, la Ostra (Pleurotus) y el Shiitake. Son increíbles salteados con un poco de ajo y mantequilla.",
        "El Shiitake y la Ostra son excelentes opciones comestibles. Recuerda siempre cocinarlos bien para destruir cualquier toxina termolábil."
    ],
    "venenosos": [
        "Es crucial saber que la Amanita phalloides (Oronja verde) es mortal. Regla de oro: nunca consumas un hongo silvestre sin el 100% de certeza de su identificación.",
        "En el bosque hay hongos hermosos pero mortales, como la Amanita muscaria (no letal pero tóxica) y la Amanita phalloides (mortal). Ante la duda, no lo comas."
    ],
    "cultivo": [
        "Para cultivar hongos en casa necesitas: esporas, un sustrato estéril (como café molido o paja), humedad alta y oscuridad. Es un proceso fascinante.",
        "El cultivo de hongos requiere mucha higiene. El sustrato debe esterilizarse antes de inocular las esporas para evitar contaminación por moho."
    ],
    "envios": [
        "Para consultar envíos y entregas, te sugiero revisar la sección de preguntas frecuentes o hablar con un agente humano en el chat principal.",
        "Los detalles de envío dependen de tu ubicación. Por favor, contacta a un humano para obtener información precisa sobre tu pedido."
    ],
    "precios": [
        "Los precios de nuestros productos están en la tienda. Si necesitas una cotización especial, habla con un humano.",
        "Para ver los precios exactos de los productos de BIOMA, explora el catálogo en la página principal."
    ]
}

# ==========================================
# MOTOR DE RESPUESTAS
# ==========================================
def obtener_respuesta_local(mensaje):
    mensaje_limpio = mensaje.lower().strip()
    
    # 1. Buscar saludos
    if re.search(r'\b(hola|buenos dias|buenas tardes|buenas noches|hey|saludos)\b', mensaje_limpio):
        return random.choice(CONOCIMIENTO["saludo"])
    
    # 2. Buscar despedidas
    if re.search(r'\b(adios|hasta luego|chao|bye|nos vemos)\b', mensaje_limpio):
        return random.choice(CONOCIMIENTO["despedida"])
    
    # 3. Buscar palabras clave específicas
    if re.search(r'\b(melena|león|leon|ericium)\b', mensaje_limpio):
        return random.choice(CONOCIMIENTO["melena_de_leon"])
    
    if re.search(r'\b(reishi|ganoderma)\b', mensaje_limpio):
        return random.choice(CONOCIMIENTO["reishi"])
    
    if re.search(r'\b(cordyceps|energia|deporte)\b', mensaje_limpio):
        return random.choice(CONOCIMIENTO["cordyceps"])
    
    if re.search(r'\b(magico|magicos|psilocybe|psilocibina|alucinogeno)\b', mensaje_limpio):
        return random.choice(CONOCIMIENTO["hongo_magico"])
    
    if re.search(r'\b(comestible|comer|cocinar|shiitake|ostra|portobello)\b', mensaje_limpio):
        return random.choice(CONOCIMIENTO["comestibles"])
    
    if re.search(r'\b(venenoso|muerte|toxico|amanita)\b', mensaje_limpio):
        return random.choice(CONOCIMIENTO["venenosos"])
    
    if re.search(r'\b(cultivar|cultivo|sustrato|esporas)\b', mensaje_limpio):
        return random.choice(CONOCIMIENTO["cultivo"])
    
    if re.search(r'\b(envio|envios|entrega|domicilio)\b', mensaje_limpio):
        return random.choice(CONOCIMIENTO["envios"])
    
    if re.search(r'\b(precio|cuanto|vale|costo)\b', mensaje_limpio):
        return random.choice(CONOCIMIENTO["precios"])

    # 4. Respuesta por defecto
    return "Interesante pregunta. En BIOMA nos especializamos en el mundo de los hongos. ¿Te gustaría saber sobre hongos medicinales, comestibles o su cultivo? Si necesitas algo más específico, un agente humano te ayudará."