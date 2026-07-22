#!/usr/bin/env python3
"""
SlideFlow
═════════
Professional fullscreen slideshow viewer — Apple-style black & blue theme.

REQUIREMENTS:
    pip install PyQt5

USAGE:
    python slideflow.py

FEATURES:
  • Browse any folder — images AND videos, no pre-loading
  • Start Index: begin slideshow from any specific file (e.g. file #100 of 500)
  • Option 1 — Skip Count: jump N files between bursts (or random 0–9)
  • Option 2 — Consecutive Display: show N files per burst (or random 1–5)
  • Duration: seconds each image is shown (videos play to end naturally)
  • Fullscreen: pure black, fade transitions, auto-advance, looping
  • HUD (auto-hides 3s): Prev / Pause / Next / Exit
  • Keyboard: Esc=exit  Space=pause  ←/→=navigate

SUPPORTED FORMATS:
    Images: jpg jpeg png bmp gif tiff webp tif
    Videos: mp4 avi mov mkv wmv flv webm m4v
"""

import os
import sys
import re
import random

from PyQt5 import QtWidgets, QtGui, QtCore, QtMultimedia, QtMultimediaWidgets
from PyQt5.QtCore import Qt, QTimer, QSettings
from PyQt5.QtWidgets import QApplication

# ── File extensions ────────────────────────────────────────────────────────
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff", ".webp", ".tif"}
VIDEO_EXT = {".mp4", ".avi", ".mov", ".mkv", ".wmv", ".flv", ".webm", ".m4v"}
ALL_EXT   = IMAGE_EXT | VIDEO_EXT


def natural_key(s):
    return [int(c) if c.isdigit() else c.lower() for c in re.split(r"(\d+)", s)]


# ══════════════════════════════════════════════════════════════════════════════
#  DESIGN TOKENS  — single source of truth for the Apple black/blue palette
# ══════════════════════════════════════════════════════════════════════════════

# Backgrounds
BG          = "#000000"
BG1         = "#0a0a0f"
BG2         = "#0f0f17"
BG3         = "#14141e"
BG4         = "#1a1a26"
BORDER      = "#1e1e2e"
BORDER2     = "#252538"

# Text
TEXT        = "#ffffff"
TEXT2       = "#c0c0d8"
TEXT3       = "#8080a8"
TEXT4       = "#505068"

# Accent — Apple blue
BLUE        = "#0a84ff"
BLUE_DIM    = "rgba(10,132,255,0.15)"
BLUE_BORDER = "rgba(10,132,255,0.35)"
BLUE_HOVER  = "#1a9aff"
BLUE_PRESS  = "#0060cc"

# Success / info
GREEN       = "#30d158"
AMBER       = "#ff9f0a"

# Card radius
R_CARD = "14px"
R_BTN  = "10px"
R_SM   = "8px"
R_XS   = "6px"


def card_style(border_color=BORDER):
    return f"""
        QFrame {{
            background: {BG2};
            border: 1px solid {border_color};
            border-radius: {R_CARD};
        }}
    """


def label_style(color=TEXT2, size=12, weight=400, italic=False):
    return (f"color: {color}; font-size: {size}px; font-weight: {weight}; "
            f"{'font-style: italic;' if italic else ''} "
            "background: transparent; border: none;")


def section_title_style():
    return (f"color: {TEXT3}; font-size: 10px; font-weight: 600; "
            "letter-spacing: 0.8px; text-transform: uppercase; "
            "background: transparent; border: none;")


PRIMARY_BTN = f"""
    QPushButton {{
        background: {BLUE}; color: #ffffff; border: none;
        border-radius: {R_BTN}; font-size: 13px; font-weight: 600;
        padding: 0 22px;
    }}
    QPushButton:hover   {{ background: {BLUE_HOVER}; }}
    QPushButton:pressed {{ background: {BLUE_PRESS}; }}
    QPushButton:disabled {{ background: {BG4}; color: {TEXT4}; }}
"""

GHOST_BTN = f"""
    QPushButton {{
        background: {BG3}; color: {TEXT2}; border: 1px solid {BORDER2};
        border-radius: {R_SM}; font-size: 12px; font-weight: 500;
        padding: 0 16px;
    }}
    QPushButton:hover   {{ background: {BG4}; color: {TEXT}; border-color: {BORDER2}; }}
    QPushButton:pressed {{ background: {BG2}; }}
"""

INPUT_STYLE = f"""
    QLineEdit, QSpinBox {{
        background: {BG3}; color: {TEXT};
        border: 1px solid {BORDER2}; border-radius: {R_SM};
        padding: 6px 12px; font-size: 13px;
        selection-background-color: {BLUE};
    }}
    QLineEdit:focus, QSpinBox:focus {{ border-color: {BLUE}; }}
    QSpinBox::up-button, QSpinBox::down-button {{ width: 0; }}
"""

