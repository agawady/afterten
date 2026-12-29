param(
    [Parameter(Mandatory = $true)][string]$RunId,
    [string]$Summary = "Scheduled 8h curation & quality upgrade"
)

$ErrorActionPreference = "Stop"
$env:PATH = "C:\Program Files\nodejs;$env:APPDATA\npm;" + $env:PATH
Set-Location "C:\Users\DELL\.gemini\antigravity\scratch\question-engine"

Write-Host "=== [1/4] JS syntax checks ==="
foreach ($js in @("docs/js/config.js", "docs/js/deckEngine.js", "docs/js/competitionEngine.js", "docs/js/roomSync.js", "docs/js/app.js", "docs/js/admin.js")) {
    node --check $js
    if ($LASTEXITCODE -ne 0) { throw "node --check failed for $js" }
}

Write-Host "=== [2/4] Deck randomization & 4-lang hydration test suite ==="
node scripts/test_deck_randomization.mjs
if ($LASTEXITCODE -ne 0) { throw "test_deck_randomization.mjs failed" }

Write-Host "=== [3/4] Firebase Hosting deploy (afterten-app) ==="
firebase.cmd deploy --only hosting --project afterten-app
if ($LASTEXITCODE -ne 0) { throw "firebase deploy failed" }

Write-Host "=== [4/4] Git commit & push ==="
git add docs deliverables/questions_production.parquet
if ($LASTEXITCODE -ne 0) { throw "git add failed" }
$status = git status --porcelain
if ($status) {
    git commit -m "Auto-cycle $RunId`: $Summary"
    if ($LASTEXITCODE -ne 0) { throw "git commit failed" }
    git push origin main
    if ($LASTEXITCODE -ne 0) { throw "git push failed" }
} else {
    Write-Host "No git changes to commit."
}

Write-Host "AUTO_CYCLE_SHIP_OK: $RunId"
