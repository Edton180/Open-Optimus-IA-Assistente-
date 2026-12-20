# Mudanças

## 0.2 (em andamento)

Correções do teste em PC real (Ubuntu, 7 GB):

- **Janelas integradas ao sistema com Qt** (PyQt6 + QtWebEngine), no lugar do pywebview: um
  processo só guarda o Topo, o Imersivo e todos os widgets. O Topo é uma pílula fixa no alto e no
  centro da tela, sempre por cima, que cresce ao passar o mouse; os widgets ficam soltos na área de
  trabalho, arrastáveis, e lembram a posição; nenhum ícone "python3" no dock. Botão direito:
  Fechar. No GNOME com Wayland usa o XWayland, onde a janela pode se posicionar sozinha. Se faltar
  a `libxcb-cursor0`, o painel mostra o comando. Erros do Qt vão para `logs/janelas.log`.
- **O servidor não fica mais caído:** o `optimus gui` vigia o próprio servidor e o religa em
  poucos segundos se ele morrer (falta de memória ou falha nativa), anotando o motivo em
  `logs/servidor.log`; falhas nativas vão para `logs/falhas.log`.
- **Menos memória e CPU:** uma só instância do Kokoro para todas as vozes, voz e reconhecimento
  sem rodar dois ao mesmo tempo, modo leve automático com até 8 GB de RAM (sem desfoque e HUD a
  15 quadros por segundo quando parado).
- **Números de CPU precisos:** uma amostra contínua a cada 2 s, em vez de leituras soltas que
  pulavam entre 0 % e 100 %.
- Guarda-roupa salva e abre mesmo com a rede instável; o personagem não gera mais erro de desenho
  em abas escondidas.

- **Lembretes pela tela:** criar com data, hora e repetição (uma vez, de hora em hora, todo dia,
  toda semana), sem precisar do chat. A memória ganhou busca.
- **"Ajustar para este PC"** em Configurações > Desempenho: escolhe uso, contexto, modelo de
  reconhecimento de voz e prioridade pela RAM do computador.
- Central de módulos explica o erro comum do Docker no Linux (usuário fora do grupo `docker`).

- **O personagem do guarda-roupa fica no centro do HUD**, no lugar do emblema fixo: a roupa, o
  chapéu e o personagem trocados aparecem na hora, e ele mexe a boca e muda de expressão junto
  com o Optimus.
- **Janelas do sistema com um clique:** sem o pywebview, Topo, Imersivo e os widgets oferecem
  "Instalar janelas do sistema (uma vez)", que instala o pywebview (com Qt no Linux) no Python do
  Optimus. Depois disso, widgets viram janelas sem borda na área de trabalho e a ilha fica no topo.

- **Atualizar pelo painel não derruba mais o Optimus.** No Linux e no macOS o processo se troca
  pela versão nova (`os.execv`): mesmo PID, mesmo terminal, e o serviço do systemd não o mata. No
  Windows, a saída da versão nova vai para `logs/reinicio.log` e o terminal avisa se ela parar.
- **Barra lateral rola:** em telas baixas, Configurações e o histórico ficavam cortados.
- **Topo, Imersivo e Widgets abrem como janelas de verdade** a partir do painel: com o pywebview,
  ilha fixa no topo e widgets sem borda; sem ele, janela própria do Chrome/Edge (modo aplicativo).
  Abertos numa aba comum, mostram uma prévia com o botão "Fixar" e a galeria de widgets.
- **Erros honestos:** "Sem conexão" só aparece quando o servidor está fora do ar; outro erro da
  tela mostra a mensagem real. Com pouca memória livre, só o modelo principal é pré-carregado.

Funções de assistente de produtividade (ideias inspiradas no Kobi, código próprio):

- **Tarefas completas:** prioridade (alta, normal, baixa), prazo ("sexta 10h"), aviso antes do
  prazo, repetição em dias e subtarefas. As atrasadas aparecem primeiro e as que têm prazo entram
  no link da agenda do iPhone/Google.
- **Pomodoro:** `pomodoro_iniciar` cria a sequência de foco e pausas com aviso em cada troca.
- **Personalidades prontas:** Divertido, Fofo, Profissional, Sarcástico, Zen e Mordomo na tela
  de personas (entram uma vez; dá para editar ou apagar).
