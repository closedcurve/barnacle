"""Barnacle ConsoleLite -- a small desktop console you can grow.

Left: tabs (Prompt, Macro; Settings sits behind the sliders icon at the top
right). Right: a chat panel (ChatGPT by default). Push sends text from the
tabs into the chat's message box.

Run:  python main.py      (or ./run.sh, which sets everything up first)
Data: ~/Library/Application Support/ConsoleLite/data.json (+ web/ = the chat login)

ADD A TAB: write tabs/<name>_tab.py with a QWidget class that takes
(store, push=None), import it below, and add ONE line to TABS.
THE LOOK: theme.py (colours + stylesheet), chrome.py (the title bar).
ADD A MENU ITEM: ONE line in build_menus().
"""

import sys

# The chat panel's browser must be imported before the QApplication exists.
from chat import ChatPanel

import json
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QIcon, QKeySequence
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QMainWindow,
                               QMessageBox, QSplitter, QStackedWidget, QVBoxLayout, QWidget)

from chrome import APP_TITLE, DOCK_ICON_PATH, TitleBar, round_corners

from store import DATA_DIR, Store
from tabs.common import TabHead, install_tooltip_dash
from tabs.macros_tab import MacrosTab
from tabs.prompts_tab import PromptsTab
from tabs.settings_tab import SettingsTab
from theme import qss

# The tabs, in order: (title, widget class). One line per tab. "Settings"
# stays LAST: it has no tab head -- the sliders icon on the title bar opens it.
TABS = [
    ("Prompt", PromptsTab),
    ("Macro", MacrosTab),
    ("Settings", SettingsTab),
]

# No native title bar (chrome.TitleBar draws ours); the window still
# resizes from its edges and minimizes like any other.
WINDOW_FLAGS = (Qt.WindowType.Window | Qt.WindowType.CustomizeWindowHint
                | Qt.WindowType.ExpandedClientAreaHint
                | Qt.WindowType.NoTitleBarBackgroundHint)

# First run only: a few examples so the tabs are not empty. Delete freely.
EXAMPLES = {
    "prompts": [
        {"label": "Explain", "color": "teal",
         "text": "Explain <input1> simply, with one example."},
        {"label": "Compare", "color": "blue",
         "text": "Compare <input1> and <input2>. <direction>"},
        {"label": "Rewrite", "color": "violet",
         "text": "Rewrite this to be clearer and shorter:\n\n<input1>"},
        {"label": "Ask first", "color": "orange",
         "text": "Ask me questions before you start if anything is unclear."},
    ],
    "macros": [
        {"name": "Summarize", "keywords": "short summary tldr", "color": "none",
         "text": "Summarize the above in five bullet points."},
        {"name": "Proofread", "keywords": "spelling grammar fix", "color": "none",
         "text": "Proofread this and list every change you made:\n\n"},
        {"name": "Next steps", "keywords": "plan todo", "color": "teal",
         "text": "What are the next three steps?"},
    ],
}

# The size every window opens at (Settings > Window Width / Height).
DEFAULT_W = 1050
DEFAULT_H = 800


