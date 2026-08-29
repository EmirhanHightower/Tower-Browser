import os
import sys
import sqlite3
import hashlib
import base64
from datetime import datetime
from pathlib import Path
from typing import Optional

os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
    "--disable-logging "
    "--log-level=3 "
    "--silent "
    "--disable-blink-features=AutomationControlled "
    "--disable-features=UseOzonePlatform,WebGPU "
    "--enable-features=NetworkService,NetworkServiceInProcess "
)

from PyQt6.QtCore import QUrl, Qt, QTimer
from PyQt6.QtGui import QKeySequence, QShortcut, QColor, QAction, QFont, QIcon, QPixmap, QPainter
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QLineEdit, QVBoxLayout,
    QHBoxLayout, QWidget, QPushButton, QTabWidget, QToolButton,
    QTabBar, QProgressBar, QDialog, QLabel, QComboBox, QCheckBox, QMessageBox,
    QFileDialog, QListWidget, QListWidgetItem, QInputDialog, QLineEdit as QLE,
    QGraphicsDropShadowEffect, QSizePolicy
)
from PyQt6.QtWebEngineCore import (
    QWebEngineProfile, QWebEnginePage, QWebEngineUrlRequestInterceptor,
    QWebEngineUrlRequestInfo, QWebEngineSettings, QWebEngineScript, QWebEngineDownloadRequest
)
from PyQt6.QtWebEngineWidgets import QWebEngineView

try:
    from cryptography.fernet import Fernet
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False

SEARCH_ENGINES = {
    "Brave Search": "https://search.brave.com/search?q=",
    "DuckDuckGo": "https://duckduckgo.com/?q=",
    "Google": "https://www.google.com/search?q=",
    "Startpage": "https://www.startpage.com/sp/search?query="
}

STATIC_HEADERS = {
    b"Sec-CH-UA": b'"Chromium";v="128", "Not=A?Brand";v="24", "Google Chrome";v="128"',
    b"Sec-CH-UA-Mobile": b"?0",
    b"Sec-CH-UA-Platform": b'"Linux"',
    b"DNT": b"1",
}

BLOCKED_DOMAINS = [
    "doubleclick.net", "google-analytics.com", "googletagservices.com",
    "googletagmanager.com", "googlesyndication.com", "adservice.google.com",
    "facebook.net", "connect.facebook.net", "analytics.tiktok.com",
    "adnxs.com", "scorecardresearch.com", "quantserve.com", "criteo.com",
    "taboola.com", "outbrain.com", "amazon-adsystem.com", "adsrvr.org",
    "pubmatic.com", "rubiconproject.com", "openx.net", "casalemedia.com",
    "moatads.com", "adroll.com", "bidswitch.net", "yieldmo.com",
    "media.net", "smartadserver.com", "advertising.com", "adform.net",
    "mgid.com", "revcontent.com", "zedo.com", "sharethrough.com",
    "hotjar.com", "mouseflow.com", "crazyegg.com", "mixpanel.com",
    "segment.io", "fullstory.com", "yandex.ru/clck", "mc.yandex.ru",
]

APP_DATA_DIR = Path.home() / ".tower_browser"
DB_PATH = APP_DATA_DIR / "tower.db"
KEY_PATH = APP_DATA_DIR / "secret.key"
PROFILE_STORAGE_PATH = str(APP_DATA_DIR / "webprofile")
APP_VERSION = "1.3.0"

PBKDF2_ITERATIONS = 200_000


APP_WALLPAPER_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">
  <defs>
    <!-- Koyu Mint Radyal Arka Plan -->
    <radialGradient id="bgGrad" cx="35%" cy="50%" r="75%">
      <stop offset="0%" stop-color="#0d1f14" />
      <stop offset="55%" stop-color="#070b08" />
      <stop offset="100%" stop-color="#020403" />
    </radialGradient>

    <!-- Izgara Desen (Tech Grid) -->
    <pattern id="grid" width="60" height="60" patternUnits="userSpaceOnUse">
      <path d="M 60 0 L 0 0 0 60" fill="none" stroke="#00ff66" stroke-width="1" opacity="0.04" />
      <circle cx="60" cy="60" r="1.5" fill="#00ff66" opacity="0.1" />
    </pattern>

    <!-- Kule Neon Mint Gradyanı -->
    <linearGradient id="towerGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#00ff66" opacity="0.9" />
      <stop offset="40%" stop-color="#00cc52" opacity="0.8" />
      <stop offset="80%" stop-color="#006627" opacity="0.7" />
      <stop offset="100%" stop-color="#00260f" opacity="0.6" />
    </linearGradient>

    <!-- Kat Çıkıntıları (Ledge) Işık Gradyanı -->
    <linearGradient id="ledgeGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#80ffbb" />
      <stop offset="50%" stop-color="#00cc52" />
      <stop offset="100%" stop-color="#003314" />
    </linearGradient>

    <!-- Soft Glow & Shadow Efekti -->
    <filter id="mintGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="0" stdDeviation="25" flood-color="#00ff66" flood-opacity="0.25" />
      <feDropShadow dx="-10" dy="20" stdDeviation="30" flood-color="#000000" flood-opacity="0.8" />
    </filter>
  </defs>

  <!-- 1. Arka Plan Katmanı -->
  <rect width="1920" height="1080" fill="url(#bgGrad)" />

  <!-- 2. Arka Plan Izgara Grafiği -->
  <rect width="1920" height="1080" fill="url(#grid)" />

  <!-- 3. Soyut Grafik Çizgileri ve Dalgalar (Topografik / Mint Havası) -->
  <g fill="none" stroke="#00ff66" stroke-width="1.5" opacity="0.08">
    <path d="M -100 200 C 400 150, 700 500, 1200 300 C 1500 200, 1700 450, 2020 400" />
    <path d="M -100 350 C 500 250, 650 650, 1100 450 C 1450 350, 1800 600, 2020 550" />
    <path d="M -100 800 C 300 600, 800 900, 1300 750 C 1600 650, 1750 900, 2020 850" />
    <!-- Odak Çemberleri -->
    <circle cx="1380" cy="540" r="380" stroke-dasharray="4 8" />
    <circle cx="1380" cy="540" r="480" stroke-dasharray="2 12" />
  </g>

  <!-- 4. Sol Taraf Işık Hüzmesi (Ambient Light) -->
  <circle cx="300" cy="540" r="500" fill="#00ff66" opacity="0.03" filter="blur(80px)" />

  <!-- 5. DETAYLI PİSA KULESİ (Ekranın Sağ Tarafında Odaklanmış) -->
  <!-- Tam merkez: (1380, 540) - Eğim: 8.5 derece -->
  <g transform="translate(1380, 540) rotate(8.5) translate(-100, -320)" filter="url(#mintGlow)">

    <!-- Temel / Alt Kaide -->
    <polygon points="16,600 184,600 192,620 8,620" fill="#003314" />
    <polygon points="20,586 180,586 184,600 16,600" fill="url(#ledgeGrad)" />

    <!-- 1. KAT (Zemin Giriş Katı) -->
    <path d="M 24 490 L 176 490 L 180 586 L 20 586 Z" fill="url(#towerGrad)" />
    <!-- Kemerli Kapılar -->
    <path d="M 40,586 L 40,535 A 10,10 0 0,1 60,535 L 60,586 Z" fill="#040b06" />
    <path d="M 80,586 L 80,525 A 12,12 0 0,1 104,525 L 104,586 Z" fill="#040b06" />
    <path d="M 124,586 L 124,535 A 10,10 0 0,1 144,535 L 144,586 Z" fill="#040b06" />
    <polygon points="21,478 179,478 184,490 16,490" fill="url(#ledgeGrad)" />

    <!-- 2. KAT (Sütun Galerisi 1) -->
    <path d="M 28 404 L 172 404 L 176 478 L 24 478 Z" fill="url(#towerGrad)" />
    <g fill="#040b06" opacity="0.9">
      <rect x="36" y="416" width="7" height="62" rx="3.5" />
      <rect x="58" y="416" width="7" height="62" rx="3.5" />
      <rect x="80" y="416" width="7" height="62" rx="3.5" />
      <rect x="102" y="416" width="7" height="62" rx="3.5" />
      <rect x="124" y="416" width="7" height="62" rx="3.5" />
      <rect x="146" y="416" width="7" height="62" rx="3.5" />
    </g>
    <polygon points="25,392 175,392 179,404 21,404" fill="url(#ledgeGrad)" />

    <!-- 3. KAT (Sütun Galerisi 2) -->
    <path d="M 32 318 L 168 318 L 172 392 L 28 392 Z" fill="url(#towerGrad)" />
    <g fill="#040b06" opacity="0.9">
      <rect x="40" y="330" width="7" height="62" rx="3.5" />
      <rect x="61" y="330" width="7" height="62" rx="3.5" />
      <rect x="82" y="330" width="7" height="62" rx="3.5" />
      <rect x="103" y="330" width="7" height="62" rx="3.5" />
      <rect x="124" y="330" width="7" height="62" rx="3.5" />
      <rect x="145" y="330" width="7" height="62" rx="3.5" />
    </g>
    <polygon points="29,306 171,306 175,318 25,318" fill="url(#ledgeGrad)" />

    <!-- 4. KAT (Sütun Galerisi 3) -->
    <path d="M 36 232 L 164 232 L 168 306 L 32 306 Z" fill="url(#towerGrad)" />
    <g fill="#040b06" opacity="0.9">
      <rect x="44" y="244" width="6.5" height="62" rx="3" />
      <rect x="64" y="244" width="6.5" height="62" rx="3" />
      <rect x="84" y="244" width="6.5" height="62" rx="3" />
      <rect x="104" y="244" width="6.5" height="62" rx="3" />
      <rect x="124" y="244" width="6.5" height="62" rx="3" />
      <rect x="144" y="244" width="6.5" height="62" rx="3" />
    </g>
    <polygon points="33,220 167,220 171,232 29,232" fill="url(#ledgeGrad)" />

    <!-- 5. KAT (Sütun Galerisi 4) -->
    <path d="M 40 146 L 160 146 L 164 220 L 36 220 Z" fill="url(#towerGrad)" />
    <g fill="#040b06" opacity="0.9">
      <rect x="48" y="158" width="6.5" height="62" rx="3" />
      <rect x="67" y="158" width="6.5" height="62" rx="3" />
      <rect x="86" y="158" width="6.5" height="62" rx="3" />
      <rect x="105" y="158" width="6.5" height="62" rx="3" />
      <rect x="124" y="158" width="6.5" height="62" rx="3" />
      <rect x="143" y="158" width="6.5" height="62" rx="3" />
    </g>
    <polygon points="37,134 163,134 167,146 33,146" fill="url(#ledgeGrad)" />

    <!-- 6. KAT (Çan Katı / Belfry) -->
    <path d="M 46 58 L 154 58 L 160 134 L 40 134 Z" fill="url(#towerGrad)" />
    <!-- Çan Kemer Açıklıkları -->
    <path d="M 62,134 L 62,88 A 12,12 0 0,1 86,88 L 86,134 Z" fill="#040b06" />
    <path d="M 114,134 L 114,88 A 12,12 0 0,1 138,88 L 138,134 Z" fill="#040b06" />
    
    <!-- Çatı ve Tepe Vurgusu -->
    <polygon points="50,58 150,58 136,32 64,32" fill="url(#ledgeGrad)" />
    <line x1="100" y1="32" x2="100" y2="4" stroke="#00ff66" stroke-width="5" stroke-linecap="round" />
    <circle cx="100" cy="0" r="7" fill="#80ffbb" />
  </g>

  <!-- 6. Alt Zemin Yumuşak Gölgelendirme -->
  <rect x="0" y="1000" width="1920" height="80" fill="url(#bgGrad)" opacity="0.8" />
