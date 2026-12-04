"""Captura e validação da entrada textual do usuário."""

from typing import Callable, Optional

from .exceptions import EmptyInputError

MAX_INPUT_CHARS = 4000


def capture_user_input(
    cli_text: Optional[str] = None,
    input_fn: Callable[[str], str] = input,
) -> str:
    """Obtém a mensagem do chamado via argumento ou prompt interativo e valida seu conteúdo."""
    if cli_text is not None:
        raw_text = cli_text
    else:
        try:
            raw_text = input_fn("Descreva o problema relatado pelo usuário: ")
        except EOFError as exc:
            raise EmptyInputError(
                "Nenhuma mensagem foi recebida pelo terminal. "
                "Informe o texto do chamado para realizar a triagem."
            ) from exc

    cleaned = raw_text.strip()
    if not cleaned:
        raise EmptyInputError(
            "Entrada vazia: descreva o problema do usuário antes de enviar para triagem."
        )

    if len(cleaned) > MAX_INPUT_CHARS:
        return cleaned[:MAX_INPUT_CHARS]

    return cleaned
