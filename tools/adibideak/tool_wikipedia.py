"""
Tools de Wikipedia para usar con la API de OpenAI contra un servidor local
(Ollama, Colibri o cualquier servidor compatible con OpenAI).

Dos tools que el modelo puede encadenar:
  1. buscar_wikipedia(consulta, idioma)   -> lista de artículos candidatos
  2. resumen_wikipedia(titulo, idioma)    -> resumen de un artículo concreto

Funciona en cualquier idioma de Wikipedia: "es", "eu", "en", "fr"...

Requisitos:
    pip install openai requests
    ollama pull qwen2.5        # el modelo TIENE que soportar tools
"""

import json
import re
import requests
from openai import OpenAI

# --- Cliente -------------------------------------------------------------------
client = OpenAI(
    base_url="http://localhost:11434/v1",  # Ollama. Para Colibri, pon su URL/puerto
    api_key="no-hace-falta",
)
MODELO = "qwen2.5"

# Wikipedia exige un User-Agent identificativo; sin él puede devolver 403
CABECERAS = {"User-Agent": "TallerLLM-FP/1.0 (ejemplo educativo)"}
TIMEOUT = 10


# --- Funciones reales -----------------------------------------------------------
def buscar_wikipedia(consulta: str, idioma: str = "es", max_resultados: int = 5) -> dict:
    """Busca artículos en Wikipedia y devuelve títulos y un fragmento de cada uno."""
    try:
        r = requests.get(
            f"https://{idioma}.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": consulta,
                "srlimit": max_resultados,
                "format": "json",
            },
            headers=CABECERAS,
            timeout=TIMEOUT,
        )
        r.raise_for_status()
    except requests.RequestException as e:
        return {"error": f"Error al consultar Wikipedia: {e}"}

    resultados = r.json().get("query", {}).get("search", [])
    if not resultados:
        return {"error": f"Sin resultados para '{consulta}' en {idioma}.wikipedia.org"}

    return {
        "resultados": [
            {
                "titulo": res["title"],
                # El fragmento viene con HTML (<span class="searchmatch">): lo limpiamos
                "fragmento": re.sub(r"<[^>]+>", "", res["snippet"]),
            }
            for res in resultados
        ]
    }


def resumen_wikipedia(titulo: str, idioma: str = "es") -> dict:
    """Devuelve el resumen (primer párrafo) de un artículo de Wikipedia."""
    try:
        r = requests.get(
            f"https://{idioma}.wikipedia.org/api/rest_v1/page/summary/"
            + requests.utils.quote(titulo.replace(" ", "_")),
            headers=CABECERAS,
            timeout=TIMEOUT,
        )
    except requests.RequestException as e:
        return {"error": f"Error al consultar Wikipedia: {e}"}

    if r.status_code == 404:
        return {"error": f"No existe el artículo '{titulo}'. Usa buscar_wikipedia primero."}
    if not r.ok:
        return {"error": f"Wikipedia respondió con código {r.status_code}"}

    datos = r.json()
    if datos.get("type") == "disambiguation":
        return {
            "error": f"'{titulo}' es una página de desambiguación. "
                     "Busca un título más concreto con buscar_wikipedia."
        }

    return {
        "titulo": datos.get("title"),
        "descripcion": datos.get("description"),
        "resumen": datos.get("extract"),
        "url": datos.get("content_urls", {}).get("desktop", {}).get("page"),
    }


# --- Descripción de las tools para el modelo ------------------------------------
PARAM_IDIOMA = {
    "type": "string",
    "description": "Código de idioma de Wikipedia: 'es' (castellano), 'eu' (euskera), "
                   "'en' (inglés)... Por defecto 'es'.",
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "buscar_wikipedia",
            "description": "Busca artículos en Wikipedia sobre un tema. Devuelve una lista "
                           "de títulos con un fragmento. Úsala cuando no sepas el título "
                           "exacto del artículo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "consulta": {"type": "string", "description": "Texto a buscar"},
                    "idioma": PARAM_IDIOMA,
                },
                "required": ["consulta"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "resumen_wikipedia",
            "description": "Obtiene el resumen de un artículo de Wikipedia a partir de su "
                           "título exacto (por ejemplo, uno devuelto por buscar_wikipedia).",
            "parameters": {
                "type": "object",
                "properties": {
                    "titulo": {"type": "string", "description": "Título exacto del artículo"},
                    "idioma": PARAM_IDIOMA,
                },
                "required": ["titulo"],
            },
        },
    },
]

FUNCIONES = {
    "buscar_wikipedia": buscar_wikipedia,
    "resumen_wikipedia": resumen_wikipedia,
}


# --- Bucle de conversación (igual que en el ejemplo del tiempo) -----------------
SISTEMA = (
    "Eres un asistente útil. Para preguntas de conocimiento general usa las "
    "herramientas de Wikipedia: primero buscar_wikipedia y después resumen_wikipedia "
    "con el título más adecuado. Basa tu respuesta en lo que devuelvan e indica la URL."
)


def preguntar(pregunta: str, max_pasos: int = 6) -> str:
    mensajes = [
        {"role": "system", "content": SISTEMA},
        {"role": "user", "content": pregunta},
    ]

    for _ in range(max_pasos):  # límite para evitar bucles infinitos
        msg = client.chat.completions.create(
            model=MODELO, messages=mensajes, tools=TOOLS
        ).choices[0].message

        if not msg.tool_calls:
            return msg.content

        mensajes.append(msg)
        for llamada in msg.tool_calls:
            nombre = llamada.function.name
            args = {}
            try:
                args = json.loads(llamada.function.arguments or "{}")
                resultado = FUNCIONES[nombre](**args)
            except KeyError:
                resultado = {"error": f"La herramienta '{nombre}' no existe"}
            except (json.JSONDecodeError, TypeError) as e:
                resultado = {"error": f"Argumentos no válidos: {e}"}

            print(f"  [tool] {nombre}({args})")
            mensajes.append({
                "role": "tool",
                "tool_call_id": llamada.id,
                "content": json.dumps(resultado, ensure_ascii=False),
            })

    return "No he podido terminar la respuesta (demasiados pasos)."


if __name__ == "__main__":
    # Probar las funciones directamente, sin LLM
    print(json.dumps(buscar_wikipedia("Gernika bombardeo"), indent=2, ensure_ascii=False))
    print(json.dumps(resumen_wikipedia("Euskara", idioma="eu"), indent=2, ensure_ascii=False))

    # Probar con el LLM
    print(preguntar("¿Quién fue Juan Sebastián Elcano?"))
    print(preguntar("Zer da Python programazio-lengoaia? Erantzun euskaraz."))