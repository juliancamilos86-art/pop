import random
import re
from apps.catalog.models import Producto

def obtener_respuesta_local(mensaje, tenant):
    mensaje_limpio = mensaje.lower().strip()
    
    # ==========================================
    # 1. DETECCIÓN DE INTENCIONES SOBRE LA TIENDA
    # ==========================================
    
    # Saludos
    if re.search(r'\b(hola|buenos dias|buenas tardes|buenas noches|hey|saludos)\b', mensaje_limpio):
        return "Hola, soy Micelio, el experto en hongos de BIOMA. Puedo contarte sobre nuestras variedades, sus propiedades o el mundo de los hongos. ¿Qué buscas hoy?"

    # Preguntar por variedades, productos, catálogo o precios
    if re.search(r'\b(variedades|productos|tienen|venden|precios|catalogo|que hay|hilly|billi)\b', mensaje_limpio):
        productos = Producto.objects.filter(tenant=tenant, activo=True)
        if not productos:
            return "En este momento no tenemos productos en stock. ¡Vuelve pronto!"
        
        lista = []
        for p in productos[:5]: # Mostramos hasta 5
            estado = "Disponible" if p.stock > 0 else "Agotado"
            lista.append(f"- {p.nombre} (${p.precio} COP) [{estado}]")
        
        respuesta = "Estas son algunas de nuestras variedades actuales:\n" + "\n".join(lista)
        respuesta += "\n\n¿Te gustaría saber sobre las propiedades medicinales de alguna de ellas?"
        return respuesta

    # ==========================================
    # 2. BASE DE CONOCIMIENTO GENERAL
    # ==========================================
    
    # Hongos Medicinales
    if re.search(r'\b(melena|león|leon|ericium)\b', mensaje_limpio):
        return "La Melena de León es increíble para el cerebro. Estimula el NGF (Factor de Crecimiento Nervioso), mejorando memoria y concentración."
    
    if re.search(r'\b(reishi|ganoderma)\b', mensaje_limpio):
        return "El Reishi es el 'hongo de la inmortalidad'. Es un adaptógeno que regula el sistema inmune, reduce el estrés y mejora el sueño."
    
    if re.search(r'\b(cordyceps|energia|deporte)\b', mensaje_limpio):
        return "El Cordyceps aumenta la resistencia y la energía combatiendo la fatiga. Es el aliado perfecto para deportistas."
    
    if re.search(r'\b(chaga|abedul)\b', mensaje_limpio):
        return "El Chaga es un potente antioxidante y antiinflamatorio. Crece en los abedules y es muy usado para problemas digestivos."
    
    if re.search(r'\b(maitake|gallo)\b', mensaje_limpio):
        return "El Maitake es conocido como el 'gallo del bosque'. Es excelente para regular el azúcar en sangre y apoyar el sistema inmune."

    # Hongos Mágicos
    if re.search(r'\b(magico|magicos|psilocybe|psilocibina|alucinogeno|viaje)\b', mensaje_limpio):
        return "Los hongos mágicos (Psilocybe) contienen psilocibina. Aunque no los vendemos, su historia y uso en rituales es fascinante. Te recomiendo investigar sobre su uso responsable."
    
    if re.search(r'\b(amanita|muscaria|matamoscas)\b', mensaje_limpio):
        return "La Amanita muscaria es el famoso hongo rojo con blanco. Contiene muscimol y es tóxica si no se prepara correctamente. En BIOMA no lo vendemos."

    # Comestibles
    if re.search(r'\b(comestible|comer|cocinar|shiitake|ostra|portobello|champiñon)\b', mensaje_limpio):
        return "Nuestros hongos comestibles como el Shiitake y la Ostra son deliciosos. Recuerda siempre cocinarlos bien. ¿Buscas recetas?"

    # Venenosos
    if re.search(r'\b(venenoso|muerte|toxico|peligroso)\b', mensaje_limpio):
        return "La regla de oro con los hongos silvestres es: 'Ante la duda, no lo comas'. La Amanita phalloides es mortal. Siempre identifica con un experto."

    # ==========================================
    # 3. RESPUESTA POR DEFECTO
    # ==========================================
    return "Interesante pregunta sobre el mundo fungi. Como asistente de BIOMA, sé mucho sobre las variedades que vendemos y sus propiedades. ¿Te gustaría saber sobre nuestros productos o sobre alguna propiedad medicinal en específico?"