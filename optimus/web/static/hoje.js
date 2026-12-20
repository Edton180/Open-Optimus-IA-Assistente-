// Cartão "Hoje" do painel: personagem, próximos compromissos, tarefas, timers e música.
// O personagem segue o estado do Optimus e mexe a boca com o volume da voz (lip-sync).
(() => {
  const caixa = document.getElementById("hoje-avatar");
  if (!caixa || !window.OptimusAvatar) return;
  const avatar = OptimusAvatar.criar(caixa, {});
  // O mesmo personagem, grande, no centro do HUD: a roupa trocada no guarda-roupa aparece ali.
  const caixaHud = document.getElementById("hud-avatar");
  const avatarHud = caixaHud ? OptimusAvatar.criar(caixaHud, {}) : null;
  if (avatarHud && typeof Hud !== "undefined") Hud.personagem(true);
  const ambos = (f) => { f(avatar); if (avatarHud) f(avatarHud); };
  // Duplo clique no personagem: começa a ouvir, como o botão do microfone.
  avatar.aoInteragir((tipo) => { if (tipo === "duplo") document.getElementById("microfone")?.click(); });
  const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  const saudacao = () => { const h = new Date().getHours(); return h < 12 ? "Bom dia" : h < 18 ? "Boa tarde" : "Boa noite"; };
  let painel = null, falando = false;

  // Visual da persona escolhida no topo; sem visual próprio, o padrão.
  function visualAtual() {
    if (!painel) return {};
    const chave = typeof estado !== "undefined" ? estado.persona : "";
    return Object.assign({}, painel.aparencia, (painel.visuais || {})[chave] || {});
  }
  window.OptimusVisualAtual = visualAtual;

  // Avisa o servidor para a ilha do topo e o modo imersivo também mexerem a boca.
  function avisarFala(sim) {
    if (sim === falando) return;
    falando = sim;
    fetch("/api/painel/fala", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ falando: sim }) }).catch(() => {});
  }
  let silencio = null;
  window.OptimusFalaNivel = (n) => {
    ambos((a) => a.nivel(n));
    if (n > 0.07) { clearTimeout(silencio); avisarFala(true); }
    else { clearTimeout(silencio); silencio = setTimeout(() => avisarFala(false), 900); }
  };
  window.OptimusEstado = (tipo) => {
    const mapa = { ouvindo: "ouvindo", pensando: "pensando", executando: "pensando", erro: "erro", falando: "falando" };
    if (tipo === "falando") return ambos((a) => a.expressao("falando"));
    ambos((a) => a.nivel(0));
    if (mapa[tipo]) ambos((a) => a.expressao(mapa[tipo]));
    else if (["pensando", "falando", "ouvindo"].includes(avatar.atual)) ambos((a) => a.expressao("feliz", 3));
  };
  const vestir = () => { const v = visualAtual(); ambos((a) => a.configurar(Object.assign({}, v))); };
  window.OptimusVestir = vestir;
  document.getElementById("persona")?.addEventListener("change", vestir);

  async function atualizar() {
    try {
      const r = await fetch("/api/painel", { credentials: "same-origin" });
      if (!r.ok) return;
      painel = await r.json();
    } catch { ambos((a) => a.expressao("dormindo")); return; }
    const p = painel;
    vestir();
    document.getElementById("hoje-saudacao").textContent = `${saudacao()}${p.usuario ? ", " + p.usuario : ""}!`;
    document.getElementById("hoje-data").textContent = new Date().toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long" }) +
      (p.clima?.temperatura != null ? ` · ${Math.round(p.clima.temperatura)}°` : "");
    const itens = [];
    for (const t of p.timers || []) itens.push(`<li>⏱ ${esc(t.nome)} <span class="sutil">${mmss(t.restante_seg)}</span></li>`);
    for (const e of (p.agenda || []).slice(0, 2)) itens.push(`<li>📅 ${esc(e.quando || "")} ${esc(e.titulo || e.texto || "")}</li>`);
    if (p.proximo_lembrete) itens.push(`<li>⏰ ${esc(p.proximo_lembrete.quando)} ${esc(p.proximo_lembrete.texto)}</li>`);
    for (const t of (p.tarefas || []).slice(0, 3)) itens.push(`<li class="${t.atrasada ? "atrasada" : ""}">☐ ${esc(t.titulo)}</li>`);
    for (const n of (p.notificacoes || []).slice(0, 2)) itens.push(`<li>💬 <b>${esc(n.app)}</b> ${esc(n.titulo)}</li>`);
    const m = p.musica?.faixa;
    if (m) itens.push(`<li class="musica">${m.capa ? `<img src="${esc(m.capa)}" alt="">` : "♪"} <span>${esc(m.musica)} <span class="sutil">· ${esc(m.artista)}</span></span></li>`);
    document.getElementById("hoje-itens").innerHTML = itens.join("") || '<li class="sutil">Nada marcado. Peça "cria uma tarefa…"</li>';
  }
  setInterval(atualizar, 10000); atualizar();
  window.OptimusAtualizarHoje = atualizar;

  // Topo e Imersivo abrem como janelas de verdade neste PC (pywebview). Sem ele, ou
  // vindo do celular, a mesma página abre numa aba, como antes.
  const aviso = document.getElementById("hoje-janela");
  document.querySelectorAll(".hoje-atalhos [data-janela]").forEach((a) => a.addEventListener("click", (ev) => {
    ev.preventDefault();
    OptimusJanela.abrir({ tipo: a.dataset.janela }, aviso, {
      pronto: a.dataset.janela === "entalho" ? "Pronto: o Optimus está no topo da tela." : "Abrindo em tela cheia (Esc para sair).",
      semJanela: () => window.open(a.href, "_blank", "noopener"),
    });
  }));
})();
