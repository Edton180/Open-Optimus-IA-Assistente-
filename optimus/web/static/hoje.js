// Cartão "Hoje" do painel: personagem, próximos compromissos, tarefas, timers e música.
(() => {
  const caixa = document.getElementById("hoje-avatar");
  if (!caixa || !window.OptimusAvatar) return;
  const avatar = OptimusAvatar.criar(caixa, {});
  const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  const saudacao = () => { const h = new Date().getHours(); return h < 12 ? "Bom dia" : h < 18 ? "Boa tarde" : "Boa noite"; };

  async function atualizar() {
    let p;
    try {
      const r = await fetch("/api/painel", { credentials: "same-origin" });
      if (!r.ok) return;
      p = await r.json();
    } catch { avatar.expressao("dormindo"); return; }
    avatar.configurar(p.aparencia || {});
    if (p.ocupado) avatar.expressao("pensando");
    else if (avatar.atual === "pensando") avatar.expressao("feliz", 4);
    document.getElementById("hoje-saudacao").textContent = `${saudacao()}${p.usuario ? ", " + p.usuario : ""}!`;
    document.getElementById("hoje-data").textContent = new Date().toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long" }) +
      (p.clima?.temperatura != null ? ` · ${Math.round(p.clima.temperatura)}°` : "");
    const itens = [];
    for (const t of p.timers || []) itens.push(`<li>⏱ ${esc(t.nome)} <span class="sutil">${mmss(t.restante_seg)}</span></li>`);
    for (const e of (p.agenda || []).slice(0, 2)) itens.push(`<li>📅 ${esc(e.quando || "")} ${esc(e.titulo || e.texto || "")}</li>`);
    if (p.proximo_lembrete) itens.push(`<li>⏰ ${esc(p.proximo_lembrete.quando)} ${esc(p.proximo_lembrete.texto)}</li>`);
    for (const t of (p.tarefas || []).slice(0, 3)) itens.push(`<li class="${t.atrasada ? "atrasada" : ""}">☐ ${esc(t.titulo)}</li>`);
    const m = p.musica?.faixa;
    if (m) itens.push(`<li class="musica">${m.capa ? `<img src="${esc(m.capa)}" alt="">` : "♪"} <span>${esc(m.musica)} <span class="sutil">· ${esc(m.artista)}</span></span></li>`);
    document.getElementById("hoje-itens").innerHTML = itens.join("") || '<li class="sutil">Nada marcado. Peça "cria uma tarefa…"</li>';
  }
  setInterval(atualizar, 10000); atualizar();
})();
