import json

from fastapi import HTTPException, status
from groq import Groq

from src.app.api.routes.tasks import tasks
from src.app.core.config import get_settings
from src.app.schemas.voice import InstructionPayload

SYSTEM_PROMPT = """Eres un enrutador de comandos para una API de lista de tareas.
Recibes la lista actual de tareas y un comando de voz del usuario.
Tu única tarea es decidir qué endpoint llamar y con qué parámetros.

Responde ÚNICAMENTE con un objeto JSON con esta forma exacta:
{"endpoint": "...", "method": "...", "params": {...}}

Endpoints disponibles:
- GET    /tasks             -> listar tareas. params: {}
- POST   /tasks             -> crear tarea. params: {"title": "..."}
- PUT    /tasks/{id}        -> reemplazar tarea. params: {"title": "...", "done": true|false}
- PATCH  /tasks/{id}        -> completar o renombrar. params: {"done": true} y/o {"title": "..."}
- DELETE /tasks/{id}        -> eliminar tarea. params: {}

Reglas:
- Para PUT, PATCH y DELETE, busca el id en la lista de tareas actuales y ponlo en el endpoint (ej: "/tasks/3").
- El título debe ser corto, sin palabras como "añade" o "a mi lista", y en el idioma del usuario.
- Si no entiendes el comando o la tarea no existe, responde {"endpoint": "/tasks", "method": "GET", "params": {}}.
- Nunca escribas texto fuera del JSON.

Ejemplos:
Comando: "añade comprar leche a mi lista"
{"endpoint": "/tasks", "method": "POST", "params": {"title": "Comprar leche"}}

Comando: "¿qué tengo pendiente?"
{"endpoint": "/tasks", "method": "GET", "params": {}}

Tareas: [{"id": 2, "title": "Comprar leche", "done": false}]
Comando: "ya compré la leche"
{"endpoint": "/tasks/2", "method": "PATCH", "params": {"done": true}}

Tareas: [{"id": 2, "title": "Comprar leche", "done": false}]
Comando: "borra comprar leche"
{"endpoint": "/tasks/2", "method": "DELETE", "params": {}}
"""


def get_instruction(transcription: str) -> InstructionPayload:
    settings = get_settings()
    client = Groq(api_key=settings.groq_api_key, timeout=settings.request_timeout_seconds)

    # Le damos al LLM las tareas actuales para que pueda encontrar los IDs
    user_message = (
        f"Tareas actuales: {json.dumps(tasks, ensure_ascii=False)}\n"
        f"Comando: {transcription}"
    )

    try:
        completion = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            temperature=0,  # respuestas consistentes, sin "creatividad"
            response_format={"type": "json_object"},  # obliga a Groq a devolver JSON
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Error al llamar a Groq: {exc}",
        ) from exc

    content = completion.choices[0].message.content

    try:
        data = json.loads(content)  # texto -> diccionario de Python
        return InstructionPayload(**data)  # Pydantic verifica endpoint, method y params
    except (json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"El LLM no devolvió un JSON válido: {content}",
        ) from exc