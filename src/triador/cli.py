"""Orquestração do fluxo principal da aplicação via linha de comando."""

from typing import Optional, Sequence

from .config import load_config
from .exceptions import TriadorError
from .input_handler import capture_user_input
from .llm_client import call_gemini_triage
from .presenter import present_error, present_result
from .prompt_builder import build_triage_prompt
from .response_parser import parse_triage_response


def run_cli(argv: Optional[Sequence[str]] = None) -> int:
    """Executa o fluxo completo de triagem e retorna o código de saída do processo."""
    cli_text = " ".join(argv) if argv else None

    try:
        config = load_config()
        ticket_message = capture_user_input(cli_text=cli_text)
        prompt = build_triage_prompt(ticket_message)
        raw_interaction = call_gemini_triage(config=config, prompt=prompt)
        result = parse_triage_response(raw_interaction)
        present_result(result)
        return 0
    except TriadorError as exc:
        present_error(exc)
        return exc.exit_code
