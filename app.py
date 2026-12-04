"""Triador de Chamados de TI — Versão Básica (P0)."""

import os
import sys

from dotenv import load_dotenv
from google import genai


def main() -> int:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Erro: defina a variável de ambiente GEMINI_API_KEY antes de executar.")
        return 1

    print("=== Triador de Chamados de TI (Básico) ===")
    mensagem = input("Descreva o problema relatado pelo usuário: ").strip()
    if not mensagem:
        print("Aviso: nenhuma mensagem informada.")
        return 1

    prompt = (
        "Você é um assistente de triagem de suporte de TI. "
        "Analise a mensagem do usuário e responda em português com:\n"
        "- Resumo objetivo (1 frase)\n"
        "- Categoria provável (Rede, Acesso/Senha, Hardware, Software/Sistema, Impressora ou Outro)\n"
        "- Urgência sugerida (Baixa, Média ou Alta)\n"
        "- Próximo passo recomendado para o atendente\n\n"
        f"Mensagem do usuário:\n{mensagem}"
    )

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model="gemini-4-hydrogen",
        input=prompt,
    )

    print("\n--- Resultado da Triagem ---")
    print(interaction.output_text or "Sem resposta textual do modelo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
