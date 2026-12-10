# Muutosloki

Versionumero on muotoa **pää.osa.korjaus**: pää = sivun kokonaan uusi versio, osa = uusi ominaisuus tai uuden vuoden aineisto, korjaus = pieni korjaus tai tarkennus. Uusin versio ensin. Pelkkä dokumentaation tai työkalujen muutos ei nosta numeroa.

## 3.12.0

- Uusi Investoinnit-näkymä etusivulle ja jokaisen kunnan sivulle. Kuntien tilinpäätösten tunnusluvut 2015–2025 (investointimenot, nettoinvestoinnit, vuosikate, poistot, lainakanta, investoinnit omaisuuslajeittain): 2015–2020 Tilastokeskukselta ja 2021 alkaen Valtiokonttorin kuntatalouden rajapinnasta.
- Investointihankkeet 2020–2025 poimittu kuntien tilinpäätösten investointiosista: talousarvio, toteuma ja linkki tilinpäätöksen sivulle, suurimmat monivuotiset hankkeet ja investoinnit luokittain.
- Etusivulla kuntien vertailu (€/asukas, tulorahoitus, investoinnit suhteessa poistoihin, lainakanta, kertymä), suurimmat hankkeet kaikista kunnista ja investointien suurimmat toimittajat yhdistettynä Y-tunnuksella. Ostolaskujen investoinnit (I-alkuinen palveluluokka) verrattuna tilinpäätökseen.
- Korjaus: Kaarinan vuoden 2025 ostoihin oli tullut lainojen lyhennyksiä 42,1 milj. € (tilit 2413 ja 2511). Taseen vastattavaa-puolen tilit (2xxx) jätetään nyt pois kaikilta kunnilta.
- Korjaus: vertailun huomio ja README väittivät, että investoinnit ovat mukana vain Kaarinan ostolaskuissa. Ne ovat mukana kaikissa kolmessa.
- Kuntaluokitus tallennetaan tiedostoon, jota käytetään, jos Tilastokeskuksen luokitusrajapinta ei vastaa.

## 3.11.0

- Etusivulle tietosuojaseloste kolmella kielellä (`#nakyma=tietosuoja`): kävijöistä ei kerätä tietoja, miksi aineistossa voi olla toiminimiä, oikeusperuste ja oikeudet. Virheet korjataan vastaamaan kunnan aineistoa. Nimen poistamista pyydetään kunnalta, jonka aineistossa nimi on; selosteessa ovat kuntien kirjaamojen osoitteet, ja sivusto päivitetään, kun kunta on korjannut aineistonsa.
- Linkki selosteeseen on vasemmassa valikossa, valikkonapin takana ja kaikkien sivujen alatunnisteessa.

## 3.10.1

- Jakotiedot täydennetty: etusivulle sivuston nimi, kielet, kuvan koko ja kuvateksti sekä X-kortin tiedot, kuntien sivuille X-kortin kuvateksti.
- Repoon `robots.txt`, joka osoittaa sivukarttaan.
- Valikoiden kuvakkeiden lähdepaketti on kirjattu tiedostoon `package.json`, jotta Dependabot seuraa sitä. README:ssä on taulukko kolmannen osapuolen tiedostoista ja oikeuksista.

## 3.10.0

- Kuntien sivuilla on sama ylävalikkorakenne kuin etusivulla: oikean yläkulman valikossa ovat näkymät, sivuston muut sivut ja kunnat, tieto aineistosta ja alkuperäinen aineisto, lähdekoodi, muutosloki, virheilmoitukset ja tekijän sivu. Yläpalkin erilliset linkit Ohje, Tietoa aineistosta ja Lähdekoodi siirtyivät valikkoon.
- Etusivulla on nyt myös Kopioi linkki tähän näkymään -painike. Kapealla näytöllä se on valikossa.

## 3.9.0

