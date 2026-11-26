<#
.SYNOPSIS
Lance la plateforme NoSQL E-Commerce Analytics de bout en bout (PowerShell).

.DESCRIPTION
1. Active l'environnement virtuel local si présent.
2. Démarre MongoDB, Elasticsearch et Kibana via Docker Compose.
3. Valide les CSV Olist ; s'arrête proprement s'ils sont absents.
4. Exécute le pipeline CSV -> MongoDB -> Elasticsearch.
5. Exécute les requêtes MongoDB et Elasticsearch.
6. Importe et vérifie le dashboard Kibana.
7. Lance les tests pytest.

.EXAMPLE
.\scripts\run_all.ps1
#>

[CmdletBinding()]
param(
    [switch]$NoRecreateIndex,
    [switch]$SkipDashboard
)

$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

if (Test-Path '.\.venv\Scripts\Activate.ps1') {
    . '.\.venv\Scripts\Activate.ps1'
}

Write-Host '=== 1. Services Docker ===' -ForegroundColor Cyan
docker compose up -d
if ($LASTEXITCODE -ne 0) { throw 'Echec de docker compose up -d' }
docker compose ps
if ($LASTEXITCODE -ne 0) { throw 'Echec de docker compose ps' }

Write-Host '=== 2. Validation du dataset ===' -ForegroundColor Cyan
python -m src.ingestion.validate_dataset
if ($LASTEXITCODE -ne 0) {
    Write-Warning 'Dataset incomplet : placez les CSV Olist dans dataset/raw/ puis relancez.'
    Write-Warning 'Aucun resultat d analyse n est produit avec des donnees manquantes.'
    exit 1
}

Write-Host '=== 3. Pipeline ETL ===' -ForegroundColor Cyan
if ($NoRecreateIndex) {
    python -m src.etl.pipeline --step all
} else {
    python -m src.etl.pipeline --step all --recreate-index
}
if ($LASTEXITCODE -ne 0) { throw 'Echec du pipeline ETL' }

Write-Host '=== 4. Requetes MongoDB ===' -ForegroundColor Cyan
python -m src.mongodb.indexes
if ($LASTEXITCODE -ne 0) { throw 'Echec de la creation des indexes MongoDB' }
python -m src.mongodb.queries
if ($LASTEXITCODE -ne 0) { throw 'Echec des requetes MongoDB simples' }
python -m src.mongodb.aggregations
if ($LASTEXITCODE -ne 0) { throw 'Echec des aggregations MongoDB' }

Write-Host '=== 5. Requetes Elasticsearch ===' -ForegroundColor Cyan
python -m src.elasticsearch.queries --validate-only
if ($LASTEXITCODE -ne 0) { throw 'Echec de la validation des requetes Elasticsearch' }
python -m src.elasticsearch.queries --group all
if ($LASTEXITCODE -ne 0) { throw 'Echec des requetes Elasticsearch' }

if (-not $SkipDashboard) {
    Write-Host '=== 6. Dashboard Kibana ===' -ForegroundColor Cyan
    python -m src.kibana.setup_dashboard --import --verify
    if ($LASTEXITCODE -ne 0) { throw 'Echec de l import ou de la verification du dashboard Kibana' }
}

Write-Host '=== 7. Tests ===' -ForegroundColor Cyan
python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'Echec des tests pytest' }

Write-Host '=== Termine ===' -ForegroundColor Green
