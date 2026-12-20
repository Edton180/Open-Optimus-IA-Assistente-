"""Linha de comando do Optimus.

    optimus                    conversa no terminal
    optimus gui                abre a interface visual no navegador
    optimus voz                conversa por voz (palavra de ativação "Optimus")
    optimus tarefa "objetivo"  modo autônomo: planeja e executa até concluir
    optimus hardware           mostra o perfil escolhido para este PC
    optimus instalar-modelo    baixa o modelo ideal para este PC (Ollama)
    optimus vozes              lista as vozes; --baixar instala as vozes offline
    optimus doutor             verifica se está tudo funcionando
    optimus config             mostra ou altera configurações (ex.: optimus config agente.modo seguro)
    optimus aprender FONTE     estuda um site, arquivo ou texto
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys

from optimus import __version__
from optimus import config as cfg

AVISO_LEGAL = ("O Optimus executa ações reais no seu computador. O uso é de inteira "
               "responsabilidade de quem o instala e opera. Veja o README.")


def _cores() -> bool:
    return sys.stdout.isatty()


def _c(texto: str, codigo: str) -> str:
    return f"\033[{codigo}m{texto}\033[0m" if _cores() else texto


def _confirmar_terminal(chamada, avaliacao) -> bool:
    from optimus.safety import interpretar_confirmacao

    cor = "91" if avaliacao.nivel >= 2 else "93"
    print(_c(f"\n⚠  O Optimus quer {avaliacao.motivo}", cor))
    print(_c(f"   {chamada.nome}({json.dumps(chamada.argumentos, ensure_ascii=False)})", "90"))
    dica = 'digite "confirmo"' if avaliacao.nivel >= 2 else 'digite "sim"'
    try:
        resposta = input(_c(f"   Autoriza? ({dica} para aprovar, qualquer outra coisa nega): ",
                            cor))
    except EOFError:
        return False
    return interpretar_confirmacao(resposta, avaliacao.nivel)


def _mostrar_evento(evento: dict) -> None:
    tipo = evento["tipo"]
    if tipo == "ferramenta":
        argumentos = json.dumps(evento["argumentos"], ensure_ascii=False)
        print(_c(f"  🔧 {evento['nome']} {argumentos[:100]} [{evento['nivel']}]", "90"))
    elif tipo == "aviso":
        print(_c(f"  ⚠ {evento['texto']}", "93"))


def _criar(args=None):
    from optimus.app import Optimus

    optimus = Optimus()
    if args is not None and getattr(args, "demo", False):
        from optimus.engine.demo import MotorDemo

        optimus.motor = MotorDemo()
    return optimus


def cmd_chat(args) -> int:
    optimus = _criar(args)
    agente = optimus.criar_agente(confirmar=_confirmar_terminal, ao_evento=_mostrar_evento)
    nome = optimus.config.get("geral", "nome")
    if not optimus.motor.disponivel():
        print(_c("O motor de IA não respondeu. Rode `optimus doutor` ou `optimus "
                 "instalar-modelo`. Usando o modo demonstração por enquanto.", "93"))
        from optimus.engine.demo import MotorDemo

        agente.motor = MotorDemo()
    print(_c(f"{nome} {__version__}", "96;1") + _c(f"  ·  modelo {optimus.modelo_atual()}  ·  "
                                                    f"perfil {optimus.perfil.nome}  ·  modo "
                                                    f"{agente.modo}", "90"))
    print(_c("Escreva e aperte Enter. /sair para sair, /nova para limpar a conversa.", "90"))
    optimus.iniciar_lembretes(lambda l: print(_c(
        f"\n⏰ {l['texto'] if l.get('tipo') in ('timer', 'tarefa', 'alerta_pc') else 'Lembrete: ' + l['texto']}",
        "95")))
    optimus.iniciar_copiados()
    historico: list[dict] = []
    while True:
        try:
            texto = input(_c("\nvocê › ", "94;1")).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not texto:
            continue
        if texto in ("/sair", "/exit", "sair"):
            return 0
        if texto == "/nova":
            historico = []
            print(_c("Conversa nova.", "90"))
            continue
        resposta = agente.responder(texto, historico)
        historico += [{"role": "user", "content": texto},
                      {"role": "assistant", "content": resposta}]
        print(_c(f"{nome.lower()} › ", "96;1") + resposta)


def cmd_tarefa(args) -> int:
    optimus = _criar(args)
    optimus.config.definir("agente", "modo", "autonomo")
    agente = optimus.criar_agente(confirmar=_confirmar_terminal, ao_evento=_mostrar_evento)
    print(_c(f"Modo autônomo: {args.objetivo}", "95;1"))
    print(agente.responder(args.objetivo))
    return 0


def _vigiar_servidor(args) -> int:
    """Roda a interface num processo filho e o sobe de novo se ele cair.

    Num PC com pouca memória o Linux pode matar o processo (OOM), e uma biblioteca nativa
    (Whisper, ONNX) pode derrubá-lo sem traceback. Sem vigia, o painel ficava em
    "Failed to fetch" até alguém abrir o terminal. Vale para pip, Git, instalador e atalho.
    """
    import os
    import subprocess
    import time

    from optimus.config import pasta_base

    registro = pasta_base() / "logs" / "servidor.log"
    registro.parent.mkdir(parents=True, exist_ok=True)
    argumentos = list(sys.argv[1:])
    quedas: list[float] = []
    primeira = True
    while True:
        cmd = [sys.executable, "-m", "optimus", *argumentos]
        if not primeira and "--sem-navegador" not in cmd:
            cmd.append("--sem-navegador")  # o navegador já está aberto
        filho = subprocess.Popen(cmd, env={**os.environ, "OPTIMUS_VIGIADO": "1"})
        try:
            codigo = filho.wait()
        except KeyboardInterrupt:
            try:
                codigo = filho.wait(timeout=10)
            except subprocess.TimeoutExpired:
                filho.kill()
            return 0
        if codigo == 0:
            return 0
        if codigo == 75:  # atualização pedida pelo painel: sobe a versão nova já
            primeira = False
            continue
        agora = time.time()
        quedas = [t for t in quedas if agora - t < 120] + [agora]
        try:
            import psutil

            livre = psutil.virtual_memory().available / 2**30
        except Exception:  # noqa: BLE001
            livre = -1.0
        if codigo in (-9, 137):
            motivo = ("o sistema encerrou o Optimus por falta de memória" if 0 <= livre < 1.0
                      else "o processo foi encerrado à força (SIGKILL)")
        else:
            motivo = f"código {codigo}"
        linha = (f"{time.strftime('%Y-%m-%d %H:%M:%S')} servidor caiu ({motivo}); "
                 f"RAM livre {livre:.1f} GB; reiniciando\n")
        with open(registro, "a", encoding="utf-8") as saida:
            saida.write(linha)
        print(_c("O servidor do Optimus caiu (" + motivo + "). Subindo de novo…", "93"))
        if len(quedas) > 5:
            print(_c(f"Caiu {len(quedas)} vezes em 2 minutos. Parei de tentar. Veja {registro}",
                     "91"))
            return 1
        primeira = False
        time.sleep(min(2 * len(quedas), 10))


def cmd_gui(args) -> int:
    import os

    if not os.environ.get("OPTIMUS_VIGIADO") and not os.environ.get("INVOCATION_ID"):
        # Sob o systemd (INVOCATION_ID) quem vigia é o próprio serviço (Restart=on-failure).
        return _vigiar_servidor(args)
    import faulthandler

    from optimus.config import pasta_base

    try:  # queda dentro de biblioteca nativa deixa o rastro aqui
        pasta = pasta_base() / "logs"
        pasta.mkdir(parents=True, exist_ok=True)
        faulthandler.enable(open(pasta / "falhas.log", "a"))  # noqa: SIM115
    except OSError:
        pass
    from optimus.web.server import iniciar

    config = cfg.carregar()
    if args.rede and args.tunel:
        raise SystemExit("Use --rede ou --tunel, não os dois ao mesmo tempo.")
    host = "0.0.0.0" if args.rede else ("127.0.0.1" if args.tunel else
                                          config.get("web", "host", "127.0.0.1"))
    optimus = _criar(args)
    iniciar(host=host, porta=args.porta or config.get("web", "porta", 8765),
            abrir_navegador=not args.sem_navegador, optimus=optimus, tunel=args.tunel)
    return 0


def cmd_voz(args) -> int:
    from optimus.voice.conversa import conversar_por_voz, conversar_segurando

    optimus = _criar(args)
    agente = optimus.criar_agente(ao_evento=_mostrar_evento)
    try:
        if getattr(args, "segurar", ""):
            conversar_segurando(agente, optimus.config, args.segurar)
        else:
            conversar_por_voz(agente, optimus.config)
    except KeyboardInterrupt:
        print("\nAté logo!")
    except (ImportError, OSError) as erro:
        print(_c(f"Voz indisponível: {erro}\nInstale com: pip install "
                 "\"optimus-assistente[voz]\"", "91"))
        return 1
    return 0


def cmd_ensinar_chamado(args) -> int:
    """Grava o chamado 4 vezes, guarda como o reconhecedor ouve a sua voz e testa."""
    from optimus.voice.stt import (Ouvinte, contem_palavra_ativacao, gravar_ate_silencio,
                                   variantes_do_chamado)

    config = cfg.carregar()
    palavra = config.get("voz", "palavra_ativacao") or "optimus"
    try:
        ouvinte = Ouvinte(config.get("voz", "modelo_stt") or "small")
        ouvidas = []
        for n in range(1, args.vezes + 1):
            input(f"[{n}/{args.vezes}] Aperte Enter e diga só \"{palavra}\"...")
            audio = gravar_ate_silencio()
            ouvido = ouvinte.transcrever(audio) if audio is not None else ""
            print(f"   ouvi: {ouvido or '(nada)'}")
            ouvidas.append(ouvido)
        novas = variantes_do_chamado(ouvidas, palavra)
        atuais = list(config.get("voz", "palavra_variantes", []) or [])
        config.definir("voz", "palavra_variantes", atuais + [v for v in novas if v not in atuais])
        config.salvar()
        print(_c(f"Aprendi {len(novas)} forma(s) nova(s): {', '.join(novas) or 'nenhuma'}", "92"))
        input("Teste: aperte Enter e chame de novo...")
        audio = gravar_ate_silencio()
        ouvido = ouvinte.transcrever(audio) if audio is not None else ""
        achou, _ = contem_palavra_ativacao(ouvido, palavra,
                                           config.get("voz", "palavra_variantes", []))
        print(_c("Reconheci o chamado!", "92") if achou else
              _c(f"Não reconheci (ouvi: {ouvido or 'nada'}). Rode de novo em silêncio.", "93"))
        return 0 if achou else 1
    except (ImportError, OSError) as erro:
        print(_c(f"Voz indisponível: {erro}", "91"))
        return 1


def cmd_spotify(args) -> int:
    from optimus.tools import musica

    config = cfg.carregar()
    if args.acao == "sair":
        config.definir("spotify", "refresh_token", "")
        config.salvar()
        print("Spotify desconectado.")
        return 0
    client_id = args.client_id or config.get("spotify", "client_id", "")
    if not client_id:
        print("Crie um app em https://developer.spotify.com/dashboard com o endereço de retorno "
              f"{musica.RETORNO} e rode: optimus spotify login <client_id>")
        return 1
    print("Abrindo o navegador para você autorizar o Optimus no Spotify...")
    try:
        musica.login(config, client_id, abrir=lambda u: (print(u), __import__(
            "webbrowser").open(u)))
    except Exception as erro:  # noqa: BLE001
        print(_c(f"Não deu certo: {erro}", "91"))
        return 1
    print(_c("Spotify conectado!", "92"))
    return 0


def cmd_startup(args) -> int:
    from optimus import startup

    acoes = {"install": lambda: startup.instalar(abrir_navegador=not args.sem_navegador),
             "remove": startup.remover, "status": startup.status,
             "restart": startup.reiniciar, "logs": startup.logs}
    print(acoes[args.acao]())
    return 0


def cmd_hardware(args) -> int:
    from optimus import hardware

    hw = hardware.detectar()
    perfil = hardware.escolher_perfil(hw)
    if args.json:
        print(json.dumps({"hardware": hw.para_dict(), "perfil": perfil.para_dict()},
                         ensure_ascii=False, indent=2))
    else:
        print(hardware.resumo(hw, perfil))
    return 0


def cmd_instalar_modelo(args) -> int:
    from optimus import hardware
    from optimus.engine import criar_motor

    config = cfg.carregar()
    motor = criar_motor(config)
    if not motor.disponivel():
        print(_c("O Ollama não está rodando. Instale em https://ollama.com e abra-o, ou rode o "
                 "instalador do Optimus.", "91"))
        return 1
    perfil = hardware.escolher_perfil(hardware.detectar())
    candidatos = [args.modelo] if args.modelo else [perfil.modelo, *perfil.alternativas]
    if not args.modelo and perfil.modelo_rapido not in candidatos:
        rapido = perfil.modelo_rapido
    else:
        rapido = ""
    for modelo in candidatos:
        print(f"Baixando {modelo} (perfil {perfil.nome})…")
        ultimo = [-1]

        def progresso(dados, ultimo=ultimo):
            if dados.get("total"):
                pct = int(100 * dados.get("completed", 0) / dados["total"])
                if pct != ultimo[0] and pct % 5 == 0:
                    ultimo[0] = pct
                    print(f"  {pct}%", end="\r", flush=True)

        if motor.baixar(modelo, progresso):
            print(_c(f"\n✓ {modelo} instalado.", "92"))
            config.definir("motor", "modelo", modelo)
            if rapido and motor.baixar(rapido, None):
                config.definir("motor", "modelo_rapido", rapido)
                print(_c(f"✓ Modelo rápido {rapido} instalado.", "92"))
            config.salvar()
            return 0
        print(_c(f"\nNão consegui baixar {modelo}, tentando a próxima opção…", "93"))
    return 1


def cmd_biblioteca(args) -> int:
    """Indexa uma pasta de documentos no conhecimento local (offline)."""
    from optimus import biblioteca

    optimus = _criar()
    if args.esquecer:
        n = biblioteca.esquecer_pasta(optimus.banco, args.pasta)
        print(f"Esqueci {n} documento(s) de {args.pasta}.")
        return 0
    resumo = biblioteca.indexar_pasta(optimus.banco, args.pasta, recursivo=not args.sem_subpastas)
    print(f"Indexei {resumo['indexados']} de {resumo['total']} documento(s) em {resumo['pasta']} "
          f"({resumo['trechos']} trechos). {resumo['removidos']} removido(s), "
          f"{resumo['ignorados']} ignorado(s).")
    return 0


def cmd_modelos(args) -> int:
    """Mostra, por família, o melhor modelo que cabe neste PC e se já está instalado."""
    from optimus import hardware, modelos

    from optimus.engine.ollama import MotorOllama

    config = cfg.carregar()
    url = config.get("motor", "url", "http://127.0.0.1:11434")
    if args.atualizar:
        r = modelos.atualizar_catalogo(config.get("atualizacao", "github", ""))
        print(r.get("mensagem") or r.get("erro"))
        return 0 if r.get("ok") else 1
    hw = hardware.detectar()
    if args.cabe:
        r = modelos.cabe_neste_pc(args.cabe, hw, MotorOllama(url).info(args.cabe))
        if args.json:
            print(json.dumps(r, ensure_ascii=False, indent=2))
        elif not r.get("memoria_gb"):
            print(f"{args.cabe}: {r.get('aviso')}")
        else:
            veredito = "cabe" if r["cabe"] else "NÃO cabe (vai ficar lento ou não abre)"
            print(f"{args.cabe}: precisa de ~{r['memoria_gb']} GB; este PC tem "
                  f"{r['memoria_util_gb']} GB úteis → {veredito}.")
        return 0
    if args.avaliar:
        r = modelos.avaliar(MotorOllama(url), args.avaliar)
        print(json.dumps(r, ensure_ascii=False, indent=2) if args.json or not r.get("ok") else
              f"{args.avaliar}: nota {r['nota']}/10 em {r['segundos']} s "
              f"({r['tokens_por_segundo']} tokens/s). Resposta: {r['resposta']}")
        return 0 if r.get("ok") else 1
    perfil = hardware.escolher_perfil(hw)
    memoria, usou_ram = hardware.memoria_util_gb(hw)
    try:

        instalados = MotorOllama(url).modelos()
    except Exception:
        instalados = []
    por_familia = modelos.melhores_por_familia(hw)
    if args.json:
        for item in por_familia:
            if item.get("recomendado"):
                item["recomendado"]["instalado"] = item["recomendado"]["nome"] in instalados
        print(json.dumps({"recomendado": perfil.modelo, "memoria_util_gb": round(memoria, 1),
                          "por_familia": por_familia}, ensure_ascii=False, indent=2))
        return 0
    fonte = "RAM (sem placa)" if usou_ram else "placa de vídeo"
    print(f"Memória útil: {memoria:.1f} GB ({fonte}). Recomendado: {perfil.modelo}\n")
    for item in por_familia:
        rec = item.get("recomendado")
        if not rec:
            continue
        marca = "✓ instalado" if rec["nome"] in instalados else "baixar: optimus instalar-modelo "
        marca += "" if rec["nome"] in instalados else rec["nome"]
        print(f"  {item['familia']:20} {rec['nome']:20} {marca}")
    novos = modelos.novidades()
    if novos:
        print("\nNovidades (lançamentos recentes, ainda em conferência):")
        for m in novos:
            print(f"  {m['nome']:22} ~{m['memoria_gb']:>6} GB  {m['laboratorio']:14} "
                  f"{m['licenca']}")
    print("\nOutro modelo qualquer: optimus modelos --cabe NOME  |  testar: --avaliar NOME")
    return 0


def cmd_vozes(args) -> int:
    from optimus.voice import tts

    if args.baixar:
        print("Baixando vozes offline (Kokoro, ~120 MB)…")

        def progresso(nome, baixado, total):
            if total:
                print(f"  {nome}: {100 * baixado // total}%", end="\r", flush=True)

        ok = tts.baixar_kokoro(progresso)
        print(_c("\n✓ Vozes offline instaladas." if ok else "\nFalha ao baixar.",
                 "92" if ok else "91"))
        return 0 if ok else 1
    config = cfg.carregar()
    chave = config.get("voz", "elevenlabs_chave", "")
    atual = tts.escolher_voz(config.get("voz", "voz"), chave_elevenlabs=chave)
    print(f"Voz em uso: {atual.nome} ({atual.descricao})\n")
    for voz in tts.VOZES:
        pronta = tts.voz_disponivel(voz, True, chave)
        marca = "✓" if pronta else " "
        print(f" {marca} {voz.nome:20} {voz.genero:10} {voz.descricao}")
    print('\nTrocar: optimus config voz.voz nexus   ou diga "Optimus, mude para a voz Nexus"')
    if args.testar:
        tts.Falante(config.get("voz", "voz"), config=config).falar(
            "Olá! Eu sou o Optimus. Tudo pronto.")
    return 0


def cmd_voz_diagnostico(args) -> int:
    """Microfones, alto-falante e motores de voz: o que está pronto e como resolver o resto."""
    from optimus.voice import tts

    ok, aviso = _c("✓", "92"), _c("!", "93")
    config = cfg.carregar()
    print("Microfones:")
    try:
        import sounddevice

        escolhido = str(config.get("escuta", "microfone", "") or "")
        entradas = [(i, d) for i, d in enumerate(sounddevice.query_devices())
                    if d.get("max_input_channels", 0) > 0]
        for indice, disp in entradas:
            marca = "→" if escolhido and escolhido in (str(indice), disp["name"]) else " "
            print(f"  {marca} [{indice}] {disp['name']}")
        if not entradas:
            print(f"  {aviso} nenhum microfone encontrado")
        print("  Para escolher: optimus config escuta.microfone NÚMERO_OU_NOME")
    except Exception as erro:  # noqa: BLE001 - sem PortAudio/sounddevice
        print(f"  {aviso} não consegui listar ({erro}). Instale: pip install sounddevice")
    for nome, pronto, dica in (
            ("Reconhecimento offline (faster-whisper)", _modulo_ok("faster_whisper"),
             "pip install faster-whisper"),
            ("Reprodução de áudio (miniaudio)", _modulo_ok("miniaudio"), "pip install miniaudio"),
            ("Vozes offline Kokoro", tts.kokoro_instalado(), "optimus vozes --baixar"),
            ("Vozes online Edge", tts.edge_instalado(), "pip install edge-tts"),
            ("Voz do sistema (pyttsx3)", _modulo_ok("pyttsx3"), "pip install pyttsx3")):
        print(f"{ok if pronto else aviso} {nome}{'' if pronto else ': ' + dica}")
    chave = config.get("voz", "elevenlabs_chave", "")
    atual = tts.escolher_voz(config.get("voz", "voz"), chave_elevenlabs=chave)
    print(f"Voz em uso: {atual.nome} ({atual.motor})")
    return 0


def _modulo_ok(nome: str) -> bool:
    try:
        __import__(nome)
        return True
    except Exception:  # noqa: BLE001
        return False


def cmd_doutor(args) -> int:
    from optimus import hardware
    from optimus.engine import criar_motor
    from optimus.voice import tts

    config = cfg.carregar()
    ok = _c("✓", "92")
    falha = _c("✗", "91")
    aviso = _c("!", "93")
    print(f"Optimus {__version__} · Python {sys.version.split()[0]} · {sys.platform}")
    print(f"Pasta: {cfg.pasta_base()}")
    hw = hardware.detectar()
    perfil = hardware.escolher_perfil(hw)
    print(f"{ok} Hardware: {hw.cpu}, {hw.ram_total_gb} GB RAM, "
          f"{hw.placa.nome if hw.placa else 'sem placa dedicada'} → perfil {perfil.nome}")
    motor = criar_motor(config)
    if motor.disponivel():
        modelos = motor.modelos()
        alvo = config.get("motor", "modelo") or perfil.modelo
        presente = any(m == alvo or m.split(":")[0] == alvo.split(":")[0] for m in modelos)
        print(f"{ok} Motor {config.get('motor', 'backend')} ligado ({len(modelos)} modelos)")
        print(f"{ok if presente else aviso} Modelo {alvo} "
              f"{'instalado' if presente else 'não instalado: rode optimus instalar-modelo'}")
    else:
        print(f"{falha} Motor {config.get('motor', 'backend')} não responde em "
              f"{config.get('motor', 'url')}")
    for nome, modulo in (("Reconhecimento de voz (faster-whisper)", "faster_whisper"),
                         ("Microfone (sounddevice)", "sounddevice"),
                         ("Reprodução de áudio (miniaudio)", "miniaudio"),
                         ("Pesquisa na internet (ddgs)", "ddgs"),
                         ("Teclado e mouse (pyautogui)", "pyautogui"),
                         ("Bluetooth (bleak)", "bleak")):
        try:
            __import__(modulo)
            print(f"{ok} {nome}")
        except Exception:  # noqa: BLE001
            print(f"{aviso} {nome}: indisponível neste PC (opcional)")
    print(f"{ok if tts.kokoro_instalado() else aviso} Vozes offline Kokoro"
          f"{'' if tts.kokoro_instalado() else ': rode optimus vozes --baixar'}")
    print(f"{ok if tts.edge_instalado() else aviso} Vozes neurais online (edge-tts)")
    print(f"{ok if shutil.which('ffmpeg') else aviso} ffmpeg (câmeras rtsp)")
    print(f"Modo do agente: {config.get('agente', 'modo')} · casa: "
          f"{'configurada' if config.get('casa', 'url') else 'não configurada'}")
    return 0


def cmd_config(args) -> int:
    config = cfg.carregar()
    if not args.chave:
        if not config.caminho.exists():
            config.salvar()
        print(f"# {config.caminho}")
        print(cfg.para_toml(config.dados))
        return 0
    if "." not in args.chave or args.valor is None:
        print("Use: optimus config secao.chave valor   (ex.: optimus config voz.voz masculina)")
        return 1
    secao, chave = args.chave.split(".", 1)
    config.definir(secao, chave, cfg.converter_valor(args.valor))
    print(f"{args.chave} = {config.get(secao, chave)!r}  →  {config.salvar()}")
    return 0


def cmd_telegram(args) -> int:
    from optimus import telegram

    optimus = _criar(args)
    try:
        telegram.rodar(optimus)
    except ValueError as erro:
        print(erro)
        return 1
    except KeyboardInterrupt:
        print("\nAté logo!")
    return 0


def cmd_voz_id(args) -> int:
    """Voz ID: cadastra a voz do dono para o Optimus ignorar a TV e outras pessoas."""
    from optimus.voice import voz_id

    config = cfg.carregar()
    acao = args.acao
    if acao in ("ligar", "desligar"):
        if acao == "ligar" and not voz_id.cadastrada():
            print("Cadastre a sua voz primeiro: optimus voz-id cadastrar")
            return 1
        config.definir("voz", "so_minha_voz", acao == "ligar")
        config.salvar()
        print("Voz ID ligada: só respondo à sua voz." if acao == "ligar"
              else "Voz ID desligada: respondo a qualquer voz.")
        return 0
    if acao == "apagar":
        print("Impressão de voz apagada." if voz_id.apagar() else "Nenhuma voz cadastrada.")
        config.definir("voz", "so_minha_voz", False)
        config.salvar()
        return 0
    if acao == "estado":
        print(f"Voz cadastrada: {'sim' if voz_id.cadastrada() else 'não'}  ·  "
              f"ligada: {'sim' if voz_id.ativa(config) else 'não'}  ·  "
              f"limiar: {voz_id.limiar(config)}")
        return 0
    from optimus.voice.stt import gravar_ate_silencio

    try:
        if acao == "cadastrar":
            frases = ["Optimus, que horas são agora?",
                      "Hoje eu quero organizar os meus arquivos e ouvir música.",
                      "Abra o navegador e pesquise as notícias de tecnologia."]
            audios = []
            for i, frase in enumerate(frases, 1):
                input(f"[{i}/3] Aperte Enter e leia em voz alta: \"{frase}\" ")
                audio = gravar_ate_silencio()
                if audio is None:
                    print("Não ouvi nada. Rode de novo perto do microfone.")
                    return 1
                audios.append(audio)
            resultado = voz_id.cadastrar(audios)
            config.definir("voz", "so_minha_voz", True)
            config.salvar()
            print(f"{resultado['mensagem']} (coerência {resultado['coerencia']})")
            return 0
        input("Aperte Enter e fale uma frase para testar: ")
        audio = gravar_ate_silencio()
        if audio is None:
            print("Não ouvi nada.")
            return 1
        dono, nota = voz_id.e_o_dono(audio, voz_id.limiar(config))
        print(f"{'É você' if dono else 'Não parece você'} (semelhança {nota}, "
              f"limiar {voz_id.limiar(config)}).")
        return 0
    except voz_id.ErroVozId as erro:
        print(erro)
        return 1


def cmd_aprender(args) -> int:
    optimus = _criar()
    from optimus.tools.memoria import aprender

    agente = optimus.criar_agente()
    print(aprender(agente.contexto, args.fonte, args.titulo or "")["mensagem"])
    return 0


def cmd_estudio(args) -> int:
    from optimus.estudio.cli import executar

    return executar(args, _criar)


def cmd_mcp_servidor(args) -> int:
    from optimus import mcp_servidor

    grupos = [g for g in (args.grupos or "estudio").split(",") if g.strip()]
    return mcp_servidor.principal(cfg.carregar(), grupos, not args.so_livres, args.pasta)


def cmd_ditado(args) -> int:
    from optimus.estudio import ditado, transcrever

    if not transcrever.motor_disponivel():
        print("O ditado precisa de transcrição: pip install faster-whisper (ou sherpa-onnx)")
        return 1
    config = cfg.carregar()
    if args.sem_janela:
        ditado.terminal(args.idioma, config)
    else:
        try:
            ditado.janela(args.idioma, config)
        except Exception as erro:  # noqa: BLE001 - sem tkinter ou sem tela
            print(f"Não consegui abrir o botão ({erro}). Use: optimus ditado --sem-janela")
            return 1
    return 0


def cmd_chaves(args) -> int:
    from optimus import chaves

    config = cfg.carregar()
    cofre = chaves.disponivel()
    if args.acao == "listar":
        print("Cofre do sistema: " + ("disponível" if cofre else
                                      "indisponível (pip install keyring)"))
        for item in chaves.referencias(config):
            onde = "no cofre ✓" if item["no_cofre"] else "no config.toml (rode: optimus chaves migrar)"
            print(f"  {item['campo']:40} {onde}")
        return 0
    if args.acao == "migrar":
        r = chaves.migrar(config)
        print(r.get("mensagem") or r.get("erro"))
        return 0 if r["ok"] else 1
    if not args.nome or "." not in args.nome:
        print("Use um nome secao.campo, ex.: optimus chaves definir provedores.groq_chave")
        return 1
    secao, campo = args.nome.split(".", 1)
    if args.acao == "apagar":
        chaves.apagar(args.nome)
        config.definir(secao, campo, "")
        print(f"{args.nome} apagado. → {config.salvar()}")
        return 0
    import getpass

    valor = args.valor or getpass.getpass(f"Valor de {args.nome} (não aparece na tela): ")
    if not valor:
        print("Nada foi alterado.")
        return 1
    if cofre and chaves.guardar(args.nome, valor):
        config.definir(secao, campo, chaves.PREFIXO + args.nome)
        print(f"{args.nome} guardado no cofre do sistema.")
    else:
        config.definir(secao, campo, valor)
        print(f"Cofre indisponível: {args.nome} ficou no config.toml. Para criptografar, "
              "instale com pip install keyring e rode optimus chaves migrar.")
    config.salvar()
    return 0


def cmd_mcp(args) -> int:
    from optimus.mcp_cliente import desligar_todos, ferramentas_mcp

    config = cfg.carregar()
    servidores = config.dados.get("mcp") or []
    if not servidores:
        print("Nenhum servidor MCP em [[mcp]] no config.toml. Veja docs/plugins.md.")
        return 0
    ferramentas = ferramentas_mcp(config)
    for item in ferramentas.values():
        print(f"  {item.nome:40} {item.descricao[:70]}")
    print(f"{len(ferramentas)} ferramenta(s) de {len(servidores)} servidor(es).")
    desligar_todos()
    return 0


def cmd_atualizar(args) -> int:
    from optimus import autoatualizar

    config = cfg.carregar()
    if args.canal:
        config.definir("atualizacao", "canal", args.canal)
    if args.voltar:
        r = autoatualizar.voltar(config)
    elif args.verificar:
        r = autoatualizar.verificar(config)
        if r.get("notas"):
            print("O que mudou:\n" + r["notas"] + "\n")
    else:
        info = autoatualizar.verificar(config)
        if info.get("erro"):
            print(info["erro"])
            return 1
        print(info.get("mensagem", ""))
        if info.get("atualizado") or (info.get("modo") == "release" and not info.get("disponivel")):
            return 0
        if info.get("notas"):
            print("\nO que mudou:\n" + info["notas"] + "\n")
        if not args.sim and input("Atualizar agora? [s/N] ").strip().lower() not in ("s", "sim"):
            print("Nada foi alterado.")
            return 0
        r = autoatualizar.baixar(config)
    print(r.get("mensagem") or r.get("erro") or r)
    return 0 if r.get("ok", "erro" not in r) else 1


def main(argv: list[str] | None = None) -> int:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(prog="optimus", description="Optimus: assistente de IA "
                                     "local e autônomo. " + AVISO_LEGAL)
    parser.add_argument("--versao", action="version", version=f"Optimus {__version__}")
    parser.add_argument("--demo", action="store_true", help="usar o modo demonstração (sem IA)")
    sub = parser.add_subparsers(dest="comando")
    sub.add_parser("chat", help="conversa no terminal").set_defaults(func=cmd_chat)
    p = sub.add_parser("gui", help="interface visual no navegador")
    p.add_argument("--rede", action="store_true", help="liberar para celular/outros PCs da rede local")
    p.add_argument("--tunel", action="store_true", help="criar acesso HTTPS externo via Cloudflare Tunnel")
    p.add_argument("--porta", type=int, default=0)
    p.add_argument("--sem-navegador", action="store_true")
    p.set_defaults(func=cmd_gui)
    p = sub.add_parser("voz", help="conversa por voz")
    p.add_argument("--segurar", metavar="TECLA", default="",
                   help="segure a tecla para falar (ex.: f8); toque rápido cancela")
    p.set_defaults(func=cmd_voz)
    sub.add_parser("entalho", help="o Optimus no topo da tela (abre ao passar o mouse)"
                   ).set_defaults(func=lambda a: __import__("optimus.janelas", fromlist=["x"])
                                  .abrir_entalho())
    p = sub.add_parser("widget", help="widget na área de trabalho")
    p.add_argument("tipo", choices=["relogio", "clima", "agenda", "tarefas", "notas", "pc"])
    p.add_argument("--tamanho", choices=["p", "m", "g"], default="m")
    p.set_defaults(func=lambda a: __import__("optimus.janelas", fromlist=["x"])
                   .abrir_widget(a.tipo, a.tamanho))
    sub.add_parser("janelas-anfitriao", help="(interno) processo que guarda as janelas Qt"
                   ).set_defaults(func=lambda a: __import__("optimus.janelas_qt", fromlist=["x"])
                                  .rodar_anfitriao())
    sub.add_parser("imersivo", help="tela cheia com o personagem e os painéis"
                   ).set_defaults(func=lambda a: __import__("optimus.janelas", fromlist=["x"])
                                  .abrir_imersivo())
    p = sub.add_parser("tarefa", help="modo autônomo")
    p.add_argument("objetivo")
    p.set_defaults(func=cmd_tarefa)
    p = sub.add_parser("ensinar-chamado", help="grava seu chamado 4 vezes para eu reconhecer")
    p.add_argument("--vezes", type=int, default=4)
    p.set_defaults(func=cmd_ensinar_chamado)
    p = sub.add_parser("spotify", help="conectar o Spotify (login uma vez)")
    p.add_argument("acao", choices=["login", "sair"])
    p.add_argument("client_id", nargs="?", default="")
    p.set_defaults(func=cmd_spotify)
    p = sub.add_parser("startup", help="iniciar junto com o computador")
    p.add_argument("acao", choices=["install", "remove", "status", "restart", "logs"])
    p.add_argument("--sem-navegador", action="store_true",
                   help="não abrir o núcleo (HUD) no navegador ao ligar")
    p.set_defaults(func=cmd_startup)
    p = sub.add_parser("hardware", help="perfil de hardware")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_hardware)
    p = sub.add_parser("instalar-modelo", help="baixa o modelo ideal (Ollama)")
    p.add_argument("modelo", nargs="?")
    p.set_defaults(func=cmd_instalar_modelo)
    p = sub.add_parser("modelos", help="melhor modelo para este PC, por família")
    p.add_argument("--json", action="store_true")
    p.add_argument("--atualizar", action="store_true", help="baixar o catálogo mais novo")
    p.add_argument("--cabe", metavar="NOME", help="diz se um modelo qualquer cabe neste PC")
    p.add_argument("--avaliar", metavar="NOME", help="teste rápido de um modelo instalado")
    p.set_defaults(func=cmd_modelos)
    p = sub.add_parser("vozes", help="vozes disponíveis")
    p.add_argument("--baixar", action="store_true", help="instala as vozes offline")
    p.add_argument("--testar", action="store_true", help="fala uma frase de teste")
    p.set_defaults(func=cmd_vozes)
    sub.add_parser("doutor", help="diagnóstico").set_defaults(func=cmd_doutor)
    sub.add_parser("voz-diagnostico", help="microfones e motores de voz").set_defaults(
        func=cmd_voz_diagnostico)
    sub.add_parser("telegram", help="conversar com o Optimus pelo Telegram (texto e áudio)"
                   ).set_defaults(func=cmd_telegram)
    p = sub.add_parser("voz-id", help="responder só à sua voz (ignora TV e outras pessoas)")
    p.add_argument("acao", nargs="?", default="estado",
                   choices=["cadastrar", "testar", "ligar", "desligar", "apagar", "estado"])
    p.set_defaults(func=cmd_voz_id)
    p = sub.add_parser("config", help="ver ou alterar configurações")
    p.add_argument("chave", nargs="?")
    p.add_argument("valor", nargs="?")
    p.set_defaults(func=cmd_config)
    p = sub.add_parser("aprender", help="estudar um site, arquivo ou texto")
    p.add_argument("fonte")
    p.add_argument("--titulo")
    p.set_defaults(func=cmd_aprender)
    p = sub.add_parser("biblioteca", help="indexar uma pasta de documentos (offline)")
    p.add_argument("pasta")
    p.add_argument("--sem-subpastas", action="store_true", help="não entrar nas subpastas")
    p.add_argument("--esquecer", action="store_true", help="remover do índice os docs da pasta")
    p.set_defaults(func=cmd_biblioteca)
    sub.add_parser("mcp", help="testar os servidores MCP e listar as ferramentas deles"
                   ).set_defaults(func=cmd_mcp)
    from optimus.estudio.cli import registrar as registrar_estudio

    registrar_estudio(sub, cmd_estudio)
    p = sub.add_parser("mcp-servidor", help="oferecer as ferramentas do Optimus a outros "
                       "programas de IA (MCP por stdio)")
    p.add_argument("--grupos", default="estudio",
                   help="grupos de ferramentas separados por vírgula (padrão: estudio; * = todos)")
    p.add_argument("--so-livres", action="store_true", help="sem as ações de risco moderado")
    p.add_argument("--pasta", default="", help="pasta de trabalho (padrão: a pasta pessoal)")
    p.set_defaults(func=cmd_mcp_servidor)
    p = sub.add_parser("ditado", help="botão flutuante que escuta e digita em qualquer programa")
    p.add_argument("--idioma", default="pt-BR")
    p.add_argument("--sem-janela", action="store_true", help="ditar pelo terminal")
    p.set_defaults(func=cmd_ditado)
    p = sub.add_parser("chaves", help="guardar chaves de API no cofre do sistema")
    p.add_argument("acao", choices=["listar", "definir", "apagar", "migrar"])
    p.add_argument("nome", nargs="?", help="secao.campo, ex.: provedores.groq_chave")
    p.add_argument("--valor", help="valor (sem isso, pergunta sem mostrar na tela)")
    p.set_defaults(func=cmd_chaves)
    p = sub.add_parser("atualizar", help="baixar a versão mais nova do GitHub (ou voltar)")
    p.add_argument("--verificar", action="store_true", help="só olhar, sem mudar nada")
    p.add_argument("--voltar", action="store_true", help="desfazer a última atualização")
    p.add_argument("--sim", action="store_true", help="não perguntar antes de atualizar")
    p.add_argument("--canal", choices=["estavel", "beta"], help="canal só nesta execução")
    p.set_defaults(func=cmd_atualizar)
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        args.func = cmd_chat
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
