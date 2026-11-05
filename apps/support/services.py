import os
from huggingface_hub import InferenceClient
from django.conf import settings


def obtener_respuesta_ia(mensaje_usuario, historial=None):
    """
    Usa la API Serverless gratuita de Hugging Face (300 req/hora).
    """
    api_key = getattr(settings, "HF_TOKEN", "") or os.environ.get("HF_TOKEN", "")
    if not api_key:
        return "El servicio de IA no está configurado. Por favor, contacta a soporte humano."

    # InferenceClient usa la API Serverless antigua (gratuita)
    client = InferenceClient(api_key=api_key)

    system_prompt = """
    Eres 'Micelio', el experto en hongos de BIOMA. Responde en español, con un tono cálido y sabio.
    Conoces sobre hongos medicinales, comestibles y su cultivo. Si no sabes algo, sugiere hablar con un humano.
    Máximo 4 frases.
    """

    messages = [{"role": "system", "content": system_prompt}]
    if historial:
        messages.extend(historial)
    messages.append({"role": "user", "content": mensaje_usuario})

    # Modelos disponibles en la API gratuita
    modelos = [
        "Qwen/Qwen2.5-7B-Instruct",
        "meta-llama/Llama-3.1-8B-Instruct"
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
            continue

    return f"Micelio está teniendo problemas técnicos. Detalle: {ultimo_error[:150]}"