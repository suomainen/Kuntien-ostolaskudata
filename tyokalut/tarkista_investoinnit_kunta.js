// Selaintarkistus kuntien sivujen Investoinnit-näkymälle (Paimio, Lieto, Kaarina): näkymä aukeaa kaikilla kielillä,
// ei JavaScript-virheitä eikä ulkoisia pyyntöjä, saavutettavuus (axe) vaaleana ja tummana, ei sivuttaisvieritystä
// (1280, 375 ja 320 px), tunnusluvut täsmäävät DATA.talous-arvoihin, hanketaulukon vuosi, luokka ja haku toimivat,
// PDF-linkit osoittavat oikealle sivulle, toimittajalinkki avaa toimittajan ja tyhjä tila toimii ilman talousdataa.
//
// Ajo:   node tyokalut/tarkista_investoinnit_kunta.js   (kunnat ensin koottuna: python tyokalut/paivita.py <kunta>)
const { chromium } = require('playwright');
const fs = require('fs');
const os = require('os');
const path = require('path');

const KUNNAT = JSON.parse(fs.readFileSync(path.join(__dirname, 'kunnat.json'), 'utf8'));
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const osoite = polku => 'file://' + path.resolve(polku).replace(/\\/g, '/');
const sivunPolku = k => path.resolve(__dirname, '..', k.polku, 'index.html');
let virheet = 0;
const tarkista = (ehto, kuvaus, lisa = '') => { console.log((ehto ? '  ok   ' : '  VIRHE ') + kuvaus + (ehto ? '' : ' ' + lisa)); if (!ehto) virheet++; };
async function axe(sivu, nimi) {
  await sivu.addScriptTag({ content: AXE });
  const r = await sivu.evaluate(async () => await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'] } }));
  tarkista(r.violations.length === 0, `axe: ${nimi}`, r.violations.map(v => `${v.id} ×${v.nodes.length} (${v.nodes[0].target.join(' ')})`).join('; '));
}
const ylivuoto = sivu => sivu.evaluate(() => document.documentElement.scrollWidth - innerWidth);
const lahella = (a, b) => a !== null && b !== null && Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b));

