const state = {
  dir: "",
  items: [],
  selected: new Set(),
  filter: "all",
  sort: "name",
  limit: 80,
  lang: localStorage.getItem("aura_lang") || "ar",
  theme: localStorage.getItem("aura_theme") || "dark",
  networkUrl: "",
  remoteUrl: localStorage.getItem("aura_remote_url") || "",
  mySender: localStorage.getItem("aura_sender") || ("Device-" + Math.floor(100 + Math.random() * 899)),
  replyTo: null,
  unreadChat: 0,
  audioIdx: -1,
  galleryList: [],
  galleryIdx: -1,
  editingPath: null,
};

const i18n = {
  ar: {
    pinTitle: "أدخل رمز الدخول",
    pinSub: "هذه الجلسة محمية برمز أمان",
    unlock: "فتح الجلسة",
    download: "تنزيل",
    connectDevice: "ربط الأجهزة عبر الشبكة",
    scanOrCopy: "افتح هذا العنوان من متصفح أي جهاز متصل بنفس الشبكة:",
    copyLink: "نسخ العنوان",
    itemsCount: "ملف ومجلد",
    transferredLbl: "البيانات المنقولة",
    sysLoadLbl: "المساحة والذاكرة",
    tabFiles: "الملفات",
    tabWatch: "قارئ الفيديو والسينما",
    tabStream: "البث المباشر HD",
    tabBridge: "جسر الأجهزة",
    tabChat: "الدردشة",
    tabClipboard: "الحافظة",
    tabTerminal: "الطرفية",
    tabControl: "التحكم",
    dropTitle: "اسحب الملفات وأفلتها هنا للمشاركة الفورية",
    dropSub: "نقل سريع ومباشر عبر الشبكة المحلية دون استهلاك الإنترنت",
    chooseFiles: "اختيار ملفات",
    newFolder: "مجلد جديد",
    downloadZip: "تنزيل المحدد (ZIP)",
    searchPlaceholder: "ابحث عن ملف...",
    watchTitle: "قارئ الفيديو المتقدّم والسينما المتزامنة",
    watchSub: "خفيف جداً على الذاكرة مع تحكم بالسرعة، الترجمة، التنقل بين الفيديوهات، والمشاهدة المتزامنة",
    streamTitle: "استوديو البث المباشر عالي الدقة",
    streamSub: "بث فوري من الكاميرا أو الشاشة بدقة تصل إلى 1080p بدون إنترنت",
    bridgeTitle: "ربط ومزامنة الأجهزة على الشبكة",
    bridgeSub: "اكتشف الأجهزة تلقائياً أو أدخل عنوان الجهاز الآخر لنقل الملفات ومزامنة المجلدات",
    connect: "اتصال",
    chatPlaceholder: "اكتب رسالة فورية لجميع الأجهزة المتصلة...",
    clipPlaceholder: "ألصق نصاً أو رابطاً لمشاركته فوراً مع بقية أجهزتك...",
    sendText: "إرسال",
    termTitle: "الطرفية السريعة (عن بُعد)",
    pcControls: "لوحة التحكم والأتمتة",
    root: "الرئيسية",
    empty: "لا توجد ملفات مطابقة.",
    copied: "تم النسخ بنجاح",
    linkCopied: "تم نسخ رابط المشاركة المؤقت",
    uploaded: "اكتمل رفع الملفات",
    folderPrompt: "أدخل اسم المجلد الجديد:",
    deleteConfirm: "هل أنت متأكد من حذف هذا العنصر؟",
    pullToPc: "جلب للجهاز",
  },
  en: {
    pinTitle: "Enter Access PIN",
    pinSub: "This session is PIN-protected",
    unlock: "Unlock",
    download: "Download",
    connectDevice: "Connect Devices",
    scanOrCopy: "Open this address from any device on the same Wi-Fi:",
    copyLink: "Copy Address",
    itemsCount: "Items",
    transferredLbl: "Transferred",
    sysLoadLbl: "Storage & RAM",
    tabFiles: "Files",
    tabWatch: "Video & Watch",
    tabStream: "HD Live Stream",
    tabBridge: "Device Bridge",
    tabChat: "Chat",
    tabClipboard: "Clipboard",
    tabTerminal: "Terminal",
    tabControl: "Controls",
    dropTitle: "Drag & drop files here to share instantly",
    dropSub: "Fast local transfers with zero internet required",
    chooseFiles: "Choose Files",
    newFolder: "New Folder",
    downloadZip: "Download Selected (ZIP)",
    searchPlaceholder: "Search files...",
    watchTitle: "Pro Video Player & Watch Party",
    watchSub: "Low-RAM playback with speed control, subtitles, playlist navigation, and synced viewing",
    streamTitle: "HD Live Stream Studio",
    streamSub: "Stream camera or screen up to 1080p over local Wi-Fi",
    bridgeTitle: "Connect & Sync Network Devices",
    bridgeSub: "Auto-discover devices or enter a peer URL to transfer and sync folders",
    connect: "Connect",
    chatPlaceholder: "Send a message to all connected devices...",
    clipPlaceholder: "Paste text or a link to share across your devices...",
    sendText: "Send",
    termTitle: "Quick Remote Terminal",
    pcControls: "System & Media Controls",
    root: "Home",
    empty: "No matching files.",
    copied: "Copied!",
    linkCopied: "Temporary share link copied",
    uploaded: "Upload complete",
    folderPrompt: "New folder name:",
    deleteConfirm: "Delete this item?",
    pullToPc: "Pull Here",
  },
};

const $ = (id) => document.getElementById(id);

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

function showToast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => t.classList.add("hidden"), 2300);
}

function applyTheme(theme) {
  state.theme = theme;
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("aura_theme", theme);
}

function applyLang(lang) {
  state.lang = lang;
  localStorage.setItem("aura_lang", lang);
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  $("langBtn").textContent = lang === "ar" ? "EN" : "AR";
  const dict = i18n[lang];
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const k = el.getAttribute("data-i18n");
    if (dict[k]) el.textContent = dict[k];
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    const k = el.getAttribute("data-i18n-placeholder");
    if (dict[k]) el.placeholder = dict[k];
  });
  renderFiles();
}

function iconFor(item) {
  if (item.is_dir) return "/assets/icons/folder.svg";
  const m = item.mime || "";
  if (m.startsWith("image/")) return "/assets/icons/image.svg";
  if (m.startsWith("video/")) return "/assets/icons/video.svg";
  if (m.startsWith("audio/")) return "/assets/icons/audio.svg";
  return "/assets/icons/file.svg";
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
}

function isTextEditable(item) {
  const m = item.mime || "";
  return m.startsWith("text/") || /\.(json|md|py|sh|bat|js|css|html|txt|log|yml|yaml|ini|conf)$/i.test(item.name);
}

async function fetchInfo() {
  const res = await fetch("/api/info");
  const data = await res.json();
  state.networkUrl = `http://${data.ip}:${data.port}`;
  $("platformBadge").textContent = data.device || data.platform || "AuraDrop";
  $("serverAddr").textContent = state.networkUrl;
  $("networkUrlBox").textContent = state.networkUrl;
  $("statTransferred").textContent = data.stats.transferred_human || "0 B";
  $("peerBadge").textContent = `${data.peer_count || 1} متصل`;
  if (data.sys) {
    $("statSys").textContent = data.sys.disk_free_human;
    $("sysDetail").textContent = `${data.sys.hostname} • CPU: ${data.sys.load_1m} • RAM: ${data.sys.mem_used_human}/${data.sys.mem_total_human} • Free: ${data.sys.disk_free_human}`;
  } else if (data.disk) {
    $("statSys").textContent = data.disk.free_human;
  }
  const box = $("termuxOneLiner");
  if (box) box.textContent = `pkg install -y python curl && curl -LO ${state.networkUrl}/api/auradrop.py && python3 auradrop.py --bg`;
  if (data.pin_required && !data.authenticated) {
    $("pinModal").classList.remove("hidden");
  } else {
    $("pinModal").classList.add("hidden");
    loadFiles(state.dir);
    loadClipboard();
    loadChat();
  }
}

async function loadFiles(dir = "") {
  state.dir = dir;
  state.limit = 80;
  state.selected.clear();
  $("zipSelectedBtn").classList.add("hidden");
  const res = await fetch(`/api/files?dir=${encodeURIComponent(dir)}`);
  if (res.status === 401) return $("pinModal").classList.remove("hidden");
  const data = await res.json();
  if (!data.ok) return showToast(data.error || "Error");
  state.items = data.items;
  $("statFiles").textContent = data.items.length;
  renderBreadcrumbs();
  renderFiles();
  populateWatchFiles();
}

