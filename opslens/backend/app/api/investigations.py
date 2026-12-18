import json

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, StreamingResponse

from app.config import Settings, get_settings
from app.llm.base import LLMProvider, ProviderError
from app.llm.provider import build_provider
from app.schemas.investigation import ErrorResponse, InvestigationRequest, InvestigationResult
from app.services.investigation_service import InvalidModelResponse, investigate, investigate_events

router = APIRouter(prefix="/api/v1")


def get_llm_provider(settings: Settings = Depends(get_settings)) -> LLMProvider:
    return build_provider(settings)


def _error(status: int, code: str, message: str) -> JSONResponse:
    body = ErrorResponse(error=code, message=message, retryable=True)
    return JSONResponse(status_code=status, content=body.model_dump())


@router.post(
    "/investigations",
    response_model=InvestigationResult,
    responses={502: {"model": ErrorResponse}, 504: {"model": ErrorResponse}},
)
async def create_investigation(req: InvestigationRequest, provider: LLMProvider = Depends(get_llm_provider)):
    try:
        return await investigate(req, provider)
    except ProviderError as e:
        if e.timeout:
            return _error(504, "provider_timeout", "The AI provider timed out. Please retry.")
        return _error(502, "provider_error", "The AI provider is unavailable. Please retry.")
    except InvalidModelResponse:
        return _error(502, "invalid_model_response", "The AI returned an unusable report. Please retry.")


@router.post("/investigations/stream")
async def create_investigation_stream(
    req: InvestigationRequest, provider: LLMProvider = Depends(get_llm_provider)
):
    async def events():
        try:
            async for event in investigate_events(req, provider):
                yield json.dumps(event, ensure_ascii=True) + "\n"
        except ProviderError as error:
            if error.timeout:
                body = {"type": "error", "error": "provider_timeout", "message": "The AI provider timed out. Please retry."}
            else:
                body = {"type": "error", "error": "provider_error", "message": "The AI provider is unavailable. Please retry."}
            yield json.dumps(body) + "\n"
        except InvalidModelResponse:
            body = {
                "type": "error",
                "error": "invalid_model_response",
                "message": "The AI returned an unusable report after one retry. Please retry.",
            }
            yield json.dumps(body) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")
