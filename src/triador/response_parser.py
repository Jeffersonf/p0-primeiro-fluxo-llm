"""Tratamento e validação da resposta retornada pelo modelo."""

from dataclasses import dataclass
from typing import Any, Optional

from .exceptions import UnexpectedResponseError


@dataclass(frozen=True)
class TriageResult:
    """Resultado processado da triagem pronta para exibição."""

    content: str
    interaction_id: Optional[str] = None
    total_tokens: Optional[int] = None
    truncated: bool = False


def parse_triage_response(interaction: Any) -> TriageResult:
    """Extrai e valida o conteúdo textual retornado pela API de Interactions."""
    if interaction is None:
        raise UnexpectedResponseError(
            "O modelo retornou uma resposta nula. Tente executar novamente."
        )

    status = getattr(interaction, "status", None)
    if status == "failed":
        raise UnexpectedResponseError(
            "A execução da solicitação falhou no serviço de LLM antes de gerar uma resposta."
        )

    output_text = getattr(interaction, "output_text", None)
    if not isinstance(output_text, str) or not output_text.strip():
        raise UnexpectedResponseError(
            "O modelo retornou uma resposta vazia ou em formato inesperado."
        )

    usage = getattr(interaction, "usage", None)
    total_tokens = getattr(usage, "total_tokens", None) if usage is not None else None
    interaction_id = getattr(interaction, "id", None)

    return TriageResult(
        content=output_text.strip(),
        interaction_id=interaction_id,
        total_tokens=total_tokens,
        truncated=(status == "incomplete"),
    )
