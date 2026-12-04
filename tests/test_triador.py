"""Testes unitários e simulados do Triador de Chamados (sem chamada real ao LLM)."""

import logging
from pathlib import Path
from types import SimpleNamespace
import sys

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from triador.cli import build_arg_parser, run_cli  # noqa: E402
from triador.config import AppConfig, load_config  # noqa: E402
from triador.exceptions import (  # noqa: E402
    CommunicationError,
    ConfigurationError,
    EmptyInputError,
    InvalidCredentialError,
    LLMTimeoutError,
    MissingCredentialError,
    ServiceUnavailableError,
    UnexpectedResponseError,
)
from triador.input_handler import capture_user_input  # noqa: E402
from triador.llm_client import call_gemini_triage  # noqa: E402
from triador.logger import SecretRedactionFilter, configure_logger  # noqa: E402
from triador.prompt_builder import build_triage_prompt  # noqa: E402
from triador.response_parser import parse_triage_response  # noqa: E402


class _FakeInteractions:
    def __init__(self, handler):
        self._handler = handler

    def create(self, **kwargs):
        return self._handler(**kwargs)


class _FakeClient:
    def __init__(self, handler):
        self.interactions = _FakeInteractions(handler)
        self.closed = False

    def close(self):
        self.closed = True


def test_capture_user_input_rejects_empty_and_whitespace() -> None:
    with pytest.raises(EmptyInputError):
        capture_user_input(cli_text="   \n\t  ")


def test_capture_user_input_accepts_prompt_text() -> None:
    text = capture_user_input(input_fn=lambda _: "  Impressora não imprime  ")
    assert text == "Impressora não imprime"


def test_load_config_fails_when_credential_missing(monkeypatch, tmp_path) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    empty_env = tmp_path / ".env"
    empty_env.write_text("", encoding="utf-8")

    with pytest.raises(MissingCredentialError) as exc_info:
        load_config(env_file=empty_env)

    assert "GEMINI_API_KEY" in exc_info.value.user_message


def test_load_config_fails_when_timeout_invalid(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "segredo-ficticio")
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "nao-numero")
    empty_env = tmp_path / ".env"
    empty_env.write_text("", encoding="utf-8")

    with pytest.raises(ConfigurationError):
        load_config(env_file=empty_env)


@pytest.mark.parametrize(
    ("env_name", "bad_value"),
    [
        ("LLM_TEMPERATURE", "3.5"),
        ("LLM_THINKING_LEVEL", "ultra"),
        ("LOG_LEVEL", "TRACE"),
    ],
)
def test_load_config_rejects_invalid_advanced_parameters(
    monkeypatch, tmp_path, env_name, bad_value
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "segredo-ficticio")
    monkeypatch.setenv(env_name, bad_value)
    empty_env = tmp_path / ".env"
    empty_env.write_text("", encoding="utf-8")

    with pytest.raises(ConfigurationError):
        load_config(env_file=empty_env)


def test_load_config_accepts_external_overrides(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "segredo-ficticio")
    empty_env = tmp_path / ".env"
    empty_env.write_text("", encoding="utf-8")

    config = load_config(
        env_file=empty_env,
        overrides={
            "model": "gemini-4-argon",
            "max_output_tokens": 250,
            "temperature": 0.1,
            "thinking_level": "minimal",
            "timeout_seconds": 15.0,
        },
    )

    assert config.model == "gemini-4-argon"
    assert config.max_output_tokens == 250
    assert config.temperature == 0.1
    assert config.thinking_level == "minimal"
    assert config.timeout_seconds == 15.0


def test_cli_arg_parser_reads_parameter_flags() -> None:
    parser = build_arg_parser()
    args = parser.parse_args(
        ["--model", "gemini-4-argon", "--max-tokens", "300", "--temperature", "0.3", "--thinking-level", "minimal", "--timeout", "12", "--verbose", "Sem internet"]
    )
    assert args.model == "gemini-4-argon"
    assert args.max_output_tokens == 300
    assert args.temperature == 0.3
    assert args.thinking_level == "minimal"
    assert args.timeout_seconds == 12.0
    assert args.verbose is True
    assert args.mensagem == ["Sem internet"]


def test_build_triage_prompt_uses_custom_system_instruction() -> None:
    prompt = build_triage_prompt("Sistema travou", custom_system_instruction="Instrução customizada")
    assert prompt.system_instruction == "Instrução customizada"
    assert "Sistema travou" in prompt.user_prompt
    assert "Categoria:" in prompt.user_prompt