- Näkymän nimi on nyt Toimittajat (aiemmin Toimittajat kaikissa kunnissa).
- Summaliukuri kahdella kahvalla: listan voi rajata toimittajiin, joiden ostot ovat esimerkiksi 100 000–300 000 euroa.
- Toimialat palkkikaaviona listan alla: palkkia napsauttamalla lista rajautuu toimialaan.
- Toimittajien vertailu: listan +-painikkeella voi valita enintään neljä toimittajaa samaan viivakaavioon.
- Rajatun listan voi ladata CSV-tiedostona.
- Valitun toimittajan kunnittaiset tiedot (ostot, osuus, sijoitus, laskurivit, euroa asukasta kohden) ja suurimmat tilit lasketaan nyt valituilta vuosilta.
- Toimittajan valinta listasta vierittää sivun toimittajan tietoihin.

## 3.8.0

- Toimittajat kaikissa kunnissa on uusittu. Vasemmalla on lista kaikista toimittajista (6 861, joilla on Y-tunnus), oikealla kartta toimittajien kotikunnista ja valitun toimittajan laskutus.
- Rajaukset: ostajakunnat päälle ja pois (esimerkiksi vain Paimio ja Lieto), ehto "myynyt jollekin valituista" tai "kaikille valituille", vuodet, toimiala ja toimittajan kotikunta. Kotikunnan voi valita myös napsauttamalla karttaa.
- Listassa jokaisen toimittajan alla on palkki, joka näyttää ostojen jakautumisen kuntien kesken. Yhteenvetorivi kertoo rajausten mukaisen toimittajamäärän ja ostot.
- Valitun toimittajan summa lasketaan valituilta vuosilta ja kunnilta, ja koko ajan summa näkyy sen alla. Rajaukset tallentuvat jakolinkkiin.

## 3.7.0

- Vasen valikko on nyt myös etusivulla, joten sama valikko näkyy joka sivulla: Etusivu, Vertailu, Toimittaja kaikissa kunnissa, Sivuston ohje ja kunnat haitareina. Kapealla näytöllä linkit ovat yläpalkissa ja valikossa kuten ennenkin.
- Jakolinkissä on vuosi ja rajaukset vain näkymissä, jotka käyttävät niitä (Yhteenveto ja Kehitys). Ohjeen ja toimittajan sivun linkeissä niitä ei enää ole. Valinnat pysyvät silti muistissa, kun näkymää vaihtaa.

## 3.6.1

- Latausluuranko kuntien sivuilla: kun linkki vie suoraan Yhteenvetoon, Kehitykseen tai Toimittajaan, sivulla näkyvät harmaat paikanvaraajat siksi aikaa, kun data latautuu. Aiemmin näkyi hetken ohjesivu tai tyhjää.

## 3.6.0

- Kuntien sivujen vasen valikko on uusittu: ylimpänä Etusivu ja etusivun työkalut (Vertailu, Toimittaja kaikissa kunnissa, Sivuston ohje), sitten kunnat haitareina, joiden alla ovat kunnan näkymät. Kapealla näytöllä samat linkit ovat valikossa. Etusivun valikossa kunnat ovat samoin haitareina.
- Tunnusluvuissa on muutos edelliseen vuoteen ja pieni trendiviiva: kuntien sivujen Ostot yhteensä -luvussa sekä etusivun kuntakorteissa ja vertailussa.
- Tyhjä tila: kun rajauksilla tai haulla ei löydy mitään, sivu kertoo sen selvästi ja tarjoaa painikkeen rajausten tai haun tyhjentämiseen.
- Taulukoiden osuussarakkeissa on taustapalkki, josta suuruusluokan näkee silmäilemällä.
- Valikoissa on värilliset kuvakkeet (Fluent Emoji Flat, © Microsoft, MIT): 🏠 house, ⚖️ balance-scale, 🔍 magnifying-glass-tilted-left, 📖 open-book, 🏛️ classical-building, 📊 bar-chart, 📈 chart-increasing ja 🤝 handshake. Kuvakkeet ovat koristeita, ja merkitys on aina tekstinä vieressä.

## 3.5.1

