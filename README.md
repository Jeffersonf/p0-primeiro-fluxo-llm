# Triador de Chamados de TI com LLM (P0 — Primeiro Fluxo com LLM)

Aplicação em Python via terminal que utiliza a API do Google Gemini (`google-genai`) para transformar relatos livres e desestruturados de usuários em uma triagem padronizada de suporte de TI.

## Problema escolhido

> Uma pessoa que atua no atendimento de suporte de TI precisa transformar **mensagens livres e confusas de usuários** em **um resumo padronizado de triagem (categoria, urgência, sistema afetado e próximo passo)**, porque atualmente perde tempo interpretando relatos informais antes de registrar ou encaminhar o chamado.

## Público-alvo

Analistas e atendentes de suporte técnico (service desk / TI) que recebem solicitações informais via WhatsApp, chat ou e-mail.

## Justificativa para o uso de LLM

Relatos reais chegam com gírias, abreviações, erros de digitação e descrições imprecisas (ex.: *"o negócio da tela azul travou de novo quando fui emitir nota"*). Regras fixas ou expressões regulares não capturam contexto semântico nem inferem prioridade e próximo passo; um LLM interpreta linguagem natural livre e devolve um formato consistente.

## Estrutura do projeto

- `app.py`: ponto de entrada da CLI.
- `src/triador/config.py`: carregamento e validação de configuração/credenciais.
- `src/triador/input_handler.py`: captura e validação de entrada (bloqueia entrada vazia).
- `src/triador/prompt_builder.py`: montagem da instrução de sistema e prompt de triagem.
- `src/triador/llm_client.py`: integração isolada com `google-genai` e mapeamento de erros.
- `src/triador/response_parser.py`: extração e validação da resposta do modelo.
- `src/triador/presenter.py`: exibição formatada do resultado e de mensagens de erro amigáveis.
- `tests/test_triador.py`: testes automatizados sem chamada real ao LLM.

## Instalação e configuração

1. Clone o repositório e entre na pasta:
   ```bash
   git clone https://github.com/Jeffersonf/p0-primeiro-fluxo-llm.git
   cd p0-primeiro-fluxo-llm
   ```
2. Crie e ative um ambiente virtual (Python 3.11+):
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```
3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure as variáveis de ambiente copiando `.env.example` para `.env`:
   ```bash
   cp .env.example .env
   ```
   Edite `.env` e informe sua `GEMINI_API_KEY` gerada no Google AI Studio. **Nunca versione o arquivo `.env`.**

## Execução

Modo interativo:
```bash
python app.py
```

Passando o relato diretamente como argumento:
```bash
python app.py "Bom dia, o pc da recepcao nao abre o sistema de notas desde cedo e tem fila esperando"
```

### Exemplo de entrada e saída

**Entrada:**
> "oi tudo bem? desde ontem a impressora do financeiro ta piscando luz laranja e nao imprime os boletos, ja desliguei da tomada e nada"

**Saída esperada:**
```text
=== Resultado da Triagem ===
Resumo: Impressora do setor financeiro apresenta luz laranja intermitente e falha ao imprimir boletos mesmo após reinicialização.
Categoria: Impressora
Urgência: Alta
Próximo passo: Verificar código de erro/status do painel ou fila de impressão local e checar suprimentos (toner/papel/atolamento) antes de acionar manutenção física.
```

## Testes (simulados vs. reais)

- **Testes automatizados simulados (sem chamada real à API):**
  ```bash
  pytest -v
  ```
  Validam bloqueio de entrada vazia, configuração inválida, credencial ausente, credencial inválida simulada, indisponibilidade (503/429), timeout, falha de comunicação e resposta vazia.
- **Testes reais com a API do Gemini:**
  - *Credencial ausente:* remover/limpar `GEMINI_API_KEY` e rodar `python app.py "teste"`.
  - *Credencial inválida:* definir `GEMINI_API_KEY=chave-invalida` temporariamente e rodar `python app.py "teste"` (a API real retorna erro de chave inválida, tratado sem expor segredos).
  - *Fluxo normal real:* definir uma `GEMINI_API_KEY` válida no `.env` e rodar `python app.py "Meu computador não conecta no Wi-Fi"`.
