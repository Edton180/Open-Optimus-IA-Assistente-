// Gera a proposta comercial em PDF a partir do README (funções) e dos prints de docs.
//
//   node scripts/gerar_proposta.js            -> docs/proposta/proposta-comercial.pdf
//
// Rode depois de `node scripts/gerar_prints.js` para a proposta sair com as telas atuais.
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const RAIZ = path.join(__dirname, "..");
const SAIDA = path.join(RAIZ, "docs", "proposta");
const hoje = new Date();
const data = hoje.toLocaleDateString("pt-BR", { day: "numeric", month: "long", year: "numeric" });
const validade = new Date(hoje.getTime() + 15 * 864e5)
  .toLocaleDateString("pt-BR", { day: "numeric", month: "long", year: "numeric" });

const inline = (t) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;")
  .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`(.+?)`/g, "<code>$1</code>")
  .replace(/\[(.+?)\]\((.+?)\)/g, "$1");
const imagem = (arq) => "data:image/" + (arq.endsWith(".png") ? "png" : "jpeg") + ";base64," +
  fs.readFileSync(arq).toString("base64");

// Tabela "Funções" do README: a proposta mostra sempre o que o sistema faz hoje.
const readme = fs.readFileSync(path.join(RAIZ, "README.md"), "utf8");
const bloco = readme.split("## Funções")[1].split("\n## ")[0];
const linhas = bloco.split("\n").filter((l) => l.startsWith("| ") && !l.startsWith("| Grupo"))
  .map((l) => l.split("|").slice(1, -1).map((c) => c.trim()));

const telas = [
  ["00-nucleo-hud.jpg", "Núcleo do Optimus"], ["01-inicio.jpg", "Início com o cartão Hoje"],
  ["27-assistente-no-topo.jpg", "Ilha no topo da tela e widgets"], ["28-imersivo.jpg", "Modo imersivo"],
  ["29-personagem.jpg", "Personagens prontos"], ["34-conjuntos.jpg", "Conjuntos completos"],
  ["30-guarda-roupa.jpg", "Guarda-roupa do personagem"], ["32-personagem-interativo.jpg", "Personagem interativo"],
  ["33-personagem-logo.jpg", "O personagem como logo"], ["31-mapa-memoria.jpg", "Mapa da memória"],
  ["02-conversa.jpg", "Conversa com comandos instantâneos"], ["03-confirmacao.jpg", "Confirmação de ação crítica"],
  ["19-confirmacao-hud.jpg", "Confirmação no núcleo"], ["05-personas.jpg", "Personas"],
  ["06-prompts.jpg", "Biblioteca de prompts"], ["07-memoria.jpg", "Memória e lembretes"],
  ["21-biblioteca.jpg", "Biblioteca de documentos"], ["22-estudio.jpg", "Estúdio de voz"],
  ["23-pdf.jpg", "Documentos e PDF"], ["08-casa.jpg", "Casa inteligente"],
  ["20-cameras.jpg", "Câmeras"], ["24-modulos.jpg", "Central de módulos"],
  ["25-laboratorio.jpg", "Laboratório de dados"], ["26-zim.jpg", "Conhecimento offline (ZIM)"],
  ["09-acoes.jpg", "Ações e segurança"], ["10-motor.jpg", "Motor de IA"],
  ["11-vozes.jpg", "Vozes"], ["12-rede.jpg", "Outras IAs e PCs"],
  ["13-ferramentas.jpg", "Ferramentas"], ["14-desempenho.jpg", "Desempenho"],
  ["15-geral.jpg", "Geral"],
];
const celular = [["16-celular-menu.jpg", "Menu no celular"], ["17-celular-conversa.jpg", "Conversa no celular"],
  ["18-celular-ao-vivo.jpg", "Núcleo no celular"]];
const pastaTelas = path.join(RAIZ, "docs", "imagens", "telas");
const fig = ([arq, nome], i) => `<figure><img src="${imagem(path.join(pastaTelas, arq))}">
  <figcaption>${i}. ${nome}</figcaption></figure>`;
let paginasTelas = "";
for (let i = 1; i < telas.length; i += 2) {  // a 1ª tela vai na página do título
  paginasTelas += `<section class="pagina telas">${telas.slice(i, i + 2)
    .map((t, j) => fig(t, i + j + 1)).join("")}</section>`;
}
paginasTelas += `<section class="pagina telas celular">${celular
  .map((t, j) => fig(t, telas.length + j + 1)).join("")}</section>`;

