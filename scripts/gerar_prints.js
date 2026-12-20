// Refaz os prints de docs/imagens/telas com o painel rodando no modo demonstração.
//
//   OPTIMUS_HOME=/tmp/prints python scripts/semear_demo.py   (tarefas e lembretes de exemplo)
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
  await tela(pc, "memoria");
  await pc.evaluate(() => document.querySelector("#mapa-memoria")?.scrollIntoView({ block: "center" }));
  await espera(1500);
  await salvar(pc, "31-mapa-memoria.jpg");
  await tela(pc, "guardaroupa");
  await espera(800);
  await pc.click('#gr-personagens button[data-personagem="valeria"]').catch(() => {});
  await espera(900);
  await salvar(pc, "30-guarda-roupa.jpg");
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

  // Assistente no topo: ilha aberta + widgets sobre um "papel de parede", como no PC.
  const mesa = await nav.newPage({ viewport: { width: 1440, height: 900 } });
  await mesa.setContent(`<body style="margin:0;height:100vh;overflow:hidden;color-scheme:dark;background:
    radial-gradient(900px 600px at 20% 20%,#3b2a6b,transparent 60%),
    radial-gradient(900px 700px at 90% 90%,#0f4d6b,transparent 60%),#0b1020">
    <iframe id="ilha" src="${BASE}/entalho.html" style="position:absolute;left:460px;top:0;width:520px;height:440px;border:0;background:transparent" allowtransparency></iframe>
    <iframe src="${BASE}/widget.html?tipo=relogio" style="position:absolute;right:40px;top:110px;width:280px;height:120px;border:0"></iframe>
    <iframe src="${BASE}/widget.html?tipo=tarefas" style="position:absolute;right:40px;top:250px;width:280px;height:160px;border:0"></iframe>
    <iframe src="${BASE}/widget.html?tipo=pc" style="position:absolute;right:40px;top:430px;width:280px;height:120px;border:0"></iframe>
    <iframe src="${BASE}/widget.html?tipo=notas" style="position:absolute;left:40px;bottom:40px;width:300px;height:120px;border:0"></iframe>
  </body>`);
  await espera(2500);
  const ilha = mesa.frames().find((f) => f.url().includes("entalho"));
  await ilha.hover("#ilha");
  await espera(900);
  await salvar(mesa, "27-assistente-no-topo.jpg");

  const imersivo = await nav.newPage({ viewport: { width: 1440, height: 900 } });
  await imersivo.goto(`${BASE}/imersivo.html`, { waitUntil: "networkidle" });
  await espera(2000);
  await salvar(imersivo, "28-imersivo.jpg");

  // Personagens prontos e conjuntos completos (desenho próprio, avatar.js).
  const galeria = await nav.newPage({ viewport: { width: 1440, height: 600 } });
  await galeria.goto(`${BASE}/widget.html?tipo=relogio`, { waitUntil: "networkidle" });
  const desenharGaleria = (modo) => galeria.evaluate(async ([base, modo]) => {
    if (!window.OptimusAvatar) await new Promise((ok) => { const s = document.createElement("script"); s.src = base + "/avatar.js"; s.onload = ok; document.head.appendChild(s); });
    const A = window.OptimusAvatar;
    const lado = modo === "personagens" ? 80 : 70;
    const cel = (svg, nome) => `<figure style="margin:0;text-align:center;min-width:0"><div style="width:${lado}px;height:${lado * 1.32}px;margin:auto">${svg}</div><figcaption style="font-size:11px;opacity:.75;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${nome}</figcaption></figure>`;
    const n = (o) => Object.keys(o).length - 1;
    const [titulo, texto, itens] = modo === "personagens"
      ? ["Personagens do Optimus", `${n(A.PERSONAGENS) + 1} personagens prontos, masculinos e femininos: animais, robôs, magos, anime, dragões, elfos, fadas, sereias, centauros, ciclopes, anões, cavaleiros e Papai Noel. Todos falam com a boca no ritmo da voz e aceitam qualquer roupa.`,
        Object.entries(A.PERSONAGENS).map(([k, v]) => cel(A.svg({ personagem: k }, "feliz"), v.nome))]
      : ["Conjuntos completos", `${n(A.VISUAIS) + 1} conjuntos (dia a dia, modernos, medievais, futuristas e místicos) com roupa, calça ou saia, sapato e acessórios. Peça por peça: ${n(A.ROUPAS)} roupas, ${n(A.CALCAS)} calças e saias, ${n(A.CALCADOS)} calçados, ${n(A.CHAPEUS)} chapéus e capacetes, ${n(A.CABELOS)} cabelos, ${n(A.BARBAS)} barbas, ${n(A.MASCARAS)} máscaras, ${n(A.LUVAS)} luvas e ${n(A.MAOS)} itens na mão (espadas, cajados, arcos...).`,
        Object.entries(A.VISUAIS).slice(1).map(([k, v], i) => cel(A.svg({ especie: ["humano", "gato", "humano", "robo", "humano", "cachorro"][i % 6],
          genero: i % 2 ? "feminino" : "masculino", cor_cabelo: ["#3b2412", "#c0642a", "#2a2a35", "#ff8fb8"][i % 4], visual: k }, "feliz"), v.nome))];
    document.body.innerHTML = `<div style="box-sizing:border-box;height:100vh;padding:28px 40px;color:#eef1f7;font-family:Inter,system-ui,sans-serif;background:
      radial-gradient(900px 500px at 10% 0%,rgba(139,108,255,.18),transparent 60%),radial-gradient(800px 500px at 100% 100%,rgba(255,179,107,.12),transparent 60%),#05080f">
      <h2 style="margin:0 0 4px">${titulo}</h2><p style="margin:0 0 14px;opacity:.65">${texto}</p>
      <div style="display:grid;grid-template-columns:repeat(${modo === "personagens" ? 16 : 16},minmax(0,1fr));gap:10px 4px">${itens.join("")}</div></div>`;
  }, [BASE, modo]);
  await desenharGaleria("personagens");
  await espera(600);
  await salvar(galeria, "29-personagem.jpg");
  await desenharGaleria("conjuntos");
  await espera(600);
  await salvar(galeria, "34-conjuntos.jpg");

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

  // Personagem interativo (carinho na cabeça) e o personagem virando a logo. Fica por último
  // porque troca a logo; no fim volta a original.
  const brinca = await nav.newPage({ viewport: { width: 1440, height: 900 } });
  await brinca.goto(BASE, { waitUntil: "networkidle" });
  await tela(brinca, "guardaroupa");
  await brinca.click('#gr-visuais button[data-visual="mago"]');
  await espera(600);
  const caixa = await (await brinca.$("#gr-avatar")).boundingBox();
  for (let i = 0; i < 8; i++) {
    await brinca.mouse.move(caixa.x + caixa.width * (i % 2 ? 0.35 : 0.65), caixa.y + caixa.height * 0.25, { steps: 3 });
    await espera(60);
  }
  await espera(450);
  await salvar(brinca, "32-personagem-interativo.jpg");
  await brinca.click("#gr-logo");
  await brinca.waitForFunction(() => /Pronto/.test(document.querySelector("#gr-status").textContent));
  await brinca.goto(BASE, { waitUntil: "networkidle" });
  await tela(brinca, "chat");
  await brinca.click("text=Nova conversa").catch(() => {});
  await espera(900);
  await salvar(brinca, "33-personagem-logo.jpg");
  await brinca.evaluate(() => fetch("/api/logo", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ original: true }) }));
  await nav.close();
})();
