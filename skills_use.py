"""Funciones para usar skills con cualquier LLM que soporte tools (Ollama, OpenAI...).

Ollama no sabe nada de skills: este módulo hace el trabajo de "agente".
Cada skill es una carpeta dentro de skills/ con un fichero SKILL.md:

    ---
    name: nombre-de-la-skill
    description: cuándo usarla
    ---
    Instrucciones en Markdown...

Uso:
    from use_skills import SKILLS, TOOL_CARGAR_SKILL, cargar_skill, prompt_skills

    TOOLS.append(TOOL_CARGAR_SKILL)
    FUNCIONES["cargar_skill"] = cargar_skill
    SISTEMA += prompt_skills()
"""

from pathlib import Path

# Carpeta skills/ junto a este fichero (funciona se ejecute desde donde se ejecute)
CARPETA_SKILLS = Path(__file__).parent / "skills"


def leer_skills(carpeta: Path = CARPETA_SKILLS) -> dict:
    """Lee todos los <carpeta>/*/SKILL.md y devuelve {nombre: {description, contenido}}."""
    skills = {}
    for fichero in sorted(Path(carpeta).glob("*/SKILL.md")):
        texto = fichero.read_text(encoding="utf-8")
        partes = texto.split("---", 2)  # ["", frontmatter, cuerpo]
        if len(partes) < 3:
            print(f"  [aviso] {fichero} no tiene frontmatter, se ignora")
            continue
        _, frontmatter, cuerpo = partes

        datos = {}
        for linea in frontmatter.strip().splitlines():
            if ":" in linea:
                clave, valor = linea.split(":", 1)
                datos[clave.strip()] = valor.strip()

        nombre = datos.get("name", fichero.parent.name)
        skills[nombre] = {
            "description": datos.get("description", ""),
            "contenido": cuerpo.strip(),
        }
    return skills


# Se cargan una vez al importar el módulo
SKILLS = leer_skills()


def cargar_skill(nombre: str) -> dict:
    """Tool: devuelve las instrucciones completas de una skill."""
    if nombre not in SKILLS:
        return {"error": f"No existe la skill '{nombre}'. Disponibles: {list(SKILLS)}"}
    return {
        "aviso": "Skill cargada. Sigue AHORA sus pasos, empezando por las tools que indica.",
        "instrucciones": SKILLS[nombre]["contenido"],
    }


def prompt_skills() -> str:
    """Texto para añadir al system prompt: solo nombre + descripción de cada skill."""
    if not SKILLS:
        return ""
    lista = "\n".join(f"- {n}: {s['description']}" for n, s in SKILLS.items())
    return (
        "\n\nTienes estas SKILLS disponibles. Si la pregunta encaja con alguna, DEBES llamar "
        "primero a cargar_skill con su nombre y seguir sus instrucciones al pie de la letra:\n"
        + lista
    )


# Definición de la tool en formato OpenAI (vale también para Ollama)
TOOL_CARGAR_SKILL = {
    "type": "function",
    "function": {
        "name": "cargar_skill",
        "description": "Carga las instrucciones completas de una skill por su nombre. "
                       "Llámala ANTES de responder si alguna skill encaja con la pregunta.",
        "parameters": {
            "type": "object",
            "properties": {
                "nombre": {"type": "string", "enum": list(SKILLS), "description": "Nombre exacto de la skill"},
            },
            "required": ["nombre"],
        },
    },
}