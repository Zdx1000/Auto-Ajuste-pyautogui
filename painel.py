import contextlib
import io
import logging
import queue
import threading
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from pathlib import Path
import sys
from openpyxl import Workbook

from servidor import (
    ConfigAutomacao,
    executar_ajuste,
    executar_ajuste_mult_UZ,
    executar_matar_UZ,
    obter_config_padrao,
    AutomationControl,
    AutomateClient,
)


class QueueHandler(logging.Handler):
    """Encaminha logs para uma fila para consumo pela UI."""

    def __init__(self, log_queue: queue.Queue[str]) -> None:
        super().__init__()
        self.log_queue = log_queue

    def emit(self, record: logging.LogRecord) -> None:  # noqa: D401
        try:
            msg = self.format(record)
            self.log_queue.put(msg)
        except Exception:  # pragma: no cover - fallback de logging
            self.handleError(record)


class StreamToQueue(io.TextIOBase):
    """Redireciona stdout/stderr para a fila de logs."""

    def __init__(self, log_queue: queue.Queue[str]) -> None:
        super().__init__()
        self.log_queue = log_queue

    def write(self, message: str) -> int:  # noqa: D401
        text = message.strip()
        if text:
            self.log_queue.put(text)
        return len(message)

    def flush(self) -> None:  # noqa: D401
        # Nada a fazer: stdout não é bufferizado nesse uso.
        return None