</svg>

"""

APP_ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <!-- Arka Plan Koyu Cam Radyal Gradyan -->
    <radialGradient id="bgGrad" cx="50%" cy="40%" r="60%">
      <stop offset="0%" stop-color="#142c1d" />
      <stop offset="65%" stop-color="#080e0a" />
      <stop offset="100%" stop-color="#030504" />
    </radialGradient>

    <!-- Dış Çerçeve 3D Cam Parlaması -->
    <linearGradient id="borderGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00ff66" stop-opacity="0.8" />
      <stop offset="30%" stop-color="#00ff66" stop-opacity="0.15" />
      <stop offset="70%" stop-color="#004d1f" stop-opacity="0.1" />
      <stop offset="100%" stop-color="#00ff66" stop-opacity="0.5" />
    </linearGradient>

    <!-- Kule Gövde 3D Silindirik Gradyan (Sol Parlak, Sağ Koyu) -->
    <linearGradient id="towerBody" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#00cc52" />
      <stop offset="25%" stop-color="#00ff66" />
      <stop offset="60%" stop-color="#00993d" />
      <stop offset="90%" stop-color="#004d1f" />
      <stop offset="100%" stop-color="#00260f" />
    </linearGradient>

    <!-- Kat Çıkıntıları (Cornice) 3D Işık Efekti -->
    <linearGradient id="ledgeGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#66ffab" />
      <stop offset="100%" stop-color="#008033" />
    </linearGradient>

    <!-- İnce Neon Yumuşak Gölge -->
    <filter id="glowShadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="12" stdDeviation="12" flood-color="#000000" flood-opacity="0.75" />
      <feDropShadow dx="0" dy="0" stdDeviation="16" flood-color="#00ff66" flood-opacity="0.2" />
    </filter>
  </defs>

  <!-- Arka Plan Squircle (Tam Mint Tarzı Kavis: rx=112) -->
  <rect x="16" y="16" width="480" height="480" rx="112" ry="112" fill="url(#bgGrad)" />
  
  <!-- Outer Rim / 3D Kenar Vurgusu -->
  <rect x="16" y="16" width="480" height="480" rx="112" ry="112" fill="none" stroke="url(#borderGrad)" stroke-width="5" />

  <!-- Sol Üst Cam Yansıması (Glassmorphism) -->
  <path d="M 16 128 C 16 66 66 16 128 16 L 240 16 C 110 80 40 190 16 320 Z" fill="#ffffff" opacity="0.035" />

  <!-- TAM ORTALANMIŞ VE DETAYLANDIRILMIŞ PİSA KULESİ -->
  <!-- Origin tam merkeze (256, 256) hizalandı -->
  <g transform="translate(256, 256) rotate(8.5) translate(-75, -170)" filter="url(#glowShadow)">

    <!-- Temel / Alt Kaide -->
    <polygon points="12,320 138,320 144,334 6,334" fill="#004d1f" />
    <polygon points="15,310 135,310 138,320 12,320" fill="url(#ledgeGrad)" />

    <!-- 1. KAT (Zemin Giriş Katı - Derin Kemerli) -->
    <path d="M 18 260 L 132 260 L 135 310 L 15 310 Z" fill="url(#towerBody)" />
    <!-- Giriş Kapıları ve Kemerler -->
    <path d="M 30,310 L 30,285 A 7,7 0 0,1 44,285 L 44,310 Z" fill="#040d07" />
    <path d="M 58,310 L 58,280 A 8,8 0 0,1 74,280 L 74,310 Z" fill="#040d07" /> <!-- Ana Kapı -->
    <path d="M 88,310 L 88,285 A 7,7 0 0,1 102,285 L 102,310 Z" fill="#040d07" />
    <polygon points="16,254 134,254 138,260 12,260" fill="url(#ledgeGrad)" />

    <!-- 2. KAT (Sütun Galerisi 1) -->
    <path d="M 21 214 L 129 214 L 132 254 L 18 254 Z" fill="url(#towerBody)" />
    <!-- Sütunlar ve Gölge Derinlikleri -->
    <g fill="#040d07" opacity="0.85">
      <rect x="27" y="222" width="5" height="32" rx="2.5" />
      <rect x="43" y="222" width="5" height="32" rx="2.5" />
      <rect x="59" y="222" width="5" height="32" rx="2.5" />
      <rect x="75" y="222" width="5" height="32" rx="2.5" />
      <rect x="91" y="222" width="5" height="32" rx="2.5" />
      <rect x="107" y="222" width="5" height="32" rx="2.5" />
    </g>
    <polygon points="19,208 131,208 134,214 16,214" fill="url(#ledgeGrad)" />

    <!-- 3. KAT (Sütun Galerisi 2) -->
    <path d="M 24 168 L 126 168 L 129 208 L 21 208 Z" fill="url(#towerBody)" />
    <g fill="#040d07" opacity="0.85">
      <rect x="30" y="176" width="5" height="32" rx="2.5" />
      <rect x="45" y="176" width="5" height="32" rx="2.5" />
      <rect x="60" y="176" width="5" height="32" rx="2.5" />
      <rect x="75" y="176" width="5" height="32" rx="2.5" />
      <rect x="90" y="176" width="5" height="32" rx="2.5" />
      <rect x="105" y="176" width="5" height="32" rx="2.5" />
    </g>
    <polygon points="22,162 128,162 131,168 19,168" fill="url(#ledgeGrad)" />

    <!-- 4. KAT (Sütun Galerisi 3) -->
    <path d="M 27 122 L 123 122 L 126 162 L 24 162 Z" fill="url(#towerBody)" />
    <g fill="#040d07" opacity="0.85">
      <rect x="33" y="130" width="4.5" height="32" rx="2" />
      <rect x="47" y="130" width="4.5" height="32" rx="2" />
      <rect x="61" y="130" width="4.5" height="32" rx="2" />
      <rect x="75" y="130" width="4.5" height="32" rx="2" />
      <rect x="89" y="130" width="4.5" height="32" rx="2" />
      <rect x="103" y="130" width="4.5" height="32" rx="2" />
    </g>
    <polygon points="25,116 125,116 128,122 22,122" fill="url(#ledgeGrad)" />

    <!-- 5. KAT (Sütun Galerisi 4) -->
    <path d="M 30 76 L 120 76 L 123 116 L 27 116 Z" fill="url(#towerBody)" />
    <g fill="#040d07" opacity="0.85">
      <rect x="36" y="84" width="4.5" height="32" rx="2" />
      <rect x="49" y="84" width="4.5" height="32" rx="2" />
      <rect x="62" y="84" width="4.5" height="32" rx="2" />
      <rect x="75" y="84" width="4.5" height="32" rx="2" />
      <rect x="88" y="84" width="4.5" height="32" rx="2" />
      <rect x="101" y="84" width="4.5" height="32" rx="2" />
    </g>
    <polygon points="28,70 122,70 125,76 25,76" fill="url(#ledgeGrad)" />

    <!-- 6. KAT (Çan Katı / Belfry - En Üst Dar Kat) -->
    <path d="M 35 30 L 115 30 L 120 70 L 30 70 Z" fill="url(#towerBody)" />
    <!-- Çan Kemerleri -->
    <path d="M 46,70 L 46,46 A 8,8 0 0,1 62,46 L 62,70 Z" fill="#040d07" />
    <path d="M 88,70 L 88,46 A 8,8 0 0,1 104,46 L 104,70 Z" fill="#040d07" />
    
    <!-- Çan Katı Çatısı & Tepedeki İkon/Sinyal Detayı -->
    <polygon points="38,30 112,30 102,16 48,16" fill="url(#ledgeGrad)" />
    <line x1="75" y1="16" x2="75" y2="2" stroke="#00ff66" stroke-width="3.5" stroke-linecap="round" />
    <circle cx="75" cy="0" r="4.5" fill="#66ffab" />
  </g>
</svg>
"""

