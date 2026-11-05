import os
from openai import OpenAI
from django.conf import settings


def obtener_respuesta_ia(mensaje_usuario, historial=None):
    api_key = getattr(settings, "OPENROUTER_API_KEY", "") or os.environ.get("OPENROUTER_API_KEY", "")
    if not api_key:
        return "El servicio de IA no está configurado. Por favor, contacta a soporte humano."

    # OpenRouter usa el mismo formato que OpenAI
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )

    system_prompt = """
    Eres 'Micelio', el experto en hongos de BIOMA. Responde en español, con un tono cálido y sabio.
    Conoces sobre hongos medicinales, comestibles y su cultivo. Si no sabes algo, sugiere hablar con un humano.
    Máximo 4 frases.
    """

    messages = [{"role": "system", "content": system_prompt}]
    if historial:
        messages.extend(historial)
    messages.append({"role": "user", "content": mensaje_usuario})

    # Modelo gratuito de OpenRouter (el sufijo :free es la clave)
    try:
        completion = client.chat.completions.create(
            model="meta-llama/llama-3.3-70b-instruct:free",
            messages=messages,
            max_tokens=200,
            temperature=0.7,
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"Micelio está teniendo problemas técnicos. Detalle: {str(e)[:150]}"