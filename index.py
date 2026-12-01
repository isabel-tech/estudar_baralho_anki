"""
Estuda automaticamente os baralhos do Anki, respondendo "Bom" em cada cartão.

Como funciona:
    O programa conversa com o Anki pelo add-on AnkiConnect (já instalado).
    Ele pede ao Anki a lista de cartões que estão para revisar (e os novos)
    e responde cada um direto, sem mexer na tela. Por isso é rápido e não
    depende da posição da janela nem dos botões.

Para usar:
    Rode:  python index.py
    (se o Anki estiver fechado, o programa abre ele sozinho)
"""

import json
import subprocess
import time
import urllib.request

# ------------------------------------------------------------------
# CONFIGURAÇÃO - é só mexer aqui
# ------------------------------------------------------------------

# Baralhos que o programa vai estudar, na ordem.
# Para tirar um baralho, apague a linha (ou coloque # na frente).
BARALHOS = [
    "CIMV",
    "Diferenças",
    "Espanhol",
    "Expressões Comuns",
    "Gringos",
    "Nuevas Palabras",
    "Phrasal Verbs",
    # "teste",
    "Textos em Inglês",
]

# Resposta dada em cada cartão: 1 = De novo, 2 = Difícil, 3 = Bom, 4 = Fácil
RESPOSTA = 3

# Estudar também os cartões novos (os azuis)? True = sim, False = não
ESTUDAR_NOVOS = True

# Onde o Anki está instalado (usado para abrir ele se estiver fechado).
CAMINHO_ANKI = r"C:\Users\isabe\AppData\Local\Programs\Anki\anki.exe"

# ------------------------------------------------------------------

# Quantos cartões mandar para o Anki de uma vez.
TAMANHO_DO_LOTE = 50


def enviar(pedido):
    """Manda o pedido para o AnkiConnect. Dá erro (OSError) se o Anki não responder."""
    resposta = urllib.request.urlopen("http://127.0.0.1:8765", pedido, timeout=30)
    return resposta.read()


def anki(acao, **parametros):
    """
    Envia um comando para o Anki (via AnkiConnect) e devolve a resposta.

    Se o Anki parar de responder (por exemplo, por causa de uma janela de aviso
    aberta), o programa avisa e fica esperando até ele voltar.
    """
    pedido = json.dumps({"action": acao, "version": 6, "params": parametros}).encode("utf-8")
    try:
        texto = enviar(pedido)
    except OSError:
        print("\n  O Anki parou de responder. Veja se tem alguma janela de aviso"
              " aberta nele e clique em OK. Esperando...")
        while True:
            time.sleep(2)
            try:
                texto = enviar(pedido)
                print("  O Anki voltou, continuando!")
                break
            except OSError:
                pass

    dados = json.loads(texto.decode("utf-8"))
    if dados["error"]:
        raise RuntimeError(dados["error"])
    return dados["result"]


def anki_esta_aberto():
    """True se o Anki está aberto e respondendo (testa uma vez só, sem esperar)."""
    try:
        enviar(b'{"action": "version", "version": 6}')
        return True
    except OSError:
        return False


def garantir_anki_aberto():
    """Abre o Anki se estiver fechado e espera ele ficar pronto (até 1 minuto)."""
    if anki_esta_aberto():
        return True

    print("Abrindo o Anki...")
    # CREATE_NO_WINDOW: o Anki abre separado deste terminal, assim as
    # mensagens internas dele ("JS error...") não aparecem aqui.
    subprocess.Popen([CAMINHO_ANKI], creationflags=subprocess.CREATE_NO_WINDOW)
    prazo = time.time() + 60
    while time.time() < prazo:
        time.sleep(1)
        if anki_esta_aberto():
            time.sleep(3)  # dá um tempinho para o Anki terminar de carregar
            return True
    return False


def cartoes_para_estudar(baralho):
    """Devolve a lista de cartões do baralho que estão para estudar hoje."""
    if ESTUDAR_NOVOS:
        filtro = "(is:due OR is:new)"
    else:
        filtro = "is:due"
    busca = f'"deck:{baralho}" {filtro} -is:suspended -is:buried'
    return anki("findCards", query=busca)


def estudar_baralho(baralho):
    """Responde todos os cartões do baralho. Devolve quantos respondeu."""
    cartoes = cartoes_para_estudar(baralho)
    respondidos = 0

    for inicio in range(0, len(cartoes), TAMANHO_DO_LOTE):
        lote = cartoes[inicio:inicio + TAMANHO_DO_LOTE]
        respostas = [{"cardId": cartao, "ease": RESPOSTA} for cartao in lote]
        deu_certo = anki("answerCards", answers=respostas)
        respondidos += sum(deu_certo)  # conta só os que o Anki confirmou
        print(f"\r  {baralho}: {respondidos}/{len(cartoes)} cartões", end="", flush=True)

    print(f"\r  {baralho}: {respondidos}/{len(cartoes)} cartões - pronto!")
    return respondidos


def main():
    if not garantir_anki_aberto():
        print("O Anki não respondeu. Abra ele manualmente e rode de novo.")
        return

    baralhos_existentes = anki("deckNames")
    total = 0

    print("Estudando os baralhos...\n")
    for baralho in BARALHOS:
        if baralho not in baralhos_existentes:
            print(f"  {baralho}: não existe no Anki, pulei.")
            continue
        total += estudar_baralho(baralho)

    anki("guiDeckBrowser")  # atualiza a tela do Anki com os números novos
    print(f"\nFim! {total} cartões respondidos no total.")


if __name__ == "__main__":
    main()
