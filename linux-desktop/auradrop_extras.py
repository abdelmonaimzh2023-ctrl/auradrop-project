import re
#!/usr/bin/env python3
"""AuraDrop v4.0 Extras: Watch Party, OCR, Vault Encryption, and Web Terminal Lite."""

import hashlib
import hmac
import json
import os
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

WATCH_LOCK = threading.Lock()
WATCH_STATE = {
    "file": "",
    "playing": False,
    "time": 0.0,
    "updated_at": time.time(),
    "host": "",
}

VAULT_MAGIC = b"AURAVAULT1"


def get_watch_state() -> dict:
    with WATCH_LOCK:
        st = dict(WATCH_STATE)
        if st["playing"]:
            st["time"] = round(st["time"] + (time.time() - st["updated_at"]), 2)
        return st


def set_watch_state(data: dict) -> dict:
    with WATCH_LOCK:
        if "file" in data:
            WATCH_STATE["file"] = str(data["file"])
        if "playing" in data:
            WATCH_STATE["playing"] = bool(data["playing"])
        if "time" in data:
            WATCH_STATE["time"] = float(data["time"])
        if "host" in data:
            WATCH_STATE["host"] = str(data["host"])[:40]
        WATCH_STATE["updated_at"] = time.time()
        return dict(WATCH_STATE)


def _derive_keys(password: str, salt: bytes) -> tuple[bytes, bytes]:
    master = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000, dklen=64)
    return master[:32], master[32:]


def _xor_keystream(enc_key: bytes, data: bytes) -> bytes:
    out = bytearray(len(data))
    blocks = (len(data) + 31) // 32
    for idx in range(blocks):
        ks = hashlib.sha256(enc_key + idx.to_bytes(8, "big")).digest()
        start = idx * 32
        end = min(start + 32, len(data))
        for j in range(end - start):
            out[start + j] = data[start + j] ^ ks[j]
    return bytes(out)


def vault_encrypt_bytes(raw: bytes, password: str) -> bytes:
    salt = secrets.token_bytes(16)
    enc_key, mac_key = _derive_keys(password, salt)
    cipher = _xor_keystream(enc_key, raw)
    tag = hmac.new(mac_key, salt + cipher, "sha256").digest()
    return VAULT_MAGIC + salt + tag + cipher


def vault_decrypt_bytes(blob: bytes, password: str) -> bytes | None:
    if len(blob) < len(VAULT_MAGIC) + 48 or not blob.startswith(VAULT_MAGIC):
        return None
    salt = blob[10:26]
    tag = blob[26:58]
    cipher = blob[58:]
    enc_key, mac_key = _derive_keys(password, salt)
    expected = hmac.new(mac_key, salt + cipher, "sha256").digest()
    if not hmac.compare_digest(tag, expected):
        return None
    return _xor_keystream(enc_key, cipher)


def run_ocr(image_path: Path) -> tuple[bool, str]:
    tess = shutil.which("tesseract")
    if not tess:
        return False, "Tesseract OCR is not installed. Run: sudo apt install tesseract-ocr (Linux) or pkg install tesseract (Termux)"
    for lang_args in (["-l", "ara+eng"], ["-l", "eng"], []):
        try:
            proc = subprocess.run(
                [tess, str(image_path), "stdout", *lang_args],
                capture_output=True,
                text=True,
                timeout=20,
            )
            if proc.returncode == 0:
                return True, proc.stdout.strip()
        except Exception as exc:
            return False, str(exc)
    return False, "OCR failed to read image"


def run_terminal_cmd(cmd: str, cwd: str) -> dict:
    cmd = cmd.strip()
    cur = Path(cwd or Path.home()).expanduser().resolve()
    if not cur.is_dir():
        cur = Path.home()
    if not cmd:
        return {"ok": True, "stdout": "", "stderr": "", "returncode": 0, "cwd": str(cur)}
    if cmd == "cd" or cmd.startswith("cd "):
        target = cmd[2:].strip() or str(Path.home())
        new_dir = (cur / target).resolve() if not target.startswith("/") else Path(target).resolve()
        if new_dir.is_dir():
            return {"ok": True, "stdout": "", "stderr": "", "returncode": 0, "cwd": str(new_dir)}
        return {"ok": False, "stdout": "", "stderr": f"cd: no such directory: {target}", "returncode": 1, "cwd": str(cur)}
    try:
        proc = subprocess.run(
            cmd,
            shell=True,
            cwd=str(cur),
            capture_output=True,
            text=True,
            timeout=15,
        )
        return {
            "ok": True,
            "stdout": proc.stdout[-16000:],
            "stderr": proc.stderr[-8000:],
            "returncode": proc.returncode,
            "cwd": str(cur),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "stdout": "", "stderr": "Command timed out (15s limit)", "returncode": 124, "cwd": str(cur)}
    except Exception as exc:
        return {"ok": False, "stdout": "", "stderr": str(exc), "returncode": 1, "cwd": str(cur)}

