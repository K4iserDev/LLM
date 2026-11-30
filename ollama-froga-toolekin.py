from openai import OpenAI
from tools.adibideak.tool_tiempo import obtener_tiempo
from tools.adibideak.tool_wikipedia import PARAM_IDIOMA,resumen_wikipedia,buscar_wikipedia
import json
from skills_use import SKILLS, TOOL_CARGAR_SKILL, cargar_skill, prompt_skills

#añadir skill de que lea un fichero del ordenador y que lo resuma y lo guarde como un nuevo fichero 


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
    },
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

TOOLS.append(TOOL_CARGAR_SKILL)
FUNCIONES["cargar_skill"] = cargar_skill








client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

SISTEMA = (
"Eres un asistente util para preguntas de conicimiento general usa las herramientas"
"de wikipedia: primera buscar_wikpedia y despues resumen_wikipedia" \
"con el titulo mas adecuado.Basa tu respuesa en lo que devuelvan e indica la URL"
)

SISTEMA += prompt_skills()

messages = [{"role": "system", "content": SISTEMA},]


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
            messages.append({"role": "assistant", "content": erantzuna.content})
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