- **Permissões por tipo de ação** (Configurações > Geral): padrão, sempre perguntar, fazer
  sozinho (ação crítica continua perguntando) ou nunca fazer.
- **Alerta de PC no limite:** aviso quando CPU, memória ou disco passam do limite (`[alertas]`).
- **Deixar o PC mais rápido:** `pc_examinar`, `pc_limpar_temporarios` (só arquivos com mais de
  1 dia, pede confirmação) e tirar/devolver programas da inicialização.
- **Claude Code e Codex:** `programar_com` manda a tarefa para o programa instalado no PC e
  `trabalhos_ver` mostra o andamento ao vivo.
- **Google Agenda no Optimus:** `agenda_ver` lê o "endereço secreto iCal" (sem login), junto
  com lembretes e tarefas.
- **Spotify completo:** música, capa, fila, aparelhos e trocar onde toca (`optimus spotify login`).
- **"Toca na caixa da sala":** caixas e TVs DLNA/UPnP e Chromecast na rede, ou Spotify Connect.
- **Silêncio em tela cheia:** em jogo ou vídeo em tela cheia os avisos aparecem sem falar.
- **Ensinar o chamado:** `optimus ensinar-chamado` grava 4 vezes como você chama o Optimus e testa.
- **Entalho no topo da tela:** `optimus entalho` abre uma ilha sem borda, sempre no topo, que
  abre ao passar o mouse (hora, timers, próximo lembrete, tarefas, Spotify com capa e botões,
  trabalhos do Claude Code ao vivo e um campo para pedir). Arrasta com o mouse e some em tela cheia.
- **Personagem próprio:** o hamster da logo com 13 expressões (ouvindo, pensando, falando,
  feliz, surpreso, cansado, dormindo, erro, sucesso, triste, confuso, apaixonado), brincadeiras
  quando fica parado (mosquinha, bolinha, cochilo), 12 acessórios, cor e olhos (Configurações).
- **Widgets:** `optimus widget relogio|clima|agenda|tarefas|notas|pc --tamanho p|m|g`.
- **Modo imersivo:** `optimus imersivo` em tela cheia com o personagem grande e os painéis.
- **Segurar para falar:** `optimus voz --segurar f8`; um toque rápido cancela.
- **Bom dia completo:** "protocolo despertar" fala clima, dólar, manchetes, agenda e tarefas e
  pode começar uma música (`despertar.musica`).
- Janelas usam o pywebview: `pip install "optimus-assistente[janela]"`.
- **WhatsApp:** "manda para a mãe que chego às 8h" abre a conversa com o texto pronto;
  quem aperta enviar é você. Contatos em `[[contatos]]`.
