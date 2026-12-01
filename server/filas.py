"""Gerenciamento das filas de senhas do SASE.

As funções não realizam comunicação de rede. O servidor deve utilizar
seu Lock ao acessar ou alterar o estado compartilhado deste módulo.
"""

from collections import deque
from common.protocol import agora

fila_normal = deque()
fila_prioritaria = deque()
registros = {}          # Código da SEA -> dados e situação da senha
em_atendimento = {}     # Identificador do TA -> SEA atual
normais_consecutivas = 0


def registrar_sea(sea, tipo, instante):
    """Valida e registra uma senha; retorna (horário, nova_senha)."""
    if (tipo not in ("N", "P") or not isinstance(sea, str)
            or not sea.startswith(tipo) or not sea[1:].isascii()
            or not sea[1:].isdigit() or not sea[1:].lstrip("0")):
        raise ValueError("Senha inválida. Informe sea e tipo N ou P.")

    # Uma senha reenviada não deve entrar novamente na fila.
    if sea in registros:
        return registros[sea]["recebida_em"], False

    fila = fila_normal if tipo == "N" else fila_prioritaria
    fila.append(sea)
    registros[sea] = {
        "sea": sea,
        "tipo": tipo,
        "status": "AGUARDANDO",
        "recebida_em": instante,
    }
    return instante, True


def escolher_fila():
    """Escolhe a fila segundo a regra de atendimento 2N:1P."""
    if fila_prioritaria and (normais_consecutivas >= 2 or not fila_normal):
        return fila_prioritaria
    if fila_normal:
        return fila_normal
    return None


def consultar_proxima():
    """Consulta a próxima senha sem removê-la da fila."""
    fila = escolher_fila()
    return fila[0] if fila is not None else None


def finalizar_anterior(ta_id):
    """Marca a senha anterior do TA como atendida e retorna seu código."""
    anterior = em_atendimento.pop(str(ta_id), None)
    if anterior is not None:
        registros[anterior]["status"] = "ATENDIDA"
        registros[anterior]["finalizada_em"] = agora()
    return anterior


def confirmar_chamada(sea, ta_id, instante):
    """Retira a senha da fila e atualiza o estado e o contador 2N:1P.

    Deve ser chamada após o envio ao TA, mantendo o mesmo Lock utilizado
    em consultar_proxima(). Retorna a senha anterior do TA, se houver.
    """
    global normais_consecutivas

    fila = escolher_fila()
    if fila is None or fila[0] != sea:
        raise ValueError("A senha não corresponde à próxima da fila.")

    fila.popleft()
    anterior = finalizar_anterior(ta_id)
    em_atendimento[str(ta_id)] = sea
    registros[sea].update({
        "status": "EM_ATENDIMENTO",
        "ta_id": ta_id,
        "chamada_em": instante,
    })

    if fila is fila_normal:
        normais_consecutivas = min(2, normais_consecutivas + 1)
    else:
        normais_consecutivas = 0

    return anterior
