"""Casos de teste: leitura em voz alta (Web Speech API com fala simulada).

A fala é substituída por um objeto sintético instalado no mundo isolado do
script de conteúdo. Isso valida fila, voz, velocidade, pausa, retomada,
destaque, erros e integração com o popup — sem validar áudio real.
"""
from __future__ import annotations

import time

from casos_pagina import preparar_app
from e2e_playwright import caso, esperar_texto, verificar
from harness import aguardar

FRASES_PROIBIDAS = (
    "PUBLICIDADE",
    "Usamos cookies",
    "Aceitar cookies",
    "Leia também",
    "Comentários",
    "Receba novidades",
    "Assinar",
    "Jornal Teste",
    "Menu principal",
)

FRASES_ESPERADAS = (
    "Cuidar de plantas em casa",
    "Ter plantas em casa traz bem-estar",
    "Regue apenas quando a terra estiver seca",
    "Quem planta com carinho colhe flores.",
    "adubar a cada dois meses",
    "jardinagem",
)


def _iniciar(popup, timeout=6.0):
    popup.click("#falar")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Pausar leitura", timeout, "botão virar Pausar leitura")
    aguardar(lambda: "trecho 1 de" in (popup.text_content("#status-fala") or ""), timeout, "status mostrar trecho 1")


def _aviso(amb):
    return amb.js(
        """() => {
            const a = document.querySelector('.integra-aviso');
            return a ? { texto: a.textContent, role: a.getAttribute('role'), classe: a.className } : null;
        }"""
    )


def _destaque(amb):
    return amb.js(
        """() => {
            const el = document.querySelector('.integra-lendo');
            if (!el) return null;
            return { tag: el.tagName, id: el.id, texto: el.textContent.trim().slice(0, 80) };
        }"""
    )