STREAM_LOCK = threading.Lock()
STREAM_COND = threading.Condition(STREAM_LOCK)
STREAM_FRAME: bytes = b""
STREAM_SEQ: int = 0
STREAM_ACTIVE: bool = False


def push_stream_frame(frame_bytes: bytes) -> int:
    global STREAM_FRAME, STREAM_SEQ, STREAM_ACTIVE
    with STREAM_COND:
        STREAM_FRAME = frame_bytes
        STREAM_SEQ += 1
        STREAM_ACTIVE = True
        STREAM_COND.notify_all()
        return STREAM_SEQ


def stop_stream() -> None:
    global STREAM_ACTIVE
    with STREAM_COND:
        STREAM_ACTIVE = False
        STREAM_COND.notify_all()


def get_stream_status() -> dict:
    with STREAM_LOCK:
        return {"active": STREAM_ACTIVE, "seq": STREAM_SEQ}

# === Low-Resource Protocols: SSE Event Bus & UDP LAN Discovery ===
EVENT_LOCK = threading.Lock()
EVENT_COND = threading.Condition(EVENT_LOCK)
EVENT_SEQ = 0
EVENT_RING: list[dict] = []
DISCOVERY_PORT = 8099


def publish_event(event_type: str, payload: dict | None = None) -> int:
    global EVENT_SEQ
    with EVENT_COND:
        EVENT_SEQ += 1
        ev = {"type": event_type, "seq": EVENT_SEQ, "data": payload or {}}
        EVENT_RING.append(ev)
        if len(EVENT_RING) > 64:
            del EVENT_RING[:-64]
        EVENT_COND.notify_all()
        return EVENT_SEQ


def wait_next_event(last_seq: int, timeout: float = 15.0) -> dict | None:
    with EVENT_COND:
        if last_seq == 0 and EVENT_SEQ > 0:
            # New SSE subscriber starts from current head
            return {"type": "sync", "seq": EVENT_SEQ, "data": {}}
        if EVENT_SEQ <= last_seq:
            EVENT_COND.wait(timeout=timeout)
        for ev in EVENT_RING:
            if ev["seq"] > last_seq:
                return dict(ev)
        return None


def start_udp_discovery_responder(device_name: str, platform: str, http_port: int) -> None:
    def _loop():
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("", DISCOVERY_PORT))
        except Exception:
            return
        while True:
            try:
                data, addr = sock.recvfrom(512)
                if data.strip() == b"AURADROP_DISCOVER":
                    reply = json.dumps({
                        "device": device_name,
                        "platform": platform,
                        "port": http_port,
                    }).encode("utf-8")
                    sock.sendto(reply, addr)
            except Exception:
                time.sleep(0.5)

    t = threading.Thread(target=_loop, daemon=True)
    t.start()


def discover_lan_peers(timeout: float = 1.2) -> list[dict]:
    found = []
    seen = set()
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(timeout)
        sock.sendto(b"AURADROP_DISCOVER", ("255.255.255.255", DISCOVERY_PORT))
        sock.sendto(b"AURADROP_DISCOVER", ("127.0.0.1", DISCOVERY_PORT))
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                data, addr = sock.recvfrom(1024)
                info = json.loads(data.decode("utf-8"))
                url = f"http://{addr[0]}:{info.get('port', 8080)}"
                if url not in seen:
                    seen.add(url)
                    found.append({"url": url, **info})
            except socket.timeout:
                break
            except Exception:
                pass
        sock.close()
    except Exception:
        pass
    return found


# === v7.0: C++17 Accelerator, Hardware Tiering, Pure-Python QR SVG, WebRTC Signaling ===
import ctypes

