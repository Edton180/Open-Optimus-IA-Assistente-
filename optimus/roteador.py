"""Roteamento dos pedidos: o que resolver na hora, o que buscar antes e quais ferramentas
mostrar ao modelo.

Por que isso existe: mandar todas as ~50 ferramentas em cada pedido gasta milhares de
tokens. Num PC fraco (CPU de 2 núcleos, contexto de 4096 tokens) isso deixava cada resposta
com minutos de espera e, pior, estourava o contexto: o modelo pequeno passava a ler a
própria instrução de sistema como pedido e criava lembretes sozinho. Agora cada pedido
recebe só as ferramentas da sua intenção (nenhuma, numa conversa comum).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any


def normal(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", (texto or "").lower())
    return "".join(c for c in texto if not unicodedata.combining(c)).strip()


# (regex sobre o texto normalizado, ferramentas). A ordem define a prioridade.
INTENCOES: list[tuple[str, list[str]]] = [
    (r"\b(o que (tem|aparece|esta|ta) na (minha )?tela|(ve|veja|olh\w*|le|leia|ler) (a |minha |"
     r"essa )?tela|modo piloto|piloto|clic\w* (no|na|em) |aperta?r? o botao|preench\w* o campo|"
     r"escrev\w* no campo)",
     ["ver_tela", "piloto_ler_janela", "piloto_clicar", "piloto_digitar", "captura_tela"]),
    (r"\b(atualiz|versao (nova|mais nova|anterior)|nova versao|update|voltar? (a|para a) versao|"
     r"desfaz(er)? a atualiza)",
     ["atualizacao_verificar", "atualizacao_baixar", "atualizacao_voltar"]),
    (r"receitas? do estudio|salv\w* (uma |como |essa )?receita|rod\w* a receita|"
     r"pastas? observad|observ\w* (a |essa |esta |uma )?pasta",
     ["estudio_receitas", "estudio_salvar_receita", "estudio_rodar_receita",
      "estudio_observar_pasta"]),
    (r"\b(omnivoice|chatterbox|piper|faster.?whisper|demucs|sherpa)\b|"
     r"\bmodelos? (de voz|de transcricao|do estudio)|\bmotor(es)? (de voz|do estudio)|"
     r"desempenho do estudio",
     ["estudio_modelos", "estudio_instalar_modelo", "estudio_remover_modelo",
      "estudio_desempenho"]),
    (r"\b(modelos?|cerebro|llm)\b.{0,40}\b(melhor|baix|instal|cabe|roda|test|avali|usar|use|"
     r"troc|lista|catalogo|novo|novos|recomend)|\b(melhor|qual) (modelo|ia)\b",
     ["modelos_recomendados", "modelo_cabe", "modelo_avaliar", "modelo_baixar", "modelo_usar",
      "modelos_catalogo_atualizar"]),
    (r"\b(dubl|legend|transcrev|transcric|srt\b|traduz\w* (o |esse |este |a |essa |meu |minha )?"
     r"(video|legenda|audio|srt)|glossario|tarefas? do estudio)",
     ["estudio_transcrever", "estudio_traduzir_legenda", "estudio_legendar", "estudio_dublar",
      "estudio_tarefas", "estudio_cancelar", "estudio_vozes", "glossario_adicionar"]),
    (r"\b(audio ?livro|livro (em|para) audio|narr\w* (o |esse |este |meu )?livro|epub|"
     r"podcast|historia com (vozes|personagens)|roteiro|personagens|dialogo|"
     r"separ\w* (a )?voz|isol\w* (a )?voz|karaoke|tir\w* a (voz|musica)|"
     r"quem (fala|falou)|quantas pessoas falam|marca d.?agua|gerad[oa] por ia|e voz de ia)",
     ["estudio_audiolivro", "estudio_historia", "estudio_separar_voz", "estudio_quem_fala",
      "estudio_verificar_ia", "estudio_vozes", "estudio_tarefas"]),
    (r"\b(narr[ae]|narrac|locuc|locutor|clon\w* (a |minha |sua |uma |essa |esta )?voz|"
     r"voz (clonad|nova|propria|original)|cri\w* (uma )?(nova )?voz|vozes do estudio|"
     r"estudio de voz|pronuncia|convert\w* (a )?voz|troca\w* a voz|"
     r"texto (em|para) (voz|audio|fala)|(gera|grava|salva)\w* (um |uma |o |a )?(audio|mp3))",
     ["estudio_vozes", "estudio_falar", "estudio_clonar_voz", "estudio_criar_voz",
      "estudio_ajustar_voz", "estudio_apagar_voz", "estudio_converter_voz",
      "pronuncia_adicionar", "pronuncia_listar", "pronuncia_remover"]),
    (r"\b(senha|password)\b.{0,20}\b(gera|cri|nova|forte|aleatori)|\b(gera|cri)\w* (uma )?senha",
     ["gerar_senha"]),
    (r"\b(cara ou coroa|joga(r)? (uma )?moeda|rola(r)? (um )?dado|sorte(ia|ar|io)|escolhe (um|uma) )",
     ["sortear"]),
    (r"\b(quantos dias|faltam? quantos|dias (ate|para|pro|pra)|que dia (da semana )?cai)",
     ["dias_ate"]),
    (r"\b(acoes?|bolsa|ticker|papel|mercado financeiro|brb)\b",
     ["pesquisar_web", "noticias"]),
    (r"\b(dolar|euro|libra|bitcoin|btc|cotacao|cambio|moeda)\b", ["cotacao"]),
    (r"\b(pix|copia (meu|minha)|texto rapido|textos rapidos|guarda (meu|minha))",
     ["texto_rapido_copiar", "texto_rapido_salvar", "textos_rapidos_listar",
      "texto_rapido_apagar"]),
    (r"\b(anota|anote|anotac|nota|notas|caderno)\b",
     ["nota_criar", "notas_listar", "nota_ler", "notas_buscar", "nota_apagar"]),
    (r"\b(so executar|fica quieto|modo silencioso|sem falar|nao fal[ae] (as respostas|nada)|"
     r"volta a falar)", ["modo_so_executar"]),
    (r"\b(desfaz|desfazer|volta como estava).{0,30}(organiz|pasta|area de trabalho)|"
     r"\borganiz", ["organizar_desfazer"]),
    (r"\bbibliotec", ["biblioteca_indexar", "biblioteca_listar", "biblioteca_esquecer",
                       "consultar_conhecimento"]),
    (r"\b(bom dia completo|protocolo despertar|resumo do (meu )?dia|briefing|me atualiza|"
     r"como (esta|vai) (o )?meu dia)", ["bom_dia"]),
    (r"\b(minha agenda|na agenda|compromisso|calendario|reuniao|reunioes|meu dia|"
     r"minha semana|o que tenho (hoje|amanha))",
     ["agenda_ver", "listar_lembretes", "tarefas_listar"]),
    (r"\b(lembre(-| )?me|me lembr|lembrete|alarme|despert|timer|cronometro|contagem regressiva|"
     r"avise[- ]me|me avis|agend)",
     ["criar_lembrete", "listar_lembretes", "cancelar_lembretes",
      "timer_criar", "timers_listar", "timer_cancelar"]),
    (r"\b(tarefa|tarefas|to-?do|pendencia|subtarefa|prioridade|prazo)",
     ["tarefa_criar", "tarefas_listar", "tarefa_concluir", "tarefa_apagar"]),
    (r"\b(pomodoro|modo foco|foco de \d+|sessao de foco|vou estudar)",
     ["pomodoro_iniciar", "pomodoro_parar", "timers_listar"]),
    (r"\b(mais rapido|acelera|limp(a|ar|eza)|temporari|lixo do pc|inicializa|abre(m)? (junto|com o)|"
     r"otimiz)", ["pc_examinar", "pc_limpar_temporarios", "inicializacao_desativar",
                   "inicializacao_reativar", "pc_otimizar_profundo", "pc_otimizacao_desfazer"]),
    (r"\b(claude code|codex|manda (pro|para o) (claude|codex)|trabalho \d+|como esta o trabalho)",
     ["programar_com", "trabalhos_ver", "trabalho_parar"]),
    (r"\b(spotify|fila|o que (ta|esta) tocando|que musica|caixa(?! de entrada)|caixinha|chromecast|dlna|"
     r"toca (na|no)|tocar (na|no))",
     ["spotify", "caixas_procurar", "tocar_na_caixa", "midia"]),
    (r"\b(whats|zap|manda (uma )?mensagem|mande (uma )?mensagem|avisa (a|o) )",
     ["whatsapp_preparar"]),
    (r"\b(e-?mails?|caixa de entrada|gmail|outlook)", ["emails_ler"]),
    (r"\btodoist", ["todoist"]),
    (r"\b(notifica\w*|quem me mandou|mensagens? (nova|do whats|no whats))", ["notificacoes_ver"]),
    (r"\b(automac|zapier|webhook|n8n|ifttt|\bmake\b)", ["automacao_disparar"]),
    (r"\b(smart ?life|tuya)", ["smartlife_controlar"]),
    (r"\b(volume do|volume da|abaixa o|aumenta o|muta o|desmuta o)", ["volume_programa", "volume"]),
    (r"\b(grav\w* (a )?tela|grava(cao|r) de tela|parar? (a )?grava)", ["gravar_tela"]),
    (r"\b(atalho|modo reuniao|modo jogo)", ["atalho_de_voz"]),
    (r"\b(habito|habitos|meta diaria|sequencia de dias|dias seguidos|streak)",
     ["habito_criar", "habito_marcar", "habitos_listar", "habito_apagar"]),
    (r"\b(rotina|rotinas|sequencia de passos|automatiz|quando eu disser|ao dizer)",
     ["rotina_criar", "rotinas_listar", "rotina_executar", "rotina_apagar"]),
    (r"\b(lembre que|guarde|memoriz|anote que|meu nome e|eu (gosto|moro|trabalho|sou|tenho)|"
     r"o que (voce )?sabe (sobre|de) mim|recorda|esqueca)", ["lembrar", "recordar"]),
    (r"\b(qual resultado|o que (eu|nos) (falamos|decidimos|combinamos)|"
     r"o que foi (decidido|combinado)|conversas? anteriores?|historico de conversas|"
     r"pesquisa anterior|o que eu pesquisei|como (eu|nos) combinamos|lembra do que)",
     ["buscar_conversas", "recordar"]),
    (r"\b(aprend|estud|base de conhecimento)", ["aprender", "consultar_conhecimento"]),
    (r"\b(pesquis|procur[ea] na|busqu|internet|google|site|pagina|link|https?://|preco|"
     r"cotacao|quem (e|foi)|o que (e|foi|sao)|quando (e|foi)|ultimas|atual)",
     ["pesquisar_web", "ler_pagina", "noticias"]),
    (r"\bnoticia", ["noticias", "pesquisar_web"]),
    (r"\b(clima|previsao|vai chover|temperatura (em|de|hoje|amanha|la fora))", ["clima"]),
    (r"\b(volume|som|mudo|silenci|brilho|musica|tocar|toque|pausa|pause|proxima|anterior|"
     r"spotify)", ["volume", "brilho", "midia"]),
    (r"\bbluetooth", ["bluetooth_procurar", "bluetooth_conectar"]),
    (r"\b(camera|cameras|cftv|webcam|webcams)\b", ["cameras_listar", "camera_foto"]),
    (r"\b(luz|luzes|lampada|tomada|ar[- ]condicionado|\bar\b|tv|televis|casa|camera|"
     r"bluetooth|wi-?fi|sensor|persiana|cortina|portao|fechadura|alexa|barulho|frio|calor|"
     r"abafad|umidade|ventilador|aspirador|kasa|interruptor)",
     ["kasa_controlar", "kasa_procurar", "casa_falar", "casa_relatorio", "casa_controlar",
      "casa_dispositivos", "casa_varios", "camera_foto", "cameras_listar",
      "bluetooth_procurar", "bluetooth_conectar", "rede_local", "alexa_anunciar"]),
    (r"\b(outro pc|outro computador|pc da|computador da|liga(r)? o (pc|computador)|wake|ssh|"
     r"servidor)", ["pc_listar", "pc_ligar", "pc_comando"]),
    (r"\b(codigo|programa(r|cao)?|script|bug|teste|git|commit|branch|docker|container|"
     r"projeto|funcao|python|javascript|typescript|html|css|app|aplicativo|refator|compil)",
     ["buscar_no_codigo", "ler_codigo", "editar_arquivo", "escrever_arquivo", "rodar_testes",
      "git", "docker", "executar_comando", "listar_pasta", "delegar"]),
    (r"\b(arquivo|pasta|diretorio|documento|downloads|desktop|area de trabalho|planilha|pdf|"
     r"ler o|leia|escrev|salv|cri[ea] (um|uma|o|a)? ?(arquivo|pasta|nota)|apag|delet|exclu|"
     r"mov[ae]|copi[ae]|renome|organiz)",
     ["listar_pasta", "ler_arquivo", "buscar_arquivos", "escrever_arquivo", "apagar", "mover",
      "copiar", "organizar_pasta"]),
    (r"\b(pc|computador|notebook|cpu|processador|ram|memoria|disco|processo|desempenho|"
     r"bateria|lento|travando|uso)", ["desempenho", "info_sistema", "listar_processos"]),
    (r"\b(abr[ae]|abrir|inici[ae]|execut[ae]|fech[ae]|fechar|encerr|mat[ae] o)",
     ["abrir", "encerrar_processo", "executar_comando"]),
    (r"\b(deslig|reinici|suspend|hibern|bloque(ia|ar) (a tela|o pc))", ["energia"]),
    (r"\b(comando|terminal|powershell|bash|instal)", ["executar_comando"]),
    (r"\b(historico de copiad|o que (eu )?copiei|copiados|area de transferencia)",
     ["copiados_listar", "copiado_usar", "copiado_apagar", "copiados_limpar"]),
    (r"\b(digit|tecla|clique|clicar|mouse|print|captura de tela|tela|area de transferencia|"
     r"copiad)", ["captura_tela", "digitar", "teclas", "clicar", "area_transferencia"]),
    (r"(mud|troc|troqu|qua(l|is)|list|usar|use|outra).{0,25}\bvoz", ["trocar_voz", "listar_vozes"]),
    (r"\b(palavra de ativa|palavra-chave|(me|te) cham|como (eu )?(te )?chamo|"
     r"nome para (te )?chamar|palavra para (te )?chamar)",
     ["palavra_ativacao_definir", "palavra_ativacao_ver"]),
    (r"(\d\s*[-+*/x^]\s*\d|calcul|quanto (e|da|sao)|porcent|raiz)", ["calcular"]),
    (r"\b(que horas|hora|data de hoje|que dia)", ["data_hora"]),
    (r"\b(imagem|desenh|ilustra|arte de|foto de|logo|wallpaper|papel de parede)",
     ["gerar_imagem"]),
    (r"\b(pesquisa profunda|a fundo|audit|seguranca do|vulnerab|devops|especialista)",
     ["delegar"]),
]


def tamanho_modelo(nome: str) -> float:
    """Bilhões de parâmetros pelo nome (qwen3.5:2b → 2.0). 0 se não souber."""
    achado = re.search(r"(\d+(?:\.\d+)?)\s*b\b", (nome or "").lower())
    return float(achado.group(1)) if achado else 0.0


_CAMINHO = re.compile(r"(?<![\w:/])(?:[a-z]:[\\/]|~[\\/]|/(?!/))[^\s\"']*")


def selecionar_ferramentas(texto: str, disponiveis: dict[str, Any], pequeno: bool = False,
                           extras: list[str] | None = None) -> dict[str, Any]:
    """Escolhe as ferramentas pela intenção do pedido. Conversa comum: nenhuma."""
    # Caminhos de arquivo não dizem a intenção ("AppData" não é pedido de programar).
    t = _CAMINHO.sub(" ", normal(texto))
    escolhidas: list[str] = []
    for padrao, nomes in INTENCOES:
        if re.search(padrao, t):
            escolhidas += [n for n in nomes if n in disponiveis and n not in escolhidas]
    for nome in extras or []:
        if nome in disponiveis and nome not in escolhidas:
            escolhidas.append(nome)
    # Ferramentas MCP: entram quando o pedido cita o servidor ("no notion", "pelo github").
    for nome, item in disponiveis.items():
        if nome.startswith("mcp_") and nome not in escolhidas:
            servidor = normal(str(getattr(item, "descricao", "")).split("]", 1)[0].lstrip("["))
            if servidor and re.search(rf"\b{re.escape(servidor)}\b", t):
                escolhidas.append(nome)
    limite = 6 if pequeno else 16
    return {n: disponiveis[n] for n in escolhidas[:limite]}


# Pedidos que buscamos ANTES de chamar o modelo (bom para modelos pequenos, que erram
# chamadas de ferramenta): o resultado vai junto com a pergunta.
_PRE = [
    (r"^(?P<q>.*\b(acoes?|bolsa|ticker|brb)\b.*)$", "pesquisar_web", "consulta"),
    (r"^(pesquise|pesquisa|pesquisar|procure|busque|busca|google)( na internet| na web| no google)?"
     r"( sobre| por| o que e| quem e)? (?P<q>.+)", "pesquisar_web", "consulta"),
    (r"^(quais (sao )?as )?(ultimas )?noticias( de hoje)?( sobre| de| do| da)? ?(?P<q>.*)",
     "noticias", "assunto"),
    (r"^(como (esta|vai) o )?(clima|tempo|previsao do tempo)( hoje| amanha| agora)? "
     r"(em|para|de|no|na) (?P<q>.+)", "clima", "cidade"),
    (r"^(como (esta|anda) (o )?(meu )?(pc|computador|notebook)|uso de (cpu|ram|memoria)|"
     r"desempenho do (pc|computador))(?P<q>)", "desempenho", ""),
    (r"^(quais (sao )?(os )?(meus )?lembretes|listar? (os )?lembretes|meus lembretes)(?P<q>)",
     "listar_lembretes", ""),
]


_CORTESIA_INICIO = re.compile(
    r"^(?:(?:ola|oi|opa|bom dia|boa tarde|boa noite|e ai|ei|ey|hey|ok|okay|alo)\b[,!. ]*)*"
    r"(?:optimus\b[,!. ]*)?"
    r"(?:(?:me diz|me diga|me fala|me conta|diz ai|por favor|pfv|pf)\b[,:]? *)?")
_CORTESIA_FIM = re.compile(r"[,!. ]*\b(?:por favor|pfv|pf|por gentileza|optimus|obrigado|valeu)$")


def limpar_cortesia(texto: str) -> str:
    """Texto normalizado sem saudação, nome do assistente e "por favor" nas pontas.

    "Olá Optimus, que horas são, por favor?" vira "que horas sao": assim o roteador rápido
    entende o pedido sem precisar do modelo.
    """
    t = normal(texto).rstrip("?!. ")
    for _ in range(2):
        t = _CORTESIA_FIM.sub("", _CORTESIA_INICIO.sub("", t, count=1)).strip(" ,!.?")
    return t


def pre_execucao(texto: str) -> tuple[str, dict[str, Any]] | None:
    t = limpar_cortesia(texto)
    for padrao, ferramenta, chave in _PRE:
        achado = re.match(padrao, t)
        if achado:
            consulta = (achado.group("q") or "").strip()
            if chave == "assunto":
                return ferramenta, {"assunto": consulta or "Brasil"}
            if chave:
                if not consulta:
                    return None
                return ferramenta, {chave: consulta}
            return ferramenta, {}
    return None


_SITES = {"youtube": "https://www.youtube.com", "google": "https://www.google.com",
          "gmail": "https://mail.google.com", "whatsapp": "https://web.whatsapp.com",
          "instagram": "https://www.instagram.com", "github": "https://github.com",
          "netflix": "https://www.netflix.com", "spotify": "https://open.spotify.com",
          "chatgpt": "https://chatgpt.com", "mapas": "https://maps.google.com",
          "facebook": "https://www.facebook.com", "tiktok": "https://www.tiktok.com",
          "x": "https://x.com", "twitter": "https://x.com"}


_IMAGEM = re.compile(
    r"^(?:(?:ei |ok )?optimus[, ]*)?(?:gere|gera|gerar|crie|cria|criar|desenhe|desenha|fa[cç]a|"
    r"faz|fazer)( pra mim| para mim)?( uma| um)? (?:imagem|desenho|ilustra[cç][aã]o|foto|arte)"
    r"(?: de| do| da| dos| das| com| sobre)?\s*[:\-]?\s*(?P<d>.{3,})", re.IGNORECASE)


def roteador_rapido(texto: str) -> tuple[str, dict[str, Any]] | None:
    """Pedidos óbvios resolvidos sem o modelo. Devolve (ferramenta, argumentos)."""
    achado = _IMAGEM.match((texto or "").strip())
    if achado:
        return "gerar_imagem", {"descricao": achado.group("d").strip(" .!?")}
    t = limpar_cortesia(texto)
    if re.fullmatch(r"(que horas sao|que hora e|qual a hora|quais as horas|as horas|horas)"
                    r"( agora| ai)?", t):
        return "data_hora", {}
    if re.fullmatch(r"(que dia e hoje|qual a data( de hoje)?|que dia (da semana )?e hoje|"
                    r"qual e a data de hoje|que data e hoje)", t):
        return "data_hora", {}
    achado = re.fullmatch(r"(abr[ae]|abrir)( o| a)? (\w+)", t)
    if achado and achado.group(3) in _SITES:
        return "abrir", {"alvo": _SITES[achado.group(3)]}
    achado = re.search(r"(mud[ae]|troc[ae]|troqu[ea]|us[ae]|usar|ativ[ae]|coloc[ae]|coloqu[ea])"
                       r"( para| pra)?( a)? voz"
                       r"( para| pra| da| de)?( a| o)? (?P<voz>[\w-]+)", t)
    if achado:
        return "trocar_voz", {"voz": achado.group("voz")}
    if re.fullmatch(r"(cancel[ae]r?|apag[ae]r?|remov[ae]r?|exclu[ia]r?|limp[ae]r?)( todos)?"
                    r"( os)?( meus)? (lembretes|alarmes)( todos)?", t):
        return "cancelar_lembretes", {}
    achado = re.fullmatch(r"(aument\w*|sob\w*|abaix\w*|baix\w*|diminu\w*|desc\w*)( o| um pouco o)?"
                          r" (volume|som)( um pouco)?", t)
    if achado:
        subir = achado.group(1).startswith(("aument", "sob"))
        return "volume", {"acao": "aumentar" if subir else "baixar"}
    achado = re.fullmatch(r"(volume|som)( em| para| pra| no)? (?P<v>\d{1,3})( ?%| por cento)?", t)
    if achado:
        return "volume", {"acao": "definir", "valor": min(100, int(achado.group("v")))}
    if re.fullmatch(r"(mut\w*|silenci\w*|tir\w* o som|(coloc|po)\w* no mudo|mudo)", t):
        return "volume", {"acao": "mudo"}
    achado = re.fullmatch(r"(brilho|luminosidade)( da tela)?( em| para| pra| no)? (?P<v>\d{1,3})"
                          r"( ?%| por cento)?", t)
    if achado:
        return "brilho", {"valor": int(achado.group("v"))}
    if re.fullmatch(r"(pausa|pause|pausar|para|parar)( a)? (musica|midia|video)|pausa|pause|"
                    r"(tocar|toca|play|continua|continuar|despausa)( a)?( musica| midia)?|"
                    r"(proxima|pula|pular|avanca)( a)?( musica| faixa)?|"
                    r"(musica|faixa) (anterior|passada)|volta( a)? (musica|faixa)", t):
        acao = ("pausar" if t.startswith(("pau", "para")) else
                "proxima" if t.startswith(("prox", "pul", "avan")) else
                "anterior" if "anterior" in t or "passada" in t or t.startswith("volta") else
                "tocar")
        return "midia", {"acao": acao}
    if re.fullmatch(r"(gera|gere|gerar|cria|crie|criar|me (da|de|manda))( uma)? (nova )?senha"
                    r"( (forte|segura|aleatoria|nova))?", t):
        return "gerar_senha", {}
    if re.fullmatch(r"(joga|jogue|jogar|tira|tire)?( uma)? ?(cara ou coroa|moeda)", t):
        return "sortear", {"tipo": "moeda"}
    if re.fullmatch(r"(rola|role|rolar|joga|jogue|jogar)( um)? dado", t):
        return "sortear", {"tipo": "dado"}
    achado = re.fullmatch(r"(quanto e|quanto da|calcul[ae]|calcular|conta)( a conta)?:? "
                          r"(?P<e>[\d\s+\-*/x().,^%]*\d[\d\s+\-*/x().,^%]*)", t)
    if achado and re.search(r"\d\s*[+\-*/x^%]\s*[\d(]", achado.group("e")):
        return "calcular", {"expressao": achado.group("e").strip()}
    if re.fullmatch(r"(o que (tem|aparece|esta|ta) na|(ve|veja|olha|le|leia|descreve)) "
                    r"(a |minha |essa )?tela( agora)?", t):
        return "ver_tela", {}
    if re.fullmatch(r"(tir\w*|faz\w*|faca|captur\w*)( um| uma)? (print|captura|screenshot)"
                    r"( da tela)?|print( da tela)?", t):
        return "captura_tela", {}
    return None