@caso("fala_iniciar_e_concluir")
def _(amb):
    popup = preparar_app(amb)
    amb.mundo.instalar_fala()
    verificar(amb.mundo.estado_fala()["suportado"] is True, "fala simulada deveria estar instalada")

    _iniciar(popup)
    verificar(popup.is_visible("#parar-leitura"), "botão Parar leitura deveria aparecer durante a leitura")
    verificar("ok" in (popup.get_attribute("#status-fala", "class") or ""), "status deveria ter classe ok")
    verificar(popup.get_attribute("#falar", "aria-pressed") is None, "botão de fala não usa aria-pressed")

    estado = amb.mundo.estado_fala()
    verificar(estado["status"] == "lendo", f"status deveria ser lendo: {estado}")
    verificar(estado["indice"] == 0, f"primeiro trecho deveria estar ativo: {estado}")
    verificar(estado["total"] >= 8, f"o artigo tem vários trechos: total={estado['total']}")
    verificar(estado["velocidade"] == 1, f"velocidade padrão 1: {estado}")
    verificar(estado["motivoErro"] == "", f"sem erro ao iniciar: {estado}")

    # Destaque no título.
    destaque = _destaque(amb)
    verificar(destaque and destaque["tag"] == "H1", f"o h1 deveria estar destacado: {destaque}")
    verificar("Cuidar de plantas em casa" in destaque["texto"], f"destaque no título: {destaque}")

    # Primeiro trecho falado: voz pt-BR local preferida, idioma e velocidade.
    resumo = amb.mundo.resumo_falas()
    verificar(resumo["total"] == 1, f"apenas uma fala até agora: {resumo['total']}")
    primeira = resumo["itens"][0]
    verificar("Cuidar de plantas em casa" in primeira["text"], f"texto do 1º trecho: {primeira['text']!r}")
    verificar(primeira["lang"] == "pt-BR", f"lang pt-BR: {primeira['lang']!r}")
    verificar(primeira["rate"] == 1, f"rate 1: {primeira['rate']!r}")
    verificar(
        primeira["voice"] and primeira["voice"]["name"] == "Luciana" and primeira["voice"]["lang"] == "pt-BR",
        f"deveria escolher a voz pt-BR local (Luciana): {primeira['voice']}",
    )
    verificar(primeira["voice"]["localService"] is True, "voz local preferida")
    amb.screenshot(amb.page, "pagina-fala-destaque", full_page=False)
    amb.screenshot(popup, "popup-fala-lendo", full_page=False)

    total = estado["total"]
    concluidos = amb.mundo.concluir(total)
    verificar(concluidos == total, f"todos os {total} trechos deveriam concluir: {concluidos}")

    aguardar(lambda: popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta", 6, "botão voltar a Iniciar")
    esperar_texto(popup, "#status-fala", "Leitura parada.")
    verificar("erro" not in (popup.get_attribute("#status-fala", "class") or ""), "status final não é erro")
    verificar(not popup.is_visible("#parar-leitura"), "Parar leitura some ao terminar")

    fim = amb.mundo.estado_fala()
    verificar(fim["status"] == "parado" and fim["indice"] == -1 and fim["total"] == 0, f"estado final: {fim}")
    verificar(fim["motivoErro"] == "", f"sem erro no fim: {fim}")
    verificar(_destaque(amb) is None, "destaque deveria ser removido ao terminar")

    aviso = _aviso(amb)
    verificar(aviso and aviso["texto"] == "Leitura concluída.", f"aviso de conclusão: {aviso}")
    verificar(aviso["role"] == "status" and "integra-aviso-info" in aviso["classe"], f"aviso informativo: {aviso}")

    # Todo o conteúdo falado, na ordem, sem lixo da página.
    itens = amb.mundo.resumo_falas()["itens"]
    verificar(len(itens) == total, f"uma fala por trecho: {len(itens)} falas para {total} trechos")
    junto = "\n".join(item["text"] for item in itens)
    for proibida in FRASES_PROIBIDAS:
        verificar(proibida not in junto, f"não deveria ler {proibida!r}; falado: {junto[:500]!r}")
    for esperada in FRASES_ESPERADAS:
        verificar(esperada in junto, f"deveria ler {esperada!r}; falado: {junto[:500]!r}")
    for item in itens:
        verificar(item["lang"] == "pt-BR", f"todo trecho em pt-BR: {item}")
        verificar(item["voice"] and item["voice"]["name"] == "Luciana", f"voz consistente: {item['voice']}")
        verificar(len(item["text"]) <= 220, f"trechos curtos (≤220): {len(item['text'])}")
        verificar(item["text"].strip() != "", "nenhum trecho vazio")


@caso("fala_destaque_acompanha_trecho")
def _(amb):
    popup = preparar_app(amb)
    amb.mundo.instalar_fala()
    _iniciar(popup)
    total = amb.mundo.estado_fala()["total"]

    amb.mundo.concluir(1)
    aguardar(lambda: amb.mundo.estado_fala()["indice"] == 1, 4, "avançar para o trecho 2")
    aguardar(lambda: "trecho 2 de" in (popup.text_content("#status-fala") or ""), 5, "popup no trecho 2")
    destaque = _destaque(amb)
    verificar(destaque and destaque["tag"] == "P", f"segundo trecho é um parágrafo: {destaque}")
    verificar("Por Redação" in destaque["texto"], f"segundo trecho é a assinatura: {destaque}")
    verificar(
        not amb.js("() => document.querySelector('h1').classList.contains('integra-lendo')"),
        "o destaque anterior deveria sair do título",
    )

    # Próximo bloco: primeiro parágrafo do artigo (elemento original da página).
    amb.mundo.concluir(1)
    aguardar(lambda: amb.mundo.estado_fala()["indice"] == 2, 4, "avançar para o trecho 3")
    verificar(
        amb.js("() => document.getElementById('p1').classList.contains('integra-lendo')"),
        "o parágrafo original #p1 deveria estar destacado",
    )
    aguardar(lambda: "trecho 3 de" in (popup.text_content("#status-fala") or ""), 5, "popup no trecho 3")
    verificar(amb.mundo.estado_fala()["total"] == total, "total de trechos estável")

    # Pular até o último trecho e concluir.
    restantes = total - 2
    amb.mundo.concluir(restantes)
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "parado", 4, "leitura terminar")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta", 5, "botão voltar a Iniciar")


