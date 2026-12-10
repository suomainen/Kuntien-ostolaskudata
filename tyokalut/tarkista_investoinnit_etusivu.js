// Selaintarkistus etusivun Investoinnit-näkymälle: avautuminen kolmella kielellä, JavaScript-virheet, saavutettavuus (axe, myös tumma ulkoasu),
// sivuttaisvieritys, luvut DATA:aan verrattuna, valinnat ja osoite, linkit kuntien sivuille ja toimittajiin sekä ylävalikko ja valikko.
//
// Ajo:   node tyokalut/tarkista_investoinnit_etusivu.js        (kuvakaappaukset: KUVAT=/polku/kansioon node ...)
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const OSOITE = 'file://' + path.resolve(__dirname, '..', 'index.html').replace(/\\/g, '/');
const KUVAT = process.env.KUVAT || '';
let virheet = 0;
const tarkista = (ehto, kuvaus, lisa = '') => { console.log((ehto ? '  ok   ' : '  VIRHE ') + kuvaus + (ehto ? '' : ' ' + lisa)); if (!ehto) virheet++; };
async function axe(sivu, nimi) {
  await sivu.addScriptTag({ content: AXE });
  const r = await sivu.evaluate(async () => await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'] } }));
  tarkista(r.violations.length === 0, `axe: ${nimi}`, r.violations.map(v => `${v.id} ×${v.nodes.length} (${v.nodes[0].target.join(' ')})`).join('; '));
}
const ylivuoto = sivu => sivu.evaluate(() => document.documentElement.scrollWidth - innerWidth);
const luku = s => +String(s).replace(/[\s €%]/g, '').replace('−', '-').replace(',', '.');

(async () => {
  const selain = await chromium.launch();
  const uusi = async leveys => {
    const s = await selain.newPage({ viewport: { width: leveys, height: 900 }, reducedMotion: 'reduce' });
    s.virheet = []; s.pyynnot = [];
    s.on('pageerror', e => s.virheet.push(e.message));
    await s.route('**/*', r => { const u = r.request().url(); if (!u.startsWith('file:') && !u.startsWith('data:')) { s.pyynnot.push(u); return r.abort(); } return r.continue(); });
    return s;
  };
  const avaa = async (s, hash) => { await s.goto('about:blank'); await s.goto(OSOITE + hash); await s.waitForTimeout(700); };

  for (const leveys of [1280, 375, 320]) {
    console.log(`\nInvestoinnit ${leveys} px`);
    const s = await uusi(leveys);
    for (const kieli of ['fi', 'sv', 'en']) {
      await avaa(s, `#nakyma=investoinnit&kieli=${kieli}`);
      const n = await s.evaluate(() => ({ nakyma: S.view, nakyy: !document.getElementById('p-investoinnit').hidden, h1: [...document.querySelectorAll('h1')].filter(h => h.offsetParent).map(h => h.textContent),
        kortit: document.querySelectorAll('#iKortit .kpi').length, title: document.title, lang: document.documentElement.lang,
        teksti: (() => { const k = document.getElementById('p-investoinnit').cloneNode(true); k.querySelectorAll('[lang="fi"]').forEach(e => e.remove()); return k.textContent; })() }));
      const odotettu = { fi: 'Investoinnit', sv: 'Investeringar', en: 'Investments' }[kieli];
      tarkista(n.nakyma === 'investoinnit' && n.nakyy && n.h1.length === 1 && n.h1[0] === odotettu && n.kortit === 3 && n.lang === kieli && n.title.toLowerCase().includes(odotettu.toLowerCase()), `näkymä aukeaa: ${kieli}`, JSON.stringify({ ...n, teksti: undefined }));
      if (kieli !== 'fi') tarkista(!/ ja |Investointi|vuosittain|asukasta|Kaikki kunnat|Hanke/.test(n.teksti), `näkymä on käännetty: ${kieli}`, (n.teksti.match(/.{30}( ja |Investointi|vuosittain|asukasta|Kaikki kunnat|Hanke).{30}/) || [''])[0]);
      await axe(s, `investoinnit, ${kieli}`);
      const yli = await ylivuoto(s); tarkista(yli <= 0, `ei sivuttaisvieritystä: ${kieli}`, String(yli));
      if (kieli !== 'fi') {   // valikko ja ylävalikko käännettyinä
        const yv = await s.evaluate(() => ({ nauha: document.querySelector('#nakymat [data-nakyma="investoinnit"]').textContent, valikko: document.querySelector('#valikko a[data-nakyma="investoinnit"]').textContent.trim() }));
        tarkista(yv.nauha === odotettu && yv.valikko === odotettu, `ylävalikon ja valikon linkki on käännetty: ${kieli}`, JSON.stringify(yv));
      }
    }
    await s.evaluate(() => document.querySelector('#kielet [data-kieli="fi"]').click());
    await avaa(s, '#nakyma=investoinnit'); await s.click('#teema'); await s.waitForTimeout(300);
    await s.evaluate(() => document.querySelectorAll('#p-investoinnit details').forEach(d => d.open = true));
    await axe(s, 'tumma ulkoasu, taulukot auki'); tarkista(await ylivuoto(s) <= 0, 'ei sivuttaisvieritystä tummana taulukot auki');
    if (KUVAT && leveys !== 320) await s.screenshot({ path: path.join(KUVAT, `etusivu_investoinnit_${leveys}_tumma.png`), fullPage: true });
    await s.click('#teema');
    await avaa(s, '#nakyma=investoinnit');
    if (KUVAT && leveys !== 320) await s.screenshot({ path: path.join(KUVAT, `etusivu_investoinnit_${leveys}.png`), fullPage: true });

    // ylävalikko: näkymälinkit, kapealla vieritettävä nauha, jossa nykyinen näkymä näkyy kokonaan
    const nauha = await s.evaluate(() => { const n = document.getElementById('nakymat'), a = n.querySelector('[aria-current]'), rn = n.getBoundingClientRect(), ra = a ? a.getBoundingClientRect() : null;
      return { linkit: [...n.querySelectorAll('a')].map(a => a.dataset.nakyma).join(), nyt: a && a.dataset.nakyma, nakyy: getComputedStyle(n).display !== 'none',
        kokonaan: !ra || (ra.left >= rn.left - 1 && ra.right <= rn.right + 1), korkeus: n.getBoundingClientRect().height }; });
    tarkista(nauha.linkit === 'esittely,vertailu,toimittajahaku,investoinnit,opas' && nauha.nyt === 'investoinnit', 'ylävalikossa on Investoinnit ja se on merkitty nykyiseksi', JSON.stringify(nauha));
    if (leveys < 1000) tarkista(nauha.nakyy && nauha.kokonaan && nauha.korkeus < 60, 'kapealla näytöllä näkymälinkit ovat yhdellä rivillä ja nykyinen näkymä näkyy', JSON.stringify(nauha));
    else tarkista(await s.evaluate(() => (document.querySelector('#sivupuu [aria-current]') || { dataset: {} }).dataset.nakyma === 'investoinnit'), 'sivupuussa Investoinnit on merkitty nykyiseksi');

    // 1. tunnusluvut ja 4. kertymä täsmäävät DATA:an
    const l = await s.evaluate(() => {
      const tulos = [];
      for (const k of K) { const tl = k.talous; if (!tl) continue; const i = tl.vuodet.length - 1, as = tl.investointimenot[i] / tl.asukkaat[i];
        const kortti = document.querySelector(`#iKortit [data-kunta-inv="${k.avain}"]`);
        const kert = a => tl.vuodet.reduce((x, v, j) => v >= a ? { e: x.e + tl.investointimenot[j], as: x.as + tl.investointimenot[j] / tl.asukkaat[j] } : x, { e: 0, as: 0 });
        const rivi = document.querySelector(`#iKert tr[data-kunta-inv="${k.avain}"]`), solu = (a, m) => rivi.querySelector(`td[data-alku="${a}"][data-${m}]`);
        const tulo = tl.vuosikate[i] / (tl.investointimenot[i] - tl.rahoitusosuudet[i]) * 100;
        tulos.push({ kunta: k.koti, asOdotus: Math.round(as), asSivu: kortti.querySelector('dd[data-i="as"]').textContent, tuloOdotus: Math.round(tulo), tuloSivu: [...kortti.querySelectorAll('dd')][2].textContent,
          kertOk: [tl.vuodet[0], 2020].every(a => Math.abs(+solu(a, 'as').dataset.as - kert(a).as) < 0.01 && Math.abs(+solu(a, 'e').dataset.e - kert(a).e) < 1),
          kertTeksti: solu(2020, 'as').textContent, kertOdotus: Math.round(kert(2020).as) });
      }
      return tulos; });
    tarkista(l.length === 3 && l.every(x => luku(x.asSivu) === x.asOdotus && luku(x.tuloSivu) === x.tuloOdotus), 'kortin €/asukas ja tulorahoitus täsmäävät DATA:an', JSON.stringify(l));
    tarkista(l.every(x => x.kertOk && luku(x.kertTeksti) === x.kertOdotus), 'kertymä 2015– ja 2020– (€ ja €/asukas) täsmää DATA:an', JSON.stringify(l));
    const kaavio = await s.evaluate(() => { const svg = document.querySelector('#iKaavio svg'), k = K[1], tl = k.talous, i = tl.vuodet.indexOf(2024);
      const odotus = Math.round(tl.investointimenot[i] / tl.asukkaat[i]).toLocaleString('fi-FI') + ' €';
      return { img: svg.getAttribute('role') === 'img' && svg.getAttribute('aria-label').length > 40, viivat: svg.querySelectorAll('path[data-s]').length, merkit: svg.querySelectorAll('line.merkki').length,
        osuu: [...svg.querySelectorAll('title')].some(t => t.textContent === `Lieto 2024: ${odotus}`), odotus, akseli: [...svg.querySelectorAll('text')].some(t => t.textContent === '2015') }; });
    tarkista(kaavio.img && kaavio.viivat === 3 && kaavio.merkit === 2 && kaavio.osuu && kaavio.akseli, 'vuosikaaviossa kolme viivaa 2015–, €/asukas oletuksena, lähteen vaihdos ja sote-siirto merkitty', JSON.stringify(kaavio));
    const muut = await s.evaluate(() => {
      const luokat = K.map(k => { const y = k.talous.yhteenveto, c = 0; return y.vuodet.reduce((a, v, i) => a + y.luokat[c][i] / k.talous.asukkaat[k.talous.vuodet.indexOf(v)], 0); });
      const sivulla = K.map(k => +document.querySelectorAll(`#iLuokat td[data-l="talo"]`)[K.indexOf(k)].dataset.as);
      const hank = K.reduce((a, k) => a + k.talous.yhteenveto.suurimmat.length, 0);
      const kat = K.map(k => { const td = document.querySelector(`#iKat tbody tr:last-child td[data-k="${k.avain}"]`), v = Y[Y.length - 1], o = k.talous.ostot[v], m = k.talous.investointimenot[k.talous.vuodet.indexOf(v)]; return o ? Math.abs(+td.dataset.v - o / m * 100) < 1e-6 : td.textContent === '–'; });
      const kaarina = K.find(k => k.avain === 'kaarina'), tyhja = [...document.querySelectorAll('#iKat tbody tr')].find(r => r.querySelector('th').textContent === '2024').querySelector('td[data-k="kaarina"]').textContent;
      return { luokat: luokat.every((v, j) => Math.abs(v - sivulla[j]) < 0.01), hank, hankSivu: document.querySelectorAll('#iHank tbody tr').length, kat: kat.every(Boolean), tyhja: kaarina.talous.ostot['2024'] === null ? tyhja === '–' : true,
        rahat: document.querySelectorAll('#iRahTaulu tbody tr').length, th: document.querySelectorAll('#p-investoinnit table th[scope]').length === document.querySelectorAll('#p-investoinnit table th').length }; });
    tarkista(muut.luokat, 'luokkien €/asukas (talonrakennus) täsmää DATA:an', JSON.stringify(muut));
    tarkista(muut.hank === muut.hankSivu && muut.kat && muut.tyhja && muut.rahat === 3 && muut.th, 'kaikkien kuntien hankkeet yhdessä listassa, kattavuus täsmää ja puuttuva vuosi on viiva, taulukoissa th/scope', JSON.stringify(muut));

    // 2. mittari ja sarja, 3. rahoitus ja vuosi: osoitteessa vain tässä näkymässä
    await s.click('#iMittari [data-im="e"]'); await s.waitForTimeout(200);
    tarkista(await s.evaluate(() => location.hash.includes('mittari=euroa') && document.activeElement.dataset.im === 'e' && [...document.querySelectorAll('#iKaavio title')].some(t => / M€$/.test(t.textContent))), 'mittari euroa: kaavio euroina, valinta osoitteessa ja kohdistus säilyy');
    await s.click('#iSarja [data-is="netto"]'); await s.click('#iRah [data-ir="poistot"]'); await s.selectOption('#iVuosi', '2019'); await s.waitForTimeout(200);
    const r = await s.evaluate(() => { const k = K[0].talous, i = k.vuodet.indexOf(2019); return { hash: location.hash, otsikko: document.getElementById('iRahTH').textContent, viite: document.querySelectorAll('#iRahKaavio line.viite').length,
      solu: [...document.querySelectorAll('#iRahTaulu tbody tr')][0].querySelectorAll('td')[4].textContent, odotus: Math.round(k.investointimenot[i] / k.poistot[i] * 100) }; });
    tarkista(/sarja=netto/.test(r.hash) && /rahoitus=poistot/.test(r.hash) && /vuosi=2019/.test(r.hash) && r.otsikko.includes('2019') && r.viite === 1 && luku(r.solu) === r.odotus, 'nettoinvestoinnit, investoinnit/poistot ja vuosivalinta toimivat ja tallentuvat osoitteeseen', JSON.stringify(r));

    // 6. hankkeiden suodattimet
    await s.selectOption('#iKunta', 'lieto'); await s.selectOption('#iLuokka', 'infra'); await s.waitForTimeout(200);
    const h = await s.evaluate(() => { const rivit = [...document.querySelectorAll('#iHank tbody tr')]; const odotus = K[1].talous.yhteenveto.suurimmat.filter(x => x[1] === 1).length;
      return { n: rivit.length, odotus, oikein: rivit.every(r => r.dataset.kuntaInv === 'lieto' && r.dataset.l === 'infra'), hash: location.hash, linkki: rivit[0] && rivit[0].querySelector('a').getAttribute('href'), lajit: rivit.every((r, i) => !i || +rivit[i - 1].querySelector('[data-e]').dataset.e >= +r.querySelector('[data-e]').dataset.e) }; });
    tarkista(h.n === h.odotus && h.n > 0 && h.oikein && h.lajit && /kunta=lieto/.test(h.hash) && /luokka=infra/.test(h.hash), 'hankkeiden kunta- ja luokkasuodatin rajaavat listan ja tallentuvat osoitteeseen', JSON.stringify(h));
    tarkista(h.linkki === 'lieto/index.html#nakyma=investoinnit', 'hankkeen kuntalinkki vie kunnan sivun Investoinnit-näkymään', h.linkki);
    await s.selectOption('#iKunta', 'paimio'); await s.selectOption('#iLuokka', 'vesi'); await s.waitForTimeout(200);
    tarkista(await s.evaluate(() => !!document.getElementById('iHankTyhj')), 'suodatin ilman osumia näyttää tyhjän tilan'); await axe(s, 'hankkeet, tyhjä tila');
    await s.click('#iHankTyhj'); await s.waitForTimeout(200);
    tarkista(await s.evaluate(() => S.ik === null && S.il === null && !/kunta=|luokka=/.test(location.hash) && document.activeElement.id === 'iKunta'), 'tyhjän tilan painike tyhjentää suodattimet');
    const url = await s.evaluate(() => location.hash);
    await s.reload(); await s.waitForTimeout(700);
    tarkista(await s.evaluate(() => S.view === 'investoinnit' && S.im === 'e' && S.is === 'netto' && S.ir === 'poistot' && S.iv === 2019 && document.getElementById('iVuosi').value === '2019'), 'valinnat palautuvat osoitteesta', url);
    await s.evaluate(() => document.querySelector('#nakymat [data-nakyma="vertailu"], #sivupuu [data-nakyma="vertailu"]') && vaihda('vertailu')); await s.waitForTimeout(200);
    tarkista(await s.evaluate(() => !/mittari=|sarja=|rahoitus=|kunta=|luokka=/.test(location.hash) && location.hash.includes('nakyma=vertailu')), 'investointien valinnat eivät jää muiden näkymien osoitteeseen', await s.evaluate(() => location.hash));
    await s.goBack(); await s.waitForTimeout(300);
    tarkista(await s.evaluate(() => S.view === 'investoinnit' && S.ir === 'poistot'), 'selaimen Takaisin palaa investointeihin valintoineen');

    // 7. toimittajat: yhdistetty Y-tunnuksella ja linkki toimittajanäkymään
    await avaa(s, '#nakyma=investoinnit');
    const t = await s.evaluate(() => { const m = new Map(); for (const k of K) for (const r of k.talous.ostot_toimittajat) { const a = r[1] || 'n:' + r[0]; const x = m.get(a) || { e: 0, n: 0 }; x.e += r[2]; x.n++; m.set(a, x); }
      const eka = [...m.entries()].sort((a, b) => b[1].e - a[1].e)[0], rivi = document.querySelector('#iToim tbody tr'), solut = rivi.querySelectorAll('td');
      return { yt: eka[0], rivi: rivi.dataset.yt, e: Math.round(eka[1].e), sivu: +solut[solut.length - 1].textContent.replace(/\D/g, ''), n: eka[1].n, ostajia: +solut[1].textContent, href: rivi.querySelector('a') && rivi.querySelector('a').getAttribute('href'), useampi: [...document.querySelectorAll('#iToim tbody tr')].some(r => +r.querySelectorAll('td')[1].textContent > 1) }; });
    tarkista(t.rivi === t.yt && t.sivu === t.e && t.ostajia === t.n && t.useampi, 'investointien toimittajat yhdistetään Y-tunnuksella ja ostajakunnat lasketaan', JSON.stringify(t));
    tarkista(t.href === '#nakyma=toimittajahaku&yt=' + t.yt, 'toimittajan linkki vie Toimittajat-näkymään', t.href);
    await s.click('#iToim tbody tr a'); await s.waitForTimeout(400);
    tarkista(await s.evaluate(yt => S.view === 'toimittajahaku' && S.yt === yt && location.hash === '#nakyma=toimittajahaku&yt=' + yt && document.activeElement.tagName === 'H1', t.yt), 'toimittajan linkki avaa toimittajan Toimittajat-näkymässä');

    // kuntakorttien linkit ja kielen säilyminen linkeissä
    await avaa(s, '#nakyma=investoinnit&kieli=sv');
    const kl = await s.evaluate(() => [...document.querySelectorAll('#iKortit a')].map(a => a.getAttribute('href')).join());
    tarkista(kl === 'paimio/index.html#nakyma=investoinnit&kieli=sv,lieto/index.html#nakyma=investoinnit&kieli=sv,kaarina/index.html#nakyma=investoinnit&kieli=sv', 'kuntakorttien linkit vievät kuntien Investoinnit-näkymään kieli mukana', kl);
    await s.evaluate(() => document.querySelector('#kielet [data-kieli="fi"]').click());

    // valikko, esittely ja ohje
    await avaa(s, ''); await s.click('#menuBtn'); await s.waitForTimeout(200);
    const v = await s.evaluate(() => ({ nakymat: [...document.querySelectorAll('#valikko a[data-nakyma]')].map(a => a.dataset.nakyma).join(), kuvake: !!document.querySelector('#valikko a[data-nakyma="investoinnit"] svg.kuvake') }));
    tarkista(v.nakymat === 'esittely,vertailu,toimittajahaku,investoinnit,opas,tietosuoja' && v.kuvake, 'valikon Näkymät-ryhmässä on Investoinnit kuvakkeineen', JSON.stringify(v));
    await s.click('#valikko a[data-nakyma="investoinnit"]'); await s.waitForTimeout(300);
    tarkista(await s.evaluate(() => S.view === 'investoinnit' && document.activeElement.tagName === 'H1' && document.getElementById('valikko').hidden), 'valikon linkki avaa investoinnit ja siirtää kohdistuksen otsikkoon');
    await avaa(s, ''); await s.click('#p-esittely a[data-nakyma="investoinnit"]'); await s.waitForTimeout(300);
    tarkista(await s.evaluate(() => S.view === 'investoinnit' && location.hash === '#nakyma=investoinnit'), 'esittelyn painike avaa investoinnit');
    await avaa(s, '#nakyma=opas');
    tarkista(await s.evaluate(() => !!document.querySelector('#p-opas [data-t="oInvH"]') && !!document.querySelector('#p-opas a[data-nakyma="investoinnit"]')), 'ohjeessa on kappale investoinneista');
    await avaa(s, '#nakyma=investoinnit&mittari=euroa&kunta=kaarina');   // vanhojen linkkien ohjaus ei saa viedä Paimion sivulle
    tarkista(await s.evaluate(() => location.pathname.endsWith('/index.html') && !location.pathname.includes('/paimio/') && S.view === 'investoinnit' && S.ik === 'kaarina'), 'investointilinkki jää etusivulle eikä ohjaudu Paimion sivulle');
    tarkista(s.virheet.length === 0, 'ei JavaScript-virheitä', s.virheet.join(' | '));
    tarkista(s.pyynnot.length === 0, 'ei ulkoisia pyyntöjä', s.pyynnot.join(' '));
    await s.close();
  }

  // Näkymä ei kaadu, jos jonkin kunnan talousluvut puuttuvat: muokattu kopio sivusta väliaikaiskansioon
  console.log('\nPuuttuvat talousluvut');
  const html = fs.readFileSync(path.resolve(__dirname, '..', 'index.html'), 'utf8'), m = html.match(/const DATA=(\{.*?\});\n/s);
  const kopio = muokkaa => { const d = JSON.parse(m[1]); muokkaa(d); const kansio = fs.mkdtempSync(path.join(require('os').tmpdir(), 'inv-')), f = path.join(kansio, 'index.html');
    fs.writeFileSync(f, html.replace(m[0], () => 'const DATA=' + JSON.stringify(d).replace(/<\//g, '<\\/') + ';\n')); return 'file://' + f; };
  const s = await uusi(1280);
  await s.goto(kopio(d => { delete d.kunnat[1].talous; d.kunnat[2].talous.yhteenveto = null; delete d.kunnat[2].talous.lajit; delete d.kunnat[2].talous.ostot; }) + '#nakyma=investoinnit'); await s.waitForTimeout(700);
  const p = await s.evaluate(() => ({ kortit: document.querySelectorAll('#iKortit .kpi').length, viivat: document.querySelectorAll('#iKaavio path[data-s]').length, hank: document.querySelectorAll('#iHank tbody tr').length }));
  tarkista(s.virheet.length === 0 && p.kortit === 2 && p.viivat === 2 && p.hank > 0, 'kun kunnan talous tai osa siitä puuttuu, näkymä näyttää muut tiedot ilman virheitä', JSON.stringify(p) + ' ' + s.virheet.join(' | '));
  await axe(s, 'osa talousluvuista puuttuu');
  await s.close();
  const s2 = await uusi(1280);
  await s2.goto(kopio(d => d.kunnat.forEach(k => delete k.talous)) + '#nakyma=investoinnit'); await s2.waitForTimeout(700);
  tarkista(s2.virheet.length === 0 && await s2.evaluate(() => !document.getElementById('iTyhja').hidden), 'ilman talouslukuja näkymä kertoo sen', s2.virheet.join(' | '));
  await axe(s2, 'ei talouslukuja');
  await s2.close();

  await selain.close();
  console.log(virheet ? `\n${virheet} virhettä` : '\nKaikki kunnossa');
  process.exit(virheet ? 1 : 0);
})();
