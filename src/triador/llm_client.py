"""Cliente isolado de comunicação com a API do Google Gemini."""

import logging
import time
from typing import Any, Callable, Dict, Optional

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


def _build_generation_config(config: AppConfig) -> Dict[str, Any]:
    gen_config: Dict[str, Any] = {
        "max_output_tokens": config.max_output_tokens,
    }
    if config.temperature is not None:
        gen_config["temperature"] = config.temperature
    if config.thinking_level is not None:
        gen_config["thinking_level"] = config.thinking_level
    return gen_config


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

    if status_code == 400:
        return ConfigurationError(
            "Parâmetro inválido na solicitação ao modelo. Verifique GEMINI_MODEL, LLM_THINKING_LEVEL e demais configurações.",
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
    logger: Optional[logging.Logger] = None,
) -> Any:
    """Executa a chamada ao modelo Gemini usando a configuração e o prompt preparados."""
    log = logger or logging.getLogger("triador")
    factory = client_factory or _default_client_factory
    client = factory(config.api_key)
    generation_config = _build_generation_config(config)

    started_at = time.monotonic()
    log.info(
        "Iniciando chamada ao LLM | model=%s max_output_tokens=%s timeout_s=%s",
        config.model,
        config.max_output_tokens,
        config.timeout_seconds,
    )

    try:
        response = client.interactions.create(
            model=config.model,
            input=prompt.user_prompt,
            system_instruction=prompt.system_instruction,
            generation_config=generation_config,
            timeout=config.timeout_seconds,
        )
        elapsed_ms = int((time.monotonic() - started_at) * 1000)
        log.info("Chamada ao LLM concluída | duration_ms=%d", elapsed_ms)
        return response
    except TriadorError:
        raise
    except Exception as exc:
        elapsed_ms = int((time.monotonic() - started_at) * 1000)
        mapped = _map_sdk_exception(exc, config.api_key)
        log.warning(
            "Falha na chamada ao LLM | error_type=%s detail=%s duration_ms=%d",
            type(mapped).__name__,
            mapped.detail,
            elapsed_ms,
        )
        raise mapped from exc
    finally:
        close_fn = getattr(client, "close", None)
        if callable(close_fn):
            try:
                close_fn()
            except Exception:
                pass
