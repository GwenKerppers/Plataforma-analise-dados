# 04. Estado atual

> **Atualize este arquivo ao final de cada tarefa.** Última atualização: 2026-11-22.

## Fase atual
**Fase 0: arquitetura e ambiente.** Status: **em validação** (não concluída).

## Validação das etapas 1.1 a 1.3 (confirmada por execução)
Na máquina da dona do projeto: `docker compose run --rm backend pytest` = **42 passed**; `ruff check .` = All checks passed; `alembic upgrade head` sem erro. Dockerfile ajustado (chown de /srv) para ruff/pytest funcionarem como usuário não-root. Commit das etapas 1.1 a 1.3 feito pela dona do projeto (confirmar o hash do push quando informado). Não conferidos ainda: `/api/v1/health/ready` no navegador e o frontend ("API: ok").

**Etapa 1.6 (telas de cadastro e login): escrita, NÃO validada (depende da 1.5 compilar).** Tailwind 3.4.13 (+ postcss 8.4.47, autoprefixer 10.4.20), react-hook-form 7.53.0, zod 3.23.8, @hookform/resolvers 3.9.0, @testing-library/user-event 14.5.2. Arquivos: `components/ui/{Button,TextField,Alert}.tsx` (campos com label, `aria-invalid` e `aria-describedby`), `layouts/AuthLayout.tsx`, `features/auth/{schemas,LoginPage,RegisterPage}`, `errors/describeError.ts` (mensagens em português; 429 e 5xx tratados; código de suporte = request_id), `index.css`, `tailwind.config.js`, `postcss.config.js`. Validação no cliente é só UX (regra real: backend). Erros 409 e 422 do servidor são mapeados para os campos. Testes novos: `schemas.test.ts`, `LoginPage.test.tsx`, `RegisterPage.test.tsx`. Verificado aqui: apenas sintaxe (nenhum erro TS1xxx). Não executado: vitest, tsc completo, build, navegador. Ainda sem: recuperação de senha, página de sessões, tela de perfil, modo escuro.

**Etapa 1.5 (frontend base): escrita, parcialmente verificada.** Arquivos em `apps/frontend/src`: `api/{client,errors,types}.ts` (access token em memória, renovação única em 401, ApiError a partir de Problem Details), `api/schema.d.ts` (**PLACEHOLDER à mão; substituir rodando `npm run generate:api` com o backend no ar e commitar**), `features/auth/*` (AuthContext, AuthProvider, ProtectedRoute, páginas de login/cadastro **só placeholders**, serão feitas na 1.6), `errors/ErrorBoundary.tsx`, `app/{AppRoutes,queryClient}`, layout e painel mínimos. Dependências novas: react-router-dom 6.26.2, @tanstack/react-query 5.59.0, vitest 2.1.2, @testing-library/{react 16.0.1, dom 10.4.0, jest-dom 6.5.0}, jsdom 25.0.1, openapi-typescript 7.4.1. Scripts: `test`, `generate:api`; `build` agora é `tsc --noEmit && vite build`. CI roda `npm test`. ADR-011. **Verificado no ambiente do Claude:** a lógica do cliente (`client.ts`/`errors.ts`) compilada em modo estrito e executada no Node: 12 verificações passaram (renovação única, retry em 401, erros, 204, rede); sintaxe TSX sem erros. **NÃO executado:** `vitest` (4 arquivos de teste), `tsc` completo com as bibliotecas, `vite build`, nem o app no navegador.

**Etapa 1.4: escrita, NÃO validada.** Rate limiting no Redis (`core/rate_limit.py`, config em `Settings`), endpoints `GET /users/me/sessions`, `DELETE /users/me/sessions/{id}`, `DELETE /users/me/sessions`, e testes: `test_rate_limit.py` (limitador com Redis real + endpoints com limites baixos), `test_isolation.py` (dois usuários: não leem nem revogam sessões um do outro; 404 idêntico para sessão alheia e inexistente). CI agora tem serviço Redis. ADR-010. Validar com `docker compose run --rm backend pytest` (contagem estática: 62 testes = 42 anteriores + 8 de rate limit + 12 de isolamento; vale o número que o pytest reportar).

### Histórico: primeira execução de testes (etapas 1.1 a 1.3)
`docker compose run --rm backend pytest`: **39 passaram, 1 falhou** (40 coletados). A falha era um bug do próprio teste (`test_invalid_request_id_is_replaced` usava acentos em cabeçalho HTTP, que o httpx não aceita); corrigido com valores ASCII parametrizados. Confirmado por execução: autenticação (16 testes), esquema e migração 0001 sem drift (8), segurança (8). `ruff check` ainda não confirmado (falhou antes por permissão do cache; Dockerfile corrigido). Ainda não conferidos: `/api/v1/health/ready`, `alembic upgrade head` no banco real e o frontend.

