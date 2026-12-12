# Työkalut: sivun päivitys

Näillä tiedostoilla kootaan kuntien sivut ja etusivu uudelleen, kun kunnat julkaisevat uutta ostolaskudataa. Kuntia on kolme: Paimio, Lieto ja Kaarina, jokainen omassa kansiossaan.

## Kansiorakenne

```
Kuntien-ostolaskudata/        (GitHub-repo)
├── index.html                etusivu: esittely, vertailu ja ohje (koottu); ohjaa vanhat Paimion linkit
├── og-kuva.jpg               etusivun some-jakokuva (tee_og.js tekee)
├── paimio/index.html         Paimion sivu (koottu tiedosto, älä muokkaa käsin) ja sen og-kuva.jpg
├── lieto/index.html          Liedon sivu (koottu) ja sen og-kuva.jpg
├── kaarina/index.html        Kaarinan sivu (koottu) ja sen og-kuva.jpg
├── vertailu/index.html       ohjaus etusivun vertailuun (vanha osoite)
├── README.md
├── CHANGELOG.md              muutosloki, uusin versio ensin
├── requirements.txt          Python-kirjastot
├── package.json              selaintarkistuksen työkalut (Playwright, axe-core)
├── package-lock.json         niiden tarkat versiot
├── LICENSE                   MIT-lisenssi
├── SECURITY.md               haavoittuvuudesta ilmoittaminen
├── .github/dependabot.yml    riippuvuuksien viikoittainen tarkistus
├── llms.txt                  sivun tiivistelmä tekoälyhakukoneille
├── sitemap.xml               sivukartta (skripti kirjoittaa)
├── .gitignore                jättää lahdedata-kansion pois GitHubista
├── lahdedata/                kuntien lähdetiedostot: Paimio juuressa, muut kansioissa lieto/ ja kaarina/ (vain omalla koneella)
└── tyokalut/
    ├── paivita.py            koko päivitys yhdellä ajolla
    ├── test_paivita.py       testit datan käsittelylle (pytest)
    ├── tee_og.js             tekee some-jakokuvat og-kuva.jpg (aja, jos otsikko tai ulkoasu muuttuu)
    ├── tarkista_sivu.js      laaja selaintarkistus Paimion sivulle (Playwright ja axe)
    ├── tarkista_kunnat.js    kevyempi selaintarkistus Liedon, Kaarinan ja vertailun sivuille
    ├── tarkista_investoinnit_kunta.js    selaintarkistus kuntien Investoinnit-välilehdelle
    ├── tarkista_investoinnit_etusivu.js  selaintarkistus etusivun Investoinnit-näkymälle
    ├── template.html         kunnan sivun pohja (HTML, CSS, JavaScript)
    ├── juuri_template.html   etusivun pohja (esittely, vertailu, toimittaja, ohje)
    ├── kuvakkeet.json        valikoiden kuvakkeet SVG:nä (Fluent Emoji Flat, © Microsoft, MIT); pohjassa merkintä __K:nimi__
    ├── liike.js              animaatiot ja kaavioiden vihjelaatikko, upotetaan molempiin pohjiin
    ├── kunnat.json           kuntien asetukset: kansio, lähdesivu, nimien taivutus, otsikoiden nimet ja aineiston kuvaus
    ├── lahteet.json          vuosien lähdetiedostojen osoitteet kunnittain
    ├── prh_valimuisti.json   PRH:sta haetut toimittajatiedot ja hakupäivät
    ├── vakiluvut.json        kuntien väkiluvut 31.12. vuosittain (Tilastokeskus; skripti päivittää)
    ├── palveluluokat.json    palveluluokkien nimet (Valtiokonttorin koodisto)
    ├── julkaisu.ps1          julkaisu GitHubiin edistymisnäkymällä (käynnistys: julkaisu.cmd repon juuressa)
    ├── julkaisu-vahti.ps1    etäjulkaisu: ajastettu tehtävä ajaa julkaisun, kun repon juuressa on julkaise.pyynto
    ├── logo.txt              summanen.org-logo konsolissa (ANSI Shadow, 24-bittiset värit)
    ├── kuntaluokitus.json    kuntakoodit, kuntien nimet ja maakunnat (Tilastokeskus 2025); varalla, jos luokitusrajapinta ei vastaa
    ├── talous.py             tilinpäätösluvut ja investointihankkeet sivuille
    ├── hae_tilastokeskus.py  tilinpäätösluvut 2015–2020 Tilastokeskuksen PxWeb-rajapinnasta
    ├── hae_valtiokonttori.py tilinpäätösluvut 2021– Valtiokonttorin kuntatalouden rajapinnasta
    ├── talous.json           haetut tilinpäätösluvut (python tyokalut/paivita.py talous)
    ├── hankkeet/             investointihankkeet kunnittain tilinpäätösten PDF:istä (<kunta>.json)
    │   └── poiminta/         kertaluonteiset poimintaskriptit (pdftotext, pdfplumber; Liedon 2024 tekstintunnistus)
    ├── tunnistamattomat.csv  Paimion toimittajat, joiden kunta tai tyyppi jäi tunnistamatta (skripti kirjoittaa;
    │                         muiden kuntien tunnistamattomat_<kunta>.csv jäävät vain omalle koneelle)
    ├── tee_kartta.py         tekee tiedoston kartta.json Tilastokeskuksen rajapinnasta
    ├── kartta.json           kunta- ja maakuntarajat SVG-polkuina (Tilastokeskus 2025, 1:4,5 milj., CC BY 4.0)
    ├── tee_kuva.py           tekee otsikkokuvan hero.svg
    ├── hero.svg              otsikkokuva (koodilla tehty, MIT)
    └── rubik-latin.woff2     Rubik-fontti (SIL OFL 1.1)
```

