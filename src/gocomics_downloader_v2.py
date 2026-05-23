# -*- coding: utf-8 -*-

import sys
import subprocess
import importlib.util


def install_package(import_name, pip_name=None):
    pip_name = pip_name or import_name
    if importlib.util.find_spec(import_name) is not None:
        return
    print(f"Installing missing package: {pip_name}")
    subprocess.check_call([sys.executable, "-m", "pip", "install", pip_name])


install_package("requests")
install_package("PIL", "pillow")
install_package("PySide6")


import datetime
import os
import random
import re
import shutil
import time
import zipfile
from html import escape
from urllib.parse import urlparse

import requests
from PIL import Image

from PySide6.QtCore import Qt, QThread, Signal, QPointF, QTimer
from PySide6.QtGui import QColor, QPainter, QBrush, QPen, QLinearGradient, QPixmap, QCursor, QPolygonF
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QFileDialog,
    QCheckBox,
    QComboBox,
    QProgressBar,
    QMessageBox,
    QFrame,
)


KINDLE_MODELS = [
    "Kindle Basic",
    "Kindle Paperwhite",
    "Kindle Oasis",
    "Kindle Scribe",
]

KOBO_MODELS = [
    "Kobo Clara BW",
    "Kobo Clara Colour",
    "Kobo Libra Colour",
    "Kobo Sage",
    "Kobo Elipsa",
]

APP_STYLE = """
* {
    font-family: Segoe UI;
    color: #f5f7ff;
}

QWidget {
    background: transparent;
}

QFrame#Panel {
    background-color: rgba(16, 20, 38, 225);
    border: 1px solid rgba(92, 109, 170, 150);
    border-radius: 24px;
}

QLabel#Title {
    font-size: 34px;
    font-weight: 800;
    color: #f5f7ff;
}

QLabel#SectionTitle {
    font-size: 18px;
    font-weight: 800;
    color: #f5f7ff;
}

QLabel#SmallLabel {
    font-size: 10px;
    font-weight: 700;
    color: #aeb8d0;
}

QLineEdit {
    background-color: #11182d;
    border: 1px solid #303a61;
    border-radius: 12px;
    padding: 8px 12px;
    font-size: 12px;
    selection-background-color: #20eaff;
    selection-color: #071025;
}

QLineEdit:focus {
    border: 1px solid #20eaff;
}

QComboBox {
    background-color: #11182d;
    border: 1px solid #303a61;
    border-radius: 12px;
    padding: 8px 12px;
    font-size: 12px;
}

QComboBox:hover {
    border: 1px solid #20eaff;
}

QComboBox::drop-down {
    border: 0px;
    width: 32px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 6px solid transparent;
    border-right: 6px solid transparent;
    border-top: 7px solid #20eaff;
    margin-right: 10px;
}

QComboBox QAbstractItemView {
    background-color: #11182d;
    color: #f5f7ff;
    border: 1px solid #303a61;
    selection-background-color: #202844;
    outline: none;
}

QPushButton {
    background-color: #171d34;
    border: 2px solid #20eaff;
    border-radius: 16px;
    padding: 10px 18px;
    font-size: 11px;
    font-weight: 800;
}

QPushButton:hover {
    background-color: #202844;
    border: 2px solid #31e878;
}

QPushButton:pressed {
    background-color: #11182d;
    padding-top: 12px;
    padding-bottom: 8px;
}

QPushButton#StartButton {
    border-color: #31e878;
}

QPushButton#StopButton {
    border-color: #ff42d0;
}

QPushButton#BrowseButton {
    border-color: #8b5cff;
}

QCheckBox {
    spacing: 9px;
    font-size: 11px;
    font-weight: 800;
    color: #aeb8d0;
}

QCheckBox::indicator {
    width: 22px;
    height: 22px;
    border-radius: 7px;
    border: 2px solid #384263;
    background-color: #0d1326;
}

QCheckBox::indicator:hover {
    border: 2px solid #20eaff;
    background-color: #18213b;
}

QCheckBox::indicator:checked {
    border: 2px solid #31e878;
    background-color: #1f2945;
}

QProgressBar {
    background-color: #090e1e;
    border: 1px solid #34406a;
    border-radius: 14px;
    height: 28px;
    text-align: center;
    font-weight: 800;
}

QProgressBar::chunk {
    background-color: #31e878;
    border-radius: 14px;
}
"""