function renderBreadcrumbs() {
  const bc = $("breadcrumbs");
  bc.innerHTML = "";
  const rootSpan = document.createElement("span");
  rootSpan.className = "crumb";
  rootSpan.textContent = i18n[state.lang].root;
  rootSpan.onclick = () => loadFiles("");
  bc.appendChild(rootSpan);
  if (!state.dir) return;
  let acc = "";
  state.dir.split("/").filter(Boolean).forEach((p) => {
    acc = acc ? `${acc}/${p}` : p;
    const sep = document.createElement("span");
    sep.textContent = " / ";
    sep.className = "muted";
    bc.appendChild(sep);
    const s = document.createElement("span");
    s.className = "crumb";
    s.textContent = p;
    const target = acc;
    s.onclick = () => loadFiles(target);
    bc.appendChild(s);
  });
}

function getFilteredSorted() {
  const q = $("searchInput").value.trim().toLowerCase();
  let list = state.items.filter((i) => {
    if (q && !i.name.toLowerCase().includes(q)) return false;
    if (state.filter === "all") return true;
    if (i.is_dir) return false;
    const m = i.mime || "";
    if (state.filter === "video") return m.startsWith("video/");
    if (state.filter === "audio") return m.startsWith("audio/");
    if (state.filter === "image") return m.startsWith("image/");
    if (state.filter === "doc") return isTextEditable(i) || m.includes("pdf");
    return true;
  });
  list.sort((a, b) => {
    if (a.is_dir !== b.is_dir) return a.is_dir ? -1 : 1;
    if (state.sort === "size") return (b.size || 0) - (a.size || 0);
    if (state.sort === "new") return (b.modified || 0) - (a.modified || 0);
    return a.name.localeCompare(b.name);
  });
  return list;
}

function renderFiles() {
  const listEl = $("fileList");
  listEl.innerHTML = "";
  const all = getFilteredSorted();
  if (!all.length) {
    listEl.innerHTML = `<div class="empty-state glass">${i18n[state.lang].empty}</div>`;
    $("loadMoreBtn").classList.add("hidden");
    return;
  }

  const slice = all.slice(0, state.limit);
  $("loadMoreBtn").classList.toggle("hidden", all.length <= state.limit);
  const frag = document.createDocumentFragment();

  slice.forEach((item) => {
    const row = document.createElement("div");
    row.className = "file-row";
    const dlUrl = `/api/download?path=${encodeURIComponent(item.path)}&download=1`;
    const m = item.mime || "";
    const isVid = m.startsWith("video/");
    const isAud = m.startsWith("audio/");
    const isImg = m.startsWith("image/");
    row.innerHTML = `
      <input type="checkbox" class="sel-box" ${state.selected.has(item.path) ? "checked" : ""} />
      <div class="file-main">
        <div class="file-icon-box"><img src="${iconFor(item)}" class="icon-md" alt="" /></div>
        <div class="file-meta">
          <div class="file-name">${escapeHtml(item.name)}</div>
          <div class="file-sub">${item.is_dir ? "مجلد" : item.size_human}</div>
        </div>
      </div>
      <div class="file-actions">
        ${isVid ? `<button class="btn btn-sm btn-ghost play-pro-btn" title="تشغيل"><img src="/assets/icons/play.svg" class="icon-xs" /></button>` : ""}
        ${isAud ? `<button class="btn btn-sm btn-ghost play-aud-btn" title="تشغيل الصوت"><img src="/assets/icons/audio.svg" class="icon-xs" /></button>` : ""}
        ${isImg ? `<button class="btn btn-sm btn-ghost ocr-btn" title="OCR"><img src="/assets/icons/ocr.svg" class="icon-xs" /></button>` : ""}
        ${!item.is_dir ? `<button class="btn btn-sm btn-ghost vault-btn" title="Vault"><img src="/assets/icons/shield.svg" class="icon-xs" /></button>` : ""}
        ${!item.is_dir ? `<button class="btn btn-sm btn-ghost share-btn" title="رابط مؤقت"><img src="/assets/icons/link.svg" class="icon-xs" /></button>` : ""}
        <a class="btn btn-sm btn-primary" href="${dlUrl}" download><img src="/assets/icons/download.svg" class="icon-xs" /></a>
        <button class="btn btn-sm btn-danger del-btn"><img src="/assets/icons/trash.svg" class="icon-xs" /></button>
      </div>
    `;
    row.querySelector(".sel-box").onchange = (e) => {
      if (e.target.checked) state.selected.add(item.path);
      else state.selected.delete(item.path);
      $("zipSelectedBtn").classList.toggle("hidden", state.selected.size === 0);
    };
    row.querySelector(".file-main").onclick = () => {
      if (item.is_dir) loadFiles(item.path);
      else if (isVid) openInProPlayer(item.path);
      else if (isAud) playAudioTrack(item.path);
      else openPreview(item);
    };
    row.querySelector(".play-pro-btn")?.addEventListener("click", () => openInProPlayer(item.path));
    row.querySelector(".play-aud-btn")?.addEventListener("click", () => playAudioTrack(item.path));
    row.querySelector(".ocr-btn")?.addEventListener("click", async () => {
      showToast("جارٍ استخراج النص...");
      const d = await (await fetch("/api/ocr", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: item.path, to_clipboard: true }) })).json();
      if (d.ok) { alert(d.text || "(لم يُعثر على نص)"); loadClipboard(); } else showToast(d.error || "OCR failed");
    });
    row.querySelector(".vault-btn")?.addEventListener("click", async () => {
      const isEnc = item.name.endsWith(".auravault");
      const pw = prompt(isEnc ? "كلمة مرور فك التشفير:" : "كلمة مرور التشفير:");
      if (!pw) return;
      const d = await (await fetch(isEnc ? "/api/vault/decrypt" : "/api/vault/encrypt", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: item.path, password: pw }) })).json();
      showToast(d.ok ? (isEnc ? "تم فك التشفير: " + d.name : "تم التشفير: " + d.name) : (d.error || "فشل"));
      if (d.ok) loadFiles(state.dir);
    });
    row.querySelector(".share-btn")?.addEventListener("click", async () => {
      const d = await (await fetch("/api/share-link", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: item.path, ttl_minutes: 60, max_downloads: 5 }) })).json();
      if (d.ok) { navigator.clipboard?.writeText(d.url); showToast(`${i18n[state.lang].linkCopied}: ${d.url}`); }
    });
    row.querySelector(".del-btn").onclick = async () => {
      if (!confirm(i18n[state.lang].deleteConfirm)) return;
      await fetch(`/api/files?path=${encodeURIComponent(item.path)}`, { method: "DELETE" });
      loadFiles(state.dir);
    };
    frag.appendChild(row);
  });
  listEl.appendChild(frag);
}

$("loadMoreBtn").onclick = () => { state.limit += 80; renderFiles(); };
document.querySelectorAll(".chip").forEach((c) => {
  c.onclick = () => {
    document.querySelectorAll(".chip").forEach((x) => x.classList.remove("active"));
    c.classList.add("active");
    state.filter = c.dataset.filter;
    state.limit = 80;
    renderFiles();
  };
});
$("sortSelect").onchange = (e) => { state.sort = e.target.value; renderFiles(); };

// === Lightweight Audio Playlist Bar ===
const miniAud = $("miniAudio");
function getAudioTracks() {
  return state.items.filter((i) => !i.is_dir && (i.mime || "").startsWith("audio/"));
}
function playAudioTrack(path) {
  const tracks = getAudioTracks();
  state.audioIdx = tracks.findIndex((t) => t.path === path);
  const track = tracks[state.audioIdx] || { name: path.split("/").pop(), path };
  $("audioTitle").textContent = track.name;
  miniAud.src = `/api/download?path=${encodeURIComponent(track.path)}&download=0`;
  $("miniAudioBar").classList.remove("hidden");
  miniAud.play().catch(() => {});
}
$("audioPrevBtn").onclick = () => {
  const t = getAudioTracks();
  if (t.length) playAudioTrack(t[(state.audioIdx - 1 + t.length) % t.length].path);
};
$("audioNextBtn").onclick = () => {
  const t = getAudioTracks();
  if (t.length) playAudioTrack(t[(state.audioIdx + 1) % t.length].path);
};
miniAud.onended = () => $("audioNextBtn").click();
$("audioCloseBtn").onclick = () => { miniAud.pause(); miniAud.removeAttribute("src"); miniAud.load(); $("miniAudioBar").classList.add("hidden"); };

