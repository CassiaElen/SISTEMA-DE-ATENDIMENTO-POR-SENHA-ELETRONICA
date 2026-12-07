"""Servidor (SRV) do Sistema de Atendimento por Senha Eletrônica."""

import socket
import threading
from collections import deque
from json import JSONDecodeError

from common.protocol import (
    HOST, PORT, TIMEOUT, NOVA_SEA, ACK, PROXIMA_SEA,
    SEA, SEM_SEA, REGISTRAR_TV, ERRO, agora, enviar, ler,
)

# Estado compartilhado entre as threads do servidor.
fila_normal = deque()
fila_prioritaria = deque()
registros = {}          # Código da SEA -> dados e situação da senha
em_atendimento = {}    # Identificador do TA -> SEA atual
tvs = set()            # Sockets das TVs conectadas
normais_consecutivas = 0
lock = threading.Lock()


def log(mensagem):
    print(f"[{agora()}] {mensagem}", flush=True)


def erro(sock, mensagem):
    enviar(sock, {"type": ERRO, "mensagem": mensagem})


def registrar_sea(sock, msg):
    """Registra a senha gerada pelo TS e devolve ACK."""
    instante = agora()
    sea = msg.get("sea")
    tipo = msg.get("tipo")

    if (tipo not in ("N", "P") or not isinstance(sea, str)
            or not sea.startswith(tipo) or not sea[1:].isascii()
            or not sea[1:].isdigit() or not sea[1:].lstrip("0")):
        erro(sock, "Senha inválida. Informe sea e tipo N ou P.")
        return

    with lock:
        # Reenvios da mesma senha não a colocam novamente na fila.
        if sea in registros:
            instante = registros[sea]["recebida_em"]
            log(f"SEA {sea} já registrada; reenviando ACK.")
        else:
            fila = fila_normal if tipo == "N" else fila_prioritaria
            fila.append(sea)
            registros[sea] = {
                "sea": sea,
                "tipo": tipo,
                "status": "AGUARDANDO",
                "recebida_em": instante,
            }
            print(f"[{instante}] SEA recebida do TS: {sea}", flush=True)

    enviar(sock, {"type": ACK, "sea": sea, "timestamp": instante})


def escolher_fila():
    """Aplica a regra 2N:1P; chamar somente com o lock adquirido."""
    if fila_prioritaria and (normais_consecutivas >= 2 or not fila_normal):
        return fila_prioritaria
    if fila_normal:
        return fila_normal
    return None


def finalizar_anterior(ta_id):
    """A próxima solicitação do TA indica o fim do atendimento anterior.

    Chamar somente com o lock adquirido.
    """
    anterior = em_atendimento.pop(ta_id, None)
    if anterior is not None:
        registros[anterior]["status"] = "ATENDIDA"
        registros[anterior]["finalizada_em"] = agora()
        log(f"SEA {anterior} finalizada no TA {ta_id}.")


def difundir_tvs(msg):
    """Envia a mesma mensagem SEA a todas as TVs. Requer o lock."""
    for tv in list(tvs):
        try:
            enviar(tv, msg)
            log(f"SEA {msg['sea']} enviada à TV (TA {msg['ta_id']}).")
        except OSError:
            tvs.discard(tv)
            # A thread da TV também será liberada do recv().
            try:
                tv.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            log("TV desconectada durante o envio.")