- **E-mails:** lê os novos do Gmail, Outlook, Yahoo e iCloud (IMAP, só leitura, com "senha de
  app"), sem marcar como lido. Contas em `[[emails]]`.
- **Todoist:** listar, criar com prazo em português e concluir (`todoist.token`).
- **Automações:** dispara webhooks do Zapier, Make, n8n ou IFTTT pelo nome, sempre com "sim".
- **Smart Life/Tuya:** liga e desliga lâmpadas e tomadas na rede local (`pip install tinytuya`).
- **Volume por programa:** "abaixa o Spotify para 30" (Linux com pactl, Windows com pycaw).
- **Atalhos de voz:** frase ligada a teclas em `[[atalhos_voz]]` ("modo reunião" → ctrl+alt+m).
- **Gravar a tela:** iniciar e parar; o vídeo vai para Vídeos/Optimus (ffmpeg).
- **Personagem novo, de corpo inteiro:** desenho mais caprichado (degradês, sombras, bigodes,
  sobrancelhas, piscadas) e boca que acompanha a voz de verdade enquanto ele fala, na tela,
  na ilha do topo e no modo imersivo.
- **Guarda-roupa** (menu 👕): 15 roupas, 16 chapéus, óculos, cachecol, gravata e medalha,
  16 visuais prontos e um visual para cada persona. "Testar fala" mostra ele falando vestido.
- **Personagens novos:** 9 tipos (hamster, gato, cachorro, coelho, raposa, urso, panda, robô e
  humano no estilo anime), masculinos e femininos, 24 personagens prontos e 31 conjuntos
  completos. Guarda-roupa com cabelos, barbas, máscaras, calças, bermudas, saias, tênis, botas,
  sandálias, chinelos, luvas, capacetes (moto, obra, viking, cavaleiro, bombeiro) e roupas novas
  (ninja, herói com capa, armadura, uniforme escolar, marinheiro, gala, quimono...).
- **macOS:** CI roda os testes também num Mac (macos-latest); otimização profunda no Mac
  (janelas, Dock e Finder sem animações, com desfazer); notificações de outros apps no painel
  (com Acesso Total ao Disco); a ilha some durante jogos e vídeos em tela cheia no Mac.
- **Personagens épicos:** dragão, dragão serpente, elfo, fada, anão, sereia/tritão, centauro e
  ciclope (17 tipos e 47 personagens prontos, com cavaleiros, Papai Noel e Mamãe Noel). Itens na
  mão (espadas, espada e escudo, katana, sabre de energia, machado, martelo, cajado, varinha,
  tridente, arco, lança), óculos novos (aviador, visor futurista, steampunk, gatinho, estrela) e
  22 conjuntos épicos modernos, medievais, futuristas e místicos (53 no total, separados por estilo).
  Cor dos detalhes para asas, cauda de sereia e corpo de cavalo.
- **Personagem interativo:** olhos e cabeça seguem o mouse, balões com respostas ao clique,
  carinho na cabeça (fica apaixonado), cócegas na barriga, arrastar e soltar, tontura com muitos
  cliques e duplo clique no cartão Hoje para começar a ouvir. Contorno, sombra e luz no desenho.
- **O personagem vira a logo:** Guarda-roupa > "⭐ Usar como logo" troca menu, tela inicial, aba,
  ícones do app, núcleo e avisos (`/api/logo`, arquivos em `logo/` na pasta do Optimus).
- **Mapa da memória:** os fatos que ele sabe de você ligados por assunto, com as fontes que
  estudou, num desenho que dá para arrastar (`/api/memoria/mapa`).
- **Otimização profunda do Windows:** `pc_otimizar_profundo` cria um ponto de restauração
  antes (se não conseguir, não muda nada), guarda os valores antigos e muda plano de energia,
  efeitos visuais, apps em segundo plano, dicas, gravação de jogos e DNS rápido.
  `pc_otimizacao_desfazer` volta tudo.
- **Notificações de outros apps** (Configurações > Geral): WhatsApp, Telegram e outros
  aparecem no cartão Hoje e o Optimus lê quando você pede ("quem me mandou mensagem?").
  Linux pelo D-Bus; Windows pela central de notificações (precisa de `winrt`).
- **Instaladores:** `.deb` e AppImage (Linux), Inno Setup (Windows) e `.pkg` (macOS) em
  `packaging/`, gerados pelo workflow `instaladores` ao criar uma tag `v*`.

Varredura de 19/12/2026, modelos novos e funções trazidas do Open Ultron:

- **Comandos rápidos entendem frases do dia a dia.** "Olá, que horas são?", "bom dia Optimus,
  que dia é hoje?" e "... por favor" caíam no modelo (lento num PC fraco). Agora respondem na
  hora, sem IA, junto com volume ("aumentar o volume", "volume em 30%", "silencia"), brilho,
  mídia ("pausa a música", "pula a música"), senha forte, cara ou coroa, dado, contas
  ("quanto é 15*3") e "o que tem na minha tela?".
- **Comando rápido que falha não trava mais.** Se o PC não tem controle de som, por exemplo, o
  Optimus diz o motivo na hora em vez de mandar o pedido para o modelo e fazer esperar.
- **Modelos locais de dezembro de 2026 no catálogo:** Qwen 4 (35B-A3B, contexto de 1M), Qwen 3.8
  27B (o melhor em programação numa placa de 24 GB), Qwen 3.6, Gemma 4 (e2b a 31B, com visão),
  Qwen3-VL 8B, LFM3 1.7B e LFM2.5 8B (muito rápidos na CPU). Nemotron 3.5 Bolt, Inkling 2 Mini
  e Muse Glimmer entram em "novidades" até o nome no Ollama ser conferido. Placa de 24 GB passa a
  usar o Qwen 3.8 27B e estações com mais de 40 GB, o Qwen 4.
- **IA na nuvem não quebra quando o provedor aposenta um modelo.** O `gpt-5-mini` (desligado em
  11/12/2026), o `gemini-2.5-flash` e o `qwen-plus` saíram dos padrões; e, se um provedor
  responder que o modelo não existe mais, o Optimus escolhe sozinho um parecido da lista dele
  (mesma família e faixa) e repete o pedido.
- **NVIDIA grátis (Nemotron)** entra na "IA grátis automática": chave `nvapi-` gratuita do
  build.nvidia.com em `optimus chaves definir provedores.nvidia_chave`.
- **Proteção do que vai para a nuvem.** Antes de um pedido sair para OpenAI, Gemini, Groq,
  NVIDIA etc., chaves de API, tokens, números de cartão, códigos de verificação (2FA) e CPF viram
  marcadores (`<CARTAO>`, `<CODIGO>`...). A IA local recebe o texto original.
- **Voz ID: responde só à sua voz.** `optimus voz-id cadastrar` grava 3 frases; depois a TV, um
  vídeo ou uma visita dizendo "Optimus" são ignorados (no modo voz e no "Ao vivo" com Whisper).
  Roda offline (CAM++, sherpa-onnx); nenhum áudio é guardado. `voz.voz_id_limiar` ajusta o rigor.
- **"O que tem na minha tela?"** (`ver_tela`): print descrito por um modelo de visão do próprio PC
  (Qwen3-VL, Gemma 4...). A imagem nunca sai do computador.
- **Modo piloto (Windows):** `piloto_ler_janela`, `piloto_clicar` e `piloto_digitar` leem os
  botões e campos da janela pelo nome (como um leitor de tela) e clicam ou digitam. Fica no grupo
  `teclado_mouse` (desligado por padrão), pede confirmação e nunca digita em campo de senha ou
  cartão.
- **Telegram:** `optimus telegram` conversa pelo celular, com texto ou áudio (a resposta volta em
  áudio também). Só ids permitidos conversam; ações de risco nunca rodam pelo Telegram.

Correções do uso real (PC sem placa de vídeo, acesso pelo celular):

- **Edton Braz é própria do Optimus e roda offline.** Sem API e sem chave: Kokoro `pm_santa`
  3 semitons mais aguda (narrador jovem, claro e animado). A ElevenLabs virou opcional
  (`voz.edton_elevenlabs`).
- **Certificado do https se renova sozinho.** O endereço seguro do celular (microfone e câmera)
  confere o certificado a cada 12 horas e o refaz quando falta 30 dias para vencer, quando venceu
  ou quando o IP do PC mudou, sem reiniciar o Optimus. O painel mostra até quando ele vale e tem
  o botão "Renovar agora". Configurável em `web.certificado_auto`, `web.certificado_renovar_dias`
  e `web.certificado_verificar_horas`.
- **Atualização pelo painel instala bibliotecas novas no clone do Git.** Antes o `git pull` trocava
  o código e, se o `pyproject.toml` pedisse uma biblioteca nova, o Optimus quebrava ao reiniciar.
- **`optimus voz-diagnostico` existe de verdade** (era citado e não existia): lista microfones e
  motores de voz. A escolha `escuta.microfone` agora vale na gravação (antes era ignorada).
- **Aparelhos na rede** funcionam no Linux sem `arp`/`ip` (lê `/proc/net/arp`).
- **Modo demonstração:** não avisa mais "modelo não instalado", mostra o motor "demo" no painel,
  responde "Como está o meu PC?" e "O que tem nos meus Downloads?" com os dados de verdade.
- **Prints novos** de todas as telas (incluindo Estúdio, PDF, Biblioteca, ZIM, Módulos e
  Laboratório) e topo do celular sem quebrar "Ao vivo"/"Gestos".

- **Edton Braz igual à referência.** Com a chave da ElevenLabs, a voz agora usa o modelo Eleven v4
  (o da amostra "Matheus") e os ajustes salvos na própria voz, com semelhança alta e sem estilo
  exagerado. Antes usava o multilíngue v2 com estilo 0,68 e 8% mais rápida, o que afastava a fala
  da referência. Se a conta não tiver o v4, cai para o multilíngue v2 sem perder a fala. Modelo
  configurável em `voz.elevenlabs_modelo`. A reserva gratuita (Titan) ficou um pouco mais aguda.

- **Modelo rápido só se estiver instalado.** Com pouca RAM o Optimus escolhia `qwen3.5:0.8b` mesmo
  sem ele no Ollama e dava erro. Agora usa o rápido configurado se existir, senão o menor modelo
  instalado, e por último o principal. Se o principal não estiver instalado, usa outro que esteja.
- **Download de modelos honesto.** "Instalado" só aparece quando o Ollama diz que terminou e o
  modelo está na lista. Um erro do Ollama (nome errado, sem internet, disco cheio) aparece na tela,
  e o botão nunca mais fica preso em "Baixando…". Os cartões das famílias mostram o que já está
  instalado e o progresso do download.
- **Motores do estúdio reconhecidos sem reiniciar.** Um pacote instalado com o Optimus aberto
  passa a valer na hora. A aba Modelos mostra o Python do Optimus e o comando `pip` exato para
  ele, confere depois de instalar e avisa se o pacote não apareceu.
- **Microfone no celular:** o navegador só libera o microfone em https. O acesso pelo celular
  ganhou um endereço https (certificado próprio deste PC, na porta ao lado). O QR code já aponta
  para ele, e o aviso do microfone mostra o link certo.

Fase 1 do plano de novas funções:

- **Atualização pelo GitHub para qualquer instalação:** `optimus atualizar` (com `--verificar`,
  `--voltar`, `--canal beta`). Sem Git, baixa a release, confere o SHA-256, guarda a versão atual e
  permite voltar. Atualização automática opcional, com tempo de espera, janela de horário e versão
  maior sempre pedindo confirmação. Workflow que publica releases com `SHA256SUMS`.
- **Catálogo dinâmico de modelos** (`optimus modelos --atualizar`), com laboratório e licença de cada
  um e lançamentos recentes (Gemma 4, Qwen 3.6/3.8, GLM‑5.3, Nemotron 3, DeepSeek V4...). Qualquer
  modelo, mesmo sem avaliação, tem a memória estimada (`--cabe`) e pode ser testado no PC
  (`--avaliar`).
- **11 provedores novos** e **IA grátis automática** (`backend = "gratis"`: Groq, Gemini, Cerebras e
  OpenRouter em fila, trocando sozinho ao bater no limite).
- **Cofre de chaves** (`optimus chaves`): chaves de API no cofre criptografado do sistema.
- **Cliente MCP** (`[[mcp]]`, `optimus mcp`): outros apps e serviços viram ferramentas.

Estúdio de voz (parte 1):

- **Narração** em português do Brasil com qualquer voz, e em mais 17 idiomas; nova voz original
  **Mordomo**.
- **Clonagem de voz** com declaração de consentimento (Chatterbox, MIT), **vozes por descrição**
  ("masculina grave e calma"), ajustes de tom, ritmo e expressão, exportar/importar `.optimusvoz`
  e **conversor de voz**.
- **Transcrição** de áudio e vídeo para TXT/SRT/VTT, **tradução de legendas** com glossário por
  projeto e **dicionário de pronúncia**.
- **Legendar e dublar vídeos**: tradução, fala sincronizada, legenda em faixa ou queimada, voz
  original do vídeo clonada, retomada de onde parou, fila com progresso e cancelamento, lote.
- `optimus estudio ...`, ferramentas por voz e API compatível com a OpenAI (`/v1/audio`).
- Todo áudio gerado leva a etiqueta "Voz gerada por IA" nos metadados.

Estúdio de voz (parte 2):

- **Tela Estúdio de voz** no `optimus gui`: narrar, legendar e dublar, vozes (criar, clonar,
  apagar), audiolivro, história, ferramentas, pronúncia, histórico e tarefas com progresso.
- **Dublagem com várias pessoas:** quem fala quando (diarização offline), uma voz para cada
  pessoa ou elenco escolhido, clonagem de cada pessoa, e **só a música por baixo** da voz nova.
- **Audiolivros** de EPUB, PDF, DOCX, TXT e Markdown: MP3 por capítulo e M4B com capítulos e capa.
- **Histórias e podcasts com várias vozes** a partir de um roteiro "Nome: fala", com legenda.
- **Separar voz da música** (Demucs) e **legenda com o nome de quem fala**.
- **Marca d'água inaudível** em todo áudio gerado, que sobrevive a MP3/AAC, e
  `optimus estudio verificar-ia`.
- **Ditado em qualquer programa** (`optimus ditado`), com pontuação falada.
- Transcrição reserva com sherpa-onnx (modelos do GitHub) quando o faster-whisper não abre.

Estúdio de voz (paridade completa):

- **OmniVoice** (Apache-2.0) como motor: clonagem em 600+ idiomas, **voz desenhada pela
  descrição** ("feminina idosa, grave, sotaque britânico"), voz automática por idioma, sons como
  `[risada]` e **fala já no tempo certo** na dublagem.
- **Vozes Piper offline** (Faber, Cadu, Jeff e Edresson em pt-BR, e outros idiomas), baixadas do
  GitHub na primeira vez.
- **Servidor de voz remoto** compatível com a OpenAI para narrar, clonar e transcrever com a placa
  de vídeo de outra máquina.
- **Gerenciador de modelos** (`optimus estudio modelos`, aba Modelos): instala, remove, mostra
  tamanho e licença. **Predefinições de desempenho** (rápido, equilibrado, qualidade, automática).
- **Marcas de expressão** em qualquer motor: `[pausa 1,5]`, `[risada]`, `[suspiro]`...
- **Receitas** (ações com opções salvas) e **pastas observadas** que processam cada arquivo novo.
- **Servidor MCP** (`optimus mcp-servidor`): Claude Desktop, Cursor, VS Code e outros usam o
  estúdio do Optimus como ferramenta.
- Transcrição e tradução aceitam ~100 idiomas (todos os do Whisper) e qualquer código ISO.

Fase 2 (produtividade):

- **Utilitários do dia a dia:** gerar senha forte, cara ou coroa, dado e sorteio, "quantos dias
  faltam pro Natal/Carnaval/Páscoa", cotação e conversão de moedas (dólar, euro, bitcoin...).
- **Textos rápidos:** guarde pix, endereço ou assinatura e diga "copia meu pix".
- **Caderno de notas** em Markdown: "anota que preciso comprar café", listar, ler, buscar, apagar.
- **Desfazer a organização de pasta** e **desligar/reiniciar daqui a X minutos** ("desliga o PC em
  30 minutos"; "cancela o desligamento").
- **Modo só executar:** o Optimus faz e fica quieto (confirmações de segurança continuam faladas).
- **Celular:** QR code para abrir o Optimus no telefone e **link de agenda (.ics)** que põe os
  lembretes no calendário do iPhone, Google Agenda ou Outlook.
- **MCP remoto:** envia o cabeçalho `MCP-Protocol-Version` depois do `initialize`.

- **Licença:** o Optimus passou para a PolyForm Noncommercial 1.0.0 — livre para uso não
  comercial e com licença comercial à parte com o proprietário (LICENSE-COMMERCIAL.md).
- **Travamentos:** um modelo que para de responder é interrompido com mensagem clara depois de
  `motor.tempo_sem_resposta` (120 s) sem nada, em vez de prender a tela por até 10 minutos; a tela
  não fica mais presa em "Pensando…" se o Optimus for reiniciado no meio da resposta.
- **Voz fora do ao vivo:** desligar o ao vivo (ou o 🔈) no meio da resposta corta a fala na hora.
- **Controle de verdade sem Home Assistant:** tomadas, interruptores e lâmpadas TP-Link Kasa pela
  Wi-Fi (procurar, ligar, desligar, alternar, brilho).
- **Webcams por cabo** (e a do notebook) como câmeras `usb:N`, ao vivo na tela Casa e em fotos.
- **Gestos pela câmera** no navegador (MediaPipe): parar, aprovar, negar, ao vivo e falar.
- **macOS:** instalador (Homebrew), volume, mídia, brilho, apps, energia, Bluetooth, rede local e
  início automático (launchd).

Correções do primeiro uso real (i3 de 2 núcleos, `qwen3.5:2b`):

- **Respostas lentas (114 s, 318 s):** o modo "pensamento" do qwen3.5 estava ligado e o Optimus mandava
  ~40 ferramentas em todo pedido, estourando o contexto de 4.096 tokens. Agora: `think: false`, resposta
  em streaming, só as ferramentas da intenção do pedido (nenhuma numa conversa comum, no máximo 6 em
  modelos pequenos) e pesquisas óbvias feitas antes do modelo.
- **Lembretes criados sozinho:** consequência do contexto estourado (o modelo lia a própria instrução
  como pedido). Corrigido, com limpeza automática do lixo da 0.1 e lembretes duplicados ignorados.
- **Botões Aprovar/Negar:** cada confirmação tem um id, o servidor recusa respostas fora de hora e a tela
  mostra erro em vez de fingir que funcionou. Botões com cor sólida e texto legível.
- **Voz só falava parte da resposta:** a fala era cortada em 1.500 caracteres. Agora a resposta inteira é
  falada frase por frase, e o navegador fala com a voz dele se a do PC falhar.
- **Sem internet:** a pesquisa tenta DuckDuckGo, DuckDuckGo HTML, Bing e Wikipédia, nessa ordem; notícias
  pelo Google Notícias.

Novidades:

- **Hábitos e timers (recursos do painel):** acompanhamento de hábitos com sequência de dias
  seguidos (streak) — `habito_criar`, `habito_marcar`, `habitos_listar`, `habito_apagar` — e
  timers de contagem regressiva com nome — `timer_criar`, `timers_listar`, `timer_cancelar`.
  Tudo guardado no banco local (novas tabelas `habitos`, `habito_marcacoes`, `timers`). Os
  timers venceram no mesmo laço dos lembretes e tocam o alarme (interface/voz).
- **Histórico de copiados:** o Optimus guarda o que você copia (Ctrl+C) num histórico local,
  no seu PC, para você achar e reusar depois. Ferramentas `copiados_listar`, `copiado_usar`
  (coloca de volta na área de transferência), `copiado_apagar` e `copiados_limpar` (nova
  tabela `copiados`, preserva espaços/quebras, dedup e só os últimos N). A captura é **opt-in**
  e vem desligada (`[copiados] ativo = true` liga), porque ler a área de transferência é
  sensível. As ferramentas devolvem só uma prévia curta (o texto inteiro nunca vai para o
  modelo); `copiado_usar` restaura o item direto na área de transferência do PC. A aba
  Copiados no painel vem numa próxima fatia.
- **Rotinas (sequências que você dispara por um nome):** uma rotina é uma lista de passos em
  ordem — cada passo um pedido em texto, como você falaria com o Optimus (ex.: "bom dia" →
  resumo do dia, previsão do tempo, tocar playlist). Ferramentas `rotina_criar`,
  `rotinas_listar`, `rotina_executar` (devolve os passos em ordem para a interface/voz
  rodarem um a um) e `rotina_apagar` (novas tabelas `rotinas` e `rotina_passos`). Tudo no
  banco local. A aba Rotinas no painel vem numa próxima fatia.
- **Lembretes atrasados em destaque:** `listar_lembretes` agora marca os lembretes atrasados
  (pendentes cujo horário já passou) e os coloca no topo da lista; cada lembrete traz
  `atrasado` e `faltam_seg`, para a interface/voz destacarem o que está em atraso.
- **Palavra de ativação configurável:** dá para trocar a palavra que chama o Optimus na
  conversa por voz (padrão "optimus") — ex.: "me chame de Jarvis". Ferramentas
  `palavra_ativacao_definir` e `palavra_ativacao_ver` (guardam em `[voz] palavra_ativacao`).
- **Biblioteca de documentos (converse com os seus arquivos, offline):** `optimus biblioteca
  <pasta>` e as ferramentas `biblioteca_indexar`/`biblioteca_listar`/`biblioteca_esquecer`
  apontam o Optimus para uma pasta inteira (txt, md, csv, html, PDF...) e indexam tudo no
  conhecimento local (FTS5), sem mandar nada para fora. Idempotente: só reprocessa o que mudou e
  remove do índice o que sumiu. Depois, perguntas sobre os documentos são respondidas na hora, do
  próprio banco. Veja `optimus/biblioteca.py`.
- **Reconhece upgrade de peça e recomenda/baixa o modelo:** além da detecção de hardware e do
  aviso quando a máquina melhora (que já existiam), agora há ferramentas e o comando
  `optimus modelos` para ver o melhor modelo que cabe no PC por família, o que já está instalado
  e o que falta. Ferramentas `modelos_recomendados`, `modelo_baixar` (baixa pelo Ollama; vazio =
  o recomendado) e `modelo_usar`. Do PC fraco ao supercomputador, sempre o maior que couber.
- **Base de conhecimento própria embutida:** o Optimus já vem com conhecimento geral e benigno
  (sobre ele mesmo, primeiros socorros, conversões e medidas, redes e PC, referência de
  programação) em `optimus/knowledge/*.md`. Esses textos são indexados no banco local (FTS5) ao
  iniciar, então viram respostas prontas sem precisar da web nem gastar o modelo grande — ajuda a
  velocidade, principalmente em PC fraco. A indexação é idempotente (`optimus/conhecimento.py`):
  só reindexa o que mudou e remove fontes de arquivos que sumiram, sem duplicar.
- **Mais rápido e mais leve (velocidade e consumo):** a resposta agora tem um limite de
  tamanho (`num_predict`/`max_tokens`), então o modelo para de escrever em vez de se estender
  à toa — o que mais pesava em CPU fraca. Respostas faladas usam um limite curto
  (`motor.max_resposta_voz`, 320 tokens) e PCs em modo econômico limitam também o texto
  (`motor.max_resposta_economico`, 768). Em modo econômico, perguntas curtas vão direto para o
  modelo rápido. Vale para Ollama e para servidores compatíveis com a OpenAI.
- **Autoatualização pelo GitHub com barreira de privacidade (Zero-Leak):** `optimus/privacy_guard.py`
  varre tudo antes de qualquer commit automático, bloqueando arquivos sensíveis (`.db`, `.env`,
  `config.toml`, memórias, gravações) e mascarando chaves de API, tokens, chaves privadas, IPs, MACs,
  senhas de Wi-Fi e caminhos com o nome do usuário. `optimus/updater.py` baixa atualizações com `git pull`
  seguro (preservando os dados locais, que ficam fora do Git) e só commita/envia depois de uma revisão de
  privacidade limpa. Ferramentas `atualizacao_verificar`, `atualizacao_baixar` e `privacidade_revisar`.
  Veja [docs/atualizacao.md](docs/atualizacao.md).
- Núcleo (HUD) com orbe animado, conversa **ao vivo** por voz (palavra "Optimus", duas palmas,
  interrupção com "pare"), abertura com o logo, relógio e anéis de CPU/RAM/tokens por segundo.
- Modos Pesquisar na web, Gerar imagem, Pensar a fundo e Programar; botão Parar que cancela o pedido.
- Gerar imagens (Stable Diffusion local ou gerador online gratuito), mostradas na conversa.
- Vozes Prime, Valkyrie, Nexus, Cyber, Stealth, Elite (ElevenLabs), Aurora, Lyra e Titan.
- Modelos de várias famílias com o melhor para o hardware e aviso quando o hardware melhora.
- Casa: comandos encadeados (Assist do Home Assistant), relatório com sugestões, Alexa, câmeras ao vivo,
  conectar Bluetooth.
- Agente de código (ler, editar, buscar, git, docker, testes) e especialistas Dev, DevOps, Pesquisa e
  Segurança; volume, brilho, mídia, desempenho, Wake-on-LAN e SSH para outros PCs.
- `optimus startup install|remove|status|restart|logs` (systemd, Agendador de Tarefas, Termux:Boot).

Ainda não validado em hardware real nesta versão: modelo real no Ollama (os testes usam um servidor que
fala o protocolo do Ollama), microfone físico, Whisper, Termux no Android e câmeras/Bluetooth reais.
