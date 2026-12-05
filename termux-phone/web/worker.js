// Web CPU Background Worker: Offloads SHA-256 hashing & chunk slicing from main UI thread
self.onmessage = async (e) => {
  const { id, type, file, chunkSize } = e.data;
  if (type === "slice_and_hash") {
    try {
      const total = file.size;
      const chunks = [];
      for (let offset = 0; offset < total; offset += chunkSize) {
        chunks.push({ offset, end: Math.min(total, offset + chunkSize) });
      }
      let hashHex = "";
      if (total <= 64 * 1024 * 1024 && self.crypto?.subtle) {
        const buf = await file.slice(0, Math.min(total, 4 * 1024 * 1024)).arrayBuffer();
        const dig = await self.crypto.subtle.digest("SHA-256", buf);
        hashHex = Array.from(new Uint8Array(dig)).slice(0, 8).map((b) => b.toString(16).padStart(2, "0")).join("");
      }
      self.postMessage({ id, ok: true, chunks, hashHex });
    } catch (err) {
      self.postMessage({ id, ok: false, error: err.message });
    }
  }
};