@caso("fala_pausar_continuar_parar")
def _(amb):
    popup = preparar_app(amb)
    amb.mundo.instalar_fala()
    _iniciar(popup)

    # Pausar.
    popup.click("#falar")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Continuar leitura", 6, "botão virar Continuar leitura")
    aguardar(lambda: "Leitura pausada no trecho 1 de" in (popup.text_content("#status-fala") or ""), 5,
             "status de pausa")
    verificar("Toque em Continuar leitura." in amb.texto("#status-fala"), f"orientação: {amb.texto('#status-fala')!r}")
    estado = amb.mundo.estado_fala()
    verificar(estado["status"] == "pausado" and estado["indice"] == 0, f"estado pausado: {estado}")
    verificar(amb.mundo.resumo_falas()["pausas"] >= 1, "deveria chamar speechSynthesis.pause()")
    verificar(_destaque(amb) is not None, "destaque permanece durante a pausa")
    verificar(popup.is_visible("#parar-leitura"), "Parar leitura continua visível na pausa")

    # Evento de fim atrasado da fala atual não pode avançar nem encerrar a leitura pausada.
    amb.mundo.avaliar("globalThis.__integraFakeSpeech.dispararFimAtrasado()")
    time.sleep(0.3)
    estado = amb.mundo.estado_fala()
    verificar(estado["status"] == "pausado" and estado["indice"] == 0, f"fim atrasado ignorado: {estado}")
    verificar(amb.mundo.resumo_falas()["total"] == 1, "nenhuma nova fala deveria ter começado")
    verificar(popup.inner_text("#falar").strip() == "Continuar leitura", "popup continua em pausa")

    # Continuar: usa resume() porque a velocidade não mudou.
    popup.click("#falar")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Pausar leitura", 6, "botão virar Pausar leitura")
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "lendo", 4, "estado voltar a lendo")
    verificar(amb.mundo.resumo_falas()["resumes"] >= 1, "deveria chamar speechSynthesis.resume()")
    verificar(amb.mundo.resumo_falas()["total"] == 1, "continuar não deveria regerar a fala")
    aguardar(lambda: "trecho 1 de" in (popup.text_content("#status-fala") or ""), 5, "status volta para lendo")

    # Concluir o trecho atual faz a leitura seguir para o próximo.
    amb.mundo.concluir(1)
    aguardar(lambda: amb.mundo.estado_fala()["indice"] == 1, 4, "seguir para o trecho 2")
    aguardar(lambda: "trecho 2 de" in (popup.text_content("#status-fala") or ""), 5, "popup no trecho 2")

    # Parar.
    popup.click("#parar-leitura")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta", 6, "botão voltar a Iniciar")
    esperar_texto(popup, "#status-fala", "Leitura parada.")
    verificar(not popup.is_visible("#parar-leitura"), "Parar leitura some")
    estado = amb.mundo.estado_fala()
    verificar(estado["status"] == "parado" and estado["indice"] == -1 and estado["total"] == 0, f"estado parado: {estado}")
    verificar(_destaque(amb) is None, "destaque removido ao parar")
    verificar(amb.mundo.resumo_falas()["canceladas"] >= 1, "parar deveria cancelar a síntese")

    # Iniciar de novo depois de parar.
    _iniciar(popup)
    destaque = _destaque(amb)
    verificar(destaque and destaque["tag"] == "H1", f"nova leitura começa do título: {destaque}")
    popup.click("#parar-leitura")
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "parado", 4, "parar novamente")


