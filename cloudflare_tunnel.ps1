param(
    [string]$EnvFile = ".env",
    [string]$LogFile = "cloudflared.log",
    [string]$PidFile = "cloudflared.pid"
)

$url = $null
$deadChecks = 0
for ($i = 0; $i -lt 60; $i++) {
    if (Test-Path -LiteralPath $LogFile) {
        try {
            $stream = [System.IO.File]::Open($LogFile, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
            try {
                $reader = New-Object System.IO.StreamReader($stream)
                $content = $reader.ReadToEnd()
            } finally {
                $reader.Dispose()
            }
            $match = [regex]::Match($content, 'https://[a-z0-9-]+\.trycloudflare\.com')
            if ($match.Success) {
                $url = $match.Value
                break
            }
        } catch {
            # log is still being written; retry on next tick
        }
    }
    if (Test-Path -LiteralPath $PidFile) {
        $procId = 0
        $raw = (Get-Content -LiteralPath $PidFile -Raw).Trim()
        if ([int]::TryParse($raw, [ref]$procId)) {
            if (-not (Get-Process -Id $procId -ErrorAction SilentlyContinue)) {
                $deadChecks++
                if ($deadChecks -ge 3) { break }
            }
        }
    }
    Start-Sleep -Seconds 1
}

if (-not $url) {
    Write-Output "TUNNEL_FAILED"
    exit 1
}

$lines = @(Get-Content -LiteralPath $EnvFile)
$lines = $lines | ForEach-Object {
    if ($_ -like 'WEB_BASE_URL=*') { 'WEB_BASE_URL=' + $url } else { $_ }
}
if (-not ($lines | Where-Object { $_ -like 'WEB_BASE_URL=*' })) {
    $lines += 'WEB_BASE_URL=' + $url
}
Set-Content -LiteralPath $EnvFile -Value $lines -Encoding ascii
Write-Output $url