_FAST_LIB = None
for _cand in (
    Path(__file__).resolve().parent / "native" / "libaurafast.so",
    Path(__file__).resolve().parent.parent / "native" / "libaurafast.so",
    Path(__file__).resolve().parent / "native" / "aurafast.dll",
):
    if _cand.exists():
        try:
            _FAST_LIB = ctypes.CDLL(str(_cand))
            _FAST_LIB.aurafast_xor_stream.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
            _FAST_LIB.aurafast_checksum.argtypes = [ctypes.c_char_p, ctypes.c_size_t]
            _FAST_LIB.aurafast_checksum.restype = ctypes.c_uint64
            break
        except Exception:
            _FAST_LIB = None

CPP_ACCELERATED = _FAST_LIB is not None


def fast_xor_bytes(enc_key32: bytes, data: bytes) -> bytes:
    if _FAST_LIB is not None and len(data) > 0:
        out = ctypes.create_string_buffer(len(data))
        _FAST_LIB.aurafast_xor_stream(enc_key32, data, out, len(data))
        return out.raw
    return _xor_keystream(enc_key32, data)


def fast_checksum(data: bytes) -> str:
    if _FAST_LIB is not None:
        return hex(_FAST_LIB.aurafast_checksum(data, len(data)))
    return hashlib.sha256(data).hexdigest()[:16]


def detect_recommended_tier() -> str:
    cpus = os.cpu_count() or 2
    mem_gb = 4.0
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                mem_gb = int(line.split()[1]) / (1024 * 1024)
                break
    except Exception:
        pass
    if cpus <= 2 or mem_gb < 2.0:
        return "lite"
    if cpus <= 4 or mem_gb < 4.5:
        return "standard"
    return "pro"


# Multi-user WebRTC LAN Call Rooms
RTC_LOCK = threading.Lock()
RTC_PEERS: dict[str, dict] = {}


def rtc_handle_signal(data: dict) -> dict:
    peer_id = str(data.get("peer_id", ""))[:40]
    name = str(data.get("name", "User"))[:30]
    kind = str(data.get("kind", ""))
    target = str(data.get("target", ""))[:40]
    now = time.time()
    with RTC_LOCK:
        stale = [k for k, v in RTC_PEERS.items() if now - v["ts"] > 45]
        for k in stale:
            del RTC_PEERS[k]
        if kind == "leave":
            RTC_PEERS.pop(peer_id, None)
        elif peer_id:
            RTC_PEERS[peer_id] = {"peer_id": peer_id, "name": name, "ts": now}
        peers = list(RTC_PEERS.values())
    if kind in ("join", "offer", "answer", "ice", "leave"):
        publish_event("rtc", {"kind": kind, "from": peer_id, "name": name, "target": target, "sdp": data.get("sdp"), "candidate": data.get("candidate")})
    return {"ok": True, "peers": peers}


def rtc_list_peers() -> list:
    now = time.time()
    with RTC_LOCK:
        stale = [k for k, v in RTC_PEERS.items() if now - v["ts"] > 45]
        for k in stale:
            del RTC_PEERS[k]
        return list(RTC_PEERS.values())


# Offline Arabic <-> English technical/everyday helper
OFFLINE_DICT = {
    "upload": "رفع", "download": "تنزيل", "folder": "مجلد", "file": "ملف",
    "share": "مشاركة", "connect": "اتصال", "network": "الشبكة", "password": "كلمة المرور",
    "video": "فيديو", "audio": "صوت", "image": "صورة", "settings": "الإعدادات",
    "hello": "مرحباً", "welcome": "أهلاً بك", "thank you": "شكراً لك",
    "رفع": "upload", "تنزيل": "download", "مجلد": "folder", "ملف": "file",
    "مشاركة": "share", "اتصال": "connect", "الشبكة": "network", "مرحبا": "hello",
}


def offline_translate(text: str) -> str:
    t = text.strip()
    low = t.lower()
    if low in OFFLINE_DICT:
        return OFFLINE_DICT[low]
    words = t.split()
    mapped = [OFFLINE_DICT.get(w.lower(), w) for w in words]
    return " ".join(mapped)