// === Lightweight Pro Video Player ===
const wVid = $("watchVideo");
let watchSyncLock = false;
function fmtTime(sec) {
  if (!isFinite(sec)) return "00:00";
  const m = Math.floor(sec / 60), s = Math.floor(sec % 60);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}
function getVideos() {
  return state.items.filter((i) => !i.is_dir && (i.mime || "").startsWith("video/"));
}
function openInProPlayer(filePath) {
  document.querySelectorAll(".tab").forEach((x) => x.classList.remove("active"));
  document.querySelectorAll(".tab-panel").forEach((x) => x.classList.remove("active"));
  document.querySelector('[data-tab="watch"]').classList.add("active");
  $("tab-watch").classList.add("active");
  wVid.pause();
  wVid.dataset.file = filePath;
  const isNative = /\.(mp4|webm|m4v|ogv)$/i.test(filePath);
  wVid.src = isNative ? `/api/download?path=${encodeURIComponent(filePath)}&download=0` : `/api/video/stream?path=${encodeURIComponent(filePath)}`;
  wVid.play().catch(() => {});
}
function populateWatchFiles() {
  const sel = $("watchFileSelect");
  if (!sel) return;
  const media = getVideos();
  sel.innerHTML = media.length ? "" : "<option value=''>لا توجد ملفات فيديو في المجلد الحالي</option>";
  media.forEach((m) => {
    const o = document.createElement("option");
    o.value = m.path; o.textContent = m.name;
    sel.appendChild(o);
  });
}
$("watchPlayLocalBtn").onclick = () => { if ($("watchFileSelect").value) openInProPlayer($("watchFileSelect").value); };
$("watchPrevVidBtn").onclick = () => {
  const v = getVideos();
  if (!v.length) return;
  const idx = v.findIndex((x) => x.path === wVid.dataset.file);
  openInProPlayer(v[(idx - 1 + v.length) % v.length].path);
};
$("watchNextVidBtn").onclick = () => {
  const v = getVideos();
  if (!v.length) return;
  const idx = v.findIndex((x) => x.path === wVid.dataset.file);
  openInProPlayer(v[(idx + 1) % v.length].path);
};
$("watchHostBtn").onclick = async () => {
  const f = $("watchFileSelect").value || wVid.dataset.file;
  if (!f) return;
  await fetch("/api/watch", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ file: f, playing: true, time: 0, host: state.mySender }) });
  syncWatchParty();
};
$("vpPlayBtn").onclick = () => { wVid.paused ? wVid.play() : wVid.pause(); };
$("vpBackBtn").onclick = () => { wVid.currentTime = Math.max(0, wVid.currentTime - 10); };
$("vpFwdBtn").onclick = () => { wVid.currentTime = Math.min(wVid.duration || 0, wVid.currentTime + 10); };
$("vpSpeed").onchange = (e) => { wVid.playbackRate = parseFloat(e.target.value); };
$("vpVol").oninput = (e) => { wVid.volume = parseFloat(e.target.value); };
$("vpPipBtn").onclick = () => { document.pictureInPictureElement ? document.exitPictureInPicture() : wVid.requestPictureInPicture?.(); };
$("vpFullBtn").onclick = () => { document.fullscreenElement ? document.exitFullscreen() : $("proPlayer").requestFullscreen?.(); };
$("vpShotBtn").onclick = () => {
  if (!wVid.videoWidth) return;
  const c = document.createElement("canvas");
  c.width = wVid.videoWidth; c.height = wVid.videoHeight;
  c.getContext("2d").drawImage(wVid, 0, 0);
  const a = document.createElement("a"); a.href = c.toDataURL("image/png"); a.download = `shot_${Date.now()}.png`; a.click();
};
$("vpSubInput").onchange = async (e) => {
  const file = e.target.files[0]; if (!file) return;
  let txt = await file.text();
  if (file.name.endsWith(".srt")) txt = "WEBVTT\n\n" + txt.replace(/\r+/g, "").replace(/(\d{2}:\d{2}:\d{2}),(\d{3})/g, "$1.$2");
  wVid.querySelectorAll("track").forEach((t) => t.remove());
  const tr = document.createElement("track");
  tr.kind = "subtitles"; tr.label = file.name; tr.srclang = "ar"; tr.src = URL.createObjectURL(new Blob([txt], { type: "text/vtt" })); tr.default = true;
  wVid.appendChild(tr);
  showToast("تم تحميل الترجمة");
};
wVid.ontimeupdate = () => {
  if (!wVid.duration) return;
  $("playerSeek").value = (wVid.currentTime / wVid.duration) * 100;
  $("vpTime").textContent = `${fmtTime(wVid.currentTime)} / ${fmtTime(wVid.duration)}`;
};
$("playerSeek").oninput = (e) => { if (wVid.duration) wVid.currentTime = (parseFloat(e.target.value) / 100) * wVid.duration; };
wVid.onplay = () => {
  $("vpPlayBtn").innerHTML = `<img src="/assets/icons/pause.svg" class="icon-xs" />`;
  if (!watchSyncLock && wVid.dataset.file) fetch("/api/watch", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ file: wVid.dataset.file, playing: true, time: wVid.currentTime }) });
};
wVid.onpause = () => {
  $("vpPlayBtn").innerHTML = `<img src="/assets/icons/play.svg" class="icon-xs" />`;
  if (!watchSyncLock && wVid.dataset.file) fetch("/api/watch", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ file: wVid.dataset.file, playing: false, time: wVid.currentTime }) });
};
async function syncWatchParty() {
  const res = await fetch("/api/watch"); if (!res.ok) return;
  const w = (await res.json()).watch; if (!w || !w.file) return;
  watchSyncLock = true;
  if (wVid.dataset.file !== w.file) { wVid.dataset.file = w.file; wVid.src = `/api/download?path=${encodeURIComponent(w.file)}&download=0`; }
  if (Math.abs(wVid.currentTime - w.time) > 2.0) wVid.currentTime = w.time;
  if (w.playing && wVid.paused) wVid.play().catch(() => {});
  if (!w.playing && !wVid.paused) wVid.pause();
  setTimeout(() => { watchSyncLock = false; }, 350);
}

// === HD Live Stream Studio ===
let streamTimer = null, localMediaStream = null;
$("streamQual").oninput = (e) => { $("streamQualVal").textContent = e.target.value; };
async function startBroadcast(useScreen) {
  try {
    const targetW = parseInt($("streamRes").value, 10) || 1280;
    const intervalMs = parseInt($("streamFps").value, 10) || 50;
    const quality = (parseInt($("streamQual").value, 10) || 82) / 100;
    const facing = $("streamFacing").value;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      showToast("الكاميرا تتطلب HTTPS على الهاتف — شغّل السيرفر بـ --https أو افتح من https://");
      return;
    }
    localMediaStream = useScreen
      ? await navigator.mediaDevices.getDisplayMedia({ video: { width: { ideal: targetW } } })
      : await navigator.mediaDevices.getUserMedia({ video: { facingMode: facing, width: { ideal: targetW } }, audio: false });
    const vid = $("localStreamPreview");
    vid.srcObject = localMediaStream; vid.classList.remove("hidden");
    $("remoteStreamView").classList.add("hidden"); $("stopStreamBtn").classList.remove("hidden"); $("streamLiveBadge").classList.remove("hidden");
    const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d");
    let busy = false;
    streamTimer = setInterval(() => {
      if (busy || !vid.videoWidth) return;
      busy = true;
      const w = Math.min(targetW, vid.videoWidth), h = Math.round(w * (vid.videoHeight / vid.videoWidth));
      canvas.width = w; canvas.height = h;
      ctx.drawImage(vid, 0, 0, w, h);
      canvas.toBlob((blob) => {
        if (!blob) { busy = false; return; }
        fetch("/api/stream/frame", { method: "POST", body: blob }).finally(() => { busy = false; });
      }, "image/jpeg", quality);
    }, intervalMs);
  } catch (e) { showToast("تعذّر بدء البث: " + e.message); }
}
$("startCamStreamBtn").onclick = () => startBroadcast(false);
$("startScreenStreamBtn").onclick = () => startBroadcast(true);
$("stopStreamBtn").onclick = () => {
  clearInterval(streamTimer); localMediaStream?.getTracks().forEach((t) => t.stop());
  $("localStreamPreview").classList.add("hidden"); $("stopStreamBtn").classList.add("hidden"); $("streamLiveBadge").classList.add("hidden");
  fetch("/api/stream/stop", { method: "POST" });
};
$("watchStreamBtn").onclick = () => {
  const img = $("remoteStreamView"); img.src = "/api/stream/mjpeg?t=" + Date.now(); img.classList.remove("hidden");
  $("streamFullBtn").classList.remove("hidden"); $("streamShotBtn").classList.remove("hidden");
};
$("streamFullBtn").onclick = () => $("remoteStreamView").requestFullscreen?.();
$("streamShotBtn").onclick = () => {
  const img = $("remoteStreamView"); if (!img.naturalWidth) return;
  const c = document.createElement("canvas"); c.width = img.naturalWidth; c.height = img.naturalHeight; c.getContext("2d").drawImage(img, 0, 0);
  const a = document.createElement("a"); a.href = c.toDataURL("image/png"); a.download = `stream_${Date.now()}.png`; a.click();
};

