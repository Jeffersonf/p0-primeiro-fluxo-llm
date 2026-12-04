# Relatório de Execução — P0 (Primeiro Fluxo com LLM)

**Projeto:** Triador de Chamados de TI via Terminal  
**Repositório:** https://github.com/Jeffersonf/p0-primeiro-fluxo-llm  
**Provedor/Modelo:** Google Gemini API (`google-genai==3.7.0`, modelo padrão `gemini-4-hydrogen`)  
**Ambiente validado:** Windows 11, Python `3.13.12`

---

## 1. Evolução por nível

- **Nível Básico (`p0-basico`):** Implementação inicial em `app.py` com fluxo único no terminal: carregamento da variável `GEMINI_API_KEY` via `python-dotenv`, captura de mensagem por `input()`, chamada direta a `client.interactions.create` e exibição da resposta. Declaração das dependências em `requirements.txt` e proteção com `.gitignore`.
- **Nível Intermediário (`p0-intermediario`, Pull Request #1):** Refatoração para separação clara de responsabilidades em `src/triador/` (`config.py`, `input_handler.py`, `prompt_builder.py`, `llm_client.py`, `response_parser.py`, `presenter.py`, `exceptions.py`, `cli.py`). Adição de bloqueio de entrada vazia, tratamento estruturado de erros (credencial ausente/inválida, timeout, rede, indisponibilidade 503/429, resposta vazia), `.env.example`, documentação detalhada no `README.md` e suíte inicial de testes simulados.
- **Nível Avançado (`p0-avancado`):** Parametrização externa sem alterar o núcleo (`--model`, `--max-tokens`, `--temperature`, `--thinking-level`, `--timeout`, `--verbose` e variáveis `LLM_*`), módulo `logger.py` com `SecretRedactionFilter` (sem registrar chaves ou conteúdo pessoal do chamado), criação do `pyproject.toml`, expansão para 20 testes automatizados sem chamada real e validação completa em ambiente virtual limpo (`.venv_clean`).

---

## 2. Decisões principais

| # | Decisão tomada | Alternativa considerada | Justificativa |
| --- | --- | --- | --- |
| 1 | Usar a `Interactions API` do SDK oficial `google-genai` (`3.7.0`) com `gemini-4-hydrogen` | Usar o endpoint legado `generateContent` ou chamadas manuais via `requests` | O SDK oficial atual (`google-genai >= 3.5.0`) padroniza `system_instruction`, `generation_config` e `timeout` diretamente na interface `client.interactions.create`, evitando código HTTP boilerplate e modelos legados. |
| 2 | Separar cada etapa do fluxo em módulos dedicados dentro de `src/triador/` | Manter todo o código em `app.py` | Facilita testar entrada, configuração, prompt, cliente e parser isoladamente sem chamadas reais à API e atende diretamente aos critérios de manutenibilidade do nível Intermediário. |
| 3 | Permitir sobrescrita de parâmetros por variáveis de ambiente e flags CLI (`argparse`) | Fixar `model`, `temperature`, `thinking_level` e `max_output_tokens` no código | Atende ao requisito do nível Avançado de ajustar comportamento do modelo sem editar o núcleo da aplicação, mantendo uso simples para o atendente. |
| 4 | Registrar nos logs apenas metadados técnicos (`input_chars`, `model`, `duration_ms`, `error_type`) com filtro de redação | Logar o payload completo do prompt e respostas do usuário | Evita exposição acidental de credenciais (`GEMINI_API_KEY`) e de dados pessoais ou relatos sensíveis de chamados nos arquivos de log. |

---

## 3. Testes e resultados

### 3.1. Testes automatizados simulados (`pytest -v` em ambiente limpo `.venv_clean`)

| Teste | Entrada ou situação | Resultado esperado | Resultado obtido |
| --- | --- | --- | --- |
| `test_capture_user_input_rejects_empty_and_whitespace` | Entrada `"   \n\t  "` | Bloquear envio com `EmptyInputError` | Passou (`EmptyInputError` lançada) |
| `test_load_config_fails_when_credential_missing` | `GEMINI_API_KEY` ausente no ambiente e `.env` | Lançar `MissingCredentialError` orientando sobre `GEMINI_API_KEY` | Passou |
| `test_load_config_rejects_invalid_advanced_parameters` | `LLM_TEMPERATURE=3.5`, `LLM_THINKING_LEVEL=ultra`, `LOG_LEVEL=TRACE` | Lançar `ConfigurationError` para cada parâmetro inválido | Passou (3 casos) |
| `test_load_config_accepts_external_overrides` | Flags/sobrescritas de modelo, tokens, temperatura, thinking e timeout | Atualizar `AppConfig` sem alterar o núcleo | Passou |
| `test_call_gemini_triage_success_and_parse` | Cliente simulado retornando triagem e `total_tokens=42` | Retornar `TriageResult`, fechar cliente e logar `duration_ms` sem segredo nem nome do usuário | Passou |
| `test_secret_redaction_filter_masks_api_key_in_logs` | Registro contendo chave `AIza...` simulada | Substituir chave por `[REDACTED...]` antes de gravar | Passou |
| `test_call_gemini_triage_maps_invalid_credential_without_leaking_secret` | Erro simulado HTTP `400 API_KEY_INVALID` contendo a chave | Lançar `InvalidCredentialError` sem vazar a chave em `user_message` ou `detail` | Passou |
| `test_call_gemini_triage_maps_network_and_timeout_errors` | `TimeoutError` e `ConnectionError` simulados | Mapear para `LLMTimeoutError` e `CommunicationError` | Passou (2 casos) |
| `test_call_gemini_triage_maps_service_unavailable` | Erro HTTP `503` simulado | Mapear para `ServiceUnavailableError` | Passou |
| `test_parse_triage_response_rejects_empty_or_failed_responses` | Resposta `None`, `status="failed"` ou `output_text="   "` | Lançar `UnexpectedResponseError` | Passou (3 casos) |
| `test_run_cli_returns_nonzero_on_empty_input` | Execução completa `run_cli(["   "])` | Retornar código `1` e exibir `[Erro] Entrada vazia` em `stderr` | Passou |

**Resultado consolidado da suíte:** `20 passed in 0.71s` (executado em `.venv_clean` recém-criado a partir de `requirements.txt`).

### 3.2. Testes reais via CLI (`.venv_clean` com `python app.py`)

| Teste | Entrada ou situação | Resultado esperado | Resultado obtido |
| --- | --- | --- | --- |
| CLI — Credencial ausente (real) | `GEMINI_API_KEY=""` + `python app.py "Impressora falhando"` | Encerrar com mensagem amigável e código `1` | Exibiu `[Erro] Credencial ausente: defina a variável de ambiente GEMINI_API_KEY...` (código `1`) |
| CLI — Entrada vazia (real) | `python app.py "   "` | Bloquear envio antes de chamar a API | Exibiu `[Erro] Entrada vazia: descreva o problema do usuário antes de enviar para triagem.` (código `1`) |
| CLI — Parâmetro inválido (real) | `python app.py --temperature 5.0 "Impressora falhando"` | Rejeitar parâmetro fora de `0.0..2.0` | Exibiu `[Erro] Configuração inválida: 'LLM_TEMPERATURE' deve estar entre 0.0 e 2.0.` (código `1`) |
| CLI — Credencial inválida (chamada HTTP real ao Gemini) | `GEMINI_API_KEY="AIzaChaveInvalidaDeTeste123"` + `python app.py --verbose "Joao do financeiro nao abre o ERP"` | Receber rejeição real da API do Google, logar `HTTP 400` sem expor a chave e exibir erro amigável | Log registrou `detail=HTTP 400 duration_ms=1183` sem expor chave nem `"Joao"`; terminal exibiu `[Erro] Credencial inválida ou sem permissão...` |
| CLI — Fluxo normal positivo (chamada real com chave válida) | `GEMINI_API_KEY` válida no `.env` + relato real | Exibir resumo, categoria, urgência e próximo passo | **Pendente de execução local pelo autor** antes da gravação do vídeo, inserindo sua `GEMINI_API_KEY` pessoal no `.env` local |

---

## 4. Falhas e limitações encontradas

1. **Comportamento real de erro de chave inválida no SDK `google-genai==3.7.0`:**
   - **O que aconteceu:** Inicialmente esperava-se que credenciais inválidas na `Interactions API` lançassem `genai.errors.APIError` com status HTTP `401`.
   - **Como foi identificado:** Durante a sondagem real contra o endpoint com uma chave inválida de teste, verificou-se que `client.interactions.create` lança `google.genai._interactions_errors.BadRequestError` com `status_code=400` e `reason=API_KEY_INVALID` no corpo da resposta.
   - **Como foi tratado:** O mapeamento em `src/triador/llm_client.py` passou a verificar `status_code` (`401`, `403`, além de `400` contendo `API_KEY_INVALID`) de forma genérica via `getattr`, convertendo ambos para `InvalidCredentialError` sem depender de classes privadas do SDK.

2. **Ligação antecipada de `sys.stderr` no `presenter.py`:**
   - **O que aconteceu:** O teste `test_run_cli_returns_nonzero_on_empty_input` falhou inicialmente com `capsys` retornando `stderr` vazio.
   - **Como foi identificado:** Ao analisar a assinatura `def present_error(..., stream: TextIO = sys.stderr)`, identificou-se que o Python avalia valores padrão no momento do import, mantendo a referência antiga de `sys.stderr` mesmo quando o `pytest` substitui o stream durante o teste.
   - **Como foi tratado:** Alterado o padrão para `stream: Optional[TextIO] = None` com resolução em tempo de execução (`sys.stderr` / `sys.stdout`), e todos os 20 testes passaram.

3. **Limitação que permanece:** A aplicação produz saída textual seguindo template via prompt, sem validação estrita por JSON Schema, o que prioriza leitura rápida no terminal mas exigiria `response_format` caso o projeto evoluísse para integração automática com um sistema de chamados.

---

## 5. Uso de IA no desenvolvimento

| Ferramenta | Tarefa delegada | Resultado aproveitado | Correções / alterações realizadas | Forma de verificação |
| --- | --- | --- | --- | --- |
| Antigravity (Gemini 4 Hydrogen) + MCP `gemini-api-docs` | Consulta à documentação atual do SDK `google-genai`, estruturação modular do projeto, criação dos testes e redação técnica | Estrutura de módulos em `src/triador/`, integração com `client.interactions.create`, suíte `pytest` e documentação | Ajuste no tratamento de `BadRequestError` (HTTP `400 API_KEY_INVALID`), correção da resolução dinâmica de `sys.stdout`/`sys.stderr` em `presenter.py` e fechamento de handlers de log em `cli.py` | Execução de `pytest -v` (20 testes), sondagem real com chave inválida na API e validação completa em `.venv_clean` |

---

## 6. Reflexão final

- **Principal aprendizado:** Construir um fluxo com LLM vai muito além de enviar um prompt e dar `print`; separar configuração, validação de entrada, chamada de API, tratamento de falhas e logs sem segredos é o que torna o código confiável e reproduzível por terceiros.
- **Competência mais desenvolvida:** Integração defensiva com API externa (`C03`) e reprodutibilidade de ambiente (`C04`), comprovadas pela validação em ambiente virtual limpo e pelo diagnóstico real das exceções retornadas pelo SDK.
- **Aspecto a aprimorar:** Adicionar em projetos futuros saída estruturada validada por schema (`JSON Schema` / Pydantic) e testes de integração opcionais automatizados com chave real em CI protegido.