# Compact Pure-Python QR Code SVG Generator (Version 2, 25x25, ECC-L, Byte Mode)
def generate_qr_svg(text: str) -> str:
    data = text.encode("utf-8")[:32]  # Short /j URLs always fit in V2-L
    # Reed-Solomon GF(256) with poly 0x11d
    gf_exp = [0] * 512
    gf_log = [0] * 256
    x = 1
    for i in range(255):
        gf_exp[i] = x
        gf_log[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11d
    for i in range(255, 512):
        gf_exp[i] = gf_exp[i - 255]

    def gf_mul(a, b):
        return 0 if a == 0 or b == 0 else gf_exp[gf_log[a] + gf_log[b]]

    def rs_gen(deg):
        g = [1]
        for i in range(deg):
            ng = [0] * (len(g) + 1)
            for j, v in enumerate(g):
                ng[j] ^= v
                ng[j + 1] ^= gf_mul(v, gf_exp[i])
            g = ng
        return g

    # Version 2-L: 34 data codewords, 10 EC codewords
    bits = "0100" + format(len(data), "08b") + "".join(format(b, "08b") for b in data) + "0000"
    while len(bits) % 8:
        bits += "0"
    cw = [int(bits[i:i+8], 2) for i in range(0, len(bits), 8)]
    pad = [0xEC, 0x11]
    while len(cw) < 34:
        cw.append(pad[len(cw) % 2])
    cw = cw[:34]

    gen = rs_gen(10)
    res = list(cw) + [0] * 10
    for i in range(len(cw)):
        coef = res[i]
        if coef:
            for j in range(1, len(gen)):
                res[i + j] ^= gf_mul(gen[j], coef)
    all_bits = "".join(format(b, "08b") for b in (cw + res[len(cw):])) + "0000000"

    N = 25
    mat = [[None] * N for _ in range(N)]

    def set_finder(r0, c0):
        for r in range(-1, 8):
            for c in range(-1, 8):
                rr, cc = r0 + r, c0 + c
                if 0 <= rr < N and 0 <= cc < N:
                    val = 1 if (0 <= r <= 6 and 0 <= c <= 6 and (r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4))) else 0
                    mat[rr][cc] = val

    set_finder(0, 0)
    set_finder(0, N - 7)
    set_finder(N - 7, 0)
    # Alignment at (18, 18) for V2
    for r in range(-2, 3):
        for c in range(-2, 3):
            mat[18 + r][18 + c] = 1 if (abs(r) == 2 or abs(c) == 2 or (r == 0 and c == 0)) else 0
    for i in range(8, N - 8):
        if mat[6][i] is None:
            mat[6][i] = 1 if i % 2 == 0 else 0
        if mat[i][6] is None:
            mat[i][6] = 1 if i % 2 == 0 else 0
    mat[N - 8][8] = 1

    # Reserve format info
    for i in range(9):
        if i != 6:
            if mat[8][i] is None: mat[8][i] = 0
            if mat[i][8] is None: mat[i][8] = 0
    for i in range(8):
        if mat[8][N - 1 - i] is None: mat[8][N - 1 - i] = 0
        if i < 7 and mat[N - 1 - i][8] is None: mat[N - 1 - i][8] = 0

    # Place data bits with mask 0 ((r + c) % 2 == 0)
    bi = 0
    up = True
    c = N - 1
    while c > 0:
        if c == 6:
            c -= 1
        rows = range(N - 1, -1, -1) if up else range(N)
        for r in rows:
            for dc in (0, -1):
                cc = c + dc
                if mat[r][cc] is None:
                    bit = int(all_bits[bi]) if bi < len(all_bits) else 0
                    bi += 1
                    mat[r][cc] = bit ^ (1 if (r + cc) % 2 == 0 else 0)
        c -= 2
        up = not up

    # Format info for ECC-L (01) + Mask 0 (000) -> 111011111000100
    fmt = "111011111000100"
    coords1 = [(8,0),(8,1),(8,2),(8,3),(8,4),(8,5),(8,7),(8,8),(7,8),(5,8),(4,8),(3,8),(2,8),(1,8),(0,8)]
    coords2 = [(24,8),(23,8),(22,8),(21,8),(20,8),(19,8),(18,8),(8,17),(8,18),(8,19),(8,20),(8,21),(8,22),(8,23),(8,24)]
    for idx, (r, cc) in enumerate(coords1):
        mat[r][cc] = int(fmt[idx])
    for idx, (r, cc) in enumerate(coords2):
        mat[r][cc] = int(fmt[idx])

    rects = "".join(f'<rect x="{cc+2}" y="{r+2}" width="1" height="1"/>' for r in range(N) for cc in range(N) if mat[r][cc])
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {N+4} {N+4}" shape-rendering="crispEdges"><rect width="100%" height="100%" fill="#ffffff"/><g fill="#111827">{rects}</g></svg>'


