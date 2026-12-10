# Kuntien ostolaskudata – julkaisu GitHubiin. Käynnistä tuplaklikkaamalla repon juuren julkaisu.cmd.
#
#   julkaisu.cmd            tallentaa muutokset, tekee versiotagin ja vie GitHubiin
#   julkaisu.cmd koonti     kokoaa ensin sivut ja ajaa testit (python tyokalut\paivita.py, pytest)
#
# Vaiheet: GitHubin tila -> (koonti ja testit) -> commit automaattisella viestillä -> tagi vVERSIO,
# jos sitä ei vielä ole -> git push --follow-tags -> odotetaan, että GitHub Pages näyttää uuden version.
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Valinnat)

$ErrorActionPreference = 'Continue'              # gitin edistymistiedot tulevat virheulostuloon; virheet tunnistetaan paluukoodista
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Set-Location (Split-Path $PSScriptRoot -Parent)
$Sivu = 'https://suomainen.github.io/Kuntien-ostolaskudata/'
$Haara = 'main'

function Vaihe([string]$Teksti) { Write-Host ''; Write-Host "== $Teksti" -ForegroundColor Cyan }
function Ok([string]$Teksti) { Write-Host "   $Teksti" -ForegroundColor Green }
function Huom([string]$Teksti) { Write-Host "   $Teksti" -ForegroundColor Yellow }
function Virhe([string]$Teksti) { Write-Host ''; Write-Host "VIRHE: $Teksti" -ForegroundColor Red; exit 1 }
function Aja {
    # git-komento, joka keskeyttää julkaisun virheessä (nimi ei saa olla Git: PowerShell ei erota kirjainkokoa)
    & git @args
    if ($LASTEXITCODE -ne 0) { Virhe "git $($args -join ' ') ei onnistunut." }
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Virhe 'Git puuttuu. Asenna Git for Windows.' }
$rivi = Select-String -Path 'tyokalut\paivita.py' -Pattern "^VERSIO = '([^']+)'" | Select-Object -First 1
if (-not $rivi) { Virhe 'Versionumeroa ei löytynyt tiedostosta tyokalut\paivita.py.' }
$Versio = $rivi.Matches[0].Groups[1].Value
$Tagi = "v$Versio"
$Loki = Get-Content 'CHANGELOG.md' -Encoding UTF8
Vaihe "Kuntien ostolaskudata $Versio"

# Muutoslokin uusimman version ensimmäinen kohta commit-viestiksi ja tagin kuvaukseksi
$otsikkoRivi = [array]::IndexOf($Loki, "## $Versio")
if ($otsikkoRivi -lt 0) { Huom "CHANGELOG.md:ssä ei ole kohtaa ## $Versio. Lisää se, jos sivu muuttui." }
$Kuvaus = ''
if ($otsikkoRivi -ge 0) {
    $kohta = $Loki[($otsikkoRivi + 1)..($Loki.Count - 1)] | Where-Object { $_ -match '^- ' } | Select-Object -First 1
    if ($kohta) {
        $Kuvaus = ($kohta -replace '^- ', '') -replace '\s+', ' '
        $piste = $Kuvaus.IndexOf('. ')
        if ($piste -gt 0) { $Kuvaus = $Kuvaus.Substring(0, $piste) }
        if ($Kuvaus.Length -gt 68) { $Kuvaus = $Kuvaus.Substring(0, 65).TrimEnd() + '...' }
    }
}

Vaihe 'GitHubin tila'
Aja fetch --quiet --tags origin
$jaljessa = [int](git rev-list --count "HEAD..origin/$Haara")
if ($jaljessa -gt 0) {
    Huom "GitHubissa on $jaljessa uutta committia (esim. Dependabot). Haetaan ne ensin."
    Aja pull --rebase --autostash --quiet origin $Haara
}
Ok 'Paikallinen kansio on ajan tasalla GitHubin kanssa.'

if ($Valinnat -contains 'koonti') {
    Vaihe 'Kootaan sivut (kestää useita minuutteja)'
    python tyokalut\paivita.py
    if ($LASTEXITCODE -ne 0) { Virhe 'Sivujen kokoaminen ei onnistunut.' }
    Vaihe 'Testit'
    python -m pytest -q tyokalut
    if ($LASTEXITCODE -ne 0) { Virhe 'Testit eivät menneet läpi. Julkaisu keskeytettiin.' }
}

Vaihe 'Muutokset'
$muutokset = @(git status --porcelain)
$tagiOn = [bool](git tag -l $Tagi)
if ($muutokset.Count -gt 0) {
    $muutokset | ForEach-Object { Write-Host "   $_" }
    $vastaus = Read-Host "   Tallennetaanko nämä $($muutokset.Count) tiedostoa ja julkaistaan? (K/E)"
    if ($vastaus -notmatch '^[kKyY]') { Virhe 'Julkaisu peruttiin.' }
    if (-not $tagiOn -and $Kuvaus) { $otsikko = "$Kuvaus ($Versio)" }
    else { $otsikko = "Ylläpito ($($muutokset.Count) tiedostoa)" }
    $viesti = @($otsikko, '') + ($muutokset | ForEach-Object { '- ' + $_.Substring(3) })
    $tiedosto = [IO.Path]::GetTempFileName()
    [IO.File]::WriteAllLines($tiedosto, [string[]]$viesti, (New-Object Text.UTF8Encoding $false))
    Aja add -A
    Aja commit --quiet -F $tiedosto
    Remove-Item $tiedosto
    Ok "Tallennettu: $otsikko"
} else {
    Ok 'Ei tallentamattomia muutoksia.'
}

if (-not $tagiOn) {
    $tagiViesti = if ($Kuvaus) { $Kuvaus } else { "Versio $Versio" }
    Aja tag -a $Tagi -m $tagiViesti
    Ok "Versiotagi $Tagi tehty."
} elseif ((git rev-list -n 1 $Tagi) -ne (git rev-parse HEAD)) {
    $sivuja = @(git diff --name-only $Tagi HEAD -- index.html '*/index.html' 'tyokalut/*template.html').Count
    if ($sivuja -gt 0) { Huom "Sivut ovat muuttuneet versiosta $Tagi. Nosta versionumero (paivita.py VERSIO ja CHANGELOG.md), jos muutos näkyy sivulla." }
}

Vaihe 'Viedään GitHubiin'
$edella = [int](git rev-list --count "origin/$Haara..HEAD")
$tagiGithubissa = [bool](git ls-remote --tags origin "refs/tags/$Tagi")
if ($edella -eq 0 -and $tagiGithubissa) {
    Ok 'GitHub on jo ajan tasalla. Ei julkaistavaa.'
    exit 0
}
Aja push --follow-tags origin $Haara
Ok "Viety: $edella committia ja tagit."

if ($Valinnat -contains 'eiodotusta') { exit 0 }
Vaihe "Odotetaan, että GitHub Pages näyttää version $Versio (yleensä 1–2 min)"
$merkki = '</span>' + $Versio + '<'
for ($i = 1; $i -le 30; $i++) {
    Start-Sleep -Seconds 10
    try {
        $sisalto = (Invoke-WebRequest -Uri "$($Sivu)?t=$([DateTime]::Now.Ticks)" -UseBasicParsing -TimeoutSec 20).Content
        if ($sisalto.Contains($merkki)) { Ok "Julkaistu: $Sivu (versio $Versio)"; exit 0 }
    } catch { }
    Write-Host "   ...odotetaan ($($i * 10) s)"
}
Huom "Sivu ei näyttänyt vielä versiota $Versio viidessä minuutissa. Tarkista GitHubista: Actions / Pages build."
exit 0
