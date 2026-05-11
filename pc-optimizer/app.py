import os
import platform
import tempfile
import shutil
import subprocess
import threading
from pathlib import Path

import psutil
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

WINDOWS = platform.system() == "Windows"

# Cores personalizadas
COLORS = {
    "bg": "#0f172a",
    "surface": "#1e293b",
    "surface_light": "#334155",
    "accent": "#0ea5e9",
    "accent_hover": "#06b6d4",
    "success": "#10b981",
    "success_hover": "#059669",
    "warning": "#f97316",
    "warning_hover": "#ea580c",
    "danger": "#ef4444",
    "text": "#f1f5f9",
    "text_muted": "#cbd5e1",
    "border": "#475569",
}


def format_bytes(value):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if value < 1024:
            return f"{value:.2f} {unit}"
        value /= 1024
    return f"{value:.2f} PB"


def get_system_info():
    cpu = psutil.cpu_percent(interval=0.5)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return {
        "cpu": cpu,
        "memory_used": memory.used,
        "memory_total": memory.total,
        "memory_percent": memory.percent,
        "disk_used": disk.used,
        "disk_total": disk.total,
        "disk_percent": disk.percent,
    }


def get_system_temperatures():
    if not hasattr(psutil, "sensors_temperatures"):
        return []
    try:
        temps = psutil.sensors_temperatures()
        readings = []
        for sensor, entries in temps.items():
            for entry in entries:
                label = entry.label or sensor
                readings.append((label, entry.current))
        return readings
    except Exception:
        return []


def get_top_processes(limit=6):
    processes = []
    for proc in psutil.process_iter(["pid", "name", "memory_percent", "cpu_percent"]):
        try:
            processes.append(proc.info)
        except Exception:
            pass
    processes.sort(key=lambda proc: proc.get("memory_percent", 0), reverse=True)
    return processes[:limit]


def is_admin():
    if WINDOWS:
        try:
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False
    return os.geteuid() == 0


def clean_directory(path):
    removed = 0
    if not path.exists():
        return removed
    for item in path.iterdir():
        try:
            if item.is_dir():
                shutil.rmtree(item, ignore_errors=True)
                removed += 1
            else:
                item.unlink()
                removed += 1
        except Exception:
            pass
    return removed


def clean_temp_files():
    removed_total = 0
    cleaned_paths = []
    temp_dirs = [Path(tempfile.gettempdir())]

    if WINDOWS:
        windows_temp = Path(os.environ.get("SystemRoot", "C:\\Windows")) / "Temp"
        temp_dirs.append(windows_temp)
        local_temp = Path(os.environ.get("LOCALAPPDATA", "")) / "Temp"
        temp_dirs.append(local_temp)

    for temp_dir in temp_dirs:
        if temp_dir.exists():
            removed = clean_directory(temp_dir)
            if removed:
                removed_total += removed
                cleaned_paths.append(str(temp_dir))

    return removed_total, cleaned_paths


def clear_recycle_bin():
    if not WINDOWS:
        raise RuntimeError("Limpeza da lixeira está disponível apenas no Windows.")
    powershell = [
        "powershell",
        "-NoProfile",
        "-Command",
        "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"
    ]
    subprocess.run(powershell, capture_output=True, text=True)


def set_high_priority():
    process = psutil.Process(os.getpid())
    if WINDOWS:
        process.nice(psutil.HIGH_PRIORITY_CLASS)
    else:
        process.nice(-5)


def set_registry_value(key, name, value, type_="REG_DWORD"):
    if not WINDOWS:
        raise RuntimeError("Registro do Windows só funciona no Windows.")
    command = [
        "reg",
        "add",
        key,
        "/v",
        name,
        "/t",
        type_,
        "/d",
        str(value),
        "/f"
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())


def apply_performance_tweaks():
    if not WINDOWS:
        raise RuntimeError("Otimizações avançadas estão disponíveis apenas no Windows.")
    set_registry_value(r"HKCU\Control Panel\Desktop", "MenuShowDelay", 100, "REG_SZ")
    set_registry_value(r"HKCU\Control Panel\Desktop", "HungAppTimeout", 1000, "REG_SZ")
    set_registry_value(r"HKCU\Control Panel\Desktop", "WaitToKillAppTimeout", 2000, "REG_SZ")
    set_registry_value(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting", 2, "REG_DWORD")
    disable_hibernation()


def disable_hibernation():
    if not WINDOWS:
        raise RuntimeError("Hibernação só pode ser gerenciada no Windows.")
    subprocess.run(["powercfg", "-h", "off"], capture_output=True, text=True)


def remove_bloatware():
    if not WINDOWS:
        raise RuntimeError("Remoção de bloatware só está disponível no Windows.")

    packages = [
        "*Xbox*",
        "*OneDrive*",
        "*Cortana*",
        "*WindowsAlarms*",
        "*Microsoft.BingWeather*",
        "*Microsoft.GetHelp*",
        "*Microsoft.MicrosoftOfficeHub*",
        "*Microsoft.WindowsCalculator*"
    ]

    removed = []
    for package in packages:
        command = [
            "powershell",
            "-NoProfile",
            "-Command",
            f"Get-AppxPackage -AllUsers {package} | Remove-AppxPackage -ErrorAction SilentlyContinue"
        ]
        subprocess.run(command, capture_output=True, text=True)
        removed.append(package)
    return removed


def run_command(command):
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, shell=False)
    stdout, stderr = process.communicate()
    return process.returncode, stdout.strip(), stderr.strip()


def run_sfc():
    if not WINDOWS:
        raise RuntimeError("SFC só funciona no Windows.")
    return run_command(["sfc", "/scannow"])


