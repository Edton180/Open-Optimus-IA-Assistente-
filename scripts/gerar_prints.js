// Refaz os prints de docs/imagens/telas com o painel rodando no modo demonstração.
//
//   OPTIMUS_HOME=/tmp/prints python -m optimus --demo gui --porta 8799 --sem-navegador
//   node scripts/gerar_prints.js [http://127.0.0.1:8799]
//
// Precisa do Playwright (npm install). Salva JPEG 1440x900 (celular: 540x1098 e 390x844).
const path = require("path");
const fs = require("fs");
const { chromium } = require("playwright");

const BASE = process.argv[2] || "http://127.0.0.1:8799";
const PASTA = path.join(__dirname, "..", "docs", "imagens", "telas");
const espera = (ms) => new Promise((r) => setTimeout(r, ms));

async function salvar(pagina, nome) {
  await pagina.screenshot({ path: path.join(PASTA, nome), type: "jpeg", quality: 88 });
  console.log("ok", nome);
}

async function tela(pagina, id) {
  await pagina.click(`[data-tela="${id}"]`);
  await espera(1200);
}

async function perguntar(pagina, texto, ms = 2500) {
  await pagina.fill("#entrada", texto);
  await pagina.keyboard.press("Enter");
  await espera(ms);
}

(async () => {
  fs.mkdirSync(PASTA, { recursive: true });
  const nav = await chromium.launch();
  const pc = await nav.newPage({ viewport: { width: 1440, height: 900 } });
  await pc.goto(BASE, { waitUntil: "networkidle" });
  await espera(2500);
  await salvar(pc, "01-inicio.jpg");
  await tela(pc, "hud");
  await espera(1500);
  await salvar(pc, "00-nucleo-hud.jpg");

  await tela(pc, "chat");
  await perguntar(pc, "Olá, que horas são?");
  await perguntar(pc, "Como está o meu PC agora?", 3500);
  await perguntar(pc, "gere uma senha forte");
  await salvar(pc, "02-conversa.jpg");

  // Ação crítica: o arquivo é criado só para o print e nunca é apagado (Negar no fim).
  const alvo = path.join(require("os").tmpdir(), "optimus-teste-apagar.txt");
  fs.writeFileSync(alvo, "teste");
  await pc.click("text=+ Nova conversa").catch(() => {});
  await perguntar(pc, `apague o arquivo ${alvo}`, 3000);
  await salvar(pc, "03-confirmacao.jpg");
  await tela(pc, "hud");
  await salvar(pc, "19-confirmacao-hud.jpg");
  await tela(pc, "chat");
  await pc.click("text=✖ Negar").catch(() => {});
  await espera(800);

  const telas = [["personas", "05-personas.jpg"], ["prompts", "06-prompts.jpg"],
    ["memoria", "07-memoria.jpg"], ["casa", "08-casa.jpg"], ["acoes", "09-acoes.jpg"],
    ["biblioteca", "21-biblioteca.jpg"], ["estudio", "22-estudio.jpg"], ["pdf", "23-pdf.jpg"],
    ["modulos", "24-modulos.jpg"], ["laboratorio", "25-laboratorio.jpg"], ["zim", "26-zim.jpg"]];
  for (const [id, nome] of telas) {
    await tela(pc, id);
    await salvar(pc, nome);
  }
  await tela(pc, "casa");
  await pc.evaluate(() => document.querySelector("#cameras")?.scrollIntoView());
  await espera(600);
  await salvar(pc, "20-cameras.jpg");

  await tela(pc, "config");
  const abas = [["motor", "10-motor.jpg"], ["voz", "11-vozes.jpg"], ["rede", "12-rede.jpg"],
    ["ferramentas", "13-ferramentas.jpg"], ["recursos", "14-desempenho.jpg"],
    ["geral", "15-geral.jpg"]];
  for (const [aba, nome] of abas) {
    await pc.click(`button[data-aba="${aba}"]`);
    await espera(900);
    await salvar(pc, nome);
  }

  const cel = await nav.newPage({ viewport: { width: 540, height: 1098 }, isMobile: true,
    hasTouch: true, deviceScaleFactor: 1 });
  await cel.goto(BASE, { waitUntil: "networkidle" });
  await espera(2000);
  await cel.click("#abrir-lateral");
  await espera(800);
  await salvar(cel, "16-celular-menu.jpg");
  await cel.click('[data-tela="chat"]');
  await espera(800);
  await perguntar(cel, "Optimus, cara ou coroa?");
  await perguntar(cel, "quanto é 15*3");
  await salvar(cel, "17-celular-conversa.jpg");

  const vivo = await nav.newPage({ viewport: { width: 390, height: 844 }, isMobile: true,
    hasTouch: true });
  await vivo.goto(BASE, { waitUntil: "networkidle" });
  await espera(1500);
  await vivo.click('[data-tela="hud"]').catch(() => {});
  await espera(1500);
  await salvar(vivo, "18-celular-ao-vivo.jpg");
  await nav.close();
})();
