<#
Valida o projeto inteiro de uma vez (Windows / PowerShell) e grava o resultado em arquivos.

Uso, na pasta do projeto (onde está o docker-compose.yml), com o Docker Desktop aberto:
    powershell -ExecutionPolicy Bypass -File .\scripts\validar.ps1

Gera:
    validacao.log          saída completa de todas as etapas
    validacao-resumo.txt   só o final das etapas que falharam (é isto que você cola no chat)
#>
$ErrorActionPreference = "Continue"
$logFile = "validacao.log"
$summaryFile = "validacao-resumo.txt"
Set-Content -Path $logFile -Value "Validação iniciada em $(Get-Date -Format s)" -Encoding UTF8
Set-Content -Path $summaryFile -Value "" -Encoding UTF8
$results = @()

# Etapa 2.1 em diante: o .env precisa das variaveis do armazenamento S3.
if (-not (Test-Path ".env") -or -not (Select-String -Path ".env" -Pattern "^S3_ACCESS_KEY=.+" -Quiet)) {
    Write-Host "O .env nao tem as variaveis do armazenamento S3 (S3_ACCESS_KEY, S3_SECRET_KEY...)." -ForegroundColor Red
    Write-Host "Rode antes: powershell -ExecutionPolicy Bypass -File .\scripts\atualizar-env.ps1"
    exit 1
}

function Invoke-Step {
    param([string]$Name, [scriptblock]$Command)
    Write-Host "==> $Name" -ForegroundColor Cyan
    $global:LASTEXITCODE = 0
    $output = (& $Command 2>&1 | Out-String)
    $code = $LASTEXITCODE
    Add-Content -Path $logFile -Value "`n===== $Name (codigo $code) =====`n$output" -Encoding UTF8
    $ok = ($code -eq 0)
    if (-not $ok) {
        $tail = ($output -split "`r?`n") | Select-Object -Last 60
        Add-Content -Path $summaryFile -Value "`n===== FALHOU: $Name =====" -Encoding UTF8
        Add-Content -Path $summaryFile -Value $tail -Encoding UTF8
    }
    $label = if ($ok) { "OK" } else { "FALHOU" }
    $color = if ($ok) { "Green" } else { "Red" }
    $script:results += [pscustomobject]@{ Etapa = $Name; Resultado = $label }
    Write-Host "    $label" -ForegroundColor $color
}

Invoke-Step "Subir os servicos (build)" { docker compose up -d --build }

Invoke-Step "API responde (health/ready)" {
    for ($i = 0; $i -lt 30; $i++) {
        curl.exe -fsS http://localhost:8000/api/v1/health/ready *> $null
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep -Seconds 2
    }
    curl.exe -fsS http://localhost:8000/api/v1/health/ready
}

Invoke-Step "Frontend responde (porta 5173)" {
    for ($i = 0; $i -lt 30; $i++) {
        curl.exe -fsS -o NUL http://localhost:5173 *> $null
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep -Seconds 2
    }
    curl.exe -fsS -o NUL http://localhost:5173
}

Invoke-Step "Backend: migracoes (alembic upgrade head)" { docker compose run --rm -T backend alembic upgrade head }
Invoke-Step "Backend: ruff" { docker compose run --rm -T backend ruff check . }
Invoke-Step "Backend: pytest" { docker compose run --rm -T backend pytest }
Invoke-Step "Frontend: typecheck" { docker compose run --rm -T frontend npm run typecheck }
Invoke-Step "Frontend: testes (vitest)" { docker compose run --rm -T frontend npm test }
Invoke-Step "Frontend: build" { docker compose run --rm -T frontend npm run build }

Add-Content -Path $logFile -Value "`n===== docker compose ps =====`n$(docker compose ps | Out-String)" -Encoding UTF8

Write-Host ""
$results | Format-Table -AutoSize
$failed = @($results | Where-Object { $_.Resultado -ne "OK" })
if ($failed.Count -eq 0) {
    Write-Host "Tudo passou. Pode fazer o commit." -ForegroundColor Green
    exit 0
}
Write-Host "$($failed.Count) etapa(s) falharam." -ForegroundColor Red
Write-Host "Abra o arquivo validacao-resumo.txt e cole o conteudo no chat."
exit 1