SCROLL_STYLE = f"""
    QScrollArea {{ background: {BG1}; border: none; }}
    QScrollBar:vertical {{
        background: {BG2}; width: 6px; border-radius: 3px; }}
    QScrollBar::handle:vertical {{
        background: {BORDER2}; border-radius: 3px; min-height: 20px; }}
    QScrollBar::handle:vertical:hover {{ background: {BLUE}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""

TOGGLE_STYLE = f"""
    QCheckBox {{
        color: {TEXT2}; font-size: 12px; font-weight: 500;
        spacing: 10px; background: transparent;
    }}
    QCheckBox::indicator {{
        width: 40px; height: 24px; border-radius: 12px;
        background: {BG4}; border: 1px solid {BORDER2};
    }}
    QCheckBox::indicator:checked {{
        background: {BLUE}; border-color: {BLUE};
    }}
    QCheckBox:checked {{ color: {TEXT}; }}
"""

NUM_BTN_STYLE = f"""
    QPushButton {{
        background: transparent; border: none;
        color: {TEXT3}; font-size: 18px; font-weight: 300;
        min-width: 34px; min-height: 36px;
    }}
    QPushButton:hover {{ background: {BG4}; color: {TEXT}; border-radius: {R_XS}; }}
    QPushButton:pressed {{ background: {BORDER2}; }}
"""

NUM_SPIN_STYLE = f"""
    QSpinBox {{
        background: transparent;
        border-left: 1px solid {BORDER};
        border-right: 1px solid {BORDER};
        border-top: none; border-bottom: none;
        color: {TEXT}; font-size: 14px; font-weight: 600;
        font-family: 'SF Mono', 'Courier New', monospace;
    }}
    QSpinBox::up-button, QSpinBox::down-button {{ width: 0; }}
"""


# ══════════════════════════════════════════════════════════════════════════════
#  NumericInput — +/− stepper
# ══════════════════════════════════════════════════════════════════════════════

class NumericInput(QtWidgets.QWidget):
    valueChanged = QtCore.pyqtSignal(int)

    def __init__(self, value=1, min_val=0, max_val=9999, parent=None):
        super().__init__(parent)
        self._min = min_val
        self._max = max_val

        outer = QtWidgets.QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        frame = QtWidgets.QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background: {BG3};
                border: 1px solid {BORDER2};
                border-radius: {R_SM};
            }}
        """)
        lay = QtWidgets.QHBoxLayout(frame)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self._minus = QtWidgets.QPushButton("−")
        self._minus.setFixedSize(34, 36)
        self._minus.setStyleSheet(NUM_BTN_STYLE)
        self._minus.clicked.connect(lambda: self.setValue(self._spin.value() - 1))

        self._spin = QtWidgets.QSpinBox()
        self._spin.setRange(min_val, max_val)
        self._spin.setValue(value)
        self._spin.setButtonSymbols(QtWidgets.QAbstractSpinBox.NoButtons)
        self._spin.setFixedSize(62, 36)
        self._spin.setAlignment(Qt.AlignCenter)
        self._spin.setStyleSheet(NUM_SPIN_STYLE)
        self._spin.valueChanged.connect(self.valueChanged.emit)

        self._plus = QtWidgets.QPushButton("+")
        self._plus.setFixedSize(34, 36)
        self._plus.setStyleSheet(NUM_BTN_STYLE)
        self._plus.clicked.connect(lambda: self.setValue(self._spin.value() + 1))

        lay.addWidget(self._minus)
        lay.addWidget(self._spin)
        lay.addWidget(self._plus)
        outer.addWidget(frame)

    def setValue(self, v):
        self._spin.setValue(max(self._min, min(self._max, v)))

    def value(self):
        return self._spin.value()

    def setEnabled(self, state):
        super().setEnabled(state)
        for w in (self._minus, self._spin, self._plus):
            w.setEnabled(state)


# ══════════════════════════════════════════════════════════════════════════════
#  FullscreenViewer
# ══════════════════════════════════════════════════════════════════════════════

