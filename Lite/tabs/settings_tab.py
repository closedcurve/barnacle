"""Settings tab. Every control saves at once and tells the window what changed
(on_change(key)), so the other tabs, the chat and the look update live."""

import subprocess

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QPushButton, QScrollArea, QSpinBox, QVBoxLayout,
                               QWidget)

from store import DATA_DIR

CHAT_SITES = {
    "ChatGPT": "https://chatgpt.com/",
    "Claude": "https://claude.ai/new",
    "Gemini": "https://gemini.google.com/app",
}
DEFAULT_CHAT = "https://chatgpt.com/"
DEFAULT_W = 1050      # the window size every window opens at (kept in step with main.py)
DEFAULT_H = 800


class SettingsTab(QWidget):
    def __init__(self, store, push=None, parent=None):
        super().__init__(parent)
        self.store = store
        self.on_change = lambda key: None      # set by the main window
        self.actions = {}                      # name -> callable, set by the main window

        page = QWidget()
        root = QVBoxLayout(page)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(6)
        root.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel("Global Settings")
        title.setStyleSheet("font-size: 14px;")
        root.addWidget(title)

        # Data
        root.addWidget(self.hint("Import/Export JSON or Clear everything:"))
        row = QHBoxLayout()
        row.addWidget(self.button("Import", "import"))
        row.addWidget(self.button("Export", "export"))
        row.addWidget(self.button("Clear", "clear"))
        row.addStretch(1)
        folder = QPushButton("Open Folder")
        folder.clicked.connect(lambda: subprocess.Popen(["open", str(DATA_DIR)]))
        row.addWidget(folder)
        root.addLayout(row)
        path = self.hint("Store: %s" % (DATA_DIR / "data.json"))
        path.setWordWrap(True)
        path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        root.addWidget(path)

        # Window size -- the size every window opens at.
        root.addWidget(self.rule())
        grid = QGridLayout()
        grid.addWidget(QLabel("Window Width:"), 0, 0, Qt.AlignmentFlag.AlignLeft)
        self.width_box = self.size_box("window_width", DEFAULT_W)
        grid.addWidget(self.width_box, 0, 1, Qt.AlignmentFlag.AlignLeft)
        grid.addWidget(QLabel("Chat Width:"), 1, 0, Qt.AlignmentFlag.AlignLeft)
        self.chat_box = self.size_box("chat_width", "")
        self.chat_box.setPlaceholderText("half")
        grid.addWidget(self.chat_box, 1, 1, Qt.AlignmentFlag.AlignLeft)
        grid.addWidget(QLabel("Window Height:"), 2, 0, Qt.AlignmentFlag.AlignLeft)
        self.height_box = self.size_box("window_height", DEFAULT_H)
        grid.addWidget(self.height_box, 2, 1, Qt.AlignmentFlag.AlignLeft)
        self.full_h = QCheckBox("Full Height")
        self.full_h.setChecked(bool(store.get("window_full_height", False)))
        self.height_box.setEnabled(not self.full_h.isChecked())
        self.full_h.toggled.connect(self.toggle_full_height)
        grid.addWidget(self.full_h, 2, 2, Qt.AlignmentFlag.AlignLeft)
        grid.setColumnStretch(3, 1)
        root.addLayout(grid)
        row = QHBoxLayout()
        apply_b = QPushButton("Apply Window Size")
        apply_b.clicked.connect(self.apply_size)
        reset_b = QPushButton("Reset")
        reset_b.clicked.connect(self.reset_size)
        row.addWidget(apply_b)
        row.addWidget(reset_b)
        row.addStretch(1)
        root.addLayout(row)

        # Chat panel
        root.addWidget(self.rule())
        root.addWidget(self.hint("Chat site, and what Push does:"))
        row = QHBoxLayout()
        self.site = QComboBox()
        self.site.addItems(list(CHAT_SITES) + ["Custom"])
        self.site.setFixedWidth(120)
        self.url = QLineEdit(store.get("chat_url", DEFAULT_CHAT))
        self.url.setPlaceholderText("https://...")
        cur = self.url.text()
        self.site.setCurrentText(next((k for k, v in CHAT_SITES.items() if v == cur), "Custom"))
        self.url.setEnabled(self.site.currentText() == "Custom")
        self.site.currentTextChanged.connect(self.pick_site)
        self.url.editingFinished.connect(self.set_url)
        row.addWidget(self.site)
        row.addWidget(self.url, 1)
        root.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(self.check("push_sends", "Push also sends", False))
        row.addSpacing(14)
        row.addWidget(self.check("chat_visible", "Show Chat", True))
        row.addStretch(1)
        root.addLayout(row)

        # Look
        root.addWidget(self.rule())
        row = QHBoxLayout()
        row.addWidget(QLabel("Text Size:"))
        row.addWidget(self.number("font_px", 12, 11, 18))
        row.addSpacing(14)
        row.addWidget(self.check("on_top", "Keep on Top", False))
        row.addStretch(1)
        root.addLayout(row)
        root.addWidget(self.hint("Right-click the Prompt or Macro tab for its own settings."))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(page)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(scroll)

    # ---- layout pieces --------------------------------------------------------
    @staticmethod
    def hint(text):
        lab = QLabel(text)
        lab.setObjectName("hint")
        return lab

    @staticmethod
    def rule():
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("background:#3A3A3A; border:none;")
        return line

    # ---- window size ----------------------------------------------------------
    def size_box(self, key, default):
        box = QLineEdit(str(self.store.get(key, default) or ""))
        box.setFixedWidth(70)
        return box

    def flash_bad(self, box):
        box.setStyleSheet("QLineEdit { border: 1px solid #FF5F52; }")
        QTimer.singleShot(450, lambda: box.setStyleSheet(""))

    def toggle_full_height(self, on):
        self.height_box.setEnabled(not on)
        self.store.set("window_full_height", bool(on))
        self.apply_size()

    def apply_size(self):
        def num(box, default, lo):
            txt = box.text().strip()
            if not txt:
                return default
            try:
                v = int(txt)
            except ValueError:
                self.flash_bad(box)
                return None
            if v < lo:
                self.flash_bad(box)
                v = lo
                box.setText(str(v))
            return v
        w = num(self.width_box, DEFAULT_W, 300)
        h = num(self.height_box, DEFAULT_H, 200)
        cw = num(self.chat_box, 0, 0)
        if w is None or h is None or cw is None:
            return
        if cw and not 200 <= cw <= w - 300:
            self.flash_bad(self.chat_box)
            cw = max(200, min(cw, w - 300))
            self.chat_box.setText(str(cw))
        self.store.set("window_width", w)
        self.store.set("window_height", h)
        self.store.set("chat_width", cw or None)
        self.actions.get("apply_size", lambda: None)()

    def reset_size(self):
        self.width_box.setText(str(DEFAULT_W))
        self.height_box.setText(str(DEFAULT_H))
        self.chat_box.setText("")
        self.apply_size()

    def refresh_fields(self):
        """Re-read the size fields from the store (after Clear / Import)."""
        self.width_box.setText(str(self.store.get("window_width", DEFAULT_W)))
        self.height_box.setText(str(self.store.get("window_height", DEFAULT_H)))
        self.chat_box.setText(str(self.store.get("chat_width", "") or ""))
        self.full_h.blockSignals(True)
        self.full_h.setChecked(bool(self.store.get("window_full_height", False)))
        self.full_h.blockSignals(False)
        self.height_box.setEnabled(not self.full_h.isChecked())

    # ---- control makers -----------------------------------------------------
    def number(self, key, default, lo, hi):
        s = QSpinBox()
        s.setRange(lo, hi)
        s.setFixedWidth(70)
        s.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)   # type, or scroll / arrow keys
        s.setValue(int(self.store.get(key, default)))
        s.valueChanged.connect(lambda v: self.changed(key, v))
        return s

    def check(self, key, text, default):
        c = QCheckBox(text)
        c.setChecked(bool(self.store.get(key, default)))
        c.toggled.connect(lambda v: self.changed(key, v))
        return c

    def button(self, title, action):
        b = QPushButton(title)
        b.clicked.connect(lambda: self.actions.get(action, lambda: None)())
        return b

    def changed(self, key, value):
        self.store.set(key, value)
        self.on_change(key)

    # ---- chat site ----------------------------------------------------------
    def pick_site(self, name):
        self.url.setEnabled(name == "Custom")
        if name in CHAT_SITES:
            self.url.setText(CHAT_SITES[name])
            self.set_url()

    def set_url(self):
        u = self.url.text().strip()
        if u and not u.startswith(("http://", "https://")):
            u = "https://" + u
            self.url.setText(u)
        if u and u != self.store.get("chat_url", DEFAULT_CHAT):
            self.changed("chat_url", u)