def test_call_gemini_triage_success_and_parse(tmp_path) -> None:
    secret = "AIzaFakeSecretShouldNeverBeLogged12345"
    log_path = tmp_path / "triador.log"
    logger = configure_logger(level_name="INFO", log_file=str(log_path), secrets=[secret])
    config = AppConfig(
        api_key=secret,
        model="gemini-4-hydrogen",
        temperature=0.2,
        thinking_level="low",
        max_output_tokens=300,
    )
    prompt = build_triage_prompt("Wi-Fi caiu na sala de reunião do João")

    def fake_handler(**kwargs):
        assert kwargs["model"] == "gemini-4-hydrogen"
        assert kwargs["generation_config"]["max_output_tokens"] == 300
        assert kwargs["generation_config"]["temperature"] == 0.2
        assert kwargs["generation_config"]["thinking_level"] == "low"
        return SimpleNamespace(
            id="int-001",
            status="completed",
            output_text="Resumo: Sem Wi-Fi.\nCategoria: Rede\nUrgência: Alta\nPróximo passo: Verificar roteador.",
            usage=SimpleNamespace(total_tokens=42),
        )

    fake_client = _FakeClient(fake_handler)
    interaction = call_gemini_triage(
        config,
        prompt,
        client_factory=lambda _: fake_client,
        logger=logger,
    )
    result = parse_triage_response(interaction)

    for handler in list(logger.handlers):
        handler.flush()
        handler.close()
    logger.handlers.clear()

    log_content = log_path.read_text(encoding="utf-8")
    assert fake_client.closed is True
    assert "Categoria: Rede" in result.content
    assert result.total_tokens == 42
    assert "duration_ms=" in log_content
    assert secret not in log_content
    assert "João" not in log_content


def test_secret_redaction_filter_masks_api_key_in_logs() -> None:
    secret = "AIzaTestKeyExample987654321"
    redactor = SecretRedactionFilter(secrets=[secret])
    record = logging.LogRecord(
        name="triador",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg="Falha com chave %s",
        args=(secret,),
        exc_info=None,
    )
    redactor.filter(record)
    formatted = record.getMessage()
    assert secret not in formatted
    assert "[REDACTED" in formatted


def test_call_gemini_triage_maps_invalid_credential_without_leaking_secret() -> None:
    secret = "AIzaFakeSecretShouldNeverLeak999"
    config = AppConfig(api_key=secret)
    prompt = build_triage_prompt("Teste")

    class FakeAPIStatusError(Exception):
        def __init__(self) -> None:
            self.status_code = 400
            super().__init__(f"API_KEY_INVALID for key {secret}")

    def failing_handler(**_):
        raise FakeAPIStatusError()

    with pytest.raises(InvalidCredentialError) as exc_info:
        call_gemini_triage(config, prompt, client_factory=lambda _: _FakeClient(failing_handler))

    assert secret not in exc_info.value.user_message
    assert secret not in exc_info.value.detail


def test_call_gemini_triage_maps_invalid_request_400_to_configuration_error() -> None:
    config = AppConfig(api_key="chave-simulada")
    prompt = build_triage_prompt("Teste 400")

    class FakeInvalidRequest(Exception):
        status_code = 400

    def failing_handler(**_):
        raise FakeInvalidRequest("Thinking level THINKING_LEVEL_MINIMAL is not supported")

    with pytest.raises(ConfigurationError):
        call_gemini_triage(config, prompt, client_factory=lambda _: _FakeClient(failing_handler))


@pytest.mark.parametrize(
    ("exc_factory", "expected_error"),
    [
        (lambda: TimeoutError("request timed out"), LLMTimeoutError),
        (lambda: ConnectionError("network unreachable"), CommunicationError),
    ],
)
def test_call_gemini_triage_maps_network_and_timeout_errors(exc_factory, expected_error) -> None:
    config = AppConfig(api_key="chave-simulada")
    prompt = build_triage_prompt("Teste de falha")

    def failing_handler(**_):
        raise exc_factory()

    with pytest.raises(expected_error):
        call_gemini_triage(config, prompt, client_factory=lambda _: _FakeClient(failing_handler))


def test_call_gemini_triage_maps_service_unavailable() -> None:
    config = AppConfig(api_key="chave-simulada")
    prompt = build_triage_prompt("Teste 503")

    class Fake503Error(Exception):
        status_code = 503

    def failing_handler(**_):
        raise Fake503Error("Service Unavailable")

    with pytest.raises(ServiceUnavailableError):
        call_gemini_triage(config, prompt, client_factory=lambda _: _FakeClient(failing_handler))


@pytest.mark.parametrize(
    "bad_interaction",
    [
        None,
        SimpleNamespace(status="failed", output_text=None),
        SimpleNamespace(status="completed", output_text="   "),
    ],
)
def test_parse_triage_response_rejects_empty_or_failed_responses(bad_interaction) -> None:
    with pytest.raises(UnexpectedResponseError):
        parse_triage_response(bad_interaction)


def test_parse_triage_response_flags_incomplete_output() -> None:
    partial = SimpleNamespace(id="int-002", status="incomplete", output_text="Resumo: cortado", usage=None)
    result = parse_triage_response(partial)
    assert result.truncated is True
    assert result.content == "Resumo: cortado"


def test_run_cli_returns_nonzero_on_empty_input(monkeypatch, tmp_path, capsys) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "chave-simulada")
    monkeypatch.setenv("LOG_FILE", str(tmp_path / "cli.log"))
    code = run_cli(["   "])
    captured = capsys.readouterr()
    assert code == 1
    assert "Entrada vazia" in captured.err
