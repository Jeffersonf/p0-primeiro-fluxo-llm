# Triador de Chamados de TI com LLM (P0 — Primeiro Fluxo com LLM)

Aplicação em Python via terminal que utiliza a API do Google Gemini (`google-genai`) para transformar relatos livres e desestruturados de usuários em uma triagem padronizada de suporte de TI.

- **Relatório de execução:** [RELATORIO_EXECUCAO.md](./RELATORIO_EXECUCAO.md)
- **Roteiro do vídeo de demonstração:** [ROTEIRO_VIDEO.md](./ROTEIRO_VIDEO.md)
- **Vídeo de demonstração (YouTube não listado):** `[ADICIONAR_LINK_DO_VIDEO_NO_YOUTUBE_AQUI]` *(preencher após gravação e publicação no YouTube com legendas revisadas)*

---

## 1. Problema escolhido

> Uma pessoa que atua no atendimento de suporte de TI precisa transformar **mensagens livres e confusas de usuários** em **um resumo padronizado de triagem (categoria, urgência, sistema afetado e próximo passo)**, porque atualmente perde tempo interpretando relatos informais antes de registrar ou encaminhar o chamado.

## 2. Público-alvo

Analistas e atendentes de suporte técnico (service desk / TI) que recebem solicitações informais por WhatsApp, chat interno ou e-mail.

## 3. Justificativa para utilizar um LLM

Mensagens reais de usuários chegam com gírias, abreviações, erros de digitação e falta de termos técnicos (por exemplo: *"o negócio da tela azul travou de novo quando fui emitir nota"*). Regras fixas ou expressões regulares falham na interpretação semântica de contexto, urgência implícita e síntese. Um LLM consegue compreender linguagem natural livre e padronizar a saída em formato previsível para o atendente.

## 4. Funcionamento da solução

O fluxo é dividido em módulos independentes dentro de `src/triador/`:

1. `config.py`: carrega variáveis do `.env` / ambiente e aplica sobrescritas opcionais da CLI, validando credencial e parâmetros.
2. `logger.py`: registra etapas da execução com filtro `SecretRedactionFilter`, impedindo exposição de chaves de API ou conteúdo sensível.
3. `input_handler.py`: captura a mensagem do chamado (via argumento ou prompt interativo) e bloqueia entradas vazias.
4. `prompt_builder.py`: combina a instrução de sistema com o formato esperado de triagem (`Resumo`, `Categoria`, `Urgência`, `Próximo passo`).
5. `llm_client.py`: chama `client.interactions.create(...)` no SDK `google-genai` e traduz falhas de autenticação, timeout, rede ou indisponibilidade em exceções de domínio amigáveis (`exceptions.py`).
6. `response_parser.py`: valida que o modelo retornou texto não vazio e extrai metadados de uso (tokens).
7. `presenter.py`: exibe no terminal o resultado estruturado ou a mensagem de erro clara para o usuário.
8. `cli.py` e `app.py`: orquestram o fluxo completo e permitem ajustar parâmetros do modelo por flags sem modificar o núcleo do código.

## 5. Limites do projeto

Seguindo o escopo definido para o P0:

- Execução exclusivamente local via terminal (CLI);
- Integração com um único provedor/modelo de LLM por execução (Google Gemini via `google-genai`);
- Sem interface web/gráfica, banco de dados, autenticação de usuários, RAG ou múltiplos agentes;
- Não substitui o sistema de chamados nem executa ações automáticas na rede/infraestrutura; apenas apoia a triagem inicial.

## 6. Requisitos e instalação

- **Versão do Python:** Python `3.11+` (validado em **Python 3.13.12**).
- **Principais bibliotecas:**
  - `google-genai==3.7.0` (SDK oficial do Google Gemini, usando `Interactions API`)
  - `python-dotenv==1.2.4` (carregamento de variáveis de ambiente via `.env`)
  - `pytest==9.2.0` (suíte de testes automatizados locais e simulados)

Passos de instalação em ambiente limpo:

```bash
# 1. Clonar o repositório
git clone https://github.com/Jeffersonf/p0-primeiro-fluxo-llm.git
cd p0-primeiro-fluxo-llm

# 2. Criar e ativar o ambiente virtual
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

# 3. Instalar as dependências exatas
pip install -r requirements.txt
```

## 7. Configuração de acesso ao LLM

