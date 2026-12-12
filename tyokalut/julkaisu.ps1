# Kuntien ostolaskudata: julkaisu GitHubiin yhdellä tuplaklikkauksella, elävällä edistymisnäkymällä
# (summanen.org-logo, jokainen vaihe omalla rivillään: pyörivä merkki, edistymispalkki, laskuri ja aika).
# Ajetaan repon juuren julkaisu.cmd:stä:
#   julkaisu.cmd            tuo Clauden bundlet, tallentaa muutokset, tekee versiotagin, vie GitHubiin ja odottaa sivua
#   julkaisu.cmd -Koonti    kokoaa ensin sivut ja ajaa testit (python tyokalut\paivita.py, pytest)
#   julkaisu.cmd -NoPush    kaikki paitsi GitHub (koeajo)
#   julkaisu.cmd -Demo      vaiheet simuloidaan: näkymän kokeilu, mitään ei muuteta
# Jokainen ulkoinen ohjelma kirjoittaa lokiin %TEMP%\kuntien_ostolaskudata_julkaisu; kun vaihe epäonnistuu, lokin
# loppu näytetään vaiheiden alla. Pohja: skilli release-edistymisnakyma (GeoResilience release_rust.cmd).
param(
    [string]$Repo = (Split-Path -Parent $PSScriptRoot),
    # GitHubiin ei viedä (koeajot)
    [switch]$NoPush,
    # Vaiheet simuloidaan: näkymän kokeilu ja testaus
    [switch]$Demo,
    # Sivut kootaan ja testit ajetaan ennen julkaisua
    [switch]$Koonti,
    # Julkaisuvahti (etäjulkaisu puhelimella Clauden kautta): asentaa tai poistaa ajastetun tehtävän
    [switch]$AsennaVahti,
    [switch]$PoistaVahti
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

# ================================================================ ASETUKSET
$Product = 'Kuntien ostolaskudata'                   # otsikkorivi ja ikkunan otsikko
$Tagline = 'GitHub ja GitHub Pages'                  # otsikkorivin harmaa teksti
$LogName = 'kuntien_ostolaskudata_julkaisu'          # lokikansio %TEMP%:n alla
$TagPrefix = 'v'                                     # git-tagi = $TagPrefix + versio
$LogoFile = Join-Path $PSScriptRoot 'logo.txt'       # värikoodattu logo; puuttuessa tekstirivi
$CmdName = 'julkaisu.cmd'                            # virheilmoituksen "aja uudelleen" -rivi
$Branch = 'main'
$Site = 'https://suomainen.github.io/Kuntien-ostolaskudata/'
$SiteWaitSec = 300                                   # kauanko odotetaan, että Pages näyttää uuden version
# Sivun muutokset, jotka vaativat uuden versionumeron (työkalujen ja ohjeiden muutokset eivät vaadi)
$PagePaths = @('index.html', 'paimio/index.html', 'lieto/index.html', 'kaarina/index.html', 'tyokalut/template.html', 'tyokalut/juuri_template.html')
function Get-Version {
    $l = Select-String -LiteralPath (Join-Path $Repo 'tyokalut\paivita.py') -Pattern "^VERSIO = '([^']+)'" | Select-Object -First 1
    if (-not $l) { throw 'Versionumeroa ei löytynyt tiedostosta tyokalut\paivita.py' }
    $l.Matches[0].Groups[1].Value
}
# ==========================================================================

$Repo = (Resolve-Path -LiteralPath $Repo).Path

# ---------------------------------------------------------------- julkaisuvahti
# Ajastettu tehtävä ajaa tyokalut\julkaisu-vahti.ps1:n kolmen minuutin välein. Kun Claude kirjoittaa repon juureen
# tiedoston julkaise.pyynto (pyyntö puhelimella), vahti ajaa julkaisun ja kirjoittaa tuloksen tiedostoon
# julkaisu-tulos.txt. Ajetaan näkymättömänä (conhost --headless) ja vain, kun käyttäjä on kirjautuneena,
# jotta gitin tunnukset (Git Credential Manager) ovat käytössä.
$VahtiNimi = 'Kuntien ostolaskudata - julkaisuvahti'
if ($PoistaVahti) {
    Unregister-ScheduledTask -TaskName $VahtiNimi -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host '  Julkaisuvahti poistettu.'; exit 0
}
if ($AsennaVahti) {
    $vahti = Join-Path $PSScriptRoot 'julkaisu-vahti.ps1'
    $arg = '--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File "{0}" -Repo "{1}"' -f $vahti, $Repo
    $toiminto = New-ScheduledTaskAction -Execute 'conhost.exe' -Argument $arg -WorkingDirectory $Repo
    $laukaisin = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 3)
    $asetukset = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
    $kayttaja = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive
    Register-ScheduledTask -TaskName $VahtiNimi -Action $toiminto -Trigger $laukaisin -Settings $asetukset -Principal $kayttaja -Force `
        -Description 'Ajaa julkaisu.ps1:n, kun repon juuressa on julkaise.pyynto (Clauden etäjulkaisu).' | Out-Null
    Write-Host "  Julkaisuvahti asennettu. Se tarkistaa kolmen minuutin välein tiedoston julkaise.pyynto kansiossa $Repo."
    Write-Host '  Poisto: julkaisu.cmd -PoistaVahti'
    exit 0
}
$OnWindows = ($PSVersionTable.PSEdition -eq 'Desktop') -or $IsWindows
$Temp = $(if ($env:TEMP) { $env:TEMP } else { [IO.Path]::GetTempPath() })
$Logs = Join-Path $Temp $LogName
$StatsFile = Join-Path $Logs 'stats.json'
New-Item -ItemType Directory -Force -Path $Logs | Out-Null

# ---------------------------------------------------------------- konsoli: värit ja kursori (VT)
# Windowsin konsolissa VT-tila (ENABLE_VIRTUAL_TERMINAL_PROCESSING = 4) kytketään päälle itse. Ohjattu tuloste
# (loki, putki) piirretään ilman värejä ja kursoriliikkeitä rivi kerrallaan.
$VT = $false; $h = [IntPtr]::Zero
$redirected = $false; try { $redirected = [Console]::IsOutputRedirected } catch {}
if (-not $redirected) {
    if ($OnWindows) {
        try {
            Add-Type -Namespace RelCon -Name Con -MemberDefinition @'
[DllImport("kernel32.dll")] public static extern System.IntPtr GetStdHandle(int n);
[DllImport("kernel32.dll")] public static extern bool GetConsoleMode(System.IntPtr h, out uint m);
[DllImport("kernel32.dll")] public static extern bool SetConsoleMode(System.IntPtr h, uint m);
[DllImport("kernel32.dll", SetLastError = true)] public static extern bool SetConsoleCursorPosition(System.IntPtr h, int xy);
'@
            $h = [RelCon.Con]::GetStdHandle(-11); $m = 0
            if ([RelCon.Con]::GetConsoleMode($h, [ref]$m)) { $VT = [RelCon.Con]::SetConsoleMode($h, $m -bor 4) }
        } catch { $VT = $false }
    } else { $VT = $true }
}
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
if ($VT) { try { [Console]::CursorVisible = $false } catch {} }

$E = [char]27
function C([int]$r, [int]$g, [int]$b) { if ($VT) { "$E[38;2;$r;$g;${b}m" } else { '' } }
# summanen.org-käyntikortin värit mustalla taustalla: logon "summanen." kortin vihreän sävyssä (#0E1714 vaalennettuna
# #4B8B76, jotta se näkyy), korostukset oranssina #DF8A3A, päätekstit valkoisina ja apuvärit himmennettyinä.
# Vihreä √ ja punainen × ovat tilamerkkejä.
$Sage = C 75 139 118; $Terra = C 223 138 58; $Grey = C 147 151 149; $Green = C 75 139 118
$Red = C 235 105 90; $White = C 255 255 255
$Reset = $(if ($VT) { "$E[0m" } else { '' })
$Spin = [char[]]'▌▀▐▄'

# Vaiheen ajama ohjelma voi kytkeä VT-tilan pois eikä palauta sitä (tar, osa asennusohjelmista): kursoriliikkeet
# tulostuivat silloin merkkeinä (←[10F←[2K…). Tila tarkistetaan ennen jokaista kirjoitusta.
function Ensure-VT {
    if (-not $VT -or -not $OnWindows) { return }
    try { $m = 0; if ([RelCon.Con]::GetConsoleMode($h, [ref]$m) -and -not ($m -band 4)) { [void][RelCon.Con]::SetConsoleMode($h, $m -bor 4) } } catch {}
}
function Out([string]$s) { Ensure-VT; [Console]::Out.Write($s) }
function Fmt-Time([double]$sec) { $t = [TimeSpan]::FromSeconds([math]::Floor($sec)); if ($t.TotalHours -ge 1) { '{0}:{1:mm}:{1:ss}' -f [int]$t.TotalHours, $t } else { '{0}:{1:ss}' -f [int]$t.TotalMinutes, $t } }
function Leaf([string]$p) { if (-not $p) { '' } else { ($p.TrimEnd('\', '/') -split '[\\/]')[-1] } }
function Fmt-MB([double]$b) { '{0:N0} Mt' -f ($b / 1MB) }
function Bar([double]$f, [int]$w = 20) {
    if ($f -lt 0) { $f = 0 }; if ($f -gt 1) { $f = 1 }
    $n = [int][math]::Floor($f * $w)
    $bar = $(if ($VT) { $Terra + ([string]'█' * $n) + $Grey + ([string]'░' * ($w - $n)) + $Reset } else { ([string]'#' * $n) + ([string]'.' * ($w - $n)) })
    $bar + (' {0,3} %' -f [int]($f * 100))
}

# ---------------------------------------------------------------- vaiheet ja piirto
class StepFailed : Exception { [string]$Log; StepFailed([string]$m, [string]$log) : base($m) { $this.Log = $log } }
class StepSkipped : Exception { StepSkipped([string]$m) : base($m) {} }
function Fail([string]$message, [string]$log = '') { throw [StepFailed]::new($message, $log) }
# Vaihe ohitetaan (harmaa viiva, syy riville)
function Skip([string]$why) { throw [StepSkipped]::new($why) }

$Steps = New-Object System.Collections.Generic.List[hashtable]
# Vaihe: nimi (enintään 16 merkkiä), aloitusteksti ja runko. Runko ajetaan skriptin omassa näkyvyysalueessa
# (dot-source), joten sen muuttujat näkyvät seuraaville vaiheille. Rungon viimeinen tuloste on valmiin vaiheen rivi.
function Step([string]$name, [string]$start, [scriptblock]$body) { $Steps.Add(@{ Name = $name; Start = $start; Body = $body; State = 'wait'; Detail = ''; Frac = -1; Sec = 0 }) }

$Cur = -1; $Frame = 0
$Clock = [Diagnostics.Stopwatch]::StartNew()
$StepClock = [Diagnostics.Stopwatch]::new()
$LastDraw = 0

function Line([int]$i) {
    $s = $Steps[$i]
    $plain = -not $VT
    switch ($s.State) {
        'wait' { $icon = $Grey + '·' + $Reset }
        'run' { $icon = $Terra + $Spin[$script:Frame % 4] + $Reset }
        'ok' { $icon = $Green + $(if ($plain) { '+' } else { '√' }) + $Reset }
        'skip' { $icon = $Grey + '-' + $Reset }
        'fail' { $icon = $Red + $(if ($plain) { 'x' } else { '×' }) + $Reset }
    }
    $num = '{0,2}/{1}' -f ($i + 1), $Steps.Count
    $name = $s.Name.PadRight(16)
    $nameC = $(if ($s.State -eq 'wait' -or $s.State -eq 'skip') { $Grey + $name + $Reset } elseif ($s.State -eq 'run') { $White + $name + $Reset } else { $name })
    $time = $(if ($s.State -eq 'wait') { '     ' } else { (Fmt-Time $s.Sec).PadLeft(5) })
    $width = 120; try { if ([Console]::WindowWidth -ge 40) { $width = [Console]::WindowWidth - 1 } } catch {}
    $used = 2 + 1 + 1 + $num.Length + 1 + 16 + 1 + 5 + 2
    $bar = ''
    if ($s.Frac -ge 0 -and $s.State -eq 'run') { $bar = (Bar $s.Frac) + '  '; $used += 28 }
    $room = [math]::Max(0, $width - $used)
    $d = [string]$s.Detail; if ($d.Length -gt $room) { $d = $d.Substring(0, [math]::Max(0, $room - 1)) + '…' }
    '  ' + $icon + ' ' + $Grey + $num + $Reset + ' ' + $nameC + ' ' + $Grey + $time + $Reset + '  ' + $bar + $Grey + $d + $Reset
}

# Näkymän rivit piirretään kiinteisiin kohtiin: $Top on ensimmäisen vaiheen rivi konsolin puskurissa. Kursori
# siirretään kernel32:n SetConsoleCursorPositionilla alussa tallennetun konsolikahvan $h kautta: PowerShell 5.1 voi
# vaihtaa vakiotulosteen kahvan ajaessaan git-komentoja, jolloin [Console]::SetCursorPosition lakkaa toimimasta
# (näkymä jäi 2. vaiheeseen). Jos siirto ei onnistu, käytetään suhteellisia ESC[nF/ESC[nE-siirtoja, ja syy
# kirjataan lokiin naytto.log. Valmis vaihe piirtää koko näkymän uudelleen, ja lopuksi näkymä piirretään vielä kerran.
$Top = -1; $PosLogged = $false
function Move-To([int]$y) {
    $ok = $false
    if ($OnWindows -and $h -ne [IntPtr]::Zero) { try { $ok = [RelCon.Con]::SetConsoleCursorPosition($h, ($y -shl 16)) } catch { $ok = $false } }
    elseif (-not $OnWindows) { try { [Console]::SetCursorPosition(0, $y); $ok = $true } catch { $ok = $false } }
    if (-not $ok -and -not $script:PosLogged) {
        $script:PosLogged = $true
        $err = [Runtime.InteropServices.Marshal]::GetLastWin32Error()
        try { Add-Content -LiteralPath (Join-Path $Logs 'naytto.log') -Value ("{0} kursorin siirto riville {1} epäonnistui (Win32 {2}); käytetään suhteellisia siirtoja" -f (Get-Date -Format s), $y, $err) } catch {}
    }
    $ok
}
function Put-Row([int]$row, [string]$text) {
    $bottom = $script:Top + $Steps.Count + 2
    if ($script:Top -ge 0 -and (Move-To ($script:Top + $row))) {
        Out ("$E[2K" + $text); [void](Move-To $bottom)
    } else {
        $up = $Steps.Count + 2 - $row
        Out ("$E[{0}F$E[2K{1}$E[{0}E" -f $up, $text)
    }
}
function Draw([int]$i) { if ($VT) { Put-Row $i (Line $i) } }
function Draw-Total { if ($VT) { Put-Row ($Steps.Count + 1) ('  ' + $Grey + 'Yhteensä ' + (Fmt-Time $Clock.Elapsed.TotalSeconds) + $Reset) } }
function Draw-All { if ($VT) { for ($k = 0; $k -lt $Steps.Count; $k++) { Draw $k }; Draw-Total } }
# Kutsutaan usein vaiheen aikana; piirtää enintään kymmenen kertaa sekunnissa.
# $detail on tyypitön: [string] muuttaisi puuttuvan arvon ($null) tyhjäksi ja jokainen Tick ilman argumentteja
# (Runin silmukka) tyhjentäisi laskuritekstin. -1 = ei palkkia, -2 = palkki ennallaan.
function Tick($detail = $null, [double]$frac = -2) {
    if ($script:Cur -lt 0) { return }
    $s = $Steps[$script:Cur]
    if ($null -ne $detail) { $s.Detail = $detail }
    if ($frac -ne -2) { $s.Frac = $frac }
    $s.Sec = $StepClock.Elapsed.TotalSeconds
    $now = $Clock.ElapsedMilliseconds
    if ($now - $script:LastDraw -ge 100) {
        $script:LastDraw = $now; $script:Frame++
        Draw $script:Cur; Draw-Total
        try { $host.UI.RawUI.WindowTitle = '{0} {1} – {2}/{3} {4}' -f $Product, $Version, ($script:Cur + 1), $Steps.Count, $s.Name } catch {}
    }
}
function Begin-Step([int]$i, [string]$detail = '') {
    $script:Cur = $i; $s = $Steps[$i]; $s.State = 'run'; $s.Detail = $detail; $s.Frac = -1
    $StepClock.Restart(); $script:LastDraw = 0; Tick
}
function End-Step($detail = $null, [string]$state = 'ok') {
    $s = $Steps[$script:Cur]; $s.State = $state; $s.Frac = -1; $s.Sec = $StepClock.Elapsed.TotalSeconds
    if ($null -ne $detail) { $s.Detail = $detail }
    if ($VT) { Draw-All } else { [Console]::Out.WriteLine((Line $script:Cur)) }
}

# ---------------------------------------------------------------- ohjelmien ajo elävällä näkymällä
# Lukee, mitä ohjelma on kirjoittanut lokiinsa (ohjelma pitää tiedostoa auki)
function New-Tail([string]$path) { @{ Path = $path; Pos = 0L; Rest = '' } }
function Read-Tail($t) {
    if (-not (Test-Path -LiteralPath $t.Path)) { return @() }
    $fs = [IO.File]::Open($t.Path, 'Open', 'Read', 'ReadWrite')
    try {
        if ($fs.Length -le $t.Pos) { return @() }
        $fs.Position = $t.Pos; $buf = New-Object byte[] ($fs.Length - $t.Pos); $n = $fs.Read($buf, 0, $buf.Length); $t.Pos += $n
    } finally { $fs.Dispose() }
    $text = $t.Rest + [Text.Encoding]::UTF8.GetString($buf, 0, $n)
    $parts = $text -split "`r?`n|`r"
    $t.Rest = $parts[-1]
    if ($parts.Count -gt 1) { return $parts[0..($parts.Count - 2)] } else { return @() }
}
# Lokien viimeiset rivit (cargo --message-format=json -rivit pois)
function Log-End([string[]]$files, [int]$n = 25) {
    $lines = foreach ($f in $files) { if (Test-Path -LiteralPath $f) { Get-Content -LiteralPath $f -Encoding UTF8 } }
    (@($lines) | Where-Object { $_ -and $_ -notmatch '^\s*\{"reason"' } | Select-Object -Last $n) -join "`n"
}
# Ajaa komentorivin (Windowsissa cmd.exe, muualla sh) stdout ja stderr omiin lokeihinsa. $onLine saa jokaisen
# uuden rivin ($line, $isErr); $onTick ajetaan niiden välissä (esim. kirjoitettavan tiedoston koko).
function Run([string]$tag, [string]$cmdline, [scriptblock]$onLine = $null, [scriptblock]$onTick = $null, [string]$dir = $Repo) {
    $out = Join-Path $Logs "$tag.out.log"; $err = Join-Path $Logs "$tag.err.log"
    Remove-Item -LiteralPath $out, $err -ErrorAction SilentlyContinue
    $inner = $cmdline + ' 1>"' + $out + '" 2>"' + $err + '"'
    if ($OnWindows) { $p = Start-Process -FilePath $env:ComSpec -ArgumentList ('/d /s /c "' + $inner + '"') -WorkingDirectory $dir -NoNewWindow -PassThru }
    else { $p = Start-Process -FilePath '/bin/sh' -ArgumentList @('-c', $inner) -WorkingDirectory $dir -NoNewWindow -PassThru }
    $null = $p.Handle   # ilman tätä ExitCode jää tyhjäksi
    $to = New-Tail $out; $te = New-Tail $err
    while ($true) {
        $done = $p.HasExited
        foreach ($l in (Read-Tail $to)) { if ($onLine) { & $onLine $l $false } }
        foreach ($l in (Read-Tail $te)) { if ($onLine) { & $onLine $l $true } }
        if ($onTick) { & $onTick }
        Tick
        if ($done) { break }
        Start-Sleep -Milliseconds 80
    }
    $p.WaitForExit()
    if ($p.ExitCode -ne 0) { Fail ("$tag päättyi virheeseen (koodi " + $p.ExitCode + ')') (Log-End @($err, $out)) }
}
# Ohjelman lokin viimeinen rivi (vaiheen riville)
function Last-Line([string]$tag) {
    $l = foreach ($f in @("$tag.out.log", "$tag.err.log")) { $p = Join-Path $Logs $f; if (Test-Path $p) { Get-Content -LiteralPath $p -Encoding UTF8 } }
    $x = @($l | Where-Object { $_.Trim() }); if ($x.Count) { $x[-1].Trim() } else { '' }
}
# git kirjoittaa ilmoituksensa stderriin: Windows PowerShell 5.1 pysähtyisi niihin ('Stop')
# Funktio Git kutsuu ohjelmaa sen polulla: pelkkä & git löytäisi tämän funktion ja kutsuisi itseään loputtomasti
$GitExe = (Get-Command git -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
function Git { $eap = $ErrorActionPreference; $ErrorActionPreference = 'Continue'; try { & $GitExe -C $Repo @args 2>&1 } finally { $ErrorActionPreference = $eap } }

# SHA-256 edistymispalkilla (isot tiedostot)
function Hash-File([string]$path) {
    $sha = [Security.Cryptography.SHA256]::Create(); $fs = [IO.File]::OpenRead($path)
    try {
        $buf = New-Object byte[] (4MB); $len = $fs.Length; $done = 0L
        while (($n = $fs.Read($buf, 0, $buf.Length)) -gt 0) {
            $null = $sha.TransformBlock($buf, 0, $n, $null, 0); $done += $n
            Tick ('tarkistussumma ' + (Fmt-MB $done) + ' / ' + (Fmt-MB $len)) ($done / [math]::Max(1, $len))
        }
        $null = $sha.TransformFinalBlock($buf, 0, 0)
    } finally { $fs.Dispose() }
    ([BitConverter]::ToString($sha.Hash) -replace '-', '').ToLower()
}
# Demo: vaiheen työ simuloidaan laskurilla ja palkilla
function Demo-Work([string]$what, [int]$count, [int]$ms = 60) {
    for ($k = 1; $k -le $count; $k++) { Start-Sleep -Milliseconds $ms; Tick ('{0}/{1} {2}' -f $k, $count, $what) ($k / $count) }
}

# Edellisen ajon luvut (käännösyksiköt, testit) antavat palkeille sadan prosentin kohdan
$Stats = @{ units = 0; tests = 0 }
if (Test-Path -LiteralPath $StatsFile) { try { $j = Get-Content -LiteralPath $StatsFile -Raw | ConvertFrom-Json; $Stats.units = [int]$j.units; $Stats.tests = [int]$j.tests } catch {} }

# ================================================================ VAIHEET
# Jokainen Step: nimi (enintään 16 merkkiä), aloitusteksti, runko. Rungossa: Run, Tick, Fail, Skip, Git;
# viimeinen tuloste on valmiin vaiheen rivi.

# 1 Clauden pilvestä toimittamat muutokset: <nimi>.bundle repon juuressa, vanhimmasta alkaen
Step 'Tuonti' 'git bundle' {
    if ($Demo) { Skip 'demo: bundleja ei tuoda' }
    $bundles = @(Get-ChildItem -LiteralPath $Repo -Filter '*.bundle' -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime)
    if (-not $bundles.Count) { Skip 'ei tuotavia muutoksia (*.bundle)' }
    $before = [string](Git rev-parse --short HEAD | Select-Object -Last 1); $names = @()
    foreach ($b in $bundles) {
        Tick $b.Name
        $heads = @(Git bundle list-heads $b.FullName | ForEach-Object { [string]$_ } | Where-Object { $_ -match '^[0-9a-f]{40} refs/(heads|tags)/' })
        if (-not $heads.Count) { Fail ('Bundle ei kelpaa: ' + $b.Name) }
        # Viittaukset sellaisinaan: tagit tageiksi, haarat apuviittauksiksi refs/remotes/bundle/
        $specs = @(foreach ($x in $heads) { $ref = ($x -split ' ')[1]; '+' + $ref + ':' + ($ref -replace '^refs/heads/', 'refs/remotes/bundle/') })
        $main = @($heads | Where-Object { $_.EndsWith(" refs/heads/$Branch") })
        $target = $(if ($main.Count) { ($main[0] -split ' ')[0] } else { ($heads[-1] -split ' ')[0] }) + '^{commit}'
        $o = Git fetch -q $b.FullName @specs
        if ($LASTEXITCODE) { Fail ('Tuonti epäonnistui: ' + $b.Name) ($o | Out-String) }
        $o = Git merge -q --ff-only $target; $ok = -not $LASTEXITCODE
        foreach ($r in @(Git for-each-ref --format='%(refname)' refs/remotes/bundle/)) { $null = Git update-ref -d ([string]$r).Trim() }
        if (-not $ok) { Fail ($b.Name + ' ei jatka main-haaraa (tai muutoksia on tallentamatta)') ($o | Out-String) }
        Remove-Item -LiteralPath $b.FullName -Force; $names += $b.Name
    }
    $script:Version = Get-Version
    'tuotu {0} · {1} → {2} · versio {3}' -f ($names -join ', '), $before.Trim(), (Git rev-parse --short HEAD | Select-Object -Last 1), $Version
}

# 2 versio ja muutosloki täsmäävät; julkaistua versiota ei muuteta sivujen osalta ilman uutta numeroa
Step 'Tarkistukset' 'git, versio, muutosloki' {
    if ($Demo) { Demo-Work 'tarkistusta' 4 150; $script:Title = 'Demo'; return 'demo · versio ' + $Version }
    if (-not $GitExe) { Fail 'Git puuttuu. Asenna Git for Windows.' }
    $script:Version = Get-Version
    $loki = @(Get-Content -LiteralPath (Join-Path $Repo 'CHANGELOG.md') -Encoding UTF8)
    $rivi = [array]::IndexOf($loki, "## $Version")
    $ylin = @($loki | Where-Object { $_ -match '^## \S' } | Select-Object -First 1)
    if ($rivi -lt 0 -or -not $ylin.Count -or $ylin[0] -ne "## $Version") { Fail "CHANGELOG.md:n uusin versio ei ole $Version (tyokalut\paivita.py VERSIO)." }
    # Muutoslokin ensimmäinen kohta commit-viestiksi ja tagin kuvaukseksi
    $kohta = @($loki[($rivi + 1)..($loki.Count - 1)] | Where-Object { $_ -match '^- ' } | Select-Object -First 1)
    $script:Title = ''
    if ($kohta.Count) {
        $t = ($kohta[0] -replace '^- ', '') -replace '\s+', ' '
        $p = $t.IndexOf('. '); if ($p -gt 0) { $t = $t.Substring(0, $p) }
        if ($t.Length -gt 68) { $t = $t.Substring(0, 65).TrimEnd() + '...' }
        $script:Title = $t
    }
    $tag = $TagPrefix + $Version
    if (Git tag --list $tag) {
        $muuttuneet = @(Git diff --name-only $tag -- @PagePaths) + @(Git status --porcelain -- @PagePaths) | Where-Object { $_ }
        if ($muuttuneet.Count) { Fail "Sivut ovat muuttuneet version $Version jälkeen (tagi $tag). Nosta versio: tyokalut\paivita.py VERSIO ja CHANGELOG.md." (($muuttuneet | Select-Object -First 10) -join "`n") }
        return "versio $Version on jo tagattu · ylläpitojulkaisu"
    }
    "versio $Version · uusi tagi $tag tulossa"
}

# 3 GitHubin muutokset (esim. Dependabot) ensin, jotta push ei hylkäänny
Step 'GitHub-tila' 'git fetch' {
    if ($Demo) { Demo-Work 'viittausta' 5 100; return 'demo' }
    Run 'fetch' "git fetch origin $Branch" -onTick { $x = Last-Line 'fetch'; if ($x) { Tick $x } }
    $behind = [int]([string](Git rev-list --count "HEAD..origin/$Branch" | Select-Object -Last 1))
    $ahead = [int]([string](Git rev-list --count "origin/$Branch..HEAD" | Select-Object -Last 1))
    if ($behind -gt 0) {
        # rebase kirjoittaa julkaisemattomat commitit uudelleen: niihin osoittavat tagit siirretään perässä
        $tagit = @(Git tag --points-at HEAD | ForEach-Object { ([string]$_).Trim() } | Where-Object { $_ })
        $viestit = @{}; foreach ($t in $tagit) { $viestit[$t] = (@(Git tag -l --format='%(contents)' $t) -join "`n").Trim() }
        Tick "haetaan $behind uutta committia GitHubista"
        Run 'pull' "git pull --rebase --autostash origin $Branch" -onTick { $x = Last-Line 'pull'; if ($x) { Tick $x } }
        foreach ($t in $tagit) { $o = Git tag -f -a $t -m $viestit[$t]; if ($LASTEXITCODE) { Fail "Tagin $t siirto epäonnistui" ($o | Out-String) } }
    }
    'GitHubista {0} uutta · julkaisematta {1} committia' -f $behind, $ahead
}

# 4 sivujen koonti (vain -Koonti): kolme kuntaa ja etusivu
Step 'Koonti' 'python tyokalut\paivita.py' {
    if (-not $Koonti) { Skip 'ohitettu (julkaisu.cmd -Koonti kokoaa sivut)' }
    if ($Demo) { Demo-Work 'sivua' 4 400; return '4 sivua koottu (demo)' }
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Fail 'Python puuttuu.' }
    $k = @{ n = 0; last = '' }
    Run 'koonti' 'python -X utf8 -u tyokalut\paivita.py' -onLine {
        param($l, $isErr)
        if ($l -match '^Valmis: (.+?) \(') { $k.n++; $k.last = Leaf (Split-Path -Parent $Matches[1]) } elseif ($l.Trim()) { $k.last = $l.Trim() }
    } -onTick { Tick ('{0}/4 sivua · {1}' -f $k.n, $k.last) ([math]::Min(0.99, $k.n / 4)) }
    '{0} sivua koottu' -f $k.n
}

