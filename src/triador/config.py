"""Carregamento e validação de configurações via ambiente e parâmetros CLI."""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Any, Mapping, Optional

from dotenv import load_dotenv

from .exceptions import ConfigurationError, MissingCredentialError

DEFAULT_MODEL = "gemini-4-hydrogen"
DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_MAX_OUTPUT_TOKENS = 1200
DEFAULT_TEMPERATURE = 0.2
DEFAULT_THINKING_LEVEL = "low"
DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_LOG_FILE = "logs/triador.log"

VALID_THINKING_LEVELS = {"minimal", "low", "medium", "high", "xhigh"}
VALID_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR"}


@dataclass(frozen=True)
class AppConfig:
    """Configuração validada para execução do triador."""

    api_key: str
    model: str = DEFAULT_MODEL
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS
    temperature: Optional[float] = DEFAULT_TEMPERATURE
    thinking_level: Optional[str] = DEFAULT_THINKING_LEVEL
    system_instruction: Optional[str] = None
    log_level: str = DEFAULT_LOG_LEVEL
    log_file: Optional[str] = DEFAULT_LOG_FILE
    log_to_console: bool = False


def _parse_positive_float(raw_value: str, var_name: str) -> float:
    try:
        parsed = float(raw_value)
    except ValueError as exc:
        raise ConfigurationError(
            f"Configuração inválida: '{var_name}' deve ser um número positivo.",
            detail=f"valor informado='{raw_value}'",
        ) from exc

    if parsed <= 0:
        raise ConfigurationError(
            f"Configuração inválida: '{var_name}' deve ser maior que zero.",
            detail=f"valor informado={parsed}",
        )
    return parsed


def _parse_temperature(raw_value: Optional[str]) -> Optional[float]:
    if raw_value is None or not raw_value.strip():
        return None
    try:
        parsed = float(raw_value.strip())
    except ValueError as exc:
        raise ConfigurationError(
            "Configuração inválida: 'LLM_TEMPERATURE' deve ser um número entre 0.0 e 2.0.",
            detail=f"valor informado='{raw_value}'",
        ) from exc

    if not 0.0 <= parsed <= 2.0:
        raise ConfigurationError(
            "Configuração inválida: 'LLM_TEMPERATURE' deve estar entre 0.0 e 2.0.",
            detail=f"valor informado={parsed}",
        )
    return parsed


def _parse_positive_int(raw_value: str, var_name: str) -> int:
    try:
        parsed = int(raw_value)
    except ValueError as exc:
        raise ConfigurationError(
            f"Configuração inválida: '{var_name}' deve ser um número inteiro positivo.",
            detail=f"valor informado='{raw_value}'",
        ) from exc

    if parsed <= 0:
        raise ConfigurationError(
            f"Configuração inválida: '{var_name}' deve ser maior que zero.",
            detail=f"valor informado={parsed}",
        )
    return parsed


def _parse_thinking_level(raw_value: Optional[str]) -> Optional[str]:
    if raw_value is None or not raw_value.strip():
        return None
    normalized = raw_value.strip().lower()
    if normalized not in VALID_THINKING_LEVELS:
        allowed = ", ".join(sorted(VALID_THINKING_LEVELS))
        raise ConfigurationError(
            f"Configuração inválida: 'LLM_THINKING_LEVEL' deve ser um de: {allowed}.",
            detail=f"valor informado='{raw_value}'",
        )
    return normalized


def _parse_bool(raw_value: Optional[str], default: bool = False) -> bool:
    if raw_value is None or not raw_value.strip():
        return default
    return raw_value.strip().lower() in {"1", "true", "sim", "yes", "on"}


def load_config(
    env_file: Optional[Path] = None,
    overrides: Optional[Mapping[str, Any]] = None,
) -> AppConfig:
    """Carrega variáveis de ambiente, aplica sobrescritas opcionais e valida os valores."""
    load_dotenv(dotenv_path=env_file, override=False)
    ov = overrides or {}

    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise MissingCredentialError(
            "Credencial ausente: defina a variável de ambiente GEMINI_API_KEY "
            "(por exemplo, no arquivo .env) antes de executar a aplicação."
        )

    raw_model = ov.get("model") if ov.get("model") is not None else os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    model = str(raw_model).strip()
    if not model:
        raise ConfigurationError(
            "Configuração inválida: 'GEMINI_MODEL' não pode ficar vazio."
        )

    raw_timeout = (
        str(ov["timeout_seconds"])
        if ov.get("timeout_seconds") is not None
        else (os.getenv("LLM_TIMEOUT_SECONDS") or str(DEFAULT_TIMEOUT_SECONDS)).strip()
    )
    timeout_seconds = _parse_positive_float(raw_timeout, "LLM_TIMEOUT_SECONDS")

    raw_max_tokens = (
        str(ov["max_output_tokens"])
        if ov.get("max_output_tokens") is not None
        else (os.getenv("LLM_MAX_OUTPUT_TOKENS") or str(DEFAULT_MAX_OUTPUT_TOKENS)).strip()
    )
    max_output_tokens = _parse_positive_int(raw_max_tokens, "LLM_MAX_OUTPUT_TOKENS")

    raw_temperature = (
        str(ov["temperature"])
        if ov.get("temperature") is not None
        else os.getenv("LLM_TEMPERATURE", str(DEFAULT_TEMPERATURE))
    )
    temperature = _parse_temperature(raw_temperature)

    raw_thinking = (
        str(ov["thinking_level"])
        if ov.get("thinking_level") is not None
        else os.getenv("LLM_THINKING_LEVEL", DEFAULT_THINKING_LEVEL)
    )
    thinking_level = _parse_thinking_level(raw_thinking)

    raw_system = ov.get("system_instruction") if ov.get("system_instruction") is not None else os.getenv("LLM_SYSTEM_INSTRUCTION")
    system_instruction = raw_system.strip() if isinstance(raw_system, str) and raw_system.strip() else None

    raw_log_level = (
        str(ov["log_level"])
        if ov.get("log_level") is not None
        else (os.getenv("LOG_LEVEL") or DEFAULT_LOG_LEVEL)
    ).strip().upper()
    if raw_log_level not in VALID_LOG_LEVELS:
        allowed_logs = ", ".join(sorted(VALID_LOG_LEVELS))
        raise ConfigurationError(
            f"Configuração inválida: 'LOG_LEVEL' deve ser um de: {allowed_logs}.",
            detail=f"valor informado='{raw_log_level}'",
        )

    raw_log_file = ov.get("log_file") if "log_file" in ov else os.getenv("LOG_FILE", DEFAULT_LOG_FILE)
    log_file = raw_log_file.strip() if isinstance(raw_log_file, str) and raw_log_file.strip() else None

    if "log_to_console" in ov and ov["log_to_console"] is not None:
        log_to_console = bool(ov["log_to_console"])
    else:
        log_to_console = _parse_bool(os.getenv("LOG_TO_CONSOLE"), default=False)

    return AppConfig(
        api_key=api_key,
        model=model,
        timeout_seconds=timeout_seconds,
        max_output_tokens=max_output_tokens,
        temperature=temperature,
        thinking_level=thinking_level,
        system_instruction=system_instruction,
        log_level=raw_log_level,
        log_file=log_file,
        log_to_console=log_to_console,
    )
