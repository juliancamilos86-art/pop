import os
from openai import OpenAI
from django.conf import settings


def obtener_respuesta_ia(mensaje_usuario, historial=None):
    api_key = getattr(settings, "HF_TOKEN", "") or os.environ.get("HF_TOKEN", "")
    if not api_key:
        return "El servicio de IA no está configurado. Por favor, contacta a soporte humano."

    client = OpenAI(
        base_url="https://router.huggingface.co/v1",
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

    # Modelos del catálogo oficial de Hugging Face para Chat Completion
    modelos = [
        "Qwen/Qwen2.5-7B-Instruct-1M",  # Recomendado oficialmente
        "google/gemma-2-2b-it",          # Ligero y estable
        "openai/gpt-oss-120b"            # Potente (si está disponible)
    ]

    ultimo_error = ""
    for modelo in modelos:
        try:
            completion = client.chat.completions.create(
                model=modelo,
                messages=messages,
                max_tokens=200,
                temperature=0.7,
            )
            return completion.choices[0].message.content
        except Exception as e:
            ultimo_error = str(e)
            if "401" in ultimo_error or "Unauthorized" in ultimo_error:
                return "Micelio no puede conectarse: El token de Hugging Face (HF_TOKEN) en Render es inválido o no tiene el permiso 'Inference Providers'."
            continue

    return f"Micelio está teniendo problemas técnicos. Detalle: {ultimo_error[:150]}"