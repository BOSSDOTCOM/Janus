$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    if ((Get-FileHash traces.txt).Hash -ne '5364040241174846EA5D750AB17D916D3861984675680FF7CFE67F49201377C7') {
        throw 'Unexpected corpus. See Results.md.'
    }
    $exe=Join-Path $env:TEMP ("janus-screen-"+[guid]::NewGuid().ToString()+".exe")
    try {
        clang++ -Wall -Wextra -pedantic -std=c++20 -O1 -g '-fsanitize=undefined,bounds' -fsanitize-trap=all screen.cpp -o $exe
        if ($LASTEXITCODE -ne 0) {throw 'Build failed'}
        & $exe
        if ($LASTEXITCODE -ne 0) {throw 'Screen failed'}
    } finally {
        if (Test-Path -LiteralPath $exe) {Remove-Item -LiteralPath $exe}
    }
} finally {Pop-Location}