# 5 testit (vain -Koonti)
Step 'Testit' 'pytest' {
    if (-not $Koonti) { Skip 'ohitettu (julkaisu.cmd -Koonti ajaa testit)' }
    if ($Demo) { Demo-Work 'testiä' 34 60; return '34 testiä läpi (demo)' }
    $t = @{ passed = 0; pct = 0 }
    Run 'testit' 'python -X utf8 -m pytest -q tyokalut' -onLine {
        param($l, $isErr)
        if ($l -match '\[\s*(\d+)%\]') { $t.pct = [int]$Matches[1] }
        if ($l -match '(\d+) passed') { $t.passed = [int]$Matches[1] }
    } -onTick { Tick ('{0} %' -f $t.pct) ([math]::Min(0.99, $t.pct / 100)) }
    '{0} testiä läpi' -f $t.passed
}

# 6 commit (viesti muutoslokista) ja tagi
Step 'Tallennus' 'git status' {
    if ($Demo) { Demo-Work 'tiedostoa' 5 100; return 'demo · tagi ' + $TagPrefix + $Version }
    $tag = $TagPrefix + $Version
    $uusiTagi = -not (Git tag --list $tag)
    $changed = @(Git status --porcelain | Where-Object { $_ })
    $msg = ''
    if ($changed.Count) {
        Tick ('tallennetaan {0} muutosta' -f $changed.Count)
        $null = Git add -A; if ($LASTEXITCODE) { Fail 'git add epäonnistui' }
        $names = @(Git diff --cached --name-only)
        $otsikko = $(if ($uusiTagi -and $Title) { "$Title ($Version)" } else { "Ylläpito ($($names.Count) tiedostoa)" })
        $msgFile = Join-Path $Logs 'commit.txt'
        $body = @($otsikko, '') + ($names | ForEach-Object { "- $_" })
        [IO.File]::WriteAllLines($msgFile, [string[]]$body, (New-Object Text.UTF8Encoding $false))
        $o = Git commit -q -F $msgFile; if ($LASTEXITCODE) { Fail 'git commit epäonnistui' ($o | Out-String) }
        $msg = 'commit: ' + $otsikko + ' · '
    } else { $msg = 'ei tallentamattomia muutoksia · ' }
    if (-not $uusiTagi) { $msg + "tagi $tag on jo olemassa" }
    else {
        $o = Git tag -a $tag -m $(if ($Title) { $Title } else { "Versio $Version" }); if ($LASTEXITCODE) { Fail 'git tag epäonnistui' ($o | Out-String) }
        $msg + "uusi tagi $tag"
    }
}