Kaupungin Excel-tiedostot ovat kansiossa `lahdedata`, joko repon juuressa tai sen vieressä. Jos kansiota ei ole, skripti luo sen repon juureen ja lataa tiedostot. Kansio ei mene GitHubiin.

## Päivitys

1. Asenna kirjastot kerran:
   ```
   pip install -r requirements.txt
   ```
2. Aja skripti repon juuressa:
   ```
   python tyokalut/paivita.py
   ```
   Yhden kunnan voi koota nimellä, esimerkiksi `python tyokalut/paivita.py lieto`. Etusivu ja sivukartta kirjoitetaan vain, kun kaikki kunnat kootaan. Pelkän etusivun voi koota edellisen koonnin luvuista komennolla `python tyokalut/paivita.py etusivu` (nopea, kun muokkaat pohjaa `juuri_template.html`).
   Skripti tekee jokaiselle kunnalle seuraavat asiat ja tulostaa jokaisesta rivin:
   - tarkistaa kunnan sivulta, onko siellä uusia vuosia, ja lisää ne tiedostoon `lahteet.json`
   - lataa puuttuvat tiedostot ja tulostaa rivimäärät ja summat vuosittain
   - Paimio: ajaa takautuvan testin arviointimenetelmälle ja arvioi puuttuvat toimielimet ja tulosalueet
   - hakee PRH:sta uudet toimittajat sekä ne, joiden tiedot ovat yli vuoden vanhoja
   - kirjoittaa tiedoston `tunnistamattomat.csv`
   - kokoaa kunnan `index.html`:n ja lopuksi etusivun (esittely, vertailu, ohje)
3. Aja testit. Ne tarkistavat muun muassa, että jokaisen sivun vuosisummat vastaavat lähdetiedostoja sentilleen ja että etusivun vertailun luvut vastaavat kuntien sivuja:
   ```
   pip install pytest
   python -m pytest tyokalut
   ```
   Jos muutit pohjaa `template.html`, aja myös selaintarkistus (vaatii Node.js:n, asennusohje tiedoston alussa):
   ```
   node tyokalut/tarkista_sivu.js
   node tyokalut/tarkista_kunnat.js
   node tyokalut/tee_og.js
   ```
4. Avaa sivut selaimessa ja katso, että uusi vuosi näyttää järkevältä.
5. Käy `tunnistamattomat.csv`:n alku läpi. Jos listan kärjessä on uusi iso toimittaja, lisää sen kotikunta `paivita.py`:n `KUNTA_KASIN`-sanakirjaan.
6. Nosta `paivita.py`:n `VERSIO`, lisää kohta tiedostoon `CHANGELOG.md` ja aja skripti uudelleen, jotta numero päivittyy sivulle. Päivitä `README.md`:n vuositaulukko ja testitulokset.
7. Vie GitHubiin tuplaklikkaamalla `julkaisu.cmd` repon juuressa (tai käsin: `git add -A`, `git commit`, `git tag -a vX.Y.Z -m "Kuvaus"` ja `git push --follow-tags`).

