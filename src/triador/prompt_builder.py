"""Preparação da instrução de sistema e da solicitação enviada ao LLM."""

from dataclasses import dataclass
from typing import Optional

DEFAULT_SYSTEM_INSTRUCTION = (
    "Você é um analista sênior de triagem de suporte de TI. "
    "Seu trabalho é ler relatos informais de usuários e produzir uma triagem objetiva em português, "
    "seguindo exatamente os 4 tópicos solicitados, sem inventar fatos que não estejam no relato."
)


@dataclass(frozen=True)
class TriagePrompt:
    """Estrutura da solicitação preparada para o modelo."""

    system_instruction: str
    user_prompt: str


def build_triage_prompt(
    ticket_message: str,
    custom_system_instruction: Optional[str] = None,
) -> TriagePrompt:
    """Monta o prompt de triagem a partir da mensagem já validada do usuário."""
    system_instruction = (
        custom_system_instruction.strip()
        if custom_system_instruction and custom_system_instruction.strip()
        else DEFAULT_SYSTEM_INSTRUCTION
    )
    user_prompt = (
        "Analise o relato abaixo e responda exatamente neste formato:\n"
        "Resumo: <1 frase clara descrevendo o problema>\n"
        "Categoria: <Rede | Acesso/Senha | Hardware | Software/Sistema | Impressora | Outro>\n"
        "Urgência: <Baixa | Média | Alta>\n"
        "Próximo passo: <1 ação prática inicial para o atendente de suporte>\n\n"
        f"Relato do usuário:\n{ticket_message}"
    )
    return TriagePrompt(
        system_instruction=system_instruction,
        user_prompt=user_prompt,
    )
