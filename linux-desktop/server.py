#!/usr/bin/env python3
"""
AuraDrop Pro v3.0 - Linux Desktop Server, System Control & Termux Bridge
Features:
- Concurrent ThreadingHTTPServer with streaming uploads & Range 206 media playback
- Multi-select ZIP streaming download + One-time/expiring share links (/s/<token>)
- Live LAN Chat & Active Devices Presence
- Linux System Monitor (CPU load, RAM, Disk) & Remote Media/Volume/Lock controls
- Two-Way Folder Sync & Bridge with Termux Phone Server
"""

import argparse
import gzip
import io
import json
import mimetypes
import os
import posixpath
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")
import urllib.parse
import urllib.request
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auradrop_extras as extras


for _ext, _mime in (
    (".mkv", "video/x-matroska"), (".webm", "video/webm"), (".avi", "video/x-msvideo"),
    (".mov", "video/quicktime"), (".flv", "video/x-flv"), (".ts", "video/mp2t"),
    (".m4v", "video/x-m4v"), (".3gp", "video/3gpp"), (".flac", "audio/flac"),
    (".opus", "audio/opus"), (".m4a", "audio/mp4"), (".aac", "audio/aac"), (".webp", "image/webp"),
):
    mimetypes.add_type(_mime, _ext)

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
DEFAULT_SHARE_DIR = Path.home() / "AuraDrop_Shared"
DATA_DIR = BASE_DIR / ".auradrop_data"
CLIPBOARD_FILE = DATA_DIR / "clipboard.json"
CHAT_FILE = DATA_DIR / "chat.json"
CONFIG_FILE = DATA_DIR / "config.json"

MAX_CHUNK = 1024 * 1024
DATA_LOCK = threading.Lock()
STATS_LOCK = threading.Lock()
PEERS_LOCK = threading.Lock()
LINKS_LOCK = threading.Lock()

ACTIVE_PEERS: dict[str, float] = {}
SHARE_LINKS: dict[str, dict] = {}
SERVER_STATS = {
    "started_at": time.time(),
    "total_uploads": 0,
    "total_downloads": 0,
    "bytes_transferred": 0,
    "active_connections": 0,
}


