<#
Etapa 1.7: gera os arquivos que dependem do seu ambiente.
  1. tipos reais da API  -> apps/frontend/src/api/schema.d.ts   (substitui o placeholder)
  2. lockfile do npm     -> apps/frontend/package-lock.json
  3. lockfile do Python  -> apps/backend/requirements.lock

Uso, na pasta do projeto, com o Docker Desktop aberto:
    powershell -ExecutionPolicy Bypass -File .\scripts\preparar-1-7.ps1
Depois rode scripts\validar.ps1 e faça o commit.
#>
$ErrorActionPreference = "Continue"
$root = $PWD.Path

function Invoke-Step {
    param([string]$Name, [scriptblock]$Command)
    Write-Host "==> $Name" -ForegroundColor Cyan
    $global:LASTEXITCODE = 0
    & $Command
    if ($LASTEXITCODE -ne 0) {
        Write-Host "    FALHOU (codigo $LASTEXITCODE). Cole a saida acima no chat." -ForegroundColor Red
        exit 1
    }
    Write-Host "    OK" -ForegroundColor Green
}

# O requirements.lock e sempre regenerado a partir do pyproject: usa-lo como restricao ao
# adicionar uma dependencia causa conflitos (ex.: boto3 x python-dateutil travado). Por isso
# apagamos o antigo antes de reconstruir; o novo e gerado no ultimo passo.
Remove-Item "apps/backend/requirements.lock" -ErrorAction SilentlyContinue

Invoke-Step "Subir o backend" { docker compose up -d --build backend }

# O backend leva alguns segundos para aceitar conexoes (ao iniciar ele confere o armazenamento).
# Sem esta espera, a geracao dos tipos tentava acessar a API cedo demais (ECONNREFUSED).
Invoke-Step "Aguardar a API ficar pronta" {
    $pronta = $false
    for ($i = 0; $i -lt 40; $i++) {
        curl.exe -fsS http://localhost:8000/api/v1/health *> $null
        if ($LASTEXITCODE -eq 0) { $pronta = $true; break }
        Start-Sleep -Seconds 2
    }
    if (-not $pronta) {
        Write-Host "A API nao respondeu em 80 segundos. Ultimas linhas do log do backend:" -ForegroundColor Yellow
        docker compose logs backend --tail 40
        $global:LASTEXITCODE = 1
    } else {
        $global:LASTEXITCODE = 0
    }
}

Invoke-Step "Gerar tipos reais da API" {
    docker compose run --rm -T -e OPENAPI_URL=http://backend:8000/openapi.json `
        -v "${root}/apps/frontend/src/api:/app/src/api" frontend npm run generate:api
}

Invoke-Step "Gerar package-lock.json" {
    docker compose run --rm -T -v "${root}/apps/frontend:/app" frontend npm install --package-lock-only
}

Invoke-Step "Gerar requirements.lock" {
    docker compose run --rm -T -v "${root}/apps/backend:/out" backend sh -c "pip freeze --exclude-editable > /out/requirements.lock"
}

Write-Host ""
Write-Host "Arquivos gerados:" -ForegroundColor Green
Get-Item "apps/frontend/src/api/schema.d.ts", "apps/frontend/package-lock.json", "apps/backend/requirements.lock" |
    Select-Object Name, Length, LastWriteTime | Format-Table -AutoSize
Write-Host "Proximo passo: powershell -ExecutionPolicy Bypass -File .\scripts\validar.ps1"
