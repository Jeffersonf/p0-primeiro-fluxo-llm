# Triador de Chamados de TI com LLM (P0 — Primeiro Fluxo com LLM)

Aplicação em Python via terminal que utiliza a API do Google Gemini para transformar mensagens livres e desestruturadas de usuários em uma triagem estruturada de atendimento de TI.

## Problema escolhido

> Uma pessoa que atua no atendimento de suporte de TI precisa transformar **mensagens livres e confusas de usuários** em **um resumo padronizado de triagem (categoria, urgência, sistema afetado e próximo passo)**, porque atualmente perde tempo interpretando relatos informais antes de registrar ou encaminhar o chamado.

## Justificativa para o uso de LLM

Relatos reais enviados por WhatsApp, chat ou e-mail chegam com gírias, abreviações, erros de digitação e falta de termos técnicos padronizados (por exemplo: *"o negócio da tela azul travou de novo quando fui emitir nota"*). Regras fixas ou expressões regulares não capturam contexto semântico nem inferem urgência implícita com flexibilidade; um LLM interpreta a linguagem natural livre e organiza a informação de forma consistente.