// === Image Lightbox + Inline Text Editor ===
function openPreview(item) {
  const url = `/api/download?path=${encodeURIComponent(item.path)}&download=0`;
  $("previewTitle").textContent = item.name;
  $("previewDownload").href = `/api/download?path=${encodeURIComponent(item.path)}&download=1`;
  const body = $("previewBody");
  body.innerHTML = "";
  $("previewPrevBtn").classList.add("hidden");
  $("previewNextBtn").classList.add("hidden");
  $("previewSaveBtn").classList.add("hidden");
  state.editingPath = null;

  const m = item.mime || "";
  if (m.startsWith("image/")) {
    state.galleryList = state.items.filter((i) => !i.is_dir && (i.mime || "").startsWith("image/"));
    state.galleryIdx = state.galleryList.findIndex((i) => i.path === item.path);
    if (state.galleryList.length > 1) {
      $("previewPrevBtn").classList.remove("hidden");
      $("previewNextBtn").classList.remove("hidden");
    }
    body.innerHTML = `<img src="${url}" alt="" />`;
  } else if (isTextEditable(item)) {
    state.editingPath = item.path;
    $("previewSaveBtn").classList.remove("hidden");
    fetch(url).then((r) => r.text()).then((txt) => {
      const ta = document.createElement("textarea");
      ta.id = "inlineEditorTa";
      ta.value = txt.slice(0, 150000);
      body.appendChild(ta);
    });
  } else {
    body.innerHTML = `<p class="muted">${item.size_human}</p>`;
  }
  $("previewModal").classList.remove("hidden");
}

$("previewPrevBtn").onclick = () => {
  if (!state.galleryList.length) return;
  openPreview(state.galleryList[(state.galleryIdx - 1 + state.galleryList.length) % state.galleryList.length]);
};
$("previewNextBtn").onclick = () => {
  if (!state.galleryList.length) return;
  openPreview(state.galleryList[(state.galleryIdx + 1) % state.galleryList.length]);
};
$("previewSaveBtn").onclick = async () => {
  const ta = $("inlineEditorTa");
  if (!ta || !state.editingPath) return;
  const r = await fetch("/api/save-text", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: state.editingPath, content: ta.value }) });
  const d = await r.json();
  showToast(d.ok ? "تم حفظ الملف بنجاح" : (d.error || "فشل الحفظ"));
  if (d.ok) loadFiles(state.dir);
};

// === Upgraded Chat ===
$("chatSender").value = state.mySender;
$("chatSender").onchange = (e) => {
  state.mySender = e.target.value.trim() || "Device";
  localStorage.setItem("aura_sender", state.mySender);
};

async function loadChat() {
  const res = await fetch("/api/chat"); if (!res.ok) return;
  const data = await res.json();
  const box = $("chatStream");
  box.innerHTML = "";
  (data.messages || []).forEach((m) => {
    const mine = m.sender === state.mySender;
    const div = document.createElement("div");
    div.className = "chat-msg" + (mine ? " mine" : "");
    div.innerHTML = `
      ${m.reply ? `<div class="chat-reply-box">${escapeHtml(m.reply)}</div>` : ""}
      <div>${escapeHtml(m.text)}</div>
      <div class="chat-meta">${escapeHtml(m.sender)} • ${m.time} <button class="btn btn-sm" style="padding:0 5px; font-size:0.7rem; background:transparent; color:inherit;" data-reply>↩</button></div>
    `;
    div.querySelector("[data-reply]").onclick = () => {
      state.replyTo = `${m.sender}: ${m.text.slice(0, 60)}`;
      $("chatReplyText").textContent = state.replyTo;
      $("chatReplyPreview").classList.remove("hidden");
    };
    box.appendChild(div);
  });
  box.scrollTop = box.scrollHeight;
}

$("chatReplyCancel").onclick = () => { state.replyTo = null; $("chatReplyPreview").classList.add("hidden"); };
$("chatClearBtn").onclick = async () => { await fetch("/api/chat", { method: "DELETE" }); loadChat(); };
document.querySelectorAll(".quick-emoji").forEach((b) => {
  b.onclick = () => { $("chatInput").value += b.textContent; $("chatInput").focus(); };
});
$("chatSendBtn").onclick = async () => {
  const text = $("chatInput").value.trim(); if (!text) return;
  await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text, sender: state.mySender, reply: state.replyTo || "" }) });
  $("chatInput").value = "";
  state.replyTo = null; $("chatReplyPreview").classList.add("hidden");
  loadChat();
};
$("chatInput").onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("chatSendBtn").click(); } };

// === Uploads, Clipboard, Bridge, Terminal, Controls ===
function uploadFiles(files) {
  const arr = Array.from(files); if (!arr.length) return;
  $("uploadProgressWrap").classList.remove("hidden");
  let idx = 0;
  function next() {
    if (idx >= arr.length) { $("uploadProgressWrap").classList.add("hidden"); showToast(i18n[state.lang].uploaded); fetchInfo(); return; }
    const file = arr[idx++];
    $("uploadFileName").textContent = file.name; $("uploadPercent").textContent = "0%"; $("uploadBar").style.width = "0%";
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `/api/upload?dir=${encodeURIComponent(state.dir)}`);
    xhr.setRequestHeader("X-File-Name", encodeURIComponent(file.name));
    xhr.setRequestHeader("X-Target-Dir", encodeURIComponent(state.dir));
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) { const p = Math.round((e.loaded / e.total) * 100); $("uploadPercent").textContent = `${p}%`; $("uploadBar").style.width = `${p}%`; } };
    xhr.onload = () => next();
    xhr.onerror = () => { showToast("خطأ في الرفع"); next(); };
    xhr.send(file);
  }
  next();
}

async function loadClipboard() {
  const res = await fetch("/api/clipboard"); if (!res.ok) return;
  const list = $("clipList"); list.innerHTML = "";
  ((await res.json()).items || []).slice().reverse().forEach((c) => {
    const card = document.createElement("div"); card.className = "clip-card glass";
    card.innerHTML = `<div style="flex:1"><div class="clip-text">${escapeHtml(c.text)}</div><div class="clip-meta">${escapeHtml(c.sender)} • ${c.time}</div></div><div class="file-actions"><button class="btn btn-sm btn-ghost copy-c"><img src="/assets/icons/copy.svg" class="icon-xs" /></button><button class="btn btn-sm btn-danger del-c"><img src="/assets/icons/trash.svg" class="icon-xs" /></button></div>`;
    card.querySelector(".copy-c").onclick = () => { navigator.clipboard?.writeText(c.text); showToast(i18n[state.lang].copied); };
    card.querySelector(".del-c").onclick = async () => { await fetch(`/api/clipboard?id=${c.id}`, { method: "DELETE" }); loadClipboard(); };
    list.appendChild(card);
  });
}

async function connectBridge(dir = "") {
  const remote = $("remoteUrlInput").value.trim().replace(/\/+$/, "");
  const pin = $("remotePinInput").value.trim();
  if (!remote) return;
  localStorage.setItem("aura_remote_url", remote);
  const data = await (await fetch(`/api/bridge/list?remote=${encodeURIComponent(remote)}&dir=${encodeURIComponent(dir)}&pin=${encodeURIComponent(pin)}`)).json();
  const list = $("bridgeList"); list.innerHTML = "";
  if (!data.ok) { list.innerHTML = `<div class="empty-state glass">${escapeHtml(data.error || "تعذّر الاتصال")}</div>`; return; }
  (data.items || []).forEach((item) => {
    const row = document.createElement("div"); row.className = "file-row";
    row.innerHTML = `<div class="file-main"><div class="file-icon-box"><img src="${iconFor(item)}" class="icon-md" /></div><div class="file-meta"><div class="file-name">${escapeHtml(item.name)}</div><div class="file-sub">${item.is_dir ? "مجلد" : item.size_human}</div></div></div><div class="file-actions">${!item.is_dir ? `<button class="btn btn-sm btn-primary pull-btn">${i18n[state.lang].pullToPc}</button>` : ""}</div>`;
    if (item.is_dir) row.querySelector(".file-main").onclick = () => connectBridge(item.path);
    else row.querySelector(".pull-btn").onclick = async () => {
      const d = await (await fetch("/api/bridge/pull", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ remote, path: item.path, pin }) })).json();
      showToast(d.ok ? i18n[state.lang].pulledOk : (d.error || "فشل الجلب"));
      if (d.ok) loadFiles(state.dir);
    };
    list.appendChild(row);
  });
}