## Validação das etapas 1.4 a 1.6 (confirmada pela dona do projeto)
Ela rodou `scripts/validar.ps1` e relatou que **todas as etapas deram OK**: subida dos serviços, health/ready, frontend na porta 5173, `alembic upgrade head`, `ruff`, `pytest`, `typecheck`, `vitest` e `build`. (A saída detalhada não foi enviada; a contagem esperada de testes do backend é 62.) Ainda não confirmados por ela: o fluxo manual no navegador (cadastro, F5 mantendo a sessão, cookie HttpOnly, aviso de muitas tentativas) e o resultado do CI no GitHub (aba Actions).

**Etapa 1.7: escrita, NÃO executada.** Dockerfiles usam `requirements.lock` e `package-lock.json` quando existirem (senão instalam como antes); CI com `npm ci`/constraints condicionais e novo job `api-types` (exporta o OpenAPI do app, gera os tipos com openapi-typescript e faz `diff` com `schema.d.ts`; falha se divergirem). `scripts/preparar-1-7.ps1` gera, via Docker, o `schema.d.ts` real, o `package-lock.json` e o `requirements.lock`. Depois: rodar `validar.ps1` e commitar os três arquivos. O job `api-types` nunca foi executado; se der diferença só de formatação, ajustar.

## Etapa 1.7 (confirmada pela dona do projeto)
Ela relatou que `preparar-1-7.ps1`, `validar.ps1` e o commit deram certo: `schema.d.ts` real, `package-lock.json` e `requirements.lock` existem no repositório. O resultado do CI no GitHub (aba Actions, incluindo o job `api-types`) **ainda não foi informado**.

## Decisão de processo (2026-11-28)
`CLAUDE.md` deixou de ser versionado: entrou no `.gitignore` e deve ser removido do índice do Git com `git rm --cached CLAUDE.md` (o arquivo local é mantido). Continua sendo atualizado nos arquivos do computador e entregue no zip; não deve ser commitado. As versões antigas dele permanecem no histórico dos commits anteriores.

## Etapa 1.8: recuperação de senha e PATCH /users/me (escrita, NÃO executada)
Backend: tabela `password_reset_tokens` (migração `0002`), `authentication/password_reset.py`, `infrastructure/mailer.py` (`EmailSender`; só `LogEmailSender`, recusado fora de development), endpoints `POST /auth/password-reset/request|confirm` e `PATCH /users/me`, novos limites em `Settings`, `.env.example` com `EMAIL_BACKEND` e `FRONTEND_BASE_URL`. Frontend: `ForgotPasswordPage`, `ResetPasswordPage`, rotas `/forgot-password` e `/reset-password`, link no login, tipos novos. ADR-012. Testes esperados (contagem estática): backend 85 (antes 62), frontend 55. **Ao aplicar, rodar `preparar-1-7.ps1` primeiro** (regenera `schema.d.ts`; o zip traz um placeholder atualizado que sobrescreve o real) e depois `validar.ps1`; o CI `api-types` falha se o `schema.d.ts` não for regenerado. Não há novas dependências (Python ou npm). Fluxo manual: o link de redefinição aparece em `docker compose logs backend`.

## Fase 1 concluída
A dona do projeto confirmou que as etapas 1.7 e 1.8 (recuperação de senha, `PATCH /users/me`) passaram em `preparar-1-7.ps1` + `validar.ps1` e foram commitadas. O CI do GitHub (aba Actions) segue sem confirmação. `CLAUDE.md` foi removido do Git e é só local.

## Fase 2: importação e dados (em andamento)
Decisão: servidor S3 = **RustFS** (ADR-007, aceito). Plano: 2.1 armazenamento S3 · 2.2 modelos de datasets e versões · 2.3 tarefas assíncronas (`processing_tasks`, Celery, `GET /tasks/{id}`) · 2.4 upload seguro e prévia · 2.5 confirmação, Parquet e versionamento · 2.6 gerenciamento (listar, buscar, renomear, excluir, histórico) · 2.7 telas. Dependências previstas: boto3 (já), pandas, pyarrow, openpyxl, xlrd, charset-normalizer. Pendente: confirmar suporte a `.xls` (proposta: aceitar com limites e aviso).