APP_WALLPAPER_DATA_URI = "data:image/svg+xml;base64," + base64.b64encode(
    APP_WALLPAPER_SVG.encode("utf-8")
).decode("ascii")

ICON_PATH = Path(__file__).resolve().parent / "tower_icon.svg"


def ensure_icon_file():
    """Uygulama simgesini script'in yanına .svg olarak yazar (yoksa)."""
    try:
        if not ICON_PATH.exists():
            ICON_PATH.write_text(APP_ICON_SVG, encoding="utf-8")
    except Exception:
        pass


def load_app_icon() -> QIcon:
    """SVG'den birden çok boyutta QIcon üretir (görev çubuğu/dock için)."""
    icon = QIcon()
    try:
        from PyQt6.QtSvg import QSvgRenderer
        renderer = QSvgRenderer(APP_ICON_SVG.encode("utf-8"))
        if renderer.isValid():
            for size in (16, 24, 32, 48, 64, 128, 256, 512):
                pixmap = QPixmap(size, size)
                pixmap.fill(Qt.GlobalColor.transparent)
                painter = QPainter(pixmap)
                renderer.render(painter)
                painter.end()
                icon.addPixmap(pixmap)
            return icon
    except Exception:
        pass
    ensure_icon_file()
    try:
        fallback = QIcon(str(ICON_PATH))
        if not fallback.isNull():
            return fallback
    except Exception:
        pass
    return icon




def hash_master_password(password: str, salt: Optional[bytes] = None) -> str:
    if salt is None:
        salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return salt.hex() + ":" + dk.hex()


def verify_master_password(password: str, stored: str) -> bool:
    try:
        salt_hex, hash_hex = stored.split(":")
        salt = bytes.fromhex(salt_hex)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
        return dk.hex() == hash_hex
    except Exception:
        return False