if ($("themeSelect")) { $("themeSelect").value = state.theme; $("themeSelect").onchange = (e) => applyTheme(e.target.value); }
$("langBtn").onclick = () => applyLang(state.lang === "ar" ? "en" : "ar");
$("refreshBtn").onclick = () => fetchInfo();
$("searchInput").oninput = () => renderFiles();
$("fileInput").onchange = (e) => uploadFiles(e.target.files);
$("previewClose").onclick = () => { $("previewBody").innerHTML = ""; $("previewModal").classList.add("hidden"); };
$("qrBtn").onclick = () => $("qrModal").classList.remove("hidden");
$("qrClose").onclick = () => $("qrModal").classList.add("hidden");
$("copyUrlBtn").onclick = () => { navigator.clipboard?.writeText(state.networkUrl); showToast(i18n[state.lang].copied); };
$("copyGuestBtn").onclick = () => { navigator.clipboard?.writeText(state.networkUrl + "/guest"); showToast("تم نسخ رابط الضيوف"); };
$("copyTermuxCmdBtn").onclick = () => { navigator.clipboard?.writeText($("termuxOneLiner").textContent); showToast(i18n[state.lang].copied); };
$("pingTestBtn").onclick = async () => { const t0 = performance.now(); await fetch("/api/ping"); showToast(`سرعة الاستجابة: ${Math.round(performance.now() - t0)} ms`); };
$("bridgeConnectBtn").onclick = () => connectBridge("");
$("bridgeDiscoverBtn").onclick = async () => {
  showToast("جارٍ البحث عن الأجهزة...");
  const d = await (await fetch("/api/bridge/discover")).json();
  const peer = (d.peers || []).find((p) => p.platform === "android-termux") || (d.peers || [])[0];
  if (peer) { $("remoteUrlInput").value = peer.url; showToast("تم العثور على: " + peer.device); connectBridge(""); }
  else showToast("لم يتم العثور على أجهزة تعمل حالياً");
};
$("bridgeSyncBtn").onclick = async () => {
  const remote = $("remoteUrlInput").value.trim().replace(/\/+$/, ""); if (!remote) return showToast("أدخل رابط الجهاز أولاً");
  const d = await (await fetch("/api/bridge/sync", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ remote, pin: $("remotePinInput").value.trim() }) })).json();
  showToast(d.ok ? `تمت المزامنة (جلب ${d.pulled}، إرسال ${d.pushed})` : (d.error || "فشلت المزامنة"));
  if (d.ok) loadFiles(state.dir);
};
$("zipSelectedBtn").onclick = async () => {
  const res = await fetch("/api/zip", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ paths: Array.from(state.selected) }) });
  if (!res.ok) return showToast("فشل ضغط الملفات");
  const a = document.createElement("a"); a.href = URL.createObjectURL(await res.blob()); a.download = "AuraDrop-Bundle.zip"; a.click();
};
$("mkdirBtn").onclick = async () => {
  const name = prompt(i18n[state.lang].folderPrompt);
  if (name) { await fetch("/api/mkdir", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ dir: state.dir, name }) }); loadFiles(state.dir); }
};
$("clipSendBtn").onclick = async () => {
  const text = $("clipInput").value.trim();
  if (text) { await fetch("/api/clipboard", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text, sender: $("clipSender").value || state.mySender }) }); $("clipInput").value = ""; loadClipboard(); }
};
let termCwd = "";
async function runTermCmd(cmd) {
  const d = await (await fetch("/api/terminal", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ cmd, cwd: termCwd }) })).json();
  termCwd = d.cwd || termCwd;
  $("termOutput").textContent = `$ ${cmd}\n[${termCwd}]\n${d.stdout || ""}${d.stderr ? "\n" + d.stderr : ""}`;
}
$("termRunBtn").onclick = () => runTermCmd($("termCmdInput").value);
$("termCmdInput").onkeydown = (e) => { if (e.key === "Enter") runTermCmd($("termCmdInput").value); };
document.querySelectorAll(".term-quick").forEach((b) => { b.onclick = () => { $("termCmdInput").value = b.dataset.cmd; runTermCmd(b.dataset.cmd); }; });
document.querySelectorAll(".pc-act").forEach((btn) => {
  btn.onclick = async () => {
    const d = await (await fetch("/api/system/control", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: btn.dataset.act }) })).json();
    showToast(d.ok ? "تم التنفيذ" : "تعذّر التنفيذ");
  };
});
$("pinSubmit").onclick = async () => {
  const res = await fetch("/api/auth", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pin: $("pinInput").value.trim() }) });
  if (res.ok) { $("pinError").textContent = ""; fetchInfo(); } else { $("pinError").textContent = "رمز غير صحيح"; }
};
document.querySelectorAll(".tab").forEach((t) => {
  t.onclick = () => {
    document.querySelectorAll(".tab").forEach((x) => x.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((x) => x.classList.remove("active"));
    t.classList.add("active");
    $(`tab-${t.dataset.tab}`).classList.add("active");
    if (t.dataset.tab === "chat") {
      state.unreadChat = 0;
      $("chatUnread").classList.add("hidden");
    }
  };
});
const dz = $("dropZone");
dz.ondragover = (e) => { e.preventDefault(); dz.classList.add("dragover"); };
dz.ondragleave = () => dz.classList.remove("dragover");
dz.ondrop = (e) => { e.preventDefault(); dz.classList.remove("dragover"); uploadFiles(e.dataTransfer.files); };

if (window.EventSource) {
  const es = new EventSource("/api/events");
  es.addEventListener("update", (e) => {
    try {
      const ev = JSON.parse(e.data);
      if (ev.type === "clipboard") loadClipboard();
      if (ev.type === "chat") {
        loadChat();
        if (!$("tab-chat").classList.contains("active")) {
          state.unreadChat += 1;
          $("chatUnread").textContent = state.unreadChat;
          $("chatUnread").classList.remove("hidden");
        }
      }
      if (ev.type === "watch" && $("tab-watch").classList.contains("active")) syncWatchParty();
      if (ev.type === "files") loadFiles(state.dir);
    } catch (_) {}
  });
}

applyTheme(state.theme);
applyLang(state.lang);
fetchInfo();

// === 1-Second Automatic Sync ===
let autoSyncTimer = null;
let autoSyncBusy = false;
const autoToggle = $("autoSyncToggle");
if (autoToggle) {
  autoToggle.onchange = () => {
    clearInterval(autoSyncTimer);
    if (!autoToggle.checked) {
      showToast("تم إيقاف المزامنة التلقائية");
      return;
    }
    showToast("تم تفعيل المزامنة التلقائية كل ثانية");
    autoSyncTimer = setInterval(async () => {
      if (autoSyncBusy) return;
      const remote = $("remoteUrlInput").value.trim().replace(/\/+$/, "");
      if (!remote) return;
      autoSyncBusy = true;
      try {
        const d = await (await fetch("/api/bridge/sync", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ remote, pin: $("remotePinInput").value.trim() }),
        })).json();
        if (d.ok && (d.pulled > 0 || d.pushed > 0)) {
          loadFiles(state.dir);
        }
      } catch (_) {}
      autoSyncBusy = false;
    }, 1000);
  };
}


// === Pro Upgrades: Grid View, Rename, Chunked Upload with Speed/ETA, Custom Audio, Shortcuts ===
state.gridView = localStorage.getItem("aura_grid") === "1";
if ($("fileList")) $("fileList").classList.toggle("grid-view", state.gridView);
if ($("viewToggleBtn")) {
  $("viewToggleBtn").onclick = () => {
    state.gridView = !state.gridView;
    localStorage.setItem("aura_grid", state.gridView ? "1" : "0");
    $("fileList").classList.toggle("grid-view", state.gridView);
    renderFiles();
  };
}

