#!/usr/bin/env python3
"""
AuraDrop Pro v10 - Unified Auto-Compiling Cross-Platform Runner
Features:
- Auto-compiles C++17 native accelerator (libaurafast.so) & C++ server when g++/clang++ is available
- Supports --bg (silent background), --watch (auto-restart watchdog), --stop, --open
- Works on Windows, Linux, macOS, and Android (Termux)
"""

import argparse
import os
import platform
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PID_FILE = ROOT / ".auradrop_bg.pid"
LOG_FILE = ROOT / ".auradrop_bg.log"


def detect_platform() -> str:
    if os.path.exists("/data/data/com.termux/files/usr/bin/bash"):
        return "termux"
    if "windows" in platform.system().lower():
        return "windows"
    return "linux"


def auto_compile_cpp(plat: str) -> None:
    compiler = shutil.which("g++") or shutil.which("clang++")
    if not compiler:
        return
    native_dir = ROOT / "native"
    cpp_src = native_dir / "fast_engine.cpp"
    if not cpp_src.exists():
        return

    lib_name = "aurafast.dll" if plat == "windows" else "libaurafast.so"
    lib_out = native_dir / lib_name
    try:
        if not lib_out.exists() or cpp_src.stat().st_mtime > lib_out.stat().st_mtime:
            subprocess.run([compiler, "-O3", "-shared", "-fPIC", str(cpp_src), "-o", str(lib_out)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for sub in ("termux-phone", "linux-desktop", "windows-desktop"):
                dst = ROOT / sub / "native" / lib_name
                if dst.parent.exists():
                    shutil.copy2(lib_out, dst)
            print(f"[+] Compiled C++17 native engine -> {lib_name}")

        if plat in ("linux", "termux"):
            srv_cpp = native_dir / "aura_cpp_serve.cpp"
            srv_bin = native_dir / "aura_cpp_serve"
            if srv_cpp.exists() and (not srv_bin.exists() or srv_cpp.stat().st_mtime > srv_bin.stat().st_mtime):
                subprocess.run([compiler, "-O3", "-std=c++17", "-pthread", str(srv_cpp), "-o", str(srv_bin)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def resolve_server_script(plat: str) -> Path:
    mapping = {
        "termux": ROOT / "termux-phone" / "server.py",
        "windows": ROOT / "windows-desktop" / "server.py",
        "linux": ROOT / "linux-desktop" / "server.py",
    }
    target = mapping[plat]
    if target.exists():
        return target
    for p in mapping.values():
        if p.exists():
            return p
    raise FileNotFoundError("Could not find server.py")


def main() -> None:
    parser = argparse.ArgumentParser(description="AuraDrop Pro v10 Unified Launcher")
    parser.add_argument("--port", type=int, default=0, help="Server port")
    parser.add_argument("--pin", default="", help="Optional PIN lock")
    parser.add_argument("--bg", action="store_true", help="Run silently in background")
    parser.add_argument("--watch", action="store_true", help="Auto-restart watchdog mode")
    parser.add_argument("--stop", action="store_true", help="Stop background server")
    parser.add_argument("--open", action="store_true", help="Open app window")
    parser.add_argument("--https", action="store_true", help="Enable local HTTPS for phone camera/WebRTC")
    parser.add_argument("--cpp", action="store_true", help="Run pure C++17 native server")
    args = parser.parse_args()

    plat = detect_platform()
    default_port = 8080 if plat == "termux" else (8095 if plat == "windows" else 8090)
    port = args.port or default_port

    if args.stop:
        if PID_FILE.exists():
            try:
                pid = int(PID_FILE.read_text().strip())
                os.kill(pid, signal.SIGTERM)
                print(f"[OK] Stopped AuraDrop server (PID {pid}).")
            except Exception as exc:
                print(f"[!] Could not stop process: {exc}")
            PID_FILE.unlink(missing_ok=True)
        else:
            print("[*] No background PID file found.")
        return

    auto_compile_cpp(plat)
    if args.cpp and (ROOT / "native/aura_cpp_serve").exists():
        cpp_bin = str(ROOT / "native/aura_cpp_serve")
        os.execv(cpp_bin, [cpp_bin, str(port), str(ROOT / "web"), str(Path.home() / "AuraDrop_Shared")])
    server_script = resolve_server_script(plat)
    cmd = [sys.executable, str(server_script), "--port", str(port), "--allow-shell"]
    if args.pin:
        cmd += ["--pin", args.pin]
    if args.https:
        cmd += ["--https"]

    if plat == "termux" and shutil.which("termux-wake-lock"):
        subprocess.Popen(["termux-wake-lock"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if args.bg:
        kwargs = {}
        if os.name == "nt":
            kwargs["creationflags"] = 0x08000000 | 0x00000008
        else:
            kwargs["start_new_session"] = True
        with open(LOG_FILE, "w", encoding="utf-8") as logf:
            proc = subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT, **kwargs)
        PID_FILE.write_text(str(proc.pid), encoding="utf-8")
        print(f"[OK] AuraDrop ({plat}) running in background on port {port} (PID {proc.pid}).")
        return

    if args.open:
        def _open_later():
            time.sleep(0.9)
            url = f"http://127.0.0.1:{port}"
            if plat == "linux":
                for br in ("google-chrome", "chromium", "chromium-browser", "brave-browser"):
                    if shutil.which(br):
                        subprocess.Popen([br, f"--app={url}", "--new-window"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        return
                if shutil.which("xdg-open"):
                    subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif plat == "windows":
                subprocess.Popen(["cmd", "/c", "start", "", url], shell=False)
        threading.Thread(target=_open_later, daemon=True).start()

    if args.watch:
        print(f"[*] Watchdog active for {plat} on port {port}...")
        while True:
            rc = subprocess.call(cmd)
            if rc == 0:
                break
            print(f"[!] Server exited ({rc}), restarting in 1.5s...")
            time.sleep(1.5)
        return

    os.execv(sys.executable, cmd)


if __name__ == "__main__":
    main()
