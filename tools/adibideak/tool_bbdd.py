"""
Tools de base de datos (SQLite) para usar con la API de OpenAI contra un
servidor local (Ollama, Colibri o cualquier servidor compatible con OpenAI).

Dos tools:
  1. describir_bd()            -> tablas, columnas, claves, nº de filas y ejemplos
  2. ejecutar_consulta(sql)    -> ejecuta una consulta SELECT en SOLO LECTURA

Si no existe la BD, se crea una de ejemplo (trenes, billetes, clientes).

Requisitos:
    pip install openai
    ollama pull qwen2.5        # el modelo TIENE que soportar tools
"""

import json
import os
import random
import sqlite3
import time
from datetime import date, timedelta

from openai import OpenAI

# --- Configuración -------------------------------------------------------------
client = OpenAI(
    base_url="http://localhost:11434/v1",  # Ollama. Para Colibri, pon su URL/puerto
    api_key="no-hace-falta",
)
MODELO = "qwen2.5"

RUTA_BD = "trenes.db"
MAX_FILAS = 50          # máximo de filas que se devuelven al modelo
MAX_SEGUNDOS = 5        # tiempo máximo por consulta
MAX_SECONDS_TXT = f"el tiempo máximo de {MAX_SEGUNDOS} s; simplifícala o añade LIMIT"


# --- Conexión en solo lectura ----------------------------------------------------
def conectar_solo_lectura() -> sqlite3.Connection:
    """Abre la BD en modo solo lectura: aunque el modelo intente un DELETE, fallará."""
    if not os.path.exists(RUTA_BD):
        raise FileNotFoundError(f"No existe la base de datos '{RUTA_BD}'")
    conn = sqlite3.connect(f"file:{RUTA_BD}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only = ON")  # segunda barrera
    return conn


# --- Tool 1: analizar la estructura de la BD -------------------------------------
def describir_bd(filas_ejemplo: int = 3) -> dict:
    """Devuelve el esquema completo: tablas, columnas, claves ajenas, nº de filas y ejemplos."""
    try:
        conn = conectar_solo_lectura()
    except FileNotFoundError as e:
        return {"error": str(e)}

    with conn:
        tablas = [
            fila[0]
            for fila in conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]

        esquema = {}
        for tabla in tablas:
            columnas = [
                {
                    "nombre": c[1],
                    "tipo": c[2],
                    "no_nulo": bool(c[3]),
                    "clave_primaria": bool(c[5]),
                }
                for c in conn.execute(f'PRAGMA table_info("{tabla}")')
            ]
            claves_ajenas = [
                {"columna": fk[3], "referencia": f"{fk[2]}.{fk[4]}"}
                for fk in conn.execute(f'PRAGMA foreign_key_list("{tabla}")')
            ]
            n_filas = conn.execute(f'SELECT COUNT(*) FROM "{tabla}"').fetchone()[0]

            cur = conn.execute(f'SELECT * FROM "{tabla}" LIMIT ?', (filas_ejemplo,))
            nombres = [d[0] for d in cur.description]
            ejemplos = [dict(zip(nombres, f)) for f in cur.fetchall()]

            esquema[tabla] = {
                "columnas": columnas,
                "claves_ajenas": claves_ajenas,
                "num_filas": n_filas,
                "ejemplos": ejemplos,
            }

    conn.close()
    return {"motor": "SQLite", "tablas": esquema}


# --- Tool 2: ejecutar consultas ----------------------------------------------------
def ejecutar_consulta(sql: str) -> dict:
    """Ejecuta UNA consulta SELECT (o WITH ... SELECT) y devuelve las filas."""
    sql_limpio = sql.strip().rstrip(";").strip()

    # Filtro sencillo: solo lecturas y una única sentencia
    primera_palabra = sql_limpio.split(maxsplit=1)[0].upper() if sql_limpio else ""
    if primera_palabra not in ("SELECT", "WITH"):
        return {"error": "Solo se permiten consultas SELECT (o WITH ... SELECT)."}
    if ";" in sql_limpio:
        return {"error": "Solo se permite una sentencia por llamada."}

    try:
        conn = conectar_solo_lectura()
    except FileNotFoundError as e:
        return {"error": str(e)}

    # Cortar consultas que tarden demasiado
    inicio = time.monotonic()
    conn.set_progress_handler(
        lambda: 1 if time.monotonic() - inicio > MAX_SEGUNDOS else 0, 10_000
    )

    try:
        cur = conn.execute(sql_limpio)
        columnas = [d[0] for d in cur.description]
        filas = cur.fetchmany(MAX_FILAS + 1)
    except sqlite3.OperationalError as e:
        if "interrupted" in str(e):
            return {"error": f"La consulta ha superado {MAX_SECONDS_TXT}.", "sql": sql_limpio}
        return {"error": f"Error de SQL: {e}", "sql": sql_limpio}
    except sqlite3.Error as e:
        # El error vuelve al modelo para que corrija su SQL
        return {"error": f"Error de SQL: {e}", "sql": sql_limpio}
    finally:
        conn.close()

    truncado = len(filas) > MAX_FILAS
    return {
        "columnas": columnas,
        "filas": [list(f) for f in filas[:MAX_FILAS]],
        "num_filas_devueltas": min(len(filas), MAX_FILAS),
        "truncado": truncado,
        **({"aviso": f"Hay más de {MAX_FILAS} filas; usa LIMIT, WHERE o agregaciones."}
           if truncado else {}),
    }