// Wrap renderFiles to add Rename button + lazy thumbnails in Grid View
const _baseRenderFiles = renderFiles;
renderFiles = function() {
  _baseRenderFiles();
  if (!$("fileList")) return;
  const rows = $("fileList").querySelectorAll(".file-row");
  const all = getFilteredSorted().slice(0, state.limit);
  rows.forEach((row, idx) => {
    const item = all[idx];
    if (!item) return;
    if (state.gridView && !item.is_dir && (item.mime || "").startsWith("image/")) {
      const box = row.querySelector(".file-icon-box");
      if (box) box.innerHTML = `<img src="/api/download?path=${encodeURIComponent(item.path)}&download=0" class="thumb" loading="lazy" alt="" />`;
    }
    const acts = row.querySelector(".file-actions");
    if (acts && !acts.querySelector(".ren-btn")) {
      const ren = document.createElement("button");
      ren.className = "btn btn-sm btn-ghost ren-btn";
      ren.title = "إعادة تسمية";
      ren.innerHTML = `<img src="/assets/icons/edit.svg" class="icon-xs" />`;
      ren.onclick = async () => {
        const newName = prompt("الاسم الجديد:", item.name);
        if (!newName || newName === item.name) return;
        const d = await (await fetch("/api/rename", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: item.path, new_name: newName }) })).json();
        showToast(d.ok ? "تمت إعادة التسمية" : (d.error || "فشل"));
        if (d.ok) loadFiles(state.dir);
      };
      acts.insertBefore(ren, acts.lastElementChild);
    }
  });
};

// Folder upload support
if ($("folderInput")) {
  $("folderInput").onchange = (e) => uploadFiles(e.target.files);
}

// Upgrade uploadFiles with chunked upload (>4MB) + Speed (MB/s) & ETA
uploadFiles = async function(files) {
  const arr = Array.from(files);
  if (!arr.length) return;
  $("uploadProgressWrap").classList.remove("hidden");
  const CHUNK_SIZE = 2 * 1024 * 1024;

  for (const file of arr) {
    const tStart = performance.now();
    const relName = file.webkitRelativePath || file.name;
    $("uploadFileName").textContent = relName;
    if (file.size <= CHUNK_SIZE) {
      await new Promise((resolve) => {
        const xhr = new XMLHttpRequest();
        xhr.open("POST", `/api/upload?dir=${encodeURIComponent(state.dir)}`);
        xhr.setRequestHeader("X-File-Name", encodeURIComponent(file.name));
        xhr.setRequestHeader("X-Target-Dir", encodeURIComponent(state.dir));
        xhr.upload.onprogress = (e) => {
          if (e.lengthComputable) {
            const pct = Math.round((e.loaded / e.total) * 100);
            const mbps = ((e.loaded / 1048576) / Math.max(0.1, (performance.now() - tStart) / 1000)).toFixed(1);
            $("uploadPercent").textContent = `${pct}% • ${mbps} MB/s`;
            $("uploadBar").style.width = `${pct}%`;
          }
        };
        xhr.onload = resolve;
        xhr.onerror = resolve;
        xhr.send(file);
      });
    } else {
      const uploadId = Date.now() + "_" + Math.random().toString(36).slice(2, 8);
      let offset = 0;
      while (offset < file.size) {
        const slice = file.slice(offset, offset + CHUNK_SIZE);
        await fetch(`/api/upload/chunk?id=${uploadId}&offset=${offset}&total=${file.size}&dir=${encodeURIComponent(state.dir)}`, {
          method: "POST",
          headers: { "X-File-Name": encodeURIComponent(file.name) },
          body: slice,
        });
        offset += slice.size;
        const elapsed = Math.max(0.1, (performance.now() - tStart) / 1000);
        const speed = offset / elapsed;
        const eta = Math.round((file.size - offset) / Math.max(1, speed));
        const pct = Math.round((offset / file.size) * 100);
        $("uploadPercent").textContent = `${pct}% • ${(speed / 1048576).toFixed(1)} MB/s • ${eta}s`;
        $("uploadBar").style.width = `${pct}%`;
      }
    }
  }
  $("uploadProgressWrap").classList.add("hidden");
  showToast(i18n[state.lang].uploaded);
  fetchInfo();
};

// Custom Audio Bar Controls
$("audioPlayBtn").onclick = () => { miniAud.paused ? miniAud.play() : miniAud.pause(); };
miniAud.onplay = () => { $("audioPlayBtn").innerHTML = `<img src="/assets/icons/pause.svg" class="icon-xs" />`; };
miniAud.onpause = () => { $("audioPlayBtn").innerHTML = `<img src="/assets/icons/play.svg" class="icon-xs" />`; };
miniAud.ontimeupdate = () => {
  if (!miniAud.duration) return;
  $("audioSeek").value = (miniAud.currentTime / miniAud.duration) * 100;
  $("audioTime").textContent = `${fmtTime(miniAud.currentTime)} / ${fmtTime(miniAud.duration)}`;
};
$("audioSeek").oninput = (e) => { if (miniAud.duration) miniAud.currentTime = (parseFloat(e.target.value) / 100) * miniAud.duration; };
$("audioSpeed").onchange = (e) => { miniAud.playbackRate = parseFloat(e.target.value); };
$("audioLoopBtn").onclick = () => {
  miniAud.loop = !miniAud.loop;
  $("audioLoopBtn").classList.toggle("btn-primary", miniAud.loop);
  showToast(miniAud.loop ? "تكرار المقطع: مفعّل" : "تكرار المقطع: متوقف");
};

// Video Player Loop, Theater, Resume Position, and Keyboard Shortcuts
$("vpLoopBtn").onclick = () => {
  wVid.loop = !wVid.loop;
  $("vpLoopBtn").classList.toggle("btn-primary", wVid.loop);
};
$("vpTheaterBtn").onclick = () => { $("proPlayer").classList.toggle("theater"); };
wVid.addEventListener("loadedmetadata", () => {
  const saved = parseFloat(localStorage.getItem("aura_pos_" + wVid.dataset.file) || "0");
  if (saved > 5 && saved < (wVid.duration - 5)) wVid.currentTime = saved;
});
wVid.addEventListener("timeupdate", () => {
  if (wVid.dataset.file && wVid.currentTime > 5) {
    localStorage.setItem("aura_pos_" + wVid.dataset.file, String(Math.floor(wVid.currentTime)));
  }
});

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    $("previewModal").classList.add("hidden");
    $("qrModal").classList.add("hidden");
  }
  if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) {
    e.preventDefault();
    $("searchInput").focus();
  }
  if ($("tab-watch").classList.contains("active") && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) {
    if (e.code === "Space") { e.preventDefault(); $("vpPlayBtn").click(); }
    if (e.key === "ArrowRight") wVid.currentTime += 10;
    if (e.key === "ArrowLeft") wVid.currentTime = Math.max(0, wVid.currentTime - 10);
    if (e.key.toLowerCase() === "f") $("vpFullBtn").click();
  }
});

// === Short /j URL + QR SVG + Tier Switcher + Offline Translator + Multi-User WebRTC Call ===
const _origFetchInfo2 = fetchInfo;
fetchInfo = async function() {
  await _origFetchInfo2();
  const shortUrl = state.networkUrl + "/j";
  $("networkUrlBox").textContent = shortUrl;
  const qrImg = $("qrSvgImg");
  if (qrImg) qrImg.src = `/api/qr.svg?text=${encodeURIComponent(shortUrl)}`;
};
$("copyUrlBtn").onclick = () => { navigator.clipboard?.writeText(state.networkUrl + "/j"); showToast(i18n[state.lang].copied); };

// Tier Switcher
const curTier = new URLSearchParams(location.search).get("tier") || localStorage.getItem("aura_tier") || "lite";
if ($("tierSelect")) {
  $("tierSelect").value = curTier;
  $("tierSelect").onchange = (e) => {
    localStorage.setItem("aura_tier", e.target.value);
    location.href = `/?tier=${e.target.value}`;
  };
}

// Mobile bottom dock sync
document.querySelectorAll(".dock-btn").forEach((b) => {
  b.onclick = () => {
    document.querySelector(`.tab[data-tab="${b.dataset.tab}"]`)?.click();
    document.querySelectorAll(".dock-btn").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
  };
});

