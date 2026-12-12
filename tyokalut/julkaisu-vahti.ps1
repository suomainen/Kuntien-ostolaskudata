# Kuntien ostolaskudata: julkaisuvahti (etäjulkaisu). Ajastettu tehtävä ajaa tämän kolmen minuutin välein
# (asennus: julkaisu.cmd -AsennaVahti, poisto: julkaisu.cmd -PoistaVahti).
# Jos repon juuressa on tiedosto julkaise.pyynto, vahti ajaa julkaisu.ps1:n ja kirjoittaa tuloksen tiedostoon
# julkaisu-tulos.txt. Claude tekee pyynnön, kun pyydät julkaisua puhelimella, ja lukee tuloksen.
# Pyyntötiedoston sisältö: tyhjä = tavallinen julkaisu, "koonti" = myös sivujen koonti ja testit.
# Jos kansiossa on tallentamattomia muutoksia (keskeneräistä omaa työtä), mitään ei julkaista.
param([string]$Repo = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
$pyynto = Join-Path $Repo 'julkaise.pyynto'
$kaynnissa = Join-Path $Repo 'julkaise.kaynnissa'
$tulos = Join-Path $Repo 'julkaisu-tulos.txt'
if (-not (Test-Path -LiteralPath $pyynto)) { exit 0 }
# Edellinen ajo kesken (alle 30 min): odotetaan sitä
if ((Test-Path -LiteralPath $kaynnissa) -and (Get-Item -LiteralPath $kaynnissa).LastWriteTime -gt (Get-Date).AddMinutes(-30)) { exit 0 }
$valinnat = [string](Get-Content -LiteralPath $pyynto -Raw -ErrorAction SilentlyContinue)
Move-Item -LiteralPath $pyynto -Destination $kaynnissa -Force
$alku = Get-Date
$koodi = 1
try {
    [IO.File]::WriteAllText($tulos, "KÄYNNISSÄ $(Get-Date -Format s)`n", (New-Object Text.UTF8Encoding $false))
    $eap = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    $muutokset = @(& git -C $Repo status --porcelain 2>$null | Where-Object { $_ -and $_ -notmatch 'julkaise\.|julkaisu-tulos' })   # vahdin omat tiedostot pois
    $ErrorActionPreference = $eap
    if ($muutokset.Count) {
        $teksti = "KESKEYTETTY $(Get-Date -Format s): kansiossa on tallentamattomia muutoksia, joita ei julkaista etänä.`n`n" + ($muutokset -join "`n")
        $koodi = 2
    } else {
        $arg = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $PSScriptRoot 'julkaisu.ps1'), '-Repo', $Repo)
        if ($valinnat -match 'koonti') { $arg += '-Koonti' }
        $ErrorActionPreference = 'Continue'
        $out = & powershell.exe @arg 2>&1 | Out-String
        $koodi = $LASTEXITCODE
        $ErrorActionPreference = $eap
        $tila = $(if ($koodi -eq 0) { 'VALMIS' } else { 'VIRHE' })
        $teksti = "$tila $(Get-Date -Format s) (kesto $([int]((Get-Date) - $alku).TotalSeconds) s)`n`n" + $out
    }
} catch {
    $teksti = "VIRHE $(Get-Date -Format s): $($_.Exception.Message)"; $koodi = 1
}
[IO.File]::WriteAllText($tulos, $teksti, (New-Object Text.UTF8Encoding $false))
Remove-Item -LiteralPath $kaynnissa -Force -ErrorAction SilentlyContinue
exit $koodi
