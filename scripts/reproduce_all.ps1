# Regenerates EVERY benchmark table and figure from scratch with fixed seeds (Windows PowerShell).
# About 15 minutes without LLM baselines. Writes results*/ folders, RESULTS.md and results-dashboard/index.html.
#
#   .\scripts\reproduce_all.ps1                 # A, C, D, ablations, robustness, summary
#   .\scripts\reproduce_all.ps1 -WithLLM        # also B and E (needs GROQ_API_KEY / ANTHROPIC_API_KEY / LLM_* in this terminal)
#   .\scripts\reproduce_all.ps1 -HaiDir ..\CyberArena-Core\external\hai-21.03   # also the HAI experiment (file not in git)
param([switch]$WithLLM, [string]$HaiDir = "")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$ca = ".\.venv\Scripts\cyberarena.exe"
$seeds = @("1", "2", "3", "4", "5")

# Set 1: generate the 160 cases once (engine v0 = the frozen result), then score them under v1 and v2.
$hai = @(); if ($HaiDir) { $hai = @("--hai", $HaiDir) }
& $ca bench --out results       --set main --engine v0 --seeds $seeds --systems A C D @hai
& $ca bench --out results-v1/main --cases results/cases --set main --engine v1 --seeds $seeds --systems A C D
& $ca bench --out results-v2/main --cases results/cases --set main --engine v2 --seeds $seeds --systems A C D
# Held-out set H (24 families): clean for v0 and v1, post hoc for v2.
& $ca bench --out results-h/v0 --set h --engine v0 --seeds $seeds --systems A C D
& $ca bench --out results-h/v1 --cases results-h/v0/cases --set h --engine v1 --seeds $seeds --systems A C D
& $ca bench --out results-v2/h --cases results-h/v0/cases --set h --engine v2 --seeds $seeds --systems A C D
# Held-out set H2 (16 families): clean for every version.
& $ca bench --out results-h2/v2 --set h2 --engine v2 --seeds $seeds --systems A C D
& $ca bench --out results-h2/v1 --cases results-h2/v2/cases --set h2 --engine v1 --seeds $seeds --systems A C D
& $ca bench --out results-h2/v0 --cases results-h2/v2/cases --set h2 --engine v0 --seeds $seeds --systems A C D
# Robustness: weight sensitivity, ticket quality, forged tickets.
& $ca robust --out results-robustness --cases-main results/cases --cases-h results-h/v0/cases --cases-h2 results-h2/v2/cases --draws 100
if ($WithLLM) {
    & $ca bench --out results-llm/h2   --cases results-h2/v2/cases --set h2   --engine v2 --seeds $seeds --llm-seeds 1 2 --systems A B E C D
    & $ca bench --out results-llm/h    --cases results-h/v0/cases  --set h    --engine v2 --seeds $seeds --llm-seeds 1 2 --systems A B E C D
    & $ca bench --out results-llm/main --cases results/cases       --set main --engine v2 --seeds $seeds --llm-seeds 1 2 --systems A B E C D
}
& $ca summary
Write-Host "Done: RESULTS.md and results-dashboard\index.html"