# --- Descripción de las tools para el modelo ---------------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "describir_bd",
            "description": "Analiza la base de datos y devuelve sus tablas, columnas, tipos, "
                           "claves primarias y ajenas, número de filas y filas de ejemplo. "
                           "Úsala SIEMPRE antes de escribir una consulta.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filas_ejemplo": {
                        "type": "integer",
                        "description": "Filas de ejemplo por tabla (por defecto 3)",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ejecutar_consulta",
            "description": "Ejecuta una consulta SQL de solo lectura (SELECT) sobre la base "
                           "de datos SQLite y devuelve las columnas y filas resultantes. "
                           f"Devuelve como máximo {MAX_FILAS} filas.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": "Una única sentencia SELECT en dialecto SQLite",
                    }
                },
                "required": ["sql"],
            },
        },
    },
]

FUNCIONES = {
    "describir_bd": describir_bd,
    "ejecutar_consulta": ejecutar_consulta,
}


# --- Bucle de conversación -----------------------------------------------------------
SISTEMA = (
    "Eres un analista de datos. Respondes preguntas sobre una base de datos SQLite. "
    "Primero llama a describir_bd para conocer las tablas. Después usa ejecutar_consulta "
    "con SQL válido de SQLite. Si una consulta da error, corrígela y vuelve a intentarlo. "
    "No inventes datos: responde solo con lo que devuelvan las consultas."
)


def preguntar(pregunta: str, max_pasos: int = 8) -> str:
    mensajes = [
        {"role": "system", "content": SISTEMA},
        {"role": "user", "content": pregunta},
    ]

    for _ in range(max_pasos):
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
                "content": json.dumps(resultado, ensure_ascii=False, default=str),
            })

    return "No he podido terminar la respuesta (demasiados pasos)."


# --- BD de ejemplo ----------------------------------------------------------------------
def crear_bd_demo(ruta: str = RUTA_BD) -> None:
    """Crea una BD de ejemplo con trenes, clientes y billetes."""
    random.seed(42)
    conn = sqlite3.connect(ruta)
    conn.executescript("""
        DROP TABLE IF EXISTS billetes;
        DROP TABLE IF EXISTS trenes;
        DROP TABLE IF EXISTS clientes;

        CREATE TABLE trenes (
            id        INTEGER PRIMARY KEY,
            codigo    TEXT NOT NULL,
            tipo      TEXT NOT NULL,          -- AVE, Alvia, Regional...
            origen    TEXT NOT NULL,
            destino   TEXT NOT NULL,
            plazas    INTEGER NOT NULL
        );
        CREATE TABLE clientes (
            id        INTEGER PRIMARY KEY,
            nombre    TEXT NOT NULL,
            ciudad    TEXT,
            fecha_alta TEXT
        );
        CREATE TABLE billetes (
            id         INTEGER PRIMARY KEY,
            cliente_id INTEGER NOT NULL REFERENCES clientes(id),
            tren_id    INTEGER NOT NULL REFERENCES trenes(id),
            fecha_viaje TEXT NOT NULL,
            clase      TEXT NOT NULL,         -- Turista, Preferente
            precio     REAL NOT NULL
        );
    """)

    rutas = [
        ("AVE", "Madrid", "Barcelona", 350), ("AVE", "Madrid", "Sevilla", 320),
        ("Alvia", "Bilbao", "Madrid", 260), ("Alvia", "Donostia", "Madrid", 260),
        ("Regional", "Bilbao", "Vitoria-Gasteiz", 180), ("Regional", "Donostia", "Irun", 150),
        ("AVE", "Madrid", "Valencia", 300), ("Alvia", "Vitoria-Gasteiz", "Barcelona", 240),
    ]
    trenes = [(i + 1, f"{t[:2].upper()}{1000 + i}", t, o, d, p)
              for i, (t, o, d, p) in enumerate(rutas)]
    conn.executemany("INSERT INTO trenes VALUES (?,?,?,?,?,?)", trenes)

    nombres = ["Ane", "Jon", "Miren", "Iker", "Lucía", "Mikel", "Laura", "Unai",
               "Sara", "Aitor", "Nerea", "Pablo", "Leire", "Carlos", "Maite"]
    ciudades = ["Bilbao", "Donostia", "Vitoria-Gasteiz", "Madrid", "Barcelona", "Sevilla"]
    hoy = date.today()
    clientes = [(i + 1, n, random.choice(ciudades),
                 str(hoy - timedelta(days=random.randint(30, 900))))
                for i, n in enumerate(nombres)]
    conn.executemany("INSERT INTO clientes VALUES (?,?,?,?)", clientes)

    precio_base = {"AVE": 60, "Alvia": 45, "Regional": 12}
    billetes = []
    for i in range(400):
        tren = random.choice(trenes)
        clase = random.choices(["Turista", "Preferente"], weights=[4, 1])[0]
        precio = precio_base[tren[2]] * (1.6 if clase == "Preferente" else 1)
        precio = round(precio * random.uniform(0.7, 1.4), 2)
        fecha = str(hoy - timedelta(days=random.randint(-30, 90)))
        billetes.append((i + 1, random.randint(1, len(clientes)), tren[0], fecha, clase, precio))
    conn.executemany("INSERT INTO billetes VALUES (?,?,?,?,?,?)", billetes)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    if not os.path.exists(RUTA_BD):
        crear_bd_demo()
        print(f"Creada BD de ejemplo: {RUTA_BD}")

    # Probar las funciones directamente, sin LLM
    print(json.dumps(describir_bd(1), indent=2, ensure_ascii=False)[:1500], "...\n")
    print(ejecutar_consulta("SELECT tipo, COUNT(*) AS n FROM trenes GROUP BY tipo"))
    print(ejecutar_consulta("DELETE FROM billetes"))  # debe rechazarse

    # Probar con el LLM
    print(preguntar("¿Qué tren ha generado más ingresos y cuánto?"))
    print(preguntar("¿Cuántos billetes en Preferente ha comprado cada cliente de Bilbao?"))