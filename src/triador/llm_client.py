"""Cliente isolado de comunicação com a API do Google Gemini."""

from typing import Any, Callable, Optional

from google import genai
import httpx2

from .config import AppConfig
from .exceptions import (
    CommunicationError,
    ConfigurationError,
    InvalidCredentialError,
    LLMTimeoutError,
    ServiceUnavailableError,
    TriadorError,
)
from .prompt_builder import TriagePrompt

ClientFactory = Callable[[str], Any]

_UNAVAILABLE_STATUS_CODES = {429, 500, 502, 503}
_TIMEOUT_STATUS_CODES = {408, 504}
_CREDENTIAL_STATUS_CODES = {401, 403}


def _default_client_factory(api_key: str) -> Any:
    return genai.Client(api_key=api_key)


def _redact_secret(text: str, secret: str) -> str:
    if secret and secret in text:
        return text.replace(secret, "[REDACTED]")
    return text


def _map_sdk_exception(exc: Exception, api_key: str) -> TriadorError:
    """Converte exceções do SDK ou transporte HTTP em erros de domínio amigáveis."""
    exc_name = type(exc).__name__
    raw_msg = _redact_secret(str(exc), api_key)
    status_code = getattr(exc, "status_code", None)

    if status_code is None and hasattr(exc, "code") and isinstance(getattr(exc, "code"), int):
        status_code = getattr(exc, "code")

    if isinstance(exc, (TimeoutError, httpx2.TimeoutException)) or "Timeout" in exc_name:
        return LLMTimeoutError(
            "Tempo esgotado ao aguardar resposta do serviço de LLM. "
            "Tente novamente ou aumente LLM_TIMEOUT_SECONDS.",
            detail=exc_name,
        )

    if status_code in _CREDENTIAL_STATUS_CODES or (
        status_code == 400 and ("API_KEY_INVALID" in raw_msg or "API key not valid" in raw_msg)
    ):
        return InvalidCredentialError(
            "Credencial inválida ou sem permissão: verifique o valor de GEMINI_API_KEY no arquivo .env.",
            detail=f"HTTP {status_code}",
        )

    if status_code in _TIMEOUT_STATUS_CODES:
        return LLMTimeoutError(
            "O serviço de LLM demorou além do esperado para responder. Tente novamente em instantes.",
            detail=f"HTTP {status_code}",
        )

    if status_code in _UNAVAILABLE_STATUS_CODES:
        return ServiceUnavailableError(
            "O serviço de LLM está temporariamente indisponível ou atingiu o limite de requisições. "
            "Tente novamente em alguns instantes.",
            detail=f"HTTP {status_code}",
        )

    if status_code == 404:
        return ConfigurationError(
            "Modelo configurado não encontrado na API. Verifique o valor de GEMINI_MODEL.",
            detail=f"HTTP {status_code}",
        )

    if isinstance(exc, (ConnectionError, OSError, httpx2.TransportError)) or "Connection" in exc_name:
        return CommunicationError(
            "Falha de comunicação com o serviço de LLM. Verifique sua conexão com a internet.",
            detail=exc_name,
        )

    return CommunicationError(
        "Não foi possível concluir a chamada ao serviço de LLM devido a um erro inesperado de comunicação.",
        detail=f"{exc_name} (status={status_code})",
    )


def call_gemini_triage(
    config: AppConfig,
    prompt: TriagePrompt,
    client_factory: Optional[ClientFactory] = None,
) -> Any:
    """Executa a chamada ao modelo Gemini usando a configuração e o prompt preparados."""
    factory = client_factory or _default_client_factory
    client = factory(config.api_key)

    try:
        return client.interactions.create(
            model=config.model,
            input=prompt.user_prompt,
            system_instruction=prompt.system_instruction,
            generation_config={"max_output_tokens": config.max_output_tokens},
            timeout=config.timeout_seconds,
        )
    except TriadorError:
        raise
    except Exception as exc:
        raise _map_sdk_exception(exc, config.api_key) from exc
    finally:
        close_fn = getattr(client, "close", None)
        if callable(close_fn):
            try:
                close_fn()
            except Exception:
                pass
