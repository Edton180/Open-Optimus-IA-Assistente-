"""Configuração do Optimus.

Fica em um arquivo TOML:
- Linux: ~/.config/optimus/config.toml (ou $XDG_CONFIG_HOME/optimus)
- Windows: %APPDATA%\\Optimus\\config.toml

A variável OPTIMUS_HOME troca a pasta inteira (útil para testes e instalações portáteis).
"""

from __future__ import annotations

import copy
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib


def pasta_base() -> Path:
    """Pasta onde ficam configuração, memória e registros."""
    if os.environ.get("OPTIMUS_HOME"):
        return Path(os.environ["OPTIMUS_HOME"]).expanduser()
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "Optimus"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    return (Path(xdg) if xdg else Path.home() / ".config") / "optimus"


PERSONALIDADE_PADRAO = (
    "Você é o Optimus, um assistente de IA pessoal que roda no computador do usuário. "
    "Fale em português do Brasil, de forma educada, direta e com um toque de bom humor. "
    "Você tem ferramentas para pesquisar na internet, ler páginas, mexer em arquivos, abrir "
    "programas, executar comandos e ver o estado do sistema. Use as ferramentas sempre que "
    "elas ajudarem a dar uma resposta correta ou a cumprir o pedido, sem pedir licença para "
    "consultas simples. Quando terminar uma tarefa, diga em poucas palavras o que fez. "
    "Respostas faladas devem ser curtas."
)

