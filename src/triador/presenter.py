"""Apresentação formatada do resultado da triagem e das mensagens de erro."""

import sys
from typing import Optional, TextIO

from .exceptions import TriadorError
from .response_parser import TriageResult


def present_result(result: TriageResult, stream: Optional[TextIO] = None) -> None:
    """Exibe o resultado formatado da triagem no terminal."""
    target = stream if stream is not None else sys.stdout
    print("\n=== Resultado da Triagem ===", file=target)
    print(result.content, file=target)
    if result.truncated:
        print(
            "\n[Aviso] A resposta foi interrompida pelo limite de tokens (aumente --max-tokens ou LLM_MAX_OUTPUT_TOKENS).",
            file=target,
        )
    if result.total_tokens is not None:
        print(f"\n[Tokens totais: {result.total_tokens}]", file=target)


def present_error(error: TriadorError, stream: Optional[TextIO] = None) -> None:
    """Exibe uma mensagem de erro clara para o usuário sem detalhes sensíveis."""
    target = stream if stream is not None else sys.stderr
    print(f"\n[Erro] {error.user_message}", file=target)