class PainelAutomacao(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Painel de Automação")
        self.resizable(False, False)
        self._load_icon()

        self.log_queue: queue.Queue[str] = queue.Queue()
        self.logger = logging.getLogger("automacao.painel")
        self.logger.setLevel(logging.INFO)
        self.logger.handlers.clear()
        handler = QueueHandler(self.log_queue)
        handler.setFormatter(logging.Formatter("%(asctime)s - %(message)s", "%H:%M:%S"))
        self.logger.addHandler(handler)
        self.logger.propagate = False

        self._setup_styles()
        self._config_default = obter_config_padrao()
        self._criar_widgets()
        self.running = False
        self.paused = False
        self.control: AutomationControl | None = None
        self.after(100, self._poll_log_queue)

    def _load_icon(self) -> None:
        """Carrega favicon.ico quando disponível."""
        candidates = []
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidates.append(Path(meipass))
        candidates.append(Path(__file__).resolve().parent)

        for base in candidates:
            icon_path = base / "favicon.ico"
            if icon_path.exists():
                try:
                    self.iconbitmap(icon_path.resolve())
                except Exception:
                    pass
                break

    def _setup_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        base_padding = (12, 6)

        style.configure(
            "Start.TButton",
            background="#2e8b57",
            foreground="#ffffff",
            padding=base_padding,
            borderwidth=0,
        )
        style.map(
            "Start.TButton",
            background=[("active", "#3cb371"), ("disabled", "#6b8f71")],
            foreground=[("disabled", "#eeeeee")],
        )

        style.configure(
            "Secondary.TButton",
            background="#3a3a3a",
            foreground="#ffffff",
            padding=base_padding,
            borderwidth=0,
        )
        style.map(
            "Secondary.TButton",
            background=[("active", "#4a4a4a"), ("disabled", "#6c6c6c")],
            foreground=[("disabled", "#dddddd")],
        )

        style.configure(
            "Warning.TButton",
            background="#d9911d",
            foreground="#1e1e1e",
            padding=base_padding,
            borderwidth=0,
        )
        style.map(
            "Warning.TButton",
            background=[("active", "#e6a944"), ("disabled", "#d8b77d")],
            foreground=[("disabled", "#444444")],
        )

        style.configure(
            "Danger.TButton",
            background="#b22222",
            foreground="#ffffff",
            padding=base_padding,
            borderwidth=0,
        )
        style.map(
            "Danger.TButton",
            background=[("active", "#c63a3a"), ("disabled", "#c27777")],
            foreground=[("disabled", "#f0dcdc")],
        )

        self.style = style

    def _criar_widgets(self) -> None:
        frame_principal = ttk.Frame(self, padding=16)
        frame_principal.grid(row=0, column=0, sticky="nsew")

        field_config = [
            ("Usuário", "usuario"),
            ("Senha", "senha"),
            ("Patrimônio", "patrimonio"),
            ("Endereço", "endereco"),
            ("Unitizador", "unitizador"),
            ("Data do ajuste", "data_ajuste"),
            ("Aplicativo", "aplicativo"),
        ]

        self.inputs: dict[str, tk.Variable] = {}
        self.labels: dict[str, ttk.Label] = {}

        for idx, (label_text, attr) in enumerate(field_config):
            lbl = ttk.Label(frame_principal, text=label_text)
            lbl.grid(row=idx, column=0, sticky="w")
            self.labels[attr] = lbl
            var = tk.StringVar(value=getattr(self._config_default, attr))
            entry = ttk.Entry(frame_principal, textvariable=var, width=32)
            entry.grid(row=idx, column=1, sticky="ew", pady=2)
            self.inputs[attr] = var

        extra_row = len(field_config)
        check_frame = ttk.Frame(frame_principal)
        check_frame.grid(row=extra_row, column=0, columnspan=2, sticky="w")

        self.inputs["limpar"] = tk.BooleanVar(value=self._config_default.limpar)
        self.btn_limpar_toggle = ttk.Checkbutton(
            check_frame,
            variable=self.inputs["limpar"],
            text="Limpar? (S/N)",
        )
        self.btn_limpar_toggle.grid(row=0, column=0, padx=(0, 16), sticky="w")

        self.inputs["mult_Uz"] = tk.BooleanVar(value=self._config_default.mult_Uz)
        chk_mult = ttk.Checkbutton(check_frame, variable=self.inputs["mult_Uz"], text="Multi UZ? (S/N)")
        chk_mult.grid(row=0, column=1, sticky="w")

        self.inputs["devolucao"] = tk.BooleanVar(value=self._config_default.devolucao)
        chk_devolucao = ttk.Checkbutton(
            check_frame,
            variable=self.inputs["devolucao"],
            text="Devolução? (S/N)",
            command=self._on_devolucao_toggle,
        )
        chk_devolucao.grid(row=0, column=2, padx=(16, 0), sticky="w")

        frame_principal.columnconfigure(1, weight=1)

        botoes = ttk.Frame(frame_principal)
        botoes.grid(row=extra_row + 1, column=0, columnspan=2, pady=(12, 0), sticky="ew")

        self.btn_executar = ttk.Button(
            botoes,
            text="▶ Executar automação",
            command=self._start_automation,
            style="Start.TButton",
        )
        self.btn_executar.grid(row=0, column=0, padx=(0, 8))

        self.btn_limpar = ttk.Button(
            botoes,
            text="🧹 Limpar log",
            command=self._limpar_log,
            style="Secondary.TButton",
        )
        self.btn_limpar.grid(row=0, column=1)

        self.btn_exportar = ttk.Button(
            botoes,
            text="Exportar log (Excel)",
            command=self._exportar_log_excel,
            style="Secondary.TButton",
        )
        self.btn_exportar.grid(row=0, column=2, padx=(8, 0))

        self.btn_pause = ttk.Button(
            botoes,
            text="⏸ Pausar automação",
            command=self._toggle_pause,
            state=tk.DISABLED,
            style="Warning.TButton",
        )
        self.btn_pause.grid(row=0, column=3, padx=(8, 8))

        self.btn_stop = ttk.Button(
            botoes,
            text="⏹ Parar automação",
            command=self._stop_automation,
            state=tk.DISABLED,
            style="Danger.TButton",
        )
        self.btn_stop.grid(row=0, column=4)

        frame_log = ttk.LabelFrame(self, text="Logs", padding=8)
        frame_log.grid(row=1, column=0, padx=16, pady=(0, 16), sticky="nsew")

        self.text_log = tk.Text(
            frame_log,
            width=80,
            height=20,
            state="disabled",
            wrap="word",
            font=("Consolas", 10),
            background="#1e1e1e",
            foreground="#d4d4d4",
        )
        scroll = ttk.Scrollbar(frame_log, orient="vertical", command=self.text_log.yview)
        self.text_log.configure(yscrollcommand=scroll.set)

        self.text_log.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        frame_log.rowconfigure(0, weight=1)
        frame_log.columnconfigure(0, weight=1)

        self._on_devolucao_toggle()

    def _limpar_log(self) -> None:
        self.text_log.configure(state="normal")
        self.text_log.delete("1.0", tk.END)
        self.text_log.configure(state="disabled")

    @staticmethod
    def _separar_linha_log(linha: str) -> tuple[str, str]:
        if " - " in linha:
            horario, mensagem = linha.split(" - ", 1)
            return horario.strip(), mensagem.strip()
        return "", linha.strip()

    def _exportar_log_excel(self) -> None:
        conteudo = self.text_log.get("1.0", tk.END).strip()
        if not conteudo:
            messagebox.showinfo("Exportar log", "Nao ha logs para exportar.")
            return

        arquivo_padrao = f"log_automacao_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
        caminho = filedialog.asksaveasfilename(
            title="Exportar log para Excel",
            defaultextension=".xlsx",
            filetypes=[("Excel Workbook", "*.xlsx")],
            initialfile=arquivo_padrao,
        )
        if not caminho:
            return

        try:
            workbook = Workbook()
            planilha = workbook.active
            planilha.title = "Logs"
            planilha.append(["Linha", "Horario", "Mensagem"])

            for indice, linha in enumerate(conteudo.splitlines(), start=1):
                horario, mensagem = self._separar_linha_log(linha)
                planilha.append([indice, horario, mensagem])

            planilha.column_dimensions["A"].width = 10
            planilha.column_dimensions["B"].width = 12
            planilha.column_dimensions["C"].width = 120

            workbook.save(caminho)
            self.logger.info("Log exportado para %s", caminho)
            messagebox.showinfo("Exportar log", f"Log exportado com sucesso:\n{caminho}")
        except Exception as exc:  # pragma: no cover - falha de IO/permissao
            self.logger.exception("Falha ao exportar log: %s", exc)
            messagebox.showerror("Exportar log", f"Falha ao exportar log:\n{exc}")

    def _append_log(self, message: str) -> None:
        self.text_log.configure(state="normal")
        self.text_log.insert(tk.END, message + "\n")
        self.text_log.see(tk.END)
        self.text_log.configure(state="disabled")

    def _poll_log_queue(self) -> None:
        try:
            while True:
                message = self.log_queue.get_nowait()
                self._append_log(message)
        except queue.Empty:
            pass
        finally:
            self.after(100, self._poll_log_queue)

    def _on_devolucao_toggle(self) -> None:
        label = self.labels.get("data_ajuste")
        if not label:
            return
        devolucao_ativa = self.inputs["devolucao"].get()
        if devolucao_ativa:
            label.configure(text="UZ sem apanha")
            self.inputs["limpar"].set(False)
            if self.btn_limpar_toggle:
                self.btn_limpar_toggle.configure(state=tk.DISABLED)
        else:
            label.configure(text="Data do ajuste")
            if self.btn_limpar_toggle:
                self.btn_limpar_toggle.configure(state=tk.NORMAL)

    def _start_automation(self) -> None:
        if self.running:
            return

        config = ConfigAutomacao(
            usuario=self.inputs["usuario"].get(),
            senha=self.inputs["senha"].get(),
            patrimonio=self.inputs["patrimonio"].get(),
            endereco=self.inputs["endereco"].get(),
            limpar=self.inputs["limpar"].get(),
            mult_Uz=self.inputs["mult_Uz"].get(),
            devolucao=self.inputs["devolucao"].get(),
            unitizador=self.inputs["unitizador"].get(),
            data_ajuste=self.inputs["data_ajuste"].get(),
            aplicativo=self.inputs["aplicativo"].get(),
        )

        self._limpar_log()
        self.btn_executar.configure(state=tk.DISABLED)
        self.running = True
        self.paused = False
        self.control = AutomationControl()
        self.btn_pause.configure(state=tk.NORMAL, text="⏸ Pausar automação")
        self.btn_stop.configure(state=tk.NORMAL)

        thread = threading.Thread(target=self._run_automation, args=(config, self.control), daemon=True)
        thread.start()

    def _run_automation(self, config: ConfigAutomacao, control: AutomationControl) -> None:
        stream = StreamToQueue(self.log_queue)
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            try:
                if config.devolucao:
                    executor = executar_matar_UZ
                elif config.mult_Uz:
                    executor = executar_ajuste_mult_UZ
                else:
                    executor = executar_ajuste
                sucesso = executor(config, logger=self.logger, control=control)
                if sucesso:
                    self.logger.info("Automação concluída com sucesso.")
                else:
                    self.logger.warning("Automação finalizada com pendências.")
            except Exception as exc:  # pragma: no cover - proteção extra
                self.logger.exception("Erro inesperado durante a automação: %s", exc)
            finally:
                self.after(0, self._automation_finished)

    def _automation_finished(self) -> None:
        self.btn_executar.configure(state=tk.NORMAL)
        self.running = False
        self.paused = False
        self.control = None
        self.btn_pause.configure(state=tk.DISABLED, text="⏸ Pausar automação")
        self.btn_stop.configure(state=tk.DISABLED)

    def _toggle_pause(self) -> None:
        if not self.running or not self.control:
            return

        if not self.paused:
            self.control.pause()
            self.paused = True
            self.btn_pause.configure(text="⏵ Retornar")
            self.logger.info("Automação pausada pelo usuário.")
        else:
            self.control.resume()
            self.paused = False
            self.btn_pause.configure(text="⏸ Pausar automação")
            self.logger.info("Automação retomada pelo usuário.")
            self._focus_application()

    def _stop_automation(self) -> None:
        if not self.running or not self.control:
            return

        self.logger.info("Parada solicitada pelo usuário.")
        self.control.stop()
        self.btn_pause.configure(state=tk.DISABLED, text="⏸ Pausar automação")
        self.btn_stop.configure(state=tk.DISABLED)
        self.paused = False

    def _focus_application(self) -> None:
        app_name = self.inputs["aplicativo"].get()
        try:
            cliente = AutomateClient(app_name)
            if not cliente._focus_app():
                self.logger.warning("Não foi possível focar o aplicativo %s.", app_name)
        except Exception as exc:  # pragma: no cover - proteção adicional
            self.logger.warning("Falha ao tentar focar o aplicativo %s: %s", app_name, exc)


def main() -> None:
    try:
        app = PainelAutomacao()
        app.mainloop()
    except Exception as exc:  # pragma: no cover - inicialização crítica
        messagebox.showerror("Erro", f"Falha ao iniciar o painel: {exc}")


if __name__ == "__main__":
    main()