def run_dism():
    if not WINDOWS:
        raise RuntimeError("DISM só funciona no Windows.")
    return run_command(["dism", "/Online", "/Cleanup-Image", "/RestoreHealth"])


def run_chkdsk():
    if not WINDOWS:
        raise RuntimeError("CHKDSK só funciona no Windows.")
    return run_command(["chkdsk", "/f", "/r"])


def set_transparency(enabled):
    if not WINDOWS:
        raise RuntimeError("Transparência só pode ser configurada no Windows.")
    set_registry_value(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", int(enabled), "REG_DWORD")


def set_animations(enabled):
    if not WINDOWS:
        raise RuntimeError("Animações só podem ser configuradas no Windows.")
    set_registry_value(r"HKCU\Control Panel\Desktop\WindowMetrics", "MinAnimate", int(enabled), "REG_SZ")


def add_context_menu_item():
    if not WINDOWS:
        raise RuntimeError("Menu de contexto só pode ser configurado no Windows.")
    commands = [
        [
            "reg",
            "add",
            r"HKCR\Directory\Background\shell\AbrirNotepadAqui",
            "/v",
            "MUIVerb",
            "/t",
            "REG_SZ",
            "/d",
            "Abrir Notepad Aqui",
            "/f"
        ],
        [
            "reg",
            "add",
            r"HKCR\Directory\Background\shell\AbrirNotepadAqui\command",
            "/ve",
            "/t",
            "REG_SZ",
            "/d",
            "notepad.exe",
            "/f"
        ]
    ]
    for command in commands:
        subprocess.run(command, capture_output=True, text=True)


def run_task(callback, description, success_message=None, error_message=None):
    def worker():
        try:
            result = callback()
            if isinstance(result, tuple) and len(result) == 3:
                returncode, stdout, stderr = result
                if returncode == 0:
                    message = stdout or success_message or f"{description} concluído com sucesso."
                else:
                    raise RuntimeError(stderr or stdout or f"{description} retornou código {returncode}.")
            else:
                message = success_message or f"{description} concluído com sucesso."
            app.after(0, app.append_log, message)
            if success_message:
                app.after(0, messagebox.showinfo, description, success_message)
        except Exception as exc:
            app.after(0, app.append_log, f"Erro em {description}: {exc}")
            if error_message:
                app.after(0, messagebox.showerror, description, f"{error_message}\n{exc}")
            else:
                app.after(0, messagebox.showerror, description, str(exc))

    threading.Thread(target=worker, daemon=True).start()


class CustomButton(tk.Button):
    def __init__(self, parent, text, command, color=COLORS["accent"], **kwargs):
        super().__init__(
            parent,
            text=text,
            command=command,
            font=("Segoe UI", 10, "bold"),
            bg=color,
            fg=COLORS["text"],
            bd=0,
            padx=14,
            pady=10,
            relief="flat",
            cursor="hand2",
            activebackground=color,
            activeforeground=COLORS["text"],
            **kwargs
        )
        self.color = color
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)

    def on_enter(self, event):
        lighter = self.lighten_color(self.color, 20)
        self.config(bg=lighter, activebackground=lighter)

    def on_leave(self, event):
        self.config(bg=self.color, activebackground=self.color)

    @staticmethod
    def lighten_color(color, percent):
        color = color.lstrip("#")
        rgb = tuple(int(color[i:i+2], 16) for i in (0, 2, 4))
        rgb = tuple(min(255, int(c + (255 - c) * percent / 100)) for c in rgb)
        return "#{:02x}{:02x}{:02x}".format(*rgb)


class OptimizerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Otimizador de PC Avançado")
        self.geometry("900x700")
        self.configure(bg=COLORS["bg"])
        self.resizable(True, True)
        self.create_widgets()
        self.update_status()
        self.update_process_list()
        self.update_temperatures()

    def create_widgets(self):
        main_frame = tk.Frame(self, bg=COLORS["bg"])
        main_frame.pack(fill="both", expand=True, padx=0, pady=0)

        header_frame = tk.Frame(main_frame, bg=COLORS["surface"], height=80)
        header_frame.pack(fill="x", padx=0, pady=0)
        header_frame.pack_propagate(False)

        title = tk.Label(
            header_frame,
            text="🖥️ Otimizador de PC Avançado",
            font=("Segoe UI", 26, "bold"),
            fg=COLORS["accent"],
            bg=COLORS["surface"]
        )
        title.pack(pady=(16, 8), padx=20)

        subtitle = tk.Label(
            header_frame,
            text="Ferramentas completas para limpeza, diagnóstico e otimização",
            font=("Segoe UI", 10),
            fg=COLORS["text_muted"],
            bg=COLORS["surface"]
        )
        subtitle.pack(pady=(0, 12), padx=20)

        content_frame = tk.Frame(main_frame, bg=COLORS["bg"])
        content_frame.pack(fill="both", expand=True, padx=12, pady=12)

        notebook = ttk.Notebook(content_frame)
        notebook.pack(fill="both", expand=True)

        self.status_tab = ttk.Frame(notebook)
        self.cleanup_tab = ttk.Frame(notebook)
        self.repair_tab = ttk.Frame(notebook)
        self.tune_tab = ttk.Frame(notebook)
        self.custom_tab = ttk.Frame(notebook)

        notebook.add(self.status_tab, text="📊 Status")
        notebook.add(self.cleanup_tab, text="🧹 Limpeza")
        notebook.add(self.repair_tab, text="🔧 Reparo")
        notebook.add(self.tune_tab, text="⚡ Otimização")
        notebook.add(self.custom_tab, text="🎨 Personalização")

        self.create_status_tab()
        self.create_cleanup_tab()
        self.create_repair_tab()
        self.create_tune_tab()
        self.create_custom_tab()

        log_frame = tk.Frame(main_frame, bg=COLORS["surface"])
        log_frame.pack(fill="x", padx=12, pady=(12, 12))

        log_label = tk.Label(log_frame, text="📋 Log de Atividades", font=("Segoe UI", 11, "bold"), fg=COLORS["accent"], bg=COLORS["surface"])
        log_label.pack(anchor="w", padx=12, pady=(12, 8))

        self.log_box = scrolledtext.ScrolledText(
            log_frame,
            height=6,
            font=("Consolas", 9),
            bg=COLORS["bg"],
            fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            bd=1,
            relief="solid",
            highlightbackground=COLORS["border"]
        )
        self.log_box.pack(fill="x", padx=12, pady=(0, 12))
        self.log_box.insert(tk.END, "✓ Otimizador iniciado. Pronto para ações.\n")
        self.log_box.configure(state="disabled")

    def create_status_tab(self):
        frame = ttk.Frame(self.status_tab, padding=16)
        frame.pack(fill="both", expand=True)

        info_frame = tk.Frame(frame, bg=COLORS["surface"], relief="solid", bd=1)
        info_frame.pack(fill="x", pady=(0, 16))

        header = tk.Label(
            info_frame,
            text="📈 Status do Sistema",
            font=("Segoe UI", 12, "bold"),
            fg=COLORS["accent"],
            bg=COLORS["surface"]
        )
        header.pack(anchor="w", padx=12, pady=(12, 8))

        self.status_label = tk.Label(
            info_frame,
            text="Carregando...",
            justify="left",
            font=("Segoe UI", 11),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            wraplength=500
        )
        self.status_label.pack(fill="x", padx=12, pady=(0, 12))

        temp_frame = tk.Frame(frame, bg=COLORS["surface"], relief="solid", bd=1)
        temp_frame.pack(fill="x", pady=(0, 16))

        temp_header = tk.Label(
            temp_frame,
            text="🌡️ Temperaturas",
            font=("Segoe UI", 12, "bold"),
            fg=COLORS["accent"],
            bg=COLORS["surface"]
        )
        temp_header.pack(anchor="w", padx=12, pady=(12, 8))

        self.temperature_label = tk.Label(
            temp_frame,
            text="Aguardando leitura...",
            justify="left",
            font=("Segoe UI", 11),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            wraplength=500
        )
        self.temperature_label.pack(fill="x", padx=12, pady=(0, 12))

        process_frame = tk.Frame(frame, bg=COLORS["surface"], relief="solid", bd=1)
        process_frame.pack(fill="both", expand=True)

        proc_header = tk.Label(
            process_frame,
            text="🔝 Processos de Maior Uso",
            font=("Segoe UI", 12, "bold"),
            fg=COLORS["accent"],
            bg=COLORS["surface"]
        )
        proc_header.pack(anchor="w", padx=12, pady=(12, 8))

        self.process_text = scrolledtext.ScrolledText(
            process_frame,
            height=10,
            font=("Consolas", 9),
            bg=COLORS["bg"],
            fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            bd=0
        )
        self.process_text.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        button_frame = tk.Frame(frame, bg=COLORS["bg"])
        button_frame.pack(fill="x", pady=(12, 0))

        CustomButton(button_frame, text="🔄 Atualizar Tudo", command=self.on_refresh_all, color=COLORS["accent"]).pack(side="left", padx=(0, 8))
        CustomButton(button_frame, text="🔄 Processos", command=self.update_process_list, color=COLORS["accent"]).pack(side="left")

    def create_cleanup_tab(self):
        frame = ttk.Frame(self.cleanup_tab, padding=16)
        frame.pack(fill="both", expand=True)

        button_frame = tk.Frame(frame, bg=COLORS["bg"])
        button_frame.pack(fill="x", pady=(0, 16))

        CustomButton(button_frame, text="🧹 Limpeza Profunda", command=self.on_deep_clean, color=COLORS["success"]).pack(fill="x", pady=(0, 8))
        CustomButton(button_frame, text="🗑️ Limpar Lixeira", command=self.on_clear_recycle_bin, color=COLORS["warning"]).pack(fill="x", pady=(0, 8))
        CustomButton(button_frame, text="📁 Limpar Temporários", command=self.on_clean_temp, color=COLORS["success"]).pack(fill="x")

        notes_frame = tk.Frame(frame, bg=COLORS["surface"], relief="solid", bd=1, padx=12, pady=12)
        notes_frame.pack(fill="x")

        notes = tk.Label(
            notes_frame,
            text="ℹ️ Os arquivos temporários são limpos de pastas seguras do sistema.\nExecute como administrador para resultados completos.",
            font=("Segoe UI", 10),
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            justify="left"
        )
        notes.pack(anchor="w")

    def create_repair_tab(self):
        frame = ttk.Frame(self.repair_tab, padding=16)
        frame.pack(fill="both", expand=True)

        button_frame = tk.Frame(frame, bg=COLORS["bg"])
        button_frame.pack(fill="x", pady=(0, 16))

        CustomButton(button_frame, text="✓ Verificar SFC", command=self.on_sfc, color=COLORS["warning"]).pack(fill="x", pady=(0, 8))
        CustomButton(button_frame, text="⚙️ Restaurar DISM", command=self.on_dism, color=COLORS["warning"]).pack(fill="x", pady=(0, 8))
        CustomButton(button_frame, text="💾 CHKDSK /f /r", command=self.on_chkdsk, color=COLORS["warning"]).pack(fill="x")

        repair_note_frame = tk.Frame(frame, bg=COLORS["surface"], relief="solid", bd=1, padx=12, pady=12)
        repair_note_frame.pack(fill="x")

        repair_note = tk.Label(
            repair_note_frame,
            text="⚠️ Ferramentas de reparo do Windows.\nExecute como administrador para resultados completos.",
            font=("Segoe UI", 10),
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            justify="left"
        )
        repair_note.pack(anchor="w")

    def create_tune_tab(self):
        frame = ttk.Frame(self.tune_tab, padding=16)
        frame.pack(fill="both", expand=True)

        button_frame = tk.Frame(frame, bg=COLORS["bg"])
        button_frame.pack(fill="x", pady=(0, 16))

        CustomButton(button_frame, text="⚡ Performance Tweaks", command=self.on_apply_performance_tweaks, color=COLORS["danger"]).pack(fill="x", pady=(0, 8))
        CustomButton(button_frame, text="🛌 Desativar Hibernação", command=self.on_disable_hibernation, color=COLORS["danger"]).pack(fill="x", pady=(0, 8))
        CustomButton(button_frame, text="🗑️ Remover Bloatware", command=self.on_remove_bloatware, color=COLORS["danger"]).pack(fill="x")

        tune_note_frame = tk.Frame(frame, bg=COLORS["surface"], relief="solid", bd=1, padx=12, pady=12)
        tune_note_frame.pack(fill="x")

        tune_note = tk.Label(
            tune_note_frame,
            text="🔴 Ajustes seguros de registro e serviços para melhorar responsividade.\nReinicie o Windows após aplicar otimizações.",
            font=("Segoe UI", 10),
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            justify="left"
        )
        tune_note.pack(anchor="w")

    def create_custom_tab(self):
        frame = ttk.Frame(self.custom_tab, padding=16)
        frame.pack(fill="both", expand=True)

        button_frame = tk.Frame(frame, bg=COLORS["bg"])
        button_frame.pack(fill="x", pady=(0, 16))

        CustomButton(button_frame, text="🔆 Alternar Transparência", command=self.on_toggle_transparency, color=COLORS["accent"]).pack(fill="x", pady=(0, 8))
        CustomButton(button_frame, text="✨ Alternar Animações", command=self.on_toggle_animations, color=COLORS["accent"]).pack(fill="x", pady=(0, 8))
        CustomButton(button_frame, text="📌 Menu de Contexto", command=self.on_add_context_menu, color=COLORS["accent"]).pack(fill="x")

        custom_note_frame = tk.Frame(frame, bg=COLORS["surface"], relief="solid", bd=1, padx=12, pady=12)
        custom_note_frame.pack(fill="x")

        custom_note = tk.Label(
            custom_note_frame,
            text="ℹ️ Personalizações do Windows para menu de contexto, transparência e animações.",
            font=("Segoe UI", 10),
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            justify="left"
        )
        custom_note.pack(anchor="w")

    def append_log(self, message):
        self.log_box.configure(state="normal")
        self.log_box.insert(tk.END, f"→ {message}\n")
        self.log_box.see(tk.END)
        self.log_box.configure(state="disabled")

    def update_status(self):
        info = get_system_info()
        status_text = (
            f"CPU:  {info['cpu']:.1f}%\n"
            f"Memória:  {format_bytes(info['memory_used'])} / {format_bytes(info['memory_total'])} ({info['memory_percent']:.1f}%)\n"
            f"Disco:  {format_bytes(info['disk_used'])} / {format_bytes(info['disk_total'])} ({info['disk_percent']:.1f}%)"
        )
        self.status_label.config(text=status_text)
        self.append_log("Status atualizado")

    def update_process_list(self):
        processes = get_top_processes()
        self.process_text.configure(state="normal")
        self.process_text.delete("1.0", tk.END)
        for proc in processes:
            line = f"PID: {proc['pid']} | {proc['name'][:20]:20} | CPU: {proc.get('cpu_percent', 0):>6.1f}% | MEM: {proc.get('memory_percent', 0):>6.1f}%\n"
            self.process_text.insert(tk.END, line)
        self.process_text.configure(state="disabled")
        self.append_log("Processos atualizado")

    def update_temperatures(self):
        temps = get_system_temperatures()
        if temps:
            temp_text = "\n".join([f"{label}: {value:.1f}°C" for label, value in temps])
        else:
            temp_text = "Informações indisponíveis neste sistema"
        self.temperature_label.config(text=temp_text)

    def on_refresh_all(self):
        self.update_status()
        self.update_process_list()
        self.update_temperatures()

    def on_clean_temp(self):
        if not is_admin():
            messagebox.showwarning("Permissão necessária", "Abra como administrador para melhores resultados.")
        removed, paths = clean_temp_files()
        message = f"Limpeza concluída: {removed} itens removidos"
        self.append_log(message)
        messagebox.showinfo("Limpeza de temporários", message)

    def on_deep_clean(self):
        if not is_admin():
            messagebox.showwarning("Permissão necessária", "Para limpeza profunda, abra como administrador.")
        removed, paths = clean_temp_files()
        recycle_message = ""
        try:
            clear_recycle_bin()
            recycle_message = "Lixeira limpa."
        except Exception:
            recycle_message = "Não foi possível limpar lixeira."
        message = f"Limpeza profunda: {removed} itens removidos. {recycle_message}"
        self.append_log(message)
        messagebox.showinfo("Limpeza Profunda", message)

    def on_clear_recycle_bin(self):
        if not WINDOWS:
            messagebox.showwarning("Indisponível", "Apenas no Windows.")
            return
        try:
            clear_recycle_bin()
            self.append_log("Lixeira limpa")
            messagebox.showinfo("Sucesso", "Lixeira limpa com sucesso")
        except Exception as exc:
            self.append_log(f"Erro: {exc}")
            messagebox.showerror("Erro", str(exc))

    def on_apply_performance_tweaks(self):
        if not WINDOWS:
            messagebox.showwarning("Indisponível", "Apenas no Windows.")
            return
        run_task(apply_performance_tweaks, "Performance", success_message="Otimizações aplicadas. Reinicie o Windows.")

    def on_disable_hibernation(self):
        if not WINDOWS:
            messagebox.showwarning("Indisponível", "Apenas no Windows.")
            return
        run_task(disable_hibernation, "Hibernação", success_message="Hibernação desativada.")

    def on_remove_bloatware(self):
        if not WINDOWS:
            messagebox.showwarning("Indisponível", "Apenas no Windows.")
            return
        if not is_admin():
            messagebox.showwarning("Permissão necessária", "Abra como administrador.")
        run_task(remove_bloatware, "Bloatware", success_message="Remoção concluída.")

    def on_sfc(self):
        if not WINDOWS:
            messagebox.showwarning("Indisponível", "Apenas no Windows.")
            return
        run_task(run_sfc, "SFC", success_message="Verificação SFC concluída.")

    def on_dism(self):
        if not WINDOWS:
            messagebox.showwarning("Indisponível", "Apenas no Windows.")
            return
        run_task(run_dism, "DISM", success_message="DISM concluído.")

    def on_chkdsk(self):
        if not WINDOWS:
            messagebox.showwarning("Indisponível", "Apenas no Windows.")
            return
        run_task(run_chkdsk, "CHKDSK", success_message="CHKDSK iniciado.")

    def on_toggle_transparency(self):
        if not WINDOWS:
            messagebox.showwarning("Indisponível", "Apenas no Windows.")
            return
        toggle = messagebox.askyesno("Transparência", "Ativar transparência no Windows?")
        run_task(lambda: set_transparency(toggle), "Transparência", success_message="Configuração aplicada.")

    def on_toggle_animations(self):
        if not WINDOWS:
            messagebox.showwarning("Indisponível", "Apenas no Windows.")
            return
        toggle = messagebox.askyesno("Animações", "Ativar animações no Windows?")
        run_task(lambda: set_animations(toggle), "Animações", success_message="Configuração aplicada.")

    def on_add_context_menu(self):
        if not WINDOWS:
            messagebox.showwarning("Indisponível", "Apenas no Windows.")
            return
        run_task(add_context_menu_item, "Menu", success_message="Item adicionado ao menu de contexto.")


