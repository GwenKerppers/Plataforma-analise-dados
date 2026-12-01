# 09. Ambiente e comandos

## Ambiente da dona do projeto
Windows, PowerShell, Docker Desktop. Pasta local: `E:\Plataforma Inteligente de Análise e Inteligência de Dados`. O Claude no chat **não executa** código: ela roda e reporta.

## Subir tudo
```powershell
copy .env.example .env      # só na primeira vez
docker compose up --build   # 1º build: 3 a 10+ min
```
- Frontend http://localhost:5173 · API http://localhost:8000/docs · Health http://localhost:8000/api/v1/health
- Parar: `Ctrl+C` ou `docker compose down` (`-v` apaga volumes/banco).
- O servidor S3 (RustFS) sobe junto com os demais serviços, sem perfil. Console: http://localhost:9001 (credenciais `S3_ACCESS_KEY`/`S3_SECRET_KEY` do `.env`).

## Migrar o .env para o RustFS (etapa 2.1)
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\atualizar-env.ps1
```
Remove as variáveis antigas do MinIO, acrescenta as `S3_*` novas (com uma senha local aleatória) e guarda a cópia anterior em `.env.bak`. Depois suba de novo com `docker compose up -d --build`. Se o volume antigo do MinIO existir, `docker volume ls` mostra `..._minio_data`; pode ser removido com `docker volume rm`.

## Validar tudo de uma vez
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\validar.ps1
```
Sobe os serviços e roda migrações, ruff, pytest, typecheck, vitest e build. Escreve `validacao.log` (completo) e `validacao-resumo.txt` (só o final das etapas que falharam; é o que se cola no chat). Ambos estão no `.gitignore`.

## Gerar lockfiles e tipos da API (etapa 1.7)
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\preparar-1-7.ps1
```
Gera `apps/frontend/src/api/schema.d.ts` (tipos reais), `apps/frontend/package-lock.json` e `apps/backend/requirements.lock`. Depois rode `validar.ps1` e commite os três. Ao mudar endpoints ou schemas do backend, rode o script de novo (o CI falha se o `schema.d.ts` ficar desatualizado).

## Ver o link de redefinição de senha (só desenvolvimento)
Nenhum e-mail é enviado. Peça o link em http://localhost:5173/forgot-password e procure no log do backend:
```powershell
docker compose logs backend --tail 50 | Select-String "redefinição"
```
A linha (JSON) tem o campo `link`; abra-o no navegador. O link vale por 30 minutos e uma vez.

## Testes
Backend, pelo Docker (sem instalar Python):
```powershell
docker compose run --rm backend ruff check .
docker compose run --rm backend pytest
docker compose run --rm backend alembic upgrade head   # aplica as migrações no banco de desenvolvimento
docker compose run --rm backend alembic current
```
Frontend, pelo Docker (não exige Node instalado):
```powershell
docker compose build frontend
docker compose run --rm frontend npm run typecheck
docker compose run --rm frontend npm test
docker compose run --rm frontend npm run build
```
Gerar os tipos da API (backend no ar; grava o arquivo na sua pasta):
```powershell
docker compose up -d backend
docker compose run --rm -e OPENAPI_URL=http://backend:8000/openapi.json -v "${PWD}/apps/frontend/src/api:/app/src/api" frontend npm run generate:api
```

## Git (primeiro envio)
```bash
git add .
git status        # confirmar que .env NÃO aparece
git commit -m "chore: fase 0 - arquitetura e estrutura inicial"
git push origin main
```
Se pedir login: usar navegador ou Personal Access Token. Se o branch for `master`: `git branch -M main`.

## Problemas conhecidos
| Sintoma | Causa / solução |
|---|---|
| `pull access denied for minio/minio` | Imagens da MinIO foram removidas. O projeto usa RustFS desde a etapa 2.1 (ADR-007): atualizar o compose e rodar `scripts/atualizar-env.ps1` |
| Erros "No such image" de postgres/redis junto com o do MinIO | Consequência: o Compose abortou os pulls |
| Variável obrigatória faltando (`S3_ACCESS_KEY`, `S3_SECRET_KEY`, `POSTGRES_PASSWORD`...) | Rodar `scripts/atualizar-env.ps1` (S3) ou conferir o `.env` |
| Build do backend falha com `ResolutionImpossible` / `conflicting dependencies` | O `requirements.lock` antigo trava versões incompatíveis com uma dependência nova (ocorreu com boto3 x python-dateutil 4.0.0). Apagar `apps/backend/requirements.lock` e rodar `preparar-1-7.ps1`, que o regenera. Sempre que mudar dependências no `pyproject.toml`, regenerar o lock |
| `preparar-1-7.ps1`: `ECONNREFUSED` ao gerar os tipos da API | Corrida: o backend recém-reiniciado ainda não aceitava conexões. O script agora espera `/health`. Conferir também `docker compose logs backend --tail 30` para descartar erro na inicialização |
| `failed to connect to the docker API ... dockerDesktopLinuxEngine` | O Docker Desktop não está rodando: abrir, esperar o motor ficar pronto (`docker info` responde) e repetir |
| Backend não sobe e o log mostra `Traceback` ao importar (`TypeError`, `ImportError`...) | Erro de código na inicialização. O `preparar-1-7.ps1` mostra o final do log; colar no chat. Exemplo real: método `list` na classe sombreando o tipo `list` |
| `/health/ready` mostra `storage: error` | RustFS fora do ar, credenciais diferentes das do servidor ou bucket inacessível: `docker compose logs rustfs` e conferir `S3_*` no `.env`. Se trocou a senha S3 depois do primeiro uso, apague o volume (`docker compose down -v`) |
| Banco com usuário antigo `datamind` | `docker compose down -v` (volume antigo) |
| `ruff`/`pytest`: `Failed to initialize cache ... Permission denied` | `/srv` pertencia ao root. Corrigido no Dockerfile (`chown`); exige `docker compose build backend`. Sem rebuild: `ruff check --no-cache .` e `pytest -p no:cacheprovider` |
| Build lento / parece parado | Normal no primeiro `npm install`/`pip install`; esperar ~10 min antes de suspeitar |