// Offline Translator
if ($("transBtn")) {
  $("transBtn").onclick = async () => {
    const txt = $("transInput").value.trim(); if (!txt) return;
    const d = await (await fetch("/api/translate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: txt }) })).json();
    $("transResult").textContent = d.result || "";
    $("transResult").classList.remove("hidden");
  };
}

// Multi-User WebRTC LAN Call (Audio + Video)
const rtcPeers = {};
let rtcLocalStream = null;
const myRtcId = "peer_" + Math.random().toString(36).slice(2, 9);

function addCallTile(id, label, stream, muted = false) {
  let tile = document.getElementById("tile_" + id);
  if (!tile) {
    tile = document.createElement("div");
    tile.id = "tile_" + id;
    tile.className = "call-tile";
    tile.innerHTML = `<video autoplay playsinline ${muted ? "muted" : ""}></video><span class="call-label">${escapeHtml(label)}</span>`;
    $("callGrid").appendChild(tile);
  }
  tile.querySelector("video").srcObject = stream;
}

function createPeerConn(remoteId, remoteName, initiator) {
  if (rtcPeers[remoteId]) return rtcPeers[remoteId];
  const pc = new RTCPeerConnection({ iceServers: [] });
  rtcPeers[remoteId] = pc;
  if (rtcLocalStream) rtcLocalStream.getTracks().forEach((t) => pc.addTrack(t, rtcLocalStream));
  pc.ontrack = (e) => addCallTile(remoteId, remoteName || remoteId, e.streams[0]);
  pc.onicecandidate = (e) => {
    if (e.candidate) {
      fetch("/api/rtc/signal", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind: "ice", peer_id: myRtcId, target: remoteId, candidate: e.candidate }) });
    }
  };
  if (initiator) {
    pc.createOffer().then((offer) => pc.setLocalDescription(offer)).then(() => {
      fetch("/api/rtc/signal", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind: "offer", peer_id: myRtcId, name: state.mySender, target: remoteId, sdp: pc.localDescription }) });
    });
  }
  return pc;
}

if ($("callJoinBtn")) {
  $("callJoinBtn").onclick = async () => {
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        showToast("المكالمة تتطلب HTTPS على الهاتف — شغّل السيرفر بـ --https");
        return;
      }
      rtcLocalStream = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 1280 }, frameRate: { ideal: 30 } }, audio: true });
      addCallTile("local", state.mySender + " (أنت)", rtcLocalStream, true);
      $("callJoinBtn").classList.add("hidden");
      $("callMicBtn").classList.remove("hidden");
      $("callCamBtn").classList.remove("hidden");
      $("callLeaveBtn").classList.remove("hidden");
      const res = await (await fetch("/api/rtc/signal", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind: "join", peer_id: myRtcId, name: state.mySender }) })).json();
      (res.peers || []).forEach((p) => { if (p.peer_id !== myRtcId) createPeerConn(p.peer_id, p.name, true); });
    } catch (e) { showToast("تعذّر فتح الكاميرا/الميكروفون: " + e.message); }
  };
  $("callMicBtn").onclick = () => {
    const t = rtcLocalStream?.getAudioTracks()[0]; if (!t) return;
    t.enabled = !t.enabled; $("callMicBtn").textContent = t.enabled ? "كتم الميكروفون" : "تشغيل الميكروفون";
  };
  $("callCamBtn").onclick = () => {
    const t = rtcLocalStream?.getVideoTracks()[0]; if (!t) return;
    t.enabled = !t.enabled; $("callCamBtn").textContent = t.enabled ? "إيقاف الكاميرا" : "تشغيل الكاميرا";
  };
  $("callLeaveBtn").onclick = () => {
    Object.values(rtcPeers).forEach((pc) => pc.close());
    Object.keys(rtcPeers).forEach((k) => delete rtcPeers[k]);
    rtcLocalStream?.getTracks().forEach((t) => t.stop());
    rtcLocalStream = null;
    $("callGrid").innerHTML = "";
    $("callJoinBtn").classList.remove("hidden");
    $("callMicBtn").classList.add("hidden"); $("callCamBtn").classList.add("hidden"); $("callLeaveBtn").classList.add("hidden");
    fetch("/api/rtc/signal", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind: "leave", peer_id: myRtcId }) });
  };
}

if (window.EventSource) {
  const rtcEs = new EventSource("/api/events");
  rtcEs.addEventListener("update", async (e) => {
    try {
      const ev = JSON.parse(e.data);
      if (ev.type !== "rtc" || !rtcLocalStream) return;
      const d = ev.data;
      if (d.from === myRtcId) return;
      if (d.target && d.target !== myRtcId) return;
      if (d.kind === "offer") {
        const pc = createPeerConn(d.from, d.name, false);
        await pc.setRemoteDescription(new RTCSessionDescription(d.sdp));
        const ans = await pc.createAnswer();
        await pc.setLocalDescription(ans);
        await fetch("/api/rtc/signal", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind: "answer", peer_id: myRtcId, name: state.mySender, target: d.from, sdp: pc.localDescription }) });
      } else if (d.kind === "answer" && rtcPeers[d.from]) {
        await rtcPeers[d.from].setRemoteDescription(new RTCSessionDescription(d.sdp));
      } else if (d.kind === "ice" && rtcPeers[d.from] && d.candidate) {
        await rtcPeers[d.from].addIceCandidate(new RTCIceCandidate(d.candidate));
      } else if (d.kind === "leave" && rtcPeers[d.from]) {
        rtcPeers[d.from].close();
        delete rtcPeers[d.from];
        document.getElementById("tile_" + d.from)?.remove();
      }
    } catch (_) {}
  });
}

// === AuraDrop Parallel Worker (Web CPU) + 4-Stream Upload + wse.monaim ===
const _origFetchInfo3 = fetchInfo;
fetchInfo = async function() {
  await _origFetchInfo3();
  const port = state.networkUrl.split(":").pop();
  if ($("shortDomainBox")) $("shortDomainBox").textContent = `http://wse.monaim:${port}/j`;
};

const auraWorker = window.Worker ? new Worker("/worker.js") : null;
if (auraWorker) {
  uploadFiles = async function(files) {
    const arr = Array.from(files);
    if (!arr.length) return;
    $("uploadProgressWrap").classList.remove("hidden");
    const CHUNK_SIZE = 2 * 1024 * 1024;

    for (const file of arr) {
      const tStart = performance.now();
      $("uploadFileName").textContent = file.webkitRelativePath || file.name;
      if (file.size <= CHUNK_SIZE) {
        await new Promise((res) => {
          const x = new XMLHttpRequest();
          x.open("POST", `/api/upload?dir=${encodeURIComponent(state.dir)}`);
          x.setRequestHeader("X-File-Name", encodeURIComponent(file.name));
          x.setRequestHeader("X-Target-Dir", encodeURIComponent(state.dir));
          x.upload.onprogress = (e) => {
            if (e.lengthComputable) {
              const p = Math.round((e.loaded / e.total) * 100);
              $("uploadPercent").textContent = `${p}%`;
              $("uploadBar").style.width = `${p}%`;
            }
          };
          x.onload = res; x.onerror = res; x.send(file);
        });
      } else {
        const plan = await new Promise((res) => {
          const reqId = Math.random().toString(36).slice(2);
          const onMsg = (ev) => { if (ev.data.id === reqId) { auraWorker.removeEventListener("message", onMsg); res(ev.data); } };
          auraWorker.addEventListener("message", onMsg);
          auraWorker.postMessage({ id: reqId, type: "slice_and_hash", file, chunkSize: CHUNK_SIZE });
        });
        const chunks = plan.chunks || [];
        const uploadId = Date.now() + "_" + Math.random().toString(36).slice(2, 7);
        let doneBytes = 0;
        let cursor = 0;
        async function workerPool() {
          while (cursor < chunks.length) {
            const c = chunks[cursor++];
            await fetch(`/api/upload/chunk?id=${uploadId}&offset=${c.offset}&total=${file.size}&dir=${encodeURIComponent(state.dir)}`, {
              method: "POST",
              headers: { "X-File-Name": encodeURIComponent(file.name) },
              body: file.slice(c.offset, c.end),
            });
            doneBytes += (c.end - c.offset);
            const sec = Math.max(0.1, (performance.now() - tStart) / 1000);
            const mbps = (doneBytes / 1048576 / sec).toFixed(1);
            const pct = Math.min(100, Math.round((doneBytes / file.size) * 100));
            $("uploadPercent").textContent = `${pct}% • ${mbps} MB/s`;
            $("uploadBar").style.width = `${pct}%`;
          }
        }
        await Promise.all([workerPool(), workerPool(), workerPool(), workerPool()]);
      }
    }
    $("uploadProgressWrap").classList.add("hidden");
    showToast(i18n[state.lang].uploaded);
    fetchInfo();
  };
}

if ($("organizeBtn")) {
  $("organizeBtn").onclick = async () => {
    const d = await (await fetch("/api/files/organize", { method: "POST" })).json();
    showToast(`تم تنظيم ${d.moved || 0} ملف في مجلدات`);
    loadFiles(state.dir);
  };
}
if ($("dupBtn")) {
  $("dupBtn").onclick = async () => {
    const d = await (await fetch("/api/files/duplicates")).json();
    const g = d.groups || [];
    if (!g.length) return showToast("لا توجد ملفات مكررة");
    alert("ملفات مكررة (C++ Checksum):\n" + g.map((grp) => grp.map((x) => x.path).join(" == ")).join("\n"));
  };
}

