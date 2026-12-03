// Kevyt selaintarkistus muiden kuntien sivuille ja vertailusivulle: saavutettavuus (axe), JavaScript-virheet,
// ulkoiset pyynnöt, sivuttaisvieritys, kielet ja kuntakohtaiset erot. Paimion sivun laaja tarkistus on tarkista_sivu.js.
//
// Ajo:   node tyokalut/tarkista_kunnat.js
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const KUNNAT = JSON.parse(fs.readFileSync(path.join(__dirname, 'kunnat.json'), 'utf8'));
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const osoite = polku => 'file://' + path.resolve(__dirname, '..', polku, 'index.html').replace(/\\/g, '/');
let virheet = 0;
const tarkista = (ehto, kuvaus, lisa = '') => { console.log((ehto ? '  ok   ' : '  VIRHE ') + kuvaus + (ehto ? '' : ' ' + lisa)); if (!ehto) virheet++; };
async function axe(sivu, nimi) {
  await sivu.addScriptTag({ content: AXE });
  const r = await sivu.evaluate(async () => await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'] } }));
  tarkista(r.violations.length === 0, `axe: ${nimi}`, r.violations.map(v => `${v.id} ×${v.nodes.length} (${v.nodes[0].target.join(' ')})`).join('; '));
}
const ylivuoto = sivu => sivu.evaluate(() => document.documentElement.scrollWidth - innerWidth);

(async () => {
  const selain = await chromium.launch();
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
        nykyinen: document.querySelector('.kunnat [aria-current="page"]').textContent, linkit: [...document.querySelectorAll('.kunnat a')].map(a => a.getAttribute('href')),
        vuodet: Y.join(), summa: Math.round(DATA.rows.reduce((a, r) => a + r[6], 0) / 100) }));
      tarkista(t.title.includes(k.fi.gen) && t.koti === k.koti && t.nykyinen === k.koti, 'otsikko ja kuntavalinta ovat oikean kunnan', JSON.stringify(t));
      tarkista(t.linkit.join() === '../paimio/index.html,../lieto/index.html,../kaarina/index.html,../vertailu/index.html', 'kuntalinkit ovat suhteellisia', t.linkit.join());
      tarkista(avain === 'lieto' ? (!t.on && t.piilossa) : t.on, avain === 'lieto' ? 'toimielinosat on piilotettu, kun aineistossa ei ole toimielintä' : 'toimielimet näkyvät', JSON.stringify(t));
      tarkista(t.vuodet === '2020,2021,2022,2023,2024,2025', 'vuodet 2020–2025', t.vuodet);
      tarkista(s.virheet.length === 0, 'ei JavaScript-virheitä', s.virheet.join(' | '));
      tarkista(s.pyynnot.length === 0, 'ei ulkoisia pyyntöjä', s.pyynnot.join(' '));
      await s.close();
    }
  }

  for (const leveys of [1280, 375, 320]) {
    console.log(`\nVertailu ${leveys} px`);
    const s = await uusi(leveys);
    for (const kieli of ['fi', 'sv', 'en']) { await avaa(s, 'vertailu', '#kieli=' + kieli); await axe(s, kieli); const yli = await ylivuoto(s); tarkista(yli <= 0, `ei sivuttaisvieritystä: ${kieli}`, String(yli)); }
    await avaa(s, 'vertailu', '#vuosi=2021'); await s.click('#teema'); await s.waitForTimeout(200); await axe(s, 'tumma ulkoasu'); await s.click('#teema');
    const v = await s.evaluate(() => ({ vuosi: Y[S.year], kpi: document.querySelectorAll('.kpi').length, rivit: document.querySelectorAll('#yhteiset tbody tr').length,
      linkki: document.querySelector('#yhteiset small a').getAttribute('href'), kaikki: DATA.yhteiset.length }));
    tarkista(v.vuosi === 2021 && v.kpi === 3 && v.rivit > 0, 'linkin vuosi valitaan ja kolme kuntaa näkyy', JSON.stringify(v));
    tarkista(/^\.\.\/(paimio|lieto|kaarina)\/index\.html#nakyma=toimittaja&toimittaja=\d{7}-\d$/.test(v.linkki), 'toimittajan linkki vie kunnan toimittajasivulle', v.linkki);
    await s.selectOption('#minimi', '3'); await s.waitForTimeout(200);
    const kolme = await s.evaluate(() => [...document.querySelectorAll('#yhteiset tbody tr')].every(r => [...r.querySelectorAll('td.num')].slice(0, 3).every(td => td.textContent !== '–')));
    tarkista(kolme && (await s.evaluate(() => location.hash.includes('ostajia=3'))), 'rajaus kaikkiin kolmeen kuntaan toimii ja tallentuu osoitteeseen');
    await s.fill('#q', 'zzzzzz'); await s.waitForTimeout(400); tarkista(await s.evaluate(() => document.querySelectorAll('#yhteiset thead').length === 0), 'haku ilman osumia näyttää tyhjän tilan');
    await s.fill('#q', ''); await s.waitForTimeout(400); await s.click('#yhteiset [data-sort="name"]'); await s.waitForTimeout(200);
    tarkista(await s.evaluate(() => document.activeElement.dataset.sort === 'name' && document.querySelector('#yhteiset th[aria-sort]').getAttribute('aria-sort') === 'ascending'), 'lajittelu säilyttää kohdistuksen ja kertoo suunnan');
    tarkista(s.virheet.length === 0, 'ei JavaScript-virheitä', s.virheet.join(' | '));
    tarkista(s.pyynnot.length === 0, 'ei ulkoisia pyyntöjä', s.pyynnot.join(' '));
    await s.close();
  }

  await selain.close();
  console.log(virheet ? `\n${virheet} tarkistusta epäonnistui.` : '\nKaikki tarkistukset menivät läpi.');
  process.exit(virheet ? 1 : 0);
})();