**Etapa 2.1 (armazenamento S3): VALIDADA e commitada** (a dona do projeto relatou `preparar-1-7.ps1` + `validar.ps1` OK após apagar o `requirements.lock` antigo; antes houve conflito boto3 x python-dateutil). Pendente opcional: travar a imagem do RustFS pelo digest em `S3_IMAGE`. Descrição original da etapa: `infrastructure/storage.py` (`ObjectStorage`, `S3Storage` sobre boto3 `~=1.37.0`, `wait_until_ready`), `Settings` com `S3_ENDPOINT_URL`, `S3_BUCKET`, `S3_REGION`, `S3_ACCESS_KEY`, `S3_SECRET_KEY` (**chaves obrigatórias: o app não sobe sem elas**), `/health/ready` agora checa o storage, a API cria o bucket ao subir (não falha se o storage estiver fora), serviço `rustfs` no Compose (substitui o `minio`; console em `127.0.0.1:9001`), CI com serviço RustFS (não executado). Testes novos: `test_storage.py` (13, contra servidor real, incluindo multipart de 12 MB) e `test_health_ready.py` (2). Verificado aqui: sintaxe, e a lógica do `S3Storage` contra um cliente falso (14 verificações: criação do bucket, mapeamento de erros, paginação, remoção por prefixo). **Não verificado:** imagem e configuração reais do RustFS (variáveis `RUSTFS_*`, permissões do volume `/data`), boto3 contra o RustFS, o CI. **Problema encontrado na 1ª execução:** o build falhou com `ResolutionImpossible`: o `requirements.lock` antigo fixava `python-dateutil==4.0.0` e o boto3 1.37 exige `<3.0.0`. Correção: `preparar-1-7.ps1` agora apaga o lock antes do build e o regenera ao final (o lock é derivado do `pyproject.toml`, não uma restrição fixa). `atualizar-env.ps1` já foi executado com sucesso pela dona do projeto; o RustFS baixou (`rustfs/rustfs:latest`). **Ao aplicar:** rodar `scripts/atualizar-env.ps1` (migra o `.env` do MinIO para o RustFS), depois `preparar-1-7.ps1` (lock do Python) e `validar.ps1`.

**Etapa 2.2 (modelo e API de datasets): escrita, NÃO executada.** Migração `0003` (`datasets`, `dataset_versions`, `dataset_columns`), módulo `app/modules/datasets/` (domain, models, repositories, services, schemas, api), `core/pagination.py` (`Page`), erro `StorageUnavailableError` (503). Endpoints: `POST/GET /datasets`, `GET/PATCH/DELETE /datasets/{id}`, `GET /datasets/{id}/versions[/{numero}]` (listagem paginada, ordenável, com busca; exclusão limpa o storage antes do banco, recusa com 409 se houver versão em PROCESSING e responde 503 mantendo o dataset se o storage cair). Isolamento: dataset alheio = 404 idêntico ao inexistente. ADR-013. `dataset_importations` fica para a 2.4. Testes novos: `test_dataset_schema.py` (16, restrições e cascatas) e `test_datasets_api.py` (41, incluindo isolamento e storage real); total estático esperado do backend: **157** (vale o que o pytest reportar). **Ao aplicar:** extrair o zip, rodar `preparar-1-7.ps1` (regenera `schema.d.ts` com os novos endpoints; o CI `api-types` falha se não for regenerado) e `validar.ps1`. Não há dependências novas. Verificado aqui: apenas sintaxe e tamanho de linhas. **Bug encontrado na 1ª execução (corrigido):** o método `DatasetService.list` sombreava o tipo `list` nas anotações seguintes da classe e o backend não subia (`TypeError: 'function' object is not subscriptable`); renomeado para `list_datasets`. Também: `preparar-1-7.ps1` agora espera `/health` antes de gerar os tipos e mostra o log do backend se a API não subir.

## Fase 1 (histórico)
Etapas: 1.1 base do backend, 1.2 modelos de identidade + migração, 1.3 endpoints de auth, 1.4 rate limit e testes de isolamento, 1.5 frontend base, 1.6 telas de login/cadastro, 1.7 CI e lockfiles. Reset de senha por e-mail fica no fim da Fase 1, com envio **somente de desenvolvimento** (grava o link no log), identificado como tal.

**Etapa 1.1: escrita, NÃO validada.** Contém: logging JSON com request_id (`core/logging.py`), middleware de request-id (`core/middleware.py`), erros de domínio + Problem Details RFC 9457 (`core/errors.py`), sessão SQLAlchemy e `Base` com naming convention (`infrastructure/database.py`), `GET /api/v1/health/ready` (checa banco e Redis, 503 se falhar), Alembic configurado (sem migrações ainda), 7 testes em `tests/test_core.py` (não dependem de banco). Sem novas dependências. Validar com: `docker compose run --rm backend pytest` e `ruff check .`; testar também `/api/v1/health/ready` e `docker compose run --rm backend alembic current`.