@caso("fala_velocidade")
def _(amb):
    popup = preparar_app(amb)
    amb.mundo.instalar_fala()

    rapido = popup.locator('.btn-velocidade[data-velocidade="1.4"]')
    devagar = popup.locator('.btn-velocidade[data-velocidade="0.75"]')
    normal = popup.locator('.btn-velocidade[data-velocidade="1"]')
    verificar(normal.get_attribute("aria-pressed") == "true", "velocidade Normal inicia selecionada")

    rapido.click()
    aguardar(lambda: amb.sync(popup).get("vozVelocidade") == 1.4, 5, "velocidade 1.4 salva")
    aguardar(lambda: rapido.get_attribute("aria-pressed") == "true", 4, "botão Rápido selecionado")
    verificar(normal.get_attribute("aria-pressed") == "false", "Normal deixa de estar selecionado")

    _iniciar(popup)
    resumo = amb.mundo.resumo_falas()
    verificar(resumo["itens"][0]["rate"] == 1.4, f"1ª fala na velocidade 1.4: {resumo['itens'][0]['rate']}")
    verificar(amb.mundo.estado_fala()["velocidade"] == 1.4, "estado com velocidade 1.4")
    total_inicial = amb.mundo.estado_fala()["total"]

    # Mudar a velocidade durante a leitura repete o trecho atual na nova velocidade.
    devagar.click()
    aguardar(lambda: amb.mundo.resumo_falas()["total"] >= 2, 5, "trecho atual repetido na nova velocidade")
    ultima = amb.mundo.resumo_falas()["itens"][-1]
    verificar(ultima["rate"] == 0.75, f"nova fala deveria estar em 0.75: {ultima['rate']}")
    verificar("Cuidar de plantas em casa" in ultima["text"], f"repete o trecho atual: {ultima['text']!r}")
    estado = amb.mundo.estado_fala()
    verificar(estado["status"] == "lendo" and estado["indice"] == 0, f"continua no trecho 1: {estado}")
    verificar(estado["velocidade"] == 0.75, f"estado atualizado: {estado}")
    verificar(estado["total"] == total_inicial, "total de trechos não muda")
    verificar(amb.mundo.resumo_falas()["canceladas"] >= 1, "fala anterior cancelada")
    aguardar(lambda: "trecho 1 de" in (popup.text_content("#status-fala") or ""), 5, "popup continua no trecho 1")
    aguardar(lambda: devagar.get_attribute("aria-pressed") == "true", 4, "botão Devagar selecionado")

    # Pausar e mudar a velocidade: só repete ao continuar.
    popup.click("#falar")
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "pausado", 5, "pausar")
    total_pausado = amb.mundo.resumo_falas()["total"]
    rapido.click()
    aguardar(lambda: amb.sync(popup).get("vozVelocidade") == 1.4, 5, "velocidade 1.4 salva na pausa")
    time.sleep(0.3)
    verificar(amb.mundo.resumo_falas()["total"] == total_pausado, "mudar a velocidade pausado não fala sozinho")
    verificar(amb.mundo.estado_fala()["velocidade"] == 1.4, "velocidade atualizada no estado")

    popup.click("#falar")
    aguardar(lambda: amb.mundo.resumo_falas()["total"] == total_pausado + 1, 5, "continuar repete o trecho na nova velocidade")
    ultima = amb.mundo.resumo_falas()["itens"][-1]
    verificar(ultima["rate"] == 1.4, f"fala retomada em 1.4: {ultima['rate']}")
    estado = amb.mundo.estado_fala()
    verificar(estado["status"] == "lendo" and estado["indice"] == 0, f"retomou do trecho 1: {estado}")

    # Pausar e continuar sem mudar a velocidade: usa resume().
    popup.click("#falar")
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "pausado", 5, "pausar de novo")
    resumes_antes = amb.mundo.resumo_falas()["resumes"]
    total_antes = amb.mundo.resumo_falas()["total"]
    popup.click("#falar")
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "lendo", 5, "continuar de novo")
    verificar(amb.mundo.resumo_falas()["resumes"] == resumes_antes + 1, "resume() chamado")
    verificar(amb.mundo.resumo_falas()["total"] == total_antes, "sem nova fala quando a velocidade não mudou")

    popup.click("#parar-leitura")
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "parado", 4, "parar no fim do teste")


@caso("fala_erro_e_recuperacao")
def _(amb):
    popup = preparar_app(amb)
    amb.mundo.instalar_fala()
    _iniciar(popup)

    verificar(amb.mundo.fail("synthesis-failed") is True, "falha simulada deveria atingir a fala atual")
    aguardar(lambda: "erro" in (popup.get_attribute("#status-fala", "class") or ""), 5, "status de erro no popup")
    esperar_texto(popup, "#status-fala", "Não foi possível falar o texto. Tente novamente.")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta", 5, "botão voltar a Iniciar")
    verificar(not popup.is_visible("#parar-leitura"), "Parar leitura some após erro")

    estado = amb.mundo.estado_fala()
    verificar(estado["status"] == "parado", f"status parado após erro: {estado}")
    verificar(estado["motivoErro"] == "synthesis-failed", f"motivo do erro: {estado}")
    verificar(estado["mensagemErro"] == "Não foi possível falar o texto. Tente novamente.", f"mensagem: {estado}")
    verificar(_destaque(amb) is None, "destaque removido após erro")
    aviso = _aviso(amb)
    verificar(aviso and aviso["texto"] == "Não foi possível falar o texto. Tente novamente.", f"aviso de erro: {aviso}")
    verificar(aviso["role"] == "alert" and "integra-aviso-erro" in aviso["classe"], f"aviso como alerta: {aviso}")
    amb.screenshot(popup, "popup-fala-erro", full_page=False)

    # Tentar de novo funciona e limpa o erro.
    _iniciar(popup)
    estado = amb.mundo.estado_fala()
    verificar(estado["status"] == "lendo" and estado["motivoErro"] == "", f"nova tentativa limpa o erro: {estado}")
    verificar("erro" not in (popup.get_attribute("#status-fala", "class") or ""), "status volta a ok")

    # Outro tipo de erro tem mensagem própria.
    amb.mundo.fail("not-allowed")
    aguardar(
        lambda: "O navegador bloqueou a leitura em voz alta. Toque novamente em Iniciar leitura."
        in (popup.text_content("#status-fala") or ""),
        5,
        "mensagem de not-allowed",
    )
    estado = amb.mundo.estado_fala()
    verificar(estado["status"] == "parado" and estado["motivoErro"] == "not-allowed", f"erro not-allowed: {estado}")
    verificar("erro" in (popup.get_attribute("#status-fala", "class") or ""), "status de erro")


