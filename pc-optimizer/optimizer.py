import argparse
import os
import platform
import shutil
import tempfile
import subprocess
from pathlib import Path

import psutil


def get_system_info():
    cpu_percent = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    return {
        "cpu": cpu_percent,
        "memory_total": memory.total,
        "memory_used": memory.used,
        "memory_percent": memory.percent,
        "disk_total": disk.total,
        "disk_used": disk.used,
        "disk_percent": disk.percent,
    }


def format_bytes(value):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if value < 1024:
            return f"{value:.2f}{unit}"
        value /= 1024
    return f"{value:.2f}PB"


def show_status():
    info = get_system_info()
    print("=== STATUS DO SISTEMA ===")
    print(f"CPU: {info['cpu']}%")
    print(f"Memória: {format_bytes(info['memory_used'])} / {format_bytes(info['memory_total'])} ({info['memory_percent']}%)")
    print(f"Disco: {format_bytes(info['disk_used'])} / {format_bytes(info['disk_total'])} ({info['disk_percent']}%)")
    print("")
    print("Processos que mais consomem memória:")
    heavy = sorted(psutil.process_iter(["pid", "name", "memory_percent"]), key=lambda p: p.info["memory_percent"], reverse=True)[:8]
    for proc in heavy:
        info = proc.info
        print(f"PID={info['pid']} {info['name']} - {info['memory_percent']:.2f}%")


def clean_temp_files():
    temp_dir = Path(tempfile.gettempdir())
    print(f"Limpando arquivos temporários em: {temp_dir}")
    removed_count = 0

    for root, dirs, files in os.walk(temp_dir):
        for name in files:
            try:
                file_path = Path(root) / name
                file_path.unlink()
                removed_count += 1
            except Exception:
                pass
        for name in dirs:
            try:
                dir_path = Path(root) / name
                shutil.rmtree(dir_path)
                removed_count += 1
            except Exception:
                pass

    print(f"Arquivos e pastas removidos: {removed_count}")


def set_high_priority():
    try:
        p = psutil.Process(os.getpid())
        system = platform.system()
        if system == "Windows":
            p.nice(psutil.HIGH_PRIORITY_CLASS)
        else:
            p.nice(-5)
        print("Prioridade do otimizador definida para alta.")
    except Exception as exc:
        print(f"Não foi possível mudar a prioridade: {exc}")


def suggest_improvements():
    print("\n=== SUGESTÕES DE OTIMIZAÇÃO ===")
    print("1. Verifique se há programas em segundo plano não utilizados.")
    print("2. Atualize drivers de vídeo e chipset.")
    print("3. Desative serviços não essenciais no Windows ou macOS.")
    print("4. Use um disco SSD para acelerar leitura e gravação.")
    print("5. Considere aumentar a memória RAM se o uso estiver acima de 80% regularmente.")


def run_diagnostics():
    print("Executando diagnóstico rápido...")
    show_status()
    suggest_improvements()


def is_admin():
    if platform.system() == "Windows":
        try:
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False
    return os.geteuid() == 0


def main():
    parser = argparse.ArgumentParser(description="Otimizador avançado de PC")
    parser.add_argument("--status", action="store_true", help="Mostrar status atual do sistema")
    parser.add_argument("--clean-temp", action="store_true", help="Limpar arquivos temporários")
    parser.add_argument("--set-priority", action="store_true", help="Definir prioridade alta para o otimizador")
    parser.add_argument("--diagnose", action="store_true", help="Executar diagnóstico e sugestões")

    args = parser.parse_args()

    if args.status:
        show_status()
    elif args.clean_temp:
        if not is_admin():
            print("Execute este script como administrador para limpar arquivos temporários de maneira completa.")
        clean_temp_files()
    elif args.set_priority:
        set_high_priority()
    elif args.diagnose:
        run_diagnostics()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