# 7 push tagien kanssa
Step 'GitHub' 'git push --follow-tags' {
    if ($NoPush -or $Demo) { Skip 'ohitettu (-NoPush)' }
    $tag = $TagPrefix + $Version
    $ahead = [int]([string](Git rev-list --count "origin/$Branch..HEAD" | Select-Object -Last 1))
    $tagiGithubissa = [bool](Git ls-remote --tags origin "refs/tags/$tag")
    if ($ahead -eq 0 -and $tagiGithubissa) { $script:NothingNew = $true; return 'GitHub on jo ajan tasalla' }
    Run 'push' "git push --follow-tags origin $Branch" -onTick { $x = Last-Line 'push'; if ($x) { Tick $x } }
    '{0} committia ja tagi {1} viety · {2}' -f $ahead, $tag, (Git rev-parse --short HEAD | Select-Object -Last 1)
}

# 8 GitHub Pages: odotetaan, että julkaistu etusivu näyttää uuden version
Step 'Sivu' 'GitHub Pages' {
    if ($NoPush) { Skip 'ohitettu (-NoPush)' }
    if ($Demo) { Demo-Work 's' 30 80; return 'demo · ' + $Site }
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}
    $merkki = '</span>' + $Version + '<'
    $alku = [Diagnostics.Stopwatch]::StartNew(); $seuraava = 0
    while ($alku.Elapsed.TotalSeconds -lt $SiteWaitSec) {
        if ($alku.Elapsed.TotalSeconds -ge $seuraava) {
            $seuraava = $alku.Elapsed.TotalSeconds + 10
            try {
                $c = (Invoke-WebRequest -Uri ($Site + '?t=' + [DateTime]::Now.Ticks) -UseBasicParsing -TimeoutSec 20).Content
                if ($c.Contains($merkki)) { $script:Published = $true; return "versio $Version näkyy · $Site" }
            } catch {}
        }
        Tick ('odotetaan versiota {0} · {1} s' -f $Version, [int]$alku.Elapsed.TotalSeconds) ($alku.Elapsed.TotalSeconds / $SiteWaitSec)
        Start-Sleep -Milliseconds 200
    }
    Skip ('versio {0} ei näy vielä {1} min jälkeen: katso GitHubista Actions / pages build' -f $Version, [int]($SiteWaitSec / 60))
}
# ==========================================================================