GAME_LOCK = threading.Lock()
GAME_SCORES: list[dict] = []


def add_game_score(player: str, score: int) -> list:
    with GAME_LOCK:
        GAME_SCORES.append({"player": player[:24], "score": int(score)})
        GAME_SCORES.sort(key=lambda x: x["score"], reverse=True)
        del GAME_SCORES[20:]
        return list(GAME_SCORES)


def get_game_scores() -> list:
    with GAME_LOCK:
        return list(GAME_SCORES)


# === v9.0: C++ CRC32, Duplicate Scanner & Auto-Organizer ===
if _FAST_LIB is not None and hasattr(_FAST_LIB, "aurafast_crc32"):
    _FAST_LIB.aurafast_crc32.argtypes = [ctypes.c_char_p, ctypes.c_size_t]
    _FAST_LIB.aurafast_crc32.restype = ctypes.c_uint32


def fast_crc32(data: bytes) -> str:
    if _FAST_LIB is not None and hasattr(_FAST_LIB, "aurafast_crc32"):
        return f"{_FAST_LIB.aurafast_crc32(data, len(data)):08x}"
    import zlib
    return f"{zlib.crc32(data) & 0xffffffff:08x}"


def verify_file_integrity(file_path: Path) -> dict:
    data = file_path.read_bytes()
    return {
        "ok": True,
        "name": file_path.name,
        "size": len(data),
        "fnv1a_64": fast_checksum(data),
        "crc32": fast_crc32(data),
        "cpp": CPP_ACCELERATED,
    }


def find_duplicate_files(share_dir: Path) -> list[list[dict]]:
    by_size: dict[int, list[Path]] = {}
    for p in share_dir.rglob("*"):
        if p.is_file() and not p.name.startswith("."):
            by_size.setdefault(p.stat().st_size, []).append(p)
    groups = []
    for sz, paths in by_size.items():
        if len(paths) < 2:
            continue
        hashes: dict[str, list[dict]] = {}
        for p in paths:
            h = fast_checksum(p.read_bytes())
            hashes.setdefault(h, []).append({"name": p.name, "path": p.relative_to(share_dir).as_posix(), "size": sz})
        for h, items in hashes.items():
            if len(items) > 1:
                groups.append(items)
    return groups


def organize_folder(share_dir: Path) -> dict:
    cats = {
        "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp"},
        "Videos": {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".ts", ".m4v", ".3gp"},
        "Audio": {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".opus", ".aac"},
        "Documents": {".pdf", ".txt", ".md", ".doc", ".docx", ".xlsx", ".pptx", ".csv"},
        "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    }
    moved = 0
    for p in list(share_dir.iterdir()):
        if not p.is_file() or p.name.startswith("."):
            continue
        ext = p.suffix.lower()
        for folder, exts in cats.items():
            if ext in exts:
                dest_dir = share_dir / folder
                dest_dir.mkdir(exist_ok=True)
                dest = dest_dir / p.name
                if not dest.exists():
                    p.rename(dest)
                    moved += 1
                break
    return {"ok": True, "moved": moved}


# === v10.0: Real Interactive PTY Shared Terminal & Auto-Pilot Engine ===
PTY_LOCK = threading.Lock()
PTY_PROC = None
PTY_MASTER_FD = None
PTY_HISTORY: list[str] = []

AUTOPILOT_LOCK = threading.Lock()
ORGANIZE_LOCK = threading.Lock()
AUTOPILOT_RULES = {
    "auto_organize_on_upload": False,
    "auto_checksum_log": True,
}
AUTOPILOT_LOG: list[dict] = []


def log_autopilot(action: str, detail: str) -> None:
    with AUTOPILOT_LOCK:
        AUTOPILOT_LOG.append({"time": time.strftime("%H:%M:%S"), "action": action, "detail": detail})
        del AUTOPILOT_LOG[:-40]
    publish_event("autopilot")


