<#
  Creates the GitHub repository (via API), then pushes `main`.

  Prerequisites:
    - Git repo with commits and remote: origin -> https://github.com/saneverything001/QURAN-AI-APP.git
    - Environment variable GITHUB_TOKEN (do NOT commit the token):

        [Environment]::SetEnvironmentVariable("GITHUB_TOKEN", "ghp_...", "User")
        # or for this session only:
        $env:GITHUB_TOKEN = "ghp_..."

    Token scopes (classic PAT): enable "repo".
    Fine-grained: account access + create repos + push to QURAN-AI-APP (or Contents R/W after creation).

  Usage (from repo root):

        .\scripts\github-create-and-push.ps1

  No token? Create an empty repo at https://github.com/new (same name, no README), then:

        git push -u origin main
#>

param(
    [string]$Owner = "saneverything001",
    [string]$RepoName = "QURAN-AI-APP"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$root = Resolve-Path "$PSScriptRoot\.."
Set-Location $root

$token = $env:GITHUB_TOKEN
if (-not $token) {
    Write-Host @"

Set GITHUB_TOKEN first, then re-run:

  `$env:GITHUB_TOKEN = '<your_github_pat>'

Create a token: https://github.com/settings/tokens

Alternatively, create an empty repo on GitHub (no README), then run:

  git push -u origin main

"@ -ForegroundColor Yellow
    exit 1
}

$headers = @{
    Authorization           = "Bearer $token"
    Accept                  = "application/vnd.github+json"
    "X-GitHub-Api-Version"  = "2022-11-28"
}

$payload = @{ name = $RepoName; private = $false } | ConvertTo-Json -Compress

try {
    Invoke-RestMethod `
        -Uri "https://api.github.com/user/repos" `
        -Method Post `
        -Headers $headers `
        -Body $payload `
        -ContentType "application/json; charset=utf-8" `
        | Out-Null
    Write-Host "Created https://github.com/$Owner/$RepoName" -ForegroundColor Green
} catch {
    $code = $null
    if ($_.Exception.Response) {
        try { $code = [int]$_.Exception.Response.StatusCode } catch {}
    }
    if ($code -eq 422) {
        Write-Host "Repository already exists (422). Continuing with push." -ForegroundColor Cyan
    } else {
        Write-Host $_ -ForegroundColor Red
        exit 2
    }
}

$expectedRemote = "https://github.com/${Owner}/${RepoName}.git"
$current = (& git remote get-url origin 2>$null)
if ($LASTEXITCODE -ne 0) {
    git remote add origin $expectedRemote
} elseif ($current -ne $expectedRemote) {
    Write-Host "Updating origin remote to $expectedRemote" -ForegroundColor Cyan
    git remote set-url origin $expectedRemote
}

git push -u origin main
Write-Host "Push complete." -ForegroundColor Green
