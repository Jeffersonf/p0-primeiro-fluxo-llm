"""Orquestração do fluxo principal da aplicação via linha de comando."""

import argparse
from typing import Any, Dict, Optional, Sequence

from .config import load_config
from .exceptions import TriadorError
from .input_handler import capture_user_input
from .llm_client import call_gemini_triage
from .logger import close_logger, configure_logger
from .presenter import present_error, present_result
from .prompt_builder import build_triage_prompt
from .response_parser import parse_triage_response


def build_arg_parser() -> argparse.ArgumentParser:
    """Constrói o parser de argumentos para permitir sobrescrita externa de parâmetros."""
    parser = argparse.ArgumentParser(
        prog="app.py",
        description="Triador de chamados de TI via terminal usando Google Gemini API.",
    )
    parser.add_argument(
        "mensagem",
        nargs="*",
        help="Texto do chamado (opcional; se omitido, solicita no terminal).",
    )
    parser.add_argument(
        "--model",
        help="Sobrescreve GEMINI_MODEL sem alterar o código.",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        dest="max_output_tokens",
        help="Sobrescreve LLM_MAX_OUTPUT_TOKENS.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        help="Sobrescreve LLM_TEMPERATURE (0.0 a 2.0).",
    )
    parser.add_argument(
        "--thinking-level",
        dest="thinking_level",
        help="Sobrescreve LLM_THINKING_LEVEL (minimal, low, medium, high, xhigh).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        dest="timeout_seconds",
        help="Sobrescreve LLM_TIMEOUT_SECONDS.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Exibe logs operacionais no console (sem segredos ou dados pessoais).",
    )
    return parser


def _extract_overrides(args: argparse.Namespace) -> Dict[str, Any]:
    overrides: Dict[str, Any] = {}
    for key in ("model", "max_output_tokens", "temperature", "thinking_level", "timeout_seconds"):
        val = getattr(args, key, None)
        if val is not None:
            overrides[key] = val
    if args.verbose:
        overrides["log_to_console"] = True
    return overrides


def run_cli(argv: Optional[Sequence[str]] = None) -> int:
    """Executa o fluxo completo de triagem e retorna o código de saída do processo."""
    parser = build_arg_parser()
    try:
        args = parser.parse_args(list(argv) if argv is not None else None)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 1

    cli_text = " ".join(args.mensagem) if args.mensagem else None
    overrides = _extract_overrides(args)
    logger = configure_logger(log_to_console=bool(args.verbose))

    try:
        config = load_config(overrides=overrides)
        logger = configure_logger(
            level_name=config.log_level,
            log_file=config.log_file,
            log_to_console=config.log_to_console,
            secrets=[config.api_key],
        )
        ticket_message = capture_user_input(cli_text=cli_text)
        logger.info("Entrada validada | input_chars=%d", len(ticket_message))

        prompt = build_triage_prompt(
            ticket_message,
            custom_system_instruction=config.system_instruction,
        )
        raw_interaction = call_gemini_triage(config=config, prompt=prompt, logger=logger)
        result = parse_triage_response(raw_interaction)
        logger.info(
            "Triagem concluída com sucesso | output_chars=%d total_tokens=%s",
            len(result.content),
            result.total_tokens,
        )
        present_result(result)
        return 0
    except TriadorError as exc:
        logger.warning("Execução encerrada com erro controlado | error_type=%s", type(exc).__name__)
        present_error(exc)
        return exc.exit_code
    finally:
        close_logger(logger)