@caso("fala_sem_suporte")
def _(amb):
    popup = preparar_app(amb)
    amb.mundo.remover_fala()
    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)

    aguardar(lambda: popup.is_disabled("#falar"), 6, "botão de fala desabilitado sem suporte")
    verificar(popup.inner_text("#falar").strip() == "Leitura em voz alta indisponível",
              f"texto do botão: {popup.inner_text('#falar')!r}")
    esperar_texto(popup, "#status-fala", "A leitura em voz alta não está disponível neste navegador.")
    verificar("erro" in (popup.get_attribute("#status-fala", "class") or ""), "status de erro sem suporte")
    verificar(not popup.is_visible("#parar-leitura"), "Parar leitura oculto sem suporte")
    amb.screenshot(popup, "popup-fala-sem-suporte", full_page=False)

    direto = amb.mundo.avaliar("INTEGRA.speech.iniciar(1)")
    verificar(direto.get("ok") is False and direto.get("motivo") == "sem_suporte", f"iniciar sem suporte: {direto}")
    verificar(direto.get("erro") == "A leitura em voz alta não está disponível neste navegador.", f"erro: {direto}")
    estado = amb.mundo.estado_fala()
    verificar(estado["suportado"] is False and estado["status"] == "parado", f"estado sem suporte: {estado}")
    verificar(estado["motivoErro"] == "sem_suporte", f"motivoErro sem suporte: {estado}")

    resposta = amb.sw_eval(
        "async (tabId) => await chrome.tabs.sendMessage(tabId, { type: 'INTEGRA_SPEECH_START', velocidade: 1 })",
        amb.tab_id,
    )
    verificar(resposta.get("ok") is False and resposta.get("motivo") == "sem_suporte", f"mensagem do popup: {resposta}")

    # O restante do popup continua utilizável.
    verificar(not popup.is_disabled("#btn-leitor"), "modo de leitura continua disponível")
    popup.click("#contraste")
    aguardar(lambda: "integra-contraste" in (amb.js("() => document.documentElement.className") or ""), 5,
             "alto contraste funciona sem fala")


@caso("fala_sem_texto")
def _(amb):
    popup = preparar_app(amb)
    amb.navegar("/vazia.html")
    amb.mundo.instalar_fala()
    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
    aguardar(lambda: not popup.is_disabled("#falar"), 6, "página sem texto responder ao popup")

    popup.click("#falar")
    aguardar(
        lambda: "Não encontrei texto para ler nesta página." in (popup.text_content("#status-fala") or ""),
        6,
        "mensagem amigável de página sem texto",
    )
    verificar("erro" in (popup.get_attribute("#status-fala", "class") or ""), "status de erro")
    verificar(popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta",
              f"botão continua Iniciar: {popup.inner_text('#falar')!r}")
    verificar(not popup.is_disabled("#falar"), "botão continua habilitado para tentar de novo")
    verificar(not popup.is_visible("#parar-leitura"), "nada para parar")

    estado = amb.mundo.estado_fala()
    verificar(estado["status"] == "parado" and estado["motivoErro"] == "sem_texto", f"estado sem texto: {estado}")
    verificar(estado["mensagemErro"] == "Não encontrei texto para ler nesta página.", f"mensagem: {estado}")
    verificar(amb.mundo.resumo_falas()["total"] == 0, "nada deveria ter sido falado")
    verificar(_destaque(amb) is None, "nenhum destaque")

    direto = amb.mundo.avaliar("INTEGRA.speech.iniciar(1)")
    verificar(direto.get("ok") is False and direto.get("motivo") == "sem_texto", f"iniciar direto: {direto}")
