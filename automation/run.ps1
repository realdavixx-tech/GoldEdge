[CmdletBinding()]
param(
    [switch]$EnableAI,
    [string]$CodexPath,
    [string]$Recover
)
$ErrorActionPreference = 'Stop'
if ($EnableAI -and $Recover) { throw 'Choose a single mode.' }
$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
$repo = Split-Path -Parent $PSScriptRoot
$arguments = @('-B', '-m', 'automation.controller')
if ($EnableAI) {
    $arguments += '--enable-ai'
    $config = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'config.json') -Raw | ConvertFrom-Json
    if (-not $CodexPath -and -not $config.codex_path) {
        $command = Get-Command codex.exe -CommandType Application -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if ($command) {
            $CodexPath = $command.Source
        } elseif (Get-Command Get-AppxPackage -ErrorAction SilentlyContinue) {
            $CodexPath = Get-AppxPackage -Name 'OpenAI.Codex' |
                Sort-Object { [version]$_.Version } -Descending |
                ForEach-Object { Join-Path $_.InstallLocation 'app\resources\codex.exe' } |
                Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
                Select-Object -First 1
        }
    }
}
if ($Recover) { $arguments += @('--recover', $Recover) }
if ($CodexPath) { $arguments += @('--codex-path', $CodexPath) }
Push-Location -LiteralPath $repo
try {
    & $python @arguments
    $result = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $result