// Odotetut tunnusluvut lasketaan tässä erikseen suoraan datasta (ei sivun omilla funktioilla)
function odotetut(T) {
  const L = T.vuodet.length - 1;
  return {
    menot: T.investointimenot[L],
    nettoAs: T.nettoinvestoinnit[L] / T.asukkaat[L],
    tulo: T.vuosikate[L] / (T.investointimenot[L] - T.rahoitusosuudet[L]) * 100,
    vkpo: T.vuosikate[L] / T.poistot[L] * 100,
    lainaAs: T.lainakanta[L] / T.asukkaat[L],
  };
}
const muoto = {
  menot: v => (v / 1e6).toLocaleString('fi-FI', { maximumFractionDigits: 1 }) + ' M€',
  nettoAs: v => new Intl.NumberFormat('fi-FI', { maximumFractionDigits: 0 }).format(Math.round(v)) + ' €',
  tulo: v => v.toLocaleString('fi-FI', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + ' %',
  vkpo: v => v.toLocaleString('fi-FI', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + ' %',
  lainaAs: v => new Intl.NumberFormat('fi-FI', { maximumFractionDigits: 0 }).format(Math.round(v)) + ' €',
};

(async () => {
  const selain = await chromium.launch();
  const uusi = async leveys => {
    const s = await selain.newPage({ viewport: { width: leveys, height: 900 }, reducedMotion: 'reduce' });
    s.virheet = []; s.pyynnot = [];
    s.on('pageerror', e => s.virheet.push(e.message));
    await s.route('**/*', r => { const u = r.request().url(); if (!u.startsWith('file:') && !u.startsWith('data:')) { s.pyynnot.push(u); return r.abort(); } return r.continue(); });
    return s;
  };
  const avaa = async (s, tiedosto, hash) => { await s.goto('about:blank'); await s.goto(osoite(tiedosto) + hash); await s.waitForTimeout(700); };
  const nakyva = (s, sel) => s.evaluate(sel => { const e = document.querySelector(sel); return !!e && e.offsetParent !== null; }, sel);

  for (const [avain, k] of Object.entries(KUNNAT)) {
    const tiedosto = sivunPolku(k);
    for (const leveys of [1280, 375, 320]) {
      console.log(`\n${k.koti} ${leveys} px`);
      const s = await uusi(leveys);
      // Kaikki kielet: näkymä aukeaa, saavutettavuus ja leveys
      for (const kieli of ['fi', 'sv', 'en']) {
        await avaa(s, tiedosto, `#nakyma=investoinnit&kieli=${kieli}`);
        const n = await s.evaluate(() => ({ view: S.view, auki: !document.getElementById('p-investoinnit').hidden, muut: ['ohje', 'yhteenveto', 'kehitys', 'toimittaja'].every(v => document.getElementById('p-' + v).hidden),
          rajaus: document.getElementById('rajaus').hidden, tab: document.getElementById('t-investoinnit').getAttribute('aria-selected'), kpit: document.querySelectorAll('#iKpis .kpi').length,
          tabTeksti: document.querySelector('#t-investoinnit b').textContent, valikko: (document.querySelector('#valikko a[data-nakyma="investoinnit"]') || {}).textContent, lang: document.documentElement.lang }));
        const nimi = { fi: 'Investoinnit', sv: 'Investeringar', en: 'Investments' }[kieli];
        tarkista(n.view === 'investoinnit' && n.auki && n.muut && n.rajaus && n.tab === 'true' && n.kpit === 5 && n.lang === kieli, `näkymä aukeaa (${kieli}): välilehti valittuna, viisi tunnuslukua, ei rajauksia`, JSON.stringify(n));
        tarkista(n.tabTeksti === nimi && (n.valikko || '').trim() === nimi, `välilehden ja valikon nimi käännetty (${kieli})`, JSON.stringify(n));
        if (kieli !== 'fi') tarkista(await s.evaluate(() => [...document.querySelectorAll('#iHankkeet .hn')].every(e => e.getAttribute('lang') === 'fi') && !/[a-z]+:\(|undefined|NaN/.test(document.getElementById('p-investoinnit').innerText)),
          `hankkeiden nimet merkitty suomenkielisiksi eikä tekstissä ole puuttuvia käännöksiä (${kieli})`);
        await axe(s, `investoinnit, ${kieli}`);
        const yli = await ylivuoto(s); tarkista(yli <= 0, `ei sivuttaisvieritystä (${kieli})`, String(yli));
      }
      // Tumma teema
      await s.evaluate(() => document.querySelector('#kielet [data-kieli="fi"]').click());
      await avaa(s, tiedosto, '#nakyma=investoinnit'); await s.click('#teema'); await s.waitForTimeout(300);
      await axe(s, 'investoinnit, tumma ulkoasu'); tarkista(await ylivuoto(s) <= 0, 'ei sivuttaisvieritystä tummana');
      await s.click('#teema');

      if (leveys === 1280) {
        const T = await s.evaluate(() => DATA.talous);
        // Tunnusluvut
        const odot = odotetut(T), kpi = await s.evaluate(() => [...document.querySelectorAll('#iKpis .kpi')].map(e => ({ k: e.dataset.ik, rv: e.querySelector('.v').dataset.rv === undefined ? null : +e.querySelector('.v').dataset.rv, v: e.querySelector('.v').textContent })));
        for (const x of kpi) tarkista(lahella(x.rv, odot[x.k]) && x.v === muoto[x.k](odot[x.k]), `tunnusluku ${x.k} täsmää dataan (${x.v})`, JSON.stringify({ x, odotettu: odot[x.k], teksti: muoto[x.k](odot[x.k]) }));
        tarkista(await s.evaluate(() => /[+−][\d,]+ % vuodesta \d{4}/.test(document.querySelector('#iKpis .muutos').textContent) && document.querySelectorAll('#iKpis .spark').length === 5), 'investointimenoissa muutosmerkki ja trendiviivat');
        // Kaavio ja yksikkö
        const k1 = await s.evaluate(() => ({ svg: document.querySelector('#iKaavio svg[role="img"]').getAttribute('aria-label'), sarjat: document.querySelectorAll('#iSelite li').length, merkit: [...document.querySelectorAll('#iKaavio text')].map(t => t.textContent).filter(t => /lähde|sote/.test(t)), vuodet: document.querySelectorAll('#iTaulu tbody tr').length }));
        tarkista(k1.sarjat === 4 && k1.merkit.length === 2 && k1.vuodet === T.vuodet.length && k1.svg.includes('Investointimenot'), 'kehityskaaviossa neljä sarjaa, lähteen vaihdos ja sote-siirto merkitty, taulukossa kaikki vuodet', JSON.stringify(k1));
        await s.click('#iMittari [data-imit="as"]'); await s.waitForTimeout(200);
        const k2 = await s.evaluate(() => ({ hash: location.hash, eka: document.querySelector('#iSelite .a').textContent, painettu: document.querySelector('#iMittari [data-imit="as"]').getAttribute('aria-pressed') }));
        const odotAs = new Intl.NumberFormat('fi-FI', { maximumFractionDigits: 0 }).format(Math.round(T.investointimenot.at(-1) / T.asukkaat.at(-1))) + ' €';
        tarkista(k2.hash.includes('iyksikko=asukas') && k2.painettu === 'true' && k2.eka.endsWith(odotAs), 'yksikön vaihto €/asukas toimii ja tallentuu osoitteeseen', JSON.stringify({ ...k2, odotAs }));
        await s.click('#iMittari [data-imit="eur"]'); await s.waitForTimeout(200);
        // Omaisuuslajit ja luokat
        tarkista(await s.evaluate(() => document.querySelectorAll('#iLajit .pino').length === DATA.talous.vuodet.length && [...document.querySelectorAll('#iLajit .pt')].every(e => e.getAttribute('role') === 'img' && e.getAttribute('aria-label').length > 6)), 'omaisuuslajien palkit vuosittain tekstivaihtoehdon kanssa');
        tarkista(await s.evaluate(() => document.querySelectorAll('#iLuokat .pino').length === DATA.talous.yhteenveto.vuodet.length), 'hankeluokat vuosittain');
        // Hanketaulukko: vuosi, luokka, haku
        const H = T.hankkeet, vuodet = [...new Set(H.rivit.map(r => r[0]))].sort((a, b) => a - b);
        const rivit = () => s.evaluate(() => [...document.querySelectorAll('#iHankkeet tbody tr')].filter(tr => tr.querySelector('.hn')).map(tr => ({ nimi: tr.querySelector('.hn').textContent, l: +tr.querySelector('.hn').dataset.l,
          pdf: tr.querySelector('a.ipdf') && { href: tr.querySelector('a.ipdf').getAttribute('href'), v: +tr.querySelector('a.ipdf').dataset.v, s: +tr.querySelector('a.ipdf').dataset.s, uusi: tr.querySelector('a.ipdf').target === '_blank' && tr.querySelector('a.ipdf').rel === 'noopener' } })));
        let r0 = await rivit();
        tarkista(r0.length === H.rivit.filter(r => r[0] === vuodet.at(-1)).length && (await s.evaluate(() => +document.getElementById('f-ivuosi').value)) === vuodet.at(-1), `hanketaulukko näyttää oletuksena uusimman vuoden ${vuodet.at(-1)} kaikki rivit`, `${r0.length}`);
        for (const v of [vuodet[0], vuodet.at(-2)]) {
          await s.selectOption('#f-ivuosi', String(v)); await s.waitForTimeout(250);
          const rr = await rivit(), odotetut = H.rivit.filter(r => r[0] === v);
          tarkista(rr.length === odotetut.length && (await s.evaluate(() => location.hash)).includes('ivuosi=' + v), `vuoden ${v} valinta näyttää sen rivit ja tallentuu osoitteeseen`, `${rr.length}/${odotetut.length}`);
          const sivut = rr.map(r => r.pdf ? r.pdf.s : 0).sort((a, b) => a - b).join(), odotSivut = odotetut.map(r => r[8] || 0).sort((a, b) => a - b).join();
          const url = (H.lahteet[v] || H.lahteet[String(v)]).url;
          tarkista(rr.every(r => r.pdf && r.pdf.v === v && r.pdf.href === `${url}#page=${r.pdf.s}` && r.pdf.uusi) && sivut === odotSivut, `PDF-linkit vuodelle ${v} osoittavat tilinpäätöksen oikeille sivuille uuteen välilehteen`, JSON.stringify(rr.slice(0, 2)));
        }
        await s.selectOption('#f-ivuosi', String(vuodet.at(-1))); await s.waitForTimeout(250);
        const laskuri = {}; for (const r of H.rivit) if (r[0] === vuodet.at(-1)) laskuri[r[1]] = (laskuri[r[1]] || 0) + 1;
        const luokka = +Object.keys(laskuri).sort((a, b) => laskuri[b] - laskuri[a])[0], LK = ['talo', 'infra', 'vesi', 'liikunta', 'maa', 'irtain', 'osakkeet', 'muut'];
        await s.selectOption('#f-iluokka', String(luokka)); await s.waitForTimeout(250);
        let rr = await rivit();
        tarkista(rr.length === laskuri[luokka] && rr.every(r => r.l === luokka) && (await s.evaluate(() => location.hash)).includes('iluokka=' + LK[luokka]), `luokkasuodatin (${LK[luokka]}) näyttää vain luokan rivit`, `${rr.length}/${laskuri[luokka]}`);
        await s.selectOption('#f-iluokka', ''); await s.waitForTimeout(250);
        const sana = r0[0].nimi.split(/\s+/).find(w => w.length >= 5) || r0[0].nimi.slice(0, 5);
        await s.fill('#iHaku', sana); await s.waitForTimeout(500);
        rr = await rivit();
        const odotHaku = H.rivit.filter(r => r[0] === vuodet.at(-1) && (r[3] + ' ' + r[2]).toLowerCase().includes(sana.toLowerCase())).length;
        tarkista(rr.length === odotHaku && rr.length > 0 && (await s.evaluate(() => location.hash)).includes('ihaku='), `haku "${sana}" rajaa hankkeet`, `${rr.length}/${odotHaku}`);
        await s.fill('#iHaku', 'zzzqqq'); await s.waitForTimeout(500);
        tarkista(await s.evaluate(() => document.querySelectorAll('#iHankkeet .hn').length === 0 && document.getElementById('iHankeYht').textContent.includes('Ei hankkeita')), 'haku ilman osumia kertoo, ettei hankkeita ole');
        await s.fill('#iHaku', ''); await s.waitForTimeout(500);
        await s.click('#iHankkeet .sortbtn[data-sort="nimi"]'); await s.waitForTimeout(150);
        tarkista(await s.evaluate(() => document.activeElement.dataset.sort === 'nimi' && document.querySelector('#iHankkeet th[aria-sort]').getAttribute('aria-sort') === 'ascending'), 'hanketaulukon lajittelu toimii');
        const huom = await s.evaluate(() => document.getElementById('iHankeNote').textContent);
        tarkista((!H.nimetyt) === huom.includes('tiliryhmittäin') && H.netto === huom.includes('nettoja'), 'kuntakohtainen huomautus (tiliryhmät / nettoluvut) näkyy oikealle kunnalle', huom);
        // Osoitteen valinnat palautuvat ja ovat osoitteessa vain tässä näkymässä
        await avaa(s, tiedosto, `#nakyma=investoinnit&ivuosi=${vuodet[1]}&iluokka=${LK[luokka]}`);
        tarkista(await s.evaluate(([v, l]) => +document.getElementById('f-ivuosi').value === v && +document.getElementById('f-iluokka').value === l && !/(^|[#&])vuosi=/.test(location.hash), [vuodet[1], luokka]), 'linkin hankevuosi ja luokka palautuvat, eikä yhteenvedon vuosi ole osoitteessa');
        await s.click('#t-yhteenveto'); await s.waitForTimeout(300);
        tarkista(await s.evaluate(() => !/ivuosi|iluokka/.test(location.hash) && location.hash.includes('nakyma=yhteenveto')), 'muissa näkymissä investointivalinnat eivät ole osoitteessa');
        await s.goBack(); await s.waitForTimeout(300);
        tarkista(await s.evaluate(() => S.view === 'investoinnit' && location.hash.includes('ivuosi=')), 'selaimen Takaisin palaa investointeihin valintoineen');
        // Suurimmat hankkeet, ostolaskut ja toimittajat
        tarkista(await s.evaluate(() => document.querySelectorAll('#iSuurimmat tbody tr').length === DATA.talous.yhteenveto.suurimmat.length && [...document.querySelectorAll('#iSuurimmat .minip')].every(m => m.getAttribute('role') === 'img' && m.getAttribute('aria-label'))), 'suurimmat hankkeet ja vuosittaiset minipalkit tekstivaihtoehdon kanssa');
        const ost = await s.evaluate(() => [...document.querySelectorAll('#iOstot tbody tr')].map(tr => [...tr.cells].map(c => c.textContent)));
        const kattOk = ost.length === Object.keys(T.ostot).length && ost.every(([y, o, , k]) => { const v = T.ostot[y], i = T.vuodet.indexOf(+y); return v === null ? (o === '–' && k === '–') : k === Math.round(v / T.investointimenot[i] * 100) + ' %'; });
        tarkista(kattOk, 'ostolaskujen kattavuus % lasketaan investointimenoista', JSON.stringify(ost));
        const [nimi, yt] = T.ostot_toimittajat.find(x => x[1]);
        await s.click(`#iToimittajat a.itoim[href*="${yt}"]`); await s.waitForTimeout(500);
        const to = await s.evaluate(() => ({ view: S.view, yt: S.sup !== null && SUP[S.sup][1], nimi: document.getElementById('tNimi').textContent, hash: location.hash }));
        tarkista(to.view === 'toimittaja' && to.yt === yt && to.nimi.length > 0 && to.hash.includes('toimittaja=' + yt), `toimittajalinkki avaa toimittajan (${nimi})`, JSON.stringify(to));
        // Ohje ja valikko
        await avaa(s, tiedosto, '#nakyma=ohje');
        await s.click('#p-ohje a[data-nakyma="investoinnit"]'); await s.waitForTimeout(300);
        tarkista(await s.evaluate(() => S.view === 'investoinnit' && location.hash.includes('nakyma=investoinnit')), 'ohjeen linkki avaa Investoinnit-näkymän');
        for (const kieli of ['sv', 'en']) { await avaa(s, tiedosto, `#nakyma=ohje&kieli=${kieli}`);
          tarkista(await s.evaluate(() => !!document.querySelector('#p-ohje a[data-nakyma="investoinnit"]')), `ohjeessa mainitaan Investoinnit (${kieli})`); }
        await s.evaluate(() => document.querySelector('#kielet [data-kieli="fi"]').click());
        await avaa(s, tiedosto, '#nakyma=yhteenveto'); await s.click('#menuBtn'); await s.waitForTimeout(150); await s.click('#valikko a[data-nakyma="investoinnit"]'); await s.waitForTimeout(300);
        tarkista(await s.evaluate(() => S.view === 'investoinnit' && document.querySelector('#valikko a[data-nakyma="investoinnit"]').getAttribute('aria-current') === 'page'), 'valikon linkki avaa näkymän ja merkitsee sen nykyiseksi');
        await s.focus('#t-toimittaja'); await s.keyboard.press('ArrowDown'); await s.waitForTimeout(200);
        tarkista(await s.evaluate(() => S.view === 'investoinnit' && document.activeElement.id === 't-investoinnit'), 'välilehdet: nuolinäppäin siirtyy Investoinnit-välilehdelle');
      } else {
        await avaa(s, tiedosto, '#nakyma=investoinnit');
        tarkista(await nakyva(s, '#t-investoinnit') && await s.evaluate(() => document.getElementById('t-investoinnit').getBoundingClientRect().right <= innerWidth), 'kapealla näytöllä Investoinnit-välilehti näkyy');
      }
      tarkista(s.virheet.length === 0, 'ei JavaScript-virheitä', s.virheet.join(' | '));
      tarkista(s.pyynnot.length === 0, 'ei ulkoisia pyyntöjä', s.pyynnot.join(' '));
      await s.close();
    }
  }

  // Tyhjä tila: sivu ilman talousdataa ei kaadu
  console.log('\nTyhjä tila (ei DATA.talous)');
  const lahde = fs.readFileSync(sivunPolku(KUNNAT.lieto), 'utf8'), i = lahde.indexOf('const DATA = '), j = lahde.indexOf('\n', i);
  const rivi = lahde.slice(i, j).replace(/;\s*$/, '');
  const tyhja = lahde.slice(0, i) + 'const DATA = (d=>{ d.talous=null; return d; })(' + rivi.slice('const DATA = '.length) + ');' + lahde.slice(j);
  const tmp = path.join(os.tmpdir(), 'investoinnit_tyhja.html'); fs.writeFileSync(tmp, tyhja);
  for (const leveys of [1280, 375]) {
    const s = await uusi(leveys);
    await avaa(s, tmp, '#nakyma=investoinnit');
    tarkista(await s.evaluate(() => DATA.talous === null && !document.getElementById('iTyhja').hidden && document.getElementById('iSisalto').hidden && S.view === 'investoinnit'), `tyhjä tila näkyy (${leveys} px)`);
    await axe(s, `tyhjä tila ${leveys} px`);
    await s.click('#t-yhteenveto'); await s.waitForTimeout(300);
    tarkista(s.virheet.length === 0, 'ei JavaScript-virheitä ilman talousdataa', s.virheet.join(' | '));
    await s.close();
  }
  fs.unlinkSync(tmp);

  await selain.close();
  console.log(virheet ? `\n${virheet} virhettä` : '\nKaikki tarkistukset ok');
  process.exit(virheet ? 1 : 0);
})();
