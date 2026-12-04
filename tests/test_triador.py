"""Testes unitários e simulados do Triador de Chamados (sem chamada real ao LLM)."""

from pathlib import Path
from types import SimpleNamespace
import sys

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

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


def test_build_triage_prompt_contains_ticket_and_structure() -> None:
    prompt = build_triage_prompt("Sistema travou ao emitir nota")
    assert "Sistema travou ao emitir nota" in prompt.user_prompt
    assert "Categoria:" in prompt.user_prompt
    assert "Urgência:" in prompt.user_prompt


def test_call_gemini_triage_success_and_parse() -> None:
    secret = "chave-secreta-simulada-123"
    config = AppConfig(api_key=secret, model="gemini-4-hydrogen")
    prompt = build_triage_prompt("Wi-Fi caiu no 2o andar")

    def fake_handler(**kwargs):
        assert kwargs["model"] == "gemini-4-hydrogen"
        return SimpleNamespace(
            id="int-001",
            status="completed",
            output_text="Resumo: Sem Wi-Fi.\nCategoria: Rede\nUrgência: Alta\nPróximo passo: Verificar roteador.",
            usage=SimpleNamespace(total_tokens=42),
        )

    fake_client = _FakeClient(fake_handler)
    interaction = call_gemini_triage(config, prompt, client_factory=lambda _: fake_client)
    result = parse_triage_response(interaction)

    assert fake_client.closed is True
    assert "Categoria: Rede" in result.content
    assert result.total_tokens == 42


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
