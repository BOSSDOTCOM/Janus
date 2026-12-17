# Observe only. No process priorities or system settings are changed.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^(training|games)-[0-9]{2}$')][string]$Tag
)
$ErrorActionPreference = 'Stop'
$base = [System.IO.Directory]::GetParent($PSScriptRoot).FullName
$dest = Join-Path $PSScriptRoot ("verification\" + $Tag + ".json")
if (Test-Path -LiteralPath $dest) {throw 'Use a fresh observation number.'}
$names = @(
    'stockfish-windows-x86-64-universal','fastchess','Neural-native','Additive-native','new'
)
$stamp = [DateTime]::UtcNow.ToString('o')
$rows = @(foreach ($p in (Get-Process -Name $names -ErrorAction SilentlyContinue)) {
    try {
        $f = $p.Path
        if (($null -eq $f) -or (-not $f.StartsWith(($base + '\'),[StringComparison]::OrdinalIgnoreCase))) {continue}
        [ordered]@{
            exe=$f.Substring(1+$base.Length).Replace('\','/')
            pid=$p.Id
            cpu=$p.CPU
            threads=$p.Threads.Count
            mask=$p.ProcessorAffinity.ToInt64()
            start=$p.StartTime.ToUniversalTime().ToString('o')
            ws=$p.WorkingSet64
            private=$p.PrivateMemorySize64
        }
    }
    catch {
        if (-not $p.HasExited) {throw}
    }
})
$obs = [ordered]@{tag=$Tag; start=$stamp; end=[DateTime]::UtcNow.ToString('o'); processes=$rows}
$json = ConvertTo-Json -InputObject $obs -Depth 5
$stream = [System.IO.File]::Open($dest,[System.IO.FileMode]::CreateNew,[System.IO.FileAccess]::Write)
try {
    $bytes=[System.Text.Encoding]::UTF8.GetBytes($json)
    $stream.Write($bytes,0,$bytes.Length)
} finally {
    $stream.Dispose()
}
"Observed $($rows.Count) matching local processes."
$rows | ForEach-Object { [PSCustomObject]$_ } | Sort-Object -Property mask,exe |
    Format-Table -Property exe,pid,threads,mask
