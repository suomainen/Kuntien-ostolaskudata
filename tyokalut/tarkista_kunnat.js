// Kevyt selaintarkistus Liedon ja Kaarinan sivuille ja etusivulle (esittely, vertailu, ohje): saavutettavuus (axe), JavaScript-virheet,
// ulkoiset pyynnöt, sivuttaisvieritys, kielet ja kuntakohtaiset erot. Paimion sivun laaja tarkistus on tarkista_sivu.js.
//
// Ajo:   node tyokalut/tarkista_kunnat.js
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const KUNNAT = JSON.parse(fs.readFileSync(path.join(__dirname, 'kunnat.json'), 'utf8'));
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const osoite = polku => 'file://' + path.resolve(__dirname, '..', polku || '.', 'index.html').replace(/\\/g, '/');
let virheet = 0;
const tarkista = (ehto, kuvaus, lisa = '') => { console.log((ehto ? '  ok   ' : '  VIRHE ') + kuvaus + (ehto ? '' : ' ' + lisa)); if (!ehto) virheet++; };
async function axe(sivu, nimi, kohde = null) {
  await sivu.addScriptTag({ content: AXE });
  const r = await sivu.evaluate(async kohde => await axe.run(kohde || document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'] } }), kohde);
  tarkista(r.violations.length === 0, `axe: ${nimi}`, r.violations.map(v => `${v.id} ×${v.nodes.length} (${v.nodes[0].target.join(' ')})`).join('; '));
}
const ylivuoto = sivu => sivu.evaluate(() => document.documentElement.scrollWidth - innerWidth);

(async () => {
  const selain = await chromium.launch();
  // Tarkistukset ajetaan ilman liikettä (prefers-reduced-motion), jotta tulokset eivät riipu animaatioiden vaiheesta.
  const alkuperainen = selain.newPage.bind(selain); selain.newPage = (o = {}) => alkuperainen({ reducedMotion: 'reduce', ...o }); // liike tarkistetaan erikseen lopussa
  const uusi = async leveys => {
    const s = await selain.newPage({ viewport: { width: leveys, height: 900 } });
    s.virheet = []; s.pyynnot = [];
    s.on('pageerror', e => s.virheet.push(e.message));
    await s.route('**/*', r => { const u = r.request().url(); if (!u.startsWith('file:') && !u.startsWith('data:')) { s.pyynnot.push(u); return r.abort(); } return r.continue(); });
    return s;
  };
  const avaa = async (s, polku, hash) => { await s.goto('about:blank'); await s.goto(osoite(polku) + hash); await s.waitForTimeout(900); };

  for (const [avain, k] of Object.entries(KUNNAT).filter(([a]) => a !== 'paimio')) {
    for (const leveys of [1280, 375]) {
      console.log(`\n${k.koti} ${leveys} px`);
      const s = await uusi(leveys);
      for (const [nakyma, hash] of [['ohje', ''], ['yhteenveto', '#nakyma=yhteenveto'], ['yhteenveto 2021, kaaviot', '#nakyma=yhteenveto&vuosi=2021&kaavio=sup,tol,om,tili,ta,pl'],
        ['kehitys', '#nakyma=kehitys'], ['toimittajan haku', '#nakyma=toimittaja'], ['yhteenveto, sv', '#nakyma=yhteenveto&kieli=sv'], ['kehitys, en', '#nakyma=kehitys&kieli=en']]) {
        await avaa(s, k.polku, hash); await axe(s, nakyma);
        const yli = await ylivuoto(s); tarkista(yli <= 0, `ei sivuttaisvieritystä: ${nakyma}`, String(yli));
      }
      await s.click('#kielet [data-kieli="fi"]');
      await avaa(s, k.polku, '#nakyma=yhteenveto'); await s.click('#teema'); await s.waitForTimeout(300); await axe(s, 'tumma ulkoasu, yhteenveto'); await s.click('#teema');
      const iso = await s.evaluate(() => { const e = {}; for (const r of DATA.rows) e[r[2]] = (e[r[2]] || 0) + r[6]; const i = Object.keys(e).filter(i => DATA.sup[i][1]).sort((a, b) => e[b] - e[a])[0]; return DATA.sup[i][1]; });
      await avaa(s, k.polku, '#nakyma=toimittaja&toimittaja=' + iso); await axe(s, 'toimittajan sivu');
      tarkista(await s.evaluate(() => S.view === 'toimittaja' && !!document.querySelector('#p-toimittaja h2, #p-toimittaja h3')), 'Y-tunnuslinkki avaa toimittajan sivun');
      const t = await s.evaluate(() => ({ title: document.title, koti: DATA.kunta.koti, on: ON_TE, piilossa: [...document.querySelectorAll('.vain-te')].every(e => e.hidden || getComputedStyle(e).display === 'none'),
        nykyinen: document.querySelector('.puu details.nyt summary').textContent.trim(), linkit: [...document.querySelectorAll('.puu > a.pl')].map(a => a.getAttribute('href')),
        muut: [...document.querySelectorAll('.puu details:not(.nyt)')].map(d => d.querySelectorAll('a').length + ':' + d.open).join(), kuvakkeet: document.querySelectorAll('.puu svg.kuvake[aria-hidden="true"]').length,
        vuodet: Y.join(), summa: Math.round(DATA.rows.reduce((a, r) => a + r[6], 0) / 100) }));
      tarkista(t.title.includes(k.fi.gen) && t.koti === k.koti && t.nykyinen === k.koti, 'otsikko ja kuntavalinta ovat oikean kunnan', JSON.stringify(t));
      tarkista(t.linkit.join() === '../index.html,../index.html#nakyma=vertailu,../index.html#nakyma=toimittajahaku,../index.html#nakyma=investoinnit,../index.html#nakyma=opas,../index.html#nakyma=tietosuoja', 'sivuvalikon alussa ovat etusivu ja sen työkalut suhteellisina linkkeinä', t.linkit.join());
      tarkista(t.muut === '5:false,5:false' && t.kuvakkeet >= 16, 'muut kunnat ovat suljettuina haitareina, joissa on viisi näkymää, ja kuvakkeet ovat koristeita', JSON.stringify(t));
      if (leveys >= 1000) { await s.click('.puu details:not(.nyt) summary'); await s.waitForTimeout(200);
        const h = await s.evaluate(() => { const d = document.querySelector('.puu details:not(.nyt)'); return { auki: d.open, linkki: d.querySelector('a').getAttribute('href'), nakyy: d.querySelector('a').offsetParent !== null }; });
        tarkista(h.auki && h.nakyy && /^\.\.\/(paimio|lieto|kaarina)\/index\.html#nakyma=ohje$/.test(h.linkki), 'kunnan haitari aukeaa ja näyttää sen näkymät', JSON.stringify(h)); await axe(s, 'haitari auki'); }
      else tarkista(await s.evaluate(() => document.querySelector('.puu > a.pl').offsetParent === null && document.getElementById('t-yhteenveto').offsetParent !== null && [...document.querySelectorAll('#valikko a')].some(a => a.getAttribute('href') === '../index.html')), 'kapealla näytöllä puu on piilossa, kunnan näkymät näkyvät ja etusivulle pääsee valikosta');
      await avaa(s, k.polku, '#nakyma=yhteenveto'); await s.click('#menuBtn'); await s.waitForTimeout(200);
      const vk = await s.evaluate(() => ({ auki: getComputedStyle(document.getElementById('valikko')).display !== 'none', linkit: [...document.querySelectorAll('#valikko a')].map(a => a.getAttribute('href')), nykyinen: (document.querySelector('#valikko [aria-current]') || { dataset: {} }).dataset.nakyma,
        palkissa: [...document.querySelectorAll('.topbar .wrap > a, .topbar .wrap > .nav a')].filter(a => a.offsetParent && !a.closest('#valikko')).map(a => a.id || a.className), yli: document.documentElement.scrollWidth - innerWidth }));
      tarkista(vk.auki && vk.nykyinen === 'yhteenveto' && vk.linkit.length === 19 && vk.linkit.includes('../index.html#nakyma=tietosuoja') && vk.linkit.includes('#tietoa') && vk.linkit.includes(k.lahdesivu) && vk.linkit.some(l => l.includes('CHANGELOG')) && vk.yli <= 0, 'kunnan sivun valikossa ovat näkymät, sivusto, aineisto ja muut linkit kaikilla leveyksillä', JSON.stringify(vk));
      await axe(s, 'valikko auki'); await s.keyboard.press('Escape');
      await avaa(s, k.polku, '#nakyma=yhteenveto&vuosi=2024');
      const lisat = await s.evaluate(() => ({ muutos: (document.querySelector('#kpis .muutos') || {}).textContent, spark: !!document.querySelector('#kpis .spark'), tyhja: document.getElementById('tyhjaTila').hidden }));
      tarkista(/[+−][\d,]+ % vuodesta 2023/.test(lisat.muutos) && lisat.spark && lisat.tyhja, 'tunnusluvussa on muutos edelliseen vuoteen ja trendiviiva', JSON.stringify(lisat));
      await avaa(s, k.polku, '#nakyma=yhteenveto&vuosi=2024&haku=zzzzqqqq');
      tarkista(await s.evaluate(() => !document.getElementById('tyhjaTila').hidden && !document.querySelector('#kpis .muutos')), 'tyhjä tila näkyy, kun rajauksilla ei löydy rivejä'); await axe(s, 'tyhjä tila');
      await s.click('#tyhjaNollaa'); await s.waitForTimeout(400); tarkista(await s.evaluate(() => document.getElementById('tyhjaTila').hidden && S.q === '' && DATA.rows.length > 0 && document.querySelector('#kpis .v').textContent !== '0 €'), 'tyhjän tilan painike tyhjentää rajaukset');
      await avaa(s, k.polku, '#nakyma=kehitys'); tarkista(await s.evaluate(() => document.querySelectorAll('#p-kehitys td.osuus').length > 5), 'osuussarakkeissa on taustapalkki');
      tarkista(avain === 'lieto' ? (!t.on && t.piilossa) : t.on, avain === 'lieto' ? 'toimielinosat on piilotettu, kun aineistossa ei ole toimielintä' : 'toimielimet näkyvät', JSON.stringify(t));
      tarkista(t.vuodet === '2020,2021,2022,2023,2024,2025', 'vuodet 2020–2025', t.vuodet);
      tarkista(s.virheet.length === 0, 'ei JavaScript-virheitä', s.virheet.join(' | '));
      tarkista(s.pyynnot.length === 0, 'ei ulkoisia pyyntöjä', s.pyynnot.join(' '));
      await s.close();
    }
  }

  for (const leveys of [1280, 375, 320]) {
    console.log(`\nEtusivu ${leveys} px`);
    const s = await uusi(leveys);
    for (const kieli of ['fi', 'sv', 'en']) for (const nakyma of ['esittely', 'vertailu', 'toimittajahaku', 'opas', 'tietosuoja']) {
      await avaa(s, '', `#nakyma=${nakyma}&kieli=${kieli}`); await axe(s, `${nakyma}, ${kieli}`); const yli = await ylivuoto(s); tarkista(yli <= 0, `ei sivuttaisvieritystä: ${nakyma}, ${kieli}`, String(yli));
    }
    await s.evaluate(() => document.querySelector('#kielet [data-kieli="fi"]').click());
    for (const nakyma of ['esittely', 'vertailu', 'toimittajahaku', 'opas', 'tietosuoja']) { await avaa(s, '', '#nakyma=' + nakyma); await s.click('#teema'); await s.waitForTimeout(200); await axe(s, `tumma ulkoasu, ${nakyma}`); await s.click('#teema'); }
    await avaa(s, '', '');
    const e = await s.evaluate(() => ({ nakyma: S.view, h1: [...document.querySelectorAll('h1')].filter(h => h.offsetParent).length, kortit: document.querySelectorAll('.kuntakortti').length,
      linkit: [...document.querySelectorAll('.kuntakortti a')].map(a => a.getAttribute('href')).join(), hash: location.hash, nykyinen: document.querySelector('#nakymat [aria-current]').dataset.nakyma,
      puu: getComputedStyle(document.getElementById('sivu')).display !== 'none', puuNyt: (document.querySelector('#sivupuu [aria-current]') || {dataset: {}}).dataset.nakyma, puuKunnat: document.querySelectorAll('#sivupuu details').length, palkki: getComputedStyle(document.getElementById('nakymat')).display !== 'none' }));
    tarkista(e.puu === (leveys >= 1000) && e.palkki === (leveys < 1000) && e.puuNyt === 'esittely' && e.puuKunnat === 3, 'vasen valikko näkyy leveällä näytöllä myös etusivulla, kapealla näkymät ovat yläpalkissa', JSON.stringify(e));
    tarkista(e.nakyma === 'esittely' && e.h1 === 1 && e.kortit === 3 && e.nykyinen === 'esittely' && e.hash === '', 'esittely on oletus: yksi otsikko, kolme kuntakorttia, puhdas osoite', JSON.stringify(e));
    tarkista(e.linkit === 'paimio/index.html,lieto/index.html,kaarina/index.html', 'kuntakortit vievät kuntien sivuille', e.linkit);
    await s.click((leveys >= 1000 ? '#sivupuu' : '#nakymat') + ' [data-nakyma="vertailu"]'); await s.waitForTimeout(300);
    tarkista(await s.evaluate(() => S.view === 'vertailu' && location.hash.includes('nakyma=vertailu') && !document.getElementById('p-vertailu').hidden && document.getElementById('p-esittely').hidden && scrollY === 0 && document.title.includes('vertailu')), 'näkymän vaihto näyttää vertailun, päivittää osoitteen ja otsikon');
    await s.goBack(); await s.waitForTimeout(300); tarkista(await s.evaluate(() => S.view === 'esittely' && !document.getElementById('p-esittely').hidden), 'selaimen Takaisin palaa esittelyyn');
    await s.click('#p-esittely a[data-nakyma="opas"]'); await s.waitForTimeout(300);
    tarkista(await s.evaluate(() => S.view === 'opas' && document.activeElement.tagName === 'H1'), 'esittelyn painike avaa ohjeen ja siirtää kohdistuksen otsikkoon');
    await s.click('footer a[data-nakyma="tietosuoja"]'); await s.waitForTimeout(300);
    const ts = await s.evaluate(() => ({ nakyma: S.view, hash: location.hash, title: document.title, kortit: document.querySelectorAll('#p-tietosuoja .card').length,
      posti: [...document.querySelectorAll('#p-tietosuoja a[href^="mailto:"]')].length, kirjaamot: [...document.querySelectorAll('#p-tietosuoja .kirjaamot a')].map(a => a.getAttribute('href')).join(),
      kuntaan: document.getElementById('p-tietosuoja').textContent.includes('ota yhteyttä kuntaan') && !document.getElementById('p-tietosuoja').textContent.includes('piilotetaan kuukauden'), valikossa: !!document.querySelector('#valikko a[data-nakyma="tietosuoja"]') }));
    tarkista(ts.nakyma === 'tietosuoja' && ts.hash === '#nakyma=tietosuoja' && ts.title.includes('tietosuoja') && ts.kortit === 6 && ts.posti >= 5 && ts.kirjaamot === 'mailto:kirjaamo@paimio.fi,mailto:kirjaamo@lieto.fi,mailto:kirjaamo@kaarina.fi' && ts.kuntaan && ts.valikossa,
      'alatunnisteen linkki avaa tietosuojaselosteen, joka ohjaa nimen poistopyynnöt kuntien kirjaamoihin', JSON.stringify(ts));
    await avaa(s, '', '#nakyma=tietosuoja&kieli=sv');
    tarkista(await s.evaluate(() => { const x = document.getElementById('p-tietosuoja').textContent; return document.querySelector('#p-tietosuoja h1').textContent === 'Dataskydd' && !/ ja |avautuu|tietosuojaval/.test(x); }), 'tietosuojaseloste on käännetty ruotsiksi');
    await avaa(s, '', '#nakyma=tietosuoja&kieli=en');
    tarkista(await s.evaluate(() => { const x = document.getElementById('p-tietosuoja').textContent; return document.querySelector('#p-tietosuoja h1').textContent === 'Privacy' && !/ ja |avautuu|[äö]/.test(x); }), 'tietosuojaseloste on käännetty englanniksi');
    await avaa(s, '', '');
    await avaa(s, '', '#nakyma=vertailu&vuosi=2021');
    const v = await s.evaluate(() => ({ vuosi: Y[S.year], kpi: document.querySelectorAll('#kpit .kpi').length, rivit: document.querySelectorAll('#yhteiset tbody tr').length,
      linkki: document.querySelector('#yhteiset small a').getAttribute('href') }));
    tarkista(v.vuosi === 2021 && v.kpi === 3 && v.rivit > 0, 'linkin vuosi valitaan ja kolme kuntaa näkyy', JSON.stringify(v));
    tarkista(/^(paimio|lieto|kaarina)\/index\.html#nakyma=toimittaja&toimittaja=\d{7}-\d$/.test(v.linkki), 'toimittajan linkki vie kunnan toimittajasivulle', v.linkki);
    await s.selectOption('#minimi', '3'); await s.waitForTimeout(200);
    const kolme = await s.evaluate(() => [...document.querySelectorAll('#yhteiset tbody tr')].every(r => [...r.querySelectorAll('td.num')].slice(0, 3).every(td => td.textContent !== '–')));
    tarkista(kolme && (await s.evaluate(() => location.hash.includes('ostajia=3'))), 'rajaus kaikkiin kolmeen kuntaan toimii ja tallentuu osoitteeseen');
    await s.fill('#q', 'zzzzzz'); await s.waitForTimeout(400); tarkista(await s.evaluate(() => document.querySelectorAll('#yhteiset thead').length === 0), 'haku ilman osumia näyttää tyhjän tilan');
    await s.fill('#q', ''); await s.waitForTimeout(400); await s.click('#yhteiset [data-sort="name"]'); await s.waitForTimeout(200);
    tarkista(await s.evaluate(() => document.activeElement.dataset.sort === 'name' && document.querySelector('#yhteiset th[aria-sort]').getAttribute('aria-sort') === 'ascending'), 'lajittelu säilyttää kohdistuksen ja kertoo suunnan');
    await s.click('#yhteiset [data-avaa]'); await s.waitForTimeout(400);
    const tm = await s.evaluate(() => { const r = TOIM.get(S.yt); return { nakyma: S.view, hash: location.hash, nimi: document.getElementById('tNimi').textContent === r[1], viivat: document.querySelectorAll('#tKaavio path').length,
      selite: document.querySelectorAll('#tSelite li').length, rivit: document.querySelector('#tSisalto table').querySelectorAll('tbody tr').length, taulukot: document.querySelectorAll('#tSisalto table').length, ytj: !!document.querySelector('#tTiedot a[href^="https://tietopalvelu.ytj.fi/yritys/"]'), fokus: document.activeElement.tagName,
      summa: Math.abs(TSUMMA.get(S.yt) - r[3].reduce((a, o) => a + (o ? o.reduce((x, y) => x + y, 0) : 0), 0)) < 1, linkit: [...document.querySelectorAll('#tSisalto .napit a')].map(a => a.getAttribute('href')).join() }; });
    tarkista(tm.nakyma === 'toimittajahaku' && /nakyma=toimittajahaku&yt=\d{7}-\d/.test(tm.hash) && tm.nimi && tm.fokus === 'H1', 'yhteisen toimittajan nimi avaa toimittajanäkymän ja tallentuu osoitteeseen', JSON.stringify(tm));
    tarkista(tm.viivat === 4 && tm.selite === 4 && tm.rivit === 7 && tm.summa, 'toimittajan kaaviossa on neljä viivaa (yhteensä ja kunnat) ja taulukossa vuodet ja yhteensä', JSON.stringify(tm));
    tarkista(tm.taulukot === 3 && tm.ytj, 'toimittajalla on kuntakohtaiset tunnusluvut, suurimmat tilit ja YTJ-linkki', JSON.stringify(tm));
    await s.click('#tSisalto [data-tm="a"]'); await s.waitForTimeout(300);
    const as = await s.evaluate(() => { const r = TOIM.get(S.yt), j = r[3].findIndex(o => o && o.some(v => v > 0)), i = r[3][j].findIndex(v => v > 0), odotus = (r[3][j][i] / K[j].vaki[i]).toLocaleString('fi-FI', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      return { hash: location.hash, osuu: [...document.querySelectorAll('#tKaavio title')].some(t => t.textContent.includes(K[j].koti + ' ' + Y[i] + ': ' + odotus)), fokus: document.activeElement.dataset.tm, odotus }; });
    tarkista(as.hash.includes('mittari=asukas') && as.osuu && as.fokus === 'a', 'kaavion mittari euroa asukasta kohden laskee oikein ja tallentuu osoitteeseen', JSON.stringify(as));
    await axe(s, 'toimittaja, euroa asukasta kohden'); await s.click('#tSisalto [data-tm="e"]');
    tarkista(/^((paimio|lieto|kaarina)\/index\.html#nakyma=toimittaja&toimittaja=\d{7}-\d,?)+$/.test(tm.linkit), 'toimittajan linkit vievät kuntien toimittajasivuille', tm.linkit);
    await axe(s, 'toimittaja valittuna');
    await s.fill('#tq', 'kuntaliitto'); await s.waitForTimeout(400);
    const haku = await s.evaluate(() => ({ n: document.querySelectorAll('#tOsumat button[data-yt]').length, kaikki: [...document.querySelectorAll('#tOsumat button[data-yt]')].every(b => /kuntaliitto/i.test(b.textContent)), hash: location.hash }));
    tarkista(haku.n > 0 && haku.kaikki && haku.hash.includes('haku=kuntaliitto'), 'toimittajahaku rajaa listan ja tallentuu osoitteeseen', JSON.stringify(haku));
    await s.click('#tOsumat button[data-yt]'); await s.waitForTimeout(300); tarkista(await s.evaluate(() => /kuntaliitto/i.test(document.getElementById('tNimi').textContent) && document.querySelector('#tOsumat [aria-current]') !== null), 'listan toimittaja avautuu ja on merkitty valituksi');
    await s.fill('#tq', ''); await s.waitForTimeout(400);
    const kaikki = await s.evaluate(() => ({ n: document.querySelectorAll('#tOsumat button[data-yt]').length, yht: document.getElementById('tYhteenveto').textContent, data: DATA.toimittajat.length, lisaa: !document.getElementById('tLisaa').hidden, kartta: document.querySelectorAll('#tKartta path.k').length, vareja: new Set([...document.querySelectorAll('#tKartta path.k')].map(p => p.style.fill)).size, jako: document.querySelectorAll('#tOsumat .jako i').length }));
    tarkista(kaikki.n === 100 && kaikki.lisaa && kaikki.yht.replace(/\s/g, '').startsWith(String(kaikki.data)) && kaikki.kartta > 300 && kaikki.vareja >= 4 && kaikki.jako >= 100, 'ilman rajauksia listassa ovat kaikki toimittajat (100 kerrallaan), kartta on väritetty ja riveillä on kuntajako', JSON.stringify(kaikki));
    await s.click('#tLisaa'); await s.waitForTimeout(200); tarkista(await s.evaluate(() => document.querySelectorAll('#tOsumat button[data-yt]').length === 300 && document.activeElement.closest('#tOsumat') !== null), 'Näytä lisää tuo 200 riviä ja kohdistus siirtyy ensimmäiseen uuteen');
    await s.click('#tKunnat [data-j="2"]'); await s.waitForTimeout(200);
    const kaksi = await s.evaluate(() => ({ hash: location.hash, oikein: (() => { const L = tLaske(); return L.lista.every(x => x.per[2] === 0 && (x.r[3][0] || x.r[3][1])) && Math.abs(L.tot - L.lista.reduce((a, x) => a + x.e, 0)) < 1 && L.lista.length < DATA.toimittajat.length; })(), fokus: document.activeElement.dataset.j, painettu: document.querySelector('#tKunnat [data-j="2"]').getAttribute('aria-pressed') }));
    tarkista(kaksi.hash.includes('kunnat=paimio%2Clieto') && kaksi.oikein && kaksi.fokus === '2' && kaksi.painettu === 'false', 'kunnan voi kytkeä pois: lista ja summat lasketaan vain valituista kunnista', JSON.stringify(kaksi));
    await s.selectOption('#tEhto', 'kaikki'); await s.waitForTimeout(200);
    tarkista(await s.evaluate(() => { const L = tLaske(); return L.lista.length > 0 && L.lista.every(x => x.r[3][0] && x.r[3][1] && x.r[3][0].some(v => v) && x.r[3][1].some(v => v)) && location.hash.includes('ostaa=kaikki'); }), 'ehto kaikille valituille kunnille jättää vain molemmille myyneet');
    await s.click('#tVuodet [data-i="3"]'); await s.click('#tVuodet [data-i="4"]'); await s.waitForTimeout(200);
    const vv = await s.evaluate(() => { const L = tLaske(), x = L.lista[0]; return { hash: location.hash, summa: Math.abs(x.e - [0, 1].reduce((a, j) => a + x.r[3][j][3] + x.r[3][j][4], 0)) < 1, kaikkiV: document.querySelector('#tVuodet [data-i="kaikki"]').getAttribute('aria-pressed') }; });
    tarkista(vv.hash.includes('vuodet=2023%2C2024') && vv.summa && vv.kaikkiV === 'false', 'vuosirajaus laskee summat vain valituilta vuosilta', JSON.stringify(vv));
    await s.click('#tOsumat button[data-yt]'); await s.waitForTimeout(400);
    const det = await s.evaluate(() => ({ himmeat: document.querySelectorAll('#tSisalto tr.himmea').length, sub: document.querySelector('#tSisalto .kpi .sub').textContent }));
    tarkista(det.himmeat === 4 && det.sub.includes('2023, 2024') && det.sub.includes('Paimio, Lieto') && /Koko ajalta/.test(det.sub), 'valitun toimittajan summa on valituilta vuosilta ja kunnilta, ja koko ajan summa näkyy erikseen', JSON.stringify(det));
    await axe(s, 'toimittajat rajattuna');
    await s.evaluate(() => { const p = [...document.querySelectorAll('#tKartta path.k')].find(p => MAP.k[+p.dataset.i][0] === 'Turku'); p.dispatchEvent(new MouseEvent('click', { bubbles: true })); }); await s.waitForTimeout(300);
    tarkista(await s.evaluate(() => S.tkoti === 'Turku' && document.getElementById('tKoti').value === 'Turku' && tLaske().lista.every(x => x.r[2] === 'Turku') && location.hash.includes('kotikunta=Turku') && document.querySelector('#tKartta path.sel') !== null), 'kartan kunta rajaa listan sen toimittajiin ja valinta näkyy valikossa');
    await s.click('#tNollaa'); await s.waitForTimeout(300);
    // summaliukuri näppäimistöllä: alaraja 100 000 € (porras 6), yläraja 300 000 € (porras 8)
    await s.focus('#tSummaMin'); for (let i = 0; i < 6; i++) await s.keyboard.press('ArrowRight'); await s.focus('#tSummaMax'); for (let i = 0; i < 7; i++) await s.keyboard.press('ArrowLeft'); await s.waitForTimeout(300);
    const sl = await s.evaluate(() => { const L = tLaske(); return { hash: location.hash, n: L.lista.length, oikein: L.lista.every(x => x.e >= 100000 && x.e <= 300000), teksti: document.getElementById('tSummaL').textContent, vt: document.getElementById('tSummaMax').getAttribute('aria-valuetext') }; });
    tarkista(sl.hash.includes('summa=100000-300000') && sl.n > 0 && sl.oikein && sl.teksti.includes('100') && sl.vt.replace(/\s/g, '') === '300000€', 'summaliukuri rajaa toimittajat, joiden ostot ovat 100 000–300 000 €', JSON.stringify(sl));
    for (let i = 0; i < 5; i++) await s.keyboard.press('ArrowLeft'); tarkista(await s.evaluate(() => S.tsum[0] === 6 && S.tsum[1] === 6), 'liukurin yläraja ei mene alarajan alle');
    await axe(s, 'toimittajat, summaliukuri');
    await s.click('#tNollaa'); await s.waitForTimeout(300);
    const tolEnnen = await s.evaluate(() => tLaske().lista.length); await s.click('#tTolPalkit button'); await s.waitForTimeout(300);
    const tol = await s.evaluate(() => ({ n: tLaske().lista.length, yksi: new Set(tLaske().lista.map(x => x.r[4])).size, valikko: document.getElementById('tTol').value !== '', painettu: document.querySelector('#tTolPalkit [aria-pressed="true"]') !== null, hash: location.hash.includes('toimiala='), fokus: document.activeElement.closest('#tTolPalkit') !== null }));
    tarkista(tol.n > 0 && tol.n < tolEnnen && tol.yksi === 1 && tol.valikko && tol.painettu && tol.hash && tol.fokus, 'toimialapalkki rajaa listan toimialaan ja valinta näkyy valikossa', JSON.stringify(tol));
    await s.click('#tNollaa'); await s.waitForTimeout(300);
    await s.click('#tOsumat li:nth-child(1) .vertaa'); await s.click('#tOsumat li:nth-child(2) .vertaa'); await s.waitForTimeout(300);
    const vt = await s.evaluate(() => ({ kortti: !document.getElementById('tVertKortti').hidden, viivat: document.querySelectorAll('#tVertKaavio path[data-s]').length, lista: document.querySelectorAll('#tVertLista li').length, hash: /vertaa=\d{7}-\d%2C\d{7}-\d/.test(location.hash), painettu: document.querySelectorAll('#tOsumat .vertaa[aria-pressed="true"]').length, fokus: document.activeElement.classList.contains('vertaa') }));
    tarkista(vt.kortti && vt.viivat === 2 && vt.lista === 2 && vt.hash && vt.painettu === 2 && vt.fokus, 'kaksi toimittajaa valittuna vertailuun: yhteinen kaavio, valinta osoitteessa', JSON.stringify(vt));
    await axe(s, 'toimittajien vertailu');
    for (const n of [3, 4, 5]) await s.click(`#tOsumat li:nth-child(${n}) .vertaa`); await s.waitForTimeout(200);
    tarkista(await s.evaluate(() => S.tvert.length === 4 && document.querySelectorAll('#tVertKaavio path[data-s]').length === 4), 'vertailussa on enintään neljä toimittajaa');
    await s.click('#tVertTyhj'); await s.waitForTimeout(200); tarkista(await s.evaluate(() => document.getElementById('tVertKortti').hidden && !location.hash.includes('vertaa=')), 'vertailun voi tyhjentää');
    await s.click('#tVuodet [data-i="5"]'); await s.click('#tOsumat button[data-yt]'); await s.waitForTimeout(400);
    const vv2 = await s.evaluate(() => { const r = TOIM.get(S.yt), j = r[3].findIndex(o => o && o[5]), rivi = [...document.querySelectorAll('#tSisalto table')][1].querySelectorAll('tbody tr')[j], solut = [...rivi.querySelectorAll('td')].map(td => td.textContent.replace(/\s/g, ''));
      const edella = [...DATA.toimittajat.filter(x => x[3][j]).map(x => x[3][j][5]), ...K[j].muut.map(m => m[5])].filter(e => e > r[3][j][5]).length;
      return { ots: document.getElementById('tKunnH').textContent, ostot: +solut[0].replace('−', '-') === r[3][j][5], sija: solut[2].startsWith((edella + 1) + './'), rivit: +solut[3] === r[6][j][0][5], tilit: document.querySelectorAll('#tSisalto table')[2].querySelectorAll('tbody tr').length }; });
    tarkista(vv2.ots.includes('2025') && vv2.ostot && vv2.sija && vv2.rivit && vv2.tilit >= 1, 'toimittajan kunnittaiset luvut, sijoitus ja tilit lasketaan valituilta vuosilta', JSON.stringify(vv2));
    const lataus = s.waitForEvent('download', { timeout: 8000 }).catch(() => null); await s.click('#tCsv'); const dl = await lataus;
    const csv = dl ? fs.readFileSync(await dl.path(), 'utf8') : '';
    tarkista(!!dl && /^toimittajat_2025\.csv$/.test(dl.suggestedFilename()) && csv.charCodeAt(0) === 0xFEFF && csv.split('\r\n')[0].includes('Y-tunnus;Toimittaja;Kotikunta;Toimiala;Yhtiömuoto;Paimio €;Lieto €;Kaarina €;Yhteensä €') && csv.split('\r\n').length - 2 === await s.evaluate(() => tLaske().lista.length), 'rajatun listan voi ladata CSV-tiedostona', dl ? dl.suggestedFilename() + ' ' + csv.slice(0, 120) : 'ei latausta');
    await s.click('#tNollaa'); await s.waitForTimeout(300);
    tarkista(await s.evaluate(() => tLaske().lista.length === DATA.toimittajat.length && document.getElementById('tNollaa').hidden && !/kunnat=|vuodet=|kotikunta=|ostaa=/.test(location.hash)), 'Tyhjennä rajaukset palauttaa kaikki toimittajat');
    await s.fill('#tq', 'zzzzzz'); await s.waitForTimeout(400); tarkista(await s.evaluate(() => document.querySelectorAll('#tOsumat button[data-yt]').length === 0 && document.getElementById('tOsumaSub').textContent.length > 5), 'toimittajahaku ilman osumia kertoo sen');
    await s.click('#tTyhj'); await s.waitForTimeout(300); tarkista(await s.evaluate(() => document.querySelectorAll('#tOsumat button[data-yt]').length === 100 && document.getElementById('tq').value === ''), 'tyhjän tilan painike tyhjentää rajaukset');
    await avaa(s, '', ''); await s.focus('#menuBtn'); await s.keyboard.press('Enter'); await s.waitForTimeout(200); await axe(s, 'valikko auki');
    const mv = await s.evaluate(() => ({ auki: !document.getElementById('valikko').hidden && document.getElementById('menuBtn').getAttribute('aria-expanded') === 'true', fokus: document.activeElement.closest('#valikko') !== null,
      linkit: [...document.querySelectorAll('#valikko a')].map(a => a.getAttribute('href')), nykyinen: document.querySelector('#valikko [aria-current]').dataset.nakyma, yli: document.documentElement.scrollWidth - innerWidth }));
    tarkista(mv.auki && mv.fokus && mv.nykyinen === 'esittely' && mv.yli <= 0, 'valikko aukeaa näppäimistöllä, kohdistus siirtyy siihen ja nykyinen näkymä on merkitty', JSON.stringify(mv));
    tarkista(mv.linkit.length === 28 && mv.linkit.includes('#nakyma=tietosuoja') && ['paimio/index.html#nakyma=ohje', 'lieto/index.html#nakyma=yhteenveto', 'kaarina/index.html#nakyma=toimittaja'].every(l => mv.linkit.includes(l)) && mv.linkit.filter(l => l.startsWith('#nakyma=')).length === 6 && mv.linkit.some(l => l.includes('lieto.fi')) && mv.linkit.some(l => l.includes('CHANGELOG')), 'valikossa ovat näkymät, kuntien sivut, alkuperäiset aineistot ja muut linkit', mv.linkit.join(' '));
    await s.keyboard.press('Escape'); await s.waitForTimeout(100); tarkista(await s.evaluate(() => document.getElementById('valikko').hidden && document.activeElement.id === 'menuBtn'), 'Esc sulkee valikon ja palauttaa kohdistuksen painikkeeseen');
    await s.click('#menuBtn'); await s.click('#valikko a[data-nakyma="vertailu"]'); await s.waitForTimeout(300);
    tarkista(await s.evaluate(() => S.view === 'vertailu' && document.getElementById('valikko').hidden && document.activeElement.tagName === 'H1'), 'valikon linkki avaa näkymän, sulkee valikon ja siirtää kohdistuksen otsikkoon');
    await s.click('#menuBtn'); await s.mouse.click(4, 700); await s.waitForTimeout(100); tarkista(await s.evaluate(() => document.getElementById('valikko').hidden), 'napsautus valikon ulkopuolella sulkee sen');
    if (leveys < 720) { await s.click('#menuBtn'); await s.click('#valikko .lang [data-kieli="sv"]'); await s.waitForTimeout(300);
      tarkista(await s.evaluate(() => document.documentElement.lang === 'sv' && getComputedStyle(document.getElementById('kielet')).display === 'none'), 'kapealla näytöllä kieli vaihdetaan valikosta'); await axe(s, 'valikko auki, sv');
      await s.click('#valikko .lang [data-kieli="fi"]'); await s.keyboard.press('Escape'); }
    await avaa(s, '', '#nakyma=vertailu&vuosi=2022');
    if (leveys > 720) { await s.click('#copy'); await s.waitForTimeout(200);
      tarkista(await s.evaluate(() => getComputedStyle(document.getElementById('copy')).display !== 'none' && document.getElementById('live').textContent.length > 10 && document.getElementById('copyText').textContent !== 'Kopioi linkki tähän näkymään'), 'etusivulla on Kopioi linkki -painike, joka kertoo tuloksen'); }
    else { await s.click('#menuBtn'); await s.click('#copy2'); await s.waitForTimeout(200);
      tarkista(await s.evaluate(() => getComputedStyle(document.getElementById('copy')).display === 'none' && document.getElementById('live').textContent.length > 10), 'kapealla näytöllä linkin kopiointi on valikossa'); await s.keyboard.press('Escape'); }
    await avaa(s, '', '#vuosi=2023&tili=4340'); tarkista(s.url().includes('/paimio/index.html#vuosi=2023&tili=4340'), 'vanha Paimion linkki ohjautuu Paimion sivulle', s.url());
    await avaa(s, 'vertailu', '#vuosi=2022'); tarkista(/\/index\.html#nakyma=vertailu&vuosi=2022/.test(s.url()) && !s.url().includes('/vertailu/'), 'vanha vertailun osoite ohjautuu etusivun vertailuun', s.url());
    tarkista(s.virheet.length === 0, 'ei JavaScript-virheitä', s.virheet.join(' | '));
    tarkista(s.pyynnot.length === 0, 'ei ulkoisia pyyntöjä', s.pyynnot.join(' '));
    await s.close();
  }

  console.log('\nLatausluuranko');
  {
    // Sivu katkaistaan ennen dataa, jolloin nähdään tila, jossa selain on latauksen aikana
    const koko = fs.readFileSync(path.resolve(__dirname, '..', 'kaarina', 'index.html'), 'utf8'), alku = koko.slice(0, koko.indexOf('const DATA = ')) + '</script></body></html>';
    const s = await selain.newPage({ viewport: { width: 1280, height: 900 } });
    await s.route('http://testi.invalid/**', r => r.fulfill({ contentType: 'text/html; charset=utf-8', body: alku }));
    await s.goto('http://testi.invalid/kaarina/#nakyma=yhteenveto&kieli=sv'); await s.waitForTimeout(300);
    const kesken = await s.evaluate(() => ({ luokka: document.documentElement.classList.contains('lataa') || document.readyState === 'complete', luuranko: getComputedStyle(document.getElementById('luuranko')).display }));
    tarkista(kesken.luokka, 'katkaistu sivu latautuu ilman virhettä', JSON.stringify(kesken));
    const ennen = await s.evaluate(() => { document.documentElement.classList.add('lataa'); return { luuranko: getComputedStyle(document.getElementById('luuranko')).display, ohje: getComputedStyle(document.getElementById('p-ohje')).display, hero: getComputedStyle(document.getElementById('hero')).display,
      teksti: document.getElementById('luurankoTeksti').textContent, palat: document.querySelectorAll('#luuranko i').length }; });
    tarkista(ennen.luuranko === 'block' && ennen.ohje === 'none' && ennen.hero === 'none' && ennen.palat === 7 && ennen.teksti.startsWith('Sidan laddas'), 'latauksen aikana näkyvät paikanvaraajat ohjeen sijaan, ja teksti on linkin kielellä', JSON.stringify(ennen));
    tarkista(await s.evaluate(() => getComputedStyle(document.getElementById('h1piilo')).display !== 'none'), 'latauksen aikana sivulla on pääotsikko ruudunlukijalle');
    await axe(s, 'latausluuranko', '#luuranko'); await s.close();
    const v = await selain.newPage({ viewport: { width: 1280, height: 900 } });
    await v.goto(osoite('kaarina/') + '#nakyma=yhteenveto'); await v.waitForTimeout(900);
    tarkista(await v.evaluate(() => !document.documentElement.classList.contains('lataa') && getComputedStyle(document.getElementById('luuranko')).display === 'none' && !document.getElementById('p-yhteenveto').hidden), 'latauksen jälkeen paikanvaraajat katoavat ja näkymä näkyy');
    await v.goto('about:blank'); await v.goto(osoite('kaarina/')); await v.waitForTimeout(900);
    tarkista(await v.evaluate(() => !document.documentElement.classList.contains('lataa') && getComputedStyle(document.getElementById('p-ohje')).display !== 'none'), 'ohjeeseen avautuva sivu ei näytä paikanvaraajia');
    await v.close();
  }

  console.log('\nLiike');
  {
    const s = await selain.newPage({ viewport: { width: 1280, height: 900 }, reducedMotion: 'no-preference' });
    const jsVirheet = []; s.on('pageerror', e => jsVirheet.push(e.message));
    await s.goto(osoite('lieto/') + '#nakyma=yhteenveto');
    const luku = () => s.evaluate(() => ({ bar: parseFloat(getComputedStyle(document.querySelector('#yearChart .bar')).height), kohde: parseFloat(document.querySelector('#yearChart .bar').style.height) / 100 * document.querySelector('#yearChart .area').clientHeight,
      kpi: document.querySelector('#kpis .v').textContent, alku: document.body.classList.contains('alku') }));
    const a = await luku(); await s.waitForTimeout(1500); const b = await luku();
    tarkista(a.alku && a.bar < b.bar * 0.9 && Math.abs(b.bar - b.kohde) < 2 && !b.alku, 'pylväät kasvavat perusviivalta ja kortit tulevat sisään sivun avautuessa', JSON.stringify([a, b]));
    tarkista(a.kpi !== b.kpi && b.kpi === await s.evaluate(() => MUODOT.short(+document.querySelector('#kpis .v').dataset.rv)), 'tunnusluku rullaa ja päätyy oikeaan arvoon', JSON.stringify([a.kpi, b.kpi]));
    await s.click('#yearChart .col:nth-of-type(2)'); await s.waitForTimeout(60); const c = await s.evaluate(() => document.querySelector('#kpis .v').textContent); await s.waitForTimeout(700); const d = await luku();
    tarkista(c !== d.kpi && d.kpi !== b.kpi, 'vuoden vaihto rullaa tunnusluvun uuteen arvoon', JSON.stringify([b.kpi, c, d.kpi]));
    await axe(s, 'liikkeen jälkeen, yhteenveto');
    await s.click('#t-kehitys'); await s.waitForTimeout(1200);
    const laatikko = await s.locator('#kKaavio svg').boundingBox(); await s.mouse.move(laatikko.x + laatikko.width * 0.5, laatikko.y + laatikko.height * 0.5); await s.waitForTimeout(300);
    const v = await s.evaluate(() => ({ nakyy: getComputedStyle(document.getElementById('tip')).display === 'block', teksti: document.getElementById('tip').textContent, risti: document.querySelector('#kKaavio .risti').style.opacity }));
    tarkista(v.nakyy && /^20\d\d/.test(v.teksti) && v.risti === '1', 'viivakaavion päällä näkyy pystyviiva ja vihjelaatikko, jossa on vuosi ja sarjojen arvot', JSON.stringify(v));
    await s.mouse.move(5, 5); await s.waitForTimeout(200); tarkista(await s.evaluate(() => getComputedStyle(document.getElementById('tip')).display === 'none'), 'vihjelaatikko katoaa, kun hiiri poistuu kaaviosta');
    await s.goto('about:blank'); await s.goto(osoite('') + '#nakyma=toimittajahaku&yt=0204819-8'); await s.waitForTimeout(1300);
    const d1 = await s.evaluate(() => document.querySelector('#tKaavio path[data-s="0"]').getAttribute('d')); await s.click('[data-tm="a"]'); await s.waitForTimeout(150);
    const d2 = await s.evaluate(() => document.querySelector('#tKaavio path[data-s="0"]').getAttribute('d')); await s.waitForTimeout(700); const d3 = await s.evaluate(() => document.querySelector('#tKaavio path[data-s="0"]').getAttribute('d'));
    tarkista(d1 !== d2 && d2 !== d3 && d1 !== d3, 'viivat liukuvat uuteen muotoon, kun mittari vaihtuu', [d1, d2, d3].map(x => x.slice(0, 30)).join(' | '));
    await axe(s, 'liikkeen jälkeen, etusivun toimittaja');
    await s.goto('about:blank'); await s.goto(osoite('') + '#nakyma=toimittajahaku'); await s.waitForTimeout(1300);
    await s.click('#tOsumat li:nth-child(3) button[data-yt]'); await s.waitForTimeout(1500);
    const vier = await s.evaluate(() => ({ y: scrollY, kortti: Math.round(document.getElementById('tKortti').getBoundingClientRect().top), fokus: document.activeElement.id }));
    tarkista(vier.y > 200 && vier.kortti >= 50 && vier.kortti <= 120 && vier.fokus === 'tNimi', 'toimittajan valinta listasta vierittää sivun toimittajan tietoihin ja siirtää kohdistuksen sinne', JSON.stringify(vier));
    tarkista(jsVirheet.length === 0, 'ei JavaScript-virheitä', jsVirheet.join(' | '));
    await s.close();
    const r = await selain.newPage({ viewport: { width: 1280, height: 900 } });   // vähennetty liike: kaikki on heti lopullisessa tilassa
    await r.goto(osoite('lieto/') + '#nakyma=yhteenveto');
    const heti = await r.evaluate(() => ({ bar: parseFloat(getComputedStyle(document.querySelector('#yearChart .bar')).height), kohde: parseFloat(document.querySelector('#yearChart .bar').style.height) / 100 * document.querySelector('#yearChart .area').clientHeight,
      kpi: document.querySelector('#kpis .v').textContent === MUODOT.short(+document.querySelector('#kpis .v').dataset.rv), alku: document.body.classList.contains('alku') }));
    tarkista(Math.abs(heti.bar - heti.kohde) < 2 && heti.kpi && !heti.alku, 'vähennetyn liikkeen asetuksella mitään ei animoida', JSON.stringify(heti));
    await r.close();
  }

  await selain.close();
  console.log(virheet ? `\n${virheet} tarkistusta epäonnistui.` : '\nKaikki tarkistukset menivät läpi.');
  process.exit(virheet ? 1 : 0);
})();