def get_autopilot() -> dict:
    with AUTOPILOT_LOCK:
        return {"rules": dict(AUTOPILOT_RULES), "log": list(reversed(AUTOPILOT_LOG))}


def set_autopilot(rules: dict) -> dict:
    with AUTOPILOT_LOCK:
        for k in AUTOPILOT_RULES:
            if k in rules:
                AUTOPILOT_RULES[k] = bool(rules[k])
        return {"rules": dict(AUTOPILOT_RULES), "log": list(reversed(AUTOPILOT_LOG))}


def organize_single_file(file_path: Path, share_dir: Path) -> bool:
    cats = {
        "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp"},
        "Videos": {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".ts", ".m4v", ".3gp"},
        "Audio": {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".opus", ".aac"},
        "Documents": {".pdf", ".txt", ".md", ".doc", ".docx", ".xlsx", ".pptx", ".csv"},
        "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    }
    ext = file_path.suffix.lower()
    for folder, exts in cats.items():
        if ext in exts:
            dest_dir = share_dir / folder
            dest_dir.mkdir(exist_ok=True)
            dest = dest_dir / file_path.name
            if not dest.exists() and file_path.exists():
                file_path.rename(dest)
                return True
            break
    return False


def run_autopilot_on_upload(file_path: Path, share_dir: Path) -> None:
    try:
        rules = get_autopilot()["rules"]
        if rules.get("auto_checksum_log") and file_path.is_file() and file_path.stat().st_size <= 32 * 1024 * 1024:
            crc = fast_crc32(file_path.read_bytes())
            log_autopilot("Checksum (C++)", f"{file_path.name} -> CRC32:{crc}")
        if rules.get("auto_organize_on_upload") and file_path.parent == share_dir:
            with ORGANIZE_LOCK:
                if organize_single_file(file_path, share_dir):
                    log_autopilot("Auto-Organize", f"Sorted {file_path.name}")
                    publish_event("files")
    except FileNotFoundError:
        pass


