def preguntar(pregunta: str) -> str:
    mensajes = [
        {"role": "system", "content": "Eres un asistente útil. Responde en español."},
        {"role": "user", "content": pregunta},
    ]

    while True:
        respuesta = client.chat.completions.create(
            model=MODELO, messages=mensajes, tools=TOOLS
        )
        msg = respuesta.choices[0].message

        # Si el modelo no pide ninguna tool, ya tenemos la respuesta final
        if not msg.tool_calls:
            return msg.content

        # Guardar el mensaje del asistente (con sus tool_calls) en el historial
        mensajes.append(msg)

        # Ejecutar cada tool pedida y devolver el resultado al modelo
        for llamada in msg.tool_calls:
            nombre = llamada.function.name
            args = json.loads(llamada.function.arguments)
            print(f"  [tool] {nombre}({args})")

            resultado = FUNCIONES[nombre](**args)

            mensajes.append(
                {
                    "role": "tool",
                    "tool_call_id": llamada.id,
                    "content": json.dumps(resultado, ensure_ascii=False),
                }
            )
        # Vuelve al while: el modelo lee los resultados y redacta la respuesta


if __name__ == "__main__":
    print(preguntar("¿Qué tiempo hace hoy en Donostia? ¿Necesito paraguas?"))