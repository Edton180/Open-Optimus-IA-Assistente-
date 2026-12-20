// Tela Guarda-roupa: veste o personagem (padrão ou de uma persona) e testa a fala.
(() => {
  const A = window.OptimusAvatar;
  const $g = (s) => document.querySelector(s);
  const form = $g("#form-gr");
  if (!A || !form) return;
  const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  let dados = { padrao: {}, personas: {} }, avatar = null, atual = {};

  const CAMPOS = ["especie", "genero", "cor", "olhos", "cabelo", "cor_cabelo", "barba", "mascara",
    "roupa", "calca", "calcado", "luvas", "chapeu", "rosto", "pescoco", "mao", "cor_extra"];
  const VAZIO = Object.fromEntries([...CAMPOS, "personagem", "visual", "acessorio"].map((k) => [k, ""]));
  const LISTAS = { especie: A.ESPECIES, cabelo: A.CABELOS, barba: A.BARBAS, mascara: A.MASCARAS, roupa: A.ROUPAS,
    calca: A.CALCAS, calcado: A.CALCADOS, luvas: A.LUVAS, chapeu: A.CHAPEUS, rosto: A.ROSTOS, pescoco: A.PESCOCOS, mao: A.MAOS };
  for (const [campo, lista] of Object.entries(LISTAS))
    form[campo].innerHTML = Object.entries(lista).map(([k, v]) => `<option value="${k}">${esc(v.nome)}</option>`).join("");
  $g("#gr-expressao").innerHTML = A.EXPRESSOES.map((e) => `<option>${e}</option>`).join("");

  // Tudo explícito: o que está na tela é o que salva.
  const completo = (cfg) => {
    const c = A.normalizar(cfg);
    const saida = Object.assign({}, VAZIO, { personagem: cfg.personagem || "", visual: cfg.visual || "" });
    for (const k of CAMPOS) saida[k] = c[k] || (LISTAS[k] ? Object.keys(LISTAS[k])[0] : "");
    if (!/^#[0-9a-f]{6}$/i.test(saida.cor_cabelo)) saida.cor_cabelo = "#3b2412";
    if (!/^#[0-9a-f]{6}$/i.test(saida.cor_extra)) saida.cor_extra = A.ESPECIES[saida.especie].corExtra || "#2f7d4f";
    if (!saida.genero) saida.genero = "masculino";
    return saida;
  };

  function desenharConjuntos() {
    const base = Object.assign({}, atual, { visual: "", acessorio: "" });
    // Agrupados por estilo: dia a dia, modernos, medievais, futuristas, místicos...
    $g("#gr-visuais").innerHTML = Object.entries(A.ESTILOS).map(([estilo, titulo]) =>
      `<p class="gr-estilo">${esc(titulo)}</p>` + Object.entries(A.VISUAIS).filter(([, v]) => v.estilo === estilo).map(([k, v]) =>
        `<button type="button" data-visual="${k}" title="${esc(v.nome)}"><span>${A.svg(Object.assign({}, base, v, { visual: k }), "feliz")}</span>${esc(v.nome)}</button>`).join("")).join("");
  }

  function mostrar() {
    atual = completo(atual);
    for (const k of CAMPOS) if (form[k]) form[k].value = atual[k];
    if (!avatar) avatar = A.criar($g("#gr-avatar"), {});
    avatar.configurar(Object.assign({}, atual));
    $g("#gr-visuais").querySelectorAll("button").forEach((b) => b.classList.toggle("ativo", b.dataset.visual === atual.visual));
    $g("#gr-personagens").querySelectorAll("button").forEach((b) => b.classList.toggle("ativo", b.dataset.personagem === atual.personagem));
  }

  function lerFormulario(mudou) {
    const novo = Object.assign({}, VAZIO);
    for (const k of CAMPOS) novo[k] = form[k].value;
    if (mudou === "especie") {
      const esp = A.ESPECIES[novo.especie];
      novo.cor = esp.cor;
      novo.cor_extra = esp.corExtra || novo.cor_extra;
      novo.barba = esp.barbaPadrao && novo.genero !== "feminino" ? esp.barbaPadrao : novo.barba;
      novo.olhos = esp.olhosPadrao || "redondos";
      if (!esp.humano) { novo.cabelo = "nenhum"; novo.barba = "nenhuma"; }
      else if (novo.cabelo === "nenhum") novo.cabelo = novo.genero === "feminino" ? "longo" : "curto";
    }
    atual = novo;
    mostrar();
    if (mudou === "especie") desenharConjuntos();
  }

  function escolherQuem() {
    const quem = $g("#gr-quem").value;
    atual = Object.assign({}, quem ? (dados.personas[quem] || dados.padrao) : dados.padrao);
    mostrar();
    desenharConjuntos();
  }

  window.carregarGuardaRoupa = async () => {
    // Sem servidor, o guarda-roupa ainda mostra as peças (vêm do avatar.js); só não salva.
    const ler = (url, padrao) => fetch(url).then((r) => r.json()).catch(() => padrao);
    const [v, p] = await Promise.all([ler("/api/visual", { padrao: {}, personas: {} }), ler("/api/personas", { personas: [] })]);
    dados = { padrao: v.padrao || {}, personas: v.personas || {} };
    const antes = $g("#gr-quem").value;
    $g("#gr-quem").innerHTML = '<option value="">Visual padrão (todas as personas sem visual próprio)</option>' +
      p.personas.map((x) => `<option value="${esc(x.chave)}">${esc(x.nome)}${dados.personas[x.chave] ? " ✓" : ""}</option>`).join("");
    $g("#gr-quem").value = antes || "";
    $g("#gr-personagens").innerHTML = Object.entries(A.PERSONAGENS).map(([k, v]) =>
      `<button type="button" data-personagem="${k}" title="${esc(v.nome)}"><span>${A.svg({ personagem: k }, "feliz")}</span>${esc(v.nome)}</button>`).join("");
    escolherQuem();
  };

  $g("#gr-quem").addEventListener("change", escolherQuem);
  form.addEventListener("change", (e) => { if (e.target.id !== "gr-quem" && e.target.name) lerFormulario(e.target.name); });
  $g("#gr-personagens").addEventListener("click", (e) => {
    const b = e.target.closest("[data-personagem]"); if (!b) return;
    atual = completo({ personagem: b.dataset.personagem });
    mostrar();
    desenharConjuntos();
    mostrar();
    avatar.expressao("feliz", 2);
    avatar.balao(`Oi, eu sou ${A.PERSONAGENS[b.dataset.personagem].nome}!`);
  });
  $g("#gr-visuais").addEventListener("click", (e) => {
    const b = e.target.closest("[data-visual]"); if (!b) return;
    const v = A.VISUAIS[b.dataset.visual];
    atual = Object.assign({}, atual, { visual: b.dataset.visual, roupa: v.roupa, calca: v.calca, calcado: v.calcado, luvas: v.luvas,
      chapeu: v.chapeu, rosto: v.rosto, pescoco: v.pescoco, mascara: v.mascara, mao: v.mao || "nenhum", acessorio: "" });
    mostrar();
    avatar.expressao("feliz", 2);
  });
  $g("#gr-expressao").addEventListener("change", (e) => avatar && avatar.expressao(e.target.value));
  $g("#gr-falar").addEventListener("click", async () => {
    if (!avatar) return;
    const frase = "Oi! Gostou do meu visual novo?";
    // Usa a voz do Optimus quando existir (a boca segue o volume); senão anima sozinha.
    if (typeof Voz !== "undefined" && Voz.falar) {
      const antes = Voz.ev.onNivel;
      Voz.ev.onNivel = (tipo, n) => { if (antes) antes(tipo, n); if (tipo === "fala") avatar.nivel(n); };
      Voz.falar(frase);
      setTimeout(() => { if (Voz.ev.onNivel !== antes) Voz.ev.onNivel = antes; avatar.nivel(0); avatar.expressao("feliz", 2); }, 6000);
      return;
    }
    avatar.falar(true);
    setTimeout(() => avatar.falar(false), 2600);
  });
  $g("#gr-padrao").addEventListener("click", async () => {
    const quem = $g("#gr-quem").value;
    if (!quem) { atual = { personagem: "optimus" }; mostrar(); desenharConjuntos(); return; }
    await fetch("/api/visual", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ persona: quem, visual: null }) });
    $g("#gr-status").textContent = "Esta persona voltou a usar o visual padrão.";
    window.carregarGuardaRoupa(); window.OptimusAtualizarHoje?.();
  });
  // ------------------------------------------------------------ personagem como logo
  const carregarImagem = (svgTexto) => new Promise((ok, erro) => {
    const img = new Image();
    img.onload = () => ok(img);
    img.onerror = erro;
    img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svgTexto);
  });
  async function png(cfg, lado, comFundo, recorte) {
    const proporcao = recorte === "busto" ? 1 : 174 / 132;
    const img = await carregarImagem(A.svg(Object.assign({}, cfg, { recorte }), "feliz"));
    const c = document.createElement("canvas");
    c.width = lado; c.height = lado;
    const x = c.getContext("2d");
    if (comFundo) {
      const g = x.createLinearGradient(0, 0, lado, lado);
      g.addColorStop(0, "#2a1f55"); g.addColorStop(1, "#0d3550");
      x.fillStyle = g;
      x.beginPath(); x.roundRect(0, 0, lado, lado, lado * 0.22); x.fill();
      x.clip();  // o busto encosta na borda de baixo do ícone
    }
    const alto = lado * (comFundo ? 0.94 : 0.96), largo = alto / proporcao;
    x.drawImage(img, (lado - largo) / 2, comFundo ? lado - alto : lado * 0.02, largo, alto);
    return c.toDataURL("image/png");
  }
  function atualizarMarcas() {
    const v = "?v=" + Date.now();
    document.querySelectorAll('img[src*="emblema.png"], img[src*="logo.png"]').forEach((i) => { i.src = i.src.split("?")[0] + v; });
    document.querySelectorAll('link[rel="icon"], link[rel="apple-touch-icon"]').forEach((l) => { l.href = l.href.split("?")[0] + v; });
  }
  $g("#gr-logo").addEventListener("click", async () => {
    const cfg = Object.assign({}, atual, { interativo: false });
    $g("#gr-status").textContent = "Desenhando a logo…";
    try {
      const imagens = {
        "icone-512.png": await png(cfg, 512, true, "busto"), "icone-192.png": await png(cfg, 192, true, "busto"),
        "favicon.png": await png(cfg, 64, true, "busto"), "emblema.png": await png(cfg, 256, false, "busto"),
        "logo.png": await png(cfg, 512, false, ""),
      };
      const r = await fetch("/api/logo", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ imagens }) });
      if (!r.ok) throw new Error((await r.json()).erro || r.status);
      atualizarMarcas();
      avatar.expressao("sucesso", 2);
      avatar.balao("Agora eu sou a logo! ⭐");
      $g("#gr-status").textContent = "Pronto: o personagem é a logo do Optimus (menu, aba, ícone do app e núcleo).";
    } catch (erro) {
      $g("#gr-status").textContent = "Não consegui trocar a logo: " + erro.message;
    }
  });
  $g("#gr-logo-original").addEventListener("click", async () => {
    const r = await fetch("/api/logo", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ original: true }) });
    if (r.ok) { atualizarMarcas(); $g("#gr-status").textContent = "A logo original voltou."; }
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const quem = $g("#gr-quem").value;
    const r = await fetch("/api/visual", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ persona: quem, visual: atual }) })
      .catch(() => ({ ok: false }));
    $g("#gr-status").textContent = r.ok ? "Visual salvo. Ele aparece no painel, na ilha do topo e no modo imersivo." : "Não consegui salvar.";
    if (r.ok) { avatar.expressao("sucesso", 2); window.carregarGuardaRoupa(); window.OptimusAtualizarHoje?.(); }
  });
})();