if __name__ == "__main__":
    app = OptimizerApp()
    app.mainloop()



def get_system_info():
    cpu = psutil.cpu_percent(interval=0.5)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return {
        "cpu": cpu,
        "memory_used": memory.used,
        "memory_total": memory.total,
        "memory_percent": memory.percent,
        "disk_used": disk.used,
        "disk_total": disk.total,
        "disk_percent": disk.percent,
    }


def get_system_temperatures():
    if not hasattr(psutil, "sensors_temperatures"):
        return []
    try:
        temps = psutil.sensors_temperatures()
        readings = []
        for sensor, entries in temps.items():
            for entry in entries:
                label = entry.label or sensor
                readings.append((label, entry.current))
        return readings
    except Exception:
        return []


def get_top_processes(limit=6):
    processes = []
    for proc in psutil.process_iter(["pid", "name", "memory_percent", "cpu_percent"]):
        try:
            processes.append(proc.info)
        except Exception:
            pass
    processes.sort(key=lambda proc: proc.get("memory_percent", 0), reverse=True)
    return processes[:limit]


def is_admin():
    if WINDOWS:
        try:
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False
    return os.geteuid() == 0


def clean_directory(path):
    removed = 0
    if not path.exists():
        return removed
    for item in path.iterdir():
        try:
            if item.is_dir():
                shutil.rmtree(item, ignore_errors=True)
                removed += 1
            else:
                item.unlink()
                removed += 1
        except Exception:
            pass
    return removed


