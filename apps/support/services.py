import os
from openai import OpenAI
from django.conf import settings

def obtener_respuesta_ia(mensaje_usuario, historial=None):
    """
    Llama a Hugging Face Inference API (Router compatible con OpenAI).
    """
    api_key = getattr(settings, "HF_TOKEN", "") or os.environ.get("HF_TOKEN", "")
    if not api_key:
        return "El servicio de IA no está configurado. Por favor, contacta a soporte humano."

    # El router de Hugging Face es compatible con OpenAI
    client = OpenAI(
        base_url="https://router.huggingface.co/v1",
        api_key=api_key,
    )

    messages = [
        {"role": "system", "content": "Eres un asistente de soporte de BIOMA, una tienda de hongos. Responde de forma amable y breve en español."},
    ]
    if historial:
        messages.extend(historial)
    messages.append({"role": "user", "content": mensaje_usuario})

    try:
        completion = client.chat.completions.create(
            model="meta-llama/Llama-3.1-8B-Instruct",  # Modelo gratuito y rápido
            messages=messages,
            max_tokens=200,
            temperature=0.7,
        )
        return completion.choices[0].message.content
    except Exception as e:
        # Log del error para depurar, pero no exponerlo al usuario
        print(f"Error Hugging Face: {e}")
        return "Lo siento, no pude procesar tu mensaje en este momento. Un agente humano te responderá pronto."