1. Gere uma chave de API no [Google AI Studio](https://aistudio.google.com/apikey).
2. Copie o arquivo de exemplo `.env.example` para `.env`:
   ```bash
   cp .env.example .env
   ```
3. Preencha `GEMINI_API_KEY` no arquivo `.env` (nunca versione este arquivo):
   ```dotenv
   GEMINI_API_KEY=sua_chave_aqui
   GEMINI_MODEL=gemini-4-hydrogen
   LLM_TIMEOUT_SECONDS=30
   LLM_MAX_OUTPUT_TOKENS=400
   LLM_TEMPERATURE=0.2
   LLM_THINKING_LEVEL=low
   LOG_LEVEL=INFO
   LOG_FILE=logs/triador.log
   LOG_TO_CONSOLE=false
   ```

### Distinção entre testes reais e simulados

- **Testes simulados (`pytest`):** não consomem cota nem exigem chave real. Simulam respostas do SDK, timeout, falha de conexão, HTTP 503, resposta vazia e rejeição de credencial inválida com redação de segredos.
- **Testes reais com a API do Gemini:** executados via `python app.py` apontando para o serviço real da Google (para testar credencial ausente, credencial inválida real com chave fictícia e chamada bem-sucedida com chave válida no `.env`).

## 8. Execução

Modo interativo (solicita a descrição do chamado no terminal):
```bash
python app.py
```

Modo direto passando o texto por argumento:
```bash
python app.py "Bom dia, o pc da recepcao nao abre o sistema de notas desde cedo e tem fila esperando"
```

Alterando parâmetros do modelo e logs **sem modificar o código-fonte**:
```bash
python app.py --model gemini-4-hydrogen --max-tokens 250 --temperature 0.1 --thinking-level minimal --timeout 20 --verbose "Impressora do financeiro piscando luz laranja"
```

Para consultar todas as flags disponíveis:
```bash
python app.py --help
```

## 9. Exemplos de entrada e saída

### Exemplo 1 — Entrada válida

**Entrada:**
```text
python app.py "oi tudo bem? desde ontem a impressora do financeiro ta piscando luz laranja e nao imprime os boletos, ja desliguei da tomada e nada"
```

**Saída esperada:**
```text
=== Resultado da Triagem ===
Resumo: Impressora do setor financeiro apresenta luz laranja intermitente e falha ao imprimir boletos mesmo após reinicialização.
Categoria: Impressora
Urgência: Alta
Próximo passo: Verificar código de erro/status no painel da impressora e conferir fila de impressão, papel ou atolamento antes de acionar suporte técnico local.

[Tokens totais: 118]
```

### Exemplo 2 — Entrada vazia (bloqueada)

**Entrada:**
```text
python app.py "   "
```

**Saída:**
```text
[Erro] Entrada vazia: descreva o problema do usuário antes de enviar para triagem.
```

### Exemplo 3 — Credencial ausente

**Saída:**
```text
[Erro] Credencial ausente: defina a variável de ambiente GEMINI_API_KEY (por exemplo, no arquivo .env) antes de executar a aplicação.
```

## 10. Execução dos testes

Para rodar toda a suíte de testes locais e simulados (sem chamada real ao LLM):

```bash
pytest -v
```

## 11. Limitações conhecidas

- **Dependência de conectividade e chave externa:** sem acesso à internet ou sem uma `GEMINI_API_KEY` válida configurada localmente, a chamada real ao LLM não ocorre.
- **Formato livre na resposta textual:** a saída segue o template solicitado via prompt (`Resumo`, `Categoria`, `Urgência`, `Próximo passo`), mas não impõe JSON Schema estrito nesta versão para manter o código simples e legível para leitura humana direta no terminal.
- **Sem histórico multi-turno ou memória de chamados:** cada execução analisa um relato isolado, sem consultar base histórica de incidentes.
- **Limite de tamanho de entrada:** entradas com mais de `4000` caracteres são truncadas em `input_handler.py` para evitar consumo excessivo de tokens em relatos colados acidentalmente.

## 12. Marcos de evolução (Git tags)

- `p0-basico`: núcleo funcional mínimo via terminal (`app.py` + `requirements.txt`).
- `p0-intermediario`: modularização por responsabilidade, tratamento de erros, `.env.example`, testes simulados e integração via Pull Request (#1).
- `p0-avancado`: parâmetros externos via CLI/ambiente, logs seguros com redação de segredos, `pyproject.toml`, validação em ambiente limpo, `RELATORIO_EXECUCAO.md` e `ROTEIRO_VIDEO.md`.
