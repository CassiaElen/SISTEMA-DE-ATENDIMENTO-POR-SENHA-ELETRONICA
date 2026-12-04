import tkinter as tk
import socket
import threading
import queue
import time

from common.protocol import (
    HOST,
    PORT,
    enviar,
    ler,
    REGISTRAR_TV,
    SEA,
    ERRO
)

# Fila para compartilhar mensagens entre a thread de rede e o Tkinter.
mensagens = queue.Queue()


def receber_mensagens():
    """Mantém a conexão com o servidor e recebe as chamadas."""

    while True:
        try:
            mensagens.put({"status": "Conectando ao servidor..."})

            with socket.create_connection((HOST, PORT)) as sock:

                # Informa ao servidor que esta conexão pertence a uma TV.
                enviar(sock, {
                    "type": REGISTRAR_TV
                })

                mensagens.put({"status": "Conexão estabelecida"})

                # Mantém a conexão aberta para receber chamadas.
                with sock.makefile("r", encoding="utf-8") as arquivo:

                    while True:
                        mensagem = ler(arquivo)

                        # None significa que o servidor encerrou a conexão.
                        if mensagem is None:
                            break

                        mensagens.put(mensagem)

        except (OSError, ValueError) as erro:
            mensagens.put({
                "type": ERRO,
                "mensagem": str(erro)
            })

        # Aguarda dois segundos antes de tentar reconectar.
        mensagens.put({"status": "Reconectando..."})
        time.sleep(2)


def atualizar_painel():
    """Atualiza a interface com as mensagens recebidas."""

    while not mensagens.empty():
        mensagem = mensagens.get()

        if "status" in mensagem:
            status.config(text=mensagem["status"])

        elif mensagem.get("type") == SEA:
            senha = mensagem.get("sea", "---")
            ta_id = mensagem.get("ta_id", "---")

            senha_atual.config(text=senha)
            guiche_atual.config(text=f"Guichê: {ta_id}")
            status.config(text="Chamada recebida")

        elif mensagem.get("type") == ERRO:
            status.config(text="Problema na comunicação")

    janela.after(100, atualizar_painel)


# ==============================================================================
# INTERFACE GRÁFICA
# ==============================================================================

janela = tk.Tk()
janela.title("SASE - Terminal de Visualização")
janela.geometry("900x550")

titulo = tk.Label(
    janela,
    text="ATENDIMENTO",
    font=("Arial", 30, "bold")
)
titulo.pack(pady=25)

senha_atual = tk.Label(
    janela,
    text="Aguardando...",
    font=("Arial", 70, "bold")
)
senha_atual.pack(pady=35)

guiche_atual = tk.Label(
    janela,
    text="",
    font=("Arial", 28)
)
guiche_atual.pack(pady=15)

status = tk.Label(
    janela,
    text="Iniciando...",
    font=("Arial", 14)
)
status.pack(pady=20)


# ==============================================================================
# EXECUÇÃO
# ==============================================================================

thread = threading.Thread(
    target=receber_mensagens,
    daemon=True
)
thread.start()

atualizar_painel()

janela.mainloop()