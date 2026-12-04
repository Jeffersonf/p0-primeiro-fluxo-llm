# Relatório de Execução — P0 (Primeiro Fluxo com LLM)

**Projeto:** Triador de Chamados de TI via Terminal  
**Repositório:** https://github.com/Jeffersonf/p0-primeiro-fluxo-llm  
**Provedor/Modelo:** Google Gemini API (`google-genai==3.7.0`, modelo padrão `gemini-4-hydrogen`)  
**Ambiente validado:** Windows 11, Python `3.13.12`

---

## 1. Evolução por nível

- **Nível Básico (`p0-basico`):** Implementação inicial em `app.py` com fluxo único no terminal: carregamento da variável `GEMINI_API_KEY` via `python-dotenv`, captura de mensagem por `input()`, chamada direta a `client.interactions.create` e exibição da resposta. Declaração das dependências em `requirements.txt` e proteção com `.gitignore`.
- **Nível Intermediário (`p0-intermediario`, Pull Request #1):** Refatoração para separação clara de responsabilidades em `src/triador/` (`config.py`, `input_handler.py`, `prompt_builder.py`, `llm_client.py`, `response_parser.py`, `presenter.py`, `exceptions.py`, `cli.py`). Adição de bloqueio de entrada vazia, tratamento estruturado de erros (credencial ausente/inválida, timeout, rede, indisponibilidade 503/429, resposta vazia), `.env.example`, documentação detalhada no `README.md` e suíte inicial de testes simulados.
- **Nível Avançado (`p0-avancado`, Pull Request #2):** Parametrização externa sem alterar o núcleo (`--model`, `--max-tokens`, `--temperature`, `--thinking-level`, `--timeout`, `--verbose` e variáveis `LLM_*`), módulo `logger.py` com `SecretRedactionFilter` (sem registrar chaves ou conteúdo pessoal do chamado), criação do `pyproject.toml`, expansão da suíte de testes sem chamada real, validação em ambiente virtual limpo (`.venv_clean`) e execução real ponta a ponta com chave válida no `.env` local.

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

### 3.1. Testes automatizados simulados (`pytest -v`)

| Teste | Entrada ou situação | Resultado esperado | Resultado obtido |
| --- | --- | --- | --- |
| `test_capture_user_input_rejects_empty_and_whitespace` | Entrada `"   \n\t  "` | Bloquear envio com `EmptyInputError` | Passou (`EmptyInputError` lançada) |
| `test_load_config_fails_when_credential_missing` | `GEMINI_API_KEY` ausente no ambiente e `.env` | Lançar `MissingCredentialError` orientando sobre `GEMINI_API_KEY` | Passou |
| `test_load_config_rejects_invalid_advanced_parameters` | `LLM_TEMPERATURE=3.5`, `LLM_THINKING_LEVEL=ultra`, `LOG_LEVEL=TRACE` | Lançar `ConfigurationError` para cada parâmetro inválido | Passou (3 casos) |
| `test_load_config_accepts_external_overrides` | Flags/sobrescritas de modelo, tokens, temperatura, thinking e timeout | Atualizar `AppConfig` sem alterar o núcleo | Passou |
| `test_call_gemini_triage_success_and_parse` | Cliente simulado retornando triagem e `total_tokens=42` | Retornar `TriageResult`, fechar cliente e logar `duration_ms` sem segredo nem nome do usuário | Passou |
| `test_secret_redaction_filter_masks_api_key_in_logs` | Registro contendo chave simulada | Substituir chave por `[REDACTED...]` antes de gravar | Passou |
| `test_call_gemini_triage_maps_invalid_credential_without_leaking_secret` | Erro simulado HTTP `400 API_KEY_INVALID` contendo a chave | Lançar `InvalidCredentialError` sem vazar a chave em `user_message` ou `detail` | Passou |
| `test_call_gemini_triage_maps_invalid_request_400_to_configuration_error` | Erro HTTP `400` de parâmetro não suportado | Mapear para `ConfigurationError` | Passou |
| `test_call_gemini_triage_maps_network_and_timeout_errors` | `TimeoutError` e `ConnectionError` simulados | Mapear para `LLMTimeoutError` e `CommunicationError` | Passou (2 casos) |
| `test_call_gemini_triage_maps_service_unavailable` | Erro HTTP `503` simulado | Mapear para `ServiceUnavailableError` | Passou |
| `test_parse_triage_response_rejects_empty_or_failed_responses` | Resposta `None`, `status="failed"` ou `output_text="   "` | Lançar `UnexpectedResponseError` | Passou (3 casos) |
| `test_parse_triage_response_flags_incomplete_output` | Resposta com `status="incomplete"` | Sinalizar `truncated=True` com aviso ao usuário | Passou |
| `test_run_cli_returns_nonzero_on_empty_input` | Execução completa `run_cli(["   "])` | Retornar código `1` e exibir `[Erro] Entrada vazia` em `stderr` | Passou |

**Resultado consolidado da suíte:** `22 passed` (executado em ambiente virtual `.venv`, além de validação anterior de instalação limpa em `.venv_clean` a partir de `requirements.txt`).

### 3.2. Testes reais via CLI (`python app.py`)

| Teste | Entrada ou situação | Resultado esperado | Resultado obtido |
| --- | --- | --- | --- |
| CLI — Fluxo normal positivo (chamada real com `.env`) | Relato real de impressora do financeiro piscando luz laranja sem imprimir boletos (`--verbose`) | Retornar resumo, categoria, urgência e próximo passo completos, sem vazar chave nos logs | Passou (`ExitCode: 0`, `duration_ms=5496`, `output_chars=334`, `total_tokens=650`; categoria `Impressora`, urgência `Média`; log sem segredos) |
| CLI — Sobrescrita externa por flags (chamada real) | `--max-tokens 900 --temperature 0.1 --thinking-level low` + relato de tela azul no sistema de nota fiscal | Alterar parâmetros sem mexer no código e retornar triagem completa | Passou (`ExitCode: 0`, `duration_ms=7399`, `output_chars=330`, `total_tokens=691`; categoria `Software/Sistema`, urgência `Alta`) |
| CLI — Credencial ausente (real) | `GEMINI_API_KEY=""` + `python app.py "Impressora falhando"` | Encerrar com mensagem amigável e código `1` | Exibiu `[Erro] Credencial ausente: defina a variável de ambiente GEMINI_API_KEY...` (código `1`) |
| CLI — Entrada vazia (real) | `python app.py "   "` | Bloquear envio antes de chamar a API | Exibiu `[Erro] Entrada vazia: descreva o problema do usuário antes de enviar para triagem.` (código `1`) |
| CLI — Parâmetro inválido (real) | `python app.py --temperature 5.0 "Impressora falhando"` | Rejeitar parâmetro fora de `0.0..2.0` | Exibiu `[Erro] Configuração inválida: 'LLM_TEMPERATURE' deve estar entre 0.0 e 2.0.` (código `1`) |
| CLI — Credencial inválida (chamada HTTP real ao Gemini) | Chave inválida de teste + `python app.py --verbose "Joao do financeiro nao abre o ERP"` | Receber rejeição real da API do Google, logar `HTTP 400` sem expor chave nem nome e exibir erro amigável | Log registrou `detail=HTTP 400 duration_ms=1183` sem expor chave nem `"Joao"`; terminal exibiu `[Erro] Credencial inválida ou sem permissão...` |

---

## 4. Falhas e limitações encontradas

1. **Truncamento da resposta com `LLM_MAX_OUTPUT_TOKENS=400`:**
   - **O que aconteceu:** No primeiro teste real com chave válida, a resposta foi cortada no meio da primeira linha (`Resumo: A impressora do setor financeiro está com a luz l`, com `total_tokens=607`).
   - **Como foi identificado:** Verificou-se que no `gemini-4-hydrogen` o parâmetro `max_output_tokens` contabiliza conjuntamente tokens de raciocínio (*thinking*) e tokens do texto final exibido ao usuário.
   - **Como foi tratado:** O valor padrão de `LLM_MAX_OUTPUT_TOKENS` foi elevado para `1200` no código e no `.env.example`, e o `response_parser.py` + `presenter.py` passaram a sinalizar quando `status == "incomplete"` com um aviso claro ao usuário.

2. **Incompatibilidade de `thinking_level="minimal"` no modelo `gemini-4-hydrogen`:**
   - **O que aconteceu:** Ao testar `LLM_THINKING_LEVEL=minimal`, a API real retornou HTTP `400` (`Thinking level THINKING_LEVEL_MINIMAL is not supported for this model`), inicialmente classificado como `CommunicationError`.
   - **Como foi identificado:** Inspeção direta da resposta de erro da API e verificação dos níveis aceitos pelo modelo (`low` funcionou normalmente).
   - **Como foi tratado:** O padrão foi mantido em `low` e o mapeamento de erro HTTP `400` (fora `API_KEY_INVALID`) em `llm_client.py` foi ajustado para `ConfigurationError`, orientando sobre parâmetros inválidos.

3. **Comportamento real de erro de chave inválida no SDK `google-genai==3.7.0`:**
   - **O que aconteceu:** `client.interactions.create` lança `BadRequestError` com `status_code=400` e `API_KEY_INVALID` em vez de HTTP `401`.
   - **Como foi tratado:** O mapeamento em `src/triador/llm_client.py` verifica `status_code` (`401`, `403` e `400` com `API_KEY_INVALID`) de forma genérica via `getattr`.

4. **Ligação antecipada de `sys.stderr` no `presenter.py`:**
   - **O que aconteceu:** O teste `test_run_cli_returns_nonzero_on_empty_input` falhou inicialmente com `capsys` por conta de `stream=sys.stderr` avaliado no momento do import.
   - **Como foi tratado:** Alterado para `stream: Optional[TextIO] = None` com resolução em tempo de execução.

5. **Limitação que permanece:** A saída textual segue template por prompt sem imposição de JSON Schema estrito nesta versão, priorizando leitura humana direta no terminal.

---

## 5. Uso de IA no desenvolvimento

| Ferramenta | Tarefa delegada | Resultado aproveitado | Correções / alterações realizadas | Forma de verificação |
| --- | --- | --- | --- | --- |
| Antigravity (Gemini 4 Hydrogen) + MCP `gemini-api-docs` | Consulta à documentação atual do SDK `google-genai`, estruturação modular, testes e documentação | Estrutura de módulos em `src/triador/`, integração com `client.interactions.create`, suíte `pytest` e relatórios | Ajuste do limite padrão de tokens (`400` → `1200`), manutenção de `thinking_level=low`, mapeamento de `BadRequestError` (`400 API_KEY_INVALID` e `400 invalid_request`), correção de `sys.stdout`/`sys.stderr` dinâmico e fechamento de handlers de log | Execução de `pytest -v` (22 testes), validação em `.venv_clean` e chamadas reais ponta a ponta na API do Gemini |

---

## 6. Reflexão final

- **Principal aprendizado:** Testar o fluxo real contra o modelo escolhido revelou comportamentos impossíveis de notar só com mocks — como o orçamento compartilhado de `max_output_tokens` com tokens de raciocínio e os códigos de erro específicos da `Interactions API`.
- **Competência mais desenvolvida:** Integração defensiva com API externa (`C03`) e reprodutibilidade de ambiente (`C04`), comprovadas pela validação em ambiente limpo e pela execução real sem vazamento de credenciais.
- **Aspecto a aprimorar:** Adotar saída estruturada validada por `JSON Schema` em evoluções futuras caso a triagem seja integrada a um sistema de abertura automática de chamados.