def clean_temp_files():
    removed_total = 0
    cleaned_paths = []
    temp_dirs = [Path(tempfile.gettempdir())]

    if WINDOWS:
        windows_temp = Path(os.environ.get("SystemRoot", "C:\\Windows")) / "Temp"
        temp_dirs.append(windows_temp)
        local_temp = Path(os.environ.get("LOCALAPPDATA", "")) / "Temp"
        temp_dirs.append(local_temp)

    for temp_dir in temp_dirs:
        if temp_dir.exists():
            removed = clean_directory(temp_dir)
            if removed:
                removed_total += removed
                cleaned_paths.append(str(temp_dir))

    return removed_total, cleaned_paths


def clear_recycle_bin():
    if not WINDOWS:
        raise RuntimeError("Limpeza da lixeira está disponível apenas no Windows.")
    powershell = [
        "powershell",
        "-NoProfile",
        "-Command",
        "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"
    ]
    subprocess.run(powershell, capture_output=True, text=True)


def set_high_priority():
    process = psutil.Process(os.getpid())
    if WINDOWS:
        process.nice(psutil.HIGH_PRIORITY_CLASS)
    else:
        process.nice(-5)


def set_registry_value(key, name, value, type_="REG_DWORD"):
    if not WINDOWS:
        raise RuntimeError("Registro do Windows só funciona no Windows.")
    command = [
        "reg",
        "add",
        key,
        "/v",
        name,
        "/t",
        type_,
        "/d",
        str(value),
        "/f"
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())