class FullscreenViewer(QtWidgets.QWidget):
    closed = QtCore.pyqtSignal()

    def __init__(self, files, sequence, duration_ms, parent=None):
        super().__init__(parent, Qt.Window | Qt.FramelessWindowHint)
        self._files    = files
        self._sequence = sequence
        self._seq_idx  = 0
        self._duration = duration_ms
        self._paused   = False

        self._timer      = QTimer(self); self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._advance)
        self._hud_timer  = QTimer(self); self._hud_timer.setSingleShot(True)
        self._hud_timer.timeout.connect(self._hide_hud)
        self._prog_timer = QTimer(self); self._prog_timer.setInterval(50)
        self._prog_timer.timeout.connect(self._tick_progress)
        self._prog_start = 0

        self.setWindowTitle("SlideFlow")
        self.setStyleSheet(f"background: {BG};")
        self.setMouseTracking(True)
        self.setCursor(Qt.BlankCursor)

        # Image
        self._img = QtWidgets.QLabel(self)
        self._img.setAlignment(Qt.AlignCenter)
        self._img.setStyleSheet(f"background: {BG}; border: none;")
        self._img.setMouseTracking(True)

        # Video
        self._player  = QtMultimedia.QMediaPlayer(self,
                            QtMultimedia.QMediaPlayer.VideoSurface)
        self._video_w = QtMultimediaWidgets.QVideoWidget(self)
        self._video_w.setStyleSheet(f"background: {BG};")
        self._video_w.setMouseTracking(True)
        self._video_w.hide()
        self._player.setVideoOutput(self._video_w)
        self._player.mediaStatusChanged.connect(self._on_status)
        self._player.error.connect(lambda e: self._advance() if e else None)

        # Fade overlay
        self._fade_w   = QtWidgets.QWidget(self)
        self._fade_w.setStyleSheet(f"background: {BG};")
        self._fade_fx  = QtWidgets.QGraphicsOpacityEffect(self._fade_w)
        self._fade_w.setGraphicsEffect(self._fade_fx)
        self._fade_fx.setOpacity(0.0)
        self._fade_anim = QtCore.QPropertyAnimation(self._fade_fx, b"opacity")
        self._fade_anim.setDuration(380)

        # Progress bar
        self._pbar = QtWidgets.QProgressBar(self)
        self._pbar.setRange(0, 1000)
        self._pbar.setValue(0)
        self._pbar.setTextVisible(False)
        self._pbar.setFixedHeight(2)
        self._pbar.setStyleSheet(f"""
            QProgressBar {{ background: rgba(255,255,255,0.05); border: none; }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {BLUE}, stop:1 #5ac8fa);
            }}
        """)

        # ESC hint
        self._esc = QtWidgets.QLabel("ESC  to exit", self)
        self._esc.setStyleSheet(
            "color: rgba(255,255,255,0.15); font-size: 11px; "
            "font-family: 'SF Mono','Courier New',monospace; "
            "background: transparent; border: none;")

        # HUD
        self._hud = QtWidgets.QWidget(self)
        self._hud.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 transparent, stop:0.25 rgba(0,0,0,160),
                    stop:1 rgba(0,0,0,230));
            }
        """)
        self._hud.setMouseTracking(True)
        hl = QtWidgets.QHBoxLayout(self._hud)
        hl.setContentsMargins(32, 14, 32, 22)
        hl.setSpacing(14)

        info = QtWidgets.QVBoxLayout(); info.setSpacing(2)
        self._hud_name    = QtWidgets.QLabel()
        self._hud_name.setStyleSheet(
            "color: rgba(255,255,255,0.72); font-size: 13px; "
            "background: transparent; border: none;")
        self._hud_counter = QtWidgets.QLabel()
        self._hud_counter.setStyleSheet(
            "color: rgba(255,255,255,0.30); font-size: 11px; "
            "font-family: 'SF Mono','Courier New',monospace; "
            "background: transparent; border: none;")
        info.addWidget(self._hud_name)
        info.addWidget(self._hud_counter)
        hl.addLayout(info)
        hl.addStretch(1)

        btns = QtWidgets.QHBoxLayout(); btns.setSpacing(8)
        for text, slot, danger in [
            ("← Prev",     self._prev,           False),
            ("⏸  Pause",   self._toggle_pause,   False),
            ("Next →",     self._advance_manual,  False),
            ("✕  Exit",    self._exit,            True),
        ]:
            b = QtWidgets.QPushButton(text)
            b.setFixedHeight(32); b.setCursor(Qt.PointingHandCursor)
            tc = "rgba(255,80,80,0.9)" if danger else "rgba(255,255,255,0.70)"
            bg = "rgba(255,80,80,0.08)" if danger else "rgba(255,255,255,0.06)"
            bc = "rgba(255,80,80,0.20)" if danger else "rgba(255,255,255,0.10)"
            bh = "rgba(255,80,80,0.20)" if danger else "rgba(255,255,255,0.13)"
            b.setStyleSheet(f"""
                QPushButton {{
                    background: {bg}; color: {tc};
                    border: 1px solid {bc}; border-radius: 8px;
                    font-size: 12px; font-weight: 600; padding: 0 18px;
                }}
                QPushButton:hover {{ background: {bh}; color: {'#ff5555' if danger else '#ffffff'}; }}
            """)
            if "Pause" in text:
                self._pause_btn = b
            b.clicked.connect(slot)
            btns.addWidget(b)
        hl.addLayout(btns)
        self._hud.hide()

        QTimer.singleShot(0, self._init_show)

    def _init_show(self):
        screen = QApplication.primaryScreen()
        if screen:
            self.setGeometry(screen.geometry())
        self.showFullScreen()
        self._load_current()

    def _layout(self):
        w, h = self.width(), self.height()
        self._img.setGeometry(0, 0, w, h)
        self._video_w.setGeometry(0, 0, w, h)
        self._fade_w.setGeometry(0, 0, w, h)
        self._pbar.setGeometry(0, 0, w, 2)
        self._hud.setGeometry(0, h - 88, w, 88)
        self._esc.adjustSize()
        self._esc.move(w - self._esc.width() - 22, 18)

    def showEvent(self, e):
        super().showEvent(e); self._layout()

    def resizeEvent(self, e):
        super().resizeEvent(e); self._layout()

    # ── core ──────────────────────────────────────────────────────────────

    def _load_current(self):
        if not self._sequence: self._exit(); return
        idx  = self._sequence[self._seq_idx % len(self._sequence)]
        path = self._files[idx]
        ext  = os.path.splitext(path)[1].lower()

        self._hud_name.setText(os.path.basename(path))
        self._hud_counter.setText(
            f"File {idx + 1} of {len(self._files)}  ·  "
            f"Step {(self._seq_idx % len(self._sequence)) + 1} / {len(self._sequence)}")

        self._fade_anim.stop()
        try: self._fade_anim.finished.disconnect()
        except TypeError: pass
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.finished.connect(lambda: self._show_media(path, ext))
        self._fade_anim.start()

    def _show_media(self, path, ext):
        try: self._fade_anim.finished.disconnect()
        except TypeError: pass
        self._timer.stop(); self._prog_timer.stop(); self._player.stop()

        if ext in IMAGE_EXT:
            self._video_w.hide(); self._img.show()
            pix = QtGui.QPixmap(path)
            if pix.isNull(): self._advance(); return
            self._img.setPixmap(
                pix.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self._pbar.setValue(0)
            self._prog_start = QtCore.QTime.currentTime().msecsSinceStartOfDay()
            if not self._paused:
                self._timer.start(self._duration)
                self._prog_timer.start()
        elif ext in VIDEO_EXT:
            self._img.hide(); self._video_w.show()
            self._pbar.setValue(0)
            self._player.setMedia(QtMultimedia.QMediaContent(
                QtCore.QUrl.fromLocalFile(os.path.abspath(path))))
            if not self._paused: self._player.play()
        else:
            self._advance(); return

        self._fade_anim.stop()
        self._fade_anim.setStartValue(1.0)
        self._fade_anim.setEndValue(0.0)
        self._fade_anim.start()

    def _on_status(self, s):
        if s == QtMultimedia.QMediaPlayer.EndOfMedia and not self._paused:
            self._advance()

    def _tick_progress(self):
        if self._paused: return
        elapsed = QtCore.QTime.currentTime().msecsSinceStartOfDay() - self._prog_start
        self._pbar.setValue(min(1000, int(elapsed / max(self._duration,1) * 1000)))

    # ── navigation ────────────────────────────────────────────────────────

    def _advance(self):
        self._timer.stop(); self._prog_timer.stop()
        self._seq_idx = (self._seq_idx + 1) % len(self._sequence)
        self._load_current()

    def _advance_manual(self):
        self._timer.stop(); self._prog_timer.stop(); self._player.stop()
        self._advance()

    def _prev(self):
        self._timer.stop(); self._prog_timer.stop(); self._player.stop()
        self._seq_idx = (self._seq_idx - 1) % len(self._sequence)
        self._load_current()

    def _toggle_pause(self):
        self._paused = not self._paused
        self._pause_btn.setText("▶  Resume" if self._paused else "⏸  Pause")
        if self._paused:
            self._timer.stop(); self._prog_timer.stop(); self._player.pause()
        else:
            self._player.play()
            idx = self._sequence[self._seq_idx % len(self._sequence)]
            if os.path.splitext(self._files[idx])[1].lower() in IMAGE_EXT:
                self._prog_start = QtCore.QTime.currentTime().msecsSinceStartOfDay()
                self._timer.start(self._duration); self._prog_timer.start()

    def _exit(self):
        self._timer.stop(); self._prog_timer.stop(); self._hud_timer.stop()
        self._player.stop()
        self._player.setMedia(QtMultimedia.QMediaContent())
        self.closed.emit(); self.close()

    # ── HUD ───────────────────────────────────────────────────────────────

    def _show_hud(self):
        self._hud.show(); self.setCursor(Qt.ArrowCursor)
        self._hud_timer.stop(); self._hud_timer.start(3000)

    def _hide_hud(self):
        self._hud.hide(); self.setCursor(Qt.BlankCursor)

    # ── events ────────────────────────────────────────────────────────────

    def mouseMoveEvent(self, e): self._show_hud(); super().mouseMoveEvent(e)

    def keyPressEvent(self, e):
        k = e.key()
        if   k == Qt.Key_Escape:     self._exit()
        elif k == Qt.Key_Space:      self._toggle_pause()
        elif k == Qt.Key_Right:      self._advance_manual()
        elif k == Qt.Key_Left:       self._prev()
        else: self._show_hud(); super().keyPressEvent(e)


# ══════════════════════════════════════════════════════════════════════════════
#  OptionCard — reusable section card
# ══════════════════════════════════════════════════════════════════════════════

class OptionCard(QtWidgets.QFrame):
    def __init__(self, icon, title, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            QFrame {{
                background: {BG2};
                border: 1px solid {BORDER};
                border-radius: {R_CARD};
            }}
        """)
        self._vbox = QtWidgets.QVBoxLayout(self)
        self._vbox.setContentsMargins(0, 0, 0, 0)
        self._vbox.setSpacing(0)

        # Header bar
        head = QtWidgets.QWidget()
        head.setFixedHeight(46)
        head.setStyleSheet(f"""
            QWidget {{
                background: {BG3};
                border-top-left-radius: {R_CARD};
                border-top-right-radius: {R_CARD};
                border-bottom: 1px solid {BORDER};
            }}
        """)
        hl = QtWidgets.QHBoxLayout(head)
        hl.setContentsMargins(20, 0, 20, 0)
        hl.setSpacing(10)

        icon_lbl = QtWidgets.QLabel(icon)
        icon_lbl.setStyleSheet("font-size: 16px; background: transparent; border: none;")
        title_lbl = QtWidgets.QLabel(title.upper())
        title_lbl.setStyleSheet(section_title_style())

        hl.addWidget(icon_lbl)
        hl.addWidget(title_lbl)
        hl.addStretch()
        self._vbox.addWidget(head)

        self._body = QtWidgets.QWidget()
        self._body.setStyleSheet("background: transparent; border: none;")
        self._body_lay = QtWidgets.QVBoxLayout(self._body)
        self._body_lay.setContentsMargins(22, 18, 22, 20)
        self._body_lay.setSpacing(12)
        self._vbox.addWidget(self._body)

    def body(self):
        return self._body_lay