- Etusivun näkymät (Esittely, Vertailu, Toimittaja, Ohje) ovat yläpalkissa sivuston nimen vieressä, ja nykyinen näkymä on korostettu.
- Oikeassa yläkulmassa on valikko, jossa ovat kaikki linkit: näkymät, kuntien sivut, kuntien alkuperäiset aineistot, lähdekoodi, muutosloki, virheilmoitukset ja tekijän sivu. Kapealla näytöllä kielivalinta on valikossa.

## 3.5.0

- Liikettä: sivun avautuessa kortit nousevat paikalleen porrastetusti ja pylväät kasvavat perusviivalta. Kun vuosi tai rajaus vaihtuu, tunnusluvut rullaavat uuteen arvoon ja pylväät, palkit ja viivat liukuvat uuteen muotoon.
- Viivakaavioissa hiiren kohdalla näkyy pystyviiva ja vihjelaatikko, jossa on vuosi ja kaikkien sarjojen arvot kerralla.
- Liike on pois päältä, jos käyttöjärjestelmässä on valittu vähennetty liike. Puukarttaa ja karttaa ei animoida.
- Liikkeen koodi on yhdessä tiedostossa `tyokalut/liike.js`, joka upotetaan sekä kuntien sivuihin että etusivuun.

## 3.4.1

- Kuntien sivujen kuntavalinnassa on linkki Etusivu, jolla pääsee takaisin sivuston etusivulle.

## 3.4.0

- Toimittaja-näkymässä (etusivu) lisää tietoa: kunnittain toimittajan sijoitus kunnan toimittajien joukossa, laskurivien määrä, keskimääräinen rivi, osuus kunnan ostoista ja ostot asukasta kohden vuodessa.
- Mitä toimittajalta on ostettu: kolme suurinta tiliä kunnittain.
- Toimittajan toimiala ja yhtiömuoto sekä linkki YTJ:hin.
- Kaavion voi vaihtaa näyttämään euroa asukasta kohden. Vertailun kuntakorteissa on ostot asukasta kohden.
- Väkiluvut (31.12.) haetaan Tilastokeskuksen rajapinnasta ja tallennetaan tiedostoon `tyokalut/vakiluvut.json`.

## 3.3.0

- Etusivulla uusi näkymä Toimittaja: hae toimittaja nimellä tai Y-tunnuksella ja näe sen ostot kaikissa kunnissa koko aineiston ajalta. Kaaviossa on neljä viivaa (yhteensä ja kunnat erikseen), taulukossa vuodet kunnittain, summat ja osuus kunnan ostoista, ja linkit toimittajan laskuihin kunkin kunnan sivulla.
- Vertailun Yhteiset toimittajat -taulukossa toimittajan nimi avaa tämän näkymän.
- Kuntien logot poistettu etusivulta ja reposta. Kuntakortissa on kunnan nimi tekstinä.

## 3.2.1

- Etusivun kuntakorteissa ovat kuntien logot. Logot on haettu kuntien verkkosivuilta (paimio.fi, lieto.fi, kaarina.fi), ja ne ovat kuntien omaisuutta.

## 3.2.0

- Sivuston juuressa on etusivu, jossa on kolme näkymää: Esittely (mistä on kyse ja kortit kuntien sivuille), Vertailu ja Ohje (mitä sivuilla voi tehdä ja mitä luvuista kannattaa tietää).
- Vertailu on nyt etusivun näkymä. Vanha osoite `/vertailu/` ohjaa sinne, ja kuntien sivujen Vertailu-linkki vie etusivun vertailuun.
- Kuntakortissa näkyy kunnan logo tai vaakuna, jos sen tiedosto on kansiossa `tyokalut/logot`. Muuten kortissa on kunnan alkukirjain.

## 3.1.0

- Paimion sivu on omassa kansiossaan `/paimio/` kuten muutkin kunnat. Sivuston juuri ohjaa vertailuun. Vanhat Paimion linkit, joissa on rajauksia tai näkymä, ohjautuvat juuresta Paimion sivulle.

## 3.0.1

- Repon nimi on nyt Kuntien-ostolaskudata, ja sivuston osoite on https://suomainen.github.io/Kuntien-ostolaskudata/. Sivujen osoitteet, jakotiedot, sivukartta ja linkit lähdekoodiin on päivitetty. Vanha osoite `/paimion-ostolaskudata/` ei enää toimi.