class LocalStore:
    def __init__(self):
        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        self._init_schema()
        self.fernet = self._load_or_create_key() if CRYPTO_AVAILABLE else None

    def _init_schema(self):
        cur = self.conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS bookmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, url TEXT UNIQUE, created_at TEXT)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, url TEXT, visited_at TEXT)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS credentials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            domain TEXT, username TEXT, password_enc BLOB, created_at TEXT)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY, value TEXT)""")
        self.conn.commit()

    def _load_or_create_key(self):
        if KEY_PATH.exists():
            key = KEY_PATH.read_bytes()
        else:
            key = Fernet.generate_key()
            KEY_PATH.write_bytes(key)
            try:
                os.chmod(KEY_PATH, 0o600)
            except Exception:
                pass
        return Fernet(key)

    def set_meta(self, key, value):
        self.conn.execute(
            "INSERT INTO meta (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value)
        )
        self.conn.commit()

    def get_meta(self, key):
        cur = self.conn.execute("SELECT value FROM meta WHERE key = ?", (key,))
        row = cur.fetchone()
        return row[0] if row else None

    def add_bookmark(self, title, url):
        try:
            self.conn.execute(
                "INSERT OR IGNORE INTO bookmarks (title, url, created_at) VALUES (?, ?, ?)",
                (title, url, datetime.now().isoformat())
            )
            self.conn.commit()
        except Exception:
            pass

    def remove_bookmark(self, url):
        self.conn.execute("DELETE FROM bookmarks WHERE url = ?", (url,))
        self.conn.commit()

    def is_bookmarked(self, url):
        cur = self.conn.execute("SELECT 1 FROM bookmarks WHERE url = ?", (url,))
        return cur.fetchone() is not None

    def list_bookmarks(self):
        cur = self.conn.execute("SELECT title, url FROM bookmarks ORDER BY created_at DESC")
        return cur.fetchall()

    def add_history(self, title, url):
        self.conn.execute(
            "INSERT INTO history (title, url, visited_at) VALUES (?, ?, ?)",
            (title, url, datetime.now().isoformat())
        )
        self.conn.commit()

    def search_history(self, term="", limit=300):
        if term:
            cur = self.conn.execute(
                "SELECT title, url, visited_at FROM history WHERE title LIKE ? OR url LIKE ? "
                "ORDER BY visited_at DESC LIMIT ?",
                (f"%{term}%", f"%{term}%", limit)
            )
        else:
            cur = self.conn.execute(
                "SELECT title, url, visited_at FROM history ORDER BY visited_at DESC LIMIT ?",
                (limit,)
            )
        return cur.fetchall()

    def clear_history(self):
        self.conn.execute("DELETE FROM history")
        self.conn.commit()

    def save_credential(self, domain, username, password):
        if not self.fernet:
            return False
        enc = self.fernet.encrypt(password.encode("utf-8"))
        self.conn.execute(
            "INSERT INTO credentials (domain, username, password_enc, created_at) VALUES (?, ?, ?, ?)",
            (domain, username, enc, datetime.now().isoformat())
        )
        self.conn.commit()
        return True

    def get_credentials_for_domain(self, domain):
        if not self.fernet:
            return []
        cur = self.conn.execute(
            "SELECT id, username, password_enc FROM credentials WHERE domain = ?", (domain,)
        )
        results = []
        for cid, username, enc in cur.fetchall():
            try:
                password = self.fernet.decrypt(enc).decode("utf-8")
            except Exception:
                password = None
            results.append((cid, username, password))
        return results

    def delete_credential(self, cred_id):
        self.conn.execute("DELETE FROM credentials WHERE id = ?", (cred_id,))
        self.conn.commit()


def get_domain(url_str):
    try:
        return QUrl(url_str).host() or url_str
    except Exception:
        return url_str



class CustomWebEnginePage(QWebEnginePage):
    def __init__(self, profile, parent=None):
        super().__init__(profile, parent)
        self.browser_window = None

    def createWindow(self, _type):
        if self.browser_window:
            new_view = self.browser_window.add_new_tab(qurl=None, label="Yeni Sekme", switch_to=True)
            return new_view.page()
        return super().createWindow(_type)


class AdAndTrackerBlocker(QWebEngineUrlRequestInterceptor):
    def __init__(self):
        super().__init__()
        self.enabled = True
        self.blocked_domains = BLOCKED_DOMAINS

    def interceptRequest(self, info: QWebEngineUrlRequestInfo):
        for header, value in STATIC_HEADERS.items():
            info.setHttpHeader(header, value)

        if not self.enabled:
            return
        url = info.requestUrl().toString()
        if "accounts.google.com" in url or "accounts.youtube.com" in url:
            return
        for domain in self.blocked_domains:
            if domain in url:
                info.block(True)
                break



NEON_GREEN = "#00ff66"
NEON_GREEN_HOVER = "#33ff85"
NEON_GREEN_DIM = "#00b347"
WARN_AMBER = "#ffaa00"
DANGER_RED = "#ff4444"

DIALOG_STYLE = f"""
    QDialog {{
        background-color: #070a08; color: #d7ffe0;
        font-family: "Segoe UI", "Inter", -apple-system, sans-serif;
        border-radius: 18px;
    }}
    QLabel {{ color: #6fae86; font-size: 12.5px; font-weight: 600; letter-spacing: 0.3px; }}
    QComboBox, QCheckBox, QLineEdit {{
        background-color: #0e1410; color: #eafff0; border: 1px solid #1c3322;
        border-radius: 10px; padding: 8px 12px; font-size: 13px;
    }}
    QComboBox:hover, QComboBox:focus, QLineEdit:focus {{ border: 1.5px solid {NEON_GREEN}; }}
    QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid #1c3322; background: #0e1410; }}
    QCheckBox::indicator:checked {{ background: {NEON_GREEN}; border-color: {NEON_GREEN}; }}
    QListWidget {{
        background-color: #0a0f0b; color: #d7ffe0; border: 1px solid #1c3322;
        border-radius: 12px; padding: 4px;
    }}
    QListWidget::item {{ padding: 10px; border-radius: 8px; }}
    QListWidget::item:selected {{ background-color: #163420; color: #ffffff; }}
    QListWidget::item:hover:!selected {{ background-color: #0f1611; }}
    QPushButton {{
        background-color: {NEON_GREEN}; color: #04140a; border: none;
        border-radius: 11px; padding: 10px 18px; font-weight: 700; font-size: 13px;
    }}
    QPushButton:hover {{ background-color: {NEON_GREEN_HOVER}; }}
    QPushButton:pressed {{ background-color: {NEON_GREEN_DIM}; }}
    QPushButton#clear_btn, QPushButton#secondary_btn {{
        background: #0e1410; border: 1px solid #1c3322; color: #cdeed9;
    }}
    QPushButton#clear_btn:hover, QPushButton#secondary_btn:hover {{ background: #16241a; border-color: #2a4a34; }}
    QPushButton#danger_btn {{ background: #B91C1C; color: #ffffff; }}
    QPushButton#danger_btn:hover {{ background: #DC2626; }}
"""


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Tower Ayarları")
        self.setFixedSize(400, 400)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Varsayılan Arama Motoru"))
        self.engine_combo = QComboBox()
        self.engine_combo.addItems(list(SEARCH_ENGINES.keys()))
        self.engine_combo.setCurrentText(parent.current_search_engine_name)
        layout.addWidget(self.engine_combo)

        layout.addSpacing(10)
        self.block_ads_check = QCheckBox("Gelişmiş Reklam ve İzleyici Filtresi")
        self.block_ads_check.setChecked(parent.interceptor.enabled)
        layout.addWidget(self.block_ads_check)

        self.js_check = QCheckBox("JavaScript Çalıştırmaya İzin Ver")
        self.js_check.setChecked(parent.profile.settings().testAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled))
        layout.addWidget(self.js_check)

        layout.addSpacing(10)
        self.clear_btn = QPushButton("Önbelleği Temizle")
        self.clear_btn.setObjectName("clear_btn")
        self.clear_btn.clicked.connect(self.clear_data)
        layout.addWidget(self.clear_btn)

        self.clear_history_btn = QPushButton("Geçmişi Temizle")
        self.clear_history_btn.setObjectName("clear_btn")
        self.clear_history_btn.clicked.connect(self.clear_history)
        layout.addWidget(self.clear_history_btn)

        self.change_master_btn = QPushButton("Kasa Ana Şifresini Değiştir")
        self.change_master_btn.setObjectName("secondary_btn")
        self.change_master_btn.clicked.connect(lambda: self.parent().change_master_password())
        layout.addWidget(self.change_master_btn)

        layout.addSpacing(10)
        version_label = QLabel(f"Sürüm {APP_VERSION}  ·  Güncellemeler manuel olarak yapılır.")
        version_label.setStyleSheet("font-weight: 400; font-size: 11px; color: #4a5a4f;")
        layout.addWidget(version_label)
        if not CRYPTO_AVAILABLE:
            warn = QLabel("Uyarı: 'cryptography' paketi kurulu değil, şifre kasası devre dışı.\npip install cryptography")
            warn.setStyleSheet(f"font-weight: 400; font-size: 11px; color: {WARN_AMBER};")
            layout.addWidget(warn)

        layout.addSpacing(10)
        save_btn = QPushButton("Değişiklikleri Kaydet")
        save_btn.clicked.connect(self.accept)
        layout.addWidget(save_btn)
        self.setLayout(layout)

    def clear_data(self):
        parent = self.parent()
        parent.profile.clearHttpCache()
        parent.profile.clearAllVisitedLinks()
        for i in range(parent.tabs.count()):
            view = parent.tabs.widget(i)
            if view:
                view.page().runJavaScript("try { localStorage.clear(); sessionStorage.clear(); } catch(e) {}")
        QMessageBox.information(self, "Başarılı", "Önbellek ve geçici oturum verileri temizlendi!")

    def clear_history(self):
        reply = QMessageBox.question(
            self, "Emin misin?", "Tüm gezinme geçmişi silinecek. Devam edilsin mi?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.parent().store.clear_history()
            QMessageBox.information(self, "Başarılı", "Geçmiş temizlendi.")


class BookmarksDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.browser = parent
        self.setWindowTitle("Yer İmleri")
        self.setFixedSize(480, 420)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Kayıtlı Yer İmleri"))
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        btn_row = QHBoxLayout()
        open_btn = QPushButton("Aç")
        open_btn.clicked.connect(self.open_selected)
        delete_btn = QPushButton("Sil")
        delete_btn.setObjectName("danger_btn")
        delete_btn.clicked.connect(self.delete_selected)
        btn_row.addWidget(open_btn)
        btn_row.addWidget(delete_btn)
        layout.addLayout(btn_row)

        self.setLayout(layout)
        self.reload_list()

    def reload_list(self):
        self.list_widget.clear()
        for title, url in self.browser.store.list_bookmarks():
            item = QListWidgetItem(f"{title or url}\n{url}")
            item.setData(Qt.ItemDataRole.UserRole, url)
            self.list_widget.addItem(item)

    def open_selected(self):
        item = self.list_widget.currentItem()
        if not item:
            return
        url = item.data(Qt.ItemDataRole.UserRole)
        view = self.browser.tabs.currentWidget()
        if view:
            view.load(QUrl(url))
        self.accept()

    def delete_selected(self):
        item = self.list_widget.currentItem()
        if not item:
            return
        url = item.data(Qt.ItemDataRole.UserRole)
        self.browser.store.remove_bookmark(url)
        self.browser.refresh_star_state()
        self.reload_list()


class HistoryDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.browser = parent
        self.setWindowTitle("Geçmiş")
        self.setFixedSize(520, 460)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Geçmişte ara...")
        self.search_box.textChanged.connect(self.reload_list)
        layout.addWidget(self.search_box)

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        btn_row = QHBoxLayout()
        open_btn = QPushButton("Aç")
        open_btn.clicked.connect(self.open_selected)
        clear_btn = QPushButton("Tümünü Temizle")
        clear_btn.setObjectName("danger_btn")
        clear_btn.clicked.connect(self.clear_all)
        btn_row.addWidget(open_btn)
        btn_row.addWidget(clear_btn)
        layout.addLayout(btn_row)

        self.setLayout(layout)
        self.reload_list()

    def reload_list(self):
        self.list_widget.clear()
        term = self.search_box.text().strip()
        for title, url, visited_at in self.browser.store.search_history(term):
            ts = visited_at.split("T")[0] + " " + visited_at.split("T")[1][:5] if "T" in visited_at else visited_at
            item = QListWidgetItem(f"{title or url}\n{url}   ({ts})")
            item.setData(Qt.ItemDataRole.UserRole, url)
            self.list_widget.addItem(item)

    def open_selected(self):
        item = self.list_widget.currentItem()
        if not item:
            return
        url = item.data(Qt.ItemDataRole.UserRole)
        view = self.browser.tabs.currentWidget()
        if view:
            view.load(QUrl(url))
        self.accept()

    def clear_all(self):
        reply = QMessageBox.question(
            self, "Emin misin?", "Tüm gezinme geçmişi silinecek. Devam edilsin mi?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.browser.store.clear_history()
            self.reload_list()


class PasswordsDialog(QDialog):
    """Aktif sekmenin domaini için kayıtlı şifreleri gösterir, doldurma/silme/yeni ekleme imkanı sunar.

    Bu diyalog yalnızca kullanıcı ana şifreyi doğru girdikten sonra açılır
    (bkz. TowerBrowser.open_passwords_dialog / authenticate_vault).
    """

    AUTOFILL_JS_TEMPLATE = """
    (function() {{
        var pwFields = document.querySelectorAll('input[type="password"]');
        if (pwFields.length === 0) return false;
        var pw = pwFields[0];
        pw.value = {password!r};
        pw.dispatchEvent(new Event('input', {{ bubbles: true }}));
        pw.dispatchEvent(new Event('change', {{ bubbles: true }}));

        var userField = document.querySelector(
            'input[type="email"], input[type="text"][name*="user" i], ' +
            'input[type="text"][name*="mail" i], input[autocomplete="username"]'
        );
        if (userField) {{
            userField.value = {username!r};
            userField.dispatchEvent(new Event('input', {{ bubbles: true }}));
            userField.dispatchEvent(new Event('change', {{ bubbles: true }}));
        }}
        return true;
    }})();
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.browser = parent
        self.setWindowTitle("Kayıtlı Şifreler")
        self.setFixedSize(480, 420)
        self.setStyleSheet(DIALOG_STYLE)

        self.current_domain = get_domain(self.browser.tabs.currentWidget().url().toString()) \
            if self.browser.tabs.currentWidget() else ""

        layout = QVBoxLayout()
        layout.addWidget(QLabel(f"Bu site için kayıtlı girişler: {self.current_domain or '(bilinmiyor)'}"))

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        btn_row = QHBoxLayout()
        fill_btn = QPushButton("Sayfaya Doldur")
        fill_btn.clicked.connect(self.fill_selected)
        delete_btn = QPushButton("Sil")
        delete_btn.setObjectName("danger_btn")
        delete_btn.clicked.connect(self.delete_selected)
        btn_row.addWidget(fill_btn)
        btn_row.addWidget(delete_btn)
        layout.addLayout(btn_row)

        add_btn = QPushButton("Bu Site İçin Yeni Giriş Kaydet")
        add_btn.setObjectName("secondary_btn")
        add_btn.clicked.connect(self.add_new)
        layout.addWidget(add_btn)

        self.setLayout(layout)
        self.reload_list()

        if not CRYPTO_AVAILABLE:
            for w in [fill_btn, delete_btn, add_btn]:
                w.setEnabled(False)
            layout.addWidget(QLabel("'cryptography' paketi kurulu değil, şifre kasası devre dışı."))

    def reload_list(self):
        self.list_widget.clear()
        if not CRYPTO_AVAILABLE or not self.current_domain:
            return
        for cid, username, _password in self.browser.store.get_credentials_for_domain(self.current_domain):
            item = QListWidgetItem(username)
            item.setData(Qt.ItemDataRole.UserRole, cid)
            self.list_widget.addItem(item)

    def fill_selected(self):
        item = self.list_widget.currentItem()
        if not item:
            return

        view = self.browser.tabs.currentWidget()
        if view and view.url().scheme() != "https":
            reply = QMessageBox.warning(
                self, "Güvensiz Sayfa",
                "Bu sayfa HTTPS kullanmıyor. Şifrenizi HTTP üzerinden girmek, "
                "verilerinizin ağda açık şekilde iletilmesi riskini taşır.\n\n"
                "Yine de doldurmak istiyor musunuz?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        cid = item.data(Qt.ItemDataRole.UserRole)
        creds = self.browser.store.get_credentials_for_domain(self.current_domain)
        match = next((c for c in creds if c[0] == cid), None)
        if not match:
            return
        _cid, username, password = match
        if password is None:
            QMessageBox.warning(self, "Hata", "Şifre çözülemedi.")
            return
        if view:
            js = self.AUTOFILL_JS_TEMPLATE.format(password=password, username=username)
            view.page().runJavaScript(js)
        self.accept()

    def delete_selected(self):
        item = self.list_widget.currentItem()
        if not item:
            return
        cid = item.data(Qt.ItemDataRole.UserRole)
        self.browser.store.delete_credential(cid)
        self.reload_list()

    def add_new(self):
        domain, ok1 = QInputDialog.getText(self, "Site", "Alan adı (domain):", QLE.EchoMode.Normal, self.current_domain)
        if not ok1 or not domain:
            return
        username, ok2 = QInputDialog.getText(self, "Kullanıcı Adı", "Kullanıcı adı / e-posta:")
        if not ok2 or not username:
            return
        password, ok3 = QInputDialog.getText(self, "Şifre", "Şifre:", QLE.EchoMode.Password)
        if not ok3 or not password:
            return
        self.browser.store.save_credential(domain, username, password)
        self.current_domain = domain
        self.reload_list()



class CustomTabWidget(QTabWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.add_btn = QToolButton(self)
        self.add_btn.setText("+")
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_btn.setObjectName("chrome_add_btn")
        self.add_btn.resize(26, 26)
        self.tabBar().currentChanged.connect(self.reposition_add_button)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reposition_add_button()

    def tabInserted(self, index):
        super().tabInserted(index)
        self.reposition_add_button()

    def tabRemoved(self, index):
        super().tabRemoved(index)
        self.reposition_add_button()

    def reposition_add_button(self):
        count = self.count()
        if count == 0:
            self.add_btn.hide()
            return
        self.add_btn.show()
        last_tab_rect = self.tabBar().tabRect(count - 1)
        bar_pos = self.tabBar().pos()
        x = bar_pos.x() + last_tab_rect.right() + 10
        y = bar_pos.y() + last_tab_rect.top() + (last_tab_rect.height() - self.add_btn.height()) // 2
        self.add_btn.move(x, y)
        self.add_btn.raise_()



class TowerBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tower Browser")
        self.setWindowIcon(load_app_icon())
        self.resize(1280, 720)

        self.store = LocalStore()

        self.current_search_engine_name = "Brave Search"
        self.search_engine_url = SEARCH_ENGINES[self.current_search_engine_name]

        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.profile = QWebEngineProfile("TowerProfile", self)
        self.profile.setPersistentStoragePath(PROFILE_STORAGE_PATH)
        self.profile.setCachePath(PROFILE_STORAGE_PATH + "/cache")
        self.profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)

        self.incognito_profile = QWebEngineProfile(self)
        self.incognito_profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.NoCache)
        self.incognito_profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.NoPersistentCookies)

        for prof in (self.profile, self.incognito_profile):
            prof.downloadRequested.connect(self.handle_download_request)
            prof.setHttpUserAgent(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
            )

        script = QWebEngineScript()
        script.setSourceCode("""
            delete Object.getPrototypeOf(navigator).webdriver;
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            window.chrome = { runtime: { OnInstalledReason: {}, OnRestartRequiredReason: {}, PlatformArch: {}, PlatformNaclArch: {}, PlatformOs: {}, RequestUpdateCheckStatus: {} } };
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ? Promise.resolve({ state: Notification.permission }) : originalQuery(parameters)
            );
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
            Object.defineProperty(navigator, 'languages', { get: () => ['tr-TR', 'tr', 'en-US', 'en'] });
        """)
        script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
        script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        script.setRunsOnSubFrames(True)
        for prof in (self.profile, self.incognito_profile):
            prof.scripts().insert(script)

        self.interceptor = AdAndTrackerBlocker()
        for prof in (self.profile, self.incognito_profile):
            prof.setUrlRequestInterceptor(self.interceptor)
            settings = prof.settings()
            settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
            settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
            settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, True)

        self.setFont(QFont("Segoe UI", 10))

        self.setStyleSheet(f"""
            QMainWindow {{ background-color: #060907; }}
            QWidget {{ font-family: "Segoe UI", "Inter", -apple-system, sans-serif; }}

            QWidget#toolbar_bar {{
                background-color: #0b0f0c;
                border: 1px solid #182a1c;
                border-radius: 16px;
            }}

            QLineEdit {{
                background-color: #10160f; color: {NEON_GREEN}; border: 1px solid #1c3322;
                border-radius: 14px; padding: 8px 16px; font-size: 13px;
                selection-background-color: {NEON_GREEN}; selection-color: #04140a;
            }}
            QLineEdit:focus {{ border: 1.5px solid {NEON_GREEN}; background-color: #121a13; }}

            QPushButton {{
                background-color: #10160f; color: #8fe3a8; border: 1px solid #1c3322;
                border-radius: 12px; padding: 7px 14px; font-weight: 600; font-size: 13px;
            }}
            QPushButton:hover {{ background-color: #16241a; color: #ffffff; border-color: {NEON_GREEN}; }}
            QPushButton:pressed {{ background-color: #0d130f; }}
            QPushButton#star_btn_active {{ color: {NEON_GREEN}; border-color: {NEON_GREEN}; background-color: #10221a; }}

            QPushButton#nav_icon_btn {{
                border-radius: 17px; padding: 0px; font-size: 15px; font-weight: 600;
            }}
            QPushButton#accent_icon_btn {{
                border-radius: 17px; padding: 0px; font-size: 14px;
                background-color: #10221a; color: {NEON_GREEN}; border: 1px solid #204a30;
            }}
            QPushButton#accent_icon_btn:hover {{ background-color: {NEON_GREEN}; color: #04140a; }}

            QProgressBar {{ background-color: transparent; border: none; max-height: 2px; }}
            QProgressBar::chunk {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {NEON_GREEN}, stop:1 {NEON_GREEN_DIM}); border-radius: 1px; }}

            QTabWidget::pane {{ border: none; background: #060907; }}
            QTabBar {{ background: transparent; }}
            QTabBar::tab {{
                background: #0b0f0c; color: #5f8a70; padding: 9px 26px 9px 30px;
                border: 1px solid #182a1c;
                border-radius: 12px;
                margin: 6px 4px 4px 4px; min-width: 150px; max-width: 230px;
                font-weight: 500; font-size: 12.5px;
            }}
            QTabBar::tab:selected {{
                background: #10221a; color: #ffffff; border: 1px solid {NEON_GREEN};
            }}
            QTabBar::tab:hover:!selected {{ background: #0f1410; color: #b6f0c4; border-color: #2a4a34; }}

            QToolButton#chrome_add_btn {{
                background-color: #10160f; color: #8fe3a8; border: 1px solid #1c3322;
                border-radius: 13px; font-size: 16px; font-weight: bold;
            }}
            QToolButton#chrome_add_btn:hover {{ background-color: {NEON_GREEN}; color: #04140a; border-color: {NEON_GREEN}; }}
            QToolButton#tab_btn {{
                background: transparent; color: #547f63; border: none; border-radius: 8px;
                font-weight: bold; font-size: 12px; padding: 1px;
            }}
            QToolButton#tab_btn:hover {{ background-color: #1a2c1e; color: #ffffff; }}
            QToolButton#tab_close_btn:hover {{ background-color: {DANGER_RED}; color: #ffffff; }}
            QToolButton#tab_mute_btn {{ color: #2e4a37; }}
            QToolButton#tab_mute_btn[active="true"] {{ color: {NEON_GREEN}; }}
        """)

        self.back_btn = QPushButton("←")
        self.forward_btn = QPushButton("→")
        self.reload_btn = QPushButton("↻")
        for btn in (self.back_btn, self.forward_btn, self.reload_btn):
            btn.setObjectName("nav_icon_btn")
            btn.setFixedSize(34, 34)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.security_label = QLabel("")
        self.security_label.setFixedWidth(24)
        self.security_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.star_btn = QPushButton("☆")
        self.star_btn.setObjectName("nav_icon_btn")
        self.star_btn.setFixedSize(34, 34)
        self.star_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.bookmarks_btn = QPushButton("📑 Yer İmleri")
        self.history_btn = QPushButton("🕘 Geçmiş")

        self.passwords_btn = QPushButton("🔑")
        self.passwords_btn.setObjectName("accent_icon_btn")
        self.passwords_btn.setFixedSize(34, 34)
        self.passwords_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.settings_btn = QPushButton("⚙")
        self.settings_btn.setObjectName("nav_icon_btn")
        self.settings_btn.setFixedSize(34, 34)
        self.settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.address_bar = QLineEdit()
        self.address_bar.setPlaceholderText("URL girin veya arama yapın...")
        self.address_bar.setFixedHeight(34)

        self.back_btn.clicked.connect(self.current_web_view_back)
        self.forward_btn.clicked.connect(self.current_web_view_forward)
        self.reload_btn.clicked.connect(self.current_web_view_reload)
        self.star_btn.clicked.connect(self.toggle_bookmark_current)
        self.bookmarks_btn.clicked.connect(lambda: BookmarksDialog(self).exec())
        self.history_btn.clicked.connect(lambda: HistoryDialog(self).exec())
        self.passwords_btn.clicked.connect(self.open_passwords_dialog)
        self.settings_btn.clicked.connect(self.open_settings)
        self.address_bar.returnPressed.connect(self.load_url)

        nav_layout = QHBoxLayout()
        nav_layout.setContentsMargins(10, 8, 10, 8)
        nav_layout.setSpacing(8)
        nav_layout.addWidget(self.back_btn)
        nav_layout.addWidget(self.forward_btn)
        nav_layout.addWidget(self.reload_btn)
        nav_layout.addWidget(self.security_label)
        nav_layout.addWidget(self.address_bar)
        nav_layout.addWidget(self.star_btn)
        nav_layout.addWidget(self.bookmarks_btn)
        nav_layout.addWidget(self.history_btn)
        nav_layout.addWidget(self.passwords_btn)
        nav_layout.addWidget(self.settings_btn)

        toolbar_bar = QWidget()
        toolbar_bar.setObjectName("toolbar_bar")
        toolbar_bar.setLayout(nav_layout)

        toolbar_shadow = QGraphicsDropShadowEffect()
        toolbar_shadow.setBlurRadius(28)
        toolbar_shadow.setOffset(0, 3)
        toolbar_shadow.setColor(QColor(0, 0, 0, 160))
        toolbar_bar.setGraphicsEffect(toolbar_shadow)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(2)

        self.tabs = CustomTabWidget()
        self.tabs.setTabsClosable(False)
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tabs.currentChanged.connect(self.tab_changed)
        self.tabs.add_btn.clicked.connect(lambda: self.add_new_tab())

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(10, 10, 10, 0)
        main_layout.setSpacing(6)
        main_layout.addWidget(toolbar_bar)
        main_layout.addWidget(self.progress_bar)
        main_layout.addWidget(self.tabs, 1)

        container = QWidget()
        container.setLayout(main_layout)
        self.setCentralWidget(container)

        QShortcut(QKeySequence("Ctrl+T"), self, lambda: self.add_new_tab())
        QShortcut(QKeySequence("Ctrl+W"), self, lambda: self.close_tab(self.tabs.currentIndex()))
        QShortcut(QKeySequence("Ctrl+L"), self, self.focus_address_bar)
        QShortcut(QKeySequence("Ctrl+D"), self, self.toggle_bookmark_current)
        QShortcut(QKeySequence("Ctrl+H"), self, lambda: HistoryDialog(self).exec())
        QShortcut(QKeySequence("Ctrl+Shift+N"), self, lambda: self.add_new_tab(incognito=True))
        QShortcut(QKeySequence("F5"), self, self.current_web_view_reload)
        QShortcut(QKeySequence("Ctrl+="), self, self.zoom_in)
        QShortcut(QKeySequence("Ctrl++"), self, self.zoom_in)
        QShortcut(QKeySequence("Ctrl+-"), self, self.zoom_out)
        QShortcut(QKeySequence("Ctrl+0"), self, self.zoom_reset)
        QShortcut(QKeySequence("Ctrl+F"), self, self.find_in_page)

        self.add_new_tab()

    def authenticate_vault(self):
        if not CRYPTO_AVAILABLE:
            QMessageBox.warning(self, "Kasa Devre Dışı", "'cryptography' paketi kurulu değil, şifre kasası kullanılamıyor.")
            return False

        stored = self.store.get_meta("master_pw_hash")
        if stored is None:
            pw1, ok1 = QInputDialog.getText(
                self, "Ana Şifre Oluştur",
                "Şifre kasanız henüz korumasız. Kasaya erişimi korumak için bir ana şifre belirleyin:",
                QLE.EchoMode.Password
            )
            if not ok1 or not pw1:
                return False
            pw2, ok2 = QInputDialog.getText(self, "Ana Şifre Onayla", "Ana şifreyi tekrar girin:", QLE.EchoMode.Password)
            if not ok2 or pw1 != pw2:
                QMessageBox.warning(self, "Hata", "Şifreler eşleşmiyor. Tekrar deneyin.")
                return False
            self.store.set_meta("master_pw_hash", hash_master_password(pw1))
            return True

        pw, ok = QInputDialog.getText(
            self, "Ana Şifre", "Kayıtlı şifrelere erişmek için ana şifrenizi girin:", QLE.EchoMode.Password
        )
        if not ok:
            return False
        if verify_master_password(pw, stored):
            return True
        QMessageBox.warning(self, "Erişim Reddedildi", "Ana şifre yanlış.")
        return False

    def open_passwords_dialog(self):
        if self.authenticate_vault():
            PasswordsDialog(self).exec()

    def change_master_password(self):
        if not CRYPTO_AVAILABLE:
            QMessageBox.warning(self, "Kasa Devre Dışı", "'cryptography' paketi kurulu değil.")
            return
        stored = self.store.get_meta("master_pw_hash")
        if stored:
            old, ok = QInputDialog.getText(self, "Mevcut Ana Şifre", "Mevcut ana şifreyi girin:", QLE.EchoMode.Password)
            if not ok:
                return
            if not verify_master_password(old, stored):
                QMessageBox.warning(self, "Hata", "Mevcut şifre yanlış.")
                return
        new1, ok1 = QInputDialog.getText(self, "Yeni Ana Şifre", "Yeni ana şifreyi girin:", QLE.EchoMode.Password)
        if not ok1 or not new1:
            return
        new2, ok2 = QInputDialog.getText(self, "Onayla", "Yeni ana şifreyi tekrar girin:", QLE.EchoMode.Password)
        if not ok2 or new1 != new2:
            QMessageBox.warning(self, "Hata", "Şifreler eşleşmiyor.")
            return
        self.store.set_meta("master_pw_hash", hash_master_password(new1))
        QMessageBox.information(self, "Başarılı", "Ana şifre güncellendi.")

    def handle_download_request(self, download_item: QWebEngineDownloadRequest):
        default_filename = download_item.downloadFileName()
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Dosyayı Kaydet", default_filename
        )

        if save_path:
            download_item.setDownloadDirectory(os.path.dirname(save_path))
            download_item.setDownloadFileName(os.path.basename(save_path))
            download_item.accept()

            download_item.receivedBytesChanged.connect(
                lambda: self.update_download_progress(download_item)
            )
            download_item.isFinishedChanged.connect(
                lambda: self.on_download_finished(download_item)
            )
        else:
            download_item.cancel()

    def update_download_progress(self, download_item: QWebEngineDownloadRequest):
        total = download_item.totalBytes()
        received = download_item.receivedBytes()
        if total > 0:
            progress = int((received / total) * 100)
            self.progress_bar.setValue(progress)

    def on_download_finished(self, download_item: QWebEngineDownloadRequest):
        self.progress_bar.setValue(0)
        if download_item.state() == QWebEngineDownloadRequest.DownloadState.DownloadCompleted:
            QMessageBox.information(
                self, "İndirme Tamamlandı", f"Dosya başarıyla indirildi:\n{download_item.downloadFileName()}"
            )
        elif download_item.state() == QWebEngineDownloadRequest.DownloadState.DownloadCancelled:
            pass
        else:
            QMessageBox.warning(self, "Hata", "Dosya indirilirken bir sorun oluştu.")

    def open_settings(self):
        dialog = SettingsDialog(self)
        if dialog.exec():
            selected_engine = dialog.engine_combo.currentText()
            self.current_search_engine_name = selected_engine
            self.search_engine_url = SEARCH_ENGINES[selected_engine]
            self.interceptor.enabled = dialog.block_ads_check.isChecked()
            self.profile.settings().setAttribute(
                QWebEngineSettings.WebAttribute.JavascriptEnabled,
                dialog.js_check.isChecked()
            )
            self.incognito_profile.settings().setAttribute(
                QWebEngineSettings.WebAttribute.JavascriptEnabled,
                dialog.js_check.isChecked()
            )

    def focus_address_bar(self):
        self.address_bar.setFocus()
        self.address_bar.selectAll()

    def zoom_in(self):
        view = self.tabs.currentWidget()
        if view:
            view.setZoomFactor(min(view.zoomFactor() + 0.1, 3.0))

    def zoom_out(self):
        view = self.tabs.currentWidget()
        if view:
            view.setZoomFactor(max(view.zoomFactor() - 0.1, 0.3))

    def zoom_reset(self):
        view = self.tabs.currentWidget()
        if view:
            view.setZoomFactor(1.0)

    def find_in_page(self):
        view = self.tabs.currentWidget()
        if not view:
            return
        text, ok = QInputDialog.getText(self, "Sayfada Bul", "Aranacak metin:")
        if ok:
            view.findText(text)

    def update_security_indicator(self, qurl):
        scheme = qurl.scheme()
        if scheme == "https":
            self.security_label.setText("🔒")
            self.security_label.setStyleSheet(f"color: {NEON_GREEN}; font-size: 14px;")
            self.security_label.setToolTip("Güvenli bağlantı (HTTPS)")
        elif scheme == "http":
            self.security_label.setText("⚠")
            self.security_label.setStyleSheet(f"color: {WARN_AMBER}; font-size: 14px;")
            self.security_label.setToolTip(
                "Güvensiz bağlantı (HTTP) — bu sitede şifre veya bankacılık bilgisi girmeyin"
            )
        else:
            self.security_label.setText("")
            self.security_label.setToolTip("")

    def refresh_star_state(self):
        view = self.tabs.currentWidget()
        if not view:
            return
        url = view.url().toString()
        if self.store.is_bookmarked(url):
            self.star_btn.setText("★")
            self.star_btn.setObjectName("star_btn_active")
        else:
            self.star_btn.setText("☆")
            self.star_btn.setObjectName("")
        self.star_btn.style().unpolish(self.star_btn)
        self.star_btn.style().polish(self.star_btn)

    def toggle_bookmark_current(self):
        view = self.tabs.currentWidget()
        if not view:
            return
        url = view.url().toString()
        if url in ("", "about:blank"):
            return
        if self.store.is_bookmarked(url):
            self.store.remove_bookmark(url)
        else:
            self.store.add_bookmark(view.title() or url, url)
        self.refresh_star_state()

    def add_new_tab(self, qurl=None, label="Yeni Sekme", switch_to=True, incognito=False):
        web_view = QWebEngineView()
        web_view.setStyleSheet("background-color: #05070a;")
        web_view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        active_profile = self.incognito_profile if incognito else self.profile
        page = CustomWebEnginePage(active_profile, web_view)
        page.browser_window = self
        page.setBackgroundColor(QColor("#05070a"))
        page.renderProcessTerminated.connect(
            lambda status, code, view=web_view: self.handle_render_crash(view, status, code)
        )
        web_view.setPage(page)

        web_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        web_view.customContextMenuRequested.connect(
            lambda pos, view=web_view: self.show_custom_context_menu(pos, view)
        )

        if qurl is None or qurl.isEmpty() or qurl.toString() == "about:blank":
            web_view.setHtml(get_homepage_html(self.search_engine_url), QUrl("about:blank"))
        else:
            web_view.load(qurl)

        tab_label = "🕶 Gizli Sekme" if incognito else label
        i = self.tabs.addTab(web_view, tab_label)

        mute_btn = QToolButton()
        mute_btn.setText("🔊")
        mute_btn.setObjectName("tab_btn")
        mute_btn.setProperty("id", "tab_mute_btn")
        mute_btn.setFixedSize(16, 16)
        mute_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        mute_btn.show()
        mute_btn.clicked.connect(lambda _, view=web_view, btn=mute_btn: self.toggle_tab_mute(view, btn))

        left_container = QWidget()
        left_layout = QHBoxLayout(left_container)
        left_layout.setContentsMargins(8, 0, 4, 0)
        left_layout.addWidget(mute_btn)
        self.tabs.tabBar().setTabButton(i, QTabBar.ButtonPosition.LeftSide, left_container)

        close_btn = QToolButton()
        close_btn.setText("✕")
        close_btn.setObjectName("tab_btn")
        close_btn.setProperty("class", "tab_close_btn")
        close_btn.setFixedSize(16, 16)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(lambda _, view=web_view: self.close_tab_by_view(view))

        right_container = QWidget()
        right_layout = QHBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 8, 0)
        right_layout.addWidget(close_btn)
        self.tabs.tabBar().setTabButton(i, QTabBar.ButtonPosition.RightSide, right_container)

        if switch_to:
            self.tabs.setCurrentIndex(i)

        web_view.resize(self.tabs.size())
        QTimer.singleShot(0, lambda v=web_view: v.resize(self.tabs.size()))

        page.recentlyAudibleChanged.connect(
            lambda audible, view=web_view, btn=mute_btn: self.handle_audio_state(audible, view, btn)
        )

        web_view.urlChanged.connect(lambda qurl, view=web_view: self.update_url(qurl, view))
        web_view.titleChanged.connect(lambda title, view=web_view, inc=incognito: self.update_title(title, view, inc))
        web_view.loadProgress.connect(lambda progress, view=web_view: self.update_progress(progress, view))

        return web_view

    def handle_render_crash(self, view, status, exit_code):
        """Sekme render process'i çökerse tüm pencereyi değil sadece o sekmeyi etkiler."""
        i = self.tabs.indexOf(view)
        if i == -1:
            return
        self.tabs.setTabText(i, "⚠ Çöktü")
        reply = QMessageBox.warning(
            self, "Sekme Çöktü",
            "Bu sekmedeki sayfa beklenmedik şekilde durdu. Yeniden yüklensin mi?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            view.reload()

    def show_custom_context_menu(self, pos, view):
        menu = view.createStandardContextMenu()
        req = view.lastContextMenuRequest()

        if req and req.linkUrl().isValid():
            link_url = req.linkUrl()
            new_tab_action = QAction("Yeni Sekmede Aç", self)
            new_tab_action.triggered.connect(
                lambda: self.add_new_tab(qurl=link_url, label="Yükleniyor...", switch_to=False)
            )
            actions = menu.actions()
            if actions:
                menu.insertAction(actions[0], new_tab_action)
            else:
                menu.addAction(new_tab_action)

        menu.exec(view.mapToGlobal(pos))

    def handle_audio_state(self, audible, view, btn):
        if audible or view.page().isAudioMuted():
            btn.setProperty("active", "true")
        else:
            btn.setProperty("active", "false")
        btn.style().unpolish(btn)
        btn.style().polish(btn)

    def toggle_tab_mute(self, view, btn):
        page = view.page()
        is_muted = page.isAudioMuted()
        page.setAudioMuted(not is_muted)
        btn.setText("🔇" if not is_muted else "🔊")

    def close_tab_by_view(self, view):
        index = self.tabs.indexOf(view)
        if index != -1:
            self.close_tab(index)

    def close_tab(self, i):
        if i < 0 or i >= self.tabs.count():
            return
        view = self.tabs.widget(i)
        self.tabs.removeTab(i)
        if view:
            page = view.page()
            view.setPage(None)
            if page:
                page.deleteLater()
            view.deleteLater()
        if self.tabs.count() == 0:
            self.add_new_tab()

    def closeEvent(self, event):
        for i in range(self.tabs.count() - 1, -1, -1):
            view = self.tabs.widget(i)
            if view:
                page = view.page()
                view.setPage(None)
                if page:
                    page.deleteLater()
                view.deleteLater()
        event.accept()

    def tab_changed(self, i):
        current_web_view = self.tabs.currentWidget()
        if current_web_view:
            current_web_view.resize(self.tabs.size())
            current_web_view.show()
            url_str = current_web_view.url().toString()
            if url_str == "about:blank" or not url_str:
                self.address_bar.setText("")
            else:
                self.address_bar.setText(url_str)
            self.progress_bar.setValue(0)
            self.refresh_star_state()
            self.update_security_indicator(current_web_view.url())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        current_web_view = self.tabs.currentWidget()
        if current_web_view:
            current_web_view.resize(self.tabs.size())

    def update_url(self, qurl, view):
        if view == self.tabs.currentWidget():
            url_str = qurl.toString()
            if url_str != "about:blank":
                self.address_bar.setText(url_str)
            else:
                self.address_bar.setText("")
            self.refresh_star_state()
            self.update_security_indicator(qurl)

    def update_title(self, title, view, incognito=False):
        i = self.tabs.indexOf(view)
        if i == -1:
            return
        display_title = title
        if not title or title == "about:blank":
            display_title = "Gizli Sekme" if incognito else "Yeni Sekme"
        prefix = "🕶 " if incognito else ""
        shown = display_title[:15] + "..." if len(display_title) > 15 else display_title
        self.tabs.setTabText(i, prefix + shown)

        url_str = view.url().toString()
        if not incognito and title and url_str not in ("", "about:blank"):
            self.store.add_history(title, url_str)

    def update_progress(self, progress, view):
        if view == self.tabs.currentWidget():
            self.progress_bar.setValue(progress)
            if progress >= 100:
                self.progress_bar.setValue(0)

    def load_url(self):
        text = self.address_bar.text().strip()
        if not text:
            return
        if "." in text and not text.startswith("http") and " " not in text:
            url = "https://" + text
        elif text.startswith("http://") or text.startswith("https://"):
            url = text
        else:
            url = f"{self.search_engine_url}{text}"

        current_web_view = self.tabs.currentWidget()
        if current_web_view:
            current_web_view.load(QUrl(url))

    def current_web_view_back(self):
        if self.tabs.currentWidget():
            self.tabs.currentWidget().back()

    def current_web_view_forward(self):
        if self.tabs.currentWidget():
            self.tabs.currentWidget().forward()

    def current_web_view_reload(self):
        if self.tabs.currentWidget():
            self.tabs.currentWidget().reload()


def get_homepage_html(search_engine_url):
    return f"""
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="utf-8">
    <title>Yeni Sekme</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        html, body {{
            color: #d7ffe0;
            font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            display: flex; flex-direction: column; justify-content: center; align-items: center;
            height: 100vh; overflow: hidden; position: relative;
            background:
                linear-gradient(180deg, rgba(3,5,4,0.55) 0%, rgba(3,5,4,0.72) 55%, rgba(3,5,4,0.85) 100%),
                url("{APP_WALLPAPER_DATA_URI}") center center / cover no-repeat,
                #05070a;
        }}
        .container {{
            position: relative; z-index: 1; text-align: center; width: 100%; max-width: 620px;
            padding: 48px 40px; border-radius: 28px;
            background: rgba(11, 15, 12, 0.55);
            border: 1px solid rgba(0, 255, 102, 0.1);
            backdrop-filter: blur(18px);
            box-shadow: 0 20px 60px rgba(0,0,0,0.55);
        }}
        .logo-title {{
            font-weight: 800; font-size: 3.4rem; letter-spacing: -1.5px;
            background: linear-gradient(135deg, #ffffff 0%, #9fe8b4 50%, #00ff66 100%);
            -webkit-background-clip: text; -webkit-text-fill-color: transparent;
            margin-bottom: 6px; text-shadow: 0 0 30px rgba(0, 255, 102, 0.25);
        }}
        .search-box {{
            display: flex; align-items: center; background: rgba(6, 10, 7, 0.85);
            border: 1px solid rgba(0, 255, 102, 0.18);
            border-radius: 30px; padding: 6px 8px 6px 22px; transition: all 0.25s ease;
            box-shadow: inset 0 1px 0 rgba(255,255,255,0.03);
        }}
        .search-box:focus-within {{ border-color: #00ff66; box-shadow: 0 0 0 4px rgba(0, 255, 102, 0.12); transform: translateY(-1px); }}
        .search-box input {{ background: transparent; border: none; color: #eafff0; font-size: 1.02rem; width: 100%; outline: none; padding: 12px 6px; }}
        .search-box input::placeholder {{ color: #4d6f57; }}
        .search-box button {{
            background: linear-gradient(135deg, #00ff66, #00b347); border: none; color: #04140a;
            cursor: pointer; font-size: 1.1rem; width: 42px; height: 42px; border-radius: 50%; flex-shrink: 0;
            display: flex; align-items: center; justify-content: center; transition: all 0.2s ease;
            box-shadow: 0 0 16px rgba(0, 255, 102, 0.35);
        }}
        .search-box button:hover {{ transform: scale(1.08) rotate(8deg); box-shadow: 0 0 22px rgba(0, 255, 102, 0.6); }}
        .quick-links {{ display: flex; gap: 12px; justify-content: center; margin-top: 30px; flex-wrap: wrap; }}
        .shortcut {{
            display: flex; align-items: center; gap: 8px;
            background: rgba(0, 255, 102, 0.04); border: 1px solid rgba(0, 255, 102, 0.1);
            padding: 10px 18px; border-radius: 14px; color: #9fd8b0; text-decoration: none;
            font-size: 0.85rem; font-weight: 500; transition: all 0.2s ease;
        }}
        .shortcut:hover {{ background: rgba(0, 255, 102, 0.12); border-color: rgba(0, 255, 102, 0.5); color: #ffffff; box-shadow: 0 6px 18px rgba(0, 255, 102, 0.15); transform: translateY(-2px); }}
        .clock {{ margin-top: 30px; font-size: 0.78rem; color: #3f6349; letter-spacing: 1px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="logo-title" style="margin-bottom: 30px;">TOWER</div>
        <form action="{search_engine_url.split('?')[0]}" method="get" class="search-box">
            <input type="text" name="{ 'q' if 'startpage' not in search_engine_url else 'query' }" placeholder="Web'de ara veya URL girin..." autofocus required autocomplete="off">
            <button type="submit">➔</button>
        </form>
        <div class="quick-links">
            <a href="https://search.brave.com" class="shortcut">🦁 Brave</a>
            <a href="https://youtube.com" class="shortcut">▶️ YouTube</a>
            <a href="https://github.com" class="shortcut">🐙 GitHub</a>
            <a href="https://reddit.com" class="shortcut">👽 Reddit</a>
        </div>
        <div class="clock" id="clock"></div>
    </div>
    <script>
        function tick() {{
            var now = new Date();
            var d = now.toLocaleDateString('tr-TR', {{ weekday: 'long', day: 'numeric', month: 'long' }});
            var t = now.toLocaleTimeString('tr-TR', {{ hour: '2-digit', minute: '2-digit' }});
            var el = document.getElementById('clock');
            if (el) el.textContent = d + '  ·  ' + t;
        }}
        tick();
        setInterval(tick, 15000);
    </script>
</body>
</html>
"""


if __name__ == "__main__":
    if hasattr(QApplication, "setHighDpiScaleFactorRoundingPolicy"):
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )

    ensure_icon_file()

    app = QApplication(sys.argv)
    app.setApplicationName("Tower Browser")
    app.setWindowIcon(load_app_icon())
    window = TowerBrowser()
    window.show()
    sys.exit(app.exec())
