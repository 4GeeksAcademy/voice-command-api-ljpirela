from fastapi import APIRouter, HTTPException, Request, status
from starlette.datastructures import UploadFile

from src.app.schemas.voice import TranscribeFlowResponse
from src.app.services.executor_service import execute_instruction
from src.app.services.instruction_service import get_instruction
from src.app.services.transcription_service import transcribe_audio
from src.app.utils.language import normalize_transcription_language

router = APIRouter(tags=["transcribe"])


@router.get("/")
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/transcribe", response_model=TranscribeFlowResponse)
async def transcribe_and_run_flow(request: Request) -> TranscribeFlowResponse:
    content_type = request.headers.get("content-type", "")

    # 1A. Llegó AUDIO (grabación del micrófono)
    if content_type.startswith("multipart/form-data"):
        form = await request.form()
        audio = form.get("file")
        if not isinstance(audio, UploadFile):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Falta el archivo de audio en el campo 'file'.",
            )
        audio_bytes = await audio.read()
        language = normalize_transcription_language(form.get("language"))
        transcription = transcribe_audio(audio.filename or "command.webm", audio_bytes, language)

    # 1B. Llegó TEXTO (transcripción manual en JSON)
    else:
        try:
            body = await request.json()
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Envía audio (multipart/form-data) o JSON con 'transcription'.",
            )
        transcription = str(body.get("transcription", "")).strip()
        if not transcription:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Falta el campo 'transcription'.",
            )

    # 2. Texto -> instrucción (reutilizamos la lógica de /instruction)
    instruction = get_instruction(transcription)

    # 3. Instrucción -> acción real sobre las tareas
    result = execute_instruction(instruction)

    # 4. Devolvemos las tres cosas al frontend
    return TranscribeFlowResponse(
        transcription=transcription,
        instruction=instruction,
        result=result,
    )