## 3.0.0

- Mukana kolme kuntaa: Paimion lisäksi Lieto ja Kaarina, vuodet 2020–2025. Jokaisella kunnalla on oma sivunsa samoilla näkymillä (Ohje, Yhteenveto, Kehitys, Toimittaja): Paimio entisessä osoitteessa, muut osoitteissa `/lieto/` ja `/kaarina/`. Vanhat Paimion linkit toimivat ennallaan.
- Uusi Vertailu-sivu (`/vertailu/`): kuntien ostot, toimittajamäärät, oman kunnan ja Varsinais-Suomen osuus sekä tiliryhmät rinnakkain vuosittain, ja toimittajat, joilta ostaa useampi kunta. Toimittajan kohdalta pääsee sen historiaan kunkin kunnan sivulla.
- Sivupalkissa on kunnan valinta (Paimio, Lieto, Kaarina, Vertailu). Kieli ja ulkoasu säilyvät sivulta toiselle.
- Sivu mukautuu kunnan aineistoon: Liedossa ei ole toimielintä, joten sen rajaus ja siihen perustuvat osat on piilotettu, ja tarkempi jako on kustannuspaikka. Kaarinassa se on vastuualue. Aineiston kuvaus ja lähde ovat kunnan omat.
- Liedon anonymisoimat toiminimet näkyvät yhtenä toimittajana nimellä Toiminimet (anonymisoitu). Avustukset ovat tiliryhmissä omana ryhmänään.
- Vertailusivu kertoo aineistojen erot: Kaarinan luvuissa ovat mukana investoinnit, Liedon luvuissa avustukset.
- Työkalut: kuntien asetukset tiedostossa `kunnat.json`, CSV-lähteiden luku (merkistön ja päivämäärämuodon tunnistus), jokaiselle sivulle oma some-jakokuva ja selaintarkistus `tarkista_kunnat.js`.

## 2.2.4

- Sisältöturvakäytäntö (CSP): selain estää sivua lataamasta mitään muualta tai lähettämästä tietoja minnekään.
- Dependabot seuraa koontityökalujen riippuvuuksia (`.github/dependabot.yml`), ja kehitystyökalut on kirjattu tiedostoon `package.json`.
- README:ssä kohta Tietoturva ja repossa `SECURITY.md` haavoittuvuuksista ilmoittamiseen.
- Riippuvuudet tarkistettu (`pip-audit`, `npm audit`): ei tunnettuja haavoittuvuuksia.

## 2.2.3

- Yhteiset toimittajat -lista näytetään myös vuodelta, jonka toimielin on arvioitu (2025). Otsikossa lukee laskettu arvio, ja listan yläpuolella kerrotaan, miten toimielin on päätelty, kuinka suuri osa euroista saatiin mukaan ja kuinka hyvin laskenta osui testivuonna.

## 2.2.2

- Kehitys-välilehden listojen otsikot ja saatteet muotoiltu niin, etteivät ne näytä väitteiltä yksittäisistä toimittajista: Toimittajat, joilta ostettiin eniten (aiemmin Suuret toimittajat) ja Yhteiset toimittajat (aiemmin Sama toimittaja usealla toimielimellä).
- Varaus on listan yläpuolella, ja viittaus hankintojen kynnysarvoihin siirtyi Ohje-välilehdelle. Listan oletusraja on 100 000 euroa (aiemmin 60 000).
- Yhteiset toimittajat -listaa ei näytetä vuodelta, jonka toimielin on arvioitu (2025).

## 2.2.1

- Näkymän vaihto vierittää sivun alkuun, jolloin uusi näkymä alkaa aina ylhäältä.

## 2.2.0

