# # 🎙️ Voice Command API: Habla con tu lista de tareas

## 🎥 Demo

https://github.com/user-attachments/assets/65f9e3a8-dee1-47e4-ac15-722679f7358f



Backend en **FastAPI** que permite gestionar una lista de tareas **solo con la voz**.
El usuario habla, **Whisper** convierte el audio en texto, un **LLM de Groq** decide qué acción ejecutar y la API la realiza sobre una lista en memoria.

> Proyecto del programa de Ingeniería de IA de 4Geeks Academy.

---

## ⚙️ Cómo funciona

```
🎤 Audio ──► Whisper (speech-to-text) ──► LLM (texto → JSON de routing) ──► Ejecutor ──► Respuesta
```

1. El frontend graba hasta 20 s de audio y lo envía a `POST /transcribe`.
2. **Whisper** (`whisper-large-v3-turbo`) transcribe el audio a texto.
3. El **LLM** (`openai/gpt-oss-20b`) recibe el texto y las tareas actuales, y responde **solo** con un JSON:
   ```json
   { "endpoint": "/tasks", "method": "POST", "params": { "title": "Comprar leche" } }
   ```
4. El **ejecutor** valida ese JSON con Pydantic y llama al endpoint de tareas correspondiente.
5. La API devuelve la transcripción, la instrucción y el resultado.

No hay reglas manuales del tipo `if "añade" in text`: **todas las decisiones de routing las toma el LLM**.

---

## 🛠️ Stack

- **Python 3.11+**, **FastAPI**, **Uvicorn**
- **Pydantic** para la validación de entrada y salida
- **Groq SDK**: Whisper (audio) y GPT-OSS 20B (routing)
- **uv** para gestionar dependencias
- Frontend proporcionado por 4Geeks (Vite + TypeScript)

---

## 🚀 Instalación y uso

### 1. Clonar el repositorio

```bash
git clone https://github.com/ljpirela/voice-command-api
cd voice-command-api
```

### 2. Variables de entorno

```bash
cp .env.example .env
cp frontend/.env.example frontend/.env
```

Edita `.env` y agrega tu API key de [Groq](https://console.groq.com/keys):

| Variable | Descripción |
|---|---|
| `GROQ_API_KEY` | Tu API key de Groq (**nunca la subas al repo**) |
| `GROQ_MODEL` | Modelo LLM para el routing (`openai/gpt-oss-20b`) |
| `GROQ_TRANSCRIPTION_MODEL` | Modelo de speech-to-text (`whisper-large-v3-turbo`) |
| `ALLOWED_ORIGINS` | Orígenes permitidos por CORS, separados por comas |

### 3. Ejecutar el backend

```bash
uv sync
uv run uvicorn src.main:app --reload
```

Documentación interactiva: `http://127.0.0.1:8000/docs`

### 4. Ejecutar el frontend

```bash
cd frontend
npm install
npm run dev
```

> **En GitHub Codespaces:** pon el puerto 8000 como **Public**, usa su URL pública en `VITE_API_BASE_URL` (en `frontend/.env`) y agrega la URL del puerto 5173 a `ALLOWED_ORIGINS`.

---

## 📡 Endpoints

| Método | Ruta | Descripción | Éxito | Errores |
|---|---|---|---|---|
| `GET` | `/tasks` | Lista todas las tareas | 200 | — |
| `POST` | `/tasks` | Crea una tarea (`title`, `done` opcional) | 201 | 422 |
| `PUT` | `/tasks/{task_id}` | Reemplaza una tarea completa | 200 | 404, 422 |
| `PATCH` | `/tasks/{task_id}` | Actualiza `title` y/o `done` | 200 | 404, 422 |
| `DELETE` | `/tasks/{task_id}` | Elimina una tarea | 200 | 404 |
| `POST` | `/instruction` | Texto → JSON de routing (**no ejecuta**) | 200 | 422, 502 |
| `POST` | `/transcribe` | Audio o texto → transcribe, enruta y **ejecuta** | 200 | 400, 404, 422, 502 |

### Ejemplo: `POST /instruction`

```bash
curl -X POST http://127.0.0.1:8000/instruction \
  -H "Content-Type: application/json" \
  -d '{"transcription": "añade comprar leche a mi lista"}'
```

```json
{ "endpoint": "/tasks", "method": "POST", "params": { "title": "Comprar leche" } }
```

### Ejemplo: `POST /transcribe` (texto)

```bash
curl -X POST http://127.0.0.1:8000/transcribe \
  -H "Content-Type: application/json" \
  -d '{"transcription": "ya compré la leche"}'
```

```json
{
  "transcription": "ya compré la leche",
  "instruction": { "endpoint": "/tasks/1", "method": "PATCH", "params": { "done": true } },
  "result": { "id": 1, "title": "Comprar leche", "done": true }
}
```

---

## 🧠 Ingeniería de prompt

El system prompt (`src/app/services/instruction_service.py`) usa:

- **Rol definido:** el modelo actúa solo como enrutador de comandos.
- **Menú de endpoints:** con sus métodos y parámetros válidos.
- **Contexto:** se envían las tareas actuales para que el LLM encuentre el `id` correcto ("borra comprar leche" → `DELETE /tasks/2`).
- **Few-shot:** ejemplos de entrada y salida para cada tipo de acción.
- **JSON mode** (`response_format={"type": "json_object"}`) y `temperature=0` para respuestas consistentes.
- **Validación con Pydantic** de la respuesta del LLM: nunca se confía en datos externos.

---

## 📁 Estructura

```
src/app/
├── api/routes/
│   ├── tasks.py          # CRUD de tareas en memoria
│   ├── instruction.py    # POST /instruction
│   └── transcribe.py     # POST /transcribe
├── services/
│   ├── instruction_service.py    # Prompt + llamada al LLM
│   ├── transcription_service.py  # Audio → texto con Whisper
│   └── executor_service.py       # Ejecuta la instrucción del LLM
├── schemas/voice.py      # Modelos Pydantic
└── core/config.py        # Configuración desde .env
```

---

## ⚠️ Notas

- **Almacenamiento en memoria:** las tareas se pierden al reiniciar el servidor. Es el comportamiento esperado.
- El modelo `llama-3.1-8b-instant` de la plantilla original fue retirado por Groq en agosto de 2026, así que se reemplazó por `openai/gpt-oss-20b`.

---

Hecho por **Luis Pirela** ([@ljpirela](https://github.com/ljpirela)) · 4Geeks Academy
