from pathlib import Path
import os
import subprocess


def _carpeta_documentos() -> Path:
    if os.getenv("DOCS_DIR"):
        return Path(os.environ["DOCS_DIR"])
    try:
        ruta = subprocess.run(["xdg-user-dir", "DOCUMENTS"], capture_output=True, text=True).stdout.strip()
        if ruta and Path(ruta).is_dir():
            return Path(ruta)
    except FileNotFoundError:
        pass
    return Path.home() / "Documents"

# Carpeta raíz permitida. Se puede cambiar con la variable de entorno DOCS_DIR
DOCS_DIR = Path(os.getenv("DOCS_DIR", Path.home() / "Documentos")).resolve()
RAIZ_PERMITIDA = Path(os.getenv("RAIZ_PERMITIDA", Path.home())).resolve()   # límite máximo de acceso
MAX_CHARS = 12000                 # límite de texto que se pasa al modelo (contexto de un 7B)
EXTENSIONES = {".txt", ".md"}     # tipos de fichero permitidos


def _resolver(ruta: str, base: Path = None) -> Path:
    """Relativa -> dentro de base (Documentos). Absoluta o con ~ -> tal cual. Siempre dentro de RAIZ_PERMITIDA."""
    p = Path(ruta).expanduser()
    p = (p if p.is_absolute() else (base or DOCS_DIR) / p).resolve()
    if not p.is_relative_to(RAIZ_PERMITIDA):
        raise PermissionError(f"Ruta fuera de la zona permitida ({RAIZ_PERMITIDA})")
    return p


def _ruta_segura(ruta: str) -> Path:
    p = _resolver(ruta)
    if p.suffix.lower() not in EXTENSIONES:
        raise ValueError(f"Extensión no permitida. Solo: {', '.join(EXTENSIONES)}")
    return p


def listar_documentos(subcarpeta: str = "") -> str:
    base = (DOCS_DIR / subcarpeta).resolve()
    if not base.is_relative_to(DOCS_DIR) or not base.is_dir():
        return f"ERROR: carpeta no válida: {subcarpeta}"
    ficheros = [
        str(f.relative_to(DOCS_DIR))
        for f in base.rglob("*")
        if f.is_file() and f.suffix.lower() in EXTENSIONES
    ][:50]
    if not ficheros:
        return "No hay documentos .txt/.md en esa carpeta."
    return "Documentos encontrados (rutas relativas):\n" + "\n".join(ficheros)


def leer_fichero(ruta: str) -> str:
    try:
        p = _ruta_segura(ruta)
        if not p.exists():
            return f"ERROR: no existe el fichero '{ruta}'. Usa listar_documentos para ver los disponibles."
        try:
            texto = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            texto = p.read_text(encoding="latin-1")   # típico en .txt creados en Windows
        if len(texto) > MAX_CHARS:
            return (f"[AVISO: fichero truncado, se muestran {MAX_CHARS} de {len(texto)} caracteres]\n"
                    + texto[:MAX_CHARS])
        return texto
    except Exception as e:
        return f"ERROR: {e}"


def guardar_fichero(ruta: str, contenido: str, sobrescribir: bool = False) -> str:
    try:
        p = _ruta_segura(ruta)
        if p.exists() and not sobrescribir:
            return f"ERROR: '{ruta}' ya existe. Usa otro nombre o sobrescribir=true."
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(contenido, encoding="utf-8")
        return f"OK: guardado en {p}"
    except Exception as e:
        return f"ERROR: {e}"

def guardar_resumen(ruta_original: str, resumen: str, carpeta_destino: str = "") -> str:
    """Guarda <nombre>_resumen.txt en carpeta_destino (por defecto Documentos)."""
    try:
        carpeta = _resolver(carpeta_destino) if carpeta_destino else DOCS_DIR
        carpeta.mkdir(parents=True, exist_ok=True)
        nombre = Path(ruta_original).stem
        destino = carpeta / f"{nombre}_resumen.txt"
        n = 2
        while destino.exists():
            destino = carpeta / f"{nombre}_resumen_{n}.txt"
            n += 1
        destino.write_text(resumen, encoding="utf-8")
        return f"OK: resumen guardado en {destino}"
    except Exception as e:
        return f"ERROR: {e}"


TOOLS_FICHEROS = [
    {
        "type": "function",
        "function": {
            "name": "listar_documentos",
            "description": "Lista los documentos .txt/.md disponibles en la carpeta de documentos del usuario. "
                           "Úsala cuando no sepas la ruta exacta del fichero.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subcarpeta": {"type": "string", "description": "Subcarpeta opcional, p. ej. 'clase'"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "leer_fichero",
            "description": "Lee el contenido de un fichero de texto (.txt o .md) de los documentos del usuario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta": {"type": "string", "description": "Ruta relativa, p. ej. 'notas.txt' o 'clase/tema1.txt'"},
                },
                "required": ["ruta"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "guardar_fichero",
            "description": "Guarda texto en un fichero nuevo (.txt o .md) dentro de los documentos del usuario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta": {"type": "string", "description": "Ruta relativa del fichero nuevo, p. ej. 'notas_resumen.txt'"},
                    "contenido": {"type": "string", "description": "Texto a guardar"},
                    "sobrescribir": {"type": "boolean", "description": "true para sobrescribir si ya existe"},
                },
                "required": ["ruta", "contenido"],
            },
        },
    },
]

FUNCIONES_FICHEROS = {
    "listar_documentos": listar_documentos,
    "leer_fichero": leer_fichero,
    "guardar_fichero": guardar_fichero,
}

TOOLS_FICHEROS.append({
    "type": "function",
    "function": {
        "name": "guardar_resumen",
        "description": "Carpeta donde guardar el resumen SOLO si el usuario indica una"
                   "Ej.: '/home/zubiri/Escritorio' o '~/Descargas'. Si no la indica, déjalo vacío.",
        "parameters": {
            "type": "object",
            "properties": {
                "ruta_original": {"type": "string", "description": "Ruta del fichero que se ha resumido, p. ej. 'prueba.txt'"},
                "resumen": {"type": "string", "description": "Texto completo del resumen"},
            },
            "required": ["ruta_original", "resumen"],
        },
    },
})
FUNCIONES_FICHEROS["guardar_resumen"] = guardar_resumen