def apply_performance_tweaks():
    if not WINDOWS:
        raise RuntimeError("Otimizações avançadas estão disponíveis apenas no Windows.")
    set_registry_value(r"HKCU\Control Panel\Desktop", "MenuShowDelay", 100, "REG_SZ")
    set_registry_value(r"HKCU\Control Panel\Desktop", "HungAppTimeout", 1000, "REG_SZ")
    set_registry_value(r"HKCU\Control Panel\Desktop", "WaitToKillAppTimeout", 2000, "REG_SZ")
    set_registry_value(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting", 2, "REG_DWORD")
    disable_hibernation()


def disable_hibernation():
    if not WINDOWS:
        raise RuntimeError("Hibernação só pode ser gerenciada no Windows.")
    subprocess.run(["powercfg", "-h", "off"], capture_output=True, text=True)


def remove_bloatware():
    if not WINDOWS:
        raise RuntimeError("Remoção de bloatware só está disponível no Windows.")

    packages = [
        "*Xbox*",
        "*OneDrive*",
        "*Cortana*",
        "*WindowsAlarms*",
        "*Microsoft.BingWeather*",
        "*Microsoft.GetHelp*",
        "*Microsoft.MicrosoftOfficeHub*",
        "*Microsoft.WindowsCalculator*"
    ]

    removed = []
    for package in packages:
        command = [
            "powershell",
            "-NoProfile",
            "-Command",
            f"Get-AppxPackage -AllUsers {package} | Remove-AppxPackage -ErrorAction SilentlyContinue"
        ]
        subprocess.run(command, capture_output=True, text=True)
        removed.append(package)
    return removed


def run_command(command):
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, shell=False)
    stdout, stderr = process.communicate()
    return process.returncode, stdout.strip(), stderr.strip()


def run_sfc():
    if not WINDOWS:
        raise RuntimeError("SFC só funciona no Windows.")
    return run_command(["sfc", "/scannow"])


def run_dism():
    if not WINDOWS:
        raise RuntimeError("DISM só funciona no Windows.")
    return run_command(["dism", "/Online", "/Cleanup-Image", "/RestoreHealth"])


def run_chkdsk():
    if not WINDOWS:
        raise RuntimeError("CHKDSK só funciona no Windows.")
    return run_command(["chkdsk", "/f", "/r"])