- Rauhallisempi ulkoasu: fonttikokoja on viisi (aiemmin 16) ja lihavuuksia kaksi, korttien väleissä ja sisällä on enemmän tilaa ja taulukon rivit ovat korkeampia.
- Harmaa tausta poistettu tunnusluvuista, hakukentistä ja valikoista: kortit ja kentät ovat valkoisia ohuella reunalla, ja sivun tausta on hennon sinertävä. Korteista poistettu varjo.
- Tunnuslukuja on neljä (ostot, toimittajat, paimiolaisten ja Varsinais-Suomen osuus); tositteet, rivit, keskimääräinen rivi, toimialat ja tilit ovat pienenä rivinä niiden alla.
- Sivupalkin näkymistä valittu on sininen ja muut pelkkää tekstiä.
- Puukartan laatikot ovat sinisen sävyjä suurimmasta pienimpään.
- Kapean näytön valikossa ovat myös näkymät Yhteenveto, Kehitys ja Toimittaja.
- Toimielimet ja Tiliryhmät ovat omina kortteinaan, ja selitteistä on poistettu toistuva Napsauta rajataksesi.

## 2.1.0

- Yläpalkin vasemmassa reunassa on sivuston nimi Paimion ostolaskudata, joka vie aloitukseen: ohje, uusin vuosi, ei rajauksia.
- Sininen otsikkopalkki näkyy vain aloituksessa (Ohje). Muissa näkymissä sisältö alkaa heti yläpalkin alta.
- Kysy ja ehdota on oma osionsa ennen Tietoa aineistosta -osiota, ja siinä on linkki tekijän sivulle summanen.org.
- Toimittaja-välilehdellä haun vieressä on painike Tyhjennä ja hae uudestaan.
- Yläpalkin linkeistä poistettu näkymät, koska ne ovat sivupalkissa. Jäljellä ovat Ohje, Tietoa aineistosta ja Lähdekoodi.

## 2.0.0

- Uusi asettelu: näkymät, vuosi ja kaikki rajaukset ovat vasemman reunan sivupalkissa, joka pysyy näkyvissä sivua vieritettäessä. Sisältö on oikealla.
- Sivupalkissa on valikot myös toimialalle, kunnalle, yritysmuodolle ja palveluluokalle, ja valitut rajaukset näkyvät kohdassa Valittuna.
- Puhelimella ja kapealla näytöllä rajaukset avautuvat alhaalta Rajaa-painikkeesta, joka näyttää voimassa olevien rajausten määrän. Vuoden voi vaihtaa sen vierestä.
- Iso otsikkokuva näkyy vain Ohje-näkymässä; muissa näkymissä otsikko on kapea palkki.
- Sivu käyttää leveän näytön koko leveyden (enintään 1640 px).

## 1.10.0

- Ohje on ensimmäinen välilehti ja avautuu oletuksena. Sen alussa kerrotaan, miksi sivu on tehty ja kenelle, ja pyydetään kysymyksiä ja parannusehdotuksia.
- Linkit, joissa on rajauksia mutta ei näkymää, avaavat edelleen yhteenvedon. Näkymä kirjoitetaan nyt aina osoitteeseen.

## 1.9.0

- Ohje omana välilehtenään: pikaopas, näkymät, rajaaminen, toimittajan tiedot, taulukot ja kaaviot, esimerkkikysymyksiä, käsitteet, lukujen tulkinta sekä kieli, ulkoasu ja näppäimistökäyttö. Suomeksi, ruotsiksi ja englanniksi.
- Puukartta on oletusnäkymä tileille, tulosalueille, palveluluokille ja toimialoille, ja laatikot ovat erivärisiä.
- Toimittajan tyyppi näytetään oletuksena osuuksina.
- Selaimen Takaisin-painike (myös hiiren sivupainike) palauttaa edellisen näkymän: jokainen valinta on oma askeleensa selaimen historiassa.
- Toimittaja-välilehdellä valitun vuoden saa pois merkistä tai painikkeesta Näytä kaikki vuodet, ja toimittajan voi vaihtaa painikkeesta Valitse toinen toimittaja.
- Sivukuvake (euromerkki) ja some-jaon tiedot: kuvaus, Open Graph -tiedot ja jakokuva `og-kuva.jpg` sekä `llms.txt` ja `sitemap.xml`.
- Yläpalkin linkeistä poistettu Lähdeaineisto (linkki on edelleen sivun alussa ja lopussa), jotta linkit mahtuvat näkyviin.

