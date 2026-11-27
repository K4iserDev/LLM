from openai import OpenAI
from tools.adibideak.tool_tiempo import obtener_tiempo
from tools.adibideak.tool_wikipedia import PARAM_IDIOMA,resumen_wikipedia,buscar_wikipedia
import json


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "obtener_tiempo",
            "description": "Obtiene el tiempo que hace hoy en una ciudad.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ciudad": {
                        "type": "string",
                        "description": "Nombre de la ciudad, p. ej. 'Bilbao'",
                    }
                },
                "required": ["ciudad"],
            },
        },
    }
]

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

FUNCIONES = {"obtener_tiempo": obtener_tiempo,"buscar_wikipedia": buscar_wikipedia,"resumen_wikipedia": resumen_wikipedia,}



client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

messages = [{"role": "system", "content": "Euskarazko laguntzailea zara."},]


sarrera_testua = input(">> ")

while sarrera_testua != "exit":
    messages.append({"role": "user", "content": sarrera_testua})
    bukatua=False

    while not bukatua:

        response = client.chat.completions.create(
            model="qwen2.5:7b",
            messages=messages,
            tools= TOOLS
        )

        #Streaming fuera
        """""
        erantzuna = ""
        for chunk in response:
            delta = chunk.choices[0].delta.content or ""
            #if delta:  # the first and last chunks can be None
            print(delta, end="", flush=True)
            erantzuna += delta
        print()
        """""

        erantzuna = response.choices[0].message

        if not erantzuna.tool_calls:
            print(f"LLM:{erantzuna.content}")
            bukatua=True
            messages.append({"role": "assistant", "content": erantzuna})
        else:
            messages.append(erantzuna)
            for tool_use in erantzuna.tool_calls:
                tool_name= tool_use.function.name
                tool_args = json.loads(tool_use.function.arguments)
                print(f"LLM:herramienta{tool_name} con argumentos {tool_args}")
                emaitza = FUNCIONES[tool_name](**tool_args)
                messages.append({
                    "role": "tool",
                    "tool_call_id":tool_use.id,
                    "content": str(emaitza)
                    })


        
    sarrera_testua = input(">> ")

#pkill -9 -f ollama-froga.py      # kills the suspended copies
#sudo systemctl restart ollama    # frees the stuck request