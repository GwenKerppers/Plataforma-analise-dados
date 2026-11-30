# Instruções para o Claude neste projeto (arquivo LOCAL: não vai para o GitHub)

Leia **docs/context/README.md** antes de qualquer tarefa e, em especial, `docs/context/04-estado-atual.md`.

## O projeto
- Projeto de **estudo/portfólio** (para avaliadores de entrevista), chamado Plataforma de Análise de Dados.
- Monólito modular: React + FastAPI + Celery + PostgreSQL + Redis. Desenvolvimento incremental por fases (ver `06-roadmap-e-backlog.md`).

## Como trabalhar com a dona do projeto
- Responda em **português do Brasil**. Ela não é especialista em infraestrutura: passos numerados, comandos prontos para PowerShell/Windows, e peça a saída exata de erros.
- O Claude no chat **não executa** código nem Docker. Tudo é validado por ela na máquina dela. Nunca declare que algo foi testado sem ter executado; diga o que foi e o que não foi verificado.
- **Um commit por etapa**, depois de validada. Não empilhe etapas novas sobre código ainda não validado: pergunte o resultado antes de seguir.
- Validação: `scripts/validar.ps1` (gera `validacao-resumo.txt` com o que falhou). Tipos da API e lockfiles: `scripts/preparar-1-7.ps1`.
- Entrega: zip completo e acumulado do projeto. O zip não traz `.env`, `.git`, `package-lock.json` nem `requirements.lock`. Após mudar endpoints do backend, ela deve rodar `preparar-1-7.ps1` (o zip traz um `schema.d.ts` provisório).
- Ao final de cada tarefa, atualize `docs/context/04-estado-atual.md`.

## Este arquivo
Está no `.gitignore` e existe só no computador dela. Mantenha-o atualizado aqui, nunca o inclua em commits.
