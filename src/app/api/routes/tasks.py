from fastapi import APIRouter, HTTPException, status

from src.app.schemas.voice import Task, TaskCreate, TaskReplace, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])

# "Base de datos" en memoria: se reinicia cada vez que el servidor se reinicia
tasks: list[dict] = []
next_id = 1  # contador para que los IDs nunca se repitan


def find_task(task_id: int) -> dict:
    for task in tasks:
        if task["id"] == task_id:
            return task
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no encontrada")


@router.get("", response_model=list[Task])
def get_tasks() -> list[dict]:
    return tasks


@router.post("", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate) -> dict:
    global next_id
    new_task = {"id": next_id, "title": payload.title, "done": payload.done}
    tasks.append(new_task)
    next_id += 1
    return new_task


@router.put("/{task_id}", response_model=Task)
def replace_task(task_id: int, payload: TaskReplace) -> dict:
    task = find_task(task_id)
    task["title"] = payload.title
    task["done"] = payload.done
    return task


@router.patch("/{task_id}", response_model=Task)
def update_task(task_id: int, payload: TaskUpdate) -> dict:
    task = find_task(task_id)
    changes = payload.model_dump(exclude_unset=True)  # solo los campos enviados
    task.update(changes)
    return task


@router.delete("/{task_id}")
def delete_task(task_id: int) -> dict[str, str]:
    task = find_task(task_id)
    tasks.remove(task)
    return {"detail": f"Tarea {task_id} eliminada"}