// === v10.0: Live Interactive PTY Terminal & Auto-Pilot UI ===
let ptyActive = false;
if ($("ptyStartBtn")) {
  $("ptyStartBtn").onclick = async () => {
    const d = await (await fetch("/api/pty/start", { method: "POST" })).json();
    if (d.ok) {
      ptyActive = true;
      $("termOutput").textContent = (d.history || "") + "\n[Live PTY Session Started]\n";
      showToast("تم تشغيل جلسة الطرفية الحية");
    }
  };
  $("ptyStopBtn").onclick = async () => {
    await fetch("/api/pty/stop", { method: "POST" });
    ptyActive = false;
    showToast("تم إغلاق الجلسة");
  };
  $("ptyCtrlCBtn").onclick = () => fetch("/api/pty/input", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ data: "\u0003" }) });
  $("ptyOpenGuiBtn").onclick = async () => {
    const d = await (await fetch("/api/pty/open_gui", { method: "POST" })).json();
    showToast(d.detail || "Done");
  };
  const _origRunTerm = runTermCmd;
  runTermCmd = async function(cmd) {
    if (ptyActive) {
      await fetch("/api/pty/input", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ data: cmd + "\n" }) });
      $("termCmdInput").value = "";
      return;
    }
    return _origRunTerm(cmd);
  };
  $("termRunBtn").onclick = () => runTermCmd($("termCmdInput").value);
  $("termCmdInput").onkeydown = (e) => { if (e.key === "Enter") runTermCmd($("termCmdInput").value); };
  document.querySelectorAll(".term-quick").forEach((b) => { b.onclick = () => { $("termCmdInput").value = b.dataset.cmd; runTermCmd(b.dataset.cmd); }; });
}

async function loadAutopilot() {
  const res = await fetch("/api/autopilot"); if (!res.ok) return;
  const d = await res.json();
  if ($("apOrganize")) $("apOrganize").checked = !!d.rules.auto_organize_on_upload;
    if ($("apChecksum")) $("apChecksum").checked = !!d.rules.auto_checksum_log;
  const list = $("apLogList"); if (!list) return;
  list.innerHTML = "";
  (d.log || []).slice(0, 12).forEach((item) => {
    const row = document.createElement("div"); row.className = "clip-card glass";
    row.innerHTML = `<span><strong>${escapeHtml(item.action)}</strong>: ${escapeHtml(item.detail)}</span><span class="muted">${item.time}</span>`;
    list.appendChild(row);
  });
}
["apOrganize", "apChecksum"].forEach((id) => {
  if ($(id)) {
    $(id).onchange = async () => {
      await fetch("/api/autopilot", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          auto_organize_on_upload: $("apOrganize").checked,
                    auto_checksum_log: $("apChecksum").checked,
        }),
      });
      showToast("تم تحديث قواعد الأتمتة");
    };
  }
});

if (window.EventSource) {
  const ptyEs = new EventSource("/api/events");
  ptyEs.addEventListener("update", (e) => {
    try {
      const ev = JSON.parse(e.data);
      if (ev.type === "pty_output" && ev.data?.text) {
        const out = $("termOutput");
        out.textContent += ev.data.text;
        out.scrollTop = out.scrollHeight;
      }
      if (ev.type === "autopilot") loadAutopilot();
    } catch (_) {}
  });
}
loadAutopilot();

// Manual OCR inside Image Preview Modal
const _origOpenPreview = openPreview;
openPreview = function(item) {
  _origOpenPreview(item);
  const ocrModalBtn = $("previewOcrBtn");
  if (!ocrModalBtn) return;
  const isImg = (item.mime || "").startsWith("image/");
  ocrModalBtn.classList.toggle("hidden", !isImg);
  ocrModalBtn.onclick = async () => {
    showToast("جارٍ استخراج النص...");
    const d = await (await fetch("/api/ocr", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: item.path, to_clipboard: true }) })).json();
    if (d.ok) { alert(d.text || "(لم يُعثر على نص)"); loadClipboard(); } else showToast(d.error || "OCR failed");
  };
};

// === Custom Server Domain & QR Sync ===
const _origFetchInfo4 = fetchInfo;
fetchInfo = async function() {
  await _origFetchInfo4();
  const res = await (await fetch("/api/info")).json();
  const dom = res.custom_domain || "wse.monaim";
  const port = res.port || 8090;
  if ($("customDomainInput") && !$("customDomainInput").value) $("customDomainInput").value = dom;
  if ($("shortDomainBox")) $("shortDomainBox").textContent = `http://${dom}:${port}/j`;
};
if ($("saveDomainBtn")) {
  $("saveDomainBtn").onclick = async () => {
    const dom = $("customDomainInput").value.trim(); if (!dom) return;
    const d = await (await fetch("/api/config/domain", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ domain: dom }) })).json();
    if (d.ok) {
      const port = state.networkUrl.split(":").pop();
      const full = `http://${d.domain}:${port}/j`;
      $("shortDomainBox").textContent = full;
      if ($("qrSvgImg")) $("qrSvgImg").src = `/api/qr.svg?text=${encodeURIComponent(full)}`;
      showToast("تم تخصيص الرابط: " + full);
    }
  };
}

// === v18.0 Settings Modal & Multi-Broadcaster Streams ===
if ($("settingsBtn")) {
  $("settingsBtn").onclick = () => $("settingsModal").classList.remove("hidden");
  $("settingsClose").onclick = () => $("settingsModal").classList.add("hidden");
}
const myStreamId = "st_" + Math.random().toString(36).slice(2, 8);
startBroadcast = async function(useScreen) {
  try {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      showToast("الكاميرا تتطلب HTTPS على الهاتف — شغّل السيرفر بـ --https");
      return;
    }
    const targetW = parseInt($("streamRes").value, 10) || 1280;
    const intervalMs = parseInt($("streamFps").value, 10) || 50;
    const quality = (parseInt($("streamQual").value, 10) || 82) / 100;
    const facing = $("streamFacing").value;
    localMediaStream = useScreen
      ? await navigator.mediaDevices.getDisplayMedia({ video: { width: { ideal: targetW } } })
      : await navigator.mediaDevices.getUserMedia({ video: { facingMode: facing, width: { ideal: targetW } }, audio: false });
    const vid = $("localStreamPreview");
    vid.srcObject = localMediaStream; vid.classList.remove("hidden");
    $("remoteStreamView").classList.add("hidden"); $("stopStreamBtn").classList.remove("hidden"); $("streamLiveBadge").classList.remove("hidden");
    const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d");
    let busy = false;
    streamTimer = setInterval(() => {
      if (busy || !vid.videoWidth) return;
      busy = true;
      const w = Math.min(targetW, vid.videoWidth), h = Math.round(w * (vid.videoHeight / vid.videoWidth));
      canvas.width = w; canvas.height = h;
      ctx.drawImage(vid, 0, 0, w, h);
      canvas.toBlob((blob) => {
        if (!blob) { busy = false; return; }
        fetch(`/api/stream/frame?id=${myStreamId}&name=${encodeURIComponent(state.mySender)}`, { method: "POST", body: blob }).finally(() => { busy = false; });
      }, "image/jpeg", quality);
    }, intervalMs);
  } catch (e) { showToast("تعذّر بدء البث: " + e.message); }
};
$("stopStreamBtn").onclick = () => {
  clearInterval(streamTimer); localMediaStream?.getTracks().forEach((t) => t.stop());
  $("localStreamPreview").classList.add("hidden"); $("stopStreamBtn").classList.add("hidden"); $("streamLiveBadge").classList.add("hidden");
  fetch(`/api/stream/stop?id=${myStreamId}`, { method: "POST" });
};
async function refreshActiveStreams() {
  const box = $("activeStreamsList"); if (!box) return;
  const d = await (await fetch("/api/stream/list")).json();
  box.innerHTML = "";
  (d.streams || []).forEach((st) => {
    const b = document.createElement("button");
    b.className = "btn btn-sm btn-primary";
    b.textContent = "مشاهدة بث: " + st.name;
    b.onclick = () => {
      const img = $("remoteStreamView");
      img.src = `/api/stream/mjpeg?id=${encodeURIComponent(st.id)}&t=${Date.now()}`;
      img.classList.remove("hidden");
      $("streamFullBtn").classList.remove("hidden"); $("streamShotBtn").classList.remove("hidden");
    };
    box.appendChild(b);
  });
}
$("watchStreamBtn").onclick = () => refreshActiveStreams();
