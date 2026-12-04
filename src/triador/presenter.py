"""Apresentação formatada do resultado da triagem e das mensagens de erro."""

import sys
from typing import TextIO

from .exceptions import TriadorError
from .response_parser import TriageResult


def present_result(result: TriageResult, stream: TextIO = sys.stdout) -> None:
    """Exibe o resultado formatado da triagem no terminal."""
    print("\n=== Resultado da Triagem ===", file=stream)
    print(result.content, file=stream)
    if result.total_tokens is not None:
        print(f"\n[Tokens totais: {result.total_tokens}]", file=stream)


def present_error(error: TriadorError, stream: TextIO = sys.stderr) -> None:
    """Exibe uma mensagem de erro clara para o usuário sem detalhes sensíveis."""
    print(f"\n[Erro] {error.user_message}", file=stream)
