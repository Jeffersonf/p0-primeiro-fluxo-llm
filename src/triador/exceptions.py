"""Exceções de domínio com mensagens compreensíveis para o usuário."""


class TriadorError(Exception):
    """Exceção base da aplicação de triagem."""

    exit_code: int = 1

    def __init__(self, user_message: str, detail: str = "") -> None:
        super().__init__(user_message)
        self.user_message = user_message
        self.detail = detail


class EmptyInputError(TriadorError):
    """Lançada quando o usuário fornece uma entrada vazia ou só com espaços."""


class ConfigurationError(TriadorError):
    """Lançada quando alguma configuração obrigatória ou numérica é inválida."""


class MissingCredentialError(ConfigurationError):
    """Lançada quando a chave de API do LLM não foi configurada."""


class InvalidCredentialError(TriadorError):
    """Lançada quando a credencial fornecida é rejeitada pelo serviço."""


class LLMTimeoutError(TriadorError):
    """Lançada quando a solicitação ao LLM excede o tempo limite configurado."""


class ServiceUnavailableError(TriadorError):
    """Lançada quando o serviço de LLM retorna indisponibilidade ou limite."""


class CommunicationError(TriadorError):
    """Lançada em falhas de rede ou transporte HTTP com o serviço de LLM."""


class UnexpectedResponseError(TriadorError):
    """Lançada quando o modelo retorna resposta vazia ou em formato inesperado."""