def notify_linux(title: str, message: str) -> None:
    if shutil.which("notify-send"):
        try:
            subprocess.Popen(
                ["notify-send", "-a", "AuraDrop", "-i", "auradrop", title, message],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass


def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def format_size(size_bytes: int | float) -> str:
    val = float(size_bytes)
    if val < 1024:
        return f"{int(val)} B"
    for unit in ("KB", "MB", "GB", "TB"):
        val /= 1024.0
        if val < 1024.0:
            return f"{val:.1f} {unit}"
    return f"{val:.1f} PB"


def get_linux_sys_stats(share_dir: Path) -> dict:
    load1 = os.getloadavg()[0] if hasattr(os, "getloadavg") else 0.0
    cpus = os.cpu_count() or 1
    mem_total = mem_avail = 0
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                mem_total = int(line.split()[1]) * 1024
            elif line.startswith("MemAvailable:"):
                mem_avail = int(line.split()[1]) * 1024
    except Exception:
        pass
    mem_used = max(0, mem_total - mem_avail)
    disk = shutil.disk_usage(share_dir)
    return {
        "hostname": socket.gethostname(),
        "cpu_cores": cpus,
        "load_1m": round(load1, 2),
        "mem_used_human": format_size(mem_used),
        "mem_total_human": format_size(mem_total),
        "mem_pct": round((mem_used / mem_total) * 100, 1) if mem_total else 0,
        "disk_free_human": format_size(disk.free),
        "disk_total_human": format_size(disk.total),
        "uptime_sec": int(time.time() - SERVER_STATS["started_at"]),
    }


def load_json(path: Path, default):
    with DATA_LOCK:
        if not path.exists():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default


def save_json(path: Path, data) -> None:
    with DATA_LOCK:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def safe_resolve(root: Path, rel_path: str) -> Path | None:
    rel_path = urllib.parse.unquote(rel_path or "").lstrip("/")
    norm = posixpath.normpath("/" + rel_path).lstrip("/")
    target = (root / norm).resolve()
    try:
        target.relative_to(root.resolve())
        return target
    except ValueError:
        return None


def unique_path(dest: Path) -> Path:
    if not dest.exists():
        return dest
    stem, suffix, parent = dest.stem, dest.suffix, dest.parent
    counter = 1
    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


class LinuxAuraHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "AuraDrop-Linux/3.0"

    @property
    def share_dir(self) -> Path:
        return self.server.share_dir  # type: ignore[attr-defined]

    @property
    def pin_code(self) -> str | None:
        return self.server.pin_code  # type: ignore[attr-defined]

    def log_message(self, format: str, *args) -> None:
        ts = time.strftime("%H:%M:%S")
        if sys.stdout is not None:
            sys.stdout.write(f"[{ts}] {self.address_string()} - {format % args}\n")
            sys.stdout.flush()

    def _track_peer(self) -> None:
        ip = self.client_address[0]
        now = time.time()
        with PEERS_LOCK:
            ACTIVE_PEERS[ip] = now
            stale = [k for k, v in ACTIVE_PEERS.items() if now - v > 45]
            for k in stale:
                del ACTIVE_PEERS[k]

    def _allow_remote_control(self) -> bool:
        return bool(self.pin_code) or bool(getattr(self.server, "allow_shell", False))

    def _check_auth(self) -> bool:
        if not self.pin_code:
            return True
        auth_header = self.headers.get("X-Aura-Pin", "")
        cookie_header = self.headers.get("Cookie", "")
        query = urllib.parse.urlparse(self.path).query
        pin_param = urllib.parse.parse_qs(query).get("pin", [""])[0]
        if auth_header == self.pin_code or pin_param == self.pin_code:
            return True
        for part in cookie_header.split(";"):
            k, _, v = part.strip().partition("=")
            if k == "aura_pin" and v == self.pin_code:
                return True
        return False

    def _send_json(self, data: dict | list, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        use_gzip = len(body) > 512 and "gzip" in self.headers.get("Accept-Encoding", "")
        if use_gzip:
            body = gzip.compress(body, compresslevel=5)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        if use_gzip:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status: int, message: str) -> None:
        self._send_json({"ok": False, "error": message}, status=status)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Aura-Pin, X-File-Name, X-Target-Dir")
        self.end_headers()

    def do_GET(self) -> None:
        self._track_peer()
        with STATS_LOCK:
            SERVER_STATS["active_connections"] += 1
        try:
            self._handle_get()
        finally:
            with STATS_LOCK:
                SERVER_STATS["active_connections"] = max(0, SERVER_STATS["active_connections"] - 1)

    def _handle_get(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        params = urllib.parse.parse_qs(parsed.query)

        if path in ("/j", "/go"):
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
            return
        if path in ("/", "/index.html"):
            tier = params.get("tier", [""])[0]
            if tier in ("lite", "standard", "pro"):
                tp = WEB_DIR / "tiers" / f"{tier}.html"
                if tp.is_file():
                    return self._serve_static(tp)
            return self._serve_static(WEB_DIR / "index.html")
        if path == "/guest":
            return self._serve_static(WEB_DIR / "guest.html")
        if path == "/games":
            return self._serve_static(WEB_DIR / "games.html")
        if path == "/api/games/scores":
            return self._send_json({"ok": True, "scores": extras.get_game_scores()})
        if path == "/downloads":
            return self._serve_static(WEB_DIR / "downloads.html")
        if path.startswith("/api/bundle/"):
            bname = os.path.basename(path)
            proj_root = Path(__file__).resolve().parent.parent
            folder_map = {"termux.zip": "termux-phone", "linux.zip": "linux-desktop", "windows.zip": "windows-desktop"}
            if bname in folder_map and (proj_root / folder_map[bname]).is_dir():
                return self._serve_zip_paths([proj_root / folder_map[bname]], bname)
            if bname == "all.zip" and proj_root.is_dir():
                return self._serve_zip_paths([proj_root], "AuraDrop-Pro-AllDevices.zip")
            return self.send_error(404, "Bundle not found")
        if path == "/api/termux-kit.zip":
            return self._serve_static(WEB_DIR / "assets/termux-kit.zip")
        if path == "/api/auradrop.py":
            ap = Path(__file__).resolve().parent.parent / "auradrop.py"
            return self._serve_static(ap if ap.exists() else Path(__file__).resolve())
        if path == "/api/qr.svg":
            qtext = params.get("text", [f"http://{get_local_ip()}:{self.server.server_port}/j"])[0]
            svg = extras.generate_qr_svg(qtext).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(svg)))
            self.end_headers()
            self.wfile.write(svg)
            return
        if path == "/api/rtc/peers":
            return self._send_json({"ok": True, "peers": extras.rtc_list_peers()})
        if path == "/api/ping":
            return self._send_json({"ok": True, "ts": time.time()})
        if path == "/api/stream/list":
            return self._send_json({"ok": True, "streams": extras.list_active_streams()})
        if path == "/api/stream/status":
            return self._send_json({"ok": True, **extras.get_stream_status()})
        if path == "/api/stream/mjpeg":
            return self._serve_mjpeg_stream(params.get("id", ["main"])[0])
        if path == "/api/events":
            return self._serve_sse()
        if path.startswith("/assets/") or path.startswith("/tiers/") or path in ("/styles.css", "/app.js", "/manifest.json", "/sw.js", "/worker.js"):
            target = safe_resolve(WEB_DIR, path.lstrip("/"))
            if target and target.is_file():
                return self._serve_static(target)
            return self.send_error(404, "Asset not found")

        if path.startswith("/s/"):
            token = path[3:].strip("/")
            with LINKS_LOCK:
                info = SHARE_LINKS.get(token)
                if not info:
                    return self.send_error(404, "Share link expired or invalid")
                if info["expires_at"] and time.time() > info["expires_at"]:
                    del SHARE_LINKS[token]
                    return self.send_error(410, "Share link expired")
                if info["max_downloads"] and info["downloads"] >= info["max_downloads"]:
                    del SHARE_LINKS[token]
                    return self.send_error(410, "Download limit reached")
                info["downloads"] += 1
                rel = info["path"]
            target = safe_resolve(self.share_dir, rel)
            if not target or not target.is_file():
                return self.send_error(404, "Shared file missing")
            return self._serve_file_range(target, force_download=True)

        if path == "/api/info":
            cfg = load_json(CONFIG_FILE, {"termux_url": ""})
            with PEERS_LOCK:
                peers = list(ACTIVE_PEERS.keys())
            return self._send_json({
                "ok": True,
                "device": socket.gethostname(),
                "platform": "linux-desktop",
                "ip": get_local_ip(),
                "custom_domain": load_json(DATA_DIR / "domain.json", {"domain": getattr(self.server, "custom_domain", "wse.monaim")}).get("domain", "wse.monaim"),
                "port": self.server.server_port,
                "share_dir": str(self.share_dir),
                "termux_url": cfg.get("termux_url", ""),
                "pin_required": bool(self.pin_code),
                "recommended_tier": extras.detect_recommended_tier(),
                "cpp_accelerated": extras.CPP_ACCELERATED,
                "authenticated": self._check_auth(),
                "peers": peers,
                "peer_count": len(peers),
                "sys": get_linux_sys_stats(self.share_dir),
                "stats": {
                    **SERVER_STATS,
                    "transferred_human": format_size(SERVER_STATS["bytes_transferred"]),
                },
            })

        if not self._check_auth():
            return self._send_error_json(401, "PIN required")

        if path == "/api/files/duplicates":
            return self._send_json({"ok": True, "groups": extras.find_duplicate_files(self.share_dir)})
        if path == "/api/files":
            rel_dir = params.get("dir", [""])[0]
            target_dir = safe_resolve(self.share_dir, rel_dir)
            if not target_dir or not target_dir.is_dir():
                return self._send_error_json(404, "Directory not found")
            items = []
            for entry in sorted(target_dir.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
                if entry.name.startswith("."):
                    continue
                stat = entry.stat()
                rel = entry.relative_to(self.share_dir).as_posix()
                mime, _ = mimetypes.guess_type(entry.name)
                items.append({
                    "name": entry.name,
                    "path": rel,
                    "is_dir": entry.is_dir(),
                    "size": 0 if entry.is_dir() else stat.st_size,
                    "size_human": "—" if entry.is_dir() else format_size(stat.st_size),
                    "modified": stat.st_mtime,
                    "mime": "inode/directory" if entry.is_dir() else (mime or "application/octet-stream"),
                })
            return self._send_json({
                "ok": True,
                "dir": target_dir.relative_to(self.share_dir).as_posix() if target_dir != self.share_dir else "",
                "items": items,
            })

        if path == "/api/video/stream":
            target = safe_resolve(self.share_dir, params.get("path", [""])[0])
            if not target or not target.is_file():
                return self._send_error_json(404, "Video not found")
            return self._serve_video_stream(target)
        if path == "/api/download":
            rel_file = params.get("path", [""])[0]
            download_mode = params.get("download", ["1"])[0] == "1"
            target = safe_resolve(self.share_dir, rel_file)
            if not target or not target.exists():
                return self._send_error_json(404, "File not found")
            if target.is_dir():
                return self._serve_zip_paths([target], f"{target.name}.zip")
            with STATS_LOCK:
                SERVER_STATS["total_downloads"] += 1
            return self._serve_file_range(target, force_download=download_mode)

        if path == "/api/clipboard":
            return self._send_json({"ok": True, "items": load_json(CLIPBOARD_FILE, [])})

        if path == "/api/watch":
            return self._send_json({"ok": True, "watch": extras.get_watch_state()})
        if path == "/api/autopilot":
            return self._send_json({"ok": True, **extras.get_autopilot()})
        if path == "/api/chat":
            return self._send_json({"ok": True, "messages": load_json(CHAT_FILE, [])})

        if path == "/api/system/stats":
            return self._send_json({"ok": True, "sys": get_linux_sys_stats(self.share_dir)})

        if path == "/api/bridge/discover":
            return self._send_json({"ok": True, "peers": extras.discover_lan_peers()})
        if path == "/api/bridge/list":
            remote = params.get("remote", [""])[0].rstrip("/")
            rdir = params.get("dir", [""])[0]
            pin = params.get("pin", [""])[0]
            if not remote:
                return self._send_error_json(400, "Remote Termux URL is required")
            try:
                url = f"{remote}/api/files?dir={urllib.parse.quote(rdir)}"
                req = urllib.request.Request(url, headers={"X-Aura-Pin": pin} if pin else {})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    return self._send_json(json.loads(resp.read().decode("utf-8")))
            except Exception as exc:
                return self._send_error_json(502, f"Cannot reach Termux server: {exc}")

        self.send_error(404, "Not found")

    def do_POST(self) -> None:
        self._track_peer()
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/guest/upload":
            return self._handle_guest_upload()
        if path == "/api/auth":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 4096)).decode("utf-8"))
            pin = str(data.get("pin", ""))
            if not self.pin_code or pin == self.pin_code:
                body = json.dumps({"ok": True}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Set-Cookie", f"aura_pin={pin}; Path=/; SameSite=Lax")
                self.end_headers()
                self.wfile.write(body)
                return
            return self._send_error_json(403, "Incorrect PIN")

        if not self._check_auth():
            return self._send_error_json(401, "PIN required")

        if path == "/api/watch":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 8192)).decode("utf-8"))
            w = extras.set_watch_state(data)
            extras.publish_event("watch", w)
            return self._send_json({"ok": True, "watch": w})
        if path == "/api/rtc/signal":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 65536)).decode("utf-8"))
            return self._send_json(extras.rtc_handle_signal(data))
        if path == "/api/games/score":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 4096)).decode("utf-8"))
            return self._send_json({"ok": True, "scores": extras.add_game_score(str(data.get("player", "Player")), int(data.get("score", 0)))})
        if path == "/api/translate":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 16384)).decode("utf-8"))
            return self._send_json({"ok": True, "result": extras.offline_translate(str(data.get("text", "")))})
        if path == "/api/config/domain":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 2048)).decode("utf-8"))
            dom = re.sub(r"[^a-zA-Z0-9.-]", "", str(data.get("domain", "wse.monaim")).strip()) or "wse.monaim"
            save_json(DATA_DIR / "domain.json", {"domain": dom})
            return self._send_json({"ok": True, "domain": dom})
        if path == "/api/stream/frame":
            params = urllib.parse.parse_qs(parsed.query)
            sid = params.get("id", ["main"])[0]
            sname = params.get("name", ["Broadcaster"])[0]
            length = int(self.headers.get("Content-Length", "0"))
            frame = self.rfile.read(min(length, 5 * 1024 * 1024))
            seq = extras.push_named_stream_frame(sid, sname, frame)
            return self._send_json({"ok": True, "seq": seq, "id": sid})
        if path == "/api/stream/stop":
            params = urllib.parse.parse_qs(parsed.query)
            extras.stop_named_stream(params.get("id", ["main"])[0])
            return self._send_json({"ok": True})
        if path == "/api/ocr":
            return self._handle_ocr()
        if path == "/api/autopilot":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 4096)).decode("utf-8"))
            return self._send_json({"ok": True, **extras.set_autopilot(data)})
        if path == "/api/pty/start":
            if not self._allow_remote_control():
                return self._send_error_json(403, "Protected: set --pin or --allow-shell to enable")
            return self._send_json(extras.pty_start(str(self.share_dir)))
        if path == "/api/pty/input":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 16384)).decode("utf-8"))
            return self._send_json(extras.pty_write(str(data.get("data", ""))))
        if path == "/api/pty/stop":
            return self._send_json(extras.pty_stop())
        if path == "/api/pty/open_gui":
            return self._send_json(extras.open_native_terminal_gui(str(self.share_dir)))
        if path == "/api/terminal":
            if not self._allow_remote_control():
                return self._send_error_json(403, "Protected: set --pin or --allow-shell to enable")
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 8192)).decode("utf-8"))
            return self._send_json(extras.run_terminal_cmd(str(data.get("cmd", "")), str(data.get("cwd", ""))))
        if path == "/api/vault/encrypt":
            return self._handle_vault_encrypt()
        if path == "/api/vault/decrypt":
            return self._handle_vault_decrypt()
        if path == "/api/rename":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 8192)).decode("utf-8"))
            target = safe_resolve(self.share_dir, str(data.get("path", "")))
            new_name = os.path.basename(str(data.get("new_name", "")).strip())
            if not target or target == self.share_dir or not target.exists() or not new_name:
                return self._send_error_json(400, "Invalid rename request")
            dest = unique_path(target.parent / new_name)
            target.rename(dest)
            extras.publish_event("files")
            return self._send_json({"ok": True, "name": dest.name})
        if path == "/api/upload/chunk":
            return self._handle_chunk_upload(parsed.query)
        if path == "/api/save-text":
            if not self._allow_remote_control():
                return self._send_error_json(403, "Protected: set --pin or --allow-shell to enable")
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 512 * 1024)).decode("utf-8"))
            target = safe_resolve(self.share_dir, str(data.get("path", "")))
            if not target or not target.is_file():
                return self._send_error_json(404, "File not found")
            target.write_text(str(data.get("content", "")), encoding="utf-8")
            return self._send_json({"ok": True})
        if path == "/api/upload":
            return self._handle_raw_upload(parsed.query)

        if path == "/api/zip":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 65536)).decode("utf-8"))
            resolved = [t for p in data.get("paths", []) if (t := safe_resolve(self.share_dir, p)) and t.exists()]
            if not resolved:
                return self._send_error_json(400, "No valid files selected")
            return self._serve_zip_paths(resolved, "AuraDrop-Bundle.zip")

        if path == "/api/share-link":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 8192)).decode("utf-8"))
            rel = str(data.get("path", ""))
            target = safe_resolve(self.share_dir, rel)
            if not target or not target.is_file():
                return self._send_error_json(404, "File not found")
            ttl_min = int(data.get("ttl_minutes", 60))
            max_dl = int(data.get("max_downloads", 0))
            token = secrets.token_urlsafe(6)
            with LINKS_LOCK:
                SHARE_LINKS[token] = {
                    "path": rel,
                    "expires_at": time.time() + ttl_min * 60 if ttl_min > 0 else 0,
                    "max_downloads": max_dl,
                    "downloads": 0,
                }
            return self._send_json({
                "ok": True,
                "token": token,
                "url": f"http://{get_local_ip()}:{self.server.server_port}/s/{token}",
            })

        if path == "/api/files/organize":
            res = extras.organize_folder(self.share_dir)
            extras.publish_event("files")
            return self._send_json(res)
        if path == "/api/file/verify":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 8192)).decode("utf-8"))
            target = safe_resolve(self.share_dir, str(data.get("path", "")))
            if not target or not target.is_file():
                return self._send_error_json(404, "File not found")
            return self._send_json(extras.verify_file_integrity(target))
        if path == "/api/mkdir":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 8192)).decode("utf-8"))
            parent_rel = data.get("dir", "")
            folder_name = os.path.basename(str(data.get("name", "")).strip())
            if not folder_name or folder_name in (".", ".."):
                return self._send_error_json(400, "Invalid folder name")
            parent_dir = safe_resolve(self.share_dir, parent_rel)
            if not parent_dir or not parent_dir.is_dir():
                return self._send_error_json(404, "Parent folder not found")
            (parent_dir / folder_name).mkdir(parents=True, exist_ok=True)
            return self._send_json({"ok": True, "name": folder_name})

        if path == "/api/clipboard":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 65536)).decode("utf-8"))
            text = str(data.get("text", "")).strip()
            sender = str(data.get("sender", socket.gethostname())).strip()[:40]
            if not text:
                return self._send_error_json(400, "Empty text")
            items = load_json(CLIPBOARD_FILE, [])
            items.append({
                "id": int(time.time() * 1000),
                "text": text,
                "sender": sender,
                "time": time.strftime("%H:%M"),
            })
            save_json(CLIPBOARD_FILE, items[-50:])
            extras.publish_event("clipboard")
            return self._send_json({"ok": True, "items": items[-50:]})

        if path == "/api/chat":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 65536)).decode("utf-8"))
            text = str(data.get("text", "")).strip()
            sender = str(data.get("sender", socket.gethostname())).strip()[:40]
            if not text:
                return self._send_error_json(400, "Empty message")
            msgs = load_json(CHAT_FILE, [])
            msgs.append({
                "id": int(time.time() * 1000),
                "text": text,
                "sender": sender,
                "ip": self.client_address[0],
                "reply": str(data.get("reply", ""))[:120],
                "time": time.strftime("%H:%M"),
            })
            save_json(CHAT_FILE, msgs[-100:])
            extras.publish_event("chat")
            return self._send_json({"ok": True, "messages": msgs[-100:]})

        if path == "/api/system/control":
            if not self._allow_remote_control():
                return self._send_error_json(403, "Protected: set --pin or --allow-shell to enable")
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 4096)).decode("utf-8"))
            action = str(data.get("action", ""))
            if action == "vol_up" and shutil.which("pactl"):
                subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+5%"])
            elif action == "vol_down" and shutil.which("pactl"):
                subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-5%"])
            elif action == "vol_mute" and shutil.which("pactl"):
                subprocess.Popen(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"])
            elif action == "media_play" and shutil.which("playerctl"):
                subprocess.Popen(["playerctl", "play-pause"])
            elif action == "media_next" and shutil.which("playerctl"):
                subprocess.Popen(["playerctl", "next"])
            elif action == "media_prev" and shutil.which("playerctl"):
                subprocess.Popen(["playerctl", "previous"])
            elif action == "lock" and shutil.which("loginctl"):
                subprocess.Popen(["loginctl", "lock-session"])
            elif action == "notify":
                notify_linux("AuraDrop Remote", str(data.get("message", "Ping from Phone!"))[:140])
            return self._send_json({"ok": True, "action": action})

        if path == "/api/bridge/config":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 4096)).decode("utf-8"))
            cfg = load_json(CONFIG_FILE, {})
            cfg["termux_url"] = str(data.get("termux_url", "")).strip().rstrip("/")
            save_json(CONFIG_FILE, cfg)
            return self._send_json({"ok": True, "termux_url": cfg["termux_url"]})

        if path == "/api/bridge/pull":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 8192)).decode("utf-8"))
            remote = str(data.get("remote", "")).rstrip("/")
            remote_path = str(data.get("path", ""))
            pin = str(data.get("pin", ""))
            if not remote or not remote_path:
                return self._send_error_json(400, "Missing remote URL or path")
            try:
                url = f"{remote}/api/download?path={urllib.parse.quote(remote_path)}&download=1"
                req = urllib.request.Request(url, headers={"X-Aura-Pin": pin} if pin else {})
                filename = os.path.basename(remote_path) or "pulled_file"
                dest = unique_path(self.share_dir / filename)
                with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as out:
                    shutil.copyfileobj(resp, out, MAX_CHUNK)
                notify_linux("AuraDrop", f"Pulled from Phone: {dest.name}")
                return self._send_json({"ok": True, "name": dest.name})
            except Exception as exc:
                return self._send_error_json(502, f"Pull failed: {exc}")

        if path == "/api/bridge/push":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 8192)).decode("utf-8"))
            remote = str(data.get("remote", "")).rstrip("/")
            local_rel = str(data.get("path", ""))
            pin = str(data.get("pin", ""))
            target = safe_resolve(self.share_dir, local_rel)
            if not target or not target.is_file():
                return self._send_error_json(404, "Local file not found")
            try:
                url = f"{remote}/api/upload"
                headers = {
                    "X-File-Name": urllib.parse.quote(target.name),
                    "Content-Length": str(target.stat().st_size),
                    "Content-Type": "application/octet-stream",
                }
                if pin:
                    headers["X-Aura-Pin"] = pin
                with open(target, "rb") as f:
                    req = urllib.request.Request(url, data=f, headers=headers, method="POST")
                    with urllib.request.urlopen(req, timeout=120) as resp:
                        res = json.loads(resp.read().decode("utf-8"))
                notify_linux("AuraDrop", f"Sent to Phone: {target.name}")
                return self._send_json(res)
            except Exception as exc:
                return self._send_error_json(502, f"Push failed: {exc}")

        if path == "/api/bridge/sync":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(min(length, 8192)).decode("utf-8"))
            remote = str(data.get("remote", "")).rstrip("/")
            pin = str(data.get("pin", ""))
            if not remote:
                return self._send_error_json(400, "Remote URL required")
            try:
                req = urllib.request.Request(f"{remote}/api/files", headers={"X-Aura-Pin": pin} if pin else {})
                with urllib.request.urlopen(req, timeout=6) as resp:
                    r_items = json.loads(resp.read().decode("utf-8")).get("items", [])
                remote_files = {i["name"]: i for i in r_items if not i["is_dir"]}
                local_files = {p.name: p for p in self.share_dir.iterdir() if p.is_file() and not p.name.startswith(".")}
                pulled = pushed = 0
                for name, info in remote_files.items():
                    if name not in local_files:
                        dl_url = f"{remote}/api/download?path={urllib.parse.quote(info['path'])}&download=1"
                        r_req = urllib.request.Request(dl_url, headers={"X-Aura-Pin": pin} if pin else {})
                        with urllib.request.urlopen(r_req, timeout=60) as r_resp, open(self.share_dir / name, "wb") as out:
                            shutil.copyfileobj(r_resp, out, MAX_CHUNK)
                        pulled += 1
                for name, l_path in local_files.items():
                    if name not in remote_files:
                        hdrs = {"X-File-Name": urllib.parse.quote(name), "Content-Length": str(l_path.stat().st_size), "Content-Type": "application/octet-stream"}
                        if pin:
                            hdrs["X-Aura-Pin"] = pin
                        with open(l_path, "rb") as f:
                            urllib.request.urlopen(urllib.request.Request(f"{remote}/api/upload", data=f, headers=hdrs, method="POST"), timeout=60)
                        pushed += 1
                notify_linux("AuraDrop Sync", f"Synced: {pulled} pulled, {pushed} pushed")
                return self._send_json({"ok": True, "pulled": pulled, "pushed": pushed})
            except Exception as exc:
                return self._send_error_json(502, f"Sync failed: {exc}")

        self.send_error(404, "Not found")

    def do_DELETE(self) -> None:
        if not self._check_auth():
            return self._send_error_json(401, "PIN required")
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        if parsed.path == "/api/files":
            rel_path = params.get("path", [""])[0]
            target = safe_resolve(self.share_dir, rel_path)
            if not target or target == self.share_dir or not target.exists():
                return self._send_error_json(404, "Item not found")
            if target.is_dir():
                shutil.rmtree(target)
            else:
                target.unlink()
            return self._send_json({"ok": True})

        if parsed.path == "/api/chat":
            save_json(CHAT_FILE, [])
            extras.publish_event("chat")
            return self._send_json({"ok": True})
        if parsed.path == "/api/clipboard":
            item_id = params.get("id", [""])[0]
            items = [i for i in load_json(CLIPBOARD_FILE, []) if str(i.get("id")) != item_id]
            save_json(CLIPBOARD_FILE, items)
            return self._send_json({"ok": True, "items": items})

        self.send_error(404, "Not found")

    def _handle_guest_upload(self) -> None:
        raw_name = self.headers.get("X-File-Name", "guest_file.bin")
        filename = os.path.basename(urllib.parse.unquote(raw_name)) or f"guest_{int(time.time())}.bin"
        content_length = int(self.headers.get("Content-Length", "0"))
        guest_dir = self.share_dir / "Guest_Uploads"
        guest_dir.mkdir(parents=True, exist_ok=True)
        dest = unique_path(guest_dir / filename)
        remaining = content_length
        with open(dest, "wb") as f:
            while remaining > 0:
                chunk = self.rfile.read(min(MAX_CHUNK, remaining))
                if not chunk:
                    break
                f.write(chunk)
                remaining -= len(chunk)
        return self._send_json({"ok": True, "name": dest.name})

    def _handle_ocr(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        data = json.loads(self.rfile.read(min(length, 16384)).decode("utf-8"))
        rel = str(data.get("path", ""))
        target = safe_resolve(self.share_dir, rel)
        if not target or not target.is_file():
            return self._send_error_json(404, "Image not found")
        ok, text = extras.run_ocr(target)
        if not ok:
            return self._send_error_json(400, text)
        if data.get("to_clipboard") and text:
            items = load_json(CLIPBOARD_FILE, [])
            items.append({"id": int(time.time() * 1000), "text": text, "sender": "OCR", "time": time.strftime("%H:%M")})
            save_json(CLIPBOARD_FILE, items[-50:])
        return self._send_json({"ok": True, "text": text})

    def _handle_vault_encrypt(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        data = json.loads(self.rfile.read(min(length, 8192)).decode("utf-8"))
        rel = str(data.get("path", ""))
        pw = str(data.get("password", ""))
        if not pw:
            return self._send_error_json(400, "Password required")
        target = safe_resolve(self.share_dir, rel)
        if not target or not target.is_file():
            return self._send_error_json(404, "File not found")
        vault_dir = self.share_dir / "Vault"
        vault_dir.mkdir(parents=True, exist_ok=True)
        enc_bytes = extras.vault_encrypt_bytes(target.read_bytes(), pw)
        dest = unique_path(vault_dir / f"{target.name}.auravault")
        dest.write_bytes(enc_bytes)
        return self._send_json({"ok": True, "name": dest.name, "path": dest.relative_to(self.share_dir).as_posix()})

    def _handle_vault_decrypt(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        data = json.loads(self.rfile.read(min(length, 8192)).decode("utf-8"))
        rel = str(data.get("path", ""))
        pw = str(data.get("password", ""))
        if not pw:
            return self._send_error_json(400, "Password required")
        target = safe_resolve(self.share_dir, rel)
        if not target or not target.is_file():
            return self._send_error_json(404, "Vault file not found")
        plain = extras.vault_decrypt_bytes(target.read_bytes(), pw)
        if plain is None:
            return self._send_error_json(403, "Wrong Vault password or corrupted file")
        orig_name = target.name[:-10] if target.name.endswith(".auravault") else f"decrypted_{target.name}"
        dest = unique_path(self.share_dir / orig_name)
        dest.write_bytes(plain)
        return self._send_json({"ok": True, "name": dest.name, "path": dest.relative_to(self.share_dir).as_posix()})

    def _serve_sse(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        seq = 0
        try:
            self.wfile.write(b"event: connected\ndata: {}\n\n")
            self.wfile.flush()
            while True:
                ev = extras.wait_next_event(seq, timeout=15.0)
                if ev:
                    seq = ev["seq"]
                    payload = json.dumps(ev, ensure_ascii=False).encode("utf-8")
                    self.wfile.write(b"event: update\ndata: " + payload + b"\n\n")
                else:
                    self.wfile.write(b": keepalive\n\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _serve_mjpeg_stream(self, stream_id: str = "main") -> None:
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=auraframe")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        last_seq = -1
        while True:
            with extras.STREAMS_COND:
                st = extras.STREAMS.get(stream_id)
                if not st:
                    if last_seq >= 0:
                        break
                    extras.STREAMS_COND.wait(timeout=2.0)
                    continue
                if st["seq"] == last_seq:
                    extras.STREAMS_COND.wait(timeout=2.0)
                st = extras.STREAMS.get(stream_id)
                if not st or not st["frame"]:
                    continue
                frame = st["frame"]
                last_seq = st["seq"]
            try:
                self.wfile.write(b"--auraframe\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(frame)).encode() + b"\r\n\r\n" + frame + b"\r\n")
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                break

    def _handle_chunk_upload(self, query: str) -> None:
        params = urllib.parse.parse_qs(query)
        upload_id = re.sub(r"[^a-zA-Z0-9_]", "", params.get("id", ["tmp"])[0])
        offset = int(params.get("offset", ["0"])[0])
        total = int(params.get("total", ["0"])[0])
        rel_dir = urllib.parse.unquote(params.get("dir", [""])[0])
        raw_name = self.headers.get("X-File-Name", "upload.bin")
        filename = os.path.basename(urllib.parse.unquote(raw_name)) or "upload.bin"
        content_length = int(self.headers.get("Content-Length", "0"))
        target_dir = safe_resolve(self.share_dir, rel_dir)
        if not target_dir or not target_dir.is_dir():
            return self._send_error_json(404, "Target folder not found")
        tmp_file = DATA_DIR / f"part_{upload_id}"
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        mode = "r+b" if (offset > 0 and tmp_file.exists()) else "wb"
        with open(tmp_file, mode) as f:
            f.seek(offset)
            rem = content_length
            while rem > 0:
                chunk = self.rfile.read(min(MAX_CHUNK, rem))
                if not chunk:
                    break
                f.write(chunk)
                rem -= len(chunk)
        if offset + content_length >= total:
            dest = unique_path(target_dir / filename)
            shutil.move(str(tmp_file), str(dest))
            with STATS_LOCK:
                SERVER_STATS["total_uploads"] += 1
                SERVER_STATS["bytes_transferred"] += total
            extras.publish_event("files")
            return self._send_json({"ok": True, "done": True, "name": dest.name})
        return self._send_json({"ok": True, "done": False, "received": offset + content_length})

    def _handle_raw_upload(self, query: str) -> None:
        params = urllib.parse.parse_qs(query)
        rel_dir = urllib.parse.unquote(self.headers.get("X-Target-Dir", params.get("dir", [""])[0]))
        raw_name = self.headers.get("X-File-Name", params.get("name", ["upload.bin"])[0])
        filename = os.path.basename(urllib.parse.unquote(raw_name)) or f"file_{int(time.time())}.bin"
        content_length = int(self.headers.get("Content-Length", "0"))

        target_dir = safe_resolve(self.share_dir, rel_dir)
        if not target_dir or not target_dir.is_dir():
            return self._send_error_json(404, "Target folder not found")

        dest = unique_path(target_dir / filename)
        remaining = content_length
        written = 0
        try:
            with open(dest, "wb") as f:
                while remaining > 0:
                    chunk = self.rfile.read(min(MAX_CHUNK, remaining))
                    if not chunk:
                        break
                    f.write(chunk)
                    written += len(chunk)
                    remaining -= len(chunk)
        except Exception as exc:
            if dest.exists():
                dest.unlink(missing_ok=True)
            return self._send_error_json(500, f"Upload failed: {exc}")

        file_size = written
        with STATS_LOCK:
            SERVER_STATS["total_uploads"] += 1
            SERVER_STATS["bytes_transferred"] += written
        if "notify_linux" in globals():
            notify_linux("AuraDrop - File Received", f"{dest.name} ({format_size(file_size)})")
        threading.Thread(target=extras.run_autopilot_on_upload, args=(dest, self.share_dir), daemon=True).start()

        return self._send_json({
            "ok": True,
            "name": dest.name,
            "size": file_size,
            "size_human": format_size(file_size),
        })

    def _serve_static(self, file_path: Path) -> None:
        mime, _ = mimetypes.guess_type(str(file_path))
        if file_path.suffix == ".svg":
            mime = "image/svg+xml"
        elif file_path.suffix == ".js":
            mime = "application/javascript; charset=utf-8"
        data = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "public, max-age=300")
        self.end_headers()
        self.wfile.write(data)

    def _serve_zip_paths(self, paths: list[Path], zip_name: str) -> None:
        with tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024) as buf:
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for item in paths:
                    if item.is_file():
                        zf.write(item, item.name)
                    elif item.is_dir():
                        for sub in item.rglob("*"):
                            if sub.is_file() and not sub.name.startswith("."):
                                zf.write(sub, sub.relative_to(item.parent))
            buf.seek(0, os.SEEK_END)
            total = buf.tell()
            buf.seek(0)
            encoded_name = urllib.parse.quote(zip_name)
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Length", str(total))
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{encoded_name}")
            self.end_headers()
            while True:
                chunk = buf.read(65536)
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    break

    def _serve_video_stream(self, file_path: Path) -> None:
        ext = file_path.suffix.lower()
        if ext in (".mp4", ".webm", ".m4v", ".ogv"):
            return self._serve_file_range(file_path, force_download=False)
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            return self._serve_file_range(file_path, force_download=False)
        cmd = [
            ffmpeg, "-hide_banner", "-loglevel", "error",
            "-i", str(file_path),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "frag_keyframe+empty_moov+faststart",
            "-f", "mp4", "pipe:1",
        ]
        self.send_response(200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            while True:
                chunk = proc.stdout.read(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            proc.terminate()
            proc.wait()

    def _serve_file_range(self, file_path: Path, force_download: bool = False) -> None:
        size = file_path.stat().st_size
        mime, _ = mimetypes.guess_type(str(file_path))
        mime = mime or "application/octet-stream"
        range_header = self.headers.get("Range")
        start, end, status = 0, size - 1, 200

        if range_header and size > 0:
            match = re.match(r"bytes=(\d+)-(\d*)", range_header.strip())
            if match:
                start = int(match.group(1))
                if match.group(2):
                    end = min(int(match.group(2)), size - 1)
                if start >= size or start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
                status = 206

        length = max(0, end - start + 1)
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if force_download:
            encoded_name = urllib.parse.quote(file_path.name)
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{encoded_name}")
        self.end_headers()

        if length == 0:
            return
        sent = 0
        with open(file_path, "rb") as f:
            if os.name == "posix" and hasattr(os, "sendfile"):
                try:
                    self.wfile.flush()
                    out_fd = self.connection.fileno()
                    in_fd = f.fileno()
                    offset = start
                    rem = length
                    while rem > 0:
                        n = os.sendfile(out_fd, in_fd, offset, min(MAX_CHUNK * 4, rem))
                        if n <= 0:
                            break
                        offset += n
                        rem -= n
                        sent += n
                    with STATS_LOCK:
                        SERVER_STATS["bytes_transferred"] += sent
                    return
                except Exception:
                    pass
            f.seek(start)
            remaining = length
            while remaining > 0:
                chunk = f.read(min(MAX_CHUNK, remaining))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                    sent += len(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    break
                remaining -= len(chunk)
        with STATS_LOCK:
            SERVER_STATS["bytes_transferred"] += sent


class ConcurrentServer(ThreadingHTTPServer):
    def server_bind(self):
        super().server_bind()
        self.socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        try:
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4 * 1024 * 1024)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
        except Exception:
            pass

    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 128

    def __init__(self, server_address, RequestHandlerClass, share_dir: Path, pin_code: str | None):
        self.share_dir = share_dir
        self.pin_code = pin_code
        super().__init__(server_address, RequestHandlerClass)


def main() -> None:
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    parser = argparse.ArgumentParser(description="AuraDrop Pro Linux Server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8090)
    parser.add_argument("--dir", default=str(DEFAULT_SHARE_DIR))
    parser.add_argument("--pin", default="")
    parser.add_argument("--allow-shell", action="store_true")
    parser.add_argument("--https", action="store_true")
    parser.add_argument("--domain", default="wse.monaim")
    args = parser.parse_args()

    share_dir = Path(args.dir).expanduser().resolve()
    share_dir.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    ip = get_local_ip()
    pin = args.pin.strip() or None
    extras.start_udp_discovery_responder(socket.gethostname(), "linux-desktop", args.port)
    server = ConcurrentServer((args.host, args.port), LinuxAuraHandler, share_dir, pin)

    print("=" * 54)
    print("  AuraDrop Pro v3.0 (Linux) is LIVE!")
    print(f"  Local App   : http://127.0.0.1:{args.port}")
    print(f"  Network URL : http://{ip}:{args.port}")
    print(f"  Shared Dir  : {share_dir}")
    print("=" * 54)
    if sys.stdout is not None:
        sys.stdout.flush()

    server.allow_shell = args.allow_shell
    server.custom_domain = args.domain
    if args.https:
        import ssl
        pair = extras.ensure_local_ssl_cert(DATA_DIR, ip)
        if pair:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(certfile=str(pair[0]), keyfile=str(pair[1]))
            server.socket = ctx.wrap_socket(server.socket, server_side=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