**Etapa 1.2: escrita, NÃO validada.** Modelos `User` (`modules/users/models.py`) e `UserSession` (`modules/authentication/models.py`), registro em `modules/models_registry.py`, migração `0001` escrita à mão (sem rodar o autogenerate), `tests/conftest.py` (cria o banco `<nome>_test` e aplica as migrações) e `tests/test_identity_models.py` (7 testes de banco, incluindo um que compara modelos x migração). Decisões: sem relationship ORM entre módulos; cascade de sessões no banco; e-mail em minúsculas garantido por CHECK; ids UUID v4 (UUID v7 não existe na stdlib do Python 3.12). Validar com: `docker compose run --rm backend alembic upgrade head` e `docker compose run --rm backend pytest`.

**Etapa 1.2: escrita, NÃO validada.** Modelos `User` (`modules/users/models.py`) e `UserSession` (`modules/authentication/models.py`), `TimestampMixin`, registro central de modelos (`infrastructure/model_registry.py`, usar também no Alembic), migração `0001_users_and_user_sessions`, fixtures de banco (`tests/conftest.py`: cria banco `<nome>_test`, aplica migrações) e 8 testes em `tests/test_identity_schema.py` (inclui teste de drift migração x modelos, unicidade, check de e-mail minúsculo, cascade, consistência de revogação). CI agora sobe PostgreSQL. ADR-008 registra o modelo. **Atenção ao aplicar:** durante a montagem apareceram arquivos de um rascunho anterior conflitante (outra migração 0001, `models_registry.py`, `test_identity_models.py`); foram removidos. Se algum deles existir na sua pasta, apague: duas migrações `0001` quebram o Alembic. Validar com `docker compose run --rm backend pytest` e `... alembic upgrade head`.

**Etapa 1.3: escrita, NÃO validada (depende de 1.1 e 1.2 passarem).** Endpoints `POST /auth/register|login|refresh|logout` e `GET /users/me`. Código em `modules/authentication/{security,schemas,repositories,services,dependencies,api}.py` e `modules/users/{schemas,repositories,api}.py`. Novas dependências: argon2-cffi 23.1.0, PyJWT 2.9.0, email-validator 2.2.0. **`JWT_SECRET` agora é obrigatório** (mín. 32 caracteres; `.env.example` já tem a variável, então um `.env` copiado dele funciona). Testes: `tests/test_security.py` (sem banco) e `tests/test_auth.py` (integração, usa o banco `<nome>_test`). Detalhes e trade-offs no ADR-009. Pendente: rate limiting, sessões (listar/revogar), `PATCH /users/me`, recuperação de senha.

## Existe da Fase 0 (gerado; parte validada, ver tabela)
- Esqueleto do monorepo, docker-compose (db, redis, backend, worker, frontend; minio opcional), CI (ruff, pytest, typecheck, build).
- Backend: FastAPI com `GET /api/v1/health`, config (pydantic-settings), app Celery, 1 teste (`test_health.py`).
- Frontend: Vite + React + TS mínimo que consulta o health.
- Docs: README, visão de arquitetura, ADRs 001-007, esta pasta de contexto.

## Validação
| Item | Resultado |
|---|---|
| `docker compose up --build` | **Em andamento** na máquina da dona do projeto (Windows, Docker Desktop). Primeiro build lento. Falha anterior causada pela imagem do MinIO (já corrigida no compose; ela precisa usar o arquivo novo) |
| `GET /api/v1/health` = ok | **Confirmado** nos logs do backend (200 OK) |
| Frontend em :5173 mostra "API: ok" | Não confirmado |
| `pytest` / `ruff` | Não executado |
| `npm run typecheck` / `build` | Não executado |
| Push para o GitHub | **Não feito**. O repositório remoto está vazio |

## Problemas encontrados na validação
- Worker falhou: `kombu` (dependência transitiva do Celery) exigiu redis-py >= 6.1.0 e o projeto fixava 5.1.1. Corrigido para `redis==6.1.0` (a confirmar após rebuild). Lição: dependências transitivas não estão fixadas; gerar lockfile.

- Frontend mostrou "API: error": faltava CORS no backend. Adicionado `CORSMiddleware` (origens em `cors_origins`, config.py). A confirmar após rebuild.
- Os três problemas (MinIO, redis/kombu, CORS) estão registrados no README.

## Pendências imediatas
1. Concluir e confirmar a validação local acima.
2. Primeiro commit/push ao GitHub (verificar que `.env` não aparece no `git status`).
3. Gerar lockfiles (`package-lock.json`; Python a definir).
4. Fixar versões de dependências revisadas (as atuais são de 2024 e podem estar defasadas).

## Riscos / limitações conhecidas
- Todo o código foi escrito sem execução automatizada no ambiente do Claude.
- Sem bucket/servidor S3 até o ADR-007 ser resolvido (necessário só na Fase 2).
- Sem readiness check de dependências no `/health` (previsto na Fase 1).

## Próxima etapa
Fase 1: Alembic, modelos de identidade, registro/login/refresh/logout, testes de isolamento. Só iniciar após a Fase 0 validada.
