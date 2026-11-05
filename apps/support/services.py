import os
from openai import OpenAI
from django.conf import settings


def obtener_respuesta_ia(mensaje_usuario, historial=None):
    """
    Llama a Hugging Face Inference API con el modelo Qwen2.5 y prompt de especialista en hongos.
    """
    api_key = getattr(settings, "HF_TOKEN", "") or os.environ.get("HF_TOKEN", "")
    if not api_key:
        return "El servicio de IA no está configurado. Por favor, contacta a soporte humano."

    client = OpenAI(
        base_url="https://router.huggingface.co/v1",
        api_key=api_key,
    )

    system_prompt = """
    Eres 'Micelio', el asistente experto de BIOMA, una tienda de hongos y productos naturales.
    Tu conocimiento abarca:
    - Hongos medicinales y funcionales (Reishi, Cordyceps, Melena de León, Chaga, etc.) y sus propiedades.
    - Hongos comestibles, cómo prepararlos, conservarlos y dosificarlos.
    - Hongos psicoactivos (desde una perspectiva histórica, cultural y de reducción de daños, sin promover su consumo ilegal).
    - Cómo cultivar hongos en casa.
    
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

    try:
        # Modelo recomendado por Hugging Face para chat: Qwen2.5-7B-Instruct-1M
        completion = client.chat.completions.create(
            model="Qwen/Qwen2.5-7B-Instruct-1M",
            messages=messages,
            max_tokens=250,
            temperature=0.7,
        )
        return completion.choices[0].message.content
    except Exception as e:
        print(f"Error Hugging Face (Qwen2.5): {e}")
        # Fallback a Llama 3.3 70B si Qwen falla
        try:
            completion = client.chat.completions.create(
                model="meta-llama/Llama-3.3-70B-Instruct",
                messages=messages,
                max_tokens=250,
                temperature=0.7,
            )
            return completion.choices[0].message.content
        except Exception as e2:
            print(f"Error Hugging Face (Llama fallback): {e2}")
            return "Lo siento, mis raíces están desconectadas en este momento. Un agente humano te responderá pronto."