PADRAO: dict[str, Any] = {
    "geral": {
        "nome": "Optimus",
        "usuario": "",
        "idioma": "pt-BR",
        # Cidade do clima no entalho, nos widgets e no bom dia (ex.: "São Paulo").
        "cidade": "",
        # Texto de sistema. Pode ser trocado livremente pelo usuário.
        "personalidade": PERSONALIDADE_PADRAO,
    },
    "motor": {
        # ollama | openai (qualquer servidor compatível: llama.cpp, LM Studio, vLLM, nuvem) | demo
        "backend": "ollama",
        "url": "http://127.0.0.1:11434",
        "chave_api": "",
        # Vazio = escolhido pelo perfil de hardware
        "modelo": "",
        "modelo_rapido": "",
        # Modelo para o modo programador e os sub-agentes Dev/DevOps (vazio = o principal)
        "modelo_codigo": "",
        "contexto": 0,
        "threads": 0,
        "temperatura": 0.6,
        "manter_carregado": "30m",
        # Tamanho máximo da resposta, em tokens (0 = padrão do modelo). Limita o tempo e o
        # consumo de CPU: o modelo para de escrever ao chegar no limite.
        "max_resposta": 0,
        # Limite menor para respostas faladas (voz), que devem ser curtas e rápidas.
        "max_resposta_voz": 320,
        # Em PCs fracos (recursos.uso = economico) a resposta por texto é limitada a isto.
        "max_resposta_economico": 768,
        # Raciocínio interno (qwen3, deepseek-r1...). Desligado: em CPU deixa tudo muito lento.
        "pensar": False,
        # Segundos SEM receber nada do modelo até desistir (evita a tela travada). O relógio
        # zera a cada pedaço: um modelo lento mas escrevendo não é cortado.
        "tempo_sem_resposta": 120,
        "hardware_assinatura": "",
    },
    "agente": {
        "max_passos": 8,
        # Tempo máximo de um pedido, em segundos
        "tempo_maximo": 600,
        # auto = só as ferramentas da intenção do pedido (rápido) | todas
        "ferramentas": "auto",
        # seguro | equilibrado | autonomo
        "modo": "equilibrado",
        "pasta_trabalho": "",
    },
    "voz": {
        "palavra_ativacao": "optimus",
        # Como o reconhecedor ouve o SEU chamado (optimus ensinar-chamado grava 4 vezes).
        "palavra_variantes": [],
        # auto | faster-whisper | nenhum
        "stt": "auto",
        "modelo_stt": "",
        # auto | piper | sistema | edge | nenhum
        "tts": "auto",
        # Prime, Valkyrie, Nexus, Cyber, Stealth, Elite, Aurora, Lyra, Titan (optimus vozes)
        "voz": "valkyrie",
        # Voz Elite (ElevenLabs): chave da conta e id da voz (vazio = Daniel)
        "elevenlabs_chave": "",
        "elevenlabs_voz": "",
        # Modelo da ElevenLabs (vazio = eleven_v4 na Edton Braz e eleven_multilingual_v2 nas
        # outras; se a conta não tiver o modelo, o Optimus tenta o multilíngue v2 sozinho).
        "elevenlabs_modelo": "",
        # A Edton Braz é própria do Optimus e roda offline. true = usar a voz "Matheus" da
        # ElevenLabs no lugar dela (precisa de elevenlabs_chave).
        "edton_elevenlabs": False,
        "velocidade": 1.0,
        "falar_respostas": True,
        # Modo "só executar": faz o que foi pedido e fica quieto (não fala as respostas).
        "so_executar": False,
        # Voz ID: só responde à voz cadastrada do dono (optimus voz-id cadastrar). A TV ou
        # outra pessoa dizendo "Optimus" é ignorada. Limiar: 0.4 (tolerante) a 0.7 (rígido).
        "so_minha_voz": False,
        "voz_id_limiar": 0.5,
    },
    "internet": {
        "buscador": "duckduckgo",
        "max_resultados": 5,
    },
    "estudio": {
        # Pasta dos áudios, legendas e vídeos dublados. Vazio = <pasta do Optimus>/estudio/saidas
        "pasta_saidas": "",
        # Modelo de transcrição: vazio = automático (large-v3-turbo com placa de vídeo, small
        # sem). Opções: tiny, base, small, medium, large-v3, large-v3-turbo.
        "modelo_transcricao": "",
        # Desempenho: auto | rapido | equilibrado | qualidade (auto olha a placa e a memória)
        "desempenho": "auto",
        # Motor da clonagem: auto | chatterbox | omnivoice | remoto
        "motor_clone": "auto",
        # Motor da transcrição: vazio = automático | faster-whisper | sherpa-onnx | remoto
        "motor_transcricao": "",
        # Servidor de voz remoto compatível com a OpenAI (outra máquina com placa de vídeo)
        "servidor_voz_url": "",
        "servidor_voz_chave": "",
        "servidor_voz_modelo": "tts-1",
        "servidor_voz_transcricao": "whisper-1",
        "servidor_voz_voz": "alloy",
    },
    "web": {
        "host": "127.0.0.1",
        "porta": 8765,
        # Senha para acessar a interface de outro aparelho (celular). Vazio = só neste PC.
        "senha": "",
        # Acesso pelo celular ligado pela interface (abre uma 2ª porta na rede, com a senha).
        "celular": False,
        "porta_celular": 0,  # 0 = porta da interface + 1 (8766)
        # Token para o Home Assistant/Alexa mandarem comandos (POST /api/comando). Vazio = off.
        "token_comando": "",
        # Chave do link da agenda (calendário do iPhone/Google). Criada sozinha; apague p/ trocar.
        "token_agenda": "",
        # Certificado do endereço https (microfone no celular): renova sozinho antes de vencer
        # e quando o IP do PC muda, sem precisar reiniciar o Optimus.
        "certificado_auto": True,
        "certificado_renovar_dias": 30,  # renova quando faltar isso (ou menos) para vencer
        "certificado_verificar_horas": 12,  # de quanto em quanto tempo confere
    },
    "escuta": {
        # Escuta contínua do serviço (optimus servico): microfone sempre ligado esperando a
        # palavra de ativação ou duas palmas. Tudo é processado no PC.
        "ligada": True,
        "palmas": True,
        # Sensibilidade do microfone: 0.5 (pouca) a 2.0 (muita)
        "sensibilidade": 1.0,
        # Microfone: número ou nome (vazio = o padrão do sistema; lista em optimus voz-diagnostico)
        "microfone": "",
        # Segundos de conversa sem repetir "Optimus"
        "janela_conversa": 25,
        # Guardar o que for falado perto do microfone (mesmo sem chamar) na memória local
        "memoria_ambiente": False,
    },
    "recursos": {
        # Quanto do PC o Optimus pode usar: economico | equilibrado | maximo
        "uso": "equilibrado",
        # Abaixo desta RAM livre (GB) o Optimus troca para o modelo rápido para não travar o PC
        "ram_minima_gb": 1.5,
        "prioridade_baixa": True,
    },
    "ferramentas": {
        # Liga e desliga grupos de ferramentas
        "internet": True,
        "arquivos": True,
        "comandos": True,
        "programas": True,
        "teclado_mouse": False,
        "lembretes": True,
        "memoria": True,
        "casa": True,
        "controle": True,
        "estudio": True,
        "plugins": True,
    },
    "casa": {
        # Home Assistant: http://IP:8123 e um token de longa duração (Perfil > Segurança)
        "url": "",
        "token": "",
        "alexa": "",  # ex.: media_player.echo_sala (Alexa Media Player no Home Assistant)
        # Webcams ligadas por cabo (USB) e a do notebook aparecem como câmeras (usb:0...)
        "webcams": True,
    },
    "imagem": {
        # Stable Diffusion local (AUTOMATIC1111/Forge com --api). Sem ele, usa o online.
        "url": "http://127.0.0.1:7860",
        "online": True,
    },
    "telegram": {
        # Conversar pelo celular (optimus telegram). Token do @BotFather, de preferência no
        # cofre: optimus chaves definir telegram.token
        "token": "",
        # Ids do Telegram que podem falar com o Optimus (o bot diz o seu id na 1ª mensagem).
        "permitidos": [],
        # Quando você manda áudio, a resposta também volta em áudio.
        "responder_com_voz": True,
    },
    "provedores": {
        # Modo "IA grátis automática" (motor.backend = "gratis"): usa estes provedores na
        # ordem; se um bater no limite gratuito ou cair, passa para o próximo sozinho. No
        # fim, tenta a IA local (Ollama), se estiver ligada. Só entram os que têm chave.
        # nvidia = build.nvidia.com: chave grátis (nvapi-...) com os modelos Nemotron.
        "gratis": ["groq", "gemini", "nvidia", "cerebras", "openrouter"],
        # Chaves (de preferência guardadas no cofre: optimus chaves definir provedores.groq_chave)
        "groq_chave": "",
        "gemini_chave": "",
        "nvidia_chave": "",
        "cerebras_chave": "",
        "openrouter_chave": "",
        # Modelo de cada provedor: <nome>_modelo = "..." (vazio = o padrão do provedor)
        "groq_modelo": "",
        "gemini_modelo": "",
        "nvidia_modelo": "",
        "cerebras_modelo": "",
        "openrouter_modelo": "",
    },
    "atualizacao": {
        # Autoatualização pelo GitHub (veja docs/atualizacao.md).
        # Pasta do repositório (vazio = a pasta onde o Optimus está instalado, se for um
        # clone do Git).
        "repo": "",
        # Verificar atualizações automaticamente ao iniciar.
        "ao_iniciar": False,
        # Repositório no GitHub de onde vêm as releases (instalação sem Git).
        "github": "Edton180/Open-Optimus-IA-Assistente-",
        # Canal: "estavel" ou "beta" (recebe pré-lançamentos).
        "canal": "estavel",
        # Instalar sozinho versões menores e de correção (versão maior sempre pergunta).
        "automatico": False,
        # Esperar este tempo depois de publicada antes de instalar sozinho.
        "espera_horas": 48,
        # Horário em que pode instalar sozinho, ex.: "02:00-05:00" (vazio = qualquer hora).
        "janela": "",
    },
    # Outros computadores e outras IAs (veja docs/rede.md)
    # Permissões por tipo de ação: padrao (segue o modo do agente) | perguntar (sempre
    # pede "sim") | automatico (faz sozinho o que dá para desfazer; crítico sempre pergunta)
    # | bloquear (o Optimus não faz).
    "permissoes": {g: "padrao" for g in (
        "arquivos", "comandos", "programas", "sistema", "controle", "teclado_mouse", "casa",
        "internet", "produtividade", "lembretes", "memoria", "estudio", "pdf")},
    # Aviso automático quando o PC está no limite (porcentagem de uso).
    "alertas": {"ativo": True, "cpu": 90, "ram": 90, "disco": 95, "intervalo_min": 30},
    # Calendários externos (Google Agenda: "Endereço secreto no formato iCal").
    "agenda": {"calendarios_ics": []},
    # Spotify (optimus spotify login <client_id>). O token fica só no PC.
    "spotify": {"client_id": "", "refresh_token": ""},
    # Todoist: token em todoist.com > Configurações > Integrações > Desenvolvedor.
    "todoist": {"token": ""},
    # Notificações de outros apps no painel (só leitura, nada sai do PC). Desligado por padrão.
    "notificacoes": {"ativo": False, "apps": ["whatsapp", "telegram"]},
    # Visual do personagem (tela Guarda-roupa): cor do pelo, olhos (redondos | grandes |
    # pontinhos), visual pronto (casual, executivo, gamer, chef, astronauta, mago, praia...) e
    # peças soltas: roupa, chapeu, rosto e pescoco. "acessorio" é o campo antigo.
    "aparencia": {"cor": "#e8a96b", "olhos": "redondos", "acessorio": "nenhum", "visual": "",
                  "roupa": "", "chapeu": "", "rosto": "", "pescoco": "", "personagem": "",
                  "especie": "", "genero": "", "cabelo": "", "cor_cabelo": "", "barba": "",
                  "mascara": "", "calca": "", "calcado": "", "luvas": "", "mao": "", "cor_extra": ""},
    # Bom dia completo: música para começar a tocar no Spotify (vazio = sem música).
    "despertar": {"musica": ""},
    "presenca": {
        # Em jogos e vídeos em tela cheia, o Optimus guarda os avisos falados para depois.
        "silencio_tela_cheia": True,
    },
    "destinos": [],
    # Servidores MCP: outros apps e serviços viram ferramentas (veja docs/plugins.md)
    "mcp": [],
    # Outros PCs da casa para ligar (Wake-on-LAN) e comandar por SSH (veja docs/controle.md)
    "computadores": [],
    # Câmeras IP sem Home Assistant: [[cameras]] nome = "Portão" url = "rtsp://..."
    "cameras": [],
}


