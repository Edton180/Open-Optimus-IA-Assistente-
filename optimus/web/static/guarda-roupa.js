// Tela Guarda-roupa: veste o personagem (padrão ou de uma persona) e testa a fala.
(() => {
  const A = window.OptimusAvatar;
  const $g = (s) => document.querySelector(s);
  const form = $g("#form-gr");
  if (!A || !form) return;
  const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  let dados = { padrao: {}, personas: {} }, avatar = null, atual = {};

  const opcoes = (sel, lista) => { form[sel].innerHTML = Object.entries(lista).map(([k, v]) => `<option value="${k}">${esc(v.nome)}</option>`).join(""); };
  opcoes("roupa", A.ROUPAS); opcoes("chapeu", A.CHAPEUS); opcoes("rosto", A.ROSTOS); opcoes("pescoco", A.PESCOCOS);
  $g("#gr-expressao").innerHTML = A.EXPRESSOES.map((e) => `<option>${e}</option>`).join("");

  function mostrar() {
    const c = A.normalizar(atual);
    for (const k of ["roupa", "chapeu", "rosto", "pescoco"]) form[k].value = c[k] || Object.keys({ roupa: A.ROUPAS, chapeu: A.CHAPEUS, rosto: A.ROSTOS, pescoco: A.PESCOCOS }[k])[0];
    form.cor.value = c.cor || "#e8a96b";
    form.olhos.value = c.olhos || "redondos";
    if (!avatar) avatar = A.criar($g("#gr-avatar"), {});
    avatar.configurar(Object.assign({ roupa: "", chapeu: "", rosto: "", pescoco: "", visual: "", acessorio: "" }, atual));
    $g("#gr-visuais").querySelectorAll("button").forEach((b) => b.classList.toggle("ativo", b.dataset.visual === atual.visual));
  }

  function lerFormulario() {
    atual = { cor: form.cor.value, olhos: form.olhos.value, roupa: form.roupa.value, chapeu: form.chapeu.value,
      rosto: form.rosto.value, pescoco: form.pescoco.value, visual: "", acessorio: "" };
    mostrar();
  }

  function escolherQuem() {
    const quem = $g("#gr-quem").value;
    atual = Object.assign({}, quem ? (dados.personas[quem] || dados.padrao) : dados.padrao);
    mostrar();
  }

  window.carregarGuardaRoupa = async () => {
    const [v, p] = await Promise.all([fetch("/api/visual").then((r) => r.json()), fetch("/api/personas").then((r) => r.json())]);
    dados = v;
    const antes = $g("#gr-quem").value;
    $g("#gr-quem").innerHTML = '<option value="">Visual padrão (todas as personas sem visual próprio)</option>' +
      p.personas.map((x) => `<option value="${esc(x.chave)}">${esc(x.nome)}${dados.personas[x.chave] ? " ✓" : ""}</option>`).join("");
    $g("#gr-quem").value = antes || "";
    $g("#gr-visuais").innerHTML = Object.entries(A.VISUAIS).map(([k, v]) =>
      `<button type="button" data-visual="${k}" title="${esc(v.nome)}"><span>${A.svg(Object.assign({}, dados.padrao, { visual: k, roupa: "", chapeu: "", rosto: "", pescoco: "", acessorio: "" }), "feliz")}</span>${esc(v.nome)}</button>`).join("");
    escolherQuem();
  };

  $g("#gr-quem").addEventListener("change", escolherQuem);
  form.addEventListener("change", (e) => { if (e.target.id !== "gr-quem") lerFormulario(); });
  $g("#gr-visuais").addEventListener("click", (e) => {
    const b = e.target.closest("[data-visual]"); if (!b) return;
    const v = A.VISUAIS[b.dataset.visual];
    atual = Object.assign({}, atual, { visual: b.dataset.visual, roupa: v.roupa, chapeu: v.chapeu, rosto: v.rosto, pescoco: v.pescoco, acessorio: "" });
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
    if (!quem) { atual = { cor: "#e8a96b", olhos: "redondos" }; mostrar(); return; }
    await fetch("/api/visual", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ persona: quem, visual: null }) });
    $g("#gr-status").textContent = "Esta persona voltou a usar o visual padrão.";
    window.carregarGuardaRoupa();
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
    const r = await fetch("/api/visual", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ persona: quem, visual: atual }) });
    $g("#gr-status").textContent = r.ok ? "Visual salvo. Ele aparece no painel, na ilha do topo e no modo imersivo." : "Não consegui salvar.";
    if (r.ok) { avatar.expressao("sucesso", 2); window.carregarGuardaRoupa(); }
  });
})();