def make_pixel_hand_cursor(scale=2):
    """Returns a pixel hand cursor similar to old web hand cursors. App-only when set on the window/app widgets."""
    hand = [
        "0000002220000000",
        "0000021112000000",
        "0000021112000000",
        "0000021112000000",
        "0000021112000000",
        "0000021112200000",
        "0000021111122000",
        "0000221111112000",
        "0002111111112000",
        "0002111111112000",
        "0002111111112000",
        "0002111111220000",
        "0002111112000000",
        "0000211112000000",
        "0000021112000000",
        "0000002222000000",
    ]

    width = len(hand[0]) * scale
    height = len(hand) * scale

    pix = QPixmap(width, height)
    pix.fill(Qt.transparent)

    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing, False)

    for y, row in enumerate(hand):
        for x, ch in enumerate(row):
            if ch == "0":
                continue
            color = QColor("#ffffff") if ch == "1" else QColor("#000000")
            painter.fillRect(x * scale, y * scale, scale, scale, color)

    painter.end()

    return QCursor(pix, 6 * scale // 2, 2 * scale // 2)


class AnimatedBackground(QWidget):
    def __init__(self):
        super().__init__()
        self.mouse_x = 0
        self.mouse_y = 0
        self.particles = []

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(33)

        self.setMouseTracking(True)
        self.reset_particles()

    def reset_particles(self):
        w = max(self.width(), 1000)
        h = max(self.height(), 700)
        count = min(90, max(35, (w * h) // 26000))

        self.particles = []
        for _ in range(count):
            self.particles.append({
                "x": random.uniform(0, w),
                "y": random.uniform(0, h),
                "r": random.uniform(1.0, 2.3),
                "vx": random.uniform(-0.20, 0.20),
                "vy": random.uniform(0.12, 0.55),
            })

    def resizeEvent(self, event):
        self.reset_particles()
        super().resizeEvent(event)

    def mouseMoveEvent(self, event):
        pos = event.position()
        self.mouse_x = pos.x()
        self.mouse_y = pos.y()
        super().mouseMoveEvent(event)

    def tick(self):
        w = max(self.width(), 1)
        h = max(self.height(), 1)

        for p in self.particles:
            pull_x = (self.mouse_x - p["x"]) * 0.0012
            pull_y = (self.mouse_y - p["y"]) * 0.0006

            p["x"] += p["vx"] + pull_x
            p["y"] += p["vy"] + pull_y

            if p["y"] > h + 12:
                p["y"] = -12
                p["x"] = random.uniform(0, w)

            if p["x"] < -12:
                p["x"] = w + 12
            elif p["x"] > w + 12:
                p["x"] = -12

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        w = self.width()
        h = self.height()

        base = QLinearGradient(0, 0, w, h)
        base.setColorAt(0.0, QColor("#081127"))
        base.setColorAt(0.35, QColor("#142052"))
        base.setColorAt(0.70, QColor("#2c1558"))
        base.setColorAt(1.0, QColor("#073f52"))
        painter.fillRect(self.rect(), base)

        mx = self.mouse_x / max(1, w)
        my = self.mouse_y / max(1, h)

        ox = (mx - 0.5) * 180
        oy = (my - 0.5) * 110

        waves = [
            ("#0b3774", -w * 0.45 + ox, h * 0.10 + oy * 0.3, 0.55),
            ("#12306b", -w * 0.30 + ox * 0.5, h * 0.32 + oy * 0.4, 0.50),
            ("#36147a", w * 0.05 - ox * 0.4, -h * 0.18 + oy * 0.5, 0.48),
            ("#641564", w * 0.22 - ox * 0.3, h * 0.16 + oy * 0.25, 0.44),
            ("#075d67", -w * 0.28 + ox * 0.6, h * 0.68 - oy * 0.35, 0.52),
            ("#0c465d", w * 0.18 + ox * 0.2, h * 0.78 - oy * 0.3, 0.48),
        ]

        painter.setPen(Qt.NoPen)

        for color, wx, wy, thickness in waves:
            band = max(w, h) * thickness
            poly = QPolygonF([
                QPointF(wx, wy),
                QPointF(wx + w * 0.95, wy - band * 0.35),
                QPointF(wx + w * 1.95, wy + h * 0.25),
                QPointF(wx + w * 1.70, wy + h * 0.25 + band),
                QPointF(wx + w * 0.35, wy + band),
                QPointF(wx - w * 0.75, wy + h * 0.25),
            ])
            c = QColor(color)
            c.setAlpha(175)
            painter.setBrush(QBrush(c))
            painter.drawPolygon(poly)

        for i in range(-120, h + 180, 150):
            poly = QPolygonF([
                QPointF(-w * 0.2, i + 85),
                QPointF(w * 1.2, i - 35),
                QPointF(w * 1.2, i + 25),
                QPointF(-w * 0.2, i + 145),
            ])
            c = QColor("#081327")
            c.setAlpha(120)
            painter.setBrush(QBrush(c))
            painter.drawPolygon(poly)

        painter.setBrush(QBrush(QColor("#aab3c2")))
        painter.setPen(Qt.NoPen)
        for p in self.particles:
            painter.drawEllipse(QPointF(p["x"], p["y"]), p["r"], p["r"])


class DownloaderWorker(QThread):
    progress = Signal(int, int, int)
    status = Signal(str)
    output = Signal(str)
    finished_ok = Signal()
    error = Signal(str)

    def __init__(self, comic_name, start_date, end_date, root_folder, delay_ms, overwrite, make_epub, device, model):
        super().__init__()
        self.comic_name = comic_name
        self.start_date = start_date
        self.end_date = end_date
        self.root_folder = root_folder
        self.delay_ms = delay_ms
        self.overwrite = overwrite
        self.make_epub = make_epub
        self.device = device
        self.model = model
        self.stop_requested = False
        self.pause_requested = False

        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.gocomics.com/",
        })

    def request_stop(self):
        self.stop_requested = True
        self.pause_requested = False

    def request_pause(self):
        self.pause_requested = True

    def request_resume(self):
        self.pause_requested = False

    def build_page_url(self, date_obj):
        return f"https://www.gocomics.com/{self.comic_name}/{date_obj.year}/{date_obj.month:02d}/{date_obj.day:02d}"

    def extract_image_url(self, html):
        meta_patterns = [
            r'<meta\s+property=["\']og:image["\']\s+content=["\']([^"\']+)["\']',
            r'<meta\s+content=["\']([^"\']+)["\']\s+property=["\']og:image["\']',
            r'<meta\s+name=["\']twitter:image["\']\s+content=["\']([^"\']+)["\']',
            r'<meta\s+content=["\']([^"\']+)["\']\s+name=["\']twitter:image["\']',
        ]

        for pattern in meta_patterns:
            match = re.search(pattern, html, re.IGNORECASE)
            if match:
                url = match.group(1).replace("&amp;", "&")
                if "featureassets.gocomics.com/assets/" in url or "assets.amuniversal.com" in url:
                    return url

        feature_match = re.search(
            r'https://featureassets\.gocomics\.com/assets/[A-Za-z0-9]+(?:\?[^"\'>\s]+)?',
            html,
        )
        if feature_match:
            return feature_match.group(0).replace("&amp;", "&")

        old_match = re.search(r'https://assets\.amuniversal\.com/[A-Za-z0-9]+(?:\?[^"\'>\s]+)?', html)
        if old_match:
            return old_match.group(0).replace("&amp;", "&")

        return None

    def get_extension(self, img_url, content_type):
        content_type = (content_type or "").lower()
        if "jpeg" in content_type or "jpg" in content_type:
            return ".jpg"
        if "png" in content_type:
            return ".png"
        if "gif" in content_type:
            return ".gif"
        if "webp" in content_type:
            return ".webp"

        path = urlparse(img_url).path.lower()
        for ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
            if path.endswith(ext):
                return ext
        return ".jpg"

    def download_one(self, date_obj, folder):
        page_response = self.session.get(self.build_page_url(date_obj), timeout=25, allow_redirects=True)
        if page_response.status_code != 200:
            return None

        image_url = self.extract_image_url(page_response.text)
        if not image_url:
            return None

        image_response = self.session.get(image_url, timeout=30, allow_redirects=True)
        if image_response.status_code != 200:
            return None

        ext = self.get_extension(image_url, image_response.headers.get("Content-Type", ""))
        save_path = os.path.join(folder, f"{date_obj.isoformat()}{ext}")

        if os.path.exists(save_path) and not self.overwrite:
            return save_path

        with open(save_path, "wb") as f:
            f.write(image_response.content)
        return save_path

    def clean_epub_filename(self, filename):
        return re.sub(r"[^A-Za-z0-9._-]", "_", filename)

    def maybe_convert_image_for_epub(self, src_path, dst_path):
        ext = os.path.splitext(src_path)[1].lower()
        if ext != ".webp":
            shutil.copy2(src_path, dst_path)
            return os.path.basename(dst_path)

        jpg_name = os.path.splitext(os.path.basename(dst_path))[0] + ".jpg"
        jpg_path = os.path.join(os.path.dirname(dst_path), jpg_name)
        img = Image.open(src_path).convert("RGB")
        img.save(jpg_path, "JPEG", quality=92)
        return jpg_name

    def media_type_for(self, filename):
        ext = os.path.splitext(filename)[1].lower()
        if ext in [".jpg", ".jpeg"]:
            return "image/jpeg"
        if ext == ".png":
            return "image/png"
        if ext == ".gif":
            return "image/gif"
        if ext == ".webp":
            return "image/webp"
        return "image/jpeg"

    def model_css(self, device, model):
        model = model.lower()
        width_rule = "width: 100%;"
        max_height = "98vh"

        if device == "kindle" and "basic" in model:
            max_height = "96vh"
        if device == "kindle" and "scribe" in model:
            width_rule = "width: 96%;"
        if device == "kobo" and "elipsa" in model:
            width_rule = "width: 96%;"
        if device == "kobo" and "sage" in model:
            width_rule = "width: 97%;"
        if device == "kobo" and "clara" in model:
            max_height = "96vh"

        return f"""
@page {{ margin: 0; }}
html, body {{
  margin: 0;
  padding: 0;
  background: #ffffff;
  width: 100%;
  height: 100%;
}}
.page {{
  margin: 0;
  padding: 0;
  text-align: center;
  width: 100%;
  height: 100%;
  page-break-after: always;
}}
img {{
  display: block;
  margin: 0 auto;
  max-width: 100%;
  max-height: {max_height};
  {width_rule}
  height: auto;
}}
"""

    def create_epub(self, comic_name, image_folder, epub_path, device, model):
        image_files = sorted([
            f for f in os.listdir(image_folder)
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp"))
        ])
        if not image_files:
            return False

        build_dir = os.path.join(image_folder, "_epub_build")
        if os.path.exists(build_dir):
            shutil.rmtree(build_dir)

        meta_inf = os.path.join(build_dir, "META-INF")
        oebps = os.path.join(build_dir, "OEBPS")
        images_dir = os.path.join(oebps, "images")
        text_dir = os.path.join(oebps, "text")
        styles_dir = os.path.join(oebps, "styles")

        os.makedirs(meta_inf, exist_ok=True)
        os.makedirs(images_dir, exist_ok=True)
        os.makedirs(text_dir, exist_ok=True)
        os.makedirs(styles_dir, exist_ok=True)

        with open(os.path.join(build_dir, "mimetype"), "w", encoding="utf-8") as f:
            f.write("application/epub+zip")

        with open(os.path.join(meta_inf, "container.xml"), "w", encoding="utf-8") as f:
            f.write("""<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
""")

        with open(os.path.join(styles_dir, "style.css"), "w", encoding="utf-8") as f:
            f.write(self.model_css(device, model))

        copied_images = []
        for original in image_files:
            safe_name = self.clean_epub_filename(original)
            final_name = self.maybe_convert_image_for_epub(
                os.path.join(image_folder, original),
                os.path.join(images_dir, safe_name),
            )
            copied_images.append(final_name)

        page_files = []
        for index, image_name in enumerate(copied_images, start=1):
            page_name = f"page_{index:05d}.xhtml"
            page_files.append(page_name)
            title = f"{comic_name} {index}"
            html = f'''<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml">
<head>
  <title>{escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="../styles/style.css"/>
</head>
<body>
  <div class="page">
    <img src="../images/{escape(image_name)}" alt="{escape(title)}"/>
  </div>
</body>
</html>
'''
            with open(os.path.join(text_dir, page_name), "w", encoding="utf-8") as f:
                f.write(html)

        nav_items = [
            f'      <li><a href="text/{page_name}">Strip {i}</a></li>'
            for i, page_name in enumerate(page_files, start=1)
        ]
        nav_xhtml = f'''<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head><title>{escape(comic_name)} Navigation</title></head>
<body>
  <nav epub:type="toc" id="toc">
    <h1>{escape(comic_name)}</h1>
    <ol>
{chr(10).join(nav_items)}
    </ol>
  </nav>
</body>
</html>
'''
        with open(os.path.join(oebps, "nav.xhtml"), "w", encoding="utf-8") as f:
            f.write(nav_xhtml)

        ncx_points = []
        for i, page_name in enumerate(page_files, start=1):
            ncx_points.append(f'''    <navPoint id="navPoint-{i}" playOrder="{i}">
      <navLabel><text>Strip {i}</text></navLabel>
      <content src="text/{page_name}"/>
    </navPoint>''')

        toc_ncx = f'''<?xml version="1.0" encoding="UTF-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="gocomics-{escape(comic_name)}"/>
    <meta name="dtb:depth" content="1"/>
    <meta name="dtb:totalPageCount" content="0"/>
    <meta name="dtb:maxPageNumber" content="0"/>
  </head>
  <docTitle><text>{escape(comic_name)}</text></docTitle>
  <navMap>
{chr(10).join(ncx_points)}
  </navMap>
</ncx>
'''
        with open(os.path.join(oebps, "toc.ncx"), "w", encoding="utf-8") as f:
            f.write(toc_ncx)

        manifest = [
            '    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
            '    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
            '    <item id="css" href="styles/style.css" media-type="text/css"/>',
        ]
        spine = []

        for i, page_name in enumerate(page_files, start=1):
            manifest.append(f'    <item id="page{i}" href="text/{page_name}" media-type="application/xhtml+xml"/>')
            spine.append(f'    <itemref idref="page{i}"/>')

        for i, image_name in enumerate(copied_images, start=1):
            manifest.append(f'    <item id="img{i}" href="images/{escape(image_name)}" media-type="{self.media_type_for(image_name)}"/>')

        opf = f'''<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="bookid">gocomics-{escape(comic_name)}-{escape(device)}-{escape(model)}</dc:identifier>
    <dc:title>{escape(comic_name)} ({escape(device)} - {escape(model)})</dc:title>
    <dc:language>en</dc:language>
    <dc:creator>GoComics Downloader</dc:creator>
  </metadata>
  <manifest>
{chr(10).join(manifest)}
  </manifest>
  <spine toc="ncx">
{chr(10).join(spine)}
  </spine>
</package>
'''
        with open(os.path.join(oebps, "content.opf"), "w", encoding="utf-8") as f:
            f.write(opf)

        if os.path.exists(epub_path):
            os.remove(epub_path)

        with zipfile.ZipFile(epub_path, "w") as epub:
            epub.write(os.path.join(build_dir, "mimetype"), "mimetype", compress_type=zipfile.ZIP_STORED)
            for root, _, files in os.walk(build_dir):
                for file in files:
                    full_path = os.path.join(root, file)
                    rel = os.path.relpath(full_path, build_dir).replace("\\", "/")
                    if rel == "mimetype":
                        continue
                    epub.write(full_path, rel, compress_type=zipfile.ZIP_DEFLATED)

        shutil.rmtree(build_dir)
        return True

    def run(self):
        try:
            comic_folder = os.path.join(self.root_folder, self.comic_name)
            os.makedirs(comic_folder, exist_ok=True)
            self.output.emit(f"Output: {comic_folder}")

            total = (self.end_date - self.start_date).days + 1
            done = 0
            current = self.start_date
            self.status.emit("Running")

            while current <= self.end_date:
                if self.stop_requested:
                    self.status.emit("Stopped")
                    return

                while self.pause_requested:
                    self.status.emit("Paused")
                    time.sleep(0.15)
                    if self.stop_requested:
                        self.status.emit("Stopped")
                        return

                self.status.emit(f"Downloading {current.isoformat()}")
                try:
                    self.download_one(current, comic_folder)
                except Exception:
                    pass

                done += 1
                remaining = max(0, total - done)
                self.progress.emit(done, total, remaining)
                current += datetime.timedelta(days=1)

                if current <= self.end_date:
                    time.sleep(self.delay_ms / 1000)

            if self.make_epub and not self.stop_requested:
                self.status.emit("Building EPUB")
                safe_model = re.sub(r"[^A-Za-z0-9_-]+", "_", self.model.lower())
                epub_path = os.path.join(comic_folder, f"{self.comic_name}_{self.device}_{safe_model}.epub")
                self.create_epub(self.comic_name, comic_folder, epub_path, self.device, self.model)
                self.output.emit(f"Output: {epub_path}")

            self.status.emit("Finished")
            self.finished_ok.emit()

        except Exception as e:
            self.error.emit(str(e))


class MainWindow(AnimatedBackground):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GoComics Downloader")
        self.setMinimumSize(1050, 720)
        self.setStyleSheet(APP_STYLE)

        self.worker = None
        self.start_time = None
        self.done_images = 0
        self.total_images = 0

        self.app_cursor = make_pixel_hand_cursor(scale=2)
        self.setCursor(self.app_cursor)  # App-only cursor; not systemwide.
        self.build_ui()

    def make_panel(self):
        panel = QFrame()
        panel.setObjectName("Panel")
        return panel

    def make_label(self, text):
        label = QLabel(text)
        label.setObjectName("SmallLabel")
        return label

    def input_block(self, title, widget):
        box = QVBoxLayout()
        box.setSpacing(6)
        box.addWidget(self.make_label(title))
        box.addWidget(widget)
        widget.setCursor(self.app_cursor)
        return box

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(46, 38, 46, 42)
        root.setSpacing(24)

        title = QLabel("GoComics Downloader")
        title.setObjectName("Title")
        title.setCursor(self.app_cursor)
        root.addWidget(title)

        config_panel = self.make_panel()
        config_panel.setCursor(self.app_cursor)
        config_layout = QVBoxLayout(config_panel)
        config_layout.setContentsMargins(32, 28, 32, 30)
        config_layout.setSpacing(24)

        grid = QGridLayout()
        grid.setHorizontalSpacing(22)
        grid.setVerticalSpacing(18)

        self.comic_input = QLineEdit("calvinandhobbes")
        self.start_input = QLineEdit("1985-11-18")
        self.end_input = QLineEdit(datetime.date.today().isoformat())
        self.delay_input = QLineEdit("500")
        self.folder_input = QLineEdit(os.path.abspath("./comics"))

        grid.addLayout(self.input_block("Comic URL name", self.comic_input), 0, 0)
        grid.addLayout(self.input_block("Start date", self.start_input), 0, 1)
        grid.addLayout(self.input_block("End date", self.end_input), 0, 2)
        grid.addLayout(self.input_block("Delay ms", self.delay_input), 1, 0)
        grid.addLayout(self.input_block("Root save folder", self.folder_input), 1, 1, 1, 2)

        self.browse_btn = QPushButton("Browse")
        self.browse_btn.setObjectName("BrowseButton")
        self.browse_btn.setCursor(self.app_cursor)
        self.browse_btn.clicked.connect(self.browse_folder)
        grid.addWidget(self.browse_btn, 1, 3)
        config_layout.addLayout(grid)

        options_row = QHBoxLayout()
        options_row.setSpacing(18)

        self.overwrite_check = QCheckBox("Overwrite images")
        self.epub_check = QCheckBox("Create EPUB")
        self.epub_check.setChecked(True)
        self.kindle_check = QCheckBox("Kindle")
        self.kobo_check = QCheckBox("Kobo")
        self.kobo_check.setChecked(True)

        for widget in [self.overwrite_check, self.epub_check, self.kindle_check, self.kobo_check]:
            widget.setCursor(self.app_cursor)

        self.kindle_check.clicked.connect(self.select_kindle)
        self.kobo_check.clicked.connect(self.select_kobo)

        options_row.addWidget(self.overwrite_check)
        options_row.addWidget(self.epub_check)
        options_row.addSpacing(20)
        options_row.addWidget(QLabel("EPUB type"))
        options_row.addWidget(self.kindle_check)
        options_row.addWidget(self.kobo_check)
        options_row.addStretch(1)
        config_layout.addLayout(options_row)

        model_row = QHBoxLayout()
        model_row.setSpacing(22)

        self.kindle_combo = QComboBox()
        self.kindle_combo.addItems(KINDLE_MODELS)
        self.kindle_combo.setCurrentText("Kindle Paperwhite")
        self.kindle_combo.setCursor(self.app_cursor)

        self.kobo_combo = QComboBox()
        self.kobo_combo.addItems(KOBO_MODELS)
        self.kobo_combo.setCurrentText("Kobo Libra Colour")
        self.kobo_combo.setCursor(self.app_cursor)

        model_row.addLayout(self.input_block("Kindle model", self.kindle_combo))
        model_row.addLayout(self.input_block("Kobo model", self.kobo_combo))
        model_row.addStretch(1)
        config_layout.addLayout(model_row)

        buttons_row = QHBoxLayout()
        buttons_row.setSpacing(18)

        self.start_btn = QPushButton("Start")
        self.start_btn.setObjectName("StartButton")
        self.pause_btn = QPushButton("Pause")
        self.resume_btn = QPushButton("Resume")
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("StopButton")
        self.test_btn = QPushButton("Test URL")

        for btn in [self.start_btn, self.pause_btn, self.resume_btn, self.stop_btn, self.test_btn]:
            btn.setCursor(self.app_cursor)

        self.start_btn.clicked.connect(self.start_download)
        self.pause_btn.clicked.connect(self.pause_download)
        self.resume_btn.clicked.connect(self.resume_download)
        self.stop_btn.clicked.connect(self.stop_download)
        self.test_btn.clicked.connect(self.test_url)

        buttons_row.addWidget(self.start_btn)
        buttons_row.addWidget(self.pause_btn)
        buttons_row.addWidget(self.resume_btn)
        buttons_row.addWidget(self.stop_btn)
        buttons_row.addWidget(self.test_btn)
        buttons_row.addStretch(1)
        config_layout.addLayout(buttons_row)

        root.addWidget(config_panel)

        progress_panel = self.make_panel()
        progress_panel.setCursor(self.app_cursor)
        progress_layout = QVBoxLayout(progress_panel)
        progress_layout.setContentsMargins(32, 28, 32, 30)
        progress_layout.setSpacing(18)

        section = QLabel("Download Progress")
        section.setObjectName("SectionTitle")
        section.setCursor(self.app_cursor)
        progress_layout.addWidget(section)

        status_row = QHBoxLayout()
        self.status_label = QLabel("Status: Idle")
        self.status_label.setStyleSheet("font-size: 12px; font-weight: 800; color: #20eaff;")
        self.percent_label = QLabel("0%")
        self.percent_label.setAlignment(Qt.AlignRight)
        self.percent_label.setStyleSheet("font-size: 12px; font-weight: 800;")
        status_row.addWidget(self.status_label)
        status_row.addStretch(1)
        status_row.addWidget(self.percent_label)
        progress_layout.addLayout(status_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setCursor(self.app_cursor)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)

        detail_row = QHBoxLayout()
        self.eta_label = QLabel("ETA: --")
        self.remaining_label = QLabel("Images remaining: 0")
        self.eta_label.setStyleSheet("font-size: 12px; font-weight: 800; color: #aeb8d0;")
        self.remaining_label.setStyleSheet("font-size: 12px; font-weight: 800; color: #aeb8d0;")
        detail_row.addWidget(self.eta_label)
        detail_row.addSpacing(30)
        detail_row.addWidget(self.remaining_label)
        detail_row.addStretch(1)
        progress_layout.addLayout(detail_row)

        self.output_label = QLabel("Output: --")
        self.output_label.setStyleSheet("font-size: 10px; color: #aeb8d0;")
        progress_layout.addWidget(self.output_label)
        root.addWidget(progress_panel, stretch=1)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.showNormal()
        elif event.key() == Qt.Key_F11:
            self.showNormal() if self.isFullScreen() else self.showFullScreen()
        else:
            super().keyPressEvent(event)

    def select_kindle(self):
        if self.kindle_check.isChecked():
            self.kobo_check.setChecked(False)
        elif not self.kobo_check.isChecked():
            self.kobo_check.setChecked(True)

    def select_kobo(self):
        if self.kobo_check.isChecked():
            self.kindle_check.setChecked(False)
        elif not self.kindle_check.isChecked():
            self.kindle_check.setChecked(True)

    def browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose root save folder")
        if folder:
            self.folder_input.setText(folder)

    def validate_inputs(self):
        comic_name = self.comic_input.text().strip()
        start_text = self.start_input.text().strip()
        end_text = self.end_input.text().strip()
        root_folder = self.folder_input.text().strip()
        delay_text = self.delay_input.text().strip()

        if not comic_name:
            raise ValueError("Comic name cannot be empty.")
        if "/" in comic_name or "\\" in comic_name:
            raise ValueError("Use only the URL name, like calvinandhobbes, not the full URL.")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", comic_name):
            raise ValueError("Comic name can only use letters, numbers, underscores, and hyphens.")

        try:
            start_date = datetime.date.fromisoformat(start_text)
        except ValueError:
            raise ValueError("Start date must be YYYY-MM-DD.")

        try:
            end_date = datetime.date.fromisoformat(end_text)
        except ValueError:
            raise ValueError("End date must be YYYY-MM-DD.")

        if end_date < start_date:
            raise ValueError("End date cannot be before start date.")

        try:
            delay_ms = int(delay_text)
        except ValueError:
            raise ValueError("Delay must be a number.")

        if delay_ms < 0:
            raise ValueError("Delay cannot be negative.")
        if not root_folder:
            raise ValueError("Root folder cannot be empty.")

        device = "kobo" if self.kobo_check.isChecked() else "kindle"
        model = self.kobo_combo.currentText() if device == "kobo" else self.kindle_combo.currentText()
        return comic_name, start_date, end_date, root_folder, delay_ms, device, model

    def test_url(self):
        try:
            comic_name, start_date, _, _, _, _, _ = self.validate_inputs()
        except ValueError as e:
            QMessageBox.critical(self, "Invalid input", str(e))
            return

        url = f"https://www.gocomics.com/{comic_name}/{start_date.year}/{start_date.month:02d}/{start_date.day:02d}"

        try:
            session = requests.Session()
            session.headers.update({"User-Agent": "Mozilla/5.0"})
            r = session.get(url, timeout=20, allow_redirects=True)

            if r.status_code != 200:
                QMessageBox.warning(self, "URL Test", f"Page returned HTTP {r.status_code}")
                return

            patterns = [
                r'<meta\s+property=["\']og:image["\']\s+content=["\']([^"\']+)["\']',
                r'<meta\s+content=["\']([^"\']+)["\']\s+property=["\']og:image["\']',
                r'https://featureassets\.gocomics\.com/assets/[A-Za-z0-9]+(?:\?[^"\'>\s]+)?',
                r'https://assets\.amuniversal\.com/[A-Za-z0-9]+(?:\?[^"\'>\s]+)?',
            ]
            found = None
            for pattern in patterns:
                m = re.search(pattern, r.text, re.IGNORECASE)
                if m:
                    found = m.group(1) if m.lastindex else m.group(0)
                    found = found.replace("&amp;", "&")
                    break

            if found:
                QMessageBox.information(self, "URL Test", f"Image found:\n\n{found}")
            else:
                QMessageBox.warning(self, "URL Test", "Page loaded, but no image URL was found.")

        except Exception as e:
            QMessageBox.critical(self, "URL Test Failed", str(e))

    def start_download(self):
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Already running", "A download is already running.")
            return

        try:
            comic_name, start_date, end_date, root_folder, delay_ms, device, model = self.validate_inputs()
        except ValueError as e:
            QMessageBox.critical(self, "Invalid input", str(e))
            return

        self.start_time = time.time()
        self.done_images = 0
        self.total_images = (end_date - start_date).days + 1
        self.progress_bar.setValue(0)
        self.percent_label.setText("0%")
        self.remaining_label.setText(f"Images remaining: {self.total_images}")
        self.eta_label.setText("ETA: --")

        self.worker = DownloaderWorker(
            comic_name=comic_name,
            start_date=start_date,
            end_date=end_date,
            root_folder=root_folder,
            delay_ms=delay_ms,
            overwrite=self.overwrite_check.isChecked(),
            make_epub=self.epub_check.isChecked(),
            device=device,
            model=model,
        )
        self.worker.progress.connect(self.on_progress)
        self.worker.status.connect(self.on_status)
        self.worker.output.connect(self.on_output)
        self.worker.error.connect(self.on_error)
        self.worker.finished_ok.connect(self.on_finished)
        self.worker.start()

    def pause_download(self):
        if self.worker and self.worker.isRunning():
            self.worker.request_pause()

    def resume_download(self):
        if self.worker and self.worker.isRunning():
            self.worker.request_resume()

    def stop_download(self):
        if self.worker and self.worker.isRunning():
            self.worker.request_stop()

    def on_progress(self, done, total, remaining):
        percent = int((done / max(1, total)) * 100)
        self.progress_bar.setValue(percent)
        self.percent_label.setText(f"{percent}%")
        self.remaining_label.setText(f"Images remaining: {remaining}")

        if self.start_time and done > 0:
            elapsed = time.time() - self.start_time
            eta_seconds = int((elapsed / done) * remaining)
            self.eta_label.setText(f"ETA: {self.format_seconds(eta_seconds)}")

    def on_status(self, text):
        self.status_label.setText(f"Status: {text}")

    def on_output(self, text):
        self.output_label.setText(text)

    def on_error(self, text):
        QMessageBox.critical(self, "Error", text)

    def on_finished(self):
        self.status_label.setText("Status: Finished")

    def format_seconds(self, seconds):
        seconds = max(0, int(seconds))
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        if h:
            return f"{h}h {m}m {s}s"
        if m:
            return f"{m}m {s}s"
        return f"{s}s"


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("GoComics Downloader")

    app_cursor = make_pixel_hand_cursor(scale=2)
    app.setOverrideCursor(app_cursor)  # App-only: affects only this Qt app, not Windows globally.

    window = MainWindow()
    window.showFullScreen()

    try:
        sys.exit(app.exec())
    finally:
        app.restoreOverrideCursor()


if __name__ == "__main__":
    main()
