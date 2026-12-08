# Disable the input-box animation skins of the INSTALLED Antigravity Proxy IDE extension
# without repackaging anything. Safe to re-run after every extension update.
#
# Why it works: the IDE hook loads media/input-skins.js only "if the file exists"
# (see src/ide/ConversationSummaryHookJs.hpp). Renaming the file makes the hook skip it;
# every other feature (summary, i18n, prompt optimizer, accounts, monitor) is unaffected.
#
# Easiest way: double-click  disable-installed-skins.cmd  (same folder as this script).
# Command line (PowerShell):
#   powershell -ExecutionPolicy Bypass -File scripts\disable-installed-skins.ps1
# Optional: -Root <extensions dir>   default: %USERPROFILE%\.antigravity-ide\extensions
#           -Restore                 rename the files back
param(
    [string]$Root = (Join-Path $env:USERPROFILE ".antigravity-ide\extensions"),
    [switch]$Restore
)

$ErrorActionPreference = "Stop"
$exitCode = 0

# When launched by double-click or "Run with PowerShell", the console window closes the moment
# the script ends, so the result is never visible. Detect that case (parent process is explorer.exe)
# and wait for a key press before closing. Launched from an existing console, nothing is paused.
function Wait-IfLaunchedFromExplorer {
    try {
        $me = Get-CimInstance Win32_Process -Filter "ProcessId=$PID"
        $parent = Get-CimInstance Win32_Process -Filter "ProcessId=$($me.ParentProcessId)"
        if ($parent -and $parent.Name -ieq "explorer.exe") {
            Write-Host ""
            Write-Host "Press any key to close..."
            [void]$Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
        }
    } catch { }
}

try {
    if (-not (Test-Path -LiteralPath $Root)) { throw "extensions dir not found: $Root" }

    $dirs = @(Get-ChildItem -LiteralPath $Root -Directory -Filter "yuaotian.antigravity-proxy*")
    if ($dirs.Count -eq 0) { throw "Antigravity Proxy extension not found under $Root" }

    foreach ($dir in $dirs) {
        $media = Join-Path $dir.FullName "media"
        $on = Join-Path $media "input-skins.js"
        $off = Join-Path $media "input-skins.js.disabled"
        $version = "?"
        $pkg = Join-Path $dir.FullName "package.json"
        # Windows PowerShell 5.1 reads files as ANSI by default and ConvertFrom-Json chokes on the
        # UTF-8 package.json (it contains non-ASCII text). Read as UTF-8 and pull the version with a regex.
        try {
            if (Test-Path -LiteralPath $pkg) {
                $m = [regex]::Match([IO.File]::ReadAllText($pkg, [Text.Encoding]::UTF8), '"version"\s*:\s*"([^"]+)"')
                if ($m.Success) { $version = $m.Groups[1].Value }
            }
        } catch { $version = "?" }

        if ($Restore) {
            if (Test-Path -LiteralPath $off) { Move-Item -LiteralPath $off -Destination $on -Force; Write-Host "[restored] $dir  v$version" }
            else { Write-Host "[nothing to restore] $dir  v$version" }
        } else {
            if (Test-Path -LiteralPath $on) { Move-Item -LiteralPath $on -Destination $off -Force; Write-Host "[disabled] $dir  v$version" }
            elseif (Test-Path -LiteralPath $off) { Write-Host "[already disabled] $dir  v$version" }
            else { Write-Host "[skin file not present - nothing to do] $dir  v$version" }
        }
    }
    Write-Host ""
    Write-Host "Restart Antigravity IDE for the change to take effect."
} catch {
    $exitCode = 1
    Write-Host ""
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
} finally {
    Wait-IfLaunchedFromExplorer
}
exit $exitCode
