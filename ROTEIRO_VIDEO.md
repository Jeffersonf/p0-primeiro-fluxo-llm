# Roteiro do Vídeo de Demonstração (Máx. 5 minutos)

**Configuração recomendada para publicação:**
- Gravação de tela com terminal e editor visíveis (fonte grande e legível, ex.: 14–16 pt).
- Duração alvo: **3m30s a 4m30s** (sem ultrapassar 5 minutos).
- Publicar no **YouTube como Não Listado** e **revisar as legendas automáticas**.
- Antes de gravar, crie o arquivo `.env` local (copiando `.env.example`) e preencha sua `GEMINI_API_KEY` real.

---

## Checklist rápido dos 6 tópicos obrigatórios

1. **Problema (0:00 – 0:35):**
   - Apresente em 1 frase: *"Atendentes de suporte de TI recebem mensagens livres e confusas de usuários e precisam transformá-las em uma triagem padronizada com resumo, categoria, urgência e próximo passo."*
   - Explique rapidamente por que um LLM faz sentido (gírias, erros de digitação e urgência implícita que regex/regras fixas não capturam).

2. **Solução e organização do repositório (0:35 – 1:25):**
   - Mostre o repositório no GitHub (`Jeffersonf/p0-primeiro-fluxo-llm`), destacando as 3 tags (`p0-basico`, `p0-intermediario`, `p0-avancado`) e o Pull Request #1.
   - Mostre rapidamente a estrutura em `src/triador/`: `config.py`, `input_handler.py`, `prompt_builder.py`, `llm_client.py`, `response_parser.py`, `presenter.py`, `logger.py`.

3. **Execução normal ao vivo (1:25 – 2:25):**
   - No terminal com o `.venv` ativo e `.env` configurado com sua chave real, rode:
     ```powershell
     python app.py "oi tudo bem? desde ontem a impressora do financeiro ta piscando luz laranja e nao imprime os boletos, ja desliguei da tomada e nada"
     ```
   - Narre a entrada enviada, o modelo chamado (`gemini-4-hydrogen`) e os 4 campos exibidos na resposta + contagem de tokens.
   - Mostre rapidamente que é possível trocar parâmetros sem mexer no código, por exemplo:
     ```powershell
     python app.py --max-tokens 250 --thinking-level minimal --verbose "Meu notebook nao conecta no wifi da reuniao"
     ```

4. **Tratamento de falha ao vivo (2:25 – 3:15):**
   - Demonstre entrada vazia bloqueada:
     ```powershell
     python app.py "   "
     ```
   - Demonstre credencial inválida sem vazar segredo (usando variável temporária na sessão):
     ```powershell
     $env:GEMINI_API_KEY="chave-invalida-demo"
     python app.py "Sistema de notas fora do ar"
     Remove-Item Env:GEMINI_API_KEY
     ```
   - Mostre a mensagem amigável exibida no terminal e abra `logs/triador.log` mostrando que nem a chave nem o texto do chamado foram gravados.
   - Rode `pytest -v` para mostrar os 20 testes locais/simulados passando.

5. **Decisão técnica relevante (3:15 – 3:55):**
   - Explique a proteção de credenciais (`.env` fora do Git, `.env.example`, `SecretRedactionFilter` nos logs) e o mapeamento de exceções do SDK (`BadRequestError` 400 `API_KEY_INVALID`, timeout, indisponibilidade 503) para mensagens compreensíveis ao usuário.

6. **Reflexão final e uso de IA (3:55 – 4:30):**
   - Comente uma limitação conhecida (dependência de chave/internet e saída textual por template sem JSON Schema rígido nesta versão).
   - Declare como a IA foi usada como apoio (estruturação, testes e revisão pela documentação oficial do SDK) e que tudo foi revisado, testado e validado em ambiente limpo.
