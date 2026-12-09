from typing import Any

from fastapi import HTTPException, status
from pydantic import ValidationError

from src.app.api.routes import tasks as tasks_routes
from src.app.schemas.voice import InstructionPayload, TaskCreate, TaskReplace, TaskUpdate


def execute_instruction(instruction: InstructionPayload) -> Any:
    method = instruction.method.upper()
    params = instruction.params

    # Partimos el endpoint en pedazos: "/tasks/3" -> ["tasks", "3"]
    parts = instruction.endpoint.strip("/").split("/")

    if parts[0] != "tasks" or len(parts) > 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Endpoint desconocido: {instruction.endpoint}",
        )

    try:
        # Caso 1: endpoint sin ID -> "/tasks"
        if len(parts) == 1:
            if method == "GET":
                return tasks_routes.get_tasks()
            if method == "POST":
                return tasks_routes.create_task(TaskCreate(**params))

        # Caso 2: endpoint con ID -> "/tasks/3"
        else:
            task_id = int(parts[1])
            if method == "PUT":
                return tasks_routes.replace_task(task_id, TaskReplace(**params))
            if method == "PATCH":
                return tasks_routes.update_task(task_id, TaskUpdate(**params))
            if method == "DELETE":
                return tasks_routes.delete_task(task_id)

    except (ValidationError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Parámetros inválidos para {method} {instruction.endpoint}: {exc}",
        ) from exc

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Método {method} no permitido en {instruction.endpoint}",
    )