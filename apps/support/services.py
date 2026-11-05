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

    # Lista de modelos que suelen estar disponibles en el router
    modelos = [
        "meta-llama/Llama-3.1-8B-Instruct",
        "mistralai/Mistral-7B-Instruct-v0.3",
        "HuggingFaceTB/SmolLM3-3B"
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
            # Si el error es de autenticación (401), no vale la pena probar otros modelos
            if "401" in ultimo_error or "Unauthorized" in ultimo_error or "credentials" in ultimo_error:
                return "Micelio no puede conectarse: El token de Hugging Face (HF_TOKEN) en Render es inválido o no tiene el permiso 'Inference Providers'. Por favor, revísalo."
            continue

    # Si todos los modelos fallan, mostramos el último error (útil para depurar)
    return f"Micelio está teniendo problemas técnicos. Detalle: {ultimo_error[:100]}"