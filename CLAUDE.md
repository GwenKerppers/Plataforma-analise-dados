# Instruções para o Claude neste projeto (arquivo LOCAL: não vai para o GitHub)

Leia **docs/context/README.md** antes de qualquer tarefa e, em especial, `docs/context/04-estado-atual.md`.

## O projeto
- Projeto de **estudo/portfólio** (para avaliadores de entrevista), chamado Plataforma de Análise de Dados.
- Monólito modular: React + FastAPI + Celery + PostgreSQL + Redis + RustFS (S3). Desenvolvimento incremental por fases (ver `06-roadmap-e-backlog.md`).
- Estado: Fases 0 e 1 concluídas e validadas. Fase 2 (importação e dados) em andamento; a situação exata de cada etapa está em `04-estado-atual.md`.

## Como trabalhar com a dona do projeto
- Responda em **português do Brasil**. Ela não é especialista em infraestrutura: passos numerados, comandos prontos para PowerShell/Windows, e peça a saída exata de erros (de preferência só o final do log).
- O Claude no chat **não executa** código nem Docker. Tudo é validado por ela na máquina dela. Nunca declare que algo foi testado sem ter executado; diga o que foi e o que não foi verificado.
- **Um commit por etapa**, depois de validada. Não empilhe etapas novas sobre código ainda não validado: pergunte o resultado antes de seguir.
- Se ela disser só "continuar" sem relatar o resultado da última validação, pergunte como terminou.

## Scripts (pasta `scripts/`)
- `validar.ps1`: valida tudo e gera `validacao-resumo.txt` (o que falhou; é o que ela cola no chat).
- `preparar-1-7.ps1`: regenera os tipos da API (`schema.d.ts`), o `package-lock.json` e o `requirements.lock`. Rodar sempre que mudar endpoints/schemas do backend **ou as dependências** do `pyproject.toml`.
- `atualizar-env.ps1`: migra o `.env` para o RustFS (já executado na etapa 2.1).

## Lições aprendidas (não repetir)
- **Lockfile de Python:** nunca usar o `requirements.lock` antigo como restrição ao adicionar dependência (conflito boto3 x python-dateutil). Ele é apagado e regenerado a partir do `pyproject.toml` pelo `preparar-1-7.ps1`.
- Dependências transitivas não travadas quebram sozinhas com o tempo (ex.: kombu x redis-py): preferir sempre regenerar o lock.
- O zip **sobrescreve** `schema.d.ts` com um placeholder: depois de extrair, rodar `preparar-1-7.ps1`.
- O zip não traz `.env`, `.git`, `package-lock.json` nem `requirements.lock`.
- Variáveis novas obrigatórias em `Settings` quebram o `.env` existente: oferecer script de migração do `.env`.
- Medir linhas em **caracteres** (como o ruff), não em bytes.
- Ao verificar documentos, conferir que as edições foram realmente aplicadas (`\n` literal dentro de Python não quebra linhas).

- **Nunca nomear método de classe como tipo embutido** (`list`, `dict`, `set`...): dentro do corpo da classe o nome passa a valer para as anotações seguintes (`list[X]` virava o método) e a aplicação nem sobe. Nomear `list_datasets`, `list_versions` etc. O sandbox do Claude não importa o app (sem dependências): erros de importação só aparecem na máquina dela, então revisar com cuidado nomes e anotações.

## Commits e Git
- Todo comando de commit deve mandar conferir no `git status` que **não** aparecem `.env`, `.env.bak`, `validacao*` nem `CLAUDE.md`.
- Ao final de cada tarefa, atualize `docs/context/04-estado-atual.md`.

## Este arquivo
Está no `.gitignore` e existe só no computador dela (nunca incluir em commits). Mantenha-o atualizado aqui e entregue no zip; avise que o zip sobrescreve a cópia local. Se ela editar o arquivo à mão, peça que guarde uma cópia antes de extrair um zip novo.