Jos kaupunki julkaisee tiedoston nimellä, jota skripti ei tunnista, lisää osoite käsin tiedostoon `lahteet.json`:

```json
"2026": "https://www.paimio.fi/uploads/2027/06/xxxxxxxx-ostolaskut_vuodelta_2026.xlsx"
```

## Tilinpäätökset ja investointihankkeet

Tilinpäätösten tunnusluvut haetaan erikseen, koska ne muuttuvat vain kerran vuodessa:

```
python tyokalut/paivita.py talous
```

Komento hakee vuodet 2015–2020 Tilastokeskukselta ja vuodesta 2021 eteenpäin Valtiokonttorilta ja kirjoittaa tiedoston `talous.json`. Uusi vuosi tulee mukaan, kun kunta on raportoinut rahoituslaskelman (yleensä huhtikuussa). Aja sen jälkeen koko koonti.

Investointihankkeet poimitaan kunnan tilinpäätöksen investointiosan toteutumisvertailusta, kun uusi tilinpäätös on julkaistu (yleensä kesäkuussa). Rakenne vaihtelee kunnittain ja vuosittain, joten poiminta on puoliautomaattinen:

1. Lataa PDF omaan kansioonsa (ei repoon) ja aja kunnan poimintaskripti kansiosta `hankkeet/poiminta/`; skriptit saavat kansiot ja tiedostot argumentteina ja tarvitsevat `pdfplumber`-kirjaston (Liedon skannatut sivut lisäksi tesseractin).
2. Lisää uuden vuoden rivit, lähde (`lahteet`) ja yhteensä-tarkistus tiedostoon `hankkeet/<kunta>.json`.
3. Testi `test_hankkeiden_summa_vastaa_tilinpaatosta` tarkistaa, että hankkeiden summa on lähellä rahoituslaskelman investointimenoja.

Hankkeiden luokat päätellään kunnan ryhmien nimistä (`talous.py`, `LUOKKASAANNOT`). Jos kunta ottaa käyttöön uuden ryhmän, tarkista että se saa oikean luokan.

## Kun kunta korjaa aineistoaan

Tietosuojaselosteen mukaan toiminimen nimen poistamista pyydetään kunnalta, ja sivusto noudattaa kunnan aineistoa. Skripti lataa vain puuttuvat vuodet, joten korjattu tiedosto ei tule mukaan itsestään:

1. Poista korjatun vuoden tiedosto kansiosta `lahdedata` (Paimio juuressa, muut kansioissa `lieto/` ja `kaarina/`).
2. Aja `python tyokalut/paivita.py`. Skripti lataa tiedoston uudelleen kunnan sivulta ja kokoaa sivut.
3. Tarkista selaimessa, ettei nimeä enää löydy, ja julkaise.

Jos kunta julkaisee korjatun tiedoston uudella osoitteella, päivitä osoite tiedostoon `lahteet.json`. Vanhat versiot sivuista jäävät gitin historiaan.

## Uuden kunnan lisääminen

1. Lisää kunta tiedostoon `kunnat.json`: kirjaamon sähköposti (`kirjaamo`, näkyy tietosuojaselosteessa), kansio (`polku`), kotikunnan nimi, lähdesivu, tiedostopääte, hakukuvio uusien vuosien löytämiseen, nimien taivutusmuodot kolmella kielellä, mahdolliset otsikoiden nimet (`nimet`) ja aineiston kuvaus.
2. Lisää vuosien tiedostojen osoitteet tiedostoon `lahteet.json`.
3. Aja `python tyokalut/paivita.py <kunta>`. Jos sarakkeita ei tunnisteta, lisää ne `SARAKKEET`-sanakirjaan.
4. Lisää kunnan nimi etusivun pohjan teksteihin (`juuri_template.html`: johdanto, huomiot, lähteet ja taulukko `gen`) ja tarkistukseen `tarkista_kunnat.js`.
5. Aja koko koonti, testit ja `tee_og.js`.

Jos kunnan aineistossa ei ole toimielintä, sivu piilottaa toimielimen rajauksen ja siihen perustuvat osat itse.

## Jos jokin menee pieleen