def set_transparency(enabled):
    if not WINDOWS:
        raise RuntimeError("Transparência só pode ser configurada no Windows.")
    set_registry_value(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", int(enabled), "REG_DWORD")


def set_animations(enabled):
    if not WINDOWS:
        raise RuntimeError("Animações só podem ser configuradas no Windows.")
    set_registry_value(r"HKCU\Control Panel\Desktop\WindowMetrics", "MinAnimate", int(enabled), "REG_SZ")


def add_context_menu_item():
    if not WINDOWS:
        raise RuntimeError("Menu de contexto só pode ser configurado no Windows.")
    commands = [
        [
            "reg",
            "add",
            r"HKCR\Directory\Background\shell\AbrirNotepadAqui",
            "/v",
            "MUIVerb",
            "/t",
            "REG_SZ",
            "/d",
            "Abrir Notepad Aqui",
            "/f"
        ],
        [
            "reg",
            "add",
            r"HKCR\Directory\Background\shell\AbrirNotepadAqui\command",
            "/ve",
            "/t",
            "REG_SZ",
            "/d",
            "notepad.exe",
            "/f"
        ]
    ]
    for command in commands:
        subprocess.run(command, capture_output=True, text=True)


def run_task(callback, description, success_message=None, error_message=None):
    def worker():
        try:
            result = callback()
            if isinstance(result, tuple) and len(result) == 3:
                returncode, stdout, stderr = result
                if returncode == 0:
                    message = stdout or success_message or f"{description} concluído com sucesso."
                else:
                    raise RuntimeError(stderr or stdout or f"{description} retornou código {returncode}.")
            else:
                message = success_message or f"{description} concluído com sucesso."
            app.after(0, app.append_log, message)
            if success_message:
                app.after(0, messagebox.showinfo, description, success_message)
        except Exception as exc:
            app.after(0, app.append_log, f"Erro em {description}: {exc}")
            if error_message:
                app.after(0, messagebox.showerror, description, f"{error_message}\n{exc}")
            else:
                app.after(0, messagebox.showerror, description, str(exc))

    threading.Thread(target=worker, daemon=True).start()


class OptimizerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Otimizador de PC Avançado")
        self.geometry("760x620")
        self.configure(bg="#111827")
        self.create_widgets()
        self.update_status()
        self.update_process_list()
        self.update_temperatures()

    def create_widgets(self):
        title = tk.Label(self, text="Otimizador de PC Avançado", font=("Segoe UI", 24, "bold"), fg="#f8fafc", bg="#111827")
        title.pack(pady=(12, 8))

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        self.status_tab = ttk.Frame(notebook)
        self.cleanup_tab = ttk.Frame(notebook)
        self.repair_tab = ttk.Frame(notebook)
        self.tune_tab = ttk.Frame(notebook)
        self.custom_tab = ttk.Frame(notebook)

        notebook.add(self.status_tab, text="Status")
        notebook.add(self.cleanup_tab, text="Limpeza")
        notebook.add(self.repair_tab, text="Reparo")
        notebook.add(self.tune_tab, text="Otimização")
        notebook.add(self.custom_tab, text="Personalização")

        self.create_status_tab()
        self.create_cleanup_tab()
        self.create_repair_tab()
        self.create_tune_tab()
        self.create_custom_tab()

        self.log_box = scrolledtext.ScrolledText(self, height=8, font=("Segoe UI", 10), bg="#0f172a", fg="#e2e8f0", insertbackground="#e2e8f0", bd=0)
        self.log_box.pack(fill="both", expand=False, padx=12, pady=(0, 12))
        self.log_box.insert(tk.END, "Log do Otimizador iniciado. Use os botões abaixo para executar ações.\n")
        self.log_box.configure(state="disabled")

    def create_status_tab(self):
        frame = ttk.Frame(self.status_tab, padding=12)
        frame.pack(fill="both", expand=True)

        info_frame = ttk.LabelFrame(frame, text="Status do Sistema", padding=12)
        info_frame.pack(fill="x", pady=(0, 12))

        self.status_label = tk.Label(info_frame, text="Carregando...", justify="left", font=("Segoe UI", 11), bg="#111827", fg="#f8fafc")
        self.status_label.pack(fill="x")

        temp_frame = ttk.LabelFrame(frame, text="Temperaturas", padding=12)
        temp_frame.pack(fill="x", pady=(0, 12))
        self.temperature_label = tk.Label(temp_frame, text="Aguardando leitura...", justify="left", font=("Segoe UI", 11), bg="#111827", fg="#f8fafc")
        self.temperature_label.pack(fill="x")

        process_frame = ttk.LabelFrame(frame, text="Processos de Maior Uso", padding=12)
        process_frame.pack(fill="both", expand=True)
        self.process_text = scrolledtext.ScrolledText(process_frame, height=10, font=("Segoe UI", 10), bg="#0f172a", fg="#e2e8f0", insertbackground="#e2e8f0", bd=0)
        self.process_text.pack(fill="both", expand=True)

        button_frame = ttk.Frame(frame)
        button_frame.pack(fill="x", pady=(12, 0))

        refresh_button = ttk.Button(button_frame, text="Atualizar tudo", command=self.on_refresh_all)
        refresh_button.pack(side="left", padx=(0, 8))

        refresh_procs_button = ttk.Button(button_frame, text="Atualizar processos", command=self.update_process_list)
        refresh_procs_button.pack(side="left")

    def create_cleanup_tab(self):
        frame = ttk.Frame(self.cleanup_tab, padding=12)
        frame.pack(fill="both", expand=True)

        button_frame = ttk.Frame(frame)
        button_frame.pack(fill="x", pady=(0, 12))

        deep_clean = ttk.Button(button_frame, text="Limpeza Profunda", command=self.on_deep_clean)
        deep_clean.pack(side="left", padx=(0, 8))

        recycle_button = ttk.Button(button_frame, text="Limpar Lixeira", command=self.on_clear_recycle_bin)
        recycle_button.pack(side="left", padx=(0, 8))

        temp_button = ttk.Button(button_frame, text="Limpar Temp", command=self.on_clean_temp)
        temp_button.pack(side="left")

        notes = tk.Label(frame, text="Os arquivos temporários e caches são limpos de pastas seguras do sistema.", font=("Segoe UI", 10), bg="#111827", fg="#e2e8f0")
        notes.pack(anchor="w", pady=(12, 0))

    def create_repair_tab(self):
        frame = ttk.Frame(self.repair_tab, padding=12)
        frame.pack(fill="both", expand=True)

        sfc_button = ttk.Button(frame, text="Verificar SFC", command=self.on_sfc)
        sfc_button.pack(fill="x", pady=(0, 8))

        dism_button = ttk.Button(frame, text="Restaurar DISM", command=self.on_dism)
        dism_button.pack(fill="x", pady=(0, 8))

        chkdsk_button = ttk.Button(frame, text="CHKDSK /f /r", command=self.on_chkdsk)
        chkdsk_button.pack(fill="x", pady=(0, 8))

        repair_note = tk.Label(frame, text="Ferramentas de reparo do Windows. Execute como administrador para resultados completos.", font=("Segoe UI", 10), bg="#111827", fg="#e2e8f0")
        repair_note.pack(anchor="w", pady=(12, 0))

    def create_tune_tab(self):
        frame = ttk.Frame(self.tune_tab, padding=12)
        frame.pack(fill="both", expand=True)

        optimize_button = ttk.Button(frame, text="Aplicar otimizações de performance", command=self.on_apply_performance_tweaks)
        optimize_button.pack(fill="x", pady=(0, 8))

        hibernate_button = ttk.Button(frame, text="Desativar hibernação", command=self.on_disable_hibernation)
        hibernate_button.pack(fill="x", pady=(0, 8))

        bloat_button = ttk.Button(frame, text="Remover bloatware" , command=self.on_remove_bloatware)
        bloat_button.pack(fill="x", pady=(0, 8))

        tune_note = tk.Label(frame, text="Ajustes seguros de registro e serviços para melhorar responsividade.", font=("Segoe UI", 10), bg="#111827", fg="#e2e8f0")
        tune_note.pack(anchor="w", pady=(12, 0))

    def create_custom_tab(self):
        frame = ttk.Frame(self.custom_tab, padding=12)
        frame.pack(fill="both", expand=True)

        transparency_button = ttk.Button(frame, text="Alternar Transparência", command=self.on_toggle_transparency)
        transparency_button.pack(fill="x", pady=(0, 8))

        animations_button = ttk.Button(frame, text="Alternar Animações", command=self.on_toggle_animations)
        animations_button.pack(fill="x", pady=(0, 8))

        context_button = ttk.Button(frame, text="Adicionar item ao menu de contexto", command=self.on_add_context_menu)
        context_button.pack(fill="x", pady=(0, 8))

        custom_note = tk.Label(frame, text="Personalizações do Windows para menu de contexto, transparência e animações.", font=("Segoe UI", 10), bg="#111827", fg="#e2e8f0")
        custom_note.pack(anchor="w", pady=(12, 0))

    def append_log(self, message):
        self.log_box.configure(state="normal")
        self.log_box.insert(tk.END, f"{message}\n")
        self.log_box.see(tk.END)
        self.log_box.configure(state="disabled")

    def update_status(self):
        info = get_system_info()
        status_text = (
            f"CPU: {info['cpu']:.1f}%\n"
            f"Memória: {format_bytes(info['memory_used'])} / {format_bytes(info['memory_total'])} ({info['memory_percent']:.1f}%)\n"
            f"Disco: {format_bytes(info['disk_used'])} / {format_bytes(info['disk_total'])} ({info['disk_percent']:.1f}%)\n"
        )
        self.status_label.config(text=status_text)
        self.append_log("Status atualizado.")

    def update_process_list(self):
        processes = get_top_processes()
        self.process_text.configure(state="normal")
        self.process_text.delete("1.0", tk.END)
        for proc in processes:
            line = f"PID: {proc['pid']} | {proc['name']} | CPU: {proc.get('cpu_percent', 0):.1f}% | MEM: {proc.get('memory_percent', 0):.1f}%\n"
            self.process_text.insert(tk.END, line)
        self.process_text.configure(state="disabled")
        self.append_log("Lista de processos atualizada.")

    def update_temperatures(self):
        temps = get_system_temperatures()
        if temps:
            temp_text = "\n".join([f"{label}: {value:.1f}°C" for label, value in temps])
        else:
            temp_text = "Informações de temperatura não disponíveis neste sistema."
        self.temperature_label.config(text=temp_text)

    def on_refresh_all(self):
        self.update_status()
        self.update_process_list()
        self.update_temperatures()

    def on_clean_temp(self):
        if not is_admin():
            messagebox.showwarning("Permissão necessária", "Algumas limpezas funcionam melhor com privilégios de administrador.")
        removed, paths = clean_temp_files()
        message = f"Limpeza concluída: {removed} itens removidos. Diretórios limpos: {', '.join(paths)}"
        self.append_log(message)
        messagebox.showinfo("Limpeza de temporários", message)

    def on_deep_clean(self):
        if not is_admin():
            messagebox.showwarning("Permissão necessária", "Para limpeza profunda, abra o app como administrador.")
        removed, paths = clean_temp_files()
        recycle_message = ""
        try:
            clear_recycle_bin()
            recycle_message = "Lixeira limpa."
        except Exception:
            recycle_message = "Não foi possível limpar a lixeira."
        message = f"Limpeza profunda concluída: {removed} itens removidos. {recycle_message}"
        self.append_log(message)
        messagebox.showinfo("Limpeza Profunda", message)

    def on_clear_recycle_bin(self):
        if not WINDOWS:
            messagebox.showwarning("Função indisponível", "Limpar a lixeira está disponível apenas no Windows.")
            return
        try:
            clear_recycle_bin()
            self.append_log("Lixeira limpa com sucesso.")
            messagebox.showinfo("Lixeira", "Lixeira limpa com sucesso.")
        except Exception as exc:
            self.append_log(f"Falha ao limpar lixeira: {exc}")
            messagebox.showerror("Erro", str(exc))

    def on_set_priority(self):
        try:
            set_high_priority()
            self.append_log("Prioridade do processo definida como alta.")
            messagebox.showinfo("Prioridade", "Prioridade definida como alta.")
        except Exception as exc:
            self.append_log(f"Falha ao definir prioridade: {exc}")
            messagebox.showerror("Erro", str(exc))

    def on_apply_performance_tweaks(self):
        if not WINDOWS:
            messagebox.showwarning("Função indisponível", "Otimizações avançadas estão disponíveis apenas no Windows.")
            return
        run_task(apply_performance_tweaks, "Otimização de performance", success_message="Otimizações aplicadas. Reinicie o Windows para completar as alterações.")

    def on_disable_hibernation(self):
        if not WINDOWS:
            messagebox.showwarning("Função indisponível", "Hibernação só pode ser desativada no Windows.")
            return
        run_task(disable_hibernation, "Desativar hibernação", success_message="Hibernação desativada.")

    def on_remove_bloatware(self):
        if not WINDOWS:
            messagebox.showwarning("Função indisponível", "Remoção de bloatware só funciona no Windows.")
            return
        if not is_admin():
            messagebox.showwarning("Permissão necessária", "Abra o aplicativo como administrador para remover bloatware.")
        run_task(remove_bloatware, "Remoção de bloatware", success_message="Tentativa de remoção de bloatware concluída.")

    def on_sfc(self):
        if not WINDOWS:
            messagebox.showwarning("Função indisponível", "SFC está disponível apenas no Windows.")
            return
        run_task(run_sfc, "Verificação SFC", success_message="SFC concluído. Verifique o log para detalhes.")

    def on_dism(self):
        if not WINDOWS:
            messagebox.showwarning("Função indisponível", "DISM está disponível apenas no Windows.")
            return
        run_task(run_dism, "Restaurar DISM", success_message="DISM concluído. Verifique o log para detalhes.")

    def on_chkdsk(self):
        if not WINDOWS:
            messagebox.showwarning("Função indisponível", "CHKDSK está disponível apenas no Windows.")
            return
        run_task(run_chkdsk, "CHKDSK", success_message="CHKDSK iniciado. Pode solicitar reinicialização.")

    def on_toggle_transparency(self):
        if not WINDOWS:
            messagebox.showwarning("Função indisponível", "Transparência só pode ser configurada no Windows.")
            return
        toggle = messagebox.askyesno("Transparência", "Deseja ativar transparência no Windows? Clique Não para desativar.")
        run_task(lambda: set_transparency(toggle), "Transparência", success_message="Configuração de transparência aplicada.")

    def on_toggle_animations(self):
        if not WINDOWS:
            messagebox.showwarning("Função indisponível", "Animações só podem ser configuradas no Windows.")
            return
        toggle = messagebox.askyesno("Animações", "Deseja ativar animações no Windows? Clique Não para desativar.")
        run_task(lambda: set_animations(toggle), "Animações", success_message="Configuração de animações aplicada.")

    def on_add_context_menu(self):
        if not WINDOWS:
            messagebox.showwarning("Função indisponível", "Menu de contexto só pode ser configurado no Windows.")
            return
        run_task(add_context_menu_item, "Menu de contexto", success_message="Item adicionado ao menu de contexto.")


if __name__ == "__main__":
    app = OptimizerApp()
    app.mainloop()
