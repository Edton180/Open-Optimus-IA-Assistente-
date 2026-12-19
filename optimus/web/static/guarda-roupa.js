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
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const quem = $g("#gr-quem").value;
    const r = await fetch("/api/visual", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ persona: quem, visual: atual }) });
    $g("#gr-status").textContent = r.ok ? "Visual salvo. Ele aparece no painel, na ilha do topo e no modo imersivo." : "Não consegui salvar.";
    if (r.ok) { avatar.expressao("sucesso", 2); window.carregarGuardaRoupa(); }
  });
})();