# ---------------------------------------------------------------- otsikko
$Version = Get-Version
if ($VT) { Out "$E[2J$E[H" }
Out "`n"
if ($VT -and (Test-Path -LiteralPath $LogoFile)) { Out ((Get-Content -LiteralPath $LogoFile -Raw -Encoding UTF8).TrimEnd() + "$Reset`n") } else { Out "  summanen.org`n" }
Out ("`n  " + $White + $Product + ' ' + $Version + $Reset + $Grey + '  ·  ' + $Tagline + $(if ($Demo) { '  ·  DEMO' } else { '' }) + $Reset + "`n`n")
if ($VT) {
    # Vaiheet, tyhjä rivi ja yhteensä-rivi; kursori jää niiden alle
    for ($i = 0; $i -lt $Steps.Count; $i++) { Out ((Line $i) + "`n") }
    Out ("`n`n")
    try { $Top = [Console]::CursorTop - ($Steps.Count + 2) } catch { $Top = -1 }
}

$code = 0; $Published = $false
try {
    # Vaiheen runko ajetaan tässä näkyvyysalueessa (dot-source): silmukan laskurilla on oma nimensä, jottei runko voi muuttaa sitä
    for ($VaiheNro = 0; $VaiheNro -lt $Steps.Count; $VaiheNro++) {
        Begin-Step $VaiheNro $Steps[$VaiheNro].Start
        try { $result = @(. $Steps[$VaiheNro].Body) }
        catch { if ($_.Exception -is [StepSkipped]) { End-Step $_.Exception.Message 'skip'; continue } else { throw } }
        $last = $(if ($result.Count) { [string]$result[-1] } else { '' })
        End-Step $last
    }
    $kesken = @($Steps | Where-Object { $_.State -eq 'wait' -or $_.State -eq 'run' })
    if ($kesken.Count) { throw ('Vaiheita jäi ajamatta: ' + (($kesken | ForEach-Object { $_.Name }) -join ', ')) }
} catch {
    $code = 1
    if ($Cur -ge 0 -and $Steps[$Cur].State -eq 'run') { End-Step $null 'fail' }
    $failure = $_.Exception; $where = $_.InvocationInfo.PositionMessage
}