class MainWindow(QMainWindow):
    def __init__(self, store):
        super().__init__(None, WINDOW_FLAGS)
        self.store = store
        self.setWindowTitle(APP_TITLE)

        self.chat = ChatPanel(store)
        self.titlebar = TitleBar(self, self.toggle_settings)

        # Left panel: a row of tab heads, a rule, then the pages.
        self.pages = QStackedWidget()
        self.pages.setContentsMargins(8, 0, 8, 0)     # even left / right
        self.heads = []
        tab_row = QWidget()
        self.tab_row = tab_row
        heads_row = QHBoxLayout(tab_row)
        heads_row.setContentsMargins(8, 0, 8, 0)
        heads_row.setSpacing(0)
        for i, (title, cls) in enumerate(TABS):
            self.pages.addWidget(cls(store, push=self.chat.push))
            if cls is SettingsTab:
                continue
            head = TabHead(title)
            head.setObjectName("tab")
            head.clicked.connect(lambda _c=False, i=i: self.select(i))
            page = self.pages.widget(i)
            if hasattr(page, "open_settings"):
                head.rightClicked.connect(page.open_settings)
                head.setToolTip("Tab -- right-click: %s tab settings" % title)
            self.heads.append((i, head))
        # EQUAL COLUMNS, like the Console: every head sits centred in a column
        # as wide as the widest head (+ a little air); the underline spans
        # the head itself.
        self.columns = []
        for _i, head in self.heads:
            col = QWidget()
            cl = QHBoxLayout(col)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.addStretch(1)
            cl.addWidget(head)
            cl.addStretch(1)
            heads_row.addWidget(col)
            self.columns.append(col)
        heads_row.addStretch(1)
        self.size_columns()
        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 8, 0, 8)
        left_lay.setSpacing(6)
        left_lay.addWidget(tab_row)
        rule = QWidget()                              # the divider UNDER the tabs
        rule.setFixedHeight(1)
        rule.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        rule.setStyleSheet("background:#3A3A3A; border:none;")
        left_lay.addWidget(rule)
        left_lay.addWidget(self.pages, 1)

        settings = self.tab(SettingsTab)
        settings.on_change = self.setting_changed
        settings.actions = {"export": self.export_data, "import": self.import_data,
                            "clear": self.clear_data, "apply_size": self.apply_size}

        self.split = QSplitter(Qt.Orientation.Horizontal)
        self.split.setHandleWidth(1)
        self.split.addWidget(left)
        # Right panel: the chat. 5 px on the divider side mirrors the window's
        # own 5 px border on the right and bottom, so the message box (8 px in,
        # chat.py) sits 13 px from all three edges, as the left pages do.
        self.right = QWidget()
        right_lay = QVBoxLayout(self.right)
        right_lay.setContentsMargins(5, 0, 0, 0)
        right_lay.addWidget(self.chat, 1)
        self.split.addWidget(self.right)
        self.split.setStretchFactor(0, 0)       # extra width goes to the chat
        self.split.setStretchFactor(1, 1)
        self.split.setObjectName("split")

        body = QWidget()
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(5, 3, 5, 5)     # the Console's window inset
        body_lay.setSpacing(0)
        body_lay.addWidget(self.titlebar)
        top_rule = QWidget()                         # hairline under the title bar
        top_rule.setFixedHeight(1)
        top_rule.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        top_rule.setStyleSheet("background:#3A3A3A; border:none;")
        body_lay.addWidget(top_rule)
        body_lay.addWidget(self.split, 1)
        self.setCentralWidget(body)

        self.last_page = 0
        self.select(min(int(store.get("last_tab", 0)), len(TABS) - 1))
        self.apply_size(center=True)
        self.right.setVisible(bool(store.get("chat_visible", True)))
        self.apply_on_top()
        self.build_menus()

    def size_columns(self):
        """Equal tab columns and one row height."""
        heads = [h for _i, h in self.heads]
        colw = max(h.sizeHint().width() for h in heads) + 4
        for col in self.columns:
            col.setFixedWidth(colw)
        self.row_h = max(h.sizeHint().height() for h in heads)
        self.tab_row.setFixedHeight(self.row_h)
        for h in heads:
            h.setFixedHeight(self.row_h)

    def note(self, text, ms=2500):
        """A short confirmation on the title bar ("Copied")."""
        self.titlebar.note(text, ms)

    def select(self, i):
        self.pages.setCurrentIndex(i)
        if TABS[i][1] is not SettingsTab:
            self.last_page = i
        for idx, head in self.heads:
            head.setProperty("active", "true" if idx == i else "false")
            head.style().unpolish(head)
            head.style().polish(head)
        self.store.set("last_tab", i)

    def toggle_settings(self):
        here = TABS[self.pages.currentIndex()][1] is SettingsTab
        self.select(self.last_page if here else
                    next(i for i, (_t, c) in enumerate(TABS) if c is SettingsTab))

    def tab(self, cls):
        for i in range(self.pages.count()):
            if isinstance(self.pages.widget(i), cls):
                return self.pages.widget(i)
        return None

    def build_menus(self):
        # On a Mac this becomes the menu bar at the top of the screen.
        file_menu = self.menuBar().addMenu("File")
        self.add_item(file_menu, "Export Data...", self.export_data)
        self.add_item(file_menu, "Import Data...", self.import_data)
        self.add_item(file_menu, "Quit", self.close, QKeySequence.StandardKey.Quit)
        edit_menu = self.menuBar().addMenu("Edit")
        self.add_item(edit_menu, "Copy", lambda: self.focus_call("copy"), QKeySequence.StandardKey.Copy)
        self.add_item(edit_menu, "Paste", lambda: self.focus_call("paste"), QKeySequence.StandardKey.Paste)
        self.add_item(edit_menu, "Select All", lambda: self.focus_call("selectAll"),
                      QKeySequence.StandardKey.SelectAll)
        chat_menu = self.menuBar().addMenu("Chat")
        self.add_item(chat_menu, "New Chat", self.chat.home, QKeySequence("Ctrl+N"))
        self.add_item(chat_menu, "Reload", self.chat.reload, QKeySequence("Ctrl+R"))
        self.add_item(chat_menu, "Show / Hide Chat", self.toggle_chat, QKeySequence("Ctrl+\\"))
        view_menu = self.menuBar().addMenu("View")
        for i, (title, cls) in enumerate(TABS):
            if cls is SettingsTab:
                act = self.add_item(view_menu, "Settings...", lambda _c=False, i=i: self.select(i),
                                    QKeySequence.StandardKey.Preferences)
                act.setMenuRole(QAction.MenuRole.PreferencesRole)   # Mac: app menu
            else:
                self.add_item(view_menu, title, lambda _c=False, i=i: self.select(i),
                              QKeySequence("Ctrl+%d" % (i + 1)))

    def add_item(self, menu, title, fn, shortcut=None):
        act = QAction(title, self)
        if shortcut is not None:
            act.setShortcut(shortcut)
        act.triggered.connect(fn)
        menu.addAction(act)
        return act

    def focus_call(self, name):
        # Text fields have copy/paste/selectAll; inside the chat panel the
        # browser handles the same keys itself.
        w = QApplication.focusWidget()
        if w is not None and hasattr(w, name):
            getattr(w, name)()

    # ---- settings -----------------------------------------------------------
    def setting_changed(self, key):
        if key.startswith("prompt_"):
            self.tab(PromptsTab).rebuild()
        elif key.startswith("macro_"):
            self.tab(MacrosTab).rebuild()
        elif key == "chat_url":
            self.chat.home()
        elif key == "chat_visible":
            self.right.setVisible(bool(self.store.get("chat_visible", True)))
        elif key == "font_px":
            QApplication.instance().setStyleSheet(qss(self.store.get("font_px", 12)))
            for cls in (PromptsTab, MacrosTab):
                self.tab(cls).rebuild()
            QTimer.singleShot(0, self.size_columns)
        elif key == "on_top":
            self.apply_on_top()

    def apply_on_top(self):
        on = bool(self.store.get("on_top", False))
        if bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint) != on:
            flags = WINDOW_FLAGS | (Qt.WindowType.WindowStaysOnTopHint if on
                                    else Qt.WindowType.Widget)
            self.setWindowFlags(flags)
            self.show()
            round_corners(self, 12.0)

    def toggle_chat(self):
        self.store.set("chat_visible", not self.right.isVisible())
        self.setting_changed("chat_visible")

    def apply_size(self, center=False):
        """Size the window from Settings: Window Width x Window Height (or the
        screen's full height), and the chat's share of the width (blank = half)."""
        w = max(300, int(self.store.get("window_width", DEFAULT_W) or DEFAULT_W))
        h = max(200, int(self.store.get("window_height", DEFAULT_H) or DEFAULT_H))
        cw = int(self.store.get("chat_width", 0) or 0)
        share = (cw / float(w)) if cw else 0.5     # chat's share of the asked-for width
        scr = (self.screen() or QApplication.primaryScreen()).availableGeometry()
        w = min(w, scr.width())
        top = None
        if self.store.get("window_full_height", False):
            h, top = scr.height(), scr.top()
        h = min(h, scr.height())
        if self.isMaximized() or self.isFullScreen():
            self.showNormal()
        self.resize(w, h)
        if center:
            fg = self.frameGeometry()
            fg.moveCenter(scr.center())
            self.move(fg.topLeft())
        if top is not None:
            self.move(self.x(), top)

        def split():
            avail = max(2, self.split.width() - self.split.handleWidth())
            right = max(200, min(int(avail * share), avail - 300))
            self.split.setSizes([max(1, avail - right), right])
        QTimer.singleShot(60, split)

    # ---- data ---------------------------------------------------------------
    def export_data(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export data", "console-lite-export.json",
                                              "JSON (*.json)")
        if path:
            self.store.export_to(path)
            self.note("Exported")

    def import_data(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import data", "", "JSON (*.json)")
        if not path:
            return
        if QMessageBox.question(self, "Import", "Replace everything with that file?") \
                != QMessageBox.StandardButton.Yes:
            return
        try:
            self.store.import_from(path)
        except Exception as e:   # noqa: BLE001 - shown to the user
            QMessageBox.warning(self, "Import failed", str(e))
            return
        for cls in (PromptsTab, MacrosTab):
            self.tab(cls).rebuild()
        self.tab(SettingsTab).refresh_fields()
        self.apply_size()
        self.note("Imported (restart to apply chat and text settings)", 4000)

    def clear_data(self):
        if QMessageBox.question(self, "Clear", "Erase ALL data?\n\n(A backup is "
                                "saved next to the store file first.)") \
                != QMessageBox.StandardButton.Yes:
            return
        backup = DATA_DIR / ("data.backup-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
        backup.write_text(json.dumps(self.store.data, indent=2), encoding="utf-8")
        self.store.data = {}
        self.store.save()
        for cls in (PromptsTab, MacrosTab):
            self.tab(cls).rebuild()
        self.tab(SettingsTab).refresh_fields()
        self.note("Cleared (backup saved)", 3000)



def main():
    install_tooltip_dash()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)
    if DOCK_ICON_PATH.exists():
        # The Dock icon: the mark inset on a tile, sized like other Mac apps.
        # (The bare mark, assets/barnacle_icon.png, is for the title bar.)
        app.setWindowIcon(QIcon(str(DOCK_ICON_PATH)))
    store = Store()
    if not store.data:
        for key, value in EXAMPLES.items():
            store.data[key] = value
        store.save()
    app.setStyleSheet(qss(store.get("font_px", 12)))
    win = MainWindow(store)
    win.create()
    round_corners(win, 12.0)        # Mac: rounded corners like the Console
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