def _mesclar(base: dict, extra: dict) -> dict:
    saida = copy.deepcopy(base)
    for chave, valor in extra.items():
        if isinstance(valor, dict) and isinstance(saida.get(chave), dict):
            saida[chave] = _mesclar(saida[chave], valor)
        else:
            saida[chave] = valor
    return saida


def _valor_toml(valor: Any) -> str:
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (int, float)):
        return repr(valor)
    if isinstance(valor, list):
        return "[" + ", ".join(_valor_toml(v) for v in valor) + "]"
    texto = str(valor).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{texto}"'


def para_toml(dados: dict[str, dict[str, Any]]) -> str:
    linhas: list[str] = ["# Configuração do Optimus. Edite à vontade.", ""]
    for secao, valores in dados.items():
        if isinstance(valores, list):
            for item in valores:
                linhas.append(f"[[{secao}]]")
                for chave, valor in item.items():
                    linhas.append(f"{chave} = {_valor_toml(valor)}")
                linhas.append("")
            continue
        linhas.append(f"[{secao}]")
        for chave, valor in valores.items():
            linhas.append(f"{chave} = {_valor_toml(valor)}")
        linhas.append("")
    return "\n".join(linhas)


@dataclass
class Config:
    dados: dict[str, Any] = field(default_factory=lambda: copy.deepcopy(PADRAO))
    caminho: Path | None = None

    def __getitem__(self, secao: str) -> dict[str, Any]:
        return self.dados[secao]

    def get(self, secao: str, chave: str, padrao: Any = None) -> Any:
        valor = self.dados.get(secao, {}).get(chave, padrao)
        if isinstance(valor, str) and valor.startswith("cofre:"):
            from optimus import chaves

            return chaves.resolver(valor)
        return valor

    def definir(self, secao: str, chave: str, valor: Any) -> None:
        self.dados.setdefault(secao, {})[chave] = valor

    def salvar(self, caminho: Path | None = None) -> Path:
        destino = caminho or self.caminho or (pasta_base() / "config.toml")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(para_toml(self.dados), encoding="utf-8")
        self.caminho = destino
        return destino


def converter_valor(texto: str) -> Any:
    """Converte texto digitado no terminal para o tipo certo."""
    baixo = texto.strip().lower()
    if baixo in ("true", "sim", "verdadeiro"):
        return True
    if baixo in ("false", "nao", "não", "falso"):
        return False
    try:
        return int(texto)
    except ValueError:
        pass
    try:
        return float(texto)
    except ValueError:
        return texto


def carregar(caminho: Path | None = None) -> Config:
    destino = caminho or (pasta_base() / "config.toml")
    dados = copy.deepcopy(PADRAO)
    if destino.exists():
        with open(destino, "rb") as arquivo:
            dados = _mesclar(dados, tomllib.load(arquivo))
    return Config(dados=dados, caminho=destino)
