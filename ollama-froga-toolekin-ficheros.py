from openai import OpenAI
from tools.adibideak.tool_tiempo import obtener_tiempo
from tools.adibideak.tool_wikipedia import PARAM_IDIOMA,resumen_wikipedia,buscar_wikipedia
import json
from skills_use import SKILLS, TOOL_CARGAR_SKILL, cargar_skill, prompt_skills
from tools.acceso_ficheros.tool_ficheros import TOOLS_FICHEROS, FUNCIONES_FICHEROS
from tools.acceso_ficheros.tool_ficheros import TOOLS_FICHEROS, FUNCIONES_FICHEROS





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

TOOLS += TOOLS_FICHEROS
FUNCIONES.update(FUNCIONES_FICHEROS)

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")


SISTEMA = (
    "Eres un asistente útil. Responde siempre en español.\n"
    "- Para preguntas de conocimiento general usa Wikipedia: primero buscar_wikipedia "
    "y después resumen_wikipedia con el título más adecuado. Basa tu respuesta en lo "
    "que devuelvan e indica la URL.\n"
    "- Para otras tareas (por ejemplo leer o resumir ficheros) consulta las skills disponibles.\n\n"
)
SISTEMA += prompt_skills()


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
            print(f"LLM: {erantzuna.content}")
            bukatua = True
            messages.append({"role": "assistant", "content": erantzuna.content})
        else:
            messages.append(erantzuna)
            for tool_use in erantzuna.tool_calls:
                tool_name = tool_use.function.name
                try:
                    tool_args = json.loads(tool_use.function.arguments or "{}")
                    print(f"LLM: herramienta {tool_name} con argumentos {tool_args}")
                    if tool_name not in FUNCIONES:
                        emaitza = f"ERROR: la herramienta '{tool_name}' no existe."
                    else:
                        emaitza = FUNCIONES[tool_name](**tool_args)
                except Exception as e:
                    emaitza = f"ERROR al ejecutar {tool_name}: {e}"
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_use.id,
                    "content": str(emaitza),
                })

        
    sarrera_testua = input(">> ")

#pkill -9 -f ollama-froga.py      # kills the suspended copies
#sudo systemctl restart ollama    # frees the stuck request