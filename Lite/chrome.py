"""The window chrome: our own title bar, drawn as window content.

The window has no native title bar (see main.py's WINDOW_FLAGS), so this bar
carries the three window dots, the mark, the title, a quiet message line and
the Settings icon. Drag the bar to move the window; double-click it to fill
the screen or go back. Edges still resize natively.
"""

import ctypes
import ctypes.util
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from tabs.common import IconButton
from theme import T

APP_TITLE = "Barnacle ConsoleLite"
ICON_PATH = Path(__file__).resolve().parent / "assets" / "barnacle_icon.png"
DOCK_ICON_PATH = Path(__file__).resolve().parent / "assets" / "dock_icon.png"


def round_corners(widget, radius=12.0):
    """Mac only: native rounded window corners (a window with no title bar
    paints square). Rounds the window's content layer, makes the window
    see-through outside it, and lets the shadow follow the shape. Talks to
    AppKit through ctypes, so no extra package is needed. Returns True when
    it worked; any failure leaves square corners and nothing else."""
    if sys.platform != "darwin":
        return False
    try:
        objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))
        ctypes.cdll.LoadLibrary(ctypes.util.find_library("AppKit"))
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.objc_getClass.argtypes = [ctypes.c_char_p]
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]
        send = objc.objc_msgSend

        def msg(obj, sel, *args, argtypes=(), restype=ctypes.c_void_p):
            send.restype = restype
            send.argtypes = [ctypes.c_void_p, ctypes.c_void_p] + list(argtypes)
            return send(obj, objc.sel_registerName(sel), *args)

        view = ctypes.c_void_p(int(widget.winId()))
        win = msg(view, b"window")
        if not win:
            return False
        cv = msg(win, b"contentView")
        msg(cv, b"setWantsLayer:", True, argtypes=[ctypes.c_bool], restype=None)
        layer = msg(cv, b"layer")
        if not layer:
            return False
        msg(layer, b"setCornerRadius:", float(radius), argtypes=[ctypes.c_double], restype=None)
        msg(layer, b"setMasksToBounds:", True, argtypes=[ctypes.c_bool], restype=None)
        msg(win, b"setOpaque:", False, argtypes=[ctypes.c_bool], restype=None)
        clear = msg(objc.objc_getClass(b"NSColor"), b"clearColor")
        msg(win, b"setBackgroundColor:", clear, argtypes=[ctypes.c_void_p], restype=None)
        msg(win, b"setHasShadow:", True, argtypes=[ctypes.c_bool], restype=None)
        msg(win, b"invalidateShadow", restype=None)
        return True
    except Exception:   # noqa: BLE001 - corners are cosmetic
        return False


class TrafficLight(QPushButton):
    """A Mac-style window dot: one quiet grey; the glyphs appear on hover,
    on all three at once, the way the real ones do."""

    IDLE = "#3C3D3E"
    GLYPH = "#9A9DA0"
    DIAM = 14
    GAP = 9
    INSET = 13          # left inset of the first dot = its top inset

    def __init__(self, kind, tip, parent=None):
        super().__init__(parent)
        self._kind = kind
        self._hot = False
        self.setToolTip(tip)
        self.setFixedSize(self.DIAM + self.GAP, self.DIAM)
        self.setStyleSheet("background: transparent; border: none;")

    def _group_hot(self, on):
        parent = self.parentWidget()
        for b in parent.findChildren(TrafficLight) if parent else [self]:
            if b._hot != on:
                b._hot = on
                b.update()

    def enterEvent(self, ev):
        self._group_hot(True)
        super().enterEvent(ev)

    def leaveEvent(self, ev):
        self._group_hot(False)
        super().leaveEvent(ev)

    def paintEvent(self, _ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        d = self.DIAM
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.IDLE))
        p.drawEllipse(0, 0, d, d)
        if self._hot:
            pen = QPen(QColor(self.GLYPH))
            pen.setWidthF(d * 1.3 / 16.0)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            c = d / 2.0
            k = d * 3.0 / 16.0
            if self._kind == "close":
                p.drawLine(QPointF(c - k, c - k), QPointF(c + k, c + k))
                p.drawLine(QPointF(c - k, c + k), QPointF(c + k, c - k))
            elif self._kind == "min":
                p.drawLine(QPointF(c - k, c), QPointF(c + k, c))
            else:
                p.drawLine(QPointF(c - k, c), QPointF(c + k, c))
                p.drawLine(QPointF(c, c - k), QPointF(c, c + k))
        p.end()


class TitleBar(QWidget):
    HEIGHT = 40
    CELL = 32

    def __init__(self, window, on_settings):
        super().__init__(window)
        self._win = window
        self.setFixedHeight(self.HEIGHT)
        self.setObjectName("titlebar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("#titlebar { background: %s; }"
                           "QLabel { color: %s; background: transparent; }"
                           % (T["chrome"], T["title"]))
        lay = QHBoxLayout(self)
        lay.setContentsMargins(TrafficLight.INSET, 0, 8, 0)
        lay.setSpacing(0)
        for kind, tip, slot in (("close", "Close window", window.close),
                                ("min", "Minimize", window.showMinimized),
                                ("max", "Fill the screen / restore", self.toggle_fill)):
            dot = TrafficLight(kind, tip, self)
            dot.clicked.connect(slot)
            lay.addWidget(dot)
        lay.addSpacing(10)
        if ICON_PATH.exists():
            mark = QLabel()
            mark.setPixmap(QIcon(str(ICON_PATH)).pixmap(20, 20))
            mark.setFixedSize(20, 20)
            lay.addWidget(mark)
            lay.addSpacing(8)
        lay.addWidget(QLabel(APP_TITLE))
        lay.addSpacing(10)
        # One quiet line for short confirmations ("Copied", "Pushed to chat").
        self.message = QLabel("")
        self.message.setStyleSheet("color:%s; background:transparent; font-size:11px;"
                                   % T["hover"])
        lay.addWidget(self.message, 1)
        self.settings_btn = IconButton("settings", "Settings", size=(self.CELL, self.HEIGHT))
        self.settings_btn.clicked.connect(on_settings)
        lay.addWidget(self.settings_btn)
        self._msg_timer = QTimer(self)
        self._msg_timer.setSingleShot(True)
        self._msg_timer.timeout.connect(lambda: self.message.setText(""))

    def note(self, text, ms=2500):
        self.message.setText(text)
        self._msg_timer.start(ms)

    # ---- move / fill ----------------------------------------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self._win.windowHandle()
            if handle is not None and handle.startSystemMove():
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.toggle_fill()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def toggle_fill(self):
        w = self._win
        scr = w.screen().availableGeometry()
        g = w.frameGeometry()
        filled = w.isMaximized() or (g.width() >= scr.width() - 12
                                     and g.height() >= scr.height() - 12)
        if not filled:
            self._normal = (g.width(), g.height())
            w.setGeometry(scr)
            return
        if w.isMaximized():
            w.showNormal()
        nw, nh = getattr(self, "_normal", (int(scr.width() * 0.7), int(scr.height() * 0.75)))
        w.resize(nw, nh)
        fg = w.frameGeometry()
        fg.moveCenter(scr.center())
        w.move(fg.topLeft())
