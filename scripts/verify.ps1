$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $repoRoot
try {
    uv run ruff check .
    if ($LASTEXITCODE) { throw 'Python lint failed' }
    uv run ruff format --check .
    if ($LASTEXITCODE) { throw 'Python formatting failed' }
    uv run mypy backend/app
    if ($LASTEXITCODE) { throw 'Python type check failed' }
    uv run pytest --cov --cov-fail-under=95
    if ($LASTEXITCODE) { throw 'Backend tests failed' }
    uv run bandit -r backend/app -q
    if ($LASTEXITCODE) { throw 'Security scan failed' }
    Push-Location -LiteralPath (Join-Path $repoRoot 'frontend')
    try {
        npm run typecheck
        if ($LASTEXITCODE) { throw 'Frontend type check failed' }
        npm run lint
        if ($LASTEXITCODE) { throw 'Frontend lint failed' }
        npm test
        if ($LASTEXITCODE) { throw 'Frontend unit tests failed' }
        npm run build
        if ($LASTEXITCODE) { throw 'Production build failed' }
    } finally { Pop-Location }
} finally { Pop-Location }