# ══════════════════════════════════════════════════════════════════════════════
#  MainWindow
# ══════════════════════════════════════════════════════════════════════════════

class MainWindow(QtWidgets.QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("SlideFlow")
        self.setMinimumSize(640, 780)
        self._folder  = ""
        self._files   = []
        self._viewer  = None
        self._settings = QSettings("SlideFlow", "v1")
        self._build_ui()
        self._apply_theme()

        last = self._settings.value("last_folder", "")
        if last and os.path.isdir(last):
            self._load_folder(last)

        geo = self._settings.value("geometry")
        if geo: self.restoreGeometry(geo)
        else:   self.resize(680, 860)

    # ── UI ─────────────────────────────────────────────────────────────────

    def _build_ui(self):
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        root = QtWidgets.QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Scroll area
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(SCROLL_STYLE)

        page = QtWidgets.QWidget()
        page.setStyleSheet(f"background: {BG1};")
        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(32, 36, 32, 40)
        lay.setSpacing(14)

        # ── Logo + title ───────────────────────────────────────────────────
        hdr = QtWidgets.QHBoxLayout()
        hdr.setSpacing(16)

        logo_bg = QtWidgets.QLabel()
        logo_bg.setFixedSize(52, 52)
        logo_bg.setAlignment(Qt.AlignCenter)
        logo_bg.setText("▶")
        logo_bg.setStyleSheet(f"""
            QLabel {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
                    stop:0 {BLUE}, stop:1 #5ac8fa);
                border-radius: 14px;
                font-size: 22px;
                color: #ffffff;
            }}
        """)

        title_col = QtWidgets.QVBoxLayout(); title_col.setSpacing(4)
        t1 = QtWidgets.QLabel("SlideFlow")
        t1.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {TEXT}; "
                         "background: transparent; border: none; letter-spacing: -0.5px;")
        t2 = QtWidgets.QLabel("Fullscreen slideshow for photos & videos")
        t2.setStyleSheet(f"font-size: 12px; color: {TEXT4}; "
                         "background: transparent; border: none; font-style: italic;")
        title_col.addWidget(t1); title_col.addWidget(t2)
        hdr.addWidget(logo_bg); hdr.addLayout(title_col); hdr.addStretch()
        lay.addLayout(hdr)
        lay.addSpacing(6)

        # ── CARD 1 — Folder ────────────────────────────────────────────────
        folder_card = OptionCard("📁", "Source Folder")
        folder_card.body().setSpacing(10)

        row1 = QtWidgets.QHBoxLayout(); row1.setSpacing(10)
        self._folder_lbl = QtWidgets.QLabel("Click Browse to choose a folder with images or videos")
        self._folder_lbl.setFixedHeight(42)
        self._folder_lbl.setCursor(Qt.PointingHandCursor)
        self._folder_lbl.setStyleSheet(f"""
            QLabel {{
                background: {BG3}; border: 1px solid {BORDER2};
                border-radius: {R_SM}; padding: 0 14px;
                color: {TEXT4}; font-size: 12px;
                font-family: 'SF Mono','Courier New',monospace;
            }}
            QLabel:hover {{ border-color: {BLUE}; color: {TEXT2}; }}
        """)
        self._folder_lbl.mousePressEvent = lambda e: self._browse_folder()

        browse_btn = QtWidgets.QPushButton("Browse")
        browse_btn.setFixedSize(96, 42)
        browse_btn.setStyleSheet(PRIMARY_BTN)
        browse_btn.clicked.connect(self._browse_folder)
        row1.addWidget(self._folder_lbl, 1); row1.addWidget(browse_btn)
        folder_card.body().addLayout(row1)

        self._folder_info = QtWidgets.QLabel("")
        self._folder_info.setStyleSheet(label_style(TEXT4, 11))
        folder_card.body().addWidget(self._folder_info)
        lay.addWidget(folder_card)

        # ── CARD 2 — Start Index ───────────────────────────────────────────
        idx_card = OptionCard("🎯", "Start Index  —  Begin From a Specific File")
        idx_card.body().setSpacing(10)

        idx_desc = QtWidgets.QLabel(
            "Choose which file the slideshow starts from. Useful when you have hundreds of files "
            "and want to begin partway through. The slideshow loops — it will eventually show "
            "all files regardless of start point.")
        idx_desc.setWordWrap(True)
        idx_desc.setStyleSheet(label_style(TEXT3, 12))
        idx_card.body().addWidget(idx_desc)

        idx_ctrl = QtWidgets.QHBoxLayout(); idx_ctrl.setSpacing(14)
        self._start_idx_num = NumericInput(value=1, min_val=1, max_val=9999)
        self._start_idx_num.valueChanged.connect(self._on_start_idx_changed)
        idx_ctrl.addWidget(self._start_idx_num)

        self._start_idx_info = QtWidgets.QLabel("— load a folder first —")
        self._start_idx_info.setStyleSheet(label_style(TEXT4, 11, italic=True))
        idx_ctrl.addWidget(self._start_idx_info)
        idx_ctrl.addStretch()
        idx_card.body().addLayout(idx_ctrl)

        # File list preview strip
        self._idx_preview = QtWidgets.QLabel("")
        self._idx_preview.setWordWrap(True)
        self._idx_preview.setStyleSheet(f"""
            QLabel {{
                background: {BG3}; border: 1px solid {BORDER};
                border-radius: {R_SM}; padding: 10px 14px;
                color: {TEXT3}; font-size: 11px;
                font-family: 'SF Mono','Courier New',monospace;
                line-height: 160%;
            }}
        """)
        self._idx_preview.hide()
        idx_card.body().addWidget(self._idx_preview)
        lay.addWidget(idx_card)

        # ── CARD 3 — Skip Count ────────────────────────────────────────────
        skip_card = OptionCard("⏭", "Skip Count  —  Option 1")
        skip_card.body().setSpacing(10)

        skip_desc = QtWidgets.QLabel(
            "After showing each consecutive burst, the slideshow jumps over this many files "
            "before starting the next burst.  Set to 0 to show all files without any gaps.")
        skip_desc.setWordWrap(True)
        skip_desc.setStyleSheet(label_style(TEXT3, 12))
        skip_card.body().addWidget(skip_desc)

        skip_ctrl = QtWidgets.QHBoxLayout(); skip_ctrl.setSpacing(16)
        self._skip_num = NumericInput(value=0, min_val=0, max_val=999)
        self._skip_num.valueChanged.connect(lambda _: self._update_examples())
        skip_ctrl.addWidget(self._skip_num)

        self._skip_or_lbl = QtWidgets.QLabel("or")
        self._skip_or_lbl.setStyleSheet(label_style(TEXT4, 11))
        skip_ctrl.addWidget(self._skip_or_lbl)

        self._skip_rnd = QtWidgets.QCheckBox(
            "Random skip count  (1 – 10 000, new random value every burst)")
        self._skip_rnd.setStyleSheet(TOGGLE_STYLE)
        self._skip_rnd.stateChanged.connect(self._on_skip_rnd)
        skip_ctrl.addWidget(self._skip_rnd)
        skip_ctrl.addStretch()
        skip_card.body().addLayout(skip_ctrl)

        self._skip_ex = QtWidgets.QLabel("")
        self._skip_ex.setStyleSheet(label_style(TEXT4, 11, italic=True))
        skip_card.body().addWidget(self._skip_ex)
        lay.addWidget(skip_card)

        # ── CARD 4 — Consecutive Display ──────────────────────────────────
        show_card = OptionCard("🎞", "Consecutive Display  —  Option 2")
        show_card.body().setSpacing(10)

        show_desc = QtWidgets.QLabel(
            "Each burst shows this many consecutive files before applying the next skip. "
            "Example — Skip 10, Show 5:  shows files 1–5  →  skips 6–15  →  shows 16–20  →  skips 21–30 …")
        show_desc.setWordWrap(True)
        show_desc.setStyleSheet(label_style(TEXT3, 12))
        show_card.body().addWidget(show_desc)

        show_ctrl = QtWidgets.QHBoxLayout(); show_ctrl.setSpacing(16)
        self._show_num = NumericInput(value=1, min_val=1, max_val=999)
        self._show_num.valueChanged.connect(lambda _: self._update_examples())
        show_ctrl.addWidget(self._show_num)

        self._show_or_lbl = QtWidgets.QLabel("or")
        self._show_or_lbl.setStyleSheet(label_style(TEXT4, 11))
        show_ctrl.addWidget(self._show_or_lbl)

        self._show_rnd = QtWidgets.QCheckBox(
            "Random display count  (1 – 15, new random value every burst)")
        self._show_rnd.setStyleSheet(TOGGLE_STYLE)
        self._show_rnd.stateChanged.connect(self._on_show_rnd)
        show_ctrl.addWidget(self._show_rnd)
        show_ctrl.addStretch()
        show_card.body().addLayout(show_ctrl)

        self._show_ex = QtWidgets.QLabel("")
        self._show_ex.setStyleSheet(label_style(TEXT4, 11, italic=True))
        show_card.body().addWidget(self._show_ex)
        lay.addWidget(show_card)

        # ── CARD 5 — Duration ──────────────────────────────────────────────
        dur_card = OptionCard("⏱", "Image Display Duration")
        dur_card.body().setSpacing(10)

        dur_desc = QtWidgets.QLabel(
            "How long each image stays on screen before the slideshow automatically advances. "
            "Videos always play to their natural end — this setting does not affect them.")
        dur_desc.setWordWrap(True)
        dur_desc.setStyleSheet(label_style(TEXT3, 12))
        dur_card.body().addWidget(dur_desc)

        dur_ctrl = QtWidgets.QHBoxLayout(); dur_ctrl.setSpacing(12)
        self._dur_num = NumericInput(value=4, min_val=1, max_val=120)
        dur_ctrl.addWidget(self._dur_num)
        sec_lbl = QtWidgets.QLabel("seconds per image")
        sec_lbl.setStyleSheet(label_style(TEXT3, 12))
        dur_ctrl.addWidget(sec_lbl)
        dur_ctrl.addStretch()
        dur_card.body().addLayout(dur_ctrl)
        lay.addWidget(dur_card)

        lay.addStretch(1)
        scroll.setWidget(page)
        root.addWidget(scroll, 1)

        # ── Bottom bar ─────────────────────────────────────────────────────
        bot = QtWidgets.QWidget()
        bot.setFixedHeight(84)
        bot.setStyleSheet(f"""
            QWidget {{
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 {BG2}, stop:1 {BG3});
                border-top: 1px solid {BORDER};
            }}
        """)
        bl = QtWidgets.QHBoxLayout(bot)
        bl.setContentsMargins(32, 16, 32, 16)
        bl.setSpacing(22)

        self._start_btn = QtWidgets.QPushButton("▶   Start Fullscreen Slideshow")
        self._start_btn.setFixedHeight(48)
        self._start_btn.setEnabled(False)
        self._start_btn.clicked.connect(self._start)
        self._start_btn.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {BLUE}, stop:1 #5ac8fa);
                color: #ffffff; border: none; border-radius: 12px;
                font-size: 16px; font-weight: 700; letter-spacing: -0.3px;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {BLUE_HOVER}, stop:1 #6ad8ff);
            }}
            QPushButton:pressed {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {BLUE_PRESS}, stop:1 #40a8e0);
            }}
            QPushButton:disabled {{
                background: {BG4}; color: {TEXT4};
            }}
        """)

        hint_col = QtWidgets.QVBoxLayout(); hint_col.setSpacing(3)
        h1 = QtWidgets.QLabel("Press  Esc  to exit fullscreen at any time")
        h1.setStyleSheet(label_style(TEXT4, 11))
        h2 = QtWidgets.QLabel("Space = pause  ·  ← → = navigate")
        h2.setStyleSheet(label_style(TEXT4, 11))
        hint_col.addWidget(h1); hint_col.addWidget(h2)

        bl.addWidget(self._start_btn, 1)
        bl.addLayout(hint_col)
        root.addWidget(bot)

        self._update_examples()

    # ── Folder ────────────────────────────────────────────────────────────

    def _browse_folder(self):
        start = self._folder or os.path.expanduser("~")
        folder = QtWidgets.QFileDialog.getExistingDirectory(
            self, "Select Folder with Images / Videos", start)
        if folder:
            self._load_folder(folder)

    def _load_folder(self, folder):
        self._folder = folder
        try:
            entries = os.listdir(folder)
        except PermissionError:
            QtWidgets.QMessageBox.warning(self, "Access Denied",
                                          f"Cannot read folder:\n{folder}")
            return

        files = [os.path.join(folder, f) for f in entries
                 if os.path.splitext(f)[1].lower() in ALL_EXT
                 and os.path.isfile(os.path.join(folder, f))]
        files.sort(key=lambda p: natural_key(os.path.basename(p)))
        self._files = files

        n_img = sum(1 for f in files if os.path.splitext(f)[1].lower() in IMAGE_EXT)
        n_vid = sum(1 for f in files if os.path.splitext(f)[1].lower() in VIDEO_EXT)
        total = len(files)

        # Folder label
        display_name = os.path.basename(folder) or folder
        self._folder_lbl.setText(f"  {display_name}")
        self._folder_lbl.setStyleSheet(f"""
            QLabel {{
                background: {BG3}; border: 1px solid {BLUE};
                border-radius: {R_SM}; padding: 0 14px;
                color: {TEXT}; font-size: 12px;
                font-family: 'SF Mono','Courier New',monospace;
            }}
            QLabel:hover {{ border-color: {BLUE_HOVER}; }}
        """)

        parts = []
        if n_img: parts.append(f"🖼  {n_img} image{'s' if n_img != 1 else ''}")
        if n_vid: parts.append(f"🎬  {n_vid} video{'s' if n_vid != 1 else ''}")
        summary = "   ·   ".join(parts) if parts else "⚠  No supported files found"
        self._folder_info.setText(summary)
        color = TEXT3 if files else "#ff453a"
        self._folder_info.setStyleSheet(label_style(color, 11))

        # Update start-index control
        if total > 0:
            self._start_idx_num.setValue(1)
            self._start_idx_num._spin.setMaximum(total)
            self._start_idx_info.setText(
                f"Files are sorted alphabetically  ·  "
                f"Enter a number from 1 to {total}")
            self._start_idx_info.setStyleSheet(label_style(TEXT3, 11))
            self._update_idx_preview()
            self._idx_preview.show()
        else:
            self._start_idx_num._spin.setMaximum(9999)
            self._start_idx_info.setText("— no supported files found —")
            self._idx_preview.hide()

        self._start_btn.setEnabled(bool(files))
        self._update_examples()
        self._settings.setValue("last_folder", folder)

    # ── Start-index preview ───────────────────────────────────────────────

    def _on_start_idx_changed(self, _):
        if self._files:
            self._update_idx_preview()

    def _update_idx_preview(self):
        if not self._files:
            return
        total = len(self._files)
        idx   = max(0, min(self._start_idx_num.value() - 1, total - 1))

        lines = []
        # Show the target file and 2 neighbours on each side
        for offset in range(-2, 4):
            i = idx + offset
            if 0 <= i < total:
                name   = os.path.basename(self._files[i])
                ext    = os.path.splitext(name)[1].lower()
                icon   = "🎬" if ext in VIDEO_EXT else "🖼"
                marker = "  ◀  ← starts here" if offset == 0 else ""
                bold_s = "<b>" if offset == 0 else ""
                bold_e = "</b>" if offset == 0 else ""
                col    = TEXT if offset == 0 else TEXT4
                lines.append(
                    f"<span style='color:{col}'>"
                    f"  [{i+1:>4}]  {icon}  {bold_s}{name}{bold_e}{marker}"
                    f"</span>")

        self._idx_preview.setTextFormat(Qt.RichText)
        self._idx_preview.setText("<br>".join(lines))
        self._start_idx_info.setText(
            f"File {idx + 1} of {total} selected as start point")

    # ── Reactive callbacks ────────────────────────────────────────────────

    def _on_skip_rnd(self, state):
        if state == Qt.Checked:
            self._skip_num.hide()
            self._skip_or_lbl.hide()
        else:
            self._skip_num.show()
            self._skip_or_lbl.show()
        self._update_examples()

    def _on_show_rnd(self, state):
        if state == Qt.Checked:
            self._show_num.hide()
            self._show_or_lbl.hide()
        else:
            self._show_num.show()
            self._show_or_lbl.show()
        self._update_examples()

    def _update_examples(self):
        sr = self._skip_rnd.isChecked()
        dr = self._show_rnd.isChecked()
        s  = self._skip_num.value()
        d  = self._show_num.value()
        st = "random (1–10 000)" if sr else str(s)
        dt = "random (1–15)" if dr else str(d)

        self._skip_ex.setText(
            f"→  After each burst, skip {st} file(s) before the next burst")
        self._show_ex.setText(
            f"→  Each burst shows {dt} file(s), then skips {st} file(s), then repeats")

    # ── Build sequence & start ────────────────────────────────────────────

    def _build_sequence(self, start_idx):
        if not self._files: return []
        sr = self._skip_rnd.isChecked()
        dr = self._show_rnd.isChecked()
        sf = self._skip_num.value()
        df = self._show_num.value()
        n  = len(self._files)

        seq   = []
        i     = start_idx  # absolute file index (wraps via % n)
        limit = max(n * 2, 300)
        while len(seq) < limit:
            show_n = random.randint(1, 15) if dr else df
            skip_n = random.randint(1, 10000) if sr else sf
            for _ in range(show_n):
                seq.append(i % n)
                i += 1
            i += skip_n
        return seq

    def _start(self):
        if not self._files: return
        start_idx = max(0, min(self._start_idx_num.value() - 1, len(self._files) - 1))
        seq       = self._build_sequence(start_idx)
        dur_ms    = self._dur_num.value() * 1000
        self._viewer = FullscreenViewer(self._files, seq, dur_ms)
        self._viewer.closed.connect(self._on_viewer_closed)
        self._viewer.showFullScreen()

    def _on_viewer_closed(self):
        self._viewer = None

    # ── Theme ─────────────────────────────────────────────────────────────

    def _apply_theme(self):
        pal = QtGui.QPalette()
        c   = QtGui.QColor
        pal.setColor(QtGui.QPalette.Window,           c(0, 0, 0))
        pal.setColor(QtGui.QPalette.WindowText,       c(255, 255, 255))
        pal.setColor(QtGui.QPalette.Base,             c(15, 15, 23))
        pal.setColor(QtGui.QPalette.Text,             c(255, 255, 255))
        pal.setColor(QtGui.QPalette.Button,           c(26, 26, 38))
        pal.setColor(QtGui.QPalette.ButtonText,       c(255, 255, 255))
        pal.setColor(QtGui.QPalette.Highlight,        c(10, 132, 255))
        pal.setColor(QtGui.QPalette.HighlightedText,  c(255, 255, 255))
        pal.setColor(QtGui.QPalette.Disabled, QtGui.QPalette.Text,       c(80, 80, 104))
        pal.setColor(QtGui.QPalette.Disabled, QtGui.QPalette.WindowText, c(80, 80, 104))
        QApplication.setPalette(pal)
        QApplication.instance().setStyleSheet(f"""
            QMainWindow, QWidget {{
                font-family: 'Segoe UI', '-apple-system', 'SF Pro Text', sans-serif;
                color: {TEXT};
            }}
            QToolTip {{
                background: {BG3}; border: 1px solid {BORDER2};
                color: {TEXT}; padding: 6px 10px;
                border-radius: {R_XS}; font-size: 11px;
            }}
        """)

    # ── Window state ──────────────────────────────────────────────────────

    def closeEvent(self, e):
        self._settings.setValue("geometry", self.saveGeometry())
        if self._viewer:
            try: self._viewer._exit()
            except Exception: pass
        super().closeEvent(e)


# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("SlideFlow")
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())