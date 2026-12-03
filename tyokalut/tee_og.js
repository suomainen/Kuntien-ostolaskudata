// Tekee some-jakokuvat og-kuva.jpg (1200 × 630) jokaisen kunnan kansioon ja vertailusivulle.
// Ajo sivujen koonnin jälkeen: node tyokalut/tee_og.js
// Kuva on oma, MIT-lisenssillä kuten muukin koodi. Fontti luetaan tiedostosta rubik-latin.woff2.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const fontti = fs.readFileSync(path.join(__dirname, 'rubik-latin.woff2')).toString('base64');
const kunnat = JSON.parse(fs.readFileSync(path.join(__dirname, 'kunnat.json'), 'utf8'));
// Pylväät (ostot vuosittain, vain kuvitusta) luetaan valmiista vertailusivusta.
const vertailu = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'vertailu', 'index.html'), 'utf8').match(/const DATA=(\{.*?\});\n/)[1].replace(/<\\\//g, '</'));
const vuodet = `${vertailu.years[0]}–${vertailu.years[vertailu.years.length - 1]}`;
const kuvat = Object.entries(kunnat).map(([avain, k]) => ({ polku: k.polku, otsikko: `${k.fi.kaupungin} ostolaskut`, teksti: 'Mitä kaupunki ostaa, keneltä ja kuinka paljon.',
  pylvaat: [vertailu.kunnat.find(v => v.avain === avain).vuodet.map(v => v.eur)] }));
kuvat.push({ polku: 'vertailu/', otsikko: 'Kuntien ostolaskut rinnakkain', teksti: `${Object.values(kunnat).map(k => k.koti).join(', ').replace(/, ([^,]*)$/, ' ja $1')}: ostot, tiliryhmät ja yhteiset toimittajat.`,
  pylvaat: [vertailu.kunnat.map(v => v.vuodet[v.vuodet.length - 1].eur)] });   // uusin vuosi kunnittain
const sivu = ({ polku, otsikko, teksti, pylvaat }) => { const suurin = Math.max(...pylvaat.flat()); return `<!doctype html><meta charset="utf-8"><style>
@font-face{font-family:Rubik;src:url(data:font/woff2;base64,${fontti}) format('woff2');font-weight:300 900}
*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;font-family:Rubik,sans-serif;color:#fff;background:linear-gradient(135deg,#1a73c4 0%,#0f5ba1 35%,#072b4c 100%);position:relative;overflow:hidden}
.t{position:absolute;left:72px;top:70px;width:700px}
.k{font-size:26px;font-weight:500;color:#ffd166;letter-spacing:.02em}
h1{font-size:76px;line-height:1.05;margin:18px 0 26px;font-weight:600}
p{font-size:30px;line-height:1.4;margin:0;color:#e4ebf5}
.a{position:absolute;left:72px;bottom:56px;font-size:24px;color:#e4ebf5}
.a b{color:#fff;font-weight:500}
.p{position:absolute;right:72px;bottom:120px;height:300px;display:flex;align-items:flex-end;gap:18px}
.p i{display:block;width:46px;border-radius:8px 8px 0 0;background:rgba(255,255,255,.28)}
.p i:last-child{background:#ffd166}
.p u{width:10px}
.e{position:absolute;right:86px;top:56px;width:150px;height:150px}
</style><div class="t"><div class="k">Avoin data · ${vuodet}</div><h1>${otsikko}</h1><p>${teksti}</p></div>
<div class="a"><b>suomainen.github.io/paimion-ostolaskudata${polku ? '/' + polku.replace(/\/$/, '') : ''}</b> · epävirallinen katselusivu</div>
<div class="p">${pylvaat.map((sarja, j) => sarja.map(v => `<i class="s${j}" style="height:${v / suurin * 100}%"></i>`).join('')).join('<u></u>')}</div>
<svg class="e" viewBox="0 0 64 64"><defs><linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe9a8"/><stop offset="1" stop-color="#ffc233"/></linearGradient></defs><g fill="none" stroke-linecap="round" stroke-width="7"><g stroke="#7a4d00"><path d="M47 22a16 16 0 1 0 0 26M14 33h22M14 41h22"/></g><g stroke="#b37400"><path d="M45.5 20.5a16 16 0 1 0 0 26M12.5 31.5h22M12.5 39.5h22"/></g><g stroke="url(#b)"><path d="M44 19a16 16 0 1 0 0 26M11 30h22M11 38h22"/></g></g></svg>`; };
(async () => {
  const selain = await chromium.launch();
  const ikkuna = await selain.newPage({ viewport: { width: 1200, height: 630 } });
  for (const kuva of kuvat) {
    await ikkuna.setContent(sivu(kuva)); await ikkuna.waitForTimeout(300);
    await ikkuna.screenshot({ path: path.join(__dirname, '..', kuva.polku, 'og-kuva.jpg'), type: 'jpeg', quality: 90 });
  }
  await selain.close();
})();
