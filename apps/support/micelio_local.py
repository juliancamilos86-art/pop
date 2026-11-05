import random
import re
from apps.catalog.models import Producto

def obtener_respuesta_local(mensaje, tenant):
    mensaje_limpio = mensaje.lower().strip()
    
    # ==========================================
    # 1. DETECCIÓN DE INTENCIONES (LISTA DE PRODUCTOS)
    # ==========================================
    
    if re.search(r'\b(variedades|productos|tienen|venden|precios|catalogo|que hay|lista|disponible|disponibles|hilly|billi|stock)\b', mensaje_limpio):
        productos = Producto.objects.filter(tenant=tenant, activo=True)
        
        # Si la base de datos está vacía, damos una respuesta de ejemplo para no fallar
        if not productos:
            return ("En este momento la tienda está actualizando su inventario. "
                    "Pero normalmente tenemos: Hilly Billi (hongo albino), Melena de León, Reishi y Shiitake. "
                    "¿Te gustaría saber sobre las propiedades de alguno de ellos?")
        
        lista = []
        for p in productos[:6]:
            estado = "Disponible" if p.stock > 0 else "Agotado"
            lista.append(f"• {p.nombre} (${p.precio} COP) - {estado}")
        
        respuesta = "Estas son nuestras variedades actuales en BIOMA:\n\n" + "\n".join(lista)
        respuesta += "\n\n¿Te gustaría saber sobre las propiedades medicinales de alguna de ellas?"
        return respuesta

    # ==========================================
    # 2. INTELIGENCIA SOBRE HONGOS
    # ==========================================
    
    # Saludos
    if re.search(r'\b(hola|buenos dias|buenas tardes|buenas noches|hey|saludos|que tal)\b', mensaje_limpio):
        return "Hola, soy Micelio, tu guía en el mundo fungi de BIOMA. ¿Buscas alguna variedad específica o quieres aprender sobre sus propiedades?"

    # Melena de León
    if re.search(r'\b(melena|león|leon|ericium|memoria|cerebro|concentracion)\b', mensaje_limpio):
        return "La Melena de León es extraordinaria para la mente. Estimula el NGF (Factor de Crecimiento Nervioso), lo que mejora la memoria, la concentración y la salud cerebral."
    
    # Reishi
    if re.search(r'\b(reishi|ganoderma|inmortalidad|estres|sueno|inmune)\b', mensaje_limpio):
        return "El Reishi es el 'hongo de la inmortalidad'. Es un adaptógeno que regula el sistema inmune, reduce el estrés y mejora la calidad del sueño."
    
    # Cordyceps
    if re.search(r'\b(cordyceps|energia|deporte|resistencia|fatiga|atp)\b', mensaje_limpio):
        return "El Cordyceps es el aliado de los deportistas. Aumenta la producción de ATP, mejora la oxigenación y combate la fatiga física y mental."
    
    # Chaga
    if re.search(r'\b(chaga|abedul|antioxidante|antiinflamatorio)\b', mensaje_limpio):
        return "El Chaga es un potente antioxidante que crece en los abedules. Es excelente para la inflamación y para fortalecer las defensas naturales del cuerpo."
    
    # Maitake
    if re.search(r'\b(maitake|gallo|azucar|diabetes)\b', mensaje_limpio):
        return "El Maitake, conocido como 'gallo del bosque', es famoso por regular el azúcar en sangre y apoyar el sistema inmunológico."
    
    # Shiitake
    if re.search(r'\b(shiitake|comestible|sabor|umami)\b', mensaje_limpio):
        return "El Shiitake es un manjar. Además de su delicioso sabor umami, contiene lentinano, que fortalece el sistema inmune."
    
    # Hongos Mágicos / Psicoactivos
    if re.search(r'\b(magico|magicos|psilocybe|psilocibina|alucinogeno|viaje|psicodelico|trip)\b', mensaje_limpio):
        return "Los hongos mágicos (como el Psilocybe cubensis) contienen psilocibina. En BIOMA no los vendemos, pero su historia chamánica y su uso en terapia moderna son fascinantes. Siempre recomendamos el máximo respeto y reducción de daños."
    
    if re.search(r'\b(amanita|muscaria|matamoscas|rojo)\b', mensaje_limpio):
        return "La Amanita muscaria es el famoso hongo rojo de los cuentos. Es tóxica y requiere un proceso especial para consumirse. En BIOMA no lo tenemos, ya que priorizamos la seguridad."

    # Venenosos
    if re.search(r'\b(venenoso|muerte|toxico|peligroso|phalloides|verde)\b', mensaje_limpio):
        return "La Amanita phalloides (Oronja verde) es mortal. La regla de oro con los hongos silvestres es: 'Ante la duda, no lo comas'. Siempre identifica con un experto."

    # Cultivo
    if re.search(r'\b(cultivar|cultivo|sustrato|esporas|micelio|sembrar)\b', mensaje_limpio):
        return "Para cultivar hongos en casa necesitas: esporas, un sustrato estéril (como café o paja), humedad alta y oscuridad. La higiene es clave para evitar contaminación."

    # Envíos
    if re.search(r'\b(envio|envios|entrega|domicilio|despacho|llega)\b', mensaje_limpio):
        return "Los envíos dependen de tu ubicación. Te sugiero revisar la sección de preguntas frecuentes o hablar con un agente humano para darte el costo exacto."

    # ==========================================
    # 3. RESPUESTA POR DEFECTO (MÁS ABIERTA)
    # ==========================================
    return ("Interesante pregunta. El mundo de los hongos es vasto. "
            "Puedo contarte sobre nuestras variedades (como Hilly Billi o Melena de León), "
            "sus propiedades medicinales, o cómo cultivarlos. ¿Qué te despierta más curiosidad?")