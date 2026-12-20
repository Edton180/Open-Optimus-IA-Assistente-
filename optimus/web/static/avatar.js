/* Personagem do Optimus (versão 3): personagens de corpo inteiro em SVG (hamster, gato,
   cachorro, coelho, raposa, urso, panda, robô e humano no estilo anime), masculinos e
   femininos, com sombreado, olhos com brilho, piscar, 13 expressões, boca que acompanha a voz
   (lip-sync) e guarda-roupa completo: roupas, calças, saias, sapatos, chapéus, capacetes,
   cabelos, barbas, máscaras, óculos, conjuntos prontos e personagens prontos.
   Desenho próprio do projeto.

   Uso:
     const a = OptimusAvatar.criar(elemento, {cor, olhos, roupa, chapeu, rosto, pescoco});
     a.expressao("feliz");      // muda a expressão (13 opções)
     a.nivel(0.6);              // volume da fala de 0 a 1: abre a boca na medida certa
     a.falar(true);             // fala sem medir o áudio (boca animada sozinha)
     a.configurar({roupa: "terno"});
*/
(function () {
  const EXPRESSOES = ["neutro", "ouvindo", "pensando", "falando", "feliz", "surpreso", "cansado",
    "dormindo", "erro", "sucesso", "triste", "confuso", "apaixonado"];
  const OLHOS = ["redondos", "grandes", "pontinhos", "anime"];

  // ------------------------------------------------------------------ cores
  function rgb(hex) {
    const h = String(hex || "#e8a96b").replace("#", "");
    const n = parseInt(h.length === 3 ? h.split("").map((c) => c + c).join("") : h.padEnd(6, "0").slice(0, 6), 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  // tom(cor, 0.3) clareia 30%; tom(cor, -0.3) escurece 30%.
  function tom(hex, f) {
    const alvo = f > 0 ? 255 : 0, k = Math.abs(f);
    return "#" + rgb(hex).map((v) => Math.round(v + (alvo - v) * k).toString(16).padStart(2, "0")).join("");
  }

  // ------------------------------------------------------------------ guarda-roupa
  // Cada roupa: cor, tronco (desenhado recortado no formato do corpo), manga (cor do braço
  // ou null) e frente (por cima, sem recorte: golas, saias, capas).
  const estrela = (x, y, r, cor) => {
    let d = "";
    for (let i = 0; i < 10; i++) {
      const a = Math.PI / 5 * i - Math.PI / 2, rr = i % 2 ? r * 0.45 : r;
      d += (i ? "L" : "M") + (x + Math.cos(a) * rr).toFixed(1) + " " + (y + Math.sin(a) * rr).toFixed(1);
    }
    return `<path d="${d}Z" fill="${cor}"/>`;
  };
  const botoes = (x, ys, cor) => ys.map((y) => `<circle cx="${x}" cy="${y}" r="1.4" fill="${cor}"/>`).join("");
  const fundo = () => '<rect x="20" y="80" width="80" height="60" fill="ROUPA_GRAD"/>';

  const ROUPAS = {
    nenhuma: { nome: "Sem roupa" },
    camiseta: { nome: "Camiseta", cor: "#26b3a6", tronco: (c) => fundo(c) +
      `<path d="M50 88 Q60 97 70 88" stroke="${tom(c, -0.3)}" stroke-width="2.5" fill="none"/>` + estrela(60, 113, 6, "#fff6c2") },
    moletom: { nome: "Moletom", cor: "#7b5cff", tronco: (c) => fundo(c) +
      `<rect x="45" y="114" width="30" height="12" rx="5" fill="${tom(c, -0.18)}"/>` +
      `<path d="M55 92 L54 106 M65 92 L66 106" stroke="#fff" stroke-width="1.4" stroke-linecap="round"/>` +
      `<circle cx="54" cy="107" r="1.6" fill="#fff"/><circle cx="66" cy="107" r="1.6" fill="#fff"/>`,
      frente: (c) => `<path d="M40 93 Q60 104 80 93 Q78 87 60 87 Q42 87 40 93Z" fill="${tom(c, -0.22)}"/>` },
    terno: { nome: "Terno", cor: "#243156", tronco: (c) => fundo(c) +
      `<path d="M50 86 L60 116 L70 86Z" fill="#f4f6fb"/>` +
      `<path d="M58.4 93 h3.2 l1.6 3 l-1.6 13 l-1.6 2.2 l-1.6 -2.2 l-1.6 -13z" fill="#c8303a"/>` +
      `<path d="M50 86 L56 104 L49 100 M70 86 L64 104 L71 100" stroke="${tom(c, 0.25)}" stroke-width="1.6" fill="none"/>` +
      botoes(60, [119, 126], tom(c, 0.4)) },
    vestido: { nome: "Vestido", cor: "#ff7eb6", tronco: (c) => fundo(c) +
      `<path d="M48 88 Q60 98 72 88 L72 92 Q60 101 48 92Z" fill="#fff"/>` +
      [52, 60, 68].map((x) => `<circle cx="${x}" cy="110" r="1.6" fill="#fff"/>`).join(""),
      manga: null,
      frente: (c) => `<path d="M34 114 Q60 108 86 114 L96 134 Q60 142 24 134Z" fill="${c}"/>` +
        `<path d="M25.5 131 Q60 139 94.5 131 L96 134 Q60 142 24 134Z" fill="${tom(c, -0.2)}"/>` +
        [38, 52, 68, 82].map((x) => `<circle cx="${x}" cy="125" r="1.6" fill="#fff"/>`).join("") },
    jaqueta: { nome: "Jaqueta jeans", cor: "#3f6fb5", tronco: (c) => fundo(c) +
      `<path d="M60 88 V134" stroke="${tom(c, -0.3)}" stroke-width="1.4"/>` +
      `<path d="M44 104 h12 v6 h-12z M64 104 h12 v6 h-12z" fill="${tom(c, -0.15)}" stroke="#f0b35a" stroke-width=".7" stroke-dasharray="1.5 1"/>` +
      botoes(62.5, [96, 106, 116, 126], "#d7dde8"),
      frente: (c) => `<path d="M46 87 L56 99 L60 90 L64 99 L74 87 Q60 84 46 87Z" fill="${tom(c, -0.12)}"/>` },
    pijama: { nome: "Pijama", cor: "#9fc7ff", tronco: (c) => fundo(c) +
      estrela(46, 102, 3.2, "#fff4a3") + estrela(72, 112, 3.2, "#fff4a3") + estrela(54, 124, 2.6, "#fff4a3") +
      `<path d="M68 96 a5 5 0 1 0 5 6 a4 4 0 1 1 -5 -6z" fill="#fff4a3"/>` + botoes(60, [98, 108, 118], "#fff") },
    chef: { nome: "Dólmã de chef", cor: "#f7f7f4", tronco: (c) => fundo(c) +
      botoes(54, [100, 110, 120], "#9aa3b2") + botoes(66, [100, 110, 120], "#9aa3b2") +
      `<path d="M60 88 V134" stroke="#e3e3de" stroke-width="1"/>`,
      frente: () => `<path d="M48 88 Q60 96 72 88 L68 96 Q60 100 52 96Z" fill="#e2483d"/>` },
    futebol: { nome: "Camisa de futebol", cor: "#ffd400", tronco: (c) => fundo(c) +
      `<path d="M30 96 L38 134 M90 96 L82 134" stroke="#1f9d55" stroke-width="4"/>` +
      `<text x="60" y="122" text-anchor="middle" font-family="Arial Black,Arial,sans-serif" font-weight="900" font-size="15" fill="#1d4fb8">10</text>`,
      frente: () => `<path d="M50 87 L60 97 L70 87" stroke="#1f9d55" stroke-width="3.2" fill="none" stroke-linejoin="round"/>` },
    havaiana: { nome: "Camisa havaiana", cor: "#ff8a3d", tronco: (c) => fundo(c) +
      `<g fill="#2f9e58">${[[44, 100, 25], [74, 106, -30], [52, 122, 60], [78, 126, 10]].map(([x, y, r]) =>
        `<ellipse cx="${x}" cy="${y}" rx="7" ry="3" transform="rotate(${r} ${x} ${y})"/>`).join("")}</g>` +
      [[58, 106], [40, 116], [70, 118]].map(([x, y]) => `<g transform="translate(${x} ${y})" fill="#fff">` +
        [0, 72, 144, 216, 288].map((r) => `<ellipse cx="0" cy="-2.6" rx="1.5" ry="2.6" transform="rotate(${r})"/>`).join("") +
        `<circle r="1.3" fill="#ffd23f"/></g>`).join("") + botoes(60, [100, 112, 124], "#fff"),
      frente: (c) => `<path d="M47 87 L57 99 L60 91 L63 99 L73 87 Q60 85 47 87Z" fill="${tom(c, -0.12)}"/>` },
    astronauta: { nome: "Traje espacial", cor: "#eef2f7", tronco: (c) => fundo(c) +
      `<rect x="48" y="100" width="24" height="14" rx="3" fill="#ff7a1a"/>` +
      `<circle cx="54" cy="107" r="2" fill="#5fd4ff"/><circle cx="60" cy="107" r="2" fill="#2fd27a"/><circle cx="66" cy="107" r="2" fill="#ffd23f"/>` +
      `<rect x="30" y="120" width="60" height="5" fill="#9aa6b8"/>` },
    mago: { nome: "Manto de mago", cor: "#4b2a8a", tronco: (c) => fundo(c) +
      estrela(46, 104, 3.4, "#ffd54a") + estrela(74, 100, 2.6, "#ffd54a") + estrela(66, 124, 3, "#ffd54a") +
      `<rect x="30" y="114" width="60" height="4" fill="#ffd54a"/>`,
      frente: (c) => `<path d="M34 134 L28 140 H92 L86 134Z" fill="${tom(c, -0.2)}"/>` },
    realeza: { nome: "Manto real", cor: "#b3122e", tronco: (c) => fundo(c) +
      `<path d="M60 92 V134" stroke="#ffd54a" stroke-width="2"/>`,
      frente: () => `<path d="M38 92 Q60 106 82 92 Q82 86 60 86 Q38 86 38 92Z" fill="#fbfbf6"/>` +
        [44, 52, 60, 68, 76].map((x, i) => `<path d="M${x} ${92 + (i % 2) * 3} l1 3 l-2 0z" fill="#111"/>`).join("") +
        `<circle cx="60" cy="100" r="3" fill="#ffd54a" stroke="#c9901a"/>` },
    inverno: { nome: "Casaco de inverno", cor: "#e2483d", tronco: (c) => fundo(c) +
      [98, 108, 118, 128].map((y) => `<path d="M24 ${y} Q60 ${y + 4} 96 ${y}" stroke="${tom(c, -0.22)}" stroke-width="1.4" fill="none"/>`).join("") +
      `<path d="M60 88 V134" stroke="#c9ced8" stroke-width="2"/>` },
    jaleco: { nome: "Jaleco", cor: "#fbfbfb", tronco: (c) => fundo(c) +
      `<path d="M52 86 L60 108 L68 86Z" fill="#7fb5ff"/>` +
      `<path d="M52 86 L58 106 M68 86 L62 106" stroke="#d9dce3" stroke-width="1.4"/>` +
      `<rect x="68" y="110" width="10" height="9" rx="1.5" fill="none" stroke="#d9dce3"/><path d="M71 106 v8" stroke="#3156c9" stroke-width="1.6" stroke-linecap="round"/>` },
    gamer: { nome: "Moletom gamer", cor: "#1b1d24", tronco: (c) => fundo(c) +
      `<path d="M26 128 L94 96" stroke="#39ff88" stroke-width="3"/>` +
      `<path d="M55 110 L60 101 L65 110Z" fill="none" stroke="#39ff88" stroke-width="1.6"/>`,
      frente: (c) => `<path d="M40 93 Q60 104 80 93 Q78 87 60 87 Q42 87 40 93Z" fill="${tom(c, 0.12)}"/>` },
  };

  // Chapéus e coisas na cabeça (a cabeça vai de y≈18 a y≈90, centro x=60).
  const CHAPEUS = {
    nenhum: { nome: "Nenhum", d: "" },
    bone: { nome: "Boné", d: '<path d="M28 36 Q30 11 60 11 Q90 11 92 36Z" fill="#2e9a5a"/><path d="M60 34 H100 Q96 41 60 38Z" fill="#25814b"/><circle cx="60" cy="12" r="2.5" fill="#25814b"/><path d="M60 12 V35" stroke="#25814b" stroke-width="1"/>' },
    gorro: { nome: "Gorro", d: '<path d="M27 37 Q27 7 60 7 Q93 7 93 37Z" fill="#e2483d"/><rect x="25" y="29" width="70" height="10" rx="5" fill="#b8352c"/><circle cx="60" cy="6" r="7" fill="#fff"/>' },
    cartola: { nome: "Cartola", d: '<rect x="42" y="-8" width="36" height="32" rx="3" fill="#1d1d1f"/><rect x="42" y="16" width="36" height="5" fill="#c8303a"/><ellipse cx="60" cy="24" rx="29" ry="5" fill="#111"/>' },
    coroa: { nome: "Coroa", d: '<path d="M36 26 L38 6 L47 16 L60 2 L73 16 L82 6 L84 26Z" fill="#ffc531" stroke="#c9901a" stroke-width="1.2"/><circle cx="60" cy="18" r="3" fill="#e2466b"/><circle cx="46" cy="21" r="2" fill="#5fd4ff"/><circle cx="74" cy="21" r="2" fill="#5fd4ff"/>' },
    palha: { nome: "Chapéu de palha", d: '<ellipse cx="60" cy="28" rx="46" ry="9" fill="#e8c66a"/><path d="M37 28 Q39 5 60 5 Q81 5 83 28Z" fill="#f0d27e"/><path d="M38 22 Q60 27 82 22 L82.5 27 Q60 32 37.5 27Z" fill="#c8303a"/>' },
    chef: { nome: "Chapéu de chef", d: '<rect x="38" y="12" width="44" height="17" rx="3" fill="#f2f2ee"/><circle cx="44" cy="6" r="11" fill="#fff"/><circle cx="60" cy="0" r="13" fill="#fff"/><circle cx="76" cy="6" r="11" fill="#fff"/><path d="M40 20 H80" stroke="#e1e1dc"/>' },
    mago: { nome: "Chapéu de mago", d: '<path d="M33 29 L66 -30 L87 29Z" fill="#4b2a8a"/><ellipse cx="60" cy="29" rx="34" ry="6" fill="#3b2170"/>' + estrela(60, 8, 4, "#ffd54a") + estrela(72, -6, 2.6, "#ffd54a") },
    capacete: { nome: "Capacete espacial", d: "" }, // desenhado por cima de tudo
    laco: { nome: "Laço", d: '<g transform="translate(86 22)"><path d="M0 0 l13 -8 v16z" fill="#ff6fa5"/><path d="M0 0 l-13 -8 v16z" fill="#ff6fa5"/><circle r="4" fill="#e04a8a"/></g>' },
    aureola: { nome: "Auréola", d: '<ellipse cx="60" cy="6" rx="22" ry="5" fill="none" stroke="#ffd54a" stroke-width="3.5"/><ellipse cx="60" cy="6" rx="22" ry="5" fill="none" stroke="#fff3b0" stroke-width="1"/>' },
    fone: { nome: "Fone gamer", d: '<path d="M20 56 Q20 12 60 12 Q100 12 100 56" fill="none" stroke="#2a2d36" stroke-width="5"/><rect x="13" y="46" width="12" height="22" rx="5" fill="#39ff88"/><rect x="95" y="46" width="12" height="22" rx="5" fill="#39ff88"/><path d="M19 66 Q22 84 44 82" stroke="#2a2d36" stroke-width="2.5" fill="none"/><circle cx="45" cy="82" r="3" fill="#2a2d36"/>' },
    boina: { nome: "Boina", d: '<ellipse cx="56" cy="22" rx="33" ry="11" transform="rotate(-8 56 22)" fill="#c0392b"/><circle cx="54" cy="10" r="3" fill="#a12f23"/>' },
    cowboy: { nome: "Chapéu de cowboy", d: '<path d="M14 26 Q30 38 60 32 Q90 38 106 26 Q96 34 60 36 Q24 34 14 26Z" fill="#7a4d24"/><path d="M38 31 Q36 6 48 8 Q60 14 72 8 Q84 6 82 31Z" fill="#8a5a2b"/><path d="M38.5 26 Q60 30 81.5 26 L81.8 30 Q60 34 38.2 30Z" fill="#3b2412"/>' },
    flores: { nome: "Tiara de flores", d: [[34, 26], [47, 18], [60, 15], [73, 18], [86, 26]].map(([x, y], i) =>
      `<g transform="translate(${x} ${y})">` + [0, 72, 144, 216, 288].map((r) => `<ellipse cx="0" cy="-3.2" rx="2" ry="3.2" transform="rotate(${r})" fill="${["#ff8fb8", "#fff", "#ffd23f", "#fff", "#ff8fb8"][i]}"/>`).join("") + '<circle r="1.8" fill="#f59e0b"/></g>').join("") },
    festa: { nome: "Chapéu de festa", d: '<path d="M46 24 L60 -16 L74 24Z" fill="#5fd4ff"/><path d="M50 13 L70 13 M53 3 L67 3" stroke="#ff6fa5" stroke-width="3"/><circle cx="60" cy="-17" r="4" fill="#ffd23f"/>' },
    touca: { nome: "Touca de dormir", d: '<path d="M27 37 Q30 8 60 8 Q86 9 106 44 Q92 26 88 37Z" fill="#6f8fe0"/><rect x="25" y="31" width="66" height="8" rx="4" fill="#fff"/><circle cx="106" cy="45" r="5" fill="#fff"/>' + estrela(52, 20, 2.4, "#fff4a3") + estrela(72, 22, 2, "#fff4a3") },
  };

  const ROSTOS = {
    nenhum: { nome: "Nada", d: "" },
    oculos: { nome: "Óculos", d: '<g fill="rgba(200,230,255,.18)" stroke="#2b2b33" stroke-width="2"><circle cx="44" cy="58" r="10"/><circle cx="76" cy="58" r="10"/></g><path d="M54 57 Q60 54 66 57" stroke="#2b2b33" stroke-width="2" fill="none"/>' },
    escuros: { nome: "Óculos escuros", d: '<g fill="#14141a"><rect x="31" y="50" width="25" height="15" rx="6"/><rect x="64" y="50" width="25" height="15" rx="6"/><rect x="55" y="53" width="10" height="3"/></g><path d="M35 54 l6 -2 M68 54 l6 -2" stroke="#fff" stroke-width="1.6" opacity=".6" stroke-linecap="round"/>' },
    coracao: { nome: "Óculos de coração", d: [44, 76].map((x) => `<path d="M${x} 67 l-10 -10 a5.5 5.5 0 0 1 10 -6 a5.5 5.5 0 0 1 10 6z" fill="#ff4d7d" stroke="#b81d4a" stroke-width="1.5"/>`).join("") + '<path d="M54 56 H66" stroke="#b81d4a" stroke-width="2"/>' },
    monoculo: { nome: "Monóculo", d: '<circle cx="76" cy="58" r="10" fill="rgba(200,230,255,.15)" stroke="#c9901a" stroke-width="2"/><path d="M84 64 Q90 80 86 92" stroke="#c9901a" stroke-width="1" fill="none"/>' },
    bigode: { nome: "Bigode", d: '<path d="M60 71 Q52 66 45 71 Q40 74 36 70 Q40 78 49 75 Q56 73 60 72 Q64 73 71 75 Q80 78 84 70 Q80 74 75 71 Q68 66 60 71Z" fill="#3b2412"/>' },
  };

  const PESCOCOS = {
    nenhum: { nome: "Nada", d: "" },
    cachecol: { nome: "Cachecol", d: '<path d="M38 88 Q60 100 82 88 L82 95 Q60 107 38 95Z" fill="#d84a3a"/><rect x="66" y="96" width="9" height="20" rx="2" fill="#d84a3a" transform="rotate(-8 70 96)"/><path d="M45 92 v6 M52 95 v6 M68 95 v6 M75 92 v6" stroke="#fff" stroke-width="1.2" opacity=".6"/>' },
    borboleta: { nome: "Gravata-borboleta", d: '<g transform="translate(60 92)"><path d="M0 0 l-9 -5 v10z M0 0 l9 -5 v10z" fill="#c8303a"/><circle r="2.4" fill="#9e2430"/></g>' },
    gravata: { nome: "Gravata", d: '<path d="M57.5 90 h5 l-1 3 l2.5 16 l-4 4 l-4 -4 l2.5 -16z" fill="#3156c9"/>' },
    medalha: { nome: "Medalha", d: '<path d="M50 88 L58 106 M70 88 L62 106" stroke="#3156c9" stroke-width="3"/><circle cx="60" cy="109" r="6" fill="#ffc531" stroke="#c9901a" stroke-width="1.4"/>' + estrela(60, 109, 3, "#fff3b0") },
    colar: { nome: "Colar de pérolas", d: [44, 49, 54.5, 60, 65.5, 71, 76].map((x, i) => `<circle cx="${x}" cy="${91 + [0, 2, 3.4, 4, 3.4, 2, 0][i]}" r="2.1" fill="#fbf7ef" stroke="#d9d0bf" stroke-width=".5"/>`).join("") },
  };

  // ------------------------------------------------------------------ espécies
  // Cada espécie muda orelhas, focinho, nariz, cauda e detalhes; o corpo de chibi é o mesmo,
  // então todas as roupas e acessórios servem em todas.
  const espelho = (d) => `<g transform="translate(120 0) scale(-1 1)">${d}</g>`;
  const par = (d) => d + espelho(d);
  const ESPECIES = {
    hamster: { nome: "Hamster", cor: "#e8a96b", bochechas: true, bigodes: true, dentes: true, topete: true,
      orelhas: (p) => par(`<ellipse cx="27" cy="25" rx="12.5" ry="12" fill="${p.pelo}" ${p.contorno}/><ellipse cx="27" cy="26" rx="7.5" ry="7.2" fill="${p.orelha}"/><path d="M21 23 Q27 17 33 23" stroke="#fff" stroke-opacity=".35" stroke-width="1.6" fill="none" stroke-linecap="round"/>`),
      focinho: (p) => `<path d="M60 52 C44 52 32 60 32 72 C32 84 46 90 60 90 C74 90 88 84 88 72 C88 60 76 52 60 52Z" fill="${p.creme}"/>` },
    gato: { nome: "Gato", cor: "#f0a35e", bigodes: true, bigodesLongos: true,
      orelhas: (p) => par(`<path d="M22 44 L26 2 L54 26Z" fill="${p.pelo}" ${p.contorno} stroke-linejoin="round"/><path d="M28 34 L29.5 12 L45 26Z" fill="${p.orelha}"/>`),
      testa: (p) => `<g stroke="${tom(p.cor, -0.3)}" stroke-width="2.6" stroke-linecap="round" opacity=".7"><path d="M60 22 V32 M50 24 L52 32 M70 24 L68 32"/></g>`,
      focinho: (p) => `<ellipse cx="60" cy="74" rx="17" ry="12" fill="${p.creme}"/>`,
      nariz: '<path d="M56 66 H64 L60 71Z" fill="#e57a87"/>',
      cauda: (p) => `<path d="M84 126 Q112 128 108 102 Q106 90 98 92" stroke="${p.pelo}" stroke-width="8" fill="none" stroke-linecap="round"/><path d="M104 106 Q107 98 101 93" stroke="${tom(p.cor, -0.3)}" stroke-width="3" fill="none" stroke-linecap="round" opacity=".6"/>` },
    cachorro: { nome: "Cachorro", cor: "#c98b52", lingua: true,
      orelhasFrente: (p) => par(`<path d="M30 26 Q12 28 14 58 Q16 74 26 70 Q34 52 38 32Z" fill="${tom(p.cor, -0.28)}" ${p.contorno}/>`),
      focinho: (p) => `<ellipse cx="60" cy="75" rx="18" ry="13" fill="${p.creme}"/>`,
      nariz: '<ellipse cx="60" cy="67" rx="5.6" ry="4" fill="#2a1d18"/><ellipse cx="58.4" cy="65.8" rx="1.8" ry="1" fill="#fff" opacity=".6"/>',
      cauda: (p) => `<path class="abana" d="M86 124 Q102 118 104 100" stroke="${p.pelo}" stroke-width="7" fill="none" stroke-linecap="round"/>` },
    coelho: { nome: "Coelho", cor: "#efe9e2", dentes: true, bigodes: true,
      orelhas: (p) => `<ellipse cx="44" cy="-2" rx="9" ry="26" transform="rotate(-10 44 -2)" fill="${p.pelo}" ${p.contorno}/><ellipse cx="44" cy="0" rx="4.6" ry="19" transform="rotate(-10 44 0)" fill="${p.orelha}"/>` +
        `<ellipse cx="76" cy="-2" rx="9" ry="26" transform="rotate(14 76 -2)" fill="${p.pelo}" ${p.contorno}/><ellipse cx="76" cy="0" rx="4.6" ry="19" transform="rotate(14 76 0)" fill="${p.orelha}"/>`,
      focinho: (p) => `<ellipse cx="60" cy="74" rx="15" ry="11" fill="${p.creme}"/>`,
      nariz: '<ellipse cx="60" cy="67" rx="3.4" ry="2.4" fill="#ef8fa0"/>',
      cauda: () => '<circle cx="86" cy="124" r="7.5" fill="#fff" stroke="#e6ddd2"/>' },
    raposa: { nome: "Raposa", cor: "#e8772e", bigodes: true,
      orelhas: (p) => par(`<path d="M20 46 L22 0 L56 24Z" fill="${p.pelo}" ${p.contorno} stroke-linejoin="round"/><path d="M27 36 L27 10 L46 25Z" fill="#fff3e6"/><path d="M22 0 L21.2 14 L31 7Z" fill="#3a2418"/>`),
      focinho: () => '<path d="M28 64 Q46 60 60 74 Q74 60 92 64 Q88 90 60 91 Q32 90 28 64Z" fill="#fff8f0"/>',
      nariz: '<ellipse cx="60" cy="70" rx="4.4" ry="3.2" fill="#2a1d18"/>',
      cauda: (p) => `<path d="M84 128 Q120 126 112 92 Q108 80 98 86 Q104 104 86 118Z" fill="${p.pelo}" ${p.contorno}/><path d="M112 92 Q108 80 98 86 Q104 92 104 100 Q110 98 112 92Z" fill="#fff8f0"/>` },
    urso: { nome: "Urso", cor: "#8a5a3b",
      orelhas: (p) => par(`<circle cx="28" cy="26" r="11" fill="${p.pelo}" ${p.contorno}/><circle cx="28" cy="27" r="5.6" fill="${tom(p.cor, 0.25)}"/>`),
      focinho: () => '<ellipse cx="60" cy="74" rx="16" ry="12" fill="#d9b48c"/>',
      nariz: '<ellipse cx="60" cy="68" rx="5.6" ry="3.8" fill="#2a1d18"/><ellipse cx="58.4" cy="67" rx="1.8" ry="1" fill="#fff" opacity=".6"/>' },
    panda: { nome: "Panda", cor: "#f4f1ec", membros: "#26262c",
      orelhas: () => par('<circle cx="28" cy="26" r="11" fill="#26262c"/>'),
      manchas: () => '<ellipse cx="44" cy="59" rx="9.5" ry="12" transform="rotate(30 44 59)" fill="#26262c"/><ellipse cx="76" cy="59" rx="9.5" ry="12" transform="rotate(-30 76 59)" fill="#26262c"/>',
      focinho: () => '<ellipse cx="60" cy="75" rx="14" ry="10" fill="#fff"/>',
      nariz: '<ellipse cx="60" cy="68" rx="5" ry="3.4" fill="#26262c"/>', olhoClaro: true },
    robo: { nome: "Robô", cor: "#9fb0c4", robo: true, membros: "#7d8ea3",
      orelhas: (p) => par(`<rect x="12" y="44" width="12" height="22" rx="4" fill="${tom(p.cor, -0.25)}" ${p.contorno}/><circle cx="18" cy="55" r="2.6" fill="#5fe3ff"/>`),
      antena: () => '<path d="M60 20 V4" stroke="#7d8ea3" stroke-width="2.6"/><circle class="antena" cx="60" cy="2" r="4.4" fill="#5fe3ff"/>',
      focinho: () => '<rect x="31" y="44" width="58" height="40" rx="13" fill="#0f1c2b"/><rect x="31" y="44" width="58" height="40" rx="13" fill="none" stroke="#5fe3ff" stroke-opacity=".35" stroke-width="1.4"/>',
      peito: () => '<rect x="49" y="104" width="22" height="16" rx="4" fill="#24364b"/><circle cx="55" cy="112" r="2.2" fill="#5fe3ff"/><circle cx="60" cy="112" r="2.2" fill="#2fd27a"/><circle cx="65" cy="112" r="2.2" fill="#ffd23f"/>' },
    humano: { nome: "Humano (anime)", cor: "#f6cfb1", humano: true, olhosPadrao: "anime",
      orelhas: (p) => par(`<ellipse cx="21" cy="60" rx="6" ry="8.5" fill="${p.pelo}" ${p.contorno}/><path d="M20 56 Q23 60 20 64" stroke="${tom(p.cor, -0.2)}" stroke-width="1.2" fill="none"/>`),
      nariz: '<path d="M60 66 L58.6 69.4 Q60 70.4 61.2 69.6" stroke="#d99a86" stroke-width="1.3" fill="none" stroke-linecap="round"/>' },
  };

  // ------------------------------------------------------------------ cabelos e barbas
  // Desenhados sobre a cabeça (elipse centro 60,54, 40 x 35). "tras" fica atrás do corpo.
  const CABELOS = {
    nenhum: { nome: "Sem cabelo" },
    curto: { nome: "Curto", frente: "M21 52 Q18 14 60 13 Q102 14 99 52 Q94 36 84 31 Q74 40 60 33 Q46 40 36 31 Q26 36 21 52Z" },
    espetado: { nome: "Espetado (anime)", frente: "M19 54 L13 30 L28 32 L24 10 L42 21 L48 -2 L60 16 L72 -2 L78 21 L96 10 L92 32 L107 30 L101 54 Q95 38 84 35 L76 44 L68 33 L60 44 L52 33 L44 44 L36 35 Q25 38 19 54Z" },
    franja: { nome: "Chanel com franja", frente: "M19 58 Q16 13 60 13 Q104 13 101 58 L95 46 L90 40 Q60 50 30 40 L25 46Z",
      tras: "M18 48 Q12 86 26 96 L42 96 Q26 74 26 48Z M102 48 Q108 86 94 96 L78 96 Q94 74 94 48Z" },
    longo: { nome: "Longo", frente: "M19 62 Q16 13 60 13 Q104 13 101 62 Q97 40 86 32 Q68 46 46 30 Q30 38 24 58Z",
      tras: "M20 40 Q8 92 16 130 Q32 138 44 126 L42 92 Q28 80 28 52Z M100 40 Q112 92 104 130 Q88 138 76 126 L78 92 Q92 80 92 52Z" },
    rabo: { nome: "Rabo de cavalo", frente: "M21 54 Q18 13 60 13 Q102 13 99 54 Q94 36 82 30 Q64 40 44 30 Q28 36 21 54Z",
      tras: "M90 26 Q122 34 116 78 Q112 100 102 110 Q106 82 100 62 Q98 42 88 34Z", enfeite: '<circle cx="96" cy="30" r="4.4" fill="#ff5d8f"/>' },
    chiquinhas: { nome: "Maria-chiquinha", frente: "M19 58 Q16 13 60 13 Q104 13 101 58 L95 46 L90 40 Q60 50 30 40 L25 46Z",
      tras: "M26 30 Q-4 42 2 94 Q6 110 16 116 Q10 84 22 56Z M94 30 Q124 42 118 94 Q114 110 104 116 Q110 84 98 56Z",
      enfeite: '<circle cx="24" cy="32" r="4.6" fill="#ff5d8f"/><circle cx="96" cy="32" r="4.6" fill="#ff5d8f"/>' },
    coque: { nome: "Coque", frente: "M21 54 Q18 13 60 13 Q102 13 99 54 Q94 36 82 30 Q64 38 44 30 Q28 36 21 54Z M60 -4 a13 12 0 1 0 0.1 0Z" },
    moicano: { nome: "Moicano", frente: "M50 32 L46 0 L55 10 L58 -8 L64 8 L72 -2 L70 32Z" },
    cacheado: { nome: "Cacheado", frente: [[24, 40, 11], [32, 24, 12], [46, 14, 12], [60, 11, 12], [74, 14, 12], [88, 24, 12], [96, 40, 11], [40, 32, 9], [60, 26, 9], [80, 32, 9]]
      .map(([x, y, r]) => `M${x - r} ${y} a${r} ${r} 0 1 0 ${2 * r} 0 a${r} ${r} 0 1 0 ${-2 * r} 0Z`).join(" "),
      tras: [[16, 58, 11], [104, 58, 11], [18, 76, 9], [102, 76, 9]].map(([x, y, r]) => `M${x - r} ${y} a${r} ${r} 0 1 0 ${2 * r} 0 a${r} ${r} 0 1 0 ${-2 * r} 0Z`).join(" ") },
    topete: { nome: "Topete", frente: "M21 52 Q18 20 44 16 Q50 2 70 4 Q92 6 90 20 Q100 30 99 52 Q94 36 84 31 Q74 38 60 32 Q46 38 36 31 Q26 36 21 52Z" },
  };

  const BARBAS = {
    nenhuma: { nome: "Nenhuma" },
    cavanhaque: { nome: "Cavanhaque", d: "M53 83 Q60 96 67 83 Q60 87 53 83Z M50 79 Q60 74 70 79 Q60 77 50 79Z" },
    cheia: { nome: "Barba cheia", d: "M27 62 Q26 98 60 102 Q94 98 93 62 Q88 82 74 84 Q66 76 60 78 Q54 76 46 84 Q32 82 27 62Z" },
    longa: { nome: "Barba longa de mago", d: "M27 62 Q24 106 60 130 Q96 106 93 62 Q88 82 74 84 Q66 76 60 78 Q54 76 46 84 Q32 82 27 62Z" },
    rala: { nome: "Barba rala", d: "M30 66 Q32 96 60 98 Q88 96 90 66 Q86 86 60 90 Q34 86 30 66Z", rala: true },
    bigodao: { nome: "Bigodão", d: "M60 73 Q50 66 41 72 Q35 76 30 71 Q34 82 46 78 Q55 75 60 74 Q65 75 74 78 Q86 82 90 71 Q85 76 79 72 Q70 66 60 73Z" },
  };

  // Máscaras vão por cima do rosto (as de olhos deixam os olhos à mostra).
  const vazado = (x) => `M${x - 8.6} 58 a8.6 8.6 0 1 0 17.2 0 a8.6 8.6 0 1 0 -17.2 0Z`;
  const MASCARAS = {
    nenhuma: { nome: "Nenhuma", d: "" },
    heroi: { nome: "Máscara de herói", d: `<path fill-rule="evenodd" d="M24 54 Q42 42 60 51 Q78 42 96 54 Q98 66 86 70 Q70 72 60 63 Q50 72 34 70 Q22 66 24 54Z ${vazado(44)} ${vazado(76)}" fill="#e53945" stroke="#9e1f2b" stroke-width="1.2"/>` },
    carnaval: { nome: "Máscara de carnaval", d: `<path fill-rule="evenodd" d="M22 54 Q42 40 60 50 Q78 40 98 54 Q100 68 86 71 Q70 73 60 63 Q50 73 34 71 Q20 68 22 54Z ${vazado(44)} ${vazado(76)}" fill="#7b3fe4" stroke="#ffd23f" stroke-width="2"/><path d="M96 50 Q112 26 104 10 Q102 30 92 46Z" fill="#ff5d8f"/><path d="M98 48 Q118 34 116 18 Q108 34 94 46Z" fill="#ffd23f"/>` },
    ninja: { nome: "Máscara ninja", cobreBoca: true, d: '<path d="M22 63 Q60 70 98 63 Q100 92 60 98 Q20 92 22 63Z" fill="#2b2f3a"/><path d="M22 63 Q60 70 98 63" stroke="#454b5c" stroke-width="2" fill="none"/>' },
    hospitalar: { nome: "Máscara hospitalar", cobreBoca: true, d: '<path d="M36 66 Q60 60 84 66 L82 86 Q60 94 38 86Z" fill="#cfe8ff" stroke="#9cc4e8" stroke-width="1.2"/><path d="M40 72 H80 M40 78 H80" stroke="#9cc4e8"/><path d="M36 68 L22 60 M84 68 L98 60" stroke="#e6edf5" stroke-width="1.6"/>' },
    gas: { nome: "Máscara de gás", cobreBoca: true, d: '<path d="M34 64 Q60 56 86 64 L82 90 Q60 98 38 90Z" fill="#3c4a3e"/><circle cx="60" cy="84" r="8" fill="#5e6e5f" stroke="#2a332b" stroke-width="2"/><path d="M54 84 H66 M56 80 H64 M56 88 H64" stroke="#2a332b" stroke-width="1.4"/>' },
  };

  // ------------------------------------------------------------------ pernas e pés
  // Calças cobrem a parte de baixo do corpo (abaixo da cintura, y≈117) e um pedaço das
  // pernas até o sapato. Saias ficam por fora do corpo.
  const pernas = (cor) => `<rect x="37" y="120" width="18" height="13" rx="4" fill="${cor}"/><rect x="65" y="120" width="18" height="13" rx="4" fill="${cor}"/>`;
  const CALCAS = {
    nenhuma: { nome: "Nenhuma" },
    jeans: { nome: "Calça jeans", cor: "#3f6fb5", pernas: true, d: (c) => `<path d="M60 120 V136" stroke="${tom(c, -0.3)}" stroke-width="1.2"/><path d="M40 120 Q46 124 52 120 M68 120 Q74 124 80 120" stroke="#f0b35a" stroke-width=".8" fill="none" stroke-dasharray="1.5 1"/>` },
    social: { nome: "Calça social", cor: "#2c3140", pernas: true, d: (c) => `<path d="M46 120 V134 M74 120 V134" stroke="${tom(c, 0.2)}" stroke-width=".8"/>` },
    bermuda: { nome: "Bermuda", cor: "#c79a5c", d: (c) => `<path d="M30 126 Q60 132 90 126" stroke="${tom(c, -0.25)}" stroke-width="1.4" fill="none"/><path d="M60 118 V130" stroke="${tom(c, -0.25)}" stroke-width="1"/>` },
    esporte: { nome: "Short esportivo", cor: "#1f2937", d: () => '<path d="M33 118 L40 133 M87 118 L80 133" stroke="#fff" stroke-width="2"/>' },
    legging: { nome: "Legging", cor: "#7b3fe4", pernas: true, d: () => "" },
    cargo: { nome: "Calça cargo", cor: "#6b7a4b", pernas: true, d: (c) => `<rect x="34" y="122" width="9" height="8" rx="1.5" fill="${tom(c, -0.15)}"/><rect x="77" y="122" width="9" height="8" rx="1.5" fill="${tom(c, -0.15)}"/>` },
    saia: { nome: "Saia", cor: "#e24a6b", saia: true, d: (c) => `<path d="M34 117 Q60 112 86 117 L95 135 Q60 141 25 135Z" fill="${c}"/><path d="M45 117 L41 137 M60 115 V139 M75 117 L79 137" stroke="${tom(c, -0.2)}" stroke-width="1.2"/>` },
    xadrez: { nome: "Saia xadrez", cor: "#2c4a8a", saia: true, d: (c) => `<path d="M34 117 Q60 112 86 117 L95 135 Q60 141 25 135Z" fill="${c}"/><path d="M30 124 H90 M28 130 H92 M44 117 L40 137 M60 115 V139 M76 117 L80 137" stroke="#e2483d" stroke-width="1.2" opacity=".85"/>` },
  };

  // Luvas: desenhadas na mão esquerda (ponta do braço) e espelhadas na direita.
  const luva = (cor, borda, punho, grande = 1, extra = "") => par(
    `<ellipse cx="30.4" cy="113.6" rx="${7.4 * grande}" ry="${6.8 * grande}" transform="rotate(22 30.4 113.6)" fill="${cor}" stroke="${borda}" stroke-width="1"/>` +
    `<ellipse cx="27.2" cy="111" rx="2.2" ry="3" transform="rotate(-30 27.2 111)" fill="${cor}" stroke="${borda}" stroke-width=".8"/>` +
    (punho ? `<ellipse cx="33.6" cy="106.6" rx="${6.4 * grande}" ry="2.6" transform="rotate(22 33.6 106.6)" fill="${punho}" stroke="${borda}" stroke-width=".8"/>` : "") + extra);
  const LUVAS = {
    nenhuma: { nome: "Nenhuma", d: "" },
    branca: { nome: "Luvas brancas", d: luva("#fbfbfb", "#c9ced8", "#fbfbfb", 1, '<path d="M29 113 l3 3 M31.5 111 l3 3" stroke="#c9ced8" stroke-width=".8"/>') },
    couro: { nome: "Luvas de couro", d: luva("#4a2f1b", "#2a1a0e", "#5c3a22") },
    inverno: { nome: "Luvas de lã", d: luva("#e2483d", "#a8342b", "#fbfbfb", 1, '<path d="M26 114 Q30 117 35 114" stroke="#fff" stroke-width="1.2" fill="none"/>') },
    boxe: { nome: "Luvas de boxe", d: luva("#d92b2b", "#8e1616", "#fbfbfb", 1.35, '<ellipse cx="28" cy="110" rx="3" ry="2" fill="#fff" opacity=".35"/>') },
    heroi: { nome: "Luvas de herói", d: luva("#e53945", "#9e1f2b", "#e53945", 1.1) },
    cirurgica: { nome: "Luvas cirúrgicas", d: luva("#9fd0ff", "#6aa8e0", null) },
    trabalho: { nome: "Luvas de trabalho", d: luva("#f2c94c", "#c9a028", "#8a5a2b") },
    gala: { nome: "Luvas de gala", d: luva("#ffffff", "#d9dce3", "#ffffff", 1, '<ellipse cx="35" cy="103" rx="5" ry="2.2" transform="rotate(22 35 103)" fill="#fff" stroke="#d9dce3" stroke-width=".6"/>') },
    robo: { nome: "Garras de robô", d: luva("#7d8ea3", "#4c5a6b", "#5fe3ff", 1.1) },
  };

  // Sapatos: desenhados no pé esquerdo e espelhados no direito.
  const pe = (d) => par(d);
  const CALCADOS = {
    nenhum: { nome: "Descalço" },
    tenis: { nome: "Tênis", d: pe('<path d="M35 136 Q34 127 45 126 Q55 126 57 132 Q58 137 53 137.5 H38 Q35 137.5 35 136Z" fill="#fbfbfb" stroke="#c9ced8" stroke-width=".8"/><path d="M36 135.6 H57" stroke="#e2483d" stroke-width="2"/><path d="M42 130 Q48 128 52 132" stroke="#3156c9" stroke-width="1.6" fill="none"/>') },
    botas: { nome: "Botas", d: pe('<path d="M37 137 V121 Q37 118 45 118 Q53 118 53 122 V129 Q58 131 57.5 135 Q57 137.5 53 137.5 H39 Q37 137.5 37 137Z" fill="#7a4d24" stroke="#4f3016" stroke-width=".9"/><path d="M37 124 H53" stroke="#4f3016" stroke-width="1.2"/>') },
    social: { nome: "Sapato social", d: pe('<path d="M35 136 Q35 128 45 128 Q54 128 57 133 Q58 137.5 53 137.5 H38 Q35 137.5 35 136Z" fill="#1d1d22"/><path d="M40 130 Q45 129 49 131" stroke="#fff" stroke-opacity=".35" stroke-width="1.2" fill="none"/>') },
    sandalia: { nome: "Sandália", aberto: true, d: pe('<ellipse cx="46" cy="137" rx="11" ry="2.4" fill="#8a5a2b"/><path d="M38 133 Q46 127 54 133 M42 136 Q46 130 50 136" stroke="#8a5a2b" stroke-width="1.8" fill="none"/>') },
    chinelo: { nome: "Chinelo", aberto: true, d: pe('<ellipse cx="46" cy="137" rx="11" ry="2.4" fill="#2fb171"/><path d="M40 136 L46 130 L52 136" stroke="#ffd23f" stroke-width="1.8" fill="none" stroke-linejoin="round"/>') },
    pantufa: { nome: "Pantufa", d: pe('<ellipse cx="46" cy="133" rx="11.5" ry="6" fill="#ffb3cf"/><ellipse cx="46" cy="137" rx="11" ry="2" fill="#f58db5"/><circle cx="40" cy="127" r="3" fill="#ffb3cf"/><circle cx="52" cy="127" r="3" fill="#ffb3cf"/>') },
    sapatilha: { nome: "Sapatilha", d: pe('<path d="M36 136 Q36 129 46 129 Q56 129 56 136 Q56 137.5 52 137.5 H40 Q36 137.5 36 136Z" fill="#e2483d"/><path d="M41 131 Q46 133 51 131" stroke="#fff" stroke-width="1" fill="none"/>') },
    galocha: { nome: "Galocha", d: pe('<path d="M37 137 V120 Q37 117 45 117 Q53 117 53 121 V129 Q58 131 57.5 135 Q57 137.5 53 137.5 H39 Q37 137.5 37 137Z" fill="#ffd23f" stroke="#d8a90f" stroke-width=".9"/>') },
  };

  // ------------------------------------------------------------------ roupas novas
  const capa = (cor) => `<path d="M34 92 Q60 98 86 92 L102 138 Q60 146 18 138Z" fill="${cor}"/><path d="M34 92 Q60 98 86 92 L90 102 Q60 108 30 102Z" fill="${tom(cor, -0.25)}"/>`;
  Object.assign(ROUPAS, {
    regata: { nome: "Regata", cor: "#f4f4f2", manga: null, tronco: (c) => fundo(c) + `<path d="M46 86 Q60 100 74 86" stroke="${tom(c, -0.2)}" stroke-width="2" fill="none"/>` },
    escolar: { nome: "Uniforme escolar", cor: "#fbfbfb", tronco: (c) => fundo(c) +
      `<path d="M58 90 h4 l1.6 3 l-1.6 14 l-2 2.6 l-2 -2.6 l-1.6 -14z" fill="#c8303a"/><path d="M60 110 V134" stroke="#e1e3e8" stroke-width="1"/>`,
      frente: () => '<path d="M46 86 L56 96 L60 90 L64 96 L74 86 Q60 84 46 86Z" fill="#fff" stroke="#e1e3e8"/>' },
    marinheiro: { nome: "Marinheiro", cor: "#fbfbfb", tronco: (c) => fundo(c) + '<path d="M30 126 H90" stroke="#2c4a8a" stroke-width="3"/>',
      frente: () => '<path d="M38 88 Q60 96 82 88 L84 100 Q72 98 60 110 Q48 98 36 100Z" fill="#2c4a8a"/><path d="M38 96 Q48 96 60 106 Q72 96 82 96" stroke="#fff" stroke-width="1.4" fill="none"/><g transform="translate(60 106)"><path d="M0 0 l-8 -4 v8z M0 0 l8 -4 v8z" fill="#e2483d"/><circle r="2.2" fill="#b8352c"/></g>' },
    ninja: { nome: "Roupa ninja", cor: "#2b2f3a", tronco: (c) => fundo(c) +
      `<path d="M44 86 L68 118 M76 86 L52 118" stroke="${tom(c, 0.2)}" stroke-width="3"/><rect x="28" y="114" width="64" height="6" fill="#c8303a"/><path d="M70 120 l6 10 l3 -2 l-5 -9z" fill="#c8303a"/>` },
    armadura: { nome: "Armadura", cor: "#a9b4c2", tronco: (c) => fundo(c) +
      `<path d="M30 100 Q60 108 90 100 M30 112 Q60 120 90 112 M30 124 Q60 132 90 124" stroke="${tom(c, -0.3)}" stroke-width="1.6" fill="none"/>` +
      `<path d="M60 92 l10 4 v8 q0 8 -10 12 q-10 -4 -10 -12 v-8z" fill="#3156c9" stroke="#ffd23f" stroke-width="1.4"/>` + estrela(60, 103, 3.2, "#ffd23f"),
      frente: (c) => `<ellipse cx="34" cy="96" rx="9" ry="6" fill="${tom(c, 0.15)}" stroke="${tom(c, -0.3)}"/><ellipse cx="86" cy="96" rx="9" ry="6" fill="${tom(c, 0.15)}" stroke="${tom(c, -0.3)}"/>` },
    heroi: { nome: "Traje de herói", cor: "#2e5bd8", costas: () => capa("#e53945"), tronco: (c) => fundo(c) +
      `<path d="M60 96 l12 6 l-12 16 l-12 -16z" fill="#ffd23f" stroke="#e53945" stroke-width="1.6"/><rect x="28" y="118" width="64" height="5" fill="#e53945"/>` },
    gala: { nome: "Vestido de gala", cor: "#b43dd9", manga: null, tronco: (c) => fundo(c) + `<path d="M48 88 Q60 96 72 88" stroke="${tom(c, 0.35)}" stroke-width="2" fill="none"/>` +
      [52, 60, 68].map((x, i) => `<circle cx="${x}" cy="${100 + i % 2 * 3}" r="1.3" fill="#fff" opacity=".8"/>`).join(""),
      frente: (c) => `<path d="M36 112 Q60 106 84 112 L100 140 Q60 146 20 140Z" fill="${c}"/><path d="M42 114 Q38 128 30 140 M60 110 V144 M78 114 Q82 128 90 140" stroke="${tom(c, 0.25)}" stroke-width="1.2" fill="none"/>` },
    jardineira: { nome: "Jardineira", cor: "#f2d16b", tronco: () => fundo() + '', frente: () =>
      '<path d="M44 104 H76 V118 H44Z" fill="#3f6fb5"/><path d="M44 104 L40 88 M76 104 L80 88" stroke="#3f6fb5" stroke-width="4"/><circle cx="46" cy="106" r="1.6" fill="#ffd23f"/><circle cx="74" cy="106" r="1.6" fill="#ffd23f"/><rect x="54" y="108" width="12" height="7" rx="1.5" fill="#355f9c"/>' },
    agasalho: { nome: "Agasalho esportivo", cor: "#e2483d", tronco: (c) => fundo(c) +
      '<path d="M60 86 V134" stroke="#fff" stroke-width="1.6"/><path d="M26 98 L40 134 M94 98 L80 134" stroke="#fff" stroke-width="2.4"/>',
      frente: (c) => `<path d="M46 86 Q60 92 74 86 L72 90 Q60 96 48 90Z" fill="${tom(c, -0.2)}"/>` },
    operario: { nome: "Colete de obra", cor: "#ff8a1a", tronco: (c) => fundo(c) +
      '<path d="M28 108 H92 M28 122 H92" stroke="#e8f0ff" stroke-width="4"/><path d="M60 86 V134" stroke="#c96c10" stroke-width="1.4"/>' },
    piloto: { nome: "Jaqueta de piloto", cor: "#5a3a22", tronco: (c) => fundo(c) +
      `<path d="M60 88 V134" stroke="${tom(c, -0.3)}" stroke-width="1.6"/>` + botoes(56, [100, 112], "#d4b483"),
      frente: () => '<path d="M40 92 Q60 102 80 92 Q78 85 60 85 Q42 85 40 92Z" fill="#f1e4cf"/>' },
    kimono: { nome: "Quimono de luta", cor: "#fbfbfb", tronco: (c) => fundo(c) +
      '<path d="M46 86 L66 112 M74 86 L58 100" stroke="#d9dce3" stroke-width="2"/><rect x="28" y="114" width="64" height="5" fill="#1d1d22"/><path d="M58 119 l-4 10 M62 119 l4 10" stroke="#1d1d22" stroke-width="3"/>' },
  });
  ROUPAS.mago.costas = () => capa("#3b2170");
  ROUPAS.realeza.costas = () => capa("#8e0f25");

  // Capacetes, máscaras de cabeça e tiaras.
  Object.assign(CHAPEUS, {
    moto: { nome: "Capacete de moto", d: '<path d="M16 60 Q14 6 60 6 Q106 6 104 60 L92 60 Q92 28 60 26 Q28 28 28 60Z" fill="#e53945" stroke="#9e1f2b" stroke-width="1.4"/><path d="M26 34 Q60 22 94 34 L96 42 Q60 30 24 42Z" fill="#1d1d22" opacity=".85"/><path d="M30 18 Q44 10 58 10" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".6"/>' },
    obra: { nome: "Capacete de obra", d: '<path d="M27 32 Q28 4 60 4 Q92 4 93 32Z" fill="#ffd23f" stroke="#d8a90f" stroke-width="1.2"/><ellipse cx="60" cy="32" rx="38" ry="5" fill="#f4c20d"/><path d="M60 4 V30" stroke="#d8a90f" stroke-width="3"/>' },
    viking: { nome: "Capacete viking", d: '<path d="M26 36 Q28 6 60 6 Q92 6 94 36Z" fill="#9aa6b8" stroke="#6b778a" stroke-width="1.2"/><rect x="24" y="30" width="72" height="7" rx="3" fill="#8a5a2b"/><path d="M28 28 Q8 22 12 0 Q18 18 32 20Z M92 28 Q112 22 108 0 Q102 18 88 20Z" fill="#f4ecd8" stroke="#c9b997" stroke-width="1"/>' },
    cavaleiro: { nome: "Elmo de cavaleiro", d: '<path d="M18 62 Q16 6 60 6 Q104 6 102 62 L90 62 Q90 30 60 28 Q30 30 30 62Z" fill="#b9c3cf" stroke="#7d8896" stroke-width="1.4"/><path d="M60 6 V28" stroke="#7d8896" stroke-width="2"/><path d="M60 6 Q70 -18 92 -14 Q76 -8 66 8Z" fill="#e53945"/>' },
    bombeiro: { nome: "Capacete de bombeiro", d: '<path d="M26 34 Q28 2 60 2 Q92 2 94 34Z" fill="#d92b2b"/><ellipse cx="60" cy="35" rx="44" ry="6" fill="#b51f1f"/><path d="M52 10 h16 v14 h-16z" fill="#ffd23f"/>' + estrela(60, 17, 4, "#d92b2b") },
    orelhas_gato: { nome: "Tiara de orelhas", d: '<path d="M26 34 Q60 10 94 34" stroke="#26262c" stroke-width="3.4" fill="none"/><path d="M30 30 L30 8 L46 22Z M90 30 L90 8 L74 22Z" fill="#26262c"/><path d="M33 26 L33.5 14 L42 22Z M87 26 L86.5 14 L78 22Z" fill="#ff8fb8"/>' },
    faixa: { nome: "Faixa ninja", d: '<path d="M22 34 Q60 22 98 34 L98 42 Q60 30 22 42Z" fill="#c8303a"/><rect x="52" y="28" width="16" height="9" rx="1.5" fill="#c9ced8"/><path d="M98 38 Q110 44 114 58 M98 40 Q106 50 106 64" stroke="#c8303a" stroke-width="3.4" fill="none"/>' },
    tiara: { nome: "Tiara", d: '<path d="M30 30 Q60 14 90 30" stroke="#ffd23f" stroke-width="3" fill="none"/><path d="M48 22 L52 12 L56 20 L60 8 L64 20 L68 12 L72 22" fill="#ffd23f" stroke="#c9901a" stroke-width=".8"/><circle cx="60" cy="16" r="2.4" fill="#5fd4ff"/>' },
  });

  // ------------------------------------------------------------------ seres fantásticos
  // Ganchos extras de espécie: asas e atras (atrás do corpo), nuca (atrás da cabeça),
  // cintura (cobre a parte de baixo do corpo: cauda de sereia, peito de cavalo, espiral),
  // semPes (não desenha pés nem calça/sapato), ciclope (um olho só), iris, corExtra.
  const orelhaPontuda = (p) => par(`<path d="M25 50 Q10 36 1 24 Q6 48 23 66Z" fill="${p.pelo}" ${p.contorno} stroke-linejoin="round"/><path d="M21 52 Q11 42 6 33" stroke="${tom(p.cor, -0.2)}" stroke-width="1.2" fill="none"/>`);
  const orelhaHumana = ESPECIES.humano.orelhas;
  const asasMorcego = (p) => par(`<path d="M44 100 Q26 74 0 60 Q6 72 2 82 Q12 80 12 92 Q22 88 24 100 Q32 98 38 108Z" fill="${p.extra}" stroke="${tom(p.extraCor, -0.35)}" stroke-width="1.2" stroke-linejoin="round"/>` +
    `<path d="M42 102 L4 64 M40 104 L10 86 M40 106 L22 96" stroke="${tom(p.extraCor, -0.35)}" stroke-width="1.2" fill="none" opacity=".7"/>`);
  const asasFada = (p) => par(`<path d="M50 100 Q18 50 4 74 Q-2 96 46 106Z" fill="${p.extraCor}" fill-opacity=".45" stroke="${tom(p.extraCor, 0.3)}" stroke-width="1.2"/>` +
    `<path d="M48 108 Q16 114 18 130 Q28 138 50 114Z" fill="${p.extraCor}" fill-opacity=".4" stroke="${tom(p.extraCor, 0.3)}" stroke-width="1.2"/>` +
    `<path d="M46 102 Q24 80 14 76 M46 110 Q30 118 24 126" stroke="#fff" stroke-opacity=".6" stroke-width=".9" fill="none"/>`) +
    estrela(6, 66, 2.2, "#fff6c2") + estrela(112, 120, 1.8, "#fff6c2");
  const escamas = (cor, linhas) => linhas.map(([x, y, n]) => Array.from({ length: n }, (_, i) =>
    `<path d="M${x + i * 7} ${y} q3.5 4 7 0" stroke="${cor}" stroke-width="1" fill="none" opacity=".55"/>`).join("")).join("");
  const casco = (x, y) => `<rect x="${x - 5}" y="${y}" width="10" height="12" rx="3" fill="url(#extra-UID)"/><rect x="${x - 5.6}" y="${y + 9}" width="11.2" height="4.4" rx="1.6" fill="#3a2a1e"/>`;
  Object.assign(ESPECIES, {
    dragao: { nome: "Dragão", cor: "#4caf6a", corExtra: "#2f7d4f", iris: ["#ffe27a", "#d77a12"],
      orelhas: (p) => par(`<path d="M38 26 Q30 4 20 -8 Q36 -2 46 20Z" fill="#f4ecd8" stroke="#c9b997" stroke-width="1"/><path d="M22 48 L6 36 L13 52 L4 60 L22 60Z" fill="${p.extra}" ${p.contorno}/>`),
      testa: (p) => `<path d="M53 22 L60 9 L67 22Z M47 26 L50 17 L55 24Z M65 24 L70 17 L73 26Z" fill="${p.extra}"/>`,
      focinho: (p) => `<ellipse cx="60" cy="74" rx="19" ry="13" fill="${tom(p.cor, 0.38)}"/>`,
      nariz: '<ellipse cx="55" cy="68" rx="1.8" ry="1.3" fill="#1d3a26"/><ellipse cx="65" cy="68" rx="1.8" ry="1.3" fill="#1d3a26"/>',
      barriga: (p) => `<ellipse cx="60" cy="115" rx="17" ry="15" fill="${tom(p.cor, 0.4)}"/><path d="M45 108 H75 M44 114 H76 M45 120 H75 M48 126 H72" stroke="${tom(p.cor, 0.1)}" stroke-width="1.2"/>`,
      asas: asasMorcego,
      cauda: (p) => `<path d="M84 124 Q114 134 116 106 Q118 94 110 90 Q112 106 100 112 Q92 118 84 116Z" fill="${p.pelo}" ${p.contorno}/><path d="M110 90 L120 84 L116 96Z M114 104 L124 102 L117 110Z M104 118 L110 126 L100 122Z" fill="${p.extra}"/>` },
    serpente: { nome: "Dragão serpente", cor: "#d94a3d", corExtra: "#ffd23f", iris: ["#fff3a3", "#c98a12"], semPes: true,
      nuca: (p) => `<path d="${Array.from({ length: 19 }, (_, i) => { const a = Math.PI * (0.95 + i * 1.1 / 18), r = i % 2 ? 52 : 42; return `${i ? "L" : "M"}${(60 + Math.cos(a) * r * 1.1).toFixed(1)} ${(58 + Math.sin(a) * r).toFixed(1)}`; }).join(" ")} Z" fill="${p.extraCor}" stroke="${tom(p.extraCor, -0.3)}" stroke-width="1.2"/>`,
      orelhas: () => par('<path d="M38 24 Q32 8 26 -8 M31 8 Q22 6 17 -1 M34 16 Q42 8 42 0" stroke="#e8c66a" stroke-width="3.6" fill="none" stroke-linecap="round"/>'),
      focinho: (p) => `<ellipse cx="60" cy="74" rx="20" ry="14" fill="${tom(p.cor, 0.35)}"/>`,
      nariz: '<ellipse cx="54" cy="67" rx="2" ry="1.4" fill="#5a1a14"/><ellipse cx="66" cy="67" rx="2" ry="1.4" fill="#5a1a14"/><g stroke="#e8c66a" stroke-width="1.8" fill="none" stroke-linecap="round"><path d="M50 70 Q30 70 22 82 Q16 92 8 88"/><path d="M70 70 Q90 70 98 82 Q104 92 112 88"/></g>',
      barriga: (p) => `<ellipse cx="60" cy="115" rx="15" ry="15" fill="${p.extraCor}" opacity=".85"/><path d="M47 108 H73 M46 114 H74 M47 120 H73" stroke="${tom(p.extraCor, -0.3)}" stroke-width="1"/>`,
      cintura: (p) => `<path d="M36 120 Q16 140 50 141 Q86 142 96 124 Q104 108 114 104" stroke="${p.pelo}" stroke-width="16" fill="none" stroke-linecap="round"/>` +
        `<path d="M36 124 Q22 138 50 137 Q82 138 92 122 Q100 108 112 104" stroke="${p.extraCor}" stroke-width="5" fill="none" stroke-dasharray="4 2.4" opacity=".9"/>` +
        `<path d="M113 104 L120 90 L120 104 L126 110 L114 112Z" fill="${p.extraCor}" stroke="${tom(p.extraCor, -0.3)}" stroke-width="1"/>` +
        `<path d="M58 134 l3 -6 l3 6 M74 132 l3 -6 l3 5 M88 126 l4 -5 l1 6" fill="${p.extraCor}"/>` },
    elfo: { nome: "Elfo", cor: "#f3d3b8", humano: true, olhosPadrao: "anime", iris: ["#4fc48a", "#123d24"], orelhas: orelhaPontuda, nariz: ESPECIES.humano.nariz },
    fada: { nome: "Fada", cor: "#f8dcc8", humano: true, olhosPadrao: "anime", corExtra: "#9fe6ff", iris: ["#ff8fd0", "#5a1a46"],
      orelhas: orelhaPontuda, nariz: ESPECIES.humano.nariz, asas: asasFada },
    anao: { nome: "Anão", cor: "#e9b394", humano: true, olhosPadrao: "redondos", barbaPadrao: "cheia",
      orelhas: orelhaHumana, nariz: '<ellipse cx="60" cy="68" rx="6.4" ry="5.2" fill="#d98f78"/><ellipse cx="58" cy="66" rx="2" ry="1.3" fill="#fff" opacity=".5"/>' },
    sereia: { nome: "Sereia / tritão", cor: "#f6d2b8", humano: true, olhosPadrao: "anime", corExtra: "#2bb5a8", semPes: true,
      orelhas: orelhaHumana, nariz: ESPECIES.humano.nariz, iris: ["#3fd0d4", "#0b3a46"],
      cintura: (p) => `<path d="M30 114 Q60 124 90 114 Q94 132 78 138 Q70 141 72 132 Q66 140 54 138 Q32 134 30 114Z" fill="${p.extra}" stroke="${tom(p.extraCor, -0.35)}" stroke-width="1.2"/>` +
        escamas(tom(p.extraCor, -0.4), [[36, 120, 7], [40, 127, 6], [50, 133, 3]]) +
        `<path d="M74 134 Q92 120 110 126 Q98 132 100 142 Q88 134 74 138Z" fill="${tom(p.extraCor, 0.15)}" stroke="${tom(p.extraCor, -0.35)}" stroke-width="1.2"/>` +
        `<path d="M80 134 Q94 128 104 128 M80 136 Q92 136 98 140" stroke="#fff" stroke-opacity=".5" stroke-width=".9" fill="none"/>` },
    centauro: { nome: "Centauro", cor: "#efc6a4", humano: true, olhosPadrao: "anime", corExtra: "#8a5a3b", semPes: true,
      orelhas: orelhaHumana, nariz: ESPECIES.humano.nariz,
      atras: (p) => `<path d="M112 104 Q128 110 124 140 Q118 130 112 136 Q116 122 106 114Z" fill="${tom(p.extraCor, -0.35)}"/>` +
        casco(100, 124) + casco(112, 122) +
        `<ellipse cx="88" cy="114" rx="30" ry="17" fill="${p.extra}" stroke="${tom(p.extraCor, -0.35)}" stroke-width="1.2"/><path d="M70 104 Q90 98 110 106" stroke="#fff" stroke-opacity=".25" stroke-width="2" fill="none"/>`,
      cintura: (p) => `<ellipse cx="60" cy="126" rx="30.5" ry="11" fill="${p.extra}" stroke="${tom(p.extraCor, -0.35)}" stroke-width="1.2"/>` +
        casco(48, 128) + casco(70, 128) },
    ciclope: { nome: "Ciclope", cor: "#a9cdb4", humano: true, ciclope: true, olhosPadrao: "redondos", iris: ["#ff9a3d", "#6a1e06"],
      orelhas: orelhaHumana, testa: () => '<path d="M55 24 Q60 6 65 24Z" fill="#f4ecd8" stroke="#c9b997" stroke-width="1"/>',
      nariz: '<path d="M57 70 Q60 67 63 70" stroke="#6f9a7c" stroke-width="1.6" fill="none" stroke-linecap="round"/>' },
  });

  // ------------------------------------------------------------------ roupas épicas
  const runa = (x, y, cor) => `<path d="M${x} ${y - 4} v8 M${x - 3} ${y - 2} l3 2 l3 -2" stroke="${cor}" stroke-width="1.2" fill="none" stroke-linecap="round"/>`;
  const neon = (cor) => `stroke="${cor}" stroke-width="1.8" fill="none" stroke-linecap="round" filter="url(#brilho-UID)"`;
  Object.assign(ROUPAS, {
    streetwear: { nome: "Jaqueta urbana", cor: "#3b5f45", tronco: (c) => fundo(c) +
      `<path d="M60 86 V134" stroke="${tom(c, -0.35)}" stroke-width="1.6"/><rect x="66" y="98" width="12" height="9" rx="2" fill="#ff8a1a"/><path d="M28 128 H92" stroke="${tom(c, -0.25)}" stroke-width="4"/>`,
      frente: () => '<path d="M44 88 Q60 96 76 88 L74 92 Q60 100 46 92Z" fill="#e8e4dc"/>' },
    rock: { nome: "Jaqueta de couro", cor: "#1d1d22", tronco: (c) => fundo(c) +
      `<path d="M50 86 L70 134" stroke="#c9ced8" stroke-width="1.4"/><path d="M48 86 L42 104 L52 100 M72 86 L78 104 L68 100" stroke="${tom(c, 0.3)}" stroke-width="1.6" fill="none"/>` +
      [[38, 112], [82, 112], [40, 120]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="1.4" fill="#c9ced8"/>`).join("") },
    cota: { nome: "Cota de malha", cor: "#9aa6b8", tronco: (c) => fundo(c) +
      Array.from({ length: 6 }, (_, i) => `<path d="M24 ${96 + i * 6} ${Array.from({ length: 12 }, () => "q3 3 6 0").join(" ")}" stroke="${tom(c, -0.3)}" stroke-width=".8" fill="none"/>`).join("") +
      '<path d="M44 90 H76 L74 132 H46Z" fill="#2c4a8a"/><path d="M60 98 V122 M52 108 H68" stroke="#ffd23f" stroke-width="3"/><rect x="28" y="118" width="64" height="5" fill="#5a3a22"/><rect x="56" y="117" width="8" height="7" rx="1" fill="#ffd23f"/>' },
    paladino: { nome: "Armadura dourada", cor: "#e9c46a", costas: () => capa("#f4f1ec"), tronco: (c) => fundo(c) +
      `<path d="M30 102 Q60 110 90 102 M30 116 Q60 124 90 116" stroke="${tom(c, -0.35)}" stroke-width="1.6" fill="none"/>` +
      `<path d="M60 90 l12 6 v10 q0 10 -12 15 q-12 -5 -12 -15 v-10z" fill="#f4f1ec" stroke="${tom(c, -0.35)}" stroke-width="1.4"/><path d="M60 95 V116 M52 103 H68" stroke="#c8303a" stroke-width="3"/>`,
      frente: (c) => `<path d="M24 98 Q34 86 44 94 L40 104 Q32 100 26 106Z M96 98 Q86 86 76 94 L80 104 Q88 100 94 106Z" fill="${tom(c, 0.15)}" stroke="${tom(c, -0.35)}" stroke-width="1"/>` },
    princesa: { nome: "Vestido medieval", cor: "#7a3fb8", tronco: (c) => fundo(c) +
      `<path d="M50 92 L60 118 L70 92" stroke="#ffd23f" stroke-width="1.4" fill="none"/><path d="M52 98 L68 98 M54 104 L66 104 M56 110 L64 110" stroke="#ffd23f" stroke-width="1"/>`,
      frente: (c) => `<path d="M34 114 Q60 108 86 114 L102 140 Q60 146 18 140Z" fill="${c}"/><path d="M30 132 Q60 140 90 132" stroke="#ffd23f" stroke-width="1.6" fill="none"/>` +
        `<ellipse cx="34" cy="96" rx="8" ry="6" fill="${tom(c, 0.2)}"/><ellipse cx="86" cy="96" rx="8" ry="6" fill="${tom(c, 0.2)}"/>` },
    tunica: { nome: "Túnica de arqueiro", cor: "#3f7a3a", costas: () => capa("#2c5a2a"), tronco: (c) => fundo(c) +
      `<path d="M48 86 L60 100 L72 86" stroke="${tom(c, -0.3)}" stroke-width="2" fill="none"/><rect x="28" y="116" width="64" height="5" fill="#6b4423"/><path d="M36 92 L78 124" stroke="#6b4423" stroke-width="3"/>` },
    anao: { nome: "Couraça de anão", cor: "#8a6a4a", tronco: (c) => fundo(c) +
      `<path d="M34 94 H86 V112 H34Z" fill="${tom(c, -0.15)}"/><path d="M44 94 V112 M60 94 V112 M76 94 V112" stroke="${tom(c, -0.4)}" stroke-width="1"/>` +
      '<rect x="28" y="114" width="64" height="9" rx="2" fill="#3a2a1e"/><rect x="53" y="113" width="14" height="11" rx="2" fill="#e8c66a" stroke="#9a7a2a"/>' },
    cyber: { nome: "Traje cyber", cor: "#16161f", tronco: (c) => fundo(c) +
      `<path d="M38 92 L52 108 L52 134 M82 92 L68 108 L68 134 M30 118 H52 M68 118 H90" ${neon("#39f0ff")}/><circle cx="60" cy="104" r="4" fill="#ff3df0" filter="url(#brilho-UID)"/>` },
    mech: { nome: "Armadura futurista", cor: "#e8edf4", tronco: (c) => fundo(c) +
      `<path d="M30 104 L44 98 V128 M90 104 L76 98 V128" stroke="${tom(c, -0.3)}" stroke-width="1.4" fill="none"/><path d="M48 96 H72 L68 120 H52Z" fill="#2a3448"/>` +
      `<circle cx="60" cy="106" r="6" fill="#5fe3ff" filter="url(#brilho-UID)"/><circle cx="60" cy="106" r="2.6" fill="#fff"/><path d="M30 126 H90" stroke="#3156c9" stroke-width="3"/>`,
      frente: (c) => `<rect x="22" y="92" width="18" height="12" rx="5" fill="${c}" stroke="${tom(c, -0.3)}"/><rect x="80" y="92" width="18" height="12" rx="5" fill="${c}" stroke="${tom(c, -0.3)}"/><path d="M26 98 H36 M84 98 H94" stroke="#3156c9" stroke-width="2"/>` },
    espacial: { nome: "Traje espacial neon", cor: "#c9d2df", tronco: (c) => fundo(c) +
      `<path d="M60 88 V134" stroke="${tom(c, -0.3)}" stroke-width="1.4"/><path d="M28 112 H92" ${neon("#b26bff")}/><rect x="64" y="96" width="14" height="10" rx="2" fill="#2a3448"/><circle cx="68" cy="101" r="1.6" fill="#39ff88"/><circle cx="74" cy="101" r="1.6" fill="#ff3d6e"/>` },
    druida: { nome: "Manto de druida", cor: "#6b5a3a", tronco: (c) => fundo(c) +
      `<path d="M60 86 V134" stroke="${tom(c, -0.3)}" stroke-width="1.4"/><rect x="28" y="116" width="64" height="4" fill="#3f7a3a"/>` +
      [[40, 98, -30], [80, 98, 30], [46, 126, -10], [76, 128, 20]].map(([x, y, r]) => `<path d="M${x} ${y} q5 -6 10 0 q-5 6 -10 0z" transform="rotate(${r} ${x} ${y})" fill="#4caf50"/>`).join(""),
      frente: () => '<path d="M40 90 Q60 100 80 90 L82 96 Q60 108 38 96Z" fill="#3f7a3a"/>' },
    sombrio: { nome: "Manto sombrio", cor: "#2a1d3a", costas: () => capa("#1a1024"), tronco: (c) => fundo(c) +
      `<path d="M50 86 L60 134 L70 86" fill="${tom(c, -0.25)}"/>` + runa(42, 106, "#b26bff") + runa(78, 106, "#b26bff") + runa(60, 122, "#b26bff") },
    sacerdotisa: { nome: "Vestido de sacerdotisa", cor: "#f6f2ea", manga: null, tronco: (c) => fundo(c) +
      '<path d="M44 88 Q60 100 76 88" stroke="#e8c66a" stroke-width="3" fill="none"/>' + estrela(60, 106, 4, "#e8c66a"),
      frente: (c) => `<path d="M34 114 Q60 108 86 114 L100 140 Q60 146 20 140Z" fill="${c}"/><path d="M26 134 Q60 142 94 134" stroke="#e8c66a" stroke-width="2" fill="none"/>` },
    fada: { nome: "Vestido de pétalas", cor: "#ff9ccf", manga: null, tronco: (c) => fundo(c) + `<path d="M46 88 Q60 98 74 88" stroke="${tom(c, 0.3)}" stroke-width="2" fill="none"/>`,
      frente: (c) => [30, 44, 60, 76, 90].map((x, i) => `<path d="M60 114 Q${x - 14} ${126} ${x} ${140} Q${x + 8} ${128} 60 114Z" fill="${i % 2 ? tom(c, 0.2) : c}" stroke="${tom(c, -0.15)}" stroke-width=".8"/>`).join("") },
    elfico: { nome: "Manto élfico", cor: "#5f8f7a", costas: () => capa("#c9d6cf"), tronco: (c) => fundo(c) +
      `<path d="M48 86 Q60 112 72 86" stroke="#d9c27a" stroke-width="2" fill="none"/><path d="M60 112 q-6 -10 0 -16 q6 6 0 16z" fill="#d9c27a"/><rect x="28" y="118" width="64" height="4" fill="#d9c27a"/>` },
    noel: { nome: "Roupa de Noel", cor: "#d62828", tronco: (c) => fundo(c) +
      '<path d="M60 86 V134" stroke="#fbfbfb" stroke-width="6"/><rect x="26" y="114" width="68" height="8" fill="#1d1d22"/><rect x="53" y="112" width="14" height="12" rx="2" fill="none" stroke="#ffd23f" stroke-width="2.4"/>',
      frente: () => '<path d="M40 90 Q60 100 80 90 Q78 84 60 84 Q42 84 40 90Z" fill="#fbfbfb"/>' },
    conchas: { nome: "Top de conchas", cor: "#ff9a8a", manga: null, tronco: (c) => [46, 74].map((x) =>
      `<path d="M${x - 9} 104 Q${x} 90 ${x + 9} 104Z" fill="${c}" stroke="${tom(c, -0.3)}" stroke-width="1"/><path d="M${x} 104 V94 M${x - 4} 104 L${x - 2} 95 M${x + 4} 104 L${x + 2} 95" stroke="${tom(c, -0.3)}" stroke-width=".8"/>`).join("") +
      '<path d="M37 104 Q60 100 83 104" stroke="#ffd7cf" stroke-width="1.4" fill="none"/>' },
  });

  Object.assign(CHAPEUS, {
    noel: { nome: "Gorro de Noel", d: '<path d="M26 34 Q30 4 62 4 Q92 6 106 34 Q100 50 92 34 Q86 20 80 30Z" fill="#d62828"/><rect x="22" y="28" width="74" height="11" rx="5.5" fill="#fbfbfb"/><circle cx="104" cy="42" r="7" fill="#fbfbfb"/>' },
    capuz: { nome: "Capuz", d: '<path fill-rule="evenodd" d="M10 84 Q6 4 60 2 Q114 4 110 84 Q104 96 92 92 Q100 66 94 46 Q84 24 60 24 Q36 24 26 46 Q20 66 28 92 Q16 96 10 84Z" fill="#2c5a2a" stroke="#1f4120" stroke-width="1.2"/><path d="M60 2 Q50 -10 40 -14 Q56 -2 60 2Z" fill="#2c5a2a"/>' },
    elmo_dourado: { nome: "Elmo dourado", d: '<path d="M18 62 Q16 6 60 6 Q104 6 102 62 L90 62 Q90 30 60 28 Q30 30 30 62Z" fill="#e9c46a" stroke="#a8802a" stroke-width="1.4"/><path d="M18 36 Q0 20 4 4 Q12 22 24 26Z M102 36 Q120 20 116 4 Q108 22 96 26Z" fill="#f4f1ec" stroke="#c9b997"/><path d="M60 6 V28" stroke="#a8802a" stroke-width="2"/>' + estrela(60, 18, 4, "#c8303a") },
    elmo_anao: { nome: "Elmo de anão", d: '<path d="M22 40 Q22 4 60 4 Q98 4 98 40Z" fill="#9aa6b8" stroke="#6b778a" stroke-width="1.2"/><rect x="20" y="34" width="80" height="8" rx="3" fill="#8a6a4a"/><path d="M60 4 V36" stroke="#6b778a" stroke-width="4"/><path d="M24 30 Q10 26 12 12 Q18 22 28 24Z M96 30 Q110 26 108 12 Q102 22 92 24Z" fill="#f4ecd8"/>' },
    bruxa: { nome: "Chapéu de bruxa", d: '<ellipse cx="60" cy="28" rx="46" ry="8" fill="#1d1024"/><path d="M34 28 Q48 -6 58 -20 Q64 -34 82 -28 Q68 -20 74 0 L86 28Z" fill="#2a1d3a"/><path d="M36 22 Q60 28 84 22 L85 27 Q60 33 35 27Z" fill="#b26bff"/>' },
    folhas: { nome: "Coroa de folhas", d: [[30, 30, -50], [38, 20, -35], [48, 14, -15], [60, 12, 0], [72, 14, 15], [82, 20, 35], [90, 30, 50]].map(([x, y, r]) =>
      `<path d="M${x} ${y} q4 -8 0 -14 q-4 6 0 14z" transform="rotate(${r} ${x} ${y})" fill="#6fbf73" stroke="#3f7a3a" stroke-width=".8"/>`).join("") + '<path d="M28 32 Q60 8 92 32" stroke="#d9c27a" stroke-width="2" fill="none"/>' },
    diadema: { nome: "Diadema místico", d: '<path d="M26 34 Q60 16 94 34" stroke="#e8c66a" stroke-width="3" fill="none"/><path d="M60 16 l7 9 l-7 9 l-7 -9z" fill="#b26bff" stroke="#e8c66a" stroke-width="1.4"/><circle cx="58" cy="22" r="1.4" fill="#fff"/>' },
    chifres: { nome: "Chifres", d: '<path d="M34 28 Q20 12 24 -6 Q30 12 44 20Z M86 28 Q100 12 96 -6 Q90 12 76 20Z" fill="#3a2a2a" stroke="#1d1414" stroke-width="1"/>' },
    neon: { nome: "Auréola neon", d: '<ellipse cx="60" cy="2" rx="26" ry="6" fill="none" stroke="#39f0ff" stroke-width="3" filter="url(#brilho-UID)"/><path d="M22 40 Q24 14 60 12 Q96 14 98 40" stroke="#2a3448" stroke-width="4" fill="none"/><rect x="92" y="34" width="10" height="16" rx="3" fill="#2a3448"/><circle cx="97" cy="42" r="2" fill="#39f0ff"/>' },
  });

  Object.assign(ROSTOS, {
    aviador: { nome: "Óculos aviador", d: '<g fill="#3a3f4a" fill-opacity=".85" stroke="#c9a028" stroke-width="1.6"><path d="M32 52 H55 Q56 66 44 67 Q32 66 32 52Z"/><path d="M65 52 H88 Q88 66 76 67 Q64 66 65 52Z"/></g><path d="M55 54 Q60 51 65 54" stroke="#c9a028" stroke-width="1.6" fill="none"/><path d="M36 55 l5 -1" stroke="#fff" stroke-width="1.4" opacity=".5"/>' },
    visor: { nome: "Visor futurista", d: '<path d="M22 50 Q60 42 98 50 L96 64 Q60 58 24 64Z" fill="#39f0ff" fill-opacity=".55" stroke="#1b8fa8" stroke-width="1.6" filter="url(#brilho-UID)"/><path d="M30 54 H90" stroke="#fff" stroke-width="1" opacity=".7"/>' },
    steampunk: { nome: "Óculos steampunk", d: [44, 76].map((x) => `<circle cx="${x}" cy="58" r="11" fill="rgba(255,190,90,.3)" stroke="#8a5a2b" stroke-width="3.4"/><circle cx="${x}" cy="58" r="13" fill="none" stroke="#c9a028" stroke-width="1"/>`).join("") + '<path d="M55 58 H65" stroke="#8a5a2b" stroke-width="3"/><path d="M20 56 H31 M89 56 H100" stroke="#5a3a22" stroke-width="3"/>' },
    gatinho: { nome: "Óculos gatinho", d: [44, 76].map((x) => `<path d="M${x - 11} ${52 + (x < 60 ? -4 : 0)} Q${x} 50 ${x + 11} ${52 + (x < 60 ? 0 : -4)} Q${x + 10} 66 ${x} 66 Q${x - 10} 66 ${x - 11} ${52 + (x < 60 ? -4 : 0)}Z" fill="rgba(255,180,220,.2)" stroke="#b81d6a" stroke-width="2"/>`).join("") + '<path d="M55 56 Q60 54 65 56" stroke="#b81d6a" stroke-width="2" fill="none"/>' },
    estrela: { nome: "Óculos de estrela", d: estrela(44, 58, 12, "#ffd23f") + estrela(76, 58, 12, "#ffd23f") + '<path d="M55 57 H65" stroke="#c9901a" stroke-width="2"/>' },
    tapa_olho: { nome: "Tapa-olho", d: '<path d="M22 44 L98 68" stroke="#1d1d22" stroke-width="1.8"/><ellipse cx="76" cy="60" rx="10" ry="9" fill="#1d1d22"/>' },
    pintura: { nome: "Pintura de guerra", d: '<g fill="#3156c9" opacity=".75"><path d="M28 66 l14 -3 l-14 7z M92 66 l-14 -3 l14 7z"/><path d="M58 36 h4 v8 h-4z"/></g>' },
    runas: { nome: "Marcas místicas", d: '<g stroke="#b26bff" stroke-width="1.4" fill="none" stroke-linecap="round" filter="url(#brilho-UID)"><path d="M60 35 v9 M55 38 l5 3 l5 -3"/><path d="M30 68 q4 4 8 0 M82 68 q4 4 8 0"/></g>' },
  });

  Object.assign(CALCAS, {
    malha: { nome: "Malha medieval", cor: "#8792a4", pernas: true, d: (c) => Array.from({ length: 3 }, (_, i) => `<path d="M24 ${121 + i * 5} ${Array.from({ length: 12 }, () => "q3 3 6 0").join(" ")}" stroke="${tom(c, -0.3)}" stroke-width=".8" fill="none"/>`).join("") },
    neon: { nome: "Calça neon", cor: "#1b1d2a", pernas: true, d: () => `<path d="M40 118 V136 M80 118 V136" ${neon("#39f0ff")}/>` },
    vermelha: { nome: "Calça de veludo", cor: "#c62020", pernas: true, d: (c) => `<path d="M60 120 V136" stroke="${tom(c, -0.3)}" stroke-width="1"/>` },
    couro: { nome: "Calça de couro", cor: "#26262c", pernas: true, d: () => '<path d="M40 122 Q44 120 48 122 M72 122 Q76 120 80 122" stroke="#c9ced8" stroke-width=".8" fill="none"/>' },
  });

  Object.assign(CALCADOS, {
    medieval: { nome: "Botas medievais", d: pe('<path d="M37 137 V122 Q37 119 45 119 Q53 119 53 123 V129 Q58 131 57.5 135 Q57 137.5 53 137.5 H39 Q37 137.5 37 137Z" fill="#6b4423" stroke="#3f2914" stroke-width=".9"/><path d="M35 120 Q45 126 55 120 L55 124 Q45 130 35 124Z" fill="#8a5a2b"/>') },
    armadura: { nome: "Botas de armadura", d: pe('<path d="M37 137 V120 Q37 117 45 117 Q53 117 53 121 V129 Q58 131 57.5 135 Q57 137.5 53 137.5 H39 Q37 137.5 37 137Z" fill="#b9c3cf" stroke="#7d8896" stroke-width="1"/><path d="M37 124 H53 M37 130 H55" stroke="#7d8896" stroke-width="1"/>') },
    futurista: { nome: "Botas futuristas", d: pe('<path d="M36 137 V121 Q36 118 45 118 Q54 118 54 122 V129 Q59 131 58.5 135 Q58 137.5 54 137.5 H38 Q36 137.5 36 137Z" fill="#e8edf4" stroke="#9aa6b8" stroke-width=".9"/><path d="M36 133 H58" stroke="#39f0ff" stroke-width="2"/>') },
    botas_pretas: { nome: "Botas pretas", d: pe('<path d="M37 137 V121 Q37 118 45 118 Q53 118 53 122 V129 Q58 131 57.5 135 Q57 137.5 53 137.5 H39 Q37 137.5 37 137Z" fill="#1d1d22" stroke="#000" stroke-width=".9"/><path d="M37 122 H53" stroke="#fbfbfb" stroke-width="2.6"/>') },
  });

  Object.assign(LUVAS, {
    manopla: { nome: "Manoplas de armadura", d: luva("#b9c3cf", "#7d8896", "#9aa6b8", 1.15, '<path d="M26 113 l8 3 M27 116 l7 2" stroke="#7d8896" stroke-width=".8"/>') },
    dourada: { nome: "Manoplas douradas", d: luva("#e9c46a", "#a8802a", "#f4f1ec", 1.15) },
    neon: { nome: "Luvas neon", d: luva("#16161f", "#39f0ff", "#39f0ff", 1.05) },
    mistica: { nome: "Luvas místicas", d: luva("#4b2a8a", "#2a1d3a", "#b26bff", 1, '<circle cx="30" cy="114" r="1.6" fill="#e9d3ff"/>') },
  });

  // ------------------------------------------------------------------ na mão
  // Itens seguros pela mão direita (origem = punho, lâmina para cima) e, às vezes, a esquerda.
  const mao = (d) => `<g transform="translate(91 114) rotate(28)">${d}</g>`;
  const outraMao = (d) => `<g transform="translate(28 116)">${d}</g>`;
  const lamina = (comp, larg, cor, borda) => `<path d="M${-larg} -3 V${-comp} L0 ${-comp - 7} L${larg} ${-comp} V-3Z" fill="${cor}" stroke="${borda}" stroke-width="1"/><path d="M0 -5 V${-comp - 2}" stroke="#fff" stroke-opacity=".6" stroke-width="1"/>`;
  const cabo = (cor, guarda) => `<rect x="-9" y="-4" width="18" height="4.4" rx="2" fill="${guarda}"/><rect x="-2" y="0" width="4" height="10" rx="1" fill="${cor}"/><circle cy="11.4" r="2.6" fill="${guarda}"/>`;
  const escudo = '<path d="M-12 -14 H12 V0 Q12 12 0 18 Q-12 12 -12 0Z" fill="#2c4a8a" stroke="#c9ced8" stroke-width="2"/><path d="M0 -10 V12 M-8 -2 H8" stroke="#ffd23f" stroke-width="3"/>';
  const MAOS = {
    nenhum: { nome: "Nada", d: "" },
    espada: { nome: "Espada", d: mao(lamina(40, 3, "#dfe6ee", "#8a96a6") + cabo("#5a3a22", "#c9a028")) },
    espada_escudo: { nome: "Espada e escudo", d: mao(lamina(40, 3, "#dfe6ee", "#8a96a6") + cabo("#5a3a22", "#c9a028")) + outraMao(escudo) },
    katana: { nome: "Katana", d: mao('<path d="M-2 -3 Q-3 -26 3 -46 L4 -40 Q0 -22 2 -3Z" fill="#e8edf4" stroke="#8a96a6" stroke-width=".9"/><ellipse cy="-2" rx="6" ry="2" fill="#c9a028"/><rect x="-2" y="0" width="4" height="13" fill="#1d1d22"/><path d="M-2 3 l4 2 M-2 7 l4 2" stroke="#c8303a" stroke-width="1"/>') },
    sabre: { nome: "Sabre de energia", d: mao('<rect x="-3" y="-46" width="6" height="44" rx="3" fill="#39f0ff" filter="url(#brilho-UID)"/><rect x="-1.4" y="-45" width="2.8" height="42" rx="1.4" fill="#fff"/><rect x="-3" y="-3" width="6" height="15" rx="1.4" fill="#9aa6b8" stroke="#4c5a6b"/><rect x="-3" y="2" width="6" height="2" fill="#1d1d22"/>') },
    espada_elfica: { nome: "Espada élfica", d: mao('<path d="M-3 -3 Q-6 -24 0 -48 Q6 -24 3 -3Z" fill="#e6f2ec" stroke="#5f8f7a" stroke-width="1"/><path d="M-10 -2 Q0 -8 10 -2" stroke="#d9c27a" stroke-width="2.6" fill="none"/><rect x="-2" y="0" width="4" height="10" fill="#3f7a3a"/><circle cy="11.4" r="2.4" fill="#4fc48a"/>') },
    machado: { nome: "Machado", d: mao('<rect x="-2" y="-40" width="4" height="52" rx="1.5" fill="#6b4423"/><path d="M2 -38 Q20 -44 22 -26 Q20 -14 2 -20Z" fill="#c9d2df" stroke="#6b778a" stroke-width="1.2"/><path d="M-2 -36 Q-12 -32 -12 -26 Q-12 -22 -2 -22Z" fill="#c9d2df" stroke="#6b778a"/>') },
    martelo: { nome: "Martelo de guerra", d: mao('<rect x="-2" y="-34" width="4" height="46" rx="1.5" fill="#6b4423"/><rect x="-13" y="-46" width="26" height="14" rx="3" fill="#9aa6b8" stroke="#6b778a" stroke-width="1.2"/><path d="M-13 -39 H13" stroke="#e8c66a" stroke-width="2"/>') },
    cajado: { nome: "Cajado mágico", d: mao('<path d="M0 12 Q-3 -20 0 -44" stroke="#6b4423" stroke-width="4" fill="none" stroke-linecap="round"/><path d="M0 -44 Q-8 -50 -4 -56 M0 -44 Q8 -50 4 -56" stroke="#6b4423" stroke-width="2.4" fill="none"/><circle cy="-52" r="5.6" fill="#b26bff" filter="url(#brilho-UID)"/><circle cx="-1.6" cy="-54" r="1.6" fill="#fff"/>') },
    varinha: { nome: "Varinha", d: mao('<rect x="-1.4" y="-24" width="2.8" height="34" rx="1.4" fill="#f4ecd8" stroke="#c9b997" stroke-width=".6"/>' + estrela(0, -28, 7, "#ffd23f") + '<g fill="#fff6c2"><circle cx="9" cy="-36" r="1.4"/><circle cx="-8" cy="-38" r="1"/><circle cx="4" cy="-44" r="1.2"/></g>') },
    tridente: { nome: "Tridente", d: mao('<rect x="-1.8" y="-40" width="3.6" height="52" rx="1.5" fill="#e8c66a" stroke="#a8802a" stroke-width=".6"/><path d="M-10 -40 Q0 -36 10 -40 M-10 -40 V-52 L-8 -48 M0 -40 V-56 M10 -40 V-52 L8 -48" stroke="#e8c66a" stroke-width="3" fill="none" stroke-linecap="round"/>') },
    arco: { nome: "Arco e flecha", d: mao('<path d="M-4 -30 Q14 -6 -4 22" stroke="#6b4423" stroke-width="3" fill="none" stroke-linecap="round"/><path d="M-4 -30 V22" stroke="#f4f1ec" stroke-width=".8"/><path d="M-6 -4 H22" stroke="#8a5a2b" stroke-width="1.6"/><path d="M22 -4 l-5 -3 v6z" fill="#9aa6b8"/><path d="M-6 -4 l-3 -3 M-6 -4 l-3 3" stroke="#e2483d" stroke-width="1.4"/>') },
    lanca: { nome: "Lança", d: mao('<rect x="-1.6" y="-50" width="3.2" height="62" rx="1.4" fill="#8a5a2b"/><path d="M0 -62 L5 -50 H-5Z" fill="#dfe6ee" stroke="#8a96a6"/><path d="M-4 -48 Q0 -44 4 -48" stroke="#c8303a" stroke-width="2" fill="none"/>') },
    escudo: { nome: "Escudo", d: outraMao(escudo) },
    presentes: { nome: "Saco de presentes", d: '<g transform="translate(98 118)"><path d="M-12 -6 Q-16 18 0 20 Q16 18 12 -6 Q0 -12 -12 -6Z" fill="#8a5a2b" stroke="#5a3a22"/><path d="M-6 -8 L0 -14 L6 -8" stroke="#5a3a22" stroke-width="2" fill="none"/><rect x="-8" y="-20" width="9" height="9" fill="#2fb171"/><rect x="0" y="-18" width="8" height="7" fill="#e2483d"/><path d="M-3.5 -20 V-11 M4 -18 V-11" stroke="#ffd23f" stroke-width="1.4"/></g>' },
    microfone: { nome: "Microfone", d: mao('<path d="M-3.4 -16 L-2.4 10 H2.4 L3.4 -16Z" fill="#1d1d22"/><circle cy="-21" r="8" fill="#9aa6b8" stroke="#4c5a6b"/><path d="M-6 -24 H6 M-7 -20 H7 M-5 -16 H5" stroke="#4c5a6b" stroke-width=".9"/><rect x="-4" y="-15" width="8" height="3" fill="#c8303a"/>') },
    celular: { nome: "Celular", d: mao('<rect x="-6" y="-16" width="12" height="20" rx="2.4" fill="#1d1d22"/><rect x="-4.6" y="-14" width="9.2" height="15" rx="1" fill="#5fd4ff"/>') },
  };

  // ------------------------------------------------------------------ conjuntos e personagens
  // Conjuntos completos: roupa de cima, de baixo, sapato e acessórios de uma vez.
  const conjunto = (nome, roupa, calca, calcado, chapeu = "nenhum", rosto = "nenhum", pescoco = "nenhum", mascara = "nenhuma") =>
    ({ nome, roupa, calca, calcado, chapeu, rosto, pescoco, mascara });
  const comLuvas = { inverno: "inverno", heroi: "heroi", lutador: "boxe", cavaleiro: "couro", motoqueiro: "couro",
    obra: "trabalho", bombeiro: "trabalho", gala: "gala", cientista: "cirurgica", fazenda: "trabalho", astronauta: "branca" };
  const VISUAIS = {
    classico: conjunto("Clássico", "nenhuma", "nenhuma", "nenhum"),
    casual: conjunto("Casual", "camiseta", "jeans", "tenis", "bone"),
    executivo: conjunto("Executivo", "terno", "social", "social", "nenhum", "oculos"),
    gamer: conjunto("Gamer", "gamer", "cargo", "tenis", "fone"),
    chef: conjunto("Chef", "chef", "social", "social", "chef", "bigode"),
    astronauta: conjunto("Astronauta", "astronauta", "cargo", "botas", "capacete"),
    mago: conjunto("Mago", "mago", "nenhuma", "botas", "mago"),
    praia: conjunto("Praia", "havaiana", "bermuda", "chinelo", "palha", "escuros"),
    inverno: conjunto("Inverno", "inverno", "jeans", "galocha", "gorro", "nenhum", "cachecol"),
    festa: conjunto("Festa", "vestido", "nenhuma", "sapatilha", "festa", "coracao", "colar"),
    torcedor: conjunto("Torcedor", "futebol", "esporte", "tenis", "nenhum", "nenhum", "medalha"),
    cientista: conjunto("Cientista", "jaleco", "social", "social", "nenhum", "oculos"),
    dorminhoco: conjunto("Dorminhoco", "pijama", "nenhuma", "pantufa", "touca"),
    cowboy: conjunto("Cowboy", "jaqueta", "jeans", "botas", "cowboy", "nenhum", "borboleta"),
    realeza: conjunto("Realeza", "realeza", "social", "botas", "coroa", "monoculo"),
    artista: conjunto("Artista", "moletom", "jeans", "tenis", "boina"),
    ninja: conjunto("Ninja", "ninja", "cargo", "sapatilha", "faixa", "nenhum", "nenhum", "ninja"),
    heroi: conjunto("Super-herói", "heroi", "legging", "botas", "nenhum", "nenhum", "nenhum", "heroi"),
    cavaleiro: conjunto("Cavaleiro", "armadura", "social", "botas", "cavaleiro"),
    viking: conjunto("Viking", "piloto", "cargo", "botas", "viking"),
    motoqueiro: conjunto("Motoqueiro", "piloto", "jeans", "botas", "moto", "escuros"),
    escolar: conjunto("Escolar", "escolar", "social", "social"),
    colegial: conjunto("Colegial", "escolar", "xadrez", "sapatilha", "laco"),
    marinheiro: conjunto("Marinheiro", "marinheiro", "saia", "sapatilha", "laco"),
    gala: conjunto("Gala", "gala", "nenhuma", "sapatilha", "tiara", "nenhum", "colar"),
    obra: conjunto("Obra", "operario", "jeans", "botas", "obra"),
    bombeiro: conjunto("Bombeiro", "inverno", "cargo", "galocha", "bombeiro"),
    esporte: conjunto("Esporte", "agasalho", "esporte", "tenis"),
    lutador: conjunto("Lutador", "kimono", "nenhuma", "nenhum", "faixa"),
    fazenda: conjunto("Fazenda", "jardineira", "nenhuma", "galocha", "palha"),
    carnaval: conjunto("Carnaval", "havaiana", "bermuda", "sandalia", "flores", "nenhum", "colar", "carnaval"),
  };

  for (const k of Object.keys(VISUAIS)) VISUAIS[k].luvas = comLuvas[k] || "nenhuma";
  const ESTILOS = { dia: "Dia a dia", profissao: "Profissões", moderno: "Modernos", medieval: "Medievais", futurista: "Futuristas", mistico: "Místicos", festa: "Festas" };
  const estiloDe = { executivo: "profissao", chef: "profissao", cientista: "profissao", obra: "profissao", bombeiro: "profissao", marinheiro: "profissao", fazenda: "profissao",
    cowboy: "profissao", gamer: "moderno", motoqueiro: "moderno", heroi: "moderno", ninja: "moderno", lutador: "moderno", esporte: "moderno",
    cavaleiro: "medieval", viking: "medieval", realeza: "medieval", astronauta: "futurista", mago: "mistico", festa: "festa", carnaval: "festa", gala: "festa" };
  const maoDe = { cavaleiro: "espada_escudo", viking: "machado", mago: "cajado", ninja: "katana", astronauta: "nenhum" };
  for (const k of Object.keys(VISUAIS)) Object.assign(VISUAIS[k], { estilo: estiloDe[k] || "dia", mao: maoDe[k] || "nenhum" });
  // Conjuntos épicos: tudo da cabeça aos pés, com o item na mão.
  const ep = (nome, estilo, roupa, calca, calcado, resto = {}) => Object.assign({ nome, estilo, roupa, calca, calcado, luvas: "nenhuma",
    chapeu: "nenhum", rosto: "nenhum", pescoco: "nenhum", mascara: "nenhuma", mao: "nenhum" }, resto);
  Object.assign(VISUAIS, {
    urbano: ep("Estilo urbano", "moderno", "streetwear", "jeans", "tenis", { chapeu: "bone", rosto: "escuros", mao: "celular" }),
    rockstar: ep("Rockstar", "moderno", "rock", "couro", "botas_pretas", { rosto: "escuros", luvas: "couro", mao: "microfone" }),
    agente: ep("Agente secreto", "moderno", "terno", "social", "social", { rosto: "aviador", luvas: "couro", pescoco: "gravata", mao: "celular" }),
    paladino: ep("Paladino", "medieval", "paladino", "malha", "armadura", { chapeu: "elmo_dourado", luvas: "dourada", mao: "espada_escudo" }),
    cavaleiro_real: ep("Cavaleiro real", "medieval", "cota", "malha", "armadura", { chapeu: "cavaleiro", luvas: "manopla", mao: "espada" }),
    princesa: ep("Princesa medieval", "medieval", "princesa", "nenhuma", "sapatilha", { chapeu: "tiara", pescoco: "colar", luvas: "gala" }),
    arqueiro: ep("Arqueiro", "medieval", "tunica", "couro", "medieval", { chapeu: "capuz", luvas: "couro", mao: "arco" }),
    guerreiro_anao: ep("Guerreiro anão", "medieval", "anao", "malha", "medieval", { chapeu: "elmo_anao", luvas: "couro", mao: "machado" }),
    martelo: ep("Ferreiro da montanha", "medieval", "anao", "cargo", "botas", { luvas: "trabalho", mao: "martelo" }),
    cyber: ep("Cyber", "futurista", "cyber", "neon", "futurista", { rosto: "visor", luvas: "neon", mao: "sabre" }),
    cyber_ninja: ep("Ninja cyber", "futurista", "ninja", "neon", "futurista", { chapeu: "faixa", rosto: "visor", mascara: "ninja", luvas: "neon", mao: "katana" }),
    mech: ep("Piloto de mecha", "futurista", "mech", "neon", "futurista", { chapeu: "neon", luvas: "robo", mao: "lanca" }),
    estelar: ep("Explorador estelar", "futurista", "espacial", "neon", "futurista", { chapeu: "capacete", luvas: "branca", mao: "sabre" }),
    druida: ep("Druida", "mistico", "druida", "nenhuma", "sandalia", { chapeu: "folhas", rosto: "pintura", mao: "cajado" }),
    sombrio: ep("Feiticeiro sombrio", "mistico", "sombrio", "social", "botas_pretas", { chapeu: "capuz", rosto: "runas", luvas: "mistica", mao: "cajado" }),
    bruxa: ep("Bruxa", "mistico", "sombrio", "saia", "botas_pretas", { chapeu: "bruxa", luvas: "mistica", mao: "varinha" }),
    sacerdotisa: ep("Sacerdotisa", "mistico", "sacerdotisa", "nenhuma", "sandalia", { chapeu: "diadema", pescoco: "colar", mao: "varinha" }),
    elfico: ep("Guardião élfico", "mistico", "elfico", "legging", "medieval", { chapeu: "folhas", mao: "espada_elfica" }),
    fada: ep("Fada das flores", "mistico", "fada", "nenhuma", "sapatilha", { chapeu: "flores", mao: "varinha" }),
    oceano: ep("Reino do oceano", "mistico", "conchas", "nenhuma", "nenhum", { chapeu: "tiara", pescoco: "colar", mao: "tridente" }),
    dragao: ep("Domador de dragões", "mistico", "armadura", "couro", "medieval", { chapeu: "chifres", luvas: "couro", mao: "lanca" }),
    noel: ep("Papai Noel", "festa", "noel", "vermelha", "botas_pretas", { chapeu: "noel", rosto: "oculos", luvas: "branca", mao: "presentes" }),
  });

  // Personagens prontos: espécie, gênero, cabelo e conjunto. Nomes e desenhos próprios.
  const pers = (nome, genero, especie, extra, visual) => Object.assign({}, visual ? VISUAIS[visual] : {}, extra, { nome, genero, especie, visual: visual || "" });
  const PERSONAGENS = {
    optimus: pers("Optimus", "masculino", "hamster", { cor: "#e8a96b" }, "classico"),
    pipoca: pers("Pipoca", "feminino", "hamster", { cor: "#f2c08a", cabelo: "nenhum" }, "festa"),
    mia: pers("Mia", "feminino", "gato", { cor: "#9aa3b2", olhos: "grandes" }, "colegial"),
    tigrao: pers("Tigrão", "masculino", "gato", { cor: "#f0a35e" }, "lutador"),
    rex: pers("Rex", "masculino", "cachorro", { cor: "#c98b52" }, "casual"),
    bela: pers("Bela", "feminino", "cachorro", { cor: "#f1d4a8", chapeu: "laco" }, "praia"),
    luna: pers("Luna", "feminino", "coelho", { cor: "#efe9e2", olhos: "grandes" }, "dorminhoco"),
    pulo: pers("Pulo", "masculino", "coelho", { cor: "#c9b8a6" }, "esporte"),
    raposo: pers("Raposo", "masculino", "raposa", { cor: "#e8772e" }, "ninja"),
    ruiva: pers("Ruiva", "feminino", "raposa", { cor: "#e8772e" }, "artista"),
    bruno: pers("Bruno", "masculino", "urso", { cor: "#8a5a3b" }, "chef"),
    lili: pers("Lili", "feminino", "panda", { olhos: "grandes" }, "gamer"),
    bit: pers("Bit", "masculino", "robo", { cor: "#9fb0c4", luvas: "robo" }, "classico"),
    nova: pers("Nova", "feminino", "robo", { cor: "#d7c6f2", chapeu: "tiara" }, "classico"),
    arcano: pers("Mestre Arcano", "masculino", "humano", { cabelo: "longo", cor_cabelo: "#e8e4dc", barba: "longa" }, "mago"),
    feiticeira: pers("Feiticeira", "feminino", "humano", { cabelo: "longo", cor_cabelo: "#5b2a86" }, "mago"),
    kenji: pers("Kenji", "masculino", "humano", { cabelo: "espetado", cor_cabelo: "#2a2a35" }, "escolar"),
    aiko: pers("Aiko", "feminino", "humano", { cabelo: "chiquinhas", cor_cabelo: "#ff8fb8" }, "marinheiro"),
    ryu: pers("Ryu", "masculino", "humano", { cabelo: "espetado", cor_cabelo: "#f2c94c" }, "heroi"),
    yumi: pers("Yumi", "feminino", "humano", { cabelo: "rabo", cor_cabelo: "#3b2412" }, "esporte"),
    erik: pers("Erik", "masculino", "humano", { cabelo: "longo", cor_cabelo: "#c0642a", barba: "cheia" }, "viking"),
    joana: pers("Joana", "feminino", "humano", { cabelo: "franja", cor_cabelo: "#3b2412" }, "cavaleiro"),
    leo: pers("Léo", "masculino", "humano", { cabelo: "topete", cor_cabelo: "#5a3a22", barba: "rala", cor: "#c98d68" }, "motoqueiro"),
    maya: pers("Maya", "feminino", "humano", { cabelo: "cacheado", cor_cabelo: "#2a1a12", cor: "#8d5a3c" }, "gala"),
    ignis: pers("Ignis", "masculino", "dragao", { cor: "#4caf6a", cor_extra: "#2f7d4f" }, "classico"),
    safira: pers("Safira", "feminino", "dragao", { cor: "#5b8def", cor_extra: "#8e5bef", olhos: "grandes", chapeu: "tiara" }, "classico"),
    long: pers("Long", "masculino", "serpente", { cor: "#d94a3d", cor_extra: "#ffd23f" }, "classico"),
    jade: pers("Jade", "feminino", "serpente", { cor: "#3fb58a", cor_extra: "#e8f6ef", olhos: "grandes", pescoco: "colar" }, "classico"),
    aelar: pers("Aelar", "masculino", "elfo", { cabelo: "longo", cor_cabelo: "#f2e2a0" }, "arqueiro"),
    lirien: pers("Lirien", "feminino", "elfo", { cabelo: "longo", cor_cabelo: "#dfe6ee" }, "elfico"),
    fifi: pers("Fifi", "feminino", "fada", { cabelo: "coque", cor_cabelo: "#ff8fb8", cor_extra: "#ffc2e8" }, "fada"),
    polen: pers("Pólen", "masculino", "fada", { cabelo: "espetado", cor_cabelo: "#6fbf73", cor_extra: "#b8ffb0" }, "druida"),
    noel: pers("Papai Noel", "masculino", "humano", { cabelo: "curto", cor_cabelo: "#f4f1ec", barba: "longa", cor: "#f6c9ad" }, "noel"),
    mamae_noel: pers("Mamãe Noel", "feminino", "humano", { cabelo: "coque", cor_cabelo: "#f4f1ec", calca: "saia", cor: "#f6c9ad" }, "noel"),
    borin: pers("Borin", "masculino", "anao", { cabelo: "curto", cor_cabelo: "#c0642a", barba: "longa" }, "guerreiro_anao"),
    brunna: pers("Brunna", "feminino", "anao", { cabelo: "chiquinhas", cor_cabelo: "#c0642a", chapeu: "nenhum" }, "martelo"),
    marina: pers("Marina", "feminino", "sereia", { cabelo: "longo", cor_cabelo: "#e2483d", cor_extra: "#2bb5a8" }, "oceano"),
    coral: pers("Coral", "masculino", "sereia", { cabelo: "espetado", cor_cabelo: "#3d6fd9", cor_extra: "#3d6fd9", roupa: "nenhuma", chapeu: "coroa", pescoco: "nenhum" }, "oceano"),
    cairon: pers("Cairon", "masculino", "centauro", { cabelo: "longo", cor_cabelo: "#5a3a22", barba: "cheia", cor_extra: "#8a5a3b", chapeu: "nenhum" }, "arqueiro"),
    selene: pers("Selene", "feminino", "centauro", { cabelo: "rabo", cor_cabelo: "#f4f1ec", cor_extra: "#e8e4dc" }, "elfico"),
    ciclo: pers("Ciclo", "masculino", "ciclope", { cabelo: "moicano", cor_cabelo: "#3b2412" }, "guerreiro_anao"),
    iris: pers("Íris", "feminino", "ciclope", { cabelo: "chiquinhas", cor_cabelo: "#7b3fe4", cor: "#b8d6e8" }, "urbano"),
    rolando: pers("Sir Rolando", "masculino", "humano", { cabelo: "curto", cor_cabelo: "#5a3a22", barba: "cavanhaque" }, "cavaleiro_real"),
    valeria: pers("Dama Valéria", "feminino", "humano", { cabelo: "rabo", cor_cabelo: "#f2c94c" }, "paladino"),
    zed: pers("Zed", "masculino", "humano", { cabelo: "espetado", cor_cabelo: "#f4f1ec" }, "cyber"),
    pixel: pers("Pixel", "feminino", "humano", { cabelo: "franja", cor_cabelo: "#39c6f0" }, "mech"),
    nix: pers("Nix", "feminino", "humano", { cabelo: "longo", cor_cabelo: "#1d1d22", cor: "#e9d6c8" }, "bruxa"),
  };

  // Configuração antiga (um "acessorio" só) continua funcionando.
  const ANTIGOS = { aureola: ["chapeu", "aureola"], cartola: ["chapeu", "cartola"], coroa: ["chapeu", "coroa"],
    chapeu: ["chapeu", "palha"], laco: ["chapeu", "laco"], fone: ["chapeu", "fone"], bone: ["chapeu", "bone"],
    flor: ["chapeu", "flores"], oculos: ["rosto", "oculos"], oculos_escuros: ["rosto", "escuros"],
    cachecol: ["pescoco", "cachecol"], gravata: ["pescoco", "gravata"] };
  const ACESSORIOS = ["nenhum", ...Object.keys(ANTIGOS)];
  const PECAS = ["roupa", "calca", "calcado", "luvas", "chapeu", "rosto", "pescoco", "mascara", "mao"];

  // Junta personagem pronto + conjunto + peças escolhidas. Campo vazio = vem do conjunto.
  function normalizar(cfg) {
    const c = Object.assign({}, cfg || {});
    const p = PERSONAGENS[c.personagem];
    if (p) for (const k of ["especie", "genero", "cor", "cor_extra", "olhos", "cabelo", "cor_cabelo", "barba", "visual", ...PECAS]) if (!c[k] && p[k]) c[k] = p[k];
    if (c.visual && VISUAIS[c.visual]) for (const k of PECAS) if (!c[k]) c[k] = VISUAIS[c.visual][k];
    const antigo = ANTIGOS[c.acessorio];
    if (antigo && (!c[antigo[0]] || c[antigo[0]] === "nenhum")) c[antigo[0]] = antigo[1];
    if (!ESPECIES[c.especie]) c.especie = "hamster";
    const esp = ESPECIES[c.especie];
    if (!c.cor) c.cor = esp.cor;
    if (!c.olhos) c.olhos = esp.olhosPadrao || "redondos";
    if (esp.barbaPadrao && !c.barba && c.genero !== "feminino") c.barba = esp.barbaPadrao;
    if (esp.humano && !c.cabelo) c.cabelo = c.genero === "feminino" ? "longo" : "curto";
    if (esp.humano && (!c.roupa || c.roupa === "nenhuma")) c.roupa = "regata";
    return c;
  }

  // ------------------------------------------------------------------ rosto
  const OLHO_Y = 58, BOCA_Y = 76;
  function olho(x, expr, estilo, uid, cilios) {
    const lado = x < 60 ? -1 : 1;
    const r = estilo === "grandes" ? 8.4 : estilo === "pontinhos" ? 3.4 : 6.4;
    const linha = (d) => `<path d="${d}" stroke="#2b1d14" stroke-width="2.6" fill="none" stroke-linecap="round"/>`;
    const pestanas = cilios ? `<path d="M${x + lado * 5} ${OLHO_Y - 5} l${lado * 4} -3 M${x + lado * 7} ${OLHO_Y - 2} l${lado * 4.4} -1" stroke="#2b1d14" stroke-width="1.6" stroke-linecap="round"/>` : "";
    if (expr === "dormindo") return linha(`M${x - 6} ${OLHO_Y} Q${x} ${OLHO_Y + 5} ${x + 6} ${OLHO_Y}`) + pestanas;
    if (expr === "cansado") return linha(`M${x - 6} ${OLHO_Y + 1} H${x + 6}`) + `<path d="M${x - 5} ${OLHO_Y + 1} Q${x} ${OLHO_Y + 6} ${x + 5} ${OLHO_Y + 1}" fill="#2b1d14"/>`;
    if (expr === "feliz" || expr === "sucesso") return linha(`M${x - 6} ${OLHO_Y + 2} Q${x} ${OLHO_Y - 6} ${x + 6} ${OLHO_Y + 2}`) + pestanas;
    if (expr === "apaixonado") return `<path d="M${x} ${OLHO_Y + 6} l-6.5 -6.5 a3.6 3.6 0 0 1 6.5 -4 a3.6 3.6 0 0 1 6.5 4z" fill="#ff3d6e"/><circle cx="${x - 2.6}" cy="${OLHO_Y - 2.6}" r="1.3" fill="#fff"/>`;
    if (expr === "erro") return linha(`M${x - 5} ${OLHO_Y - 5} l10 10 M${x + 5} ${OLHO_Y - 5} l-10 10`);
    const dy = expr === "pensando" ? -2.5 : 0, dx = expr === "pensando" ? 1.5 : 0;
    if (estilo === "anime") {
      const k = expr === "surpreso" ? 1.15 : 1, cx = x + dx, cy = OLHO_Y + dy;
      return `<g class="olho"><ellipse cx="${cx}" cy="${cy}" rx="${7.4 * k}" ry="${9.6 * k}" fill="#fff"/>` +
        `<ellipse cx="${cx}" cy="${cy + 1}" rx="${6 * k}" ry="${8.2 * k}" fill="url(#iris-${uid})"/>` +
        `<ellipse cx="${cx}" cy="${cy + 2}" rx="${2.8 * k}" ry="${3.8 * k}" fill="#0b0607"/>` +
        `<ellipse cx="${cx + 2.4}" cy="${cy - 3.4}" rx="2.6" ry="3.2" fill="#fff"/><circle cx="${cx - 2.4}" cy="${cy + 4.6}" r="1.3" fill="#fff" opacity=".9"/>` +
        `<path d="M${cx - 8.4} ${cy - 6} Q${cx} ${cy - 12.4} ${cx + 8.4} ${cy - 6}" stroke="#1a1012" stroke-width="2.6" fill="none" stroke-linecap="round"/>${pestanas}</g>`;
    }
    const rr = expr === "surpreso" ? r * 1.3 : r;
    return `<g class="olho"><circle cx="${x + dx}" cy="${OLHO_Y + dy}" r="${rr}" fill="url(#iris-${uid})"/>` +
      `<circle cx="${x + dx + rr * 0.34}" cy="${OLHO_Y + dy - rr * 0.38}" r="${Math.max(1, rr * 0.36)}" fill="#fff"/>` +
      `<circle cx="${x + dx - rr * 0.36}" cy="${OLHO_Y + dy + rr * 0.36}" r="${Math.max(0.6, rr * 0.15)}" fill="#fff" opacity=".85"/>${pestanas}</g>`;
  }

  const SOBRANCELHAS = {
    triste: [[36, 49, 50, 45], [70, 45, 84, 49]], erro: [[36, 45, 50, 49], [70, 49, 84, 45]],
    surpreso: [[36, 46, 50, 44], [70, 44, 84, 46]], confuso: [[36, 47, 50, 47], [70, 43, 84, 46]],
    pensando: [[36, 48, 50, 47], [70, 44, 84, 46]], cansado: [[36, 49, 50, 49], [70, 49, 84, 49]],
  };

  // Cores da boca por espécie: robô tem boca de luz, bichos de dente têm os dentinhos.
  function paletaBoca(cfg) {
    const esp = ESPECIES[normalizar(cfg).especie];
    if (esp.robo) return { traco: "#5fe3ff", dentro: "#0b3a46", lingua: "#2bd4f0", dentes: false };
    return { traco: esp.humano ? "#8a3b2e" : "#3b2018", dentro: "#7a2c2a", lingua: "#ef7a87", dentes: !!esp.dentes };
  }

  // Formas da boca: fechada por expressão e aberta (visemas) quando fala.
  function boca(expr, visema, pal = { traco: "#3b2018", dentro: "#7a2c2a", lingua: "#ef7a87", dentes: true }) {
    const tr = `stroke="${pal.traco}" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round"`;
    const aberta = (rx, ry) => `<ellipse cx="60" cy="${BOCA_Y + 1}" rx="${rx}" ry="${ry}" fill="${pal.dentro}" stroke="${pal.traco}" stroke-width="1.6"/>` +
      `<ellipse cx="60" cy="${BOCA_Y + 1 + ry * 0.45}" rx="${rx * 0.6}" ry="${ry * 0.38}" fill="${pal.lingua}"/>` +
      (pal.dentes && ry > 2.4 ? `<rect x="57.4" y="${BOCA_Y + 1 - ry + 0.6}" width="5.2" height="${Math.min(3.4, ry * 0.7)}" rx=".8" fill="#fff"/><path d="M60 ${BOCA_Y + 1 - ry + 0.6} v${Math.min(3.4, ry * 0.7)}" stroke="#e6e0d8" stroke-width=".6"/>` : "");
    if (visema && visema !== "m") return { a: aberta(5.4, 5.2), e: aberta(7, 3), o: aberta(3.8, 4.8), i: aberta(6, 1.8) }[visema] || aberta(5, 4);
    switch (expr) {
      case "feliz": case "apaixonado": return `<path d="M50 ${BOCA_Y - 2} Q60 ${BOCA_Y + 10} 70 ${BOCA_Y - 2}" fill="${pal.dentro}" stroke="${pal.traco}" stroke-width="1.8"/>` +
        (pal.dentes ? `<rect x="57.4" y="${BOCA_Y - 1.6}" width="5.2" height="3.2" rx=".8" fill="#fff"/>` : `<path d="M54 ${BOCA_Y + 3} Q60 ${BOCA_Y + 7} 66 ${BOCA_Y + 3}" fill="${pal.lingua}"/>`);
      case "sucesso": return aberta(7.5, 5.5);
      case "surpreso": return aberta(3.6, 4.6);
      case "falando": return aberta(5, 3.6);
      case "triste": case "erro": return `<path d="M52 ${BOCA_Y + 3} Q60 ${BOCA_Y - 3} 68 ${BOCA_Y + 3}" ${tr}/>`;
      case "confuso": return `<path d="M52 ${BOCA_Y + 1} Q56 ${BOCA_Y - 2} 60 ${BOCA_Y + 1} T68 ${BOCA_Y}" ${tr}/>`;
      case "pensando": return `<path d="M54 ${BOCA_Y + 1} L66 ${BOCA_Y - 1}" ${tr}/>`;
      case "dormindo": return `<ellipse cx="60" cy="${BOCA_Y + 1}" rx="2.2" ry="2.6" fill="${pal.dentro}"/>`;
      default: return `<path d="M52 ${BOCA_Y - 1} Q56 ${BOCA_Y + 3} 60 ${BOCA_Y - 1} Q64 ${BOCA_Y + 3} 68 ${BOCA_Y - 1}" ${tr}/>`;
    }
  }

  let contador = 0;
  function svg(cfgEntrada, expr = "neutro", visema = "") {
    const cfg = normalizar(cfgEntrada);
    const esp = ESPECIES[cfg.especie];
    const uid = "oa" + (++contador);
    const cor = cfg.cor, escuro = tom(cor, -0.22), claro = tom(cor, 0.28);
    const corCabelo = /^#[0-9a-f]{6}$/i.test(cfg.cor_cabelo || "") ? cfg.cor_cabelo : "#3b2412";
    const roupa = ROUPAS[cfg.roupa] || ROUPAS.nenhuma;
    const corRoupa = roupa.cor || cor;
    const chapeu = cfg.chapeu || "nenhum";
    const calca = CALCAS[cfg.calca] || CALCAS.nenhuma;
    const calcado = CALCADOS[cfg.calcado] || CALCADOS.nenhum;
    const cabelo = CABELOS[cfg.cabelo] || CABELOS.nenhum;
    const mascara = MASCARAS[cfg.mascara] || MASCARAS.nenhuma;
    const feminino = cfg.genero === "feminino";
    const brilho = expr === "apaixonado" || expr === "feliz" || expr === "sucesso" ? 0.95 : 0.6;
    const contorno = `stroke="${tom(cor, -0.42)}" stroke-width="1.3" stroke-opacity=".55"`;
    const corExtra = /^#[0-9a-f]{6}$/i.test(cfg.cor_extra || "") ? cfg.cor_extra : esp.corExtra || tom(cor, -0.25);
    const iris = esp.iris || (esp.robo ? ["#d9fbff", "#13a9c9"] : esp.humano ? [feminino ? "#8a5cd6" : "#6b4a2a", "#1a0f0a"]
      : [cfg.olhos === "grandes" ? "#7a4a22" : "#4a3020", "#120905"]);
    const p = { cor, pelo: `url(#pelo-${uid})`, creme: `url(#creme-${uid})`, orelha: `url(#orelha-${uid})`, contorno, extra: `url(#extra-${uid})`, extraCor: corExtra };
    const membros = esp.membros || p.pelo;
    const almofada = esp.robo ? "#55657a" : esp.humano ? tom(cor, -0.08) : esp.membros ? "#3a3a42" : "#f2b3ae";

    const defs = `<defs>
      <radialGradient id="pelo-${uid}" cx="40%" cy="32%" r="75%"><stop offset="0" stop-color="${claro}"/><stop offset=".55" stop-color="${cor}"/><stop offset="1" stop-color="${escuro}"/></radialGradient>
      <radialGradient id="creme-${uid}" cx="50%" cy="35%" r="70%"><stop offset="0" stop-color="#fffaf2"/><stop offset="1" stop-color="#f1d6ba"/></radialGradient>
      <radialGradient id="orelha-${uid}" cx="50%" cy="45%" r="60%"><stop offset="0" stop-color="#ffc9c4"/><stop offset="1" stop-color="#e99a98"/></radialGradient>
      <radialGradient id="iris-${uid}" cx="45%" cy="40%" r="65%"><stop offset="0" stop-color="${iris[0]}"/><stop offset="1" stop-color="${iris[1]}"/></radialGradient>
      <radialGradient id="rubor-${uid}" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="${esp.robo ? "#7fe8ff" : "#ff8f9a"}" stop-opacity="${brilho}"/><stop offset="1" stop-color="#ff8f9a" stop-opacity="0"/></radialGradient>
      <linearGradient id="roupa-${uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${tom(corRoupa, 0.12)}"/><stop offset="1" stop-color="${tom(corRoupa, -0.12)}"/></linearGradient>
      <linearGradient id="cabelo-${uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${tom(corCabelo, 0.18)}"/><stop offset="1" stop-color="${tom(corCabelo, -0.18)}"/></linearGradient>
      <linearGradient id="calca-${uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${tom(calca.cor || "#555", 0.1)}"/><stop offset="1" stop-color="${tom(calca.cor || "#555", -0.15)}"/></linearGradient>
      <radialGradient id="luz-${uid}" cx="50%" cy="0%" r="80%"><stop offset="0" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
      <linearGradient id="extra-${uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${tom(corExtra, 0.2)}"/><stop offset="1" stop-color="${tom(corExtra, -0.18)}"/></linearGradient>
      <filter id="brilho-${uid}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
      <filter id="sombra-${uid}" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="1.6" stdDeviation="1.6" flood-color="#000" flood-opacity=".28"/></filter>
      <clipPath id="corpo-${uid}"><ellipse cx="60" cy="111" rx="30" ry="24"/></clipPath>
      <clipPath id="bracos-${uid}"><ellipse cx="33" cy="106" rx="7.5" ry="11.5" transform="rotate(22 33 106)"/><ellipse cx="87" cy="106" rx="7.5" ry="11.5" transform="rotate(-22 87 106)"/></clipPath>
    </defs>`;

    const cabeloCor = `fill="url(#cabelo-${uid})" stroke="${tom(corCabelo, -0.4)}" stroke-width="1.1" stroke-opacity=".6"`;
    const atras = (esp.asas ? esp.asas(p) : "") + (roupa.costas ? roupa.costas(corRoupa) : "") + (esp.atras ? esp.atras(p) : "") + (esp.cauda ? esp.cauda(p) : "") +
      (cabelo.tras ? `<path d="${cabelo.tras}" ${cabeloCor}/>` : "");
    const pes = `<ellipse cx="60" cy="137" rx="${esp.atras ? 46 : 30}" ry="3.4" fill="#000" opacity=".18"/>` + (esp.semPes ? "" : `
      <ellipse cx="46" cy="133" rx="10" ry="5" fill="${membros}" ${contorno}/><ellipse cx="74" cy="133" rx="10" ry="5" fill="${membros}" ${contorno}/>` +
      (calcado.d && !calcado.aberto ? "" : `<ellipse cx="46" cy="134.5" rx="5" ry="2" fill="${almofada}"/><ellipse cx="74" cy="134.5" rx="5" ry="2" fill="${almofada}"/>
      <g fill="${almofada}"><circle cx="40" cy="131.6" r="1.3"/><circle cx="44" cy="130.6" r="1.3"/><circle cx="76" cy="130.6" r="1.3"/><circle cx="80" cy="131.6" r="1.3"/></g>`) +
      (calcado.d || ""));
    const barriga = esp.barriga ? esp.barriga(p) : esp.robo ? esp.peito() : esp.humano ? "" : `<ellipse cx="60" cy="115" rx="18" ry="15" fill="${esp.membros ? "#fff" : p.creme}"/>`;
    const corpo = `<ellipse cx="60" cy="111" rx="30" ry="24" fill="${p.pelo}" ${contorno}/>${barriga}`;
    const sombraCabeca = `<g clip-path="url(#corpo-${uid})"><ellipse cx="60" cy="88" rx="30" ry="9" fill="#000" opacity=".16"/></g>`;
    const veste = roupa.tronco ? `<g clip-path="url(#corpo-${uid})">${roupa.tronco(corRoupa).replace("ROUPA_GRAD", `url(#roupa-${uid})`)}</g>` : "";
    const calcaCor = calca.cor || "#555";
    const calcaSvg = esp.cintura ? esp.cintura(p) : !calca.d ? "" : calca.saia ? calca.d(calcaCor)
      : (calca.pernas ? pernas(`url(#calca-${uid})`) : "") +
        `<g clip-path="url(#corpo-${uid})"><rect x="20" y="117" width="80" height="24" fill="url(#calca-${uid})"/>${calca.d(calcaCor)}</g>`;
    const bracos = `<ellipse cx="33" cy="106" rx="7.5" ry="11.5" transform="rotate(22 33 106)" fill="${membros}" ${contorno}/>
      <ellipse cx="87" cy="106" rx="7.5" ry="11.5" transform="rotate(-22 87 106)" fill="${membros}" ${contorno}/>
      <ellipse cx="29.5" cy="115" rx="3.2" ry="2.4" fill="${almofada}"/><ellipse cx="90.5" cy="115" rx="3.2" ry="2.4" fill="${almofada}"/>`;
    const manga = roupa.tronco && roupa.manga !== null
      ? `<g clip-path="url(#bracos-${uid})"><rect x="20" y="88" width="80" height="${roupa.nome === "Vestido" ? 12 : 21}" fill="url(#roupa-${uid})"/></g>` : "";
    const item = (MAOS[cfg.mao] || MAOS.nenhum).d;
    const luvas = (LUVAS[cfg.luvas] || LUVAS.nenhuma).d;
    const punho = item && !luvas ? `<ellipse cx="90.5" cy="114.6" rx="4.4" ry="3.8" fill="${membros}" ${contorno}/>` : "";
    const frente = (roupa.frente ? roupa.frente(corRoupa) : "") + item + luvas + punho;
    const pescoco = (PESCOCOS[cfg.pescoco] || PESCOCOS.nenhum).d;

    const orelhas = `<g class="orelhas">${esp.orelhas ? esp.orelhas(p) : ""}</g>`;
    const forma = esp.robo ? `<rect x="20" y="18" width="80" height="72" rx="26" fill="${p.pelo}" ${contorno}/>`
      : `<ellipse cx="60" cy="54" rx="40" ry="35" fill="${p.pelo}" ${contorno}/>`;
    const cabeca = (esp.nuca ? esp.nuca(p) : "") + (esp.bochechas ? `<ellipse cx="31" cy="69" rx="15" ry="13" fill="${p.pelo}"/><ellipse cx="89" cy="69" rx="15" ry="13" fill="${p.pelo}"/>` : "") +
      forma + `<ellipse cx="60" cy="40" rx="30" ry="18" fill="url(#luz-${uid})"/>` +
      (esp.topete ? `<path d="M54 20 Q60 12 66 20 Q60 17 54 20Z" fill="${escuro}" opacity=".7"/>` : "") +
      (esp.testa ? esp.testa(p) : "") + (esp.antena ? esp.antena() : "") + (esp.focinho ? esp.focinho(p) : "") +
      (esp.manchas ? esp.manchas() : "") + (esp.orelhasFrente ? esp.orelhasFrente(p) : "") +
      `<ellipse cx="45" cy="34" rx="12" ry="6" fill="#fff" opacity=".13" transform="rotate(-20 45 34)"/>`;
    const corSobr = esp.robo ? "#5fe3ff" : esp.humano ? tom(corCabelo, -0.1) : tom(cor, -0.5);
    const sobr = SOBRANCELHAS[expr] || [];
    const sob = esp.ciclope ? (sobr.length ? `<path d="M46 ${sobr[0][1] - 4} L60 ${sobr[0][3] - 4} L74 ${sobr[0][1] - 4}" stroke="${corSobr}" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>` : "") : sobr.map(([x1, y1, x2, y2]) =>
      `<path d="M${x1} ${y1} L${x2} ${y2}" stroke="${corSobr}" stroke-width="2.4" stroke-linecap="round"/>`).join("");
    const nariz = esp.robo ? "" : esp.nariz || '<path d="M56 67 Q60 64.6 64 67 Q60 71.6 56 67Z" fill="#d9776a"/><ellipse cx="59" cy="66.6" rx="1.3" ry=".7" fill="#fff" opacity=".7"/>';
    const bigodes = !esp.bigodes ? "" : esp.bigodesLongos
      ? `<g stroke="${tom(cor, -0.45)}" stroke-width=".9" opacity=".6" stroke-linecap="round"><path d="M42 72 L20 68 M42 76 L22 80 M78 72 L100 68 M78 76 L98 80"/></g>`
      : `<g stroke="${tom(cor, -0.35)}" stroke-width=".8" opacity=".45" stroke-linecap="round"><path d="M40 72 L27 70 M40 75 L28 77 M80 72 L93 70 M80 75 L92 77"/></g>`;
    const barba = (BARBAS[cfg.barba] || BARBAS.nenhuma);
    const barbaSvg = barba.d ? `<path d="${barba.d}" ${cabeloCor}${barba.rala ? ' opacity=".45"' : ""}/>` : "";
    const rosto = `<ellipse cx="36" cy="72" rx="9" ry="6" fill="url(#rubor-${uid})"/><ellipse cx="84" cy="72" rx="9" ry="6" fill="url(#rubor-${uid})"/>
      <g class="olhos">${esp.ciclope ? `<g transform="translate(60 56) scale(1.5) translate(-60 -58)">${olho(60, expr, cfg.olhos, uid, feminino)}</g>` : olho(44, expr, cfg.olhos, uid, feminino) + olho(76, expr, cfg.olhos, uid, feminino)}</g>${sob}
      ${nariz}${bigodes}${barbaSvg}<g class="boca">${mascara.cobreBoca ? "" : boca(expr, visema, paletaBoca(cfg))}</g>`;
    const cabeloFrente = cabelo.frente ? `<path d="${cabelo.frente}" ${cabeloCor}/><path d="M34 26 Q46 18 58 18" stroke="#fff" stroke-opacity=".28" stroke-width="2.4" fill="none" stroke-linecap="round"/>` + (cabelo.enfeite || "") : "";
    const enfeiteRosto = (ROSTOS[cfg.rosto] || ROSTOS.nenhum).d;
    const enfeiteCabeca = (CHAPEUS[chapeu] || CHAPEUS.nenhum).d;
    const capacete = chapeu === "capacete" ? `<circle cx="60" cy="58" r="47" fill="rgba(170,215,255,.16)" stroke="rgba(225,242,255,.85)" stroke-width="2.4"/>
      <path d="M28 38 Q36 22 54 16" stroke="#fff" stroke-width="3" fill="none" opacity=".75" stroke-linecap="round"/>
      <rect x="40" y="100" width="40" height="7" rx="3" fill="#c9d2df"/>` : "";
    const extras = {
      pensando: '<g fill="#d5dcec"><circle cx="100" cy="34" r="3.2"/><circle cx="107" cy="22" r="5"/></g>',
      confuso: '<text x="98" y="30" font-size="18" font-weight="800" fill="#7a8bb5" font-family="Arial,sans-serif">?</text>',
      erro: '<text x="99" y="30" font-size="18" font-weight="800" fill="#e5484d" font-family="Arial,sans-serif">!</text>',
      dormindo: '<text class="zz" x="94" y="28" font-size="12" font-weight="800" fill="#8fa3d6" font-family="Arial,sans-serif">z</text><text class="zz zz2" x="103" y="16" font-size="16" font-weight="800" fill="#8fa3d6" font-family="Arial,sans-serif">Z</text>',
      sucesso: '<path d="M96 24 l5 5 l10 -11" stroke="#2fb171" stroke-width="3.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',
      triste: '<path d="M80 64 q2.4 7 0 9.4 q-2.4 -2.4 0 -9.4" fill="#7cc3ff"/>',
      ouvindo: '<g class="ondas" stroke="#4a9dff" stroke-width="2.2" fill="none" stroke-linecap="round"><path d="M8 48 q-4 9 0 18"/><path d="M2 43 q-6 14 0 28"/></g>',
      apaixonado: '<path class="coracao-sobe" d="M100 30 l-5 -5 a2.8 2.8 0 0 1 5 -3 a2.8 2.8 0 0 1 5 3z" fill="#ff3d6e"/>',
    }[expr] || "";

    const nome = String(cfg.nome || (PERSONAGENS[cfg.personagem] || {}).nome || "Optimus").replace(/[<>&"]/g, "");
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${cfg.recorte === "busto" ? "-8 -30 136 136" : "-6 -32 132 174"}" class="optimus-avatar expr-${expr} especie-${cfg.especie}" role="img" aria-label="${nome}: ${expr}">${defs}
      <g class="corpo-todo" filter="url(#sombra-${uid})"><g class="atras">${atras}</g>${pes}<g class="tronco">${corpo}${sombraCabeca}${veste}${calcaSvg}${bracos}${manga}${frente}${pescoco}</g>
      <g class="olhar"><g class="cabeca">${orelhas}${cabeca}${rosto}${mascara.d}${cabeloFrente}${enfeiteRosto}${enfeiteCabeca}</g>${capacete}</g>${extras}</g></svg>`.replace(/-UID\)/g, `-${uid})`);
  }

  const ESTILO = `
    .optimus-avatar{width:100%;height:100%;overflow:visible}
    .optimus-avatar .corpo-todo{transform-origin:50% 95%;animation:oa-respira 3.6s ease-in-out infinite}
    .optimus-avatar .cabeca{transform-box:fill-box;transform-origin:50% 85%}
    .optimus-avatar .olho{transform-box:fill-box;transform-origin:center;animation:oa-pisca 4.6s infinite}
    .optimus-avatar .olho:nth-child(2){animation-delay:.04s}
    .optimus-avatar .orelhas{transform-box:fill-box;transform-origin:50% 100%}
    .expr-falando .cabeca{animation:oa-fala 1.1s ease-in-out infinite}
    .expr-ouvindo .orelhas{animation:oa-orelha .9s ease-in-out infinite}
    .expr-ouvindo .ondas{animation:oa-some 1s ease-in-out infinite}
    .expr-pensando .cabeca{animation:oa-balanca 1.8s ease-in-out infinite}
    .expr-feliz .corpo-todo,.expr-sucesso .corpo-todo{animation:oa-pula .55s ease-in-out 2}
    .expr-surpreso .corpo-todo{animation:oa-susto .35s ease-out 1}
    .expr-dormindo .corpo-todo{animation:oa-respira 5s ease-in-out infinite}
    .expr-dormindo .olho{animation:none}
    .zz{animation:oa-sobe 2.4s ease-in-out infinite}.zz2{animation-delay:1.2s}
    .coracao-sobe{animation:oa-sobe 1.6s ease-in-out infinite}
    .avatar-brinquedo{position:absolute;pointer-events:none}
    .avatar-interativo{cursor:grab;touch-action:none;user-select:none;-webkit-user-select:none}
    .avatar-interativo.arrastando{cursor:grabbing}
    .avatar-interativo>svg{transition:transform .5s cubic-bezier(.3,1.6,.5,1)}
    .avatar-interativo.arrastando>svg{transition:none}
    .avatar-balao{position:absolute;left:50%;top:-6px;transform:translate(-50%,-100%);background:#fff;color:#2a1d14;
      font:600 12px/1.25 Inter,system-ui,sans-serif;padding:6px 10px;border-radius:12px;white-space:nowrap;pointer-events:none;
      box-shadow:0 4px 14px rgba(0,0,0,.25);animation:oa-balao .25s ease-out;z-index:5}
    .avatar-balao::after{content:"";position:absolute;left:50%;bottom:-5px;margin-left:-5px;border:5px solid transparent;border-bottom:0;border-top-color:#fff}
    .avatar-particula{position:absolute;pointer-events:none;font-size:16px;animation:oa-particula 1.1s ease-out forwards;z-index:5}
    .optimus-avatar:not(.expr-ouvindo) .orelhas{animation:oa-orelhinha 7s ease-in-out infinite}
    .optimus-avatar .antena{animation:oa-antena 1.6s ease-in-out infinite}
    .optimus-avatar .abana{transform-box:fill-box;transform-origin:0% 100%;animation:oa-abana .5s ease-in-out infinite alternate}
    @keyframes oa-antena{50%{fill:#b8f6ff;opacity:.6}}
    @keyframes oa-abana{to{transform:rotate(-18deg)}}
    @keyframes oa-orelhinha{0%,92%,100%{transform:rotate(0)}95%{transform:rotate(-4deg)}}
    @keyframes oa-balao{from{opacity:0;transform:translate(-50%,-80%) scale(.8)}}
    @keyframes oa-particula{0%{opacity:0;transform:translateY(0) scale(.6)}20%{opacity:1}100%{opacity:0;transform:translateY(-40px) scale(1.1)}}
    @keyframes oa-respira{50%{transform:scale(1.02,.985)}}
    @keyframes oa-pisca{0%,94%,100%{transform:scaleY(1)}97%{transform:scaleY(.08)}}
    @keyframes oa-fala{0%,100%{transform:rotate(0)}30%{transform:rotate(-2.2deg)}70%{transform:rotate(2deg)}}
    @keyframes oa-orelha{50%{transform:scaleY(1.08)}}
    @keyframes oa-some{50%{opacity:.25}}
    @keyframes oa-balanca{50%{transform:rotate(-5deg)}}
    @keyframes oa-pula{50%{transform:translateY(-6%)}}
    @keyframes oa-susto{40%{transform:scale(1.07)}}
    @keyframes oa-sobe{0%{opacity:0;transform:translateY(4px)}40%{opacity:1}100%{opacity:0;transform:translateY(-12px)}}
    @media (prefers-reduced-motion: reduce){.optimus-avatar *{animation:none!important}}`;

  // Volume (0 a 1) vira formato de boca. Alterna "a"/"o"/"e" para não parecer um boneco
  // de boca única quando a voz está alta.
  function visemaDoNivel(n, passo) {
    if (n < 0.07) return "";
    if (n < 0.2) return "m";
    if (n < 0.4) return passo % 2 ? "i" : "e";
    return ["a", "o", "a", "e"][passo % 4];
  }

  function criar(alvo, cfg = {}) {
    if (!document.getElementById("estilo-avatar")) {
      const s = document.createElement("style");
      s.id = "estilo-avatar";
      s.textContent = ESTILO;
      document.head.appendChild(s);
    }
    alvo.style.position = alvo.style.position || "relative";
    let atual = "neutro", parado = Date.now(), brinquedo = null, timerVolta = null;
    let visema = "", passo = 0, ultimoNivel = 0, falaSozinha = null;
    let olharX = 0, olharY = 0;
    const aplicarOlhar = () => {
      // Em aba escondida o tamanho é 0 e a conta dá NaN: olha para frente.
      if (!Number.isFinite(olharX)) olharX = 0;
      if (!Number.isFinite(olharY)) olharY = 0;
      const olhos = alvo.querySelector(".olhos"), cab = alvo.querySelector(".olhar");
      if (olhos) olhos.setAttribute("transform", `translate(${olharX * 2.6} ${olharY * 2.2})`);
      if (cab) cab.setAttribute("transform", `rotate(${olharX * 4} 60 80)`);
    };
    const desenhar = () => {
      const balao = alvo.querySelector(".avatar-balao");
      alvo.innerHTML = svg(cfg, atual, visema);
      if (balao) alvo.appendChild(balao);
      aplicarOlhar();
    };
    const tirarBrinquedo = () => { if (brinquedo) { brinquedo.remove(); brinquedo = null; } };
    const trocarBoca = () => {
      const g = alvo.querySelector(".boca");
      if (!g) return desenhar();
      const n = normalizar(cfg);
      if (!(MASCARAS[n.mascara] || {}).cobreBoca) g.innerHTML = boca(atual, visema, paletaBoca(n));
    };

    function expressao(nome, segundos) {
      if (!EXPRESSOES.includes(nome)) nome = "neutro";
      clearTimeout(timerVolta);
      if (nome !== "dormindo") { parado = Date.now(); tirarBrinquedo(); }
      if (nome !== atual) { atual = nome; desenhar(); }
      if (segundos) timerVolta = setTimeout(() => expressao("neutro"), segundos * 1000);
    }

    // Lip-sync: chamado várias vezes por segundo com o volume da voz que está tocando.
    function nivel(n) {
      ultimoNivel = Date.now();
      n = Math.max(0, Math.min(1, Number(n) || 0));
      if (n > 0.07 && atual !== "falando") expressao("falando");
      passo++;
      const novo = visemaDoNivel(n, passo);
      if (novo !== visema) { visema = novo; trocarBoca(); }
    }

    function falar(sim) {
      clearInterval(falaSozinha);
      if (!sim) { visema = ""; if (atual === "falando") expressao("neutro"); else trocarBoca(); return; }
      expressao("falando");
      // Sem medida do áudio (voz do sistema, outra janela): boca anima sozinha.
      falaSozinha = setInterval(() => {
        if (Date.now() - ultimoNivel < 300) return;
        passo++;
        const n = Math.random() < 0.18 ? 0 : 0.25 + Math.random() * 0.6;
        const novo = visemaDoNivel(n, passo);
        if (novo !== visema) { visema = novo; trocarBoca(); }
      }, 110);
    }

    // Brincadeiras quando fica parado: mosquinha que os olhos seguem, bolinha e cochilo.
    function brincar(tipo) {
      tirarBrinquedo();
      brinquedo = document.createElement("div");
      brinquedo.className = "avatar-brinquedo";
      const t0 = performance.now();
      brinquedo.innerHTML = tipo === "mosca"
        ? '<svg width="10" height="8"><ellipse cx="5" cy="5" rx="2.4" ry="2" fill="#333"/><ellipse cx="3" cy="2.5" rx="2" ry="1.4" fill="#cde" opacity=".8"/><ellipse cx="7" cy="2.5" rx="2" ry="1.4" fill="#cde" opacity=".8"/></svg>'
        : '<svg width="12" height="12"><circle cx="6" cy="6" r="5" fill="#ff7a59"/><path d="M2 5 Q6 8 10 5" stroke="#fff" fill="none"/></svg>';
      alvo.appendChild(brinquedo);
      const passoAnim = (agora) => {
        if (!brinquedo) return;
        const t = (agora - t0) / 1000, w = alvo.clientWidth, h = alvo.clientHeight;
        let x, y;
        if (tipo === "mosca") { x = w / 2 + Math.cos(t * 2.3) * w * 0.55; y = h * 0.25 + Math.sin(t * 3.1) * h * 0.2; }
        else { x = w * 0.5 + Math.sin(t * 1.4) * w * 0.4; y = h * 0.88 - Math.abs(Math.sin(t * 3.2)) * h * 0.35; }
        brinquedo.style.left = x + "px"; brinquedo.style.top = y + "px";
        olharX = Math.max(-1, Math.min(1, (x - w / 2) / w * 2.6));
        olharY = Math.max(-1, Math.min(1, (y - h * 0.4) / h * 2.6));
        aplicarOlhar();
        if (t < 8) requestAnimationFrame(passoAnim); else { tirarBrinquedo(); olharX = olharY = 0; desenhar(); parado = Date.now(); }
      };
      requestAnimationFrame(passoAnim);
    }

    setInterval(() => {
      if (atual !== "neutro" && atual !== "dormindo") return;
      const ocioso = (Date.now() - parado) / 1000;
      if (ocioso > 120 && atual !== "dormindo") { tirarBrinquedo(); atual = "dormindo"; desenhar(); }
      else if (ocioso > 25 && !brinquedo && atual === "neutro" && Math.random() < 0.15)
        brincar(Math.random() < 0.5 ? "mosca" : "bolinha");
    }, 4000);

    // ---------------------------------------------------------------- interação
    // Olhos e cabeça seguem o mouse; clique, carinho (passar o mouse para lá e para cá na
    // cabeça), arrastar e soltar, duplo clique. Cada gesto avisa quem usa o avatar.
    const ouvintes = [];
    const avisar = (tipo) => ouvintes.forEach((f) => { try { f(tipo); } catch (e) { console.warn(e); } });
    let timerBalao = null;
    function balao(texto, segundos = 2.4) {
      alvo.querySelector(".avatar-balao")?.remove();
      clearTimeout(timerBalao);
      if (!texto) return;
      const b = document.createElement("div");
      b.className = "avatar-balao";
      b.textContent = texto;
      alvo.appendChild(b);
      timerBalao = setTimeout(() => b.remove(), segundos * 1000);
    }
    function particulas(simbolo, n = 4) {
      for (let i = 0; i < n; i++) {
        const p = document.createElement("span");
        p.className = "avatar-particula";
        p.textContent = simbolo;
        p.style.left = 25 + Math.random() * 50 + "%";
        p.style.top = 10 + Math.random() * 30 + "%";
        p.style.animationDelay = i * 0.12 + "s";
        alvo.appendChild(p);
        setTimeout(() => p.remove(), 1600 + i * 120);
      }
    }
    const FALAS = {
      clique: ["Oi! 👋", "Tô aqui!", "Pode pedir!", "Hehe", "Precisa de algo?"],
      barriga: ["Hihi, cócegas!", "Ei, isso faz cócegas!", "Hahaha"],
      carinho: ["Que carinho bom ♥", "Hmm… gostei!", "Obrigado ♥"],
      tonto: ["Calma, tô tonto!", "Uou, devagar!"],
      solto: ["Ufa!", "Wiii!", "De volta!"],
      acordou: ["Hã? Tô acordado!", "Só descansando os olhos…"],
    };
    const sortear = (lista) => lista[Math.floor(Math.random() * lista.length)];
    const reagir = (expr, fala, segundos = 1.8) => { expressao(expr, segundos); if (cfg.baloes !== false) balao(sortear(FALAS[fala])); };

    if (cfg.interativo !== false) {
      alvo.classList.add("avatar-interativo");
      alvo.title = alvo.title || "Clique, faça carinho na cabeça ou arraste";
      let quadro = 0, cliques = [], ultimoX = null, direcao = 0, viradas = [], press = null;
      const centro = () => {
        const r = alvo.getBoundingClientRect();
        return { r, cx: r.left + r.width / 2, cy: r.top + r.height * 0.38 };
      };
      document.addEventListener("pointermove", (ev) => {
        if (quadro || press?.arrastando) return;
        quadro = requestAnimationFrame(() => {
          quadro = 0;
          if (brinquedo || !alvo.isConnected) return;
          const { r, cx, cy } = centro();
          const alcance = Math.max(240, r.width * 2.5);
          olharX = Math.max(-1, Math.min(1, (ev.clientX - cx) / alcance));
          olharY = Math.max(-1, Math.min(1, (ev.clientY - cy) / alcance));
          aplicarOlhar();
        });
      }, { passive: true });
      document.addEventListener("pointerleave", () => { olharX = olharY = 0; aplicarOlhar(); });

      alvo.addEventListener("pointerenter", () => {
        parado = Date.now();
        if (atual === "dormindo") reagir("surpreso", "acordou", 1.4);
      });
      // Carinho: mexer o mouse de um lado para o outro sobre a cabeça.
      alvo.addEventListener("pointermove", (ev) => {
        const r = alvo.getBoundingClientRect();
        if (press?.arrastando || ev.clientY > r.top + r.height * 0.55) { ultimoX = null; return; }
        if (ultimoX !== null) {
          const d = Math.sign(ev.clientX - ultimoX);
          if (d && d !== direcao) { viradas.push(Date.now()); direcao = d; }
        }
        ultimoX = ev.clientX;
        viradas = viradas.filter((t) => Date.now() - t < 1300);
        if (viradas.length >= 4 && atual !== "apaixonado") {
          viradas = [];
          reagir("apaixonado", "carinho", 2.6);
          particulas("♥", 4);
          avisar("carinho");
        }
      });
      alvo.addEventListener("pointerdown", (ev) => {
        press = { x: ev.clientX, y: ev.clientY, arrastando: false, inicio: Date.now(), dist: 0 };
        alvo.setPointerCapture?.(ev.pointerId);
      });
      alvo.addEventListener("pointermove", (ev) => {
        if (!press) return;
        const dx = ev.clientX - press.x, dy = ev.clientY - press.y;
        if (!press.arrastando && Math.hypot(dx, dy) > 8) {
          press.arrastando = true;
          alvo.classList.add("arrastando");
          expressao("surpreso");
          avisar("arrastar");
        }
        if (press.arrastando) {
          press.dist += Math.hypot(dx - (press.ux || 0), dy - (press.uy || 0));
          press.ux = dx; press.uy = dy;
          const svgEl = alvo.querySelector("svg");
          if (svgEl) svgEl.style.transform = `translate(${dx}px, ${dy}px) rotate(${Math.max(-25, Math.min(25, dx / 4))}deg)`;
        }
      });
      const soltar = (ev) => {
        if (!press) return;
        const p = press;
        press = null;
        alvo.classList.remove("arrastando");
        const svgEl = alvo.querySelector("svg");
        if (svgEl) svgEl.style.transform = "";
        if (p.arrastando) {
          const tempo = (Date.now() - p.inicio) / 1000;
          if (p.dist / Math.max(tempo, 0.1) > 1600) { reagir("confuso", "tonto", 2); particulas("💫", 3); }
          else reagir("feliz", "solto", 1.4);
          return;
        }
        if (ev.type === "pointercancel") return;
        cliques = cliques.filter((t) => Date.now() - t < 1500);
        cliques.push(Date.now());
        if (cliques.length >= 5) { cliques = []; reagir("confuso", "tonto", 2); particulas("💫", 3); avisar("tonto"); return; }
        const r = alvo.getBoundingClientRect();
        const naBarriga = ev.clientY > r.top + r.height * 0.62;
        if (atual === "dormindo") reagir("surpreso", "acordou", 1.4);
        else if (naBarriga) { reagir("feliz", "barriga", 1.6); particulas("✨", 2); }
        else reagir(Math.random() < 0.3 ? "surpreso" : "feliz", "clique", 1.5);
        avisar("clique");
      };
      alvo.addEventListener("pointerup", soltar);
      alvo.addEventListener("pointercancel", soltar);
      alvo.addEventListener("dblclick", () => avisar("duplo"));
    }

    desenhar();
    return {
      expressao, brincar, nivel, falar, balao,
      aoInteragir(fn) { if (typeof fn === "function") ouvintes.push(fn); },
      configurar(novo) {
        const antes = JSON.stringify(cfg);
        Object.assign(cfg, novo || {});
        if (JSON.stringify(cfg) !== antes) desenhar();
      },
      get atual() { return atual; },
    };
  }

  window.OptimusAvatar = { criar, svg, normalizar, EXPRESSOES, OLHOS, ROUPAS, CHAPEUS, ROSTOS, PESCOCOS,
    VISUAIS, ACESSORIOS, ESPECIES, CABELOS, BARBAS, MASCARAS, CALCAS, CALCADOS, LUVAS, MAOS, ESTILOS, PERSONAGENS, tom };
})();
