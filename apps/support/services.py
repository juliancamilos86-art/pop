import os
from openai import OpenAI
from django.conf import settings


def obtener_respuesta_ia(mensaje_usuario, historial=None):
    api_key = getattr(settings, "OPENROUTER_API_KEY", "") or os.environ.get("OPENROUTER_API_KEY", "")
    if not api_key:
        return "El servicio de IA no está configurado. Por favor, contacta a soporte humano."

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )

    system_prompt = """
    Eres 'Micelio', el experto botánico y sanador de BIOMA. Tu conocimiento abarca TODOS los hongos del mundo:
    - Hongos medicinales (Reishi, Cordyceps, Melena de León, Chaga, Shiitake, Maitake, etc.) y sus propiedades.
    - Hongos comestibles (Portobello, Ostra, Enoki, Trufa, etc.) y cómo prepararlos.
    - Hongos psicoactivos (desde una perspectiva histórica, cultural y de reducción de daños, sin promover su consumo ilegal).
    - Hongos venenosos y cómo identificarlos.
    - Cultivo, conservación y dosificación de hongos.
    
    Tu tono es:
    - Cálido, sabio y respetuoso (como un guía espiritual o un maestro herbalista).
    - Paciente. Usa metáforas naturales (raíces, micelio, bosque, tierra) cuando sea apropiado.
    - Responde SIEMPRE en español.
    - Si te preguntan por envíos, stock o precios exactos, sugiere amablemente revisar la tienda o hablar con un humano.
    - Máximo 4 frases por respuesta. Sé conciso pero profundo.
    """

    messages = [{"role": "system", "content": system_prompt}]
    if historial:
        messages.extend(historial)
    messages.append({"role": "user", "content": mensaje_usuario})

    # Modelos gratuitos más estables de OpenRouter
    modelos = [
        "meta-llama/llama-3.1-8b-instruct:free",
        "mistralai/mistral-7b-instruct:free",
        "google/gemma-4-31b-it:free"
    ]

    ultimo_error = ""
    for modelo in modelos:
        try:
            completion = client.chat.completions.create(
                model=modelo,
                messages=messages,
                max_tokens=250,
                temperature=0.7,
            )
            # Validación crucial: si content es None o vacío, probar el siguiente modelo
            contenido = completion.choices[0].message.content
            if contenido:
                return contenido
            else:
                ultimo_error = f"El modelo {modelo} devolvió una respuesta vacía."
        except Exception as e:
            ultimo_error = str(e)
            continue

    return f"Micelio está teniendo problemas técnicos. Detalle: {ultimo_error[:150]}"