def pty_start(cwd: str = "") -> dict:
    global PTY_PROC, PTY_MASTER_FD
    with PTY_LOCK:
        if PTY_PROC is not None and PTY_PROC.poll() is None:
            return {"ok": True, "running": True, "history": "".join(PTY_HISTORY[-40:])}
        PTY_HISTORY.clear()
        work_dir = str(Path(cwd).expanduser()) if cwd and Path(cwd).is_dir() else str(Path.home())
        if os.name == "posix":
            import pty
            import select
            master_fd, slave_fd = pty.openpty()
            shell = shutil.which("bash") or shutil.which("sh") or "/bin/sh"
            proc = subprocess.Popen(
                [shell, "-i"],
                stdin=slave_fd, stdout=slave_fd, stderr=slave_fd,
                cwd=work_dir, close_fds=True, start_new_session=True,
                env={**os.environ, "TERM": "xterm-256color"},
            )
            os.close(slave_fd)
            PTY_PROC = proc
            PTY_MASTER_FD = master_fd

            def _reader():
                global PTY_PROC, PTY_MASTER_FD
                while True:
                    try:
                        r, _, _ = select.select([master_fd], [], [], 0.5)
                        if master_fd in r:
                            chunk = os.read(master_fd, 4096)
                            if not chunk:
                                break
                            txt = chunk.decode("utf-8", errors="replace")
                            PTY_HISTORY.append(txt)
                            del PTY_HISTORY[:-200]
                            publish_event("pty_output", {"text": txt})
                        elif proc.poll() is not None:
                            break
                    except Exception:
                        break
                try:
                    os.close(master_fd)
                except Exception:
                    pass
                PTY_MASTER_FD = None
            threading.Thread(target=_reader, daemon=True).start()
        else:
            proc = subprocess.Popen(
                ["cmd.exe"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                cwd=work_dir, text=False,
            )
            PTY_PROC = proc

            def _win_reader():
                while proc.poll() is None:
                    chunk = proc.stdout.read1(1024) if hasattr(proc.stdout, "read1") else proc.stdout.readline()
                    if not chunk:
                        break
                    txt = chunk.decode("utf-8", errors="replace")
                    PTY_HISTORY.append(txt)
                    publish_event("pty_output", {"text": txt})
            threading.Thread(target=_win_reader, daemon=True).start()
        return {"ok": True, "running": True}


def pty_write(data_str: str) -> dict:
    with PTY_LOCK:
        if PTY_PROC is None or PTY_PROC.poll() is not None:
            return {"ok": False, "error": "Terminal session not running"}
        raw = data_str.encode("utf-8")
        if os.name == "posix" and PTY_MASTER_FD is not None:
            os.write(PTY_MASTER_FD, raw)
        elif PTY_PROC.stdin is not None:
            PTY_PROC.stdin.write(raw)
            PTY_PROC.stdin.flush()
        return {"ok": True}


def pty_stop() -> dict:
    global PTY_PROC, PTY_MASTER_FD
    with PTY_LOCK:
        if PTY_PROC is not None:
            try:
                PTY_PROC.terminate()
            except Exception:
                pass
            PTY_PROC = None
        if PTY_MASTER_FD is not None:
            try:
                os.close(PTY_MASTER_FD)
            except Exception:
                pass
            PTY_MASTER_FD = None
        return {"ok": True}


def open_native_terminal_gui(cwd: str = "") -> dict:
    work_dir = cwd if cwd and Path(cwd).is_dir() else str(Path.home())
    if os.name == "nt":
        subprocess.Popen(["cmd.exe", "/k", f"cd /d {work_dir}"], creationflags=0x00000010)
        return {"ok": True, "detail": "Opened cmd.exe window on Windows"}
    for term in ("x-terminal-emulator", "gnome-terminal", "konsole", "xfce4-terminal", "kitty", "alacritty", "xterm"):
        if shutil.which(term):
            subprocess.Popen([term], cwd=work_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"ok": True, "detail": f"Opened {term}"}
    return {"ok": False, "detail": "No GUI terminal emulator found on host"}


# === v12.0: Local Self-Signed HTTPS Cert & Extended QR Generator ===
def ensure_local_ssl_cert(data_dir: Path, ip: str) -> tuple[Path, Path] | None:
    cert = data_dir / "cert.pem"
    key = data_dir / "key.pem"
    if cert.exists() and key.exists():
        return cert, key
    openssl = shutil.which("openssl")
    if not openssl:
        return None
    data_dir.mkdir(parents=True, exist_ok=True)
    san = f"DNS:localhost,DNS:wse.monaim,IP:127.0.0.1,IP:{ip}"
    try:
        subprocess.run([
            openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", str(key), "-out", str(cert), "-days", "365",
            "-subj", "/CN=wse.monaim",
            "-addext", f"subjectAltName={san}",
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return cert, key
    except Exception:
        return None


# === v18.0: Multi-Broadcaster Live Streams (Anyone on LAN can start a stream) ===
STREAMS_LOCK = threading.Lock()
STREAMS_COND = threading.Condition(STREAMS_LOCK)
STREAMS: dict[str, dict] = {}


def push_named_stream_frame(stream_id: str, name: str, frame_bytes: bytes) -> int:
    sid = re.sub(r"[^a-zA-Z0-9_-]", "", stream_id or "main")[:32] or "main"
    with STREAMS_COND:
        st = STREAMS.setdefault(sid, {"name": name[:30] or sid, "frame": b"", "seq": 0, "ts": time.time(), "active": True})
        st["name"] = name[:30] or st["name"]
        st["frame"] = frame_bytes
        st["seq"] += 1
        st["ts"] = time.time()
        st["active"] = True
        STREAMS_COND.notify_all()
        return st["seq"]


def stop_named_stream(stream_id: str) -> None:
    sid = re.sub(r"[^a-zA-Z0-9_-]", "", stream_id or "main")[:32] or "main"
    with STREAMS_COND:
        if sid in STREAMS:
            STREAMS[sid]["active"] = False
            STREAMS.pop(sid, None)
        STREAMS_COND.notify_all()


def list_active_streams() -> list[dict]:
    now = time.time()
    with STREAMS_LOCK:
        stale = [k for k, v in STREAMS.items() if now - v["ts"] > 12]
        for k in stale:
            del STREAMS[k]
        return [{"id": k, "name": v["name"], "seq": v["seq"]} for k, v in STREAMS.items() if v["active"]]
