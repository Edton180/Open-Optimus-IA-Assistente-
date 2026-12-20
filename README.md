<div align="center">

<img src="docs/imagens/logo.png" alt="Open Optimus" width="260">

# Open Optimus

**Assistente de IA pessoal, autônomo e de código aberto, que roda no seu próprio computador.
Conversa por voz, pesquisa na internet, controla o PC e integra dispositivos de casa por adaptadores configurados. Windows, macOS, Linux e Android.**

[![CI](https://github.com/Edton180/Open-Optimus-IA-Assistente-/actions/workflows/ci.yml/badge.svg)](https://github.com/Edton180/Open-Optimus-IA-Assistente-/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-12%2B%20%7C%20Apple%20Silicon-000000?logo=apple&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-Ubuntu%20%7C%20Fedora%20%7C%20Arch-FCC624?logo=linux&logoColor=black)
![Android](https://img.shields.io/badge/Android-Termux-3DDC84?logo=android&logoColor=white)
![IA local](https://img.shields.io/badge/IA-100%25%20local%20ou%20nuvem-7a5cff)
![Licença](https://img.shields.io/badge/licen%C3%A7a-fonte%20aberta%20(n%C3%A3o%20comercial)-39e15a)

Desenvolvido por **Edton Braz** ([@Edton180](https://github.com/Edton180))

</div>

> [!WARNING]
> **Aviso de responsabilidade.** O Optimus é um software livre que executa ações reais no seu computador
> (arquivos, programas, comandos, internet e aparelhos da casa) e responde com o modelo de IA que **você**
> escolher, sem filtros de conteúdo adicionados pelo aplicativo. **Todo o uso, as respostas geradas e as
> consequências das ações são de inteira responsabilidade de quem instala e opera o sistema.** Use de acordo
> com a lei do seu país e os termos dos serviços que você conectar. O software é fornecido "como está", sem
> garantias, conforme a [licença](LICENSE).

## O que é

O Optimus é um agente de IA que mora no seu PC. Você fala ou escreve, e ele **entende, decide e faz**:
pesquisa na internet, lê páginas, organiza arquivos, abre programas, roda comandos, cria lembretes,
controla luzes, tomadas, TV e ar-condicionado, tira foto das câmeras, aprende com sites e documentos e
lembra do que você contou. Tudo com a sua aprovação nas ações perigosas.

O cérebro é um **modelo de IA local** (Ollama, llama.cpp, LM Studio...) que o Optimus **escolhe sozinho de
acordo com o seu hardware**: de um notebook com 4 GB de RAM até uma placa de vídeo de 24 GB. Funciona
**offline**. Se quiser mais força, ele usa a placa de vídeo de **outro PC da casa** ou **outras IAs**
(OpenAI, Claude, Gemini, Groq, OpenRouter, DeepSeek...), passando para a próxima se uma cair.

A personalidade é sua: você escolhe o modelo e escreve o prompt de sistema. O Optimus não acrescenta
nenhuma camada de censura nas conversas. A única proteção do aplicativo é nas **ações no computador**:
apagar, desligar, instalar e afins sempre pedem confirmação.

É inspirado no [OpenJarvis](https://github.com/open-jarvis/OpenJarvis) (Stanford, Apache 2.0) e em
projetos da comunidade, reescrito do zero com foco em voz, controle do PC, casa inteligente e PCs fracos.
Veja [o que mudou](docs/o-que-mudou.md).

## Telas

![Núcleo do Optimus](docs/imagens/telas/00-nucleo-hud.jpg)

**Núcleo (HUD):** o orbe reage à sua voz e à voz do Optimus. Ligue **🎙️ Ao vivo**, diga
*"Optimus, ..."* (ou bata duas palmas) e converse; ele responde falando frase por frase enquanto o texto
ainda está chegando, e para quando você diz *"pare"*.

| | |
|---|---|
| ![Assistente no topo](docs/imagens/telas/27-assistente-no-topo.jpg) **Ilha no topo da tela e widgets na área de trabalho** | ![Personagem](docs/imagens/telas/29-personagem.jpg) **47 personagens prontos: animais, robôs, magos, anime, dragões, elfos, fadas, sereias, centauros, cavaleiros e mais** |
| ![Modo imersivo](docs/imagens/telas/28-imersivo.jpg) **Modo imersivo em tela cheia** | ![Início](docs/imagens/telas/01-inicio.jpg) **Cartão "Hoje" com tarefas, lembretes e timers** |
| ![Confirmação no núcleo](docs/imagens/telas/19-confirmacao-hud.jpg) **Aprovar ou negar ações (clique ou voz)** | <img src="docs/imagens/telas/18-celular-ao-vivo.jpg" width="220" alt="Celular ao vivo"> **Ao vivo no celular** |
| ![Conversa](docs/imagens/telas/02-conversa.jpg) **Conversa com ferramentas** | ![Confirmação](docs/imagens/telas/03-confirmacao.jpg) **Confirmação de ação crítica** |
| ![Estúdio](docs/imagens/telas/22-estudio.jpg) **Estúdio de voz: narrar, legendar, dublar** | ![PDF](docs/imagens/telas/23-pdf.jpg) **Documentos e PDF** |
| ![Biblioteca](docs/imagens/telas/21-biblioteca.jpg) **Biblioteca de documentos** | ![ZIM](docs/imagens/telas/26-zim.jpg) **Conhecimento offline (ZIM)** |
| ![Câmeras](docs/imagens/telas/20-cameras.jpg) **Casa inteligente e câmeras** | ![Módulos](docs/imagens/telas/24-modulos.jpg) **Central de módulos** |
| ![Vozes](docs/imagens/telas/11-vozes.jpg) **Vozes prontas, incluindo a Edton Braz** | ![Motor](docs/imagens/telas/10-motor.jpg) **Motor escolhido pelo hardware** |
| ![Rede](docs/imagens/telas/12-rede.jpg) **Outras IAs e outros PCs** | ![Ferramentas](docs/imagens/telas/13-ferramentas.jpg) **Você liga o que ele pode fazer** |
| ![Personas](docs/imagens/telas/05-personas.jpg) **Personas com prompt, modelo e voz** | ![Laboratório](docs/imagens/telas/25-laboratorio.jpg) **Laboratório de dados** |
| ![Guarda-roupa](docs/imagens/telas/30-guarda-roupa.jpg) **Guarda-roupa: personagem, cabelo, barba, roupa, calça, sapato, capacete e máscara** | ![Mapa da memória](docs/imagens/telas/31-mapa-memoria.jpg) **Mapa da memória** |
| ![Personagem interativo](docs/imagens/telas/32-personagem-interativo.jpg) **Interativo: segue o mouse, gosta de carinho, dá para arrastar** | ![Personagem como logo](docs/imagens/telas/33-personagem-logo.jpg) **O personagem escolhido vira a logo do Optimus** |
| ![Conjuntos](docs/imagens/telas/34-conjuntos.jpg) **31 conjuntos completos, do casual ao cavaleiro** | |
| ![Memória](docs/imagens/telas/07-memoria.jpg) **Memória, lembretes e conhecimento** | <img src="docs/imagens/telas/17-celular-conversa.jpg" width="220" alt="Celular"> **No celular** |

Todas as telas em [docs/telas.md](docs/telas.md). As capturas foram feitas no **modo demonstração**
(`optimus --demo`): as ferramentas rodaram de verdade (sistema, arquivos, lembretes, confirmação), mas as
frases de resposta vêm de regras simples, sem modelo de IA. Com o Ollama, as respostas vêm do modelo.

## Funções

| Grupo | O que faz |
|---|---|
| Motor de IA | Ollama, llama.cpp, LM Studio, vLLM ou qualquer API compatível com OpenAI. Modelos de **várias famílias** (Qwen, Gemma, Llama, DeepSeek, Phi, Mistral, gpt-oss) com o melhor de cada uma para o seu PC, e **aviso para trocar por um maior quando o hardware melhora**. **Escolhe o modelo pelo hardware** (6 perfis, de 0,8 a 35 bilhões de parâmetros), modelo rápido para voz, **guarda de recursos** (troca para o modelo leve se faltar RAM, prioridade baixa, modo econômico), lê chamadas de ferramenta escritas no texto por modelos pequenos |
| Outras IAs e PCs | Usa a placa de vídeo de outro PC da rede, OpenAI, Claude, Gemini, Groq, **NVIDIA (Nemotron grátis)**, OpenRouter, DeepSeek, Mistral; ordem de prioridade e troca automática se um falhar; **troca sozinho um modelo que o provedor aposentou**; chaves, cartões, códigos 2FA e CPF são **mascarados antes de ir para a nuvem** |
| Agente autônomo | Ciclo de ferramentas (ReAct), **modo autônomo** que planeja e executa até concluir (`optimus tarefa "..."`), roteador rápido para comandos óbvios, proteção contra laços |
| Internet | Pesquisa com buscadores de reserva (DuckDuckGo, Bing, Wikipédia), notícias do Google Notícias, leitura de páginas, clima (sem chave de API), **gerar imagens** (Stable Diffusion do PC ou gerador online gratuito) |
| Controle do PC | Arquivos e pastas (listar, ler, criar, copiar, mover, apagar, buscar), comandos (PowerShell/bash), abrir programas e sites, processos, energia (desligar, reiniciar, suspender, bloquear), teclado, mouse, prints e área de transferência |
| Casa inteligente | Home Assistant (Wi-Fi, Bluetooth, Zigbee, Matter, **infravermelho**), **comandos encadeados** ("apague a sala e ligue o ventilador"), relatório com **sugestões** (calor, umidade, portas abertas), **Alexa** falando avisos, pré-visualização periódica de câmeras (Home Assistant, HTTP snapshot, RTSP e **webcams por cabo**; não é streaming/NVR), **tomadas e lâmpadas TP-Link Kasa compatíveis sem Home Assistant**, vizinhos de rede conhecidos pelo cache ARP e aparelhos Bluetooth compatíveis |
| Voz | **Conversa ao vivo** no navegador: escuta contínua, palavra "Optimus", **duas palmas**, interrupção com "pare", resposta falada frase por frase enquanto chega. Reconhecimento do navegador ou offline (Whisper). **Gestos pela câmera** (✋ parar, 👍 aprovar, 👎 negar, ✌️ ao vivo, ☝️ falar). Vozes **Prime, Valkyrie, Nexus, Cyber, Stealth**, **Edton Braz** (própria do Optimus, offline), Aurora, Lyra, Titan e **Elite** (ElevenLabs); troque falando "mude para a voz Nexus". Confirmação por voz. **Voz ID**: responde só à sua voz, ignora a TV e outras pessoas (`optimus voz-id cadastrar`) |
| Estúdio de voz | **Narração**, **clonagem de voz** (com consentimento), vozes criadas por descrição, **transcrição** (TXT/SRT/VTT), **legendas** traduzidas (queimadas ou em faixa), **dublagem de vídeos** com a sua voz, a voz original ou uma voz para cada pessoa, **audiolivros** (M4B com capítulos), **histórias e podcasts com várias vozes**, separar voz da música, **ditado em qualquer programa**, marca d'água de IA, glossário, dicionário de pronúncia, tela própria no `optimus gui`, API compatível com a OpenAI e **servidor MCP**. Motores OmniVoice (600+ idiomas, voz por descrição), Chatterbox, Piper e servidor remoto, gerenciador de modelos, receitas e pastas observadas. **Português do Brasil em primeiro lugar** |
| Dia a dia | Senha forte, sorteios, dias até uma data, cotação de moedas, **textos rápidos** ("copia meu pix"), **caderno de notas**, desligar o PC em X minutos, **modo só executar**, QR code para o celular e **lembretes no calendário do iPhone** |
| Memória | Fatos de longo prazo, **base de conhecimento** que aprende com sites, arquivos e PDFs e é consultada sozinha, lembretes e alarmes (com repetição) e **mapa da memória** (o que ele sabe de você ligado por assunto) |
| Interface | Painel web local com histórico, **projetos**, **personas**, **biblioteca de prompts**, **conversa em grupo** (várias personas respondem), uso de CPU/RAM ao vivo, registro de ações, tema escuro, funciona no celular e pode virar app (PWA) |
| Segurança | 4 níveis de risco, 3 modos (seguro, equilibrado, autônomo), confirmação estrita (negação sempre vence), comandos que destroem o sistema bloqueados, registro de tudo com senhas mascaradas, senha para acesso pela rede |
| Tela e piloto | **"O que tem na minha tela?"** com um modelo de visão do próprio PC (a imagem não sai do computador). **Modo piloto** no Windows: lê botões e campos da janela pelo nome e clica ou digita (nunca em campo de senha) |
| Celular | **Telegram**: mande texto ou áudio e receba a resposta em texto e voz (`optimus telegram`); só os seus ids conversam |
| Assistente no topo | **Ilha no topo da tela** que abre ao passar o mouse (hora, timers, lembrete, tarefas, Spotify com capa, trabalhos do Claude Code ao vivo e um campo para pedir), **personagens próprios** que falam com a boca no ritmo da voz e têm 13 expressões: **17 tipos** (hamster, gato, cachorro, coelho, raposa, urso, panda, robô, humano no estilo anime, dragão, dragão serpente, elfo, fada, anão, sereia/tritão, centauro e ciclope), **masculinos e femininos**, **47 personagens prontos** (cavaleiros, Papai Noel e Mamãe Noel inclusos) e um **guarda-roupa** com 10 cabelos, 5 barbas, 5 máscaras, 44 roupas, 12 calças, bermudas e saias, 12 calçados (tênis, botas, sandálias...), 13 luvas, 33 chapéus e capacetes, 13 óculos e enfeites de rosto, **16 itens na mão** (espadas, escudo, katana, sabre de energia, machado, cajado, varinha, tridente, arco...) e **53 conjuntos completos** (dia a dia, modernos, medievais, futuristas e místicos), um visual para cada persona, **interativo** (olhos seguem o mouse, carinho na cabeça, cócegas na barriga, arrastar e soltar, duplo clique para falar com ele), **vira a logo do sistema** com um clique, **notificações do WhatsApp e de outros apps** no painel, **widgets** (relógio, clima, agenda, tarefas, notas, PC), **modo imersivo**, **segurar uma tecla para falar** e silêncio quando um jogo ou vídeo está em tela cheia |
| Produtividade | **Tarefas** com prioridade, prazo, repetição e subtarefas; **Pomodoro**; **Google Agenda** pelo link iCal; **bom dia completo** (clima, dólar, manchetes, agenda, tarefas e música); **Todoist** |
| Música e caixas | **Spotify** (tocar, fila, aparelhos, trocar onde toca), caixas e TVs **DLNA/UPnP e Chromecast** ("toca na caixa da sala"), **volume por programa** ("abaixa o Spotify para 30") |
| Conexões | **WhatsApp** com a mensagem pronta (você aperta enviar), **e-mails** do Gmail, Outlook, Yahoo e iCloud (só leitura), **automações** Zapier, Make, n8n e IFTTT, **Smart Life/Tuya** na rede local, **Claude Code e Codex** trabalhando no seu projeto |
| Cuidar do PC | **Alerta** quando CPU, memória ou disco passam do limite, **limpeza de temporários**, tirar e devolver programas da inicialização, **otimização profunda do Windows** (cria um ponto de restauração antes e desfaz com um pedido), **gravar a tela**, **atalhos de voz** ligados a teclas e **permissões por tipo de ação** |
| Instaladores | **.deb** e **AppImage** para Linux, instalador do Windows (Inno Setup) e **.pkg** do macOS, gerados pelo GitHub Actions em cada versão |
| Extensível | Plugins: um arquivo `.py` com `@ferramenta` vira uma nova habilidade |

## Instalação rápida

**Windows 10/11** (PowerShell):

```powershell
git clone https://github.com/Edton180/Open-Optimus-IA-Assistente-.git optimus
cd optimus
powershell -ExecutionPolicy Bypass -File scripts\instalar.ps1
```

**Linux** (Ubuntu, Debian, Mint, Fedora, Arch):

```bash
git clone https://github.com/Edton180/Open-Optimus-IA-Assistente-.git optimus
cd optimus
bash scripts/instalar.sh
```

**macOS** (com [Homebrew](https://brew.sh)):

```bash
git clone https://github.com/Edton180/Open-Optimus-IA-Assistente-.git optimus
cd optimus
bash scripts/instalar.sh
```

**Android** (Termux, pelo F-Droid, mais o app Termux:API):

```bash
pkg install git && git clone https://github.com/Edton180/Open-Optimus-IA-Assistente-.git optimus
cd optimus && bash scripts/instalar-android.sh
```

O instalador coloca o Python se faltar, instala o Optimus, **baixa as vozes naturais**, instala o
**Ollama**, **escolhe e baixa o modelo certo para o seu PC** e cria o atalho "Optimus". Depois é só abrir o
atalho ou rodar `optimus gui`. O instalador também liga o **início automático** (o Optimus sobe junto
com o computador); para tirar: `optimus startup remove`.

Passo a passo, instalação manual e requisitos: [docs/instalacao.md](docs/instalacao.md).

## Primeiro uso

```bash
optimus gui                 # interface visual (abre no navegador)
optimus                     # conversa no terminal
optimus voz                 # fale "Optimus, que horas são?"
optimus tarefa "organize minha pasta Downloads por tipo de arquivo"   # modo autônomo
optimus hardware            # perfil escolhido para este PC
optimus startup install     # iniciar junto com o computador (status, restart, logs, remove)
optimus doutor              # diagnóstico
optimus --demo gui          # testar a interface sem modelo de IA
```

Pedidos de exemplo: *"pesquise o preço do dólar hoje"*, *"abre o YouTube"*, *"me lembre de tomar remédio
às 21:00 todo dia"*, *"aprenda este site: https://..."*, *"apaga a luz da sala"*, *"quais programas estão
pesando no PC?"*, *"crie um arquivo com a lista de compras"*.

## Perfis de hardware

| Perfil | Memória útil | Modelo principal | Contexto | Voz (Whisper) |
|---|---|---|---|---|
| mínimo | até 3 GB | `qwen3.5:0.8b` | 2.048 | tiny |
| leve | até 6 GB | `qwen3.5:2b` | 4.096 | base |
| médio | até 10 GB | `qwen3.5:4b` | 8.192 | small |
| forte | até 20 GB | `qwen3.5:9b` | 16.384 | small |
| forte (CPU) | 22 GB+ sem placa | `qwen3.5:35b-a3b` (MoE, rápido na CPU) | 16.384 | small |
| ultra | até 40 GB de VRAM | `qwen3.8:27b` | 32.768 | large-v3-turbo |
| máximo | acima | `qwen4:35b-a3b` | 32.768 | large-v3-turbo |

Memória útil = VRAM da placa (se tiver 4 GB ou mais) ou a RAM que sobra para o sistema não travar.
Cada perfil tem alternativas caso o modelo não exista no seu Ollama, e você pode trocar por **qualquer
modelo** (`optimus config motor.modelo nome-do-modelo`). Detalhes em [docs/motor.md](docs/motor.md).

## Documentação

Proposta comercial (PDF, com todas as telas): [docs/proposta/proposta-comercial.pdf](docs/proposta/proposta-comercial.pdf). Para refazer: `node scripts/gerar_prints.js` e depois `node scripts/gerar_proposta.js`.

| Documento | Assunto |
|---|---|
| [docs/instalacao.md](docs/instalacao.md) | Windows, Linux, macOS, Android, instalação manual e requisitos |
| [docs/telas.md](docs/telas.md) | Todas as telas da interface |
| [docs/como-funciona.md](docs/como-funciona.md) | Agente, ferramentas, memória, personas e modo autônomo |
| [docs/motor.md](docs/motor.md) | Modelos, perfis de hardware, desempenho e modelos sem filtro |
| [docs/rede.md](docs/rede.md) | Usar outros PCs e outras IAs |
| [docs/voz.md](docs/voz.md) | Palavra de ativação, vozes e microfone |
| [docs/estudio.md](docs/estudio.md) | Estúdio de voz: narrar, clonar, legendar, traduzir, dublar vídeos, audiolivros, histórias e ditado |
| [docs/casa.md](docs/casa.md) | Home Assistant, TP-Link Kasa, Bluetooth, infravermelho, câmeras, webcams e gestos |
| [docs/seguranca.md](docs/seguranca.md) | Níveis de risco, modos e registro de ações |
| [docs/plugins.md](docs/plugins.md) | Criar novas habilidades |
| [docs/configuracao.md](docs/configuracao.md) | Todas as opções do `config.toml` |
| [docs/problemas.md](docs/problemas.md) | Erros comuns e soluções |
| [docs/paridade-grok.md](docs/paridade-grok.md) | Auditoria de capacidades do Grok, o que já existe e lacunas reais |
| [docs/paridade-muse-gadget-sdk.md](docs/paridade-muse-gadget-sdk.md) | Paridade funcional com o agente Linux e os SDKs de dispositivos Muse |
| [docs/pdf.md](docs/pdf.md) | Ferramentas PDF, dependências opcionais e limites de segurança |
| [docs/o-que-mudou.md](docs/o-que-mudou.md) | Pesquisa sobre o OpenJarvis e o que o Optimus faz diferente |

## Estrutura

```
optimus/
├── agent.py           agente: roteador rápido, escolha de modelo, ciclo de ferramentas
├── hardware.py        detecção de CPU/RAM/placa e perfis
├── engine/            Ollama, API OpenAI, rede de destinos, modo demonstração
├── tools/             internet, arquivos, sistema, desktop, casa, memória (+ plugins)
├── voice/             reconhecimento (Whisper), vozes (Kokoro, Edge, sistema), conversa
├── safety.py          níveis de risco, confirmação e auditoria
├── banco.py           SQLite: conversas, projetos, memória, conhecimento, lembretes, personas
├── web/               servidor local e interface (HTML/CSS/JS sem dependências)
└── cli.py             comandos do terminal
scripts/               instaladores (Windows, Linux, Android)
tests/                 testes automáticos (python -m pytest)
```

## Contribua

O Optimus tem o código aberto sob a [PolyForm Noncommercial License 1.0.0](LICENSE): **livre para uso
não comercial** (pessoal, estudo, pesquisa, hobby). **Uso comercial exige uma licença comercial com o
proprietário, Edton Braz** — veja [LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md). Correções, novas
ferramentas, vozes e documentação são bem-vindas: abra uma issue ou envie um pull request. Antes, rode
`python -m pytest`. Créditos e inspirações em [NOTICE](NOTICE).
