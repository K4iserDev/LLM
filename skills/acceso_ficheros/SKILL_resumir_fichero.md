---
name: resumir_fichero
description: Leer un fichero de texto de los documentos del usuario, resumirlo y guardar el resumen como un fichero nuevo.
---
# Skill: resumir un fichero local

Usa esta skill cuando el usuario pida resumir un documento, fichero o archivo .txt/.md de su ordenador.

## Pasos

1. [ ] Si el usuario no da la ruta exacta, llama a `listar_documentos` y elige el fichero que encaje con lo que pide. Si hay varios candidatos, pregunta al usuario cuál.
2. [ ] Llama a `leer_fichero` con la ruta.


    - [ ] Si devuelve `ERROR`, explícaselo al usuario y no inventes contenido.
    - [ ] Si devuelve `[AVISO: fichero truncado...]`, resume lo leído e indica que el resumen es parcial.
3. [ ] Escribe el resumen con este formato, en el mismo idioma que el documento salvo que el usuario pida otro:


    ```
    RESUMEN: <nombre del fichero>

    Idea principal:
    <1-2 frases>

    Puntos clave:
    - <punto 1>
    - <punto 2>
    - ... (entre 3 y 7 puntos)

    Conclusión:
    <1-2 frases>
    ```
4. [ ] Reglas del resumen:


    - [ ] Usa solo información del fichero. No añadas datos externos ni opiniones.
    - [ ] Conserva cifras, fechas y nombres propios tal cual aparecen.
    - [ ] Longitud orientativa: como máximo un 20 % del texto original.
5. [ ] Llama SIEMPRE a `guardar_resumen` con la ruta del fichero original y el resumen.

    - [ ] Si el usuario indicó dónde guardarlo, pásalo en `carpeta_destino`.
    - [ ] Si no indicó nada, no pases `carpeta_destino` (se guarda en Documentos).
5. [ ] Responde al usuario con el resumen y la ruta donde se ha guardado.
