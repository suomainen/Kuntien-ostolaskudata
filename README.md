# Kuntien ostolaskudata: Paimio, Lieto ja Kaarina

Selattavat verkkosivut Paimion, Liedon ja Kaarinan kaupunkien julkaisemasta ostolaskudatasta vuosilta 2020–2025. Jokaisella kunnalla on oma sivunsa, jolla voi tarkastella ostoja vuosittain, toimittajittain, tileittäin ja toimittajan sijainnin tai toimialan mukaan. Etusivulla on esittely, ohje, vertailu, joka näyttää kunnat rinnakkain ja toimittajat, joilta ostaa useampi kunta, sekä toimittajahaku, joka näyttää yhden toimittajan ostot kaikissa kunnissa.

| Sivu | Osoite |
|---|---|
| Etusivu: esittely, vertailu, toimittaja ja ohje | https://suomainen.github.io/Kuntien-ostolaskudata/ |
| Paimio | https://suomainen.github.io/Kuntien-ostolaskudata/paimio/ |
| Lieto | https://suomainen.github.io/Kuntien-ostolaskudata/lieto/ |
| Kaarina | https://suomainen.github.io/Kuntien-ostolaskudata/kaarina/ |

> **Huom.** Nämä ovat epävirallisia katselusivuja kuntien avoimesta datasta. Ne eivät ole kuntien ylläpitämiä palveluja. Viralliset aineistot löytyvät kuntien omilta sivuilta: [Paimio](https://www.paimio.fi/kaupunki-ja-hallinto/talous/), [Lieto](https://www.lieto.fi/hallinto-ja-osallistuminen/talous-ja-strategiat/avoin-data/) ja [Kaarina](https://kaarina.fi/fi/talous-ja-hankinnat/kaarinan-kaupungin-ostolaskut).
>
> Sivu ja sen koodi on tehty tekoälyavustajan avulla, ja tiedoissa voi olla virheitä. Tarkista olennaiset tiedot kaupungin alkuperäisestä aineistosta. Korjaukset ja huomiot: oskari@summanen.org tai [GitHubin issues](https://github.com/suomainen/Kuntien-ostolaskudata/issues).

## Tausta

Sivun lähtökohtana on valtuustoaloite *Paimion kaupungin ostolaskudatan selainpohjainen ja ajantasainen julkaiseminen verkkosivuilla*. Aloitteen jätti Oskari Summanen valtuustoryhmien puolesta (SDP, PS, KD, Vihr. ja Vas.) kaupunginvaltuuston kokouksessa 22.4.2026 (§ 19).

Aloitteessa esitetään, että Paimio siirtyy Excel-tiedostoina julkaistavasta ostolaskudatasta selainpohjaiseen raportointiin, jossa edellisen kuukauden ostolaskudata on nähtävillä kaupungin verkkosivuilla. Aloitteessa ehdotetaan lisäksi teknistä toteutusta, jota voi käyttää ilman erillisiä ohjelmia tai latauksia, ja toteutuksen aloittamista vuoden 2026 loppuun mennessä.

Tämä sivu on aloitteen tekijän tekemä esimerkkitoteutus. Se näyttää, miltä selainpohjainen raportointi voisi näyttää kaupungin jo julkaisemalla datalla.

- [Kokousasia: Kaupunginvaltuusto 22.4.2026 § 19](https://julkaisu.paimio.fi/dynasty10/cgi/DREQUEST.PHP?page=meetingitem&id=2026733-12)
- [Aloite (PDF)](https://julkaisu.paimio.fi/dynasty10/kokous/2026733-12-39533.PDF)

## Ominaisuudet

### Etusivu

- Esittely: mistä on kyse ja kortti jokaiselle kunnalle (uusimman vuoden ostot, muutos edelliseen vuoteen ja trendiviiva)
- Vertailu: kuntien ostot, toimittajamäärät, oman kunnan ja Varsinais-Suomen osuus, ostot asukasta kohden ja tiliryhmät rinnakkain vuosittain sekä toimittajat, joilta ostaa useampi kunta
- Toimittajat: kaikki toimittajat, joilla on Y-tunnus. Rajaukset ostajakunnan, vuosien, summan (liukuri), toimialan ja toimittajan kotikunnan mukaan, kartta toimittajien kotikunnista, toimialat palkkeina, enintään neljän toimittajan vertailu ja lataus CSV-tiedostona. Valitusta toimittajasta näkyvät ostot vuosittain ja kunnittain, sijoitus, laskurivit, ostot asukasta kohden ja suurimmat tilit.
- Investoinnit: kuntien investoinnit 2015–2025 rinnakkain (€ ja €/asukas), rahoitus (tulorahoitus, investoinnit suhteessa poistoihin, lainakanta), kertymä, investoinnit luokittain ja omaisuuslajeittain, suurimmat hankkeet kaikista kunnista, investointien suurimmat toimittajat yhdistettynä Y-tunnuksella sekä se, kuinka suuri osa investoinneista näkyy ostolaskuissa
- Sivuston ohje
- Tietosuojaseloste: kävijöistä ei kerätä tietoja; nimen poistamista pyydetään kunnalta, ja sivusto noudattaa kunnan aineistoa
- Sama vasen valikko ja ylävalikko joka sivulla; kunnat ovat valikossa haitareina

### Kunnan sivu

- Vuosivalinta 2020–2025 ja vuosien välinen vertailu
- Tunnusluvut: ostot yhteensä, toimittajien ja tositteiden määrä, keskimääräinen rivi, paikallisten ja maakunnallisten toimittajien osuus
- Ostot kuukausittain tositepäivämäärän mukaan. Kuukauden voi valita kaaviosta tai pudotusvalikosta, jolloin koko raportti rajautuu siihen.
- Toimittajalista hakutoiminnolla. Toimittajaa napsauttamalla näkyvät sen ostot vuosittain, tileittäin ja laskuriveittäin.
- Kuntakartta, jossa kunnat on väritetty toimittajien ostosumman tai toimittajamäärän mukaan. Kartan voi rajata koko Suomeen tai Varsinais-Suomeen, ja kuntaa napsauttamalla raportti rajautuu siihen.
- Jakaumat maakunnittain, kunnittain, toimialoittain ja toimittajan tyypin mukaan (yritys, julkinen sektori, järjestö tai säätiö)
- Rajaukset toimielimen, tilin, tulosalueen, palveluluokan, kunnan, maakunnan ja toimialan mukaan. Rajaukset voi yhdistää.
- Pysyvät linkit: näkymän tila (vuosi, rajaukset, välilehti, avattu toimittaja) on sivun osoitteessa nimillä ja koodeilla, joten linkki vie samaan näkymään myös aineiston päivityksen jälkeen. Linkin saa yläpalkin painikkeesta Kopioi linkki tähän näkymään, joka pysyy näkyvissä koko ajan.
- Kehitys-välilehti: ostojen kehitys vuosittain valitulla jaottelulla (esimerkiksi toimiala tai tili) viivakaaviona ja taulukkona, uudet ja poistuneet toimittajat, paikallisuus tileittäin, toimittajat ostojen koon mukaan sekä paikallisuus ja keskittyneisyys vuosittain
- Esitystavan valinta osioittain: taulukko tai kaavio (puukartta, kymmenen suurinta, osuudet, rengaskaavio). Valinta tallentuu linkkiin.
- Yritysmuoto ja tiliryhmät omina jaotteluinaan
- Toimittajat, joilta ostettiin eniten (valittava euroraja), ja yhteiset toimittajat eli sama toimittaja ja tili usealla toimielimellä
- Toimittaja-välilehti: yhden toimittajan koko historia eli ostot vuosittain ja kuukausittain, sijoitus toimittajien joukossa, tilit ja toimielimet vuosittain sekä kaikki laskurivit. Jokaisella toimittajalla on oma pysyvä linkki.
- Investoinnit-välilehti: tilinpäätösten tunnusluvut 2015–2025 (investointimenot, nettoinvestoinnit, vuosikate, poistot, lainakanta), investoinnit omaisuuslajeittain ja luokittain, tilinpäätöksen investointihankkeet 2020–2025 (talousarvio, toteuma, linkki tilinpäätöksen sivulle), suurimmat monivuotiset hankkeet, ostolaskujen kattavuus ja investointien suurimmat toimittajat
- Palveluluokat: mihin kaupungin palveluun ostot kohdistuvat (Valtiokonttorin kuntien yhteinen luokitus, aineistossa vuodesta 2022)
- Selaimen Takaisin-painike palauttaa edellisen näkymän
- Ohje-välilehti: pikaopas, esimerkkikysymyksiä ja käsitteet
- Sivupalkki: näkymät, vuosi ja rajaukset aina näkyvissä vasemmalla; puhelimella rajaukset avautuvat alhaalta
- Kolme kieltä: suomi, ruotsi ja englanti. Kielen voi vaihtaa yläpalkista, ja valinta kulkee linkin mukana. Ruotsin ja englannin käännökset ovat epävirallisia, ja aineiston omat arvot (tilit, toimialat, palveluluokat, toimielimet, tulosalueet) näytetään aina suomeksi.
- Vaalea ja tumma ulkoasu, vaihdin yläpalkissa
- Toimii puhelimella, tabletilla ja tietokoneella sekä näppäimistöllä ja ruudunlukijalla (WCAG 2.1 AA)

## Käyttö

Jokainen sivu on yksi itsenäinen `index.html`-tiedosto, johon data on upotettu, kansioissa `paimio/`, `lieto/` ja `kaarina/`. Repon juuren `index.html` on etusivu, jossa ovat esittely, kuntien vertailu ja ohje. Vanhat Paimion linkit, joissa on rajauksia, etusivu ohjaa Paimion sivulle, ja vanha osoite `/vertailu/` ohjaa etusivun vertailuun. Palvelinta tai asennuksia ei tarvita.

- **Paikallisesti:** avaa `index.html` selaimessa.
- **GitHub Pagesissa:** Settings → Pages → Source: *Deploy from a branch*, haara `main`, kansio `/ (root)`.

Sivu ei hae mitään verkosta. Data, kuntakartta, Rubik-fontti ja otsikkokuva on upotettu tiedostoon, joten sivu toimii myös ilman verkkoyhteyttä. Rubik-fontti on julkaistu [SIL Open Font License 1.1](https://openfontlicense.org) -lisenssillä.

## Aineisto

### Ostolaskudata

Lähteet:

- [Paimion kaupunki, ostolaskut 2020–2025](https://www.paimio.fi/kaupunki-ja-hallinto/talous/) (Excel)
- [Liedon kaupunki, avoin data](https://www.lieto.fi/hallinto-ja-osallistuminen/talous-ja-strategiat/avoin-data/) (CSV, lisenssi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.fi))
- [Kaarinan kaupunki, ostolaskut](https://kaarina.fi/fi/talous-ja-hankinnat/kaarinan-kaupungin-ostolaskut) (Excel)

Paimion kaupungin kuvaus aineistosta:

> Aineisto sisältää Paimion kaupungin palvelujen, aineiden, tarvikkeiden ja tavaroiden ostot sekä kuntien kirjanpidossa tiliryhmiin vuokrakulut ja muut toimintakulut kuuluvat ostot tiliöintirivitasolla. Summat ovat arvonlisäverottomia, loppukustannuksia kaupungille. Aineistosta on poistettu yksityishenkilöille maksetut laskut.
>
> Aineiston julkaisemisessa on noudatettu Kuntaliiton julkaisemaa Kuntien ja kuntayhtymien ostolaskudatan avaamisen ohjetta. Tiedot on poimittu kaupungin kirjanpitojärjestelmästä ja aineistoa on täydennetty YTJ:stä suomalaisten yritysten tiedoilla.
>
> Tiedot päivitetään vuosittain tilinpäätöksen hyväksymisen jälkeen.

Kuntien aineistot eroavat toisistaan:

| | Paimio | Lieto | Kaarina |
|---|---|---|---|
| Toimielin | on (2025 arvioitu) | ei ole | on |
| Tarkempi jako | tulosalue | kustannuspaikka | vastuualue |
| Investoinnit (I-alkuinen palveluluokka) | mukana, erottuvat 2022– | mukana, erottuvat 2021– | mukana, erottuvat 2021–2023 ja 2025 |
| Avustukset | ei | mukana | poistettu |
| Toiminimet | nimellä | anonymisoitu | nimellä |

Liedon anonymisoimat toiminimet näkyvät sivulla yhtenä toimittajana nimellä Toiminimet (anonymisoitu). Erojen vuoksi kuntien euromäärät eivät ole suoraan vertailukelpoisia, ja vertailusivu kertoo tämän.

Vuosittaiset tiedostot yhdistettiin kunnittain yhdeksi aineistoksi. Sarakkeiden nimet ja järjestys vaihtelevat vuosittain, joten ne yhtenäistettiin. Lisäksi toimielinten nimien lyhenteet yhtenäistettiin, esimerkiksi "Tekninen ltk" muutettiin muotoon "Tekninen lautakunta". Rivien summia ei ole muutettu.

Rivit ja ostot (alv 0 %) vuosittain:

| Vuosi | Paimio riviä | Paimio € | Lieto riviä | Lieto € | Kaarina riviä | Kaarina € |
|------:|-------:|-------:|-------:|-------:|-------:|-------:|
| 2020 | 15 331 | 42 147 443 | 43 988 | 68 314 468 | 40 100 | 123 341 729 |
| 2021 | 16 528 | 46 682 619 | 37 777 | 72 546 769 | 45 184 | 145 999 757 |
| 2022 | 13 268 | 47 077 910 | 38 537 | 81 359 640 | 48 948 | 145 038 615 |
| 2023 | 11 613 | 16 887 774 | 24 428 | 34 712 126 | 33 522 | 80 480 943 |
| 2024 | 11 611 | 25 297 654 | 24 556 | 42 796 225 | 33 343 | 94 289 258 |
| 2025 | 11 989 | 20 936 543 | 24 602 | 38 124 096 | 32 787 | 78 568 035 |

Liedon vuoden 2021 tiedoston lopussa on yhteensä-rivi, joka jätetään pois. Kaarinan vuoden 2025 tiedostossa on lainojen lyhennyksiä (tilit 2413 ja 2511, 42,1 milj. €); taseen vastattavaa-puolen tilit 2xxx eivät ole ostoja, joten skripti jättää ne pois. Liedon tiedostojen merkistö ja päivämäärien muoto vaihtelevat vuosittain, ja skripti tunnistaa ne.

### Tilinpäätökset ja investoinnit

Kuntien tilinpäätösten tunnusluvut (investointimenot, rahoitusosuudet, pysyvien vastaavien luovutustulot, vuosikate, poistot, lainakanta ja investoinnit omaisuuslajeittain) ovat kuntien itse raportoimia tietoja peruskunnasta ilman konsernia:

- 2015–2020: [Tilastokeskus, Kuntien ja kuntayhtymien raportoimat taloustiedot](https://pxdata.stat.fi/PxWeb/pxweb/fi/Kuntien_talous_ja_toiminta/) (CC BY 4.0), `tyokalut/hae_tilastokeskus.py`
- 2021–: [Valtiokonttori, kuntatalouden tietopalvelu](https://www.tutkihallintoa.fi/kuntatalous/) (CC BY 4.0), `tyokalut/hae_valtiokonttori.py`. Rajapinnan numerokoodien merkitys on päätelty rajapinnan XBRL-muodosta ja tarkistettu kuntien tilinpäätöksiä vasten.

Nettoinvestoinnit = investointimenot − rahoitusosuudet − luovutustulot. Tiedot tallennetaan tiedostoon `tyokalut/talous.json` (`python tyokalut/paivita.py talous`).

Investointihankkeet 2020–2025 on poimittu kuntien tilinpäätös-PDF:ien investointiosan toteutumisvertailuista (`tyokalut/hankkeet/`). Hankkeiden summat on tarkistettu rahoituslaskelmaa vasten; eroja on niinä vuosina, joina kunnan oman taulukon summat eivät täsmää (esim. Lieto 2023, Kaarina 2021–2022). Kuntien raportointi eroaa: Paimio raportoi määrärahat tiliryhmittäin (vain yksi nimetty hanke), Lieto hankkeittain, Kaarina hankkeittain nettona. Liedon 2024 tilinpäätös on skannattu ja luettu tekstintunnistuksella. Hankkeiden luokat (talonrakennus, infra, vesihuolto jne.) on päätelty kuntien omista ryhmistä vertailua varten.

Ostolaskujen investoinnit tunnistetaan I-alkuisesta palveluluokasta. Niiden summa on noin 79–102 % tilinpäätöksen investointimenoista niinä vuosina, joina palveluluokka on aineistossa.

### Toimittajatietojen rikastus

Toimittajien kunta, maakunta, päätoimiala ja yhtiömuoto haettiin Y-tunnuksella [PRH:n avoimesta YTJ-rajapinnasta](https://avoindata.prh.fi/). Kuntien väkiluvut (31.12. vuosittain, euroa asukasta kohden -lukuja varten) ovat [Tilastokeskuksen StatFin-tietokannasta](https://pxdata.stat.fi/PxWeb/pxweb/fi/StatFin/StatFin__vaerak/) (CC BY 4.0). Kartan kunta- ja maakuntarajat ovat Tilastokeskuksen avoimesta aineistosta (kunnat ja maakunnat 2025, 1:4 500 000, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.fi)). Kuntakoodit muutettiin kuntien ja maakuntien nimiksi [Tilastokeskuksen luokitusten](https://www.stat.fi/fi/luokitukset) avulla (kunnat ja maakunnat 2025).

## Rajoitukset ja huomiot

- **Sote-siirto 2023:** Vuodesta 2023 alkaen sosiaali- ja terveyspalvelut sekä pelastustoimi siirtyivät Varsinais-Suomen hyvinvointialueelle. Siksi ostot laskevat selvästi vuodesta 2022 vuoteen 2023.
- **Paimion vuosi 2025:** Aineistossa ei ole toimielin- eikä tulosaluetietoa. Ne on arvioitu palveluluokan, tilin ja toimittajan perusteella vuosien 2023–2024 aineistosta. Arvio tehdään vain, kun vähintään 80 % aiempien vuosien euroista on kuulunut samaan luokkaan; muut rivit jäävät ilman tietoa. Toimielin saatiin arvioitua 90 %:lle ja tulosalue 87 %:lle vuoden 2025 euroista. Arvioidut rivit on merkitty sivulla.
- **Arvion luotettavuus:** `paivita.py` testaa menetelmän jokaisella ajolla arvioimalla samalla tavalla vuoden 2024, jonka oikeat tiedot tunnetaan, vuosien 2022–2023 perusteella. Viimeisimmässä ajossa toimielin osui oikein 99,2 %:ssa arvioiduista euroista (arvio kattoi 90,8 % euroista) ja tulosalue 96,3 %:ssa (kattavuus 96,2 %). Luvut näkyvät myös sivun huomioissa.
- **Tositepäivämäärät:** Vuoden aineistoon kuuluu myös edellisen ja seuraavan vuoden päivämäärällä olevia tositteita, koska aineisto on rajattu tilikauden mukaan.
- **YTJ-tiedot kuvaavat nykytilaa**, eivät laskun aikaista tilannetta. Esimerkiksi toimittajan kotikunta tai toimiala on voinut muuttua. Tiedot haetaan uudelleen vuoden välein.
- **Kotikunta on yrityksen rekisteröity osoite**, ei välttämättä paikka, jossa palvelu tuotetaan. Valtakunnalliset yritykset näkyvät usein pääkonttorinsa kunnassa, mikä kasvattaa esimerkiksi Helsingin ja Uudenmaan osuutta.
- **Puuttuvat YTJ-tiedot:** PRH:n avoimessa rajapinnassa ei ole kuntia, kuntayhtymiä, yhdistyksiä, säätiöitä eikä osaa toiminimistä. Niiden osuus ostojen euroista on noin 45 %. Näiden toimittajien tyyppi ja kunta on päätelty nimestä, esimerkiksi "Liedon kunta" → Lieto. Muutaman kuntayhtymän kotikunta on asetettu käsin. Loput on merkitty "Ei tiedossa".
- **Hyvityslaskut** näkyvät negatiivisina riveinä ja vähentävät summia. Hyvitysten määrä näkyy Ostot yhteensä -luvun alla. Jos jonkin ryhmän summa on negatiivinen, sille ei näytetä palkkia eikä prosenttiosuutta.
- **Palveluluokan I-alkuiset koodit** (esimerkiksi I3051) eivät kuulu viralliseen luokitukseen. Ne ovat kaupungin omia, todennäköisesti investointeja samalle palvelulle.

## Päivittäminen

Sivut kootaan kansion `tyokalut` skriptillä: `python tyokalut/paivita.py`. Skripti tarkistaa kuntien sivuilta uudet vuodet, lataa aineistot, ajaa Paimion arvioinnin takautuvan testin ja kokoaa kaikkien kuntien sivut ja vertailusivun. Yhden kunnan voi koota antamalla sen nimen: `python tyokalut/paivita.py lieto`. Kuntien asetukset ja tekstit ovat tiedostossa `tyokalut/kunnat.json`. Testit ajetaan komennolla `python -m pytest tyokalut`. Tarkemmat ohjeet ovat tiedostossa [tyokalut/LUEMINUT.md](tyokalut/LUEMINUT.md).

## Tietosuoja

Sivuilla ei ole evästeitä, kävijäseurantaa eikä ulkoisia latauksia. Kuntien aineistossa voi olla toiminimiä, joiden nimi on yrittäjän oma nimi, joten etusivulla on tietosuojaseloste (`index.html#nakyma=tietosuoja`). Sen linjaukset ovat: virheet korjataan vastaamaan kunnan aineistoa, ja nimen poistamista pyydetään kunnalta, jonka aineistossa nimi on (selosteessa ovat kuntien kirjaamojen osoitteet tiedostosta `tyokalut/kunnat.json`). Kun kunta korjaa aineistonsa, sivut kootaan uudelleen; ohje on tiedostossa [tyokalut/LUEMINUT.md](tyokalut/LUEMINUT.md#kun-kunta-korjaa-aineistoaan).

## Saavutettavuus

Sivu noudattaa WCAG 2.1 AA -tasoa. Ratkaisut ovat pohjassa `tyokalut/template.html`:

- ohituslinkki sisältöön, otsikkotasot ilman hyppyjä ja maamerkit (navigaatio, sisältö, alatunniste)
- kaikki toiminnot näppäimistöllä: vuodet, kaavioiden pylväät, palkkiluettelot, taulukoiden lajittelu ja rivien valinta. Kohdistus säilyy samassa kohdassa, kun näkymä päivittyy.
- kapealla näytöllä rajaukset avautuvat modaalisena ikkunana, josta pääsee pois Esc-näppäimellä tai Sulje-painikkeella
- toimittajan tiedot avautuvat modaalisena ikkunana: kohdistus siirtyy ikkunaan, tausta ei ole käytettävissä, ja Esc palauttaa kohdistuksen avanneeseen riviin
- puukartan laatikot ovat painikkeita, joilla on nimi ja summa tekstinä, ja jokaisella kaaviolla on rinnallaan taulukko tai luettelo samoista luvuista
- viivakaavioissa sarjat erotetaan värin lisäksi numerolla, kaaviolla on tekstivastine ja samat luvut ovat taulukossa
- kartta on kuva, jolla on tekstivaihtoehto: Kunta-valikko ja Toimittajat kunnittain -luettelo tekevät saman kuin kartan napsauttaminen
- ruudunlukijalle tilaviesti, kun rajaus muuttaa näkymää, ja maininta uuteen välilehteen avautuvista linkeistä
- sivun kieli on merkitty (`lang`) ja vaihtuu kielivalinnan mukana; muunkielisellä sivulla suomeksi näytettävät aineiston arvot on merkitty suomenkielisiksi
- tekstin kontrasti vähintään 4,5:1 sekä vaaleassa että tummassa ulkoasussa, näkyvä kohdistuskehys, ei vaakavieritystä 320 px leveydellä, liike pois käyttöjärjestelmän asetuksen mukaan

Pohjan muutosten jälkeen tarkistetaan vähintään:

- automaattinen tarkistus (axe) yhteenvedossa, rajatussa näkymässä, kehityksessä, toimittajan historiassa ja toimittajan ikkunassa 1280 px ja 375 px leveydellä, lisäksi tummassa ulkoasussa sekä ruotsiksi ja englanniksi
- käyttö pelkällä näppäimistöllä: ohituslinkki, välilehdet nuolinäppäimillä, rajaus taulukosta, toimittajan ikkunan avaus ja sulku
- 320 px leveä näkymä ilman vaakavieritystä

Nämä ajaa `tyokalut/tarkista_sivu.js`, joka tarkistaa lisäksi linkkien pysyvyyden, kehityksen ja toimittajan historian luvut, kielen ja ulkoasun vaihdon sekä sen, että jokaiselle tekstille on käännös:

```
npm install
npx playwright install chromium
node tyokalut/tarkista_sivu.js
```

Tiedossa olevat rajoitukset: sivua ei ole testattu oikeilla ruudunlukijoilla (NVDA, VoiceOver), vaan automaattisella tarkistuksella ja näppäimistöllä. Kartan värisävyjen erot eivät yksinään välitä lukuja, joten tarkat arvot ovat luettelossa. Linkitetyt Excel-tiedostot ovat kaupungin julkaisemia, eikä niiden saavutettavuus ole tämän sivun hallinnassa.

## Tietoturva

### Mitä suojattavaa staattisessa sivussa on

Sivu on yksi staattinen HTML-tiedosto. Siinä ei ole palvelinkoodia, tietokantaa, kirjautumista, lomakkeita, evästeitä eikä kävijäseurantaa, eikä se käytä yhtään ulkopuolista JavaScript-kirjastoa. Kävijästä ei kerätä eikä lähetetä mitään tietoja. Selaimeen tallentuu vain kävijän oma kieli- ja ulkoasuvalinta sekä tieto kuitatusta vinkistä.

Tavallisen verkkopalvelun riskit (tietomurto palvelimelle, käyttäjätietojen vuoto, haavoittuva kirjasto kävijän selaimessa) eivät siksi koske tätä sivua. Jäljelle jää kolme asiaa:

| Riski | Miten se on hoidettu |
|---|---|
| Joku pääsee muuttamaan sivua GitHub-tilin tai repon kautta | Tilin suojaus kaksivaiheisella tunnistautumisella on ylläpitäjän vastuulla. Kaikki muutokset näkyvät repon historiassa. |
| Aineiston sisältö päätyy suoritettavaksi koodiksi (esimerkiksi toimittajan nimessä on HTML:ää) | Kaikki aineiston arvot käsitellään tekstinä ennen sivulle kirjoittamista. Lisäksi sivulla on sisältöturvakäytäntö (CSP), jolla selain estää sivua lataamasta mitään muualta tai lähettämästä tietoja minnekään. |
| Koontityökalun riippuvuudessa on haavoittuvuus | Riippuvuuksia käytetään vain ylläpitäjän koneella sivua koottaessa, eivätkä ne päädy sivulle. Niitä seurataan alla kuvatulla tavalla. |

### Mitä GitHub hoitaa

Sivu julkaistaan GitHub Pagesissa, joten GitHub vastaa palvelimista ja niiden päivityksistä, HTTPS-yhteydestä ja varmenteista sekä palvelunestohyökkäysten torjunnasta. Julkisessa repossa GitHub myös tarkistaa, ettei koodiin päädy salasanoja tai avaimia. Tässä repossa niitä ei ole, koska sivu ei käytä mitään tunnuksia.

### Riippuvuuksien seuranta

Riippuvuuksia on vähän, ja kaikki ovat kehitystyökaluja:

- Python (`requirements.txt`): pandas, numpy ja openpyxl, joilla `paivita.py` kokoaa sivun
- npm (`package.json`): Playwright ja axe-core, joilla `tarkista_sivu.js` ja `tarkista_kunnat.js` testaavat valmiit sivut, sekä `@iconify-json/fluent-emoji-flat`, josta valikoiden kymmenen kuvaketta on poimittu tiedostoon `tyokalut/kuvakkeet.json`

Niitä seurataan kahdella tavalla:

1. **Dependabot** (`.github/dependabot.yml`) tarkistaa molemmat viikoittain ja avaa päivityksistä pull requestin. Tunnetuista haavoittuvuuksista tulee lisäksi hälytys, kun Dependabot-hälytykset on kytketty päälle repon asetuksista (Settings → Advanced Security).
2. **Käsin ennen julkaisua**, kun riippuvuuksia on päivitetty:

   ```
   pip install pip-audit
   pip-audit -r requirements.txt
   npm audit
   ```

Jos tarkistus löytää haavoittuvuuden, sen CVE-tunnus katsotaan [CISAn KEV-luettelosta](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) (Known Exploited Vulnerabilities), jossa ovat haavoittuvuudet, joita tiedetään käytetyn oikeissa hyökkäyksissä. KEV-luettelossa oleva haavoittuvuus korjataan ennen kuin työkalua käytetään seuraavan kerran. Muut korjataan seuraavan päivityksen yhteydessä, koska työkalut käsittelevät vain kaupungin julkaisemia tiedostoja ylläpitäjän omalla koneella.

Haavoittuvuudesta ilmoittaminen on kuvattu tiedostossa [SECURITY.md](SECURITY.md).

## Versiointi

Versionumero on muotoa pää.osa.korjaus, ja muutokset kirjataan tiedostoon [CHANGELOG.md](CHANGELOG.md). Kun sivu muuttuu:

1. nosta `tyokalut/paivita.py`:n `VERSIO` ja lisää kohta tiedoston `CHANGELOG.md` alkuun (testi tarkistaa, että ne täsmäävät)
2. aja `python tyokalut/paivita.py`, `python -m pytest tyokalut` ja `node tyokalut/tarkista_sivu.js`
3. `git commit`, `git tag -a vX.Y.Z -m "Kuvaus"` ja `git push --follow-tags`

Kohdan 3 hoitaa Windowsissa tuplaklikattava `julkaisu.cmd` repon juuressa (ei ole gitissä; varsinainen skripti on `tyokalut/julkaisu.ps1`, logo `tyokalut/logo.txt`). Se näyttää konsolissa summanen.org-logon ja vaiheet palkkeineen: tuo repon juureen jätetyt `*.bundle`-tiedostot (Clauden muutokset pilvestä), tarkistaa version ja muutoslokin, hakee GitHubin muutokset (esim. Dependabot), tekee commitin muutoslokin perusteella ja tagin `vVERSIO`, vie kaiken GitHubiin ja odottaa, että GitHub Pages näyttää uuden version. Valinnat: `julkaisu.cmd -Koonti` kokoaa ensin sivut ja ajaa testit, `-NoPush` jättää GitHubin väliin ja `-Demo` näyttää vaiheet simuloituna muuttamatta mitään. Lokit ovat kansiossa `%TEMP%\kuntien_ostolaskudata_julkaisu`. Jos `julkaisu.cmd` puuttuu, sen voi tehdä yhdellä rivillä: `powershell -NoProfile -ExecutionPolicy Bypass -File tyokalut\julkaisu.ps1 -Repo . %*` ja `pause`.

**Etäjulkaisu puhelimella.** `julkaisu.cmd -AsennaVahti` asentaa kerran ajastetun tehtävän (Windowsin Tehtävien ajoitus, vain kirjautuneelle käyttäjälle, näkymättömänä), joka ajaa skriptin `tyokalut/julkaisu-vahti.ps1` kolmen minuutin välein. Kun Claude kirjoittaa repon juureen tiedoston `julkaise.pyynto` (ja mahdolliset muutospaketit `*.bundle`), vahti ajaa julkaisun ja kirjoittaa tuloksen tiedostoon `julkaisu-tulos.txt`, jonka Claude lukee. Pyyntötiedostossa sana `koonti` kokoaa myös sivut ja ajaa testit. Jos kansiossa on tallentamattomia muutoksia, vahti ei julkaise mitään. Kone pitää olla päällä ja käyttäjä kirjautuneena. Poisto: `julkaisu.cmd -PoistaVahti`.

Pelkkä dokumentaation tai työkalujen muutos ei nosta numeroa.

## Miten sivu on tehty

Sivut on tehty yhdessä Clauden kanssa, Anthropicin tekoälyavustajalla, jota käytettiin Claude-sovelluksen Cowork-tilassa.

## Lisätietoa

- [Kuntien ja kuntayhtymien ostolaskudatan avaamisen ohje](https://www.kuntaliitto.fi/julkaisut/2021/2112-kuntien-ja-kuntayhtymien-ostolaskudatan-avaamisen-ohje) (Kuntaliitto 2021)
- [Kuntien ja kuntayhtymien ostolaskut](https://www.kuntaliitto.fi/talous/kirjanpito-ja-tilinpaatos/kuntien-ja-kuntayhtymien-ostolaskut) (Kuntaliitto)
- [Kuntien ostolaskujen ja muiden asiakirjojen julkisuus](https://www.kuntaliitto.fi/laki/julkisuus-ja-tietosuoja/kunnille-saapuvat-tietopyynnot/kuntien-ostolaskujen-ja-muiden-asiakirjojen-julkisuus) (Kuntaliitto)

## Kolmannen osapuolen tiedostot ja oikeudet

| Tiedosto | Lähde ja versio | Lisenssi tai oikeus |
|---|---|---|
| `tyokalut/rubik-latin.woff2` | Rubik-fontti, latin-osajoukko | SIL Open Font License 1.1 |
| `tyokalut/kuvakkeet.json` | Fluent Emoji Flat, `@iconify-json/fluent-emoji-flat` 1.2.6 | MIT, © Microsoft Corporation |
| `tyokalut/kartta.json` | Tilastokeskus, kunnat ja maakunnat 2025, 1:4 500 000 | CC BY 4.0 |
| `tyokalut/vakiluvut.json` | Tilastokeskus, StatFin, väestö 31.12. | CC BY 4.0 |
| `tyokalut/prh_valimuisti.json` | PRH, YTJ:n avoin data | PRH:n avoimen datan käyttöehdot |
| `tyokalut/palveluluokat.json` | Valtiokonttori, kuntien palveluluokitus | avoin koodisto |
| `tyokalut/talous.json` | Tilastokeskus (2015–2020) ja Valtiokonttori (2021–), kuntien raportoimat taloustiedot | CC BY 4.0 |
| `tyokalut/hankkeet/*.json` | Paimion, Liedon ja Kaarinan tilinpäätökset 2020–2025, investointiosan toteutumisvertailu | julkisia asiakirjoja; poiminta tämän repon |
| `tyokalut/kuntaluokitus.json` | Tilastokeskus, kunnat ja maakunnat 2025 | CC BY 4.0 |
| Ostolaskudata sivuilla | Paimion, Liedon ja Kaarinan kaupungit | avoin data; Lieto CC BY 4.0 |

Kuntien logoja tai vaakunoita ei käytetä.

## Lisenssi

Sivun koodi on julkaistu MIT-lisenssillä (katso `LICENSE`).

Lisenssi ei koske aineistoja. Valikoiden kuvakkeet ovat Microsoftin [Fluent Emoji](https://github.com/microsoft/fluentui-emoji) -sarjasta (Flat, © Microsoft Corporation, MIT-lisenssi). Ostolaskudata on Paimion, Liedon (CC BY 4.0) ja Kaarinan kaupunkien julkaisemaa avointa dataa, toimittajatiedot ovat PRH:n avointa dataa ja kuntarajat Tilastokeskuksen avointa dataa (CC BY 4.0). Niihin sovelletaan kunkin julkaisijan käyttöehtoja. Otsikkokuva on tehty tämän repon koodilla (`tyokalut/tee_kuva.py`) ja kuuluu MIT-lisenssin piiriin.
