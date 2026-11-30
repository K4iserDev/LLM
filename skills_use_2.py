"""Skills con estructura completa para cualquier LLM con tools (Ollama, OpenAI...).

Ollama no sabe nada de skills: este módulo hace el trabajo de "agente".
Cada skill es una carpeta dentro de skills/:

    skills/
    └── nombre-skill/          # nombre de la carpeta = nombre de la skill
        ├── SKILL.md           # OBLIGATORIO: frontmatter (name, description) + instrucciones
        ├── references/        # opcional: documentación extra (se lee con leer_fichero_skill)
        ├── assets/            # opcional: plantillas, datos (se lee con leer_fichero_skill)
        └── scripts/           # opcional: código Python (se ejecuta con ejecutar_script_skill)

El modelo va cargando solo lo que necesita:
    1. description  -> siempre en el system prompt
    2. SKILL.md     -> cuando llama a cargar_skill
    3. ficheros     -> cuando llama a leer_fichero_skill / ejecutar_script_skill

Uso:
    from use_skills_2 import SKILLS, TOOLS_SKILLS, FUNCIONES_SKILLS, prompt_skills

    TOOLS += TOOLS_SKILLS
    FUNCIONES.update(FUNCIONES_SKILLS)
    SISTEMA += prompt_skills()
"""

import subprocess
import sys
from pathlib import Path

# Carpeta skills/ junto a este fichero (funciona se ejecute desde donde se ejecute)
CARPETA_SKILLS = Path(__file__).parent / "skills"

SUBCARPETAS = ("references", "assets", "scripts")
MAX_CARACTERES = 20_000   # para no llenar el contexto del modelo con un fichero enorme
TIMEOUT_SCRIPT = 30       # segundos


# ---------------------------------------------------------------------------
# Lectura de skills
# ---------------------------------------------------------------------------

def _leer_frontmatter(texto: str):
    """Separa '---\\nclave: valor\\n---\\ncuerpo' en (dict, cuerpo). None si no hay frontmatter."""
    partes = texto.split("---", 2)  # ["", frontmatter, cuerpo]
    if len(partes) < 3:
        return None
    _, frontmatter, cuerpo = partes
    datos = {}
    for linea in frontmatter.strip().splitlines():
        if ":" in linea:
            clave, valor = linea.split(":", 1)
            datos[clave.strip()] = valor.strip()
    return datos, cuerpo.strip()


