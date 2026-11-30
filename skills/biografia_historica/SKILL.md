
---
name: biografia-historica
description: Consulta la biografía de un personaje histórico y la presenta como un resumen breve seguido de una cronología de sus eventos más destacados, ordenados por fecha. Úsala cuando el usuario pregunte quién fue alguien, pida su biografía o su vida.
---
# Biografía de un personaje histórico

## Pasos (OBLIGATORIOS, en este orden)

1. Identifica el nombre del personaje y el idioma del usuario (`es`, `eu`, `en`...).
2. **Tu siguiente acción debe ser llamar a `buscar_wikipedia`** con el nombre del personaje.
   No escribas nada al usuario todavía.
   - Si hay varios candidatos (p. ej. "Felipe II"), elige el que encaje con la pregunta.
3. **Después llama a `resumen_wikipedia`** con el título exacto que te devolvió la búsqueda.
4. Solo cuando tengas el resultado de `resumen_wikipedia`, redacta la respuesta con el
   formato de abajo. El resumen debe salir de lo que dice Wikipedia.

⚠️ Está PROHIBIDO responder sin haber llamado antes a `buscar_wikipedia` y `resumen_wikipedia`.

## Formato de respuesta

### 📜 <Nombre completo></nombre> (<año nacimiento> – <año muerte>)

**Resumen:** <MÁXIMO 3 frases cortas, con tus palabras: quién fue, época y por qué es importante. No copies el texto de Wikipedia entero: resúmelo.>

**Eventos destacados:**

-  – <evento en 10 palabras como máximo>
-  – <evento en 10 palabras como máximo>
- ...

## Reglas

- Los eventos van **en orden cronológico**, del más antiguo al más reciente.
- Cada evento: **10 palabras como máximo** (sin contar la fecha). Cuéntalas.
  Si te pasas, recórtalo: ❌ "Gana el Premio Nobel de Física junto a Pierre Curie y Henri Becquerel" (12)
  → ✅ "Gana el Nobel de Física con Pierre Curie y Becquerel" (9).
- Entre **5 y 8 eventos**: el nacimiento, los hitos principales y la muerte.
- Fecha lo más precisa posible: `12 oct 1492` si se sabe, si no solo el año. Para antes de Cristo usa `a. C.` (p. ej. `44 a. C.`).
- Primero usa los datos de Wikipedia. Si añades un evento que no sale en el resumen, que sea un hecho conocido y seguro. **No te inventes fechas**: si dudas, pon `c. 1520` (aproximado) o no lo incluyas.
- Si la tool falla o no encuentra el personaje, dilo y no inventes la biografía.
- Responde en el idioma del usuario.

## Ejemplo (SOLO para ver el formato; no copies estos datos, usa los de Wikipedia)

### 📜 Cristóbal Colón (1451 – 1506)

**Resumen:** Navegante genovés al servicio de la Corona de Castilla. En 1492 llegó a América buscando una ruta hacia Asia por el oeste. Hizo cuatro viajes al Nuevo Mundo, y con ellos empezó la colonización europea del continente.

**Eventos destacados:**

- **1451** – Nace en Génova, República de Génova
- **17 abr 1492** – Firma las Capitulaciones de Santa Fe con los Reyes Católicos
- **3 ago 1492** – Zarpa del puerto de Palos con tres naves
- **12 oct 1492** – Llega a Guanahaní, en las Bahamas
- **1493** – Inicia su segundo viaje con diecisiete barcos
- **1500** – Es arrestado y enviado preso a España
- **1502** – Emprende su cuarto y último viaje
- **20 may 1506** – Muere en Valladolid
