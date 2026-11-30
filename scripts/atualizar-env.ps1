<#
Atualiza o seu .env para o armazenamento RustFS (etapa 2.1).
Remove as variaveis antigas do MinIO e as S3_* anteriores, e acrescenta o bloco novo,
com uma senha local aleatoria. Faz copia de seguranca em .env.bak (ignorada pelo Git).

Uso, na pasta do projeto:
    powershell -ExecutionPolicy Bypass -File .\scripts\atualizar-env.ps1
#>
$envFile = ".env"
if (-not (Test-Path $envFile)) {
    Write-Host "Arquivo .env nao encontrado. Rode antes: copy .env.example .env" -ForegroundColor Red
    exit 1
}

Copy-Item $envFile ".env.bak" -Force

$kept = Get-Content $envFile -Encoding UTF8 |
    Where-Object { $_ -notmatch '^\s*(MINIO_ROOT_USER|MINIO_ROOT_PASSWORD|S3_[A-Z_]+)\s*=' }
$secret = ([guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")).Substring(0, 40)

$block = @(
    "",
    "# Armazenamento de objetos: RustFS, S3 compativel (ADR-007). Somente desenvolvimento local.",
    "S3_ENDPOINT_URL=http://rustfs:9000",
    "S3_BUCKET=analise",
    "S3_REGION=us-east-1",
    "S3_ACCESS_KEY=analise-local",
    "S3_SECRET_KEY=$secret",
    "S3_IMAGE="
)

# UTF-8 sem BOM: um BOM no inicio do arquivo estragaria o nome da primeira variavel.
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$target = Join-Path $PWD.Path $envFile
[System.IO.File]::WriteAllLines($target, (@($kept) + $block), $utf8NoBom)

Write-Host ".env atualizado (copia anterior em .env.bak)." -ForegroundColor Green
Write-Host "Variaveis S3 gravadas:"
Select-String -Path $envFile -Pattern '^S3_' | ForEach-Object { $_.Line -replace '(S3_SECRET_KEY=).+', '$1********' }