- **"Sarakkeita ei tunnistettu":** kaupunki on muuttanut sarakkeiden nimiä. Lisää uusi nimi `paivita.py`:n `SARAKKEET`-sanakirjaan pienillä kirjaimilla ja ilman välilyöntejä, viivoja ja pisteitä. Esimerkiksi sarake "Summa €" lisätään muodossa `'summa€': 'summa'`.
- **Takautuvan testin osuvuus putoaa:** kaupungin organisaatio tai kirjauskäytäntö on todennäköisesti muuttunut. Arvioihin ei silloin kannata luottaa. Kynnystä voi nostaa vakiolla `ARVIO_KYNNYS`, jolloin arvioita tehdään vähemmän mutta varmemmin.
- **Kuntajako muuttuu:** aja `python tyokalut/tee_kartta.py 2026` ja vaihda `paivita.py`:n `LUOKITUS`-vakion arvoksi `'20260101'`.
- **Toimittajan kunta näkyy "Ei tiedossa":** PRH:n avoimessa rajapinnassa ei ole kuntia, kuntayhtymiä, yhdistyksiä eikä säätiöitä. Lisää Y-tunnus ja kunta `KUNTA_KASIN`-sanakirjaan tai kunnan genetiivimuoto `KUNTA_GENETIIVI`-sanakirjaan.
- **Toimittajatiedot halutaan hakea heti uudelleen:** poista `prh_valimuisti.json`. Haku kestää muutaman minuutin. Muuten tiedot päivittyvät itsestään vuoden välein, ja rajapinnasta puuttuvia yritetään uudelleen 90 päivän välein.

## Sivun muokkaaminen

Ulkoasu ja toiminnot ovat tiedostossa `template.html`. Paikkamerkit `__DATA__`, `__MAP__`, `__FONT__`, `__HERO__`, `__DOWNLOADS__`, `__YEARS__`, `__VERSION__`, `__URL__`, `__LAHDESIVU__` ja `__KUNNAT__` korvataan ajon aikana, ja kohtaan `/*__LIIKE__*/` upotetaan tiedosto `liike.js`. Kunnan nimi kirjoitetaan pohjaan merkeillä `@@FI_GEN@@`, `@@SV_NIMI@@` ja niin edelleen, ja ne korvataan tiedoston `kunnat.json` taivutusmuodoilla. Skripti pysähtyy, jos jokin niistä puuttuu.

Tekstit ja kielet: suomenkieliset kiinteät tekstit ovat HTML:ssä, ja jokaisella käännettävällä elementillä on avain (`data-t="avain"`, attribuuteille `data-ta="aria-label:avain"`). Ruotsin ja englannin tekstit ovat samoilla avaimilla skriptin taulukossa `T`, jossa ovat myös koodissa muodostettavat tekstit kaikilla kolmella kielellä (funktio `t`). Kun lisäät tekstin, lisää avain kaikkiin kieliin; `tarkista_sivu.js` ilmoittaa puuttuvasta käännöksestä. Aineiston arvoja ei käännetä, paitsi taulukon `ARVOT` yleiset luokat, maakunnat ja kuntien ruotsinkieliset nimet.

Värit ovat CSS-muuttujina kohdassa `:root`, ja tumma ulkoasu määrittelee ne uudelleen kohdassa `:root[data-teema="tumma"]`. Käytä uusissa tyyleissä muuttujia, älä kiinteitä värejä.

Näkymän tila tallennetaan osoitteeseen funktioissa `lueOsoite` ja `saveHash`. Jos lisäät rajauksen tai valinnan, lisää se molempiin ja tarkistukseen `tarkista_sivu.js`, jotta vanhat linkit pysyvät toimivina.

Datan rivit ovat taulukoita, joiden sarakkeet on nimetty kahdessa paikassa: `paivita.py`:n `RIVI` ja `template.html`:n `const C`. Toimittajan sarakkeet ovat vastaavasti `kokoa_data`-funktion `sup`-listassa ja vakiossa `const P`. Jos lisäät sarakkeen, lisää se molempiin.

Otsikkokuvan värejä ja kuviota muutetaan tiedostossa `tee_kuva.py`. Aja se ja sen jälkeen `paivita.py`.

Saavutettavuuden tarkistuslista on `README.md`:n kohdassa Saavutettavuus. Käy se läpi aina, kun muutat pohjaa.
