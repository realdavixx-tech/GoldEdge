param(
    [ValidateSet("preflight", "estimate", "start", "resume", "pause", "status", "qualify")]
    [string]$Action = "status",
    [ValidateSet("all", "fx-london", "us100")]
    [string]$Workstream = "all",
    [switch]$RetryMissing,
    [ValidateSet("paced", "adaptive")]
    [string]$Mode = "paced"
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$commonGitDir = & git -C $repoRoot rev-parse --git-common-dir
if ($LASTEXITCODE -ne 0) {
    throw "Unable to locate the shared project directory from $repoRoot"
}
if ([System.IO.Path]::IsPathRooted($commonGitDir)) {
    $commonGitDirPath = $commonGitDir
} else {
    $commonGitDirPath = Join-Path $repoRoot $commonGitDir
}
$projectRoot = Split-Path -Parent (Resolve-Path -LiteralPath $commonGitDirPath).Path
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$dataRoot = Join-Path $projectRoot "local\historical-acquisition"
$jforexReference = Join-Path $projectRoot "local\jforex-bulk"

if (-not (Test-Path -LiteralPath $python)) {
    throw "Project Python environment not found: $python"
}

$arguments = @("-m", "goldedge.historical_acquisition", $Workstream, $Action,
              "--data-root", $dataRoot)
if ($Action -in @("preflight", "start", "resume")) {
    $arguments += "--confirm-authorized"
}
if ($Action -eq "preflight" -and (Test-Path -LiteralPath $jforexReference)) {
    $arguments += @("--jforex-reference", $jforexReference)
}
if ($RetryMissing) {
    $arguments += "--retry-missing"
}
if ($Action -in @("start", "resume")) {
    $arguments += @("--mode", $Mode)
}

if ($Action -in @("start", "resume")) {
    $logs = Join-Path $dataRoot "launcher-logs"
    New-Item -ItemType Directory -Path $logs -Force | Out-Null
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $stdout = Join-Path $logs "$Action-$stamp.stdout.log"
    $stderr = Join-Path $logs "$Action-$stamp.stderr.log"
    $launchArguments = @($arguments | ForEach-Object {
        if ($_ -match '\s') { '"' + $_ + '"' } else { $_ }
    })
    $process = Start-Process -FilePath $python -ArgumentList $launchArguments `
        -WorkingDirectory $repoRoot -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput $stdout -RedirectStandardError $stderr
    [pscustomobject]@{
        Action = $Action
        ProcessId = $process.Id
        DataRoot = $dataRoot
        StandardOutput = $stdout
        StandardError = $stderr
        ProgressCommand = ".\scripts\historical-acquisition.ps1 -Action status"
    } | Format-List
    exit 0
}

& $python @arguments
exit $LASTEXITCODE
