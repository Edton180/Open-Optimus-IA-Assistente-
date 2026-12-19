/* Personagem do Optimus: o hamster da logo, em SVG, com 13 expressões, acessórios e
   brincadeiras quando fica parado (mosquinha, bolinha, cochilo). Desenho próprio do projeto.
   Uso: const a = OptimusAvatar.criar(elemento, {cor, olhos, acessorio}); a.expressao("feliz"); */
(function () {
  const EXPRESSOES = ["neutro", "ouvindo", "pensando", "falando", "feliz", "surpreso", "cansado",
    "dormindo", "erro", "sucesso", "triste", "confuso", "apaixonado"];
  const ACESSORIOS = ["nenhum", "aureola", "oculos", "oculos_escuros", "chapeu", "cartola", "coroa",
    "laco", "fone", "cachecol", "gravata", "bone", "flor"];
  const OLHOS = ["redondos", "grandes", "pontinhos"];

  // Boca e olhos por expressão (coordenadas no quadro 100x100).
  const BOCAS = {
    neutro: "M44 66 Q50 69 56 66", ouvindo: "M45 66 Q50 68 55 66", pensando: "M45 67 L55 66",
    falando: "M44 64 Q50 74 56 64 Z", feliz: "M41 63 Q50 74 59 63", surpreso: "M47 66 a3 4 0 1 0 6 0 a3 4 0 1 0 -6 0",
    cansado: "M45 68 Q50 66 55 68", dormindo: "M46 67 Q50 69 54 67", erro: "M43 69 Q50 63 57 69",
    sucesso: "M40 62 Q50 76 60 62 Z", triste: "M43 70 Q50 64 57 70", confuso: "M44 67 Q47 64 50 67 T56 67",
    apaixonado: "M42 63 Q50 73 58 63",
  };

  function olho(x, expr, estilo) {
    const r = estilo === "grandes" ? 6 : estilo === "pontinhos" ? 2.6 : 4.4;
    if (expr === "dormindo" || expr === "cansado")
      return `<path d="M${x - 5} 50 Q${x} ${expr === "dormindo" ? 54 : 52} ${x + 5} 50" stroke="#2b1d14" stroke-width="2.2" fill="none" stroke-linecap="round"/>`;
    if (expr === "feliz" || expr === "sucesso")
      return `<path d="M${x - 5} 51 Q${x} 45 ${x + 5} 51" stroke="#2b1d14" stroke-width="2.4" fill="none" stroke-linecap="round"/>`;
    if (expr === "apaixonado")
      return `<path d="M${x} 53 l-4.5 -4.5 a2.6 2.6 0 0 1 4.5 -2.8 a2.6 2.6 0 0 1 4.5 2.8 z" fill="#e2466b"/>`;
    if (expr === "erro")
      return `<path d="M${x - 4} 46 l8 8 M${x + 4} 46 l-8 8" stroke="#2b1d14" stroke-width="2.4" stroke-linecap="round"/>`;
    const rr = expr === "surpreso" ? r * 1.35 : r;
    const dy = expr === "pensando" ? -2 : 0;
    return `<g class="olho"><circle cx="${x}" cy="${50 + dy}" r="${rr}" fill="#2b1d14"/>` +
      `<circle class="brilho" cx="${x + rr * 0.35}" cy="${50 + dy - rr * 0.4}" r="${Math.max(0.9, rr * 0.33)}" fill="#fff"/></g>`;
  }

  const DESENHO_ACESSORIO = {
    nenhum: "",
    aureola: '<ellipse cx="50" cy="10" rx="18" ry="4.5" fill="none" stroke="#ffd54a" stroke-width="3"/>',
    oculos: '<g fill="none" stroke="#333" stroke-width="2"><circle cx="38" cy="50" r="8"/><circle cx="62" cy="50" r="8"/><path d="M46 50h8"/></g>',
    oculos_escuros: '<g fill="#111"><rect x="29" y="44" width="18" height="11" rx="4"/><rect x="53" y="44" width="18" height="11" rx="4"/><rect x="46" y="47" width="8" height="2.5"/></g>',
    chapeu: '<g fill="#8a5a2b"><ellipse cx="50" cy="22" rx="30" ry="5"/><path d="M34 22 Q36 6 50 6 Q64 6 66 22 Z"/></g>',
    cartola: '<g fill="#1d1d1f"><rect x="36" y="2" width="28" height="20" rx="2"/><ellipse cx="50" cy="22" rx="24" ry="4"/></g><rect x="36" y="16" width="28" height="3" fill="#c33"/>',
    coroa: '<path d="M34 22 L36 8 L43 16 L50 5 L57 16 L64 8 L66 22 Z" fill="#ffc531" stroke="#c9901a"/>',
    laco: '<g fill="#ff6fa5"><path d="M62 16 l12 -7 v14 z"/><path d="M62 16 l-12 -7 v14 z"/><circle cx="62" cy="16" r="3.5"/></g>',
    fone: '<path d="M22 52 Q22 14 50 14 Q78 14 78 52" fill="none" stroke="#333" stroke-width="4"/><rect x="16" y="46" width="9" height="16" rx="4" fill="#4a7dff"/><rect x="75" y="46" width="9" height="16" rx="4" fill="#4a7dff"/>',
    cachecol: '<path d="M28 76 Q50 86 72 76 L72 82 Q50 92 28 82 Z" fill="#d84a3a"/><rect x="60" y="80" width="8" height="14" rx="2" fill="#d84a3a"/>',
    gravata: '<path d="M46 80 h8 l-2 4 l3 12 l-5 4 l-5 -4 l3 -12 z" fill="#3156c9"/>',
    bone: '<path d="M28 26 Q30 10 50 10 Q70 10 72 26 Z" fill="#2e9a5a"/><path d="M50 26 h30 q-4 5 -30 4 z" fill="#25814b"/>',
    flor: '<g transform="translate(70 18)"><circle r="4" fill="#ffd23f"/><g fill="#fff"><circle cx="0" cy="-7" r="4"/><circle cx="7" cy="0" r="4"/><circle cx="0" cy="7" r="4"/><circle cx="-7" cy="0" r="4"/></g><circle r="3.5" fill="#ffd23f"/></g>',
  };

  function svg(cfg, expr) {
    const cor = cfg.cor || "#e8a96b";
    const corpo = `
      <ellipse cx="25" cy="26" rx="10" ry="11" fill="${cor}"/><ellipse cx="25" cy="27" rx="5.5" ry="6" fill="#f4b8b0"/>
      <ellipse cx="75" cy="26" rx="10" ry="11" fill="${cor}"/><ellipse cx="75" cy="27" rx="5.5" ry="6" fill="#f4b8b0"/>
      <ellipse cx="50" cy="56" rx="36" ry="34" fill="${cor}"/>
      <ellipse cx="50" cy="66" rx="24" ry="20" fill="#fbe6cf"/>
      <ellipse class="bochecha" cx="31" cy="62" rx="6" ry="4" fill="#f59a9a" opacity="${expr === "apaixonado" || expr === "feliz" ? 0.85 : 0.5}"/>
      <ellipse class="bochecha" cx="69" cy="62" rx="6" ry="4" fill="#f59a9a" opacity="${expr === "apaixonado" || expr === "feliz" ? 0.85 : 0.5}"/>
      <ellipse cx="50" cy="59" rx="3" ry="2.2" fill="#c46f5b"/>`;
    const olhos = olho(38, expr, cfg.olhos) + olho(62, expr, cfg.olhos);
    const boca = `<path class="boca" d="${BOCAS[expr] || BOCAS.neutro}" stroke="#2b1d14" stroke-width="2" fill="${["falando", "sucesso"].includes(expr) ? "#8a3b34" : "none"}" stroke-linecap="round"/>`;
    const extras = {
      pensando: '<g fill="#cfd6e6"><circle cx="82" cy="30" r="3"/><circle cx="88" cy="20" r="4.5"/></g>',
      confuso: '<text x="80" y="28" font-size="16" font-weight="700" fill="#7a8bb5">?</text>',
      erro: '<text x="80" y="28" font-size="16" font-weight="700" fill="#e5484d">!</text>',
      dormindo: '<text class="zz" x="76" y="26" font-size="11" font-weight="700" fill="#8fa3d6">z</text><text class="zz zz2" x="84" y="16" font-size="14" font-weight="700" fill="#8fa3d6">Z</text>',
      sucesso: '<path d="M80 22 l4 4 l8 -9" stroke="#2fb171" stroke-width="3" fill="none" stroke-linecap="round"/>',
      triste: '<path d="M64 56 q2 6 0 8 q-2 -2 0 -8" fill="#7cc3ff"/>',
      ouvindo: '<g class="ondas" stroke="#4a9dff" stroke-width="2" fill="none" stroke-linecap="round"><path d="M10 42 q-4 8 0 16"/><path d="M5 38 q-6 12 0 24"/></g>',
    }[expr] || "";
    const acessorio = DESENHO_ACESSORIO[cfg.acessorio] || "";
    return `<svg viewBox="0 0 100 100" class="optimus-avatar expr-${expr}" role="img" aria-label="${cfg.nome || "Optimus"}: ${expr}">
      <g class="corpo">${corpo}${olhos}${boca}${extras}${acessorio}</g></svg>`;
  }

  const ESTILO = `
    .optimus-avatar{width:100%;height:100%;overflow:visible}
    .optimus-avatar .corpo{transform-origin:50% 90%;animation:respira 3.6s ease-in-out infinite}
    .expr-falando .boca{animation:fala .28s ease-in-out infinite alternate;transform-origin:50% 66%}
    .expr-ouvindo .ondas{animation:pisca 1s ease-in-out infinite}
    .expr-pensando .corpo{animation:balanca 1.6s ease-in-out infinite}
    .expr-feliz .corpo,.expr-sucesso .corpo{animation:pula .6s ease-in-out 2}
    .expr-surpreso .corpo{animation:susto .35s ease-out 1}
    .expr-dormindo .corpo{animation:respira 5s ease-in-out infinite}
    .zz{animation:sobe 2.4s ease-in-out infinite}.zz2{animation-delay:1.2s}
    .avatar-brinquedo{position:absolute;pointer-events:none}
    @keyframes respira{50%{transform:scale(1.025,.985)}}
    @keyframes fala{to{transform:scaleY(.4)}}
    @keyframes pisca{50%{opacity:.25}}
    @keyframes balanca{50%{transform:rotate(-4deg)}}
    @keyframes pula{50%{transform:translateY(-7%)}}
    @keyframes susto{40%{transform:scale(1.08)}}
    @keyframes sobe{0%{opacity:0;transform:translateY(4px)}40%{opacity:1}100%{opacity:0;transform:translateY(-10px)}}
    @media (prefers-reduced-motion: reduce){.optimus-avatar *{animation:none!important}}`;

  function criar(alvo, cfg = {}) {
    if (!document.getElementById("estilo-avatar")) {
      const s = document.createElement("style");
      s.id = "estilo-avatar";
      s.textContent = ESTILO;
      document.head.appendChild(s);
    }
    alvo.style.position = alvo.style.position || "relative";
    let atual = "neutro", parado = Date.now(), brinquedo = null, timerVolta = null;
    const desenhar = () => { alvo.innerHTML = svg(cfg, atual); };
    const tirarBrinquedo = () => { if (brinquedo) { brinquedo.remove(); brinquedo = null; } };

    function expressao(nome, segundos) {
      if (!EXPRESSOES.includes(nome)) nome = "neutro";
      clearTimeout(timerVolta);
      if (nome !== "dormindo") { parado = Date.now(); tirarBrinquedo(); }
      if (nome !== atual) { atual = nome; desenhar(); }
      if (segundos) timerVolta = setTimeout(() => expressao("neutro"), segundos * 1000);
    }

    // Brincadeiras quando fica parado: mosquinha que os olhos seguem, bolinha e cochilo.
    function brincar(tipo) {
      tirarBrinquedo();
      brinquedo = document.createElement("div");
      brinquedo.className = "avatar-brinquedo";
      const t0 = performance.now();
      if (tipo === "mosca") {
        brinquedo.textContent = "•";
        brinquedo.style.cssText += "font-size:12px;color:#333;";
      } else {
        brinquedo.innerHTML = '<svg width="12" height="12"><circle cx="6" cy="6" r="5" fill="#ff7a59"/></svg>';
      }
      alvo.appendChild(brinquedo);
      const passo = (agora) => {
        if (!brinquedo) return;
        const t = (agora - t0) / 1000, w = alvo.clientWidth, h = alvo.clientHeight;
        let x, y;
        if (tipo === "mosca") { x = w / 2 + Math.cos(t * 2.3) * w * 0.55; y = h * 0.25 + Math.sin(t * 3.1) * h * 0.25; }
        else { x = w * 0.5 + Math.sin(t * 1.4) * w * 0.4; y = h * 0.85 - Math.abs(Math.sin(t * 3.2)) * h * 0.4; }
        brinquedo.style.left = x + "px"; brinquedo.style.top = y + "px";
        alvo.querySelectorAll(".olho").forEach((o) => {
          const dx = Math.max(-2, Math.min(2, (x - w / 2) / w * 6)), dy = Math.max(-2, Math.min(2, (y - h / 2) / h * 6));
          o.setAttribute("transform", `translate(${dx} ${dy})`);
        });
        if (t < 8) requestAnimationFrame(passo); else { tirarBrinquedo(); desenhar(); parado = Date.now(); }
      };
      requestAnimationFrame(passo);
    }

    setInterval(() => {
      if (atual !== "neutro" && atual !== "dormindo") return;
      const ocioso = (Date.now() - parado) / 1000;
      if (ocioso > 120 && atual !== "dormindo") { tirarBrinquedo(); atual = "dormindo"; desenhar(); }
      else if (ocioso > 25 && !brinquedo && atual === "neutro" && Math.random() < 0.15)
        brincar(Math.random() < 0.5 ? "mosca" : "bolinha");
    }, 4000);

    desenhar();
    return {
      expressao, brincar,
      configurar(novo) { Object.assign(cfg, novo); desenhar(); },
      get atual() { return atual; },
    };
  }

  window.OptimusAvatar = { criar, EXPRESSOES, ACESSORIOS, OLHOS, svg };
})();
