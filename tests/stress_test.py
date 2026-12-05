#!/usr/bin/env python3
import json, subprocess, tempfile, threading, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Test A: Security Gate (without --pin or --allow-shell, terminal/pty must return 403!)
with tempfile.TemporaryDirectory() as tmp:
    srv0 = subprocess.Popen(["python3", str(ROOT / "linux-desktop/server.py"), "--port", "49989", "--dir", tmp], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        time.sleep(0.7)
        try:
            urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:49989/api/pty/start", data=b"{}", method="POST"), timeout=4)
            raise AssertionError("Expected 403 when neither --pin nor --allow-shell is set!")
        except urllib.error.HTTPError as e:
            assert e.code == 403
        # Test dynamic on-the-fly bundle streaming
        with urllib.request.urlopen("http://127.0.0.1:49989/api/bundle/windows.zip", timeout=6) as r:
            assert r.status == 200 and len(r.read()) > 5000
    finally:
        srv0.terminate()
        srv0.wait(timeout=3)

# Test B: 20-client concurrency + Auto-Pilot + Real PTY SSE with --allow-shell
PORT = 49990
with tempfile.TemporaryDirectory() as tmp:
    srv = subprocess.Popen(["python3", str(ROOT / "linux-desktop/server.py"), "--port", str(PORT), "--dir", tmp, "--allow-shell"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        time.sleep(0.8)
        base = f"http://127.0.0.1:{PORT}"
        urllib.request.urlopen(urllib.request.Request(f"{base}/api/autopilot", data=json.dumps({"auto_organize_on_upload": True, "auto_checksum_log": True}).encode(), headers={"Content-Type": "application/json"}, method="POST"), timeout=5).read()

        errors = []
        def worker(i):
            try:
                data = f"stress-{i}".encode() * 128
                req = urllib.request.Request(f"{base}/api/upload", data=data, headers={"X-File-Name": f"img_{i}.png", "Content-Length": str(len(data))}, method="POST")
                assert json.loads(urllib.request.urlopen(req, timeout=8).read())["ok"]
                assert json.loads(urllib.request.urlopen(f"{base}/api/info", timeout=5).read())["ok"]
            except Exception as e:
                errors.append(str(e))
        ts = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
        for t in ts: t.start()
        for t in ts: t.join()
        assert not errors, f"Concurrency errors: {errors}"
        time.sleep(0.5)
        assert (Path(tmp) / "Images/img_0.png").exists()

        assert json.loads(urllib.request.urlopen(urllib.request.Request(f"{base}/api/pty/start", data=b"{}", method="POST"), timeout=5).read())["ok"]
        sse = urllib.request.urlopen(f"{base}/api/events", timeout=5)
        sse.readline()
        urllib.request.urlopen(urllib.request.Request(f"{base}/api/pty/input", data=json.dumps({"data": "echo PTY_V12_OK\n"}).encode(), headers={"Content-Type": "application/json"}, method="POST"), timeout=5).read()
        found_pty = False
        for _ in range(25):
            if "PTY_V12_OK" in sse.readline().decode("utf-8", errors="ignore"):
                found_pty = True
                break
        sse.close()
        urllib.request.urlopen(urllib.request.Request(f"{base}/api/pty/stop", data=b"{}", method="POST"), timeout=5).read()
        assert found_pty
        print("[PASS] Security gate (403), dynamic bundles, 20-client concurrency, Auto-Pilot, and Real PTY ALL PASSED!")
    finally:
        srv.terminate()
        srv.wait(timeout=3)
