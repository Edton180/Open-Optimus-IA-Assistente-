/* Personagem do Optimus (versão 2): hamster de corpo inteiro em SVG com sombreado, olhos
   com brilho, piscar, 13 expressões, boca que acompanha a voz (lip-sync) e guarda-roupa:
   roupas, chapéus, óculos, coisas no pescoço e visuais prontos. Desenho próprio do projeto.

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
  const OLHOS = ["redondos", "grandes", "pontinhos"];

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

  // Visuais prontos: um clique veste tudo.
  const VISUAIS = {
    classico: { nome: "Clássico", roupa: "nenhuma", chapeu: "nenhum", rosto: "nenhum", pescoco: "nenhum" },
    casual: { nome: "Casual", roupa: "camiseta", chapeu: "bone", rosto: "nenhum", pescoco: "nenhum" },
    executivo: { nome: "Executivo", roupa: "terno", chapeu: "nenhum", rosto: "oculos", pescoco: "nenhum" },
    gamer: { nome: "Gamer", roupa: "gamer", chapeu: "fone", rosto: "nenhum", pescoco: "nenhum" },
    chef: { nome: "Chef", roupa: "chef", chapeu: "chef", rosto: "bigode", pescoco: "nenhum" },
    astronauta: { nome: "Astronauta", roupa: "astronauta", chapeu: "capacete", rosto: "nenhum", pescoco: "nenhum" },
    mago: { nome: "Mago", roupa: "mago", chapeu: "mago", rosto: "nenhum", pescoco: "nenhum" },
    praia: { nome: "Praia", roupa: "havaiana", chapeu: "palha", rosto: "escuros", pescoco: "nenhum" },
    inverno: { nome: "Inverno", roupa: "inverno", chapeu: "gorro", rosto: "nenhum", pescoco: "cachecol" },
    festa: { nome: "Festa", roupa: "vestido", chapeu: "festa", rosto: "coracao", pescoco: "colar" },
    torcedor: { nome: "Torcedor", roupa: "futebol", chapeu: "nenhum", rosto: "nenhum", pescoco: "medalha" },
    cientista: { nome: "Cientista", roupa: "jaleco", chapeu: "nenhum", rosto: "oculos", pescoco: "nenhum" },
    dorminhoco: { nome: "Dorminhoco", roupa: "pijama", chapeu: "touca", rosto: "nenhum", pescoco: "nenhum" },
    cowboy: { nome: "Cowboy", roupa: "jaqueta", chapeu: "cowboy", rosto: "nenhum", pescoco: "borboleta" },
    realeza: { nome: "Realeza", roupa: "realeza", chapeu: "coroa", rosto: "monoculo", pescoco: "nenhum" },
    artista: { nome: "Artista", roupa: "moletom", chapeu: "boina", rosto: "nenhum", pescoco: "nenhum" },
  };

  // Configuração antiga (um "acessorio" só) continua funcionando.
  const ANTIGOS = { aureola: ["chapeu", "aureola"], cartola: ["chapeu", "cartola"], coroa: ["chapeu", "coroa"],
    chapeu: ["chapeu", "palha"], laco: ["chapeu", "laco"], fone: ["chapeu", "fone"], bone: ["chapeu", "bone"],
    flor: ["chapeu", "flores"], oculos: ["rosto", "oculos"], oculos_escuros: ["rosto", "escuros"],
    cachecol: ["pescoco", "cachecol"], gravata: ["pescoco", "gravata"] };
  const ACESSORIOS = ["nenhum", ...Object.keys(ANTIGOS)];

  function normalizar(cfg) {
    const c = Object.assign({}, cfg || {});
    if (c.visual && VISUAIS[c.visual]) for (const k of ["roupa", "chapeu", "rosto", "pescoco"]) if (!c[k]) c[k] = VISUAIS[c.visual][k];
    const antigo = ANTIGOS[c.acessorio];
    if (antigo && (!c[antigo[0]] || c[antigo[0]] === "nenhum")) c[antigo[0]] = antigo[1];
    return c;
  }

  // ------------------------------------------------------------------ rosto
  const OLHO_Y = 58, BOCA_Y = 76;
  function olho(x, expr, estilo, uid) {
    const r = estilo === "grandes" ? 8.4 : estilo === "pontinhos" ? 3.4 : 6.4;
    const linha = (d) => `<path d="${d}" stroke="#2b1d14" stroke-width="2.6" fill="none" stroke-linecap="round"/>`;
    if (expr === "dormindo") return linha(`M${x - 6} ${OLHO_Y} Q${x} ${OLHO_Y + 5} ${x + 6} ${OLHO_Y}`);
    if (expr === "cansado") return linha(`M${x - 6} ${OLHO_Y + 1} H${x + 6}`) + `<path d="M${x - 5} ${OLHO_Y + 1} Q${x} ${OLHO_Y + 6} ${x + 5} ${OLHO_Y + 1}" fill="#2b1d14"/>`;
    if (expr === "feliz" || expr === "sucesso") return linha(`M${x - 6} ${OLHO_Y + 2} Q${x} ${OLHO_Y - 6} ${x + 6} ${OLHO_Y + 2}`);
    if (expr === "apaixonado") return `<path d="M${x} ${OLHO_Y + 6} l-6.5 -6.5 a3.6 3.6 0 0 1 6.5 -4 a3.6 3.6 0 0 1 6.5 4z" fill="#ff3d6e"/><circle cx="${x - 2.6}" cy="${OLHO_Y - 2.6}" r="1.3" fill="#fff"/>`;
    if (expr === "erro") return linha(`M${x - 5} ${OLHO_Y - 5} l10 10 M${x + 5} ${OLHO_Y - 5} l-10 10`);
    const rr = expr === "surpreso" ? r * 1.3 : r;
    const dy = expr === "pensando" ? -2.5 : 0, dx = expr === "pensando" ? 1.5 : 0;
    return `<g class="olho"><circle cx="${x + dx}" cy="${OLHO_Y + dy}" r="${rr}" fill="url(#iris-${uid})"/>` +
      `<circle cx="${x + dx + rr * 0.34}" cy="${OLHO_Y + dy - rr * 0.38}" r="${Math.max(1, rr * 0.36)}" fill="#fff"/>` +
      `<circle cx="${x + dx - rr * 0.36}" cy="${OLHO_Y + dy + rr * 0.36}" r="${Math.max(0.6, rr * 0.15)}" fill="#fff" opacity=".85"/></g>`;
  }

  const SOBRANCELHAS = {
    triste: [[36, 49, 50, 45], [70, 45, 84, 49]], erro: [[36, 45, 50, 49], [70, 49, 84, 45]],
    surpreso: [[36, 46, 50, 44], [70, 44, 84, 46]], confuso: [[36, 47, 50, 47], [70, 43, 84, 46]],
    pensando: [[36, 48, 50, 47], [70, 44, 84, 46]], cansado: [[36, 49, 50, 49], [70, 49, 84, 49]],
  };

  // Formas da boca: fechada por expressão e aberta (visemas) quando fala.
  function boca(expr, visema) {
    const tr = 'stroke="#3b2018" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round"';
    const aberta = (rx, ry) => `<ellipse cx="60" cy="${BOCA_Y + 1}" rx="${rx}" ry="${ry}" fill="#7a2c2a" stroke="#3b2018" stroke-width="1.6"/>` +
      `<ellipse cx="60" cy="${BOCA_Y + 1 + ry * 0.45}" rx="${rx * 0.6}" ry="${ry * 0.38}" fill="#ef7a87"/>` +
      (ry > 2.4 ? `<rect x="57.4" y="${BOCA_Y + 1 - ry + 0.6}" width="5.2" height="${Math.min(3.4, ry * 0.7)}" rx=".8" fill="#fff"/><path d="M60 ${BOCA_Y + 1 - ry + 0.6} v${Math.min(3.4, ry * 0.7)}" stroke="#e6e0d8" stroke-width=".6"/>` : "");
    if (visema && visema !== "m") return { a: aberta(5.4, 5.2), e: aberta(7, 3), o: aberta(3.8, 4.8), i: aberta(6, 1.8) }[visema] || aberta(5, 4);
    switch (expr) {
      case "feliz": case "apaixonado": return `<path d="M50 ${BOCA_Y - 2} Q60 ${BOCA_Y + 10} 70 ${BOCA_Y - 2}" fill="#7a2c2a" stroke="#3b2018" stroke-width="1.8"/><rect x="57.4" y="${BOCA_Y - 1.6}" width="5.2" height="3.2" rx=".8" fill="#fff"/>`;
      case "sucesso": return aberta(7.5, 5.5);
      case "surpreso": return aberta(3.6, 4.6);
      case "falando": return aberta(5, 3.6);
      case "triste": case "erro": return `<path d="M52 ${BOCA_Y + 3} Q60 ${BOCA_Y - 3} 68 ${BOCA_Y + 3}" ${tr}/>`;
      case "confuso": return `<path d="M52 ${BOCA_Y + 1} Q56 ${BOCA_Y - 2} 60 ${BOCA_Y + 1} T68 ${BOCA_Y}" ${tr}/>`;
      case "pensando": return `<path d="M54 ${BOCA_Y + 1} L66 ${BOCA_Y - 1}" ${tr}/>`;
      case "dormindo": return `<ellipse cx="60" cy="${BOCA_Y + 1}" rx="2.2" ry="2.6" fill="#7a2c2a"/>`;
      default: return `<path d="M52 ${BOCA_Y - 1} Q56 ${BOCA_Y + 3} 60 ${BOCA_Y - 1} Q64 ${BOCA_Y + 3} 68 ${BOCA_Y - 1}" ${tr}/>`;
    }
  }

  let contador = 0;
  function svg(cfgEntrada, expr = "neutro", visema = "") {
    const cfg = normalizar(cfgEntrada);
    const uid = "oa" + (++contador);
    const cor = cfg.cor || "#e8a96b", escuro = tom(cor, -0.22), claro = tom(cor, 0.28);
    const roupa = ROUPAS[cfg.roupa] || ROUPAS.nenhuma;
    const corRoupa = roupa.cor || cor;
    const chapeu = cfg.chapeu || "nenhum";
    const contorno = `stroke="${tom(cor, -0.42)}" stroke-width="1.3" stroke-opacity=".55"`;
    const brilho = expr === "apaixonado" || expr === "feliz" || expr === "sucesso" ? 0.95 : 0.6;

    const defs = `<defs>
      <radialGradient id="pelo-${uid}" cx="40%" cy="32%" r="75%"><stop offset="0" stop-color="${claro}"/><stop offset=".55" stop-color="${cor}"/><stop offset="1" stop-color="${escuro}"/></radialGradient>
      <radialGradient id="creme-${uid}" cx="50%" cy="35%" r="70%"><stop offset="0" stop-color="#fffaf2"/><stop offset="1" stop-color="#f1d6ba"/></radialGradient>
      <radialGradient id="orelha-${uid}" cx="50%" cy="45%" r="60%"><stop offset="0" stop-color="#ffc9c4"/><stop offset="1" stop-color="#e99a98"/></radialGradient>
      <radialGradient id="iris-${uid}" cx="45%" cy="40%" r="65%"><stop offset="0" stop-color="${cfg.olhos === "grandes" ? "#7a4a22" : "#4a3020"}"/><stop offset="1" stop-color="#120905"/></radialGradient>
      <radialGradient id="rubor-${uid}" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#ff8f9a" stop-opacity="${brilho}"/><stop offset="1" stop-color="#ff8f9a" stop-opacity="0"/></radialGradient>
      <linearGradient id="roupa-${uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${tom(corRoupa, 0.12)}"/><stop offset="1" stop-color="${tom(corRoupa, -0.12)}"/></linearGradient>
      <radialGradient id="luz-${uid}" cx="50%" cy="0%" r="80%"><stop offset="0" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
      <filter id="sombra-${uid}" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="1.6" stdDeviation="1.6" flood-color="#000" flood-opacity=".28"/></filter>
      <clipPath id="corpo-${uid}"><ellipse cx="60" cy="111" rx="30" ry="24"/></clipPath>
      <clipPath id="bracos-${uid}"><ellipse cx="33" cy="106" rx="7.5" ry="11.5" transform="rotate(22 33 106)"/><ellipse cx="87" cy="106" rx="7.5" ry="11.5" transform="rotate(-22 87 106)"/></clipPath>
    </defs>`;

    const pes = `<ellipse cx="60" cy="137" rx="30" ry="3.4" fill="#000" opacity=".18"/>
      <ellipse cx="46" cy="133" rx="10" ry="5" fill="url(#pelo-${uid})" ${contorno}/><ellipse cx="74" cy="133" rx="10" ry="5" fill="url(#pelo-${uid})" ${contorno}/>
      <ellipse cx="46" cy="134.5" rx="5" ry="2" fill="#f2b3ae"/><ellipse cx="74" cy="134.5" rx="5" ry="2" fill="#f2b3ae"/>
      <g fill="#f2b3ae"><circle cx="40" cy="131.6" r="1.3"/><circle cx="44" cy="130.6" r="1.3"/><circle cx="76" cy="130.6" r="1.3"/><circle cx="80" cy="131.6" r="1.3"/></g>`;
    const corpo = `<ellipse cx="60" cy="111" rx="30" ry="24" fill="url(#pelo-${uid})" ${contorno}/>
      <ellipse cx="60" cy="115" rx="18" ry="15" fill="url(#creme-${uid})"/>`;
    const sombraCabeca = `<g clip-path="url(#corpo-${uid})"><ellipse cx="60" cy="88" rx="30" ry="9" fill="#000" opacity=".16"/></g>`;
    const veste = roupa.tronco ? `<g clip-path="url(#corpo-${uid})">${roupa.tronco(corRoupa).replace("ROUPA_GRAD", `url(#roupa-${uid})`)}</g>` : "";
    const bracos = `<ellipse cx="33" cy="106" rx="7.5" ry="11.5" transform="rotate(22 33 106)" fill="url(#pelo-${uid})" ${contorno}/>
      <ellipse cx="87" cy="106" rx="7.5" ry="11.5" transform="rotate(-22 87 106)" fill="url(#pelo-${uid})" ${contorno}/>
      <ellipse cx="29.5" cy="115" rx="3.2" ry="2.4" fill="#f2b3ae"/><ellipse cx="90.5" cy="115" rx="3.2" ry="2.4" fill="#f2b3ae"/>`;
    const manga = roupa.tronco && roupa.manga !== null
      ? `<g clip-path="url(#bracos-${uid})"><rect x="20" y="88" width="80" height="${roupa.nome === "Vestido" ? 12 : 21}" fill="url(#roupa-${uid})"/></g>` : "";
    const frente = roupa.frente ? roupa.frente(corRoupa) : "";
    const pescoco = (PESCOCOS[cfg.pescoco] || PESCOCOS.nenhum).d;

    const orelhas = `<g class="orelhas">
      <ellipse cx="27" cy="25" rx="12.5" ry="12" fill="url(#pelo-${uid})" ${contorno}/><ellipse cx="27" cy="26" rx="7.5" ry="7.2" fill="url(#orelha-${uid})"/>
      <ellipse cx="93" cy="25" rx="12.5" ry="12" fill="url(#pelo-${uid})" ${contorno}/><ellipse cx="93" cy="26" rx="7.5" ry="7.2" fill="url(#orelha-${uid})"/>
      <path d="M21 23 Q27 17 33 23" stroke="#fff" stroke-opacity=".35" stroke-width="1.6" fill="none" stroke-linecap="round"/>
      <path d="M87 23 Q93 17 99 23" stroke="#fff" stroke-opacity=".35" stroke-width="1.6" fill="none" stroke-linecap="round"/></g>`;
    const cabeca = `<ellipse cx="31" cy="69" rx="15" ry="13" fill="url(#pelo-${uid})"/><ellipse cx="89" cy="69" rx="15" ry="13" fill="url(#pelo-${uid})"/>
      <ellipse cx="60" cy="54" rx="40" ry="35" fill="url(#pelo-${uid})" ${contorno}/>
      <ellipse cx="60" cy="40" rx="30" ry="18" fill="url(#luz-${uid})"/>
      <path d="M54 20 Q60 12 66 20 Q60 17 54 20Z" fill="${escuro}" opacity=".7"/>
      <path d="M60 52 C44 52 32 60 32 72 C32 84 46 90 60 90 C74 90 88 84 88 72 C88 60 76 52 60 52Z" fill="url(#creme-${uid})"/>
      <ellipse cx="45" cy="34" rx="12" ry="6" fill="#fff" opacity=".13" transform="rotate(-20 45 34)"/>`;
    const sob = (SOBRANCELHAS[expr] || []).map(([x1, y1, x2, y2]) =>
      `<path d="M${x1} ${y1} L${x2} ${y2}" stroke="${tom(cor, -0.5)}" stroke-width="2.4" stroke-linecap="round"/>`).join("");
    const rosto = `<ellipse cx="36" cy="72" rx="9" ry="6" fill="url(#rubor-${uid})"/><ellipse cx="84" cy="72" rx="9" ry="6" fill="url(#rubor-${uid})"/>
      <g class="olhos">${olho(44, expr, cfg.olhos, uid)}${olho(76, expr, cfg.olhos, uid)}</g>${sob}
      <path d="M56 67 Q60 64.6 64 67 Q60 71.6 56 67Z" fill="#d9776a"/><ellipse cx="59" cy="66.6" rx="1.3" ry=".7" fill="#fff" opacity=".7"/>
      <g stroke="${tom(cor, -0.35)}" stroke-width=".8" opacity=".45" stroke-linecap="round"><path d="M40 72 L27 70 M40 75 L28 77 M80 72 L93 70 M80 75 L92 77"/></g>
      <g class="boca">${boca(expr, visema)}</g>`;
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

    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${cfg.recorte === "busto" ? "-8 -30 136 136" : "-6 -32 132 174"}" class="optimus-avatar expr-${expr}" role="img" aria-label="${cfg.nome || "Optimus"}: ${expr}">${defs}
      <g class="corpo-todo" filter="url(#sombra-${uid})">${pes}<g class="tronco">${corpo}${sombraCabeca}${veste}${bracos}${manga}${frente}${pescoco}</g>
      <g class="olhar"><g class="cabeca">${orelhas}${cabeca}${rosto}${enfeiteRosto}${enfeiteCabeca}</g>${capacete}</g>${extras}</g></svg>`;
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
      if (g) g.innerHTML = boca(atual, visema); else desenhar();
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
    VISUAIS, ACESSORIOS, tom };
})();
