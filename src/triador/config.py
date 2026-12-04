"""Carregamento e validação de configurações a partir do ambiente."""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

from .exceptions import ConfigurationError, MissingCredentialError

DEFAULT_MODEL = "gemini-4-hydrogen"
DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_MAX_OUTPUT_TOKENS = 400


@dataclass(frozen=True)
class AppConfig:
    """Configuração validada para execução do triador."""

    api_key: str
    model: str = DEFAULT_MODEL
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS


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


def load_config(env_file: Optional[Path] = None) -> AppConfig:
    """Carrega variáveis de ambiente e valida credencial e parâmetros de execução."""
    load_dotenv(dotenv_path=env_file, override=False)

    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise MissingCredentialError(
            "Credencial ausente: defina a variável de ambiente GEMINI_API_KEY "
            "(por exemplo, no arquivo .env) antes de executar a aplicação."
        )

    model = (os.getenv("GEMINI_MODEL") or DEFAULT_MODEL).strip()
    if not model:
        raise ConfigurationError(
            "Configuração inválida: 'GEMINI_MODEL' não pode ficar vazio."
        )

    raw_timeout = (os.getenv("LLM_TIMEOUT_SECONDS") or str(DEFAULT_TIMEOUT_SECONDS)).strip()
    timeout_seconds = _parse_positive_float(raw_timeout, "LLM_TIMEOUT_SECONDS")

    raw_max_tokens = (os.getenv("LLM_MAX_OUTPUT_TOKENS") or str(DEFAULT_MAX_OUTPUT_TOKENS)).strip()
    max_output_tokens = _parse_positive_int(raw_max_tokens, "LLM_MAX_OUTPUT_TOKENS")

    return AppConfig(
        api_key=api_key,
        model=model,
        timeout_seconds=timeout_seconds,
        max_output_tokens=max_output_tokens,
    )