## 1.8.0

- Esitystavan valinta osioittain: tilit, tulosalueet, palveluluokat ja toimialat taulukkona tai puukarttana, toimittajat taulukkona tai kymmenen suurimman kaaviona, toimittajan tyyppi luettelona tai osuuksina (osuus toimittajista ja euroista rinnakkain). Valinta tallentuu linkkiin (`kaavio=`).
- Uudet jaottelut: yritysmuoto (myös rajauksena) ja tiliryhmät rengaskaaviona tai taulukkona.
- Toimittajataulukkoon sarakkeet tyyppi ja toimiala, tunnuslukuihin toimialojen ja käytössä olevien tilien määrä.
- Kehitys: Suuret toimittajat (vuoden ostot vähintään valitun rajan verran) ja Sama toimittaja usealla toimielimellä.
- Tietoa aineistosta -osioon kohta Mihin ostolaskudataa voi käyttää.
- Versionumero näkyy yläpalkissa.
- Toimittaja-välilehdellä voi valita vuoden pylväästä tai valikosta: näkyviin tulevat vuoden kuukaudet ja laskurivit (`tvuosi=`).
- Napsautettavat rivit erottuvat: nimi on korostettu ja rivin lopussa on kuvake (nuoli avaa toimittajan laskurivit, suppilo rajaa raportin). Sivun alussa on kuitattava vinkki.
- Taulukoiden vaakavieritys poistettu: sarakkeet tiivistetty, kapealla näytöllä näytetään vain tärkeimmät sarakkeet ja leveät taulukot saavat koko rivin.

## 1.7.0

- Kolme välilehteä sivun alussa: Yhteenveto, Kehitys (aiemmin Analyysit) ja Toimittaja. Vanhat linkit `nakyma=analyysit` toimivat edelleen.
- Kehitys: viivakaavio valituista riveistä (oletuksena viisi suurinta, taulukon valintaruuduilla enintään kuusi), trendiviiva jokaisella rivillä sekä kaaviot paikallisuudesta ja keskittyneisyydestä ja uusien ja poistuneiden toimittajien määrästä vuosittain. Sote-siirto 2023 on merkitty kaavioihin.
- Toimittaja: yhden toimittajan koko historia rajauksista riippumatta. Haku nimellä tai Y-tunnuksella, ostot vuosittain ja kuukausittain koko jaksolta, sijoitus ja osuus kaikista ja toimialan ostoista vuosittain, tilit ja toimielimet vuosittain sekä kaikki laskurivit. Näkymällä on pysyvä linkki (`nakyma=toimittaja&toimittaja=Y-tunnus`), ja toimittajan pikakatselusta pääsee siihen painikkeella Näytä koko historia.
- Korjaus: taulukon sisällä oleva ruudunlukijateksti saattoi aiheuttaa vaakavierityksen kapealla näytöllä.

## 1.6.0

- Sivu myös ruotsiksi ja englanniksi: kielipainikkeet FI, SV ja EN yläpalkissa. Valinta muistetaan selaimessa ja kulkee linkin mukana (`kieli=sv` tai `kieli=en`). Käännökset ovat epävirallisia; aineiston omat arvot (tilit, toimialat, palveluluokat, toimielimet, tulosalueet) näytetään suomeksi ja merkitään suomenkielisiksi ruudunlukijalle.
- Tumman ulkoasun vaihdin yläpalkissa. Oletus on vaalea, ja valinta muistetaan selaimessa. Kartan väriasteikko kääntyy tummassa ulkoasussa.
- Navigaatio yläpalkin oikeaan reunaan: Yhteenveto, Analyysit, Tietoa aineistosta, Lähdeaineisto ja Lähdekoodi. Kapealla näytöllä linkit ovat valikkopainikkeen takana.
- Sivun sisäiset linkit eivät enää hävitä näkymän tilaa osoitteesta.

## 1.5.1

