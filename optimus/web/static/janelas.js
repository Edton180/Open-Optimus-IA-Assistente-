// Abre o Topo, o Imersivo e os widgets como janelas do sistema (POST /api/janela).
// Sem o Qt, oferece instalá-lo com um clique e tenta de novo.
window.OptimusJanela = (() => {
  const post = async (corpo) => (await fetch("/api/janela", { method: "POST", credentials: "same-origin",
    headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) })).json();

  async function abrir(corpo, aviso, { pronto = "Aberto.", semJanela = null } = {}) {
    aviso.textContent = "Abrindo…";
    let d = {};
    try { d = await post(corpo); } catch (_) { aviso.textContent = "Sem conexão com o Optimus."; return d; }
    if (d.erro) { aviso.textContent = d.erro; return d; }
    if (d.janela && d.modo !== "navegador") { aviso.textContent = pronto; return d; }
    if (!d.janela && semJanela) semJanela();
    aviso.textContent = (d.janela ? "Aberto numa janela do navegador. " : "") + (d.pode_instalar ? "" : (d.dica || ""));
    if (d.pode_instalar) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "botao pequeno primario";
      b.textContent = "Instalar janelas do sistema (uma vez)";
      b.title = "Instala o Qt (PyQt6): Topo fixo no alto da tela e widgets soltos na área de trabalho, sem ícone no dock";
      b.onclick = async () => {
        b.disabled = true; aviso.textContent = "Instalando… pode levar alguns minutos.";
        let r = {};
        try { r = await post({ instalar: true }); } catch (_) { r = { erro: "Sem conexão com o Optimus." }; }
        if (r.ok) abrir(corpo, aviso, { pronto });
        else aviso.textContent = r.erro || "Não consegui instalar.";
      };
      aviso.append(b);
    }
    return d;
  }
  return { abrir };
})();