const novidades = [
  ["Assistente no topo da tela", "Ilha discreta no topo do PC com hora, timers, tarefas, música e um campo para pedir. Widgets e modo imersivo."],
  ["Personagem que fala", "47 personagens (animais, dragões, elfos, fadas, sereias, robôs, anime), 53 conjuntos e espadas; falam, reagem ao toque e viram logo."],
  ["Produtividade", "Tarefas com prazo e subtarefas, Pomodoro, Google Agenda, Todoist e o bom dia completo."],
  ["Música e conexões", "Spotify, caixas e TVs da casa, WhatsApp, e-mails, automações, Smart Life e Claude Code ou Codex."],
  ["Cuidar do PC", "Otimização do Windows (com ponto de restauração) e do Mac, alertas, limpeza segura e instaladores prontos."],
];

const html = `<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Proposta Comercial - Open Optimus</title><style>
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "Inter", "Segoe UI", Arial, sans-serif; color: #e6edf5; background: #060b14; font-size: 11pt; }
.pagina { width: 210mm; min-height: 297mm; padding: 18mm 16mm 20mm; page-break-after: always; position: relative;
  background: radial-gradient(circle at 85% 0%, #0f2a44 0, #060b14 55%); }
.pagina::after { content: "Open Optimus · Proposta comercial"; position: absolute; bottom: 9mm; left: 16mm; color: #6b7c93; font-size: 8pt; }
h1 { font-size: 30pt; margin: 0 0 6mm; letter-spacing: .02em; }
h2 { font-size: 17pt; color: #5fd4ff; margin: 0 0 5mm; border-bottom: 1px solid #1c3550; padding-bottom: 2mm; }
p { line-height: 1.55; margin: 0 0 3.5mm; }
.capa { display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; }
.capa img { width: 62mm; margin-bottom: 10mm; filter: drop-shadow(0 0 18px #1aa3ff88); }
.capa .rotulo { letter-spacing: .5em; color: #5fd4ff; font-size: 11pt; margin-bottom: 6mm; }
.capa .sub { color: #a9b8cc; font-size: 13pt; max-width: 140mm; }
.capa .autor { margin-top: 22mm; color: #a9b8cc; font-size: 10pt; line-height: 1.7; }
.aviso { border: 1px solid #ffb35c66; background: #2a1a0a88; border-radius: 3mm; padding: 4mm 5mm; color: #ffd8a8; font-size: 9.5pt; }
table { width: 100%; border-collapse: collapse; font-size: 7.9pt; }
td { border-bottom: 1px solid #1c3550; padding: 1.2mm 2mm; vertical-align: top; line-height: 1.38; }
td:first-child { width: 30mm; color: #5fd4ff; font-weight: 600; }
code { font-family: Consolas, monospace; font-size: 8pt; color: #9fe8ff; }
.cards { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; }
.card { border: 1px solid #1c3550; border-radius: 3mm; padding: 4mm; background: #0b1626cc; }
.card b { color: #5fd4ff; display: block; margin-bottom: 1.5mm; }
.card span { font-size: 9.5pt; color: #c7d3e2; line-height: 1.5; }
.telas { display: flex; flex-direction: column; gap: 6mm; }
.telas figure, .pagina figure { margin: 0; }
.pagina figure img { width: 100%; border-radius: 2mm; border: 1px solid #1c3550; }
.telas img { width: 100%; border-radius: 2mm; border: 1px solid #1c3550; }
.telas.celular { flex-direction: row; align-items: flex-start; }
.telas.celular figure { flex: 1; }
figcaption { color: #a9b8cc; font-size: 9pt; margin-top: 1.5mm; }
ul { margin: 0 0 4mm; padding-left: 6mm; line-height: 1.7; }
.preco { font-size: 22pt; color: #5fd4ff; margin: 2mm 0 4mm; }
</style></head><body>
<section class="pagina capa">
  <img src="${imagem(path.join(RAIZ, "assets", "logo-open-optimus.png"))}">
  <div class="rotulo">PROPOSTA COMERCIAL</div>
  <h1>Open Optimus</h1>
  <div class="sub">Assistente de IA pessoal e autônomo, que roda no próprio computador</div>
  <div class="autor">Desenvolvido por Edton Kaik Braz da Conceição (Edton Braz)<br>github.com/Edton180<br>${data}</div>
</section>
<section class="pagina">
  <h2>Apresentação</h2>
  <p>Esta proposta apresenta o Open Optimus: assistente de IA pessoal e autônomo, que roda no próprio
  computador. A seguir estão as novidades desta versão, todas as funções do sistema, as telas de cada área
  (${telas.length + celular.length} capturas), a tecnologia usada, a licença e as condições comerciais.</p>
  <p><b>Para quem é:</b> empresas, profissionais e usuários que querem um assistente de IA local, por voz,
  com controle do PC e da casa.</p>
  <p>O Optimus é um agente de IA que mora no seu PC. Você fala ou escreve, e ele entende, decide e faz:
  pesquisa na internet, organiza arquivos, abre programas, roda comandos, cria lembretes, controla a casa,
  olha a tela, aprende com documentos e lembra do que você contou. Tudo com a sua aprovação nas ações
  perigosas. Funciona offline com um modelo de IA local escolhido pelo hardware e, se quiser, usa outras IAs
  na nuvem ou a placa de vídeo de outro PC da casa.</p>
  <h2 style="margin-top:8mm">Novidades de dezembro de 2026</h2>
  <div class="cards">${novidades.map(([t, d]) => `<div class="card"><b>${t}</b><span>${d}</span></div>`).join("")}</div>
  <p style="margin-top:7mm" class="aviso"><b>Aviso importante:</b> o Optimus executa ações reais no computador
  (arquivos, programas, comandos, internet e aparelhos da casa). O uso, as respostas geradas e as consequências
  das ações são de responsabilidade de quem instala e opera o sistema. Ações perigosas sempre pedem confirmação.</p>
</section>
<section class="pagina">
  <h2>1. Funções do sistema</h2>
  <table>${linhas.map(([g, d]) => `<tr><td>${inline(g)}</td><td>${inline(d)}</td></tr>`).join("")}</table>
</section>
<section class="pagina"><h2>2. Telas do sistema</h2>
  <p>As capturas mostram o sistema em funcionamento, no modo demonstração, com dados de exemplo.</p>
  ${fig(telas[0], 1).replace("<figure>", '<figure style="margin-top:6mm">')}</section>
${paginasTelas}
<section class="pagina">
  <h2>3. Tecnologia e instalação</h2>
  <p>Python 3.10 ou mais novo. Windows 10/11, macOS 12+ (Intel e Apple Silicon), Linux (Ubuntu, Fedora, Arch) e Android (Termux). IA local
  (Ollama, llama.cpp, LM Studio) escolhida pelo hardware, de um notebook com 4 GB de RAM a estações com várias
  placas de vídeo, ou nuvem (OpenAI, Claude, Gemini, Groq, NVIDIA, OpenRouter, DeepSeek).</p>
  <p>Instalação e configuração feitas pelo desenvolvedor, com domínio e https. Atualizações com novas versões,
  sem perder os dados. Documentação de uso e de instalação inclusas.</p>
  <h2 style="margin-top:8mm">4. Licença de uso</h2>
  <p>Fonte aberta para uso não comercial (PolyForm Noncommercial 1.0.0). Qualquer uso comercial exige licença
  comercial adquirida com o proprietário.</p>
  <h2 style="margin-top:8mm">5. Investimento</h2>
  <div class="preco">Sob consulta</div>
  <p>O valor depende da licença e dos serviços escolhidos e é enviado em proposta personalizada.</p>
  <p><b>O que pode ser contratado</b></p>
  <ul><li>Licença comercial de uso do Open Optimus</li><li>Instalação e configuração no(s) computador(es) do cliente</li>
  <li>Escolha e configuração do modelo de IA conforme o hardware</li><li>Integração com dispositivos da casa ou do escritório</li>
  <li>Configuração do Telegram, da Voz ID e do modo piloto</li><li>Suporte e atualizações conforme a licença contratada</li></ul>
  <p>Validade desta proposta: 15 dias a partir de ${data} (até ${validade}).</p>
</section>
<section class="pagina">
  <h2>6. Próximos passos e contato</h2>
  <ul><li>Conversa para entender a necessidade e mostrar o sistema funcionando.</li>
  <li>Proposta final com a licença e os serviços escolhidos.</li>
  <li>Instalação, aplicação da marca e configuração.</li><li>Treinamento da equipe e início do uso.</li></ul>
  <p style="margin-top:10mm"><b>Edton Kaik Braz da Conceição (Edton Braz)</b><br>
  Técnico em manutenção e suporte de informática · Desenvolvedor<br>
  GitHub: github.com/Edton180<br>LinkedIn: linkedin.com/in/edton-braz-8b61732a0</p>
</section>
</body></html>`;

(async () => {
  fs.mkdirSync(SAIDA, { recursive: true });
  const nav = await chromium.launch();
  const pagina = await nav.newPage();
  await pagina.setContent(html, { waitUntil: "load" });
  await pagina.pdf({ path: path.join(SAIDA, "proposta-comercial.pdf"), format: "A4",
    printBackground: true, margin: { top: 0, bottom: 0, left: 0, right: 0 } });
  await nav.close();
  console.log("ok", path.join(SAIDA, "proposta-comercial.pdf"));
})();