- Kopioi linkki tähän näkymään -painike siirretty yläpalkkiin, joka pysyy näkyvissä sivua vieritettäessä.
- Yhteenveto- ja Analyysit-välilehdet isompina valintoina kuvauksineen.

## 1.5.0

- Analyysit-välilehti: kehitys vuosittain valitulla jaottelulla (toimiala, tili, palveluluokka, toimielin, kunta, maakunta, toimittajan tyyppi), uudet ja poistuneet toimittajat, paikallisuus tileittäin, toimittajat ostojen koon mukaan sekä paikallisuus ja keskittyneisyys vuosittain.
- Pysyvät linkit: näkymän osoitteessa on nyt vuosi, nimet ja koodit järjestysnumeroiden sijaan, joten linkki vie samaan näkymään myös aineiston päivityksen jälkeen. Osoitteeseen tallentuvat myös välilehti, jaottelu, mittarivalinnat, kartan alue ja avattu toimittaja.
- Kopioi linkki näkymään -painike.
- Selaintarkistus `tyokalut/tarkista_sivu.js`: saavutettavuus (axe), näppäimistökäyttö, linkkien pysyvyys ja analyysien luvut.

## 1.4.0

- Saavutettavuus WCAG 2.1 AA -tasolle: ohituslinkki sisältöön, näkyvä kohdistus, taulukoiden lajittelu ja rivien valinta painikkeina, toimittajan tiedot modaalisena ikkunana, kartalle tekstivaihtoehto (Kunta-valikko), tilaviesti ruudunlukijalle näkymän päivittyessä ja maininta uuteen välilehteen avautuvista linkeistä.
- Kontrastit: himmennetty teksti tummemmaksi, kohdistuskehys tummansiniseksi, kartan kuntarajoille ja himmennetyille pylväille erottuva reuna.
- Tekoälyhuomautus sivun huomioihin ja alatunnisteeseen sekä yhteystiedot korjauksia varten.
- Alatunnisteeseen tekijä, summanen.org, lähdekoodilinkki ja versionumero.
- Liikkeen vähentäminen käyttöjärjestelmän asetuksen mukaan.

## 1.3.0

- Palveluluokat: uusi taulukko ja rajaus (Valtiokonttorin kuntien yhteinen luokitus, aineistossa vuodesta 2022).
- Korjaus: 168 kotimaista toimittajaa oli merkitty ulkomaisiksi, koska maakoodi puuttuu vuosien 2020–2021 aineistosta.
- Arviointimenetelmän takautuva testi ajetaan jokaisella päivityksellä, ja tulokset näkyvät sivun huomioissa. Mukana nyt myös tulosalueen osuvuus.
- Hyvitysten määrä näkyy Ostot yhteensä -luvun alla. Negatiiviselle summalle ei näytetä palkkia eikä prosenttiosuutta.
- Kartan yhteyteen huomautus: kotikunta on yrityksen rekisteröity osoite.
- Otsikkokuva tehdään koodilla; kaupungin kuva poistettu.
- Koontiskripti jaettu funktioihin, lisätty testit, `tee_kartta.py`, `requirements.txt` ja `tunnistamattomat.csv`. PRH-tiedot haetaan uudelleen vuoden välein, ja uudet vuodet löytyvät kaupungin sivulta automaattisesti.

## 1.2.0

- Vuodelle 2025 toimielimet ja tulosalueet arvioituna palveluluokan perusteella. Arvioidut rivit merkitty.

## 1.1.0

- Suomen kuntakartta: kunnat väritetty ostosumman tai toimittajamäärän mukaan, rajaus koko Suomeen tai Varsinais-Suomeen, kunnan valinta rajaa raportin.
- Kuukausirajaus kaaviosta tai valikosta.
- Päivitystyökalut (`tyokalut/`) ja aloitteen tausta README:hen.

## 1.0.0

- Ensimmäinen julkaisu: ostot vuosilta 2020–2025, tunnusluvut, kaaviot, toimittajahaku ja rajaukset. Toimittajatiedot rikastettu PRH:n YTJ-rajapinnasta.