# ---------------------------------------------------------------- loppu
Draw-All
try { [Console]::CursorVisible = $true } catch {}
Out "`n"
if ($code -eq 0) {
    try { $host.UI.RawUI.WindowTitle = "$Product $Version – valmis" } catch {}
    Out ('  ' + $Green + $(if ($VT) { '√' } else { '+' }) + ' Valmis' + $Reset + ' ' + $Grey + '(' + (Fmt-Time $Clock.Elapsed.TotalSeconds) + ')' + $Reset + "`n`n")
    Out ('  Sivu     ' + $White + $Site + $Reset + "`n")
    if ($Published) { Out ('  Versio   ' + $Version + ' näkyy julkaistulla sivulla' + "`n") }
} else {
    try { $host.UI.RawUI.WindowTitle = "$Product $Version – virhe" } catch {}
    Out ('  ' + $Red + $(if ($VT) { '×' } else { 'x' }) + ' Julkaisu keskeytyi' + $Reset + ': ' + $failure.Message + "`n")
    if ($failure -is [StepFailed] -and $failure.Log) {
        Out ("`n  " + $Grey + 'Lokin loppu (' + $Logs + '):' + $Reset + "`n")
        foreach ($l in ($failure.Log -split "`n")) { Out ('    ' + $l + "`n") }
    } elseif ($failure -isnot [StepFailed]) { Out ("`n" + $Grey + $where + $Reset + "`n") }
    Out ("`n  Korjaa ja aja $CmdName uudelleen.`n")
}
exit $code