def _listar_ficheros(carpeta_skill: Path) -> list:
    """Rutas relativas de los ficheros de references/, assets/ y scripts/."""
    ficheros = []
    for sub in SUBCARPETAS:
        for f in sorted((carpeta_skill / sub).rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                ficheros.append(f.relative_to(carpeta_skill).as_posix())
    return ficheros


def leer_skills(carpeta: Path = CARPETA_SKILLS) -> dict:
    """Lee todas las skills -> {nombre: {description, contenido, carpeta, ficheros}}."""
    skills = {}
    for fichero in sorted(Path(carpeta).glob("*/SKILL.md")):
        resultado = _leer_frontmatter(fichero.read_text(encoding="utf-8"))
        if resultado is None:
            print(f"  [aviso] {fichero} no tiene frontmatter, se ignora")
            continue
        datos, cuerpo = resultado

        carpeta_skill = fichero.parent
        nombre = datos.get("name", carpeta_skill.name)
        if nombre != carpeta_skill.name:
            print(f"  [aviso] la skill '{nombre}' está en la carpeta '{carpeta_skill.name}': "
                  "deberían llamarse igual")

        skills[nombre] = {
            "description": datos.get("description", ""),
            "contenido": cuerpo,
            "carpeta": carpeta_skill,
            "ficheros": _listar_ficheros(carpeta_skill),
        }
    return skills


# Se cargan una vez al importar el módulo
SKILLS = leer_skills()


def _ruta_segura(skill: str, ruta: str):
    """Devuelve la ruta absoluta si está DENTRO de la carpeta de la skill; si no, None.
    Evita que el modelo pida cosas como '../../.ssh/id_rsa'."""
    base = SKILLS[skill]["carpeta"].resolve()
    destino = (base / ruta).resolve()
    if not destino.is_relative_to(base):
        return None
    return destino


# ---------------------------------------------------------------------------
# Funciones de las tools
# ---------------------------------------------------------------------------

def cargar_skill(nombre: str) -> dict:
    """Tool: instrucciones del SKILL.md + lista de ficheros extra de la skill."""
    if nombre not in SKILLS:
        return {"error": f"No existe la skill '{nombre}'. Disponibles: {list(SKILLS)}"}
    skill = SKILLS[nombre]
    return {
        "aviso": "Skill cargada. Sigue AHORA sus pasos, empezando por las tools que indica. "
                 "Lee los ficheros de references/ y assets/ con leer_fichero_skill y ejecuta "
                 "los de scripts/ con ejecutar_script_skill.",
        "instrucciones": skill["contenido"],
        "ficheros": skill["ficheros"],
    }


def leer_fichero_skill(skill: str, ruta: str) -> dict:
    """Tool: devuelve el contenido de un fichero de texto de la skill (references/, assets/...)."""
    if skill not in SKILLS:
        return {"error": f"No existe la skill '{skill}'"}
    destino = _ruta_segura(skill, ruta)
    if destino is None:
        return {"error": "Ruta no permitida: tiene que estar dentro de la carpeta de la skill"}
    if not destino.is_file():
        return {"error": f"No existe '{ruta}'. Ficheros disponibles: {SKILLS[skill]['ficheros']}"}
    try:
        texto = destino.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return {"error": f"'{ruta}' no es un fichero de texto"}
    if len(texto) > MAX_CARACTERES:
        texto = texto[:MAX_CARACTERES] + "\n[... recortado ...]"
    return {"ruta": ruta, "contenido": texto}


def ejecutar_script_skill(skill: str, script: str, argumentos: list = None) -> dict:
    """Tool: ejecuta un .py de la carpeta scripts/ de la skill y devuelve su salida.
    Seguridad: solo scripts/*.py, sin shell, con timeout."""
    if skill not in SKILLS:
        return {"error": f"No existe la skill '{skill}'"}

    # Aceptamos "estatistikak.py" o "scripts/estatistikak.py"
    nombre_script = script.removeprefix("scripts/")
    destino = _ruta_segura(skill, f"scripts/{nombre_script}")
    carpeta_scripts = (SKILLS[skill]["carpeta"] / "scripts").resolve()
    if destino is None or destino.parent != carpeta_scripts or destino.suffix != ".py":
        return {"error": "Solo se pueden ejecutar ficheros .py de la carpeta scripts/"}
    if not destino.is_file():
        return {"error": f"No existe el script '{script}'"}

    argumentos = [str(a) for a in (argumentos or [])]
    try:
        proceso = subprocess.run(
            [sys.executable, str(destino), *argumentos],  # lista, nunca shell=True
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SCRIPT,
            cwd=SKILLS[skill]["carpeta"],
        )
    except subprocess.TimeoutExpired:
        return {"error": f"El script tardó más de {TIMEOUT_SCRIPT} s y se ha parado"}

    return {
        "codigo_salida": proceso.returncode,
        "salida": proceso.stdout[-MAX_CARACTERES:],
        "errores": proceso.stderr[-MAX_CARACTERES:],
    }


def prompt_skills() -> str:
    """Texto para añadir al system prompt: solo nombre + descripción de cada skill."""
    if not SKILLS:
        return ""
    lista = "\n".join(f"- {n}: {s['description']}" for n, s in SKILLS.items())
    return (
        "\n\nTienes estas SKILLS disponibles. Si la pregunta encaja con alguna, DEBES llamar "
        "primero a la tool que tiene el nombre de la skill: te devolverá sus instrucciones. "
        "Después síguelas al pie de la letra:\n"
        + lista
    )


# ---------------------------------------------------------------------------
# Definición de las tools (formato OpenAI, vale también para Ollama)
# ---------------------------------------------------------------------------

TOOLS_SKILLS = [
    {
        "type": "function",
        "function": {
            "name": "cargar_skill",
            "description": "Carga las instrucciones completas de una skill y la lista de sus "
                           "ficheros. Llámala ANTES de responder si alguna skill encaja. "
                           f"Skills disponibles: {', '.join(SKILLS)}.",
            "parameters": {
                "type": "object",
                "properties": {
                    # enum: el modelo solo puede elegir entre las skills que existen
                    "nombre": {"type": "string", "enum": list(SKILLS),
                               "description": "Nombre exacto de la skill"},
                },
                "required": ["nombre"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "leer_fichero_skill",
            "description": "Lee un fichero de texto de una skill, por ejemplo "
                           "'references/errubrika.md' o 'assets/txantiloia.txt'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill": {"type": "string", "description": "Nombre de la skill"},
                    "ruta": {"type": "string",
                             "description": "Ruta relativa dentro de la skill, p. ej. 'references/errubrika.md'"},
                },
                "required": ["skill", "ruta"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ejecutar_script_skill",
            "description": "Ejecuta un script Python de la carpeta scripts/ de una skill y "
                           "devuelve lo que imprime.",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill": {"type": "string", "description": "Nombre de la skill"},
                    "script": {"type": "string", "description": "Nombre del script, p. ej. 'estatistikak.py'"},
                    "argumentos": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Argumentos de línea de comandos para el script",
                    },
                },
                "required": ["skill", "script"],
            },
        },
    },
]

FUNCIONES_SKILLS = {
    "cargar_skill": cargar_skill,
    "leer_fichero_skill": leer_fichero_skill,
    "ejecutar_script_skill": ejecutar_script_skill,
}


# ---------------------------------------------------------------------------
# Una tool por skill, con el nombre de la skill
# ---------------------------------------------------------------------------
# Los modelos pequeños (qwen2.5:7b) ven el nombre de la skill y la llaman
# directamente, p. ej. ebaluazio-iruzkina(notas=[7, 8.5]), en vez de usar
# cargar_skill(nombre="ebaluazio-iruzkina"). Ollama descarta las llamadas a
# tools que no existen y la respuesta llega vacía. Solución: que cada skill
# sea también una tool que hace lo mismo que cargar_skill.

def _tool_de_skill(nombre: str):
    def funcion(**datos):
        resultado = cargar_skill(nombre)
        if datos:
            # Lo que el modelo haya pasado (notas, nombre...) se lo devolvemos para que lo use
            resultado["datos_recibidos"] = datos
        return resultado
    return funcion


for _nombre, _skill in SKILLS.items():
    TOOLS_SKILLS.append({
        "type": "function",
        "function": {
            "name": _nombre,
            "description": f"SKILL. {_skill['description']} "
                           "Devuelve las instrucciones que hay que seguir.",
            "parameters": {"type": "object", "properties": {}},  # acepta cualquier dato
        },
    })
    FUNCIONES_SKILLS[_nombre] = _tool_de_skill(_nombre)