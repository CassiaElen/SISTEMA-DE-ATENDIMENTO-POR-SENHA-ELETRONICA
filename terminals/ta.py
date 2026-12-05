
import sys
import tkinter as tk
from tkinter import messagebox

from common import protocol as p


class TA:
    def __init__(self, root: tk.Tk, ta_id: str = "TA1"):
        self.root = root
        self.ta_id = ta_id
        self.root.title(f"SASE - Terminal de Atendimento ({self.ta_id})")
        self.root.minsize(380, 260)

        tk.Label(
            root,
            text=f"Terminal {self.ta_id}",
            font=("Arial", 13, "bold"),
            fg="#555",
        ).pack(pady=(14, 2))

        tk.Label(
            root,
            text="Senha em atendimento",
            font=("Arial", 14),
        ).pack(pady=(2, 6))

        self.lbl_senha = tk.Label(
            root,
            text="---",
            font=("Arial", 44, "bold"),
            fg="#1a5fb4",
        )
        self.lbl_senha.pack(pady=6)

        self.lbl_status = tk.Label(
            root,
            text="Aguardando chamada",
            font=("Arial", 11),
            fg="#333",
        )
        self.lbl_status.pack(pady=(0, 12))

        self.btn_proxima = tk.Button(
            root,
            text="Chamar próxima senha",
            font=("Arial", 15, "bold"),
            width=22,
            height=2,
            command=self.chamar_proxima,
        )
        self.btn_proxima.pack(padx=20, pady=(0, 16))

    def chamar_proxima(self) -> None:
        self.btn_proxima.config(state=tk.DISABLED)
        try:
            resp = p.requisicao({"type": p.PROXIMA_SEA, "ta_id": self.ta_id})
        except ConnectionError as err:
            self.lbl_status.config(text="Falha de conexão com o servidor", fg="#c00")
            messagebox.showerror(
                "Erro de conexão",
                f"Não foi possível comunicar com o servidor.\n{err}",
            )
            return
        finally:
            self.btn_proxima.config(state=tk.NORMAL)

        tipo_resp = resp.get("type")

        if tipo_resp == p.SEA:
            sea = resp.get("sea", "---")
            timestamp = resp.get("timestamp", "")
            self.lbl_senha.config(text=sea)
            if timestamp:
                self.lbl_status.config(text=f"Chamada às {timestamp}", fg="#1e7e34")
            else:
                self.lbl_status.config(text="Senha chamada", fg="#1e7e34")
        elif tipo_resp == p.SEM_SEA:
            self.lbl_senha.config(text="---")
            self.lbl_status.config(text="Não há senhas na fila", fg="#b45309")
        elif tipo_resp == p.ERRO:
            mensagem = resp.get("mensagem", "Erro retornado pelo servidor.")
            self.lbl_status.config(text=f"Erro: {mensagem}", fg="#c00")
            messagebox.showwarning("Erro do servidor", mensagem)
        else:
            self.lbl_status.config(
                text=f"Resposta inesperada do servidor: {resp}",
                fg="#c00",
            )


def obter_ta_id(argv: list[str]) -> str:
    if len(argv) > 1 and argv[1].strip():
        return argv[1].strip()
    return "TA1"


if __name__ == "__main__":
    ta_id = obter_ta_id(sys.argv)
    root = tk.Tk()
    TA(root, ta_id=ta_id)
    root.mainloop()