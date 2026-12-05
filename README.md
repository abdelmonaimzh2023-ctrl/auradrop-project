<p align="center">
  <img src="web/assets/icons/app-logo.svg" width="84" height="84" alt="AuraDrop Pro Logo" />
</p>

<h1 align="center">AuraDrop Pro</h1>

<p align="center">
  <strong>منصة مشاركة ملفات، بث مباشر 60 FPS، مكالمات فيديو، وطرفية حية عبر الشبكة المحلية — بدون إنترنت</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Engine-Python%20%2B%20C%2B%2B17-2563EB?style=flat-square" />
  <img src="https://img.shields.io/badge/Platforms-Android%20%7C%20Linux%20%7C%20Windows%20%7C%20Termux-10B981?style=flat-square" />
  <img src="https://img.shields.io/badge/Offline-100%25%20Ready-F59E0B?style=flat-square" />
</p>

---

## المميزات الرئيسية

- **نقل فائق السرعة:** `os.sendfile()` الصفري النسخ + رفع مجزأ عبر 4 مسارات متوازية + خيط خلفي `worker.js` + تسريع **C++17** (`libaurafast.so` و`aura_cpp_serve`).
- **3 مستويات واجهة متكيّفة + 4 ثيمات:** `خفيف (Lite)`، `متوازن (Standard)`، و`زجاجي (Pro)` مع ثيمات (فحمي، محيط، زمردي، فاتح) وتبديل تلقائي.
- **قارئ فيديو وصوتيات مخصص:** دعم صيغ `MP4 / MKV / AVI / WebM` عبر `ffmpeg`، ترجمة `.srt/.vtt`، نافذة عائمة، وحفظ موضع التوقف.
- **البث المباشر 60 FPS ومكالمات WebRTC:** بث كاميرا أو شاشة حتى 1080p 60fps، ومكالمات صوت وصورة جماعية P2P على الواي فاي.
- **الطرفية الحية (Interactive PTY) والأتمتة (Auto-Pilot):** جلسة طرفية تفاعلية محمية برمز PIN، فرز تلقائي للملفات، وفحص سلامة عبر C++ CRC32.
- **أدوات إضافية:** تطبيق أندرويد (`android-app/`) مع ماسح QR، ساحة ألعاب WebGPU (`/games`)، مركز تنزيلات (`/downloads`)، وصندوق ضيوف (`/guest`).

---

## التشغيل السريع

### 1. ملف التشغيل الموحد (لكل الأنظمة)
```bash
# التشغيل العادي (يجمّع محرك C++ تلقائياً)
python3 auradrop.py

# التشغيل في الخلفية (مناسب لهواتف Termux)
python3 auradrop.py --bg

# التشغيل بسيرفر C++17 الخالص
python3 auradrop.py --cpp

# تفعيل HTTPS محلي (للكاميرا والمكالمات على الهاتف) مع رمز حماية PIN
python3 linux-desktop/server.py --https --pin 1234
```

### 2. على لينكس (تثبيت التطبيق في قائمة التطبيقات)
```bash
cd linux-desktop
bash install_linux.sh
# أو للتشغيل التلقائي مع النظام:
bash install_linux.sh --autostart
```

### 3. على ويندوز
- شغّل `windows-desktop\install_windows.bat` لتثبيت الاختصارات والأيقونة المخصصة.
- أو شغّل `windows-desktop\build_exe.bat` لبناء ملف `AuraDrop.exe` مستقل.

### 4. على هاتف أندرويد (Termux)
```bash
cd termux-phone
bash setup_termux.sh
bash start_server.sh
```

### 5. البناء التلقائي عبر GitHub Actions
عند رفع المستودع إلى GitHub، يُبنى تلقائياً من تبويب **Actions**:
- `AuraDrop-Android-APK`
- `AuraDrop-Windows-EXE`
- `AuraDrop-Linux-x64`
