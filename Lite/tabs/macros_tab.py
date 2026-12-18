"""Macros tab: a searchable grid of saved text snippets.

Each macro = {name, keywords, text, color}, saved under the store key
"macros". Left-click pushes the text into the chat's message box (and
copies it); right-click edits, and right-clicking an empty slot creates one.
The search box filters by name and keywords.

Settings (right-click the tab head): macro_rows, macro_columns, macro_sort_color,
macro_sends.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QGridLayout, QLabel, QLineEdit, QMessageBox,
                               QScrollArea, QVBoxLayout, QWidget)

from tabs.common import (COLOR_ORDER, EditDialog, ItemButton, TabSettingsDialog, flash,
                         style_item_button)

FIELDS = [("name", "Title...", False), ("keywords", "Keywords (for search)...", False),
          ("text", "Text this copies...", True)]


class MacrosTab(QWidget):
    def __init__(self, store, push=None, parent=None):
        super().__init__(parent)
        self.store = store
        self.push_fn = push
        self.buttons = []

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 10)
        root.setSpacing(6)
        hint = QLabel("Below are your Macros. Left click to push to chat (and copy), "
                      "right click to edit.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        root.addWidget(hint)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search Name/Keywords")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.rebuild)
        root.addWidget(self.search)
        self.nohit = QLabel("")
        self.nohit.setObjectName("hint")
        self.nohit.hide()
        root.addWidget(self.nohit)

        self.host = QWidget()
        self.grid = QGridLayout(self.host)
        self.grid.setContentsMargins(0, 0, 10, 0)
        self.grid.setSpacing(4)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(self.host)
        root.addWidget(scroll, 1)
        self.rebuild()

    def items(self):
        return [dict(it) for it in self.store.get("macros", []) if isinstance(it, dict)]

    def rebuild(self):
        for b in self.buttons:
            b.hide()
            b.deleteLater()
        self.buttons = []
        items = self.items()
        cols = max(1, min(4, int(self.store.get("macro_columns", 1))))
        rows = max(1, int(self.store.get("macro_rows", 10)))
        for c in range(4):
            self.grid.setColumnStretch(c, 1 if c < cols else 0)
        query = self.search.text().strip().lower()
        by_color = self.store.get("macro_sort_color", False)

        def label(it):
            n = it.get("name", "").strip()
            return n if n else " ".join(it.get("text", "").split())

        def empty(it):
            return not it.get("name", "").strip() and not it.get("text", "").strip()
        order = sorted(range(len(items)), key=lambda i: (
            empty(items[i]),
            COLOR_ORDER.get(items[i].get("color", "none"), 99) if by_color else 0,
            label(items[i]).lower()))
        shown = [i for i in order
                 if not query or query in (items[i].get("name", "") + " "
                                           + items[i].get("keywords", "")).lower()]
        if not query:
            shown = shown[:rows * cols]
        slots = len(shown) if query else rows * cols
        for pos in range(slots):
            idx = shown[pos] if pos < len(shown) else None
            it = items[idx] if idx is not None else {}
            cap = self.caption(it)
            b = ItemButton(cap)
            b.clicked.connect(lambda _c=False, i=idx, btn=b: self.use(i, btn))
            b.rightClicked.connect(lambda i=idx: self.edit(i))
            style_item_button(b, it.get("color", "none"))
            self.grid.addWidget(b, pos // cols, pos % cols)
            self.buttons.append(b)
        self.nohit.setText('No matches for "%s".' % query)
        self.nohit.setVisible(bool(query) and not self.buttons)

    @staticmethod
    def caption(it):
        """"name -- first line of the text", cut at 120 characters."""
        name = (it.get("name", "") or "").strip()
        single = " ".join(it.get("text", "").split())
        text = name + (" -- " if name and single else "") + single
        return text[:120] + "..." if len(text) > 120 else text

    def open_settings(self):
        d = TabSettingsDialog("Macros Tab Settings",
                              [("macro_rows", "Number of Macro Rows:", "int", 10),
                               ("macro_columns", "Buttons per Row:", "int", 1),
                               ("macro_sort_color", "Sort by Color", "check", False),
                               ("macro_sends", "Auto-send: submit to chat on click", "check", False)],
                              self.store, self)
        if d.exec():
            for k, v in d.values({"macro_rows": (1, 999), "macro_columns": (1, 4)}).items():
                self.store.set(k, v)
            self.rebuild()

    def status(self, msg):
        getattr(self.window(), "note", print)(msg)

    def use(self, idx, btn):
        if idx is None:
            return
        it = self.items()[idx]
        text = it.get("text", "")
        QApplication.clipboard().setText(text)
        flash(btn, lambda: style_item_button(btn, it.get("color", "none")))
        if self.push_fn is None:
            self.status("Copied \"%s\"" % it.get("name", ""))
            return
        self.push_fn(text, send=bool(self.store.get("macro_sends", False)),
                     done=lambda r: self.status(("Pushed \"%s\"" % it.get("name", "")) if r == "ok"
                                                else "Copied -- open a chat to push"))

    def edit(self, idx):
        items = self.items()
        d = EditDialog("Edit Macro", FIELDS,
                       items[idx] if idx is not None else {}, deletable=idx is not None,
                       parent=self)
        if not d.exec():
            return
        if d.result_kind == "delete":
            if QMessageBox.question(self, "Delete", "Delete \"%s\"?" % items[idx].get("name", "")) \
                    != QMessageBox.StandardButton.Yes:
                return
            del items[idx]
        elif idx is None:
            v = d.values()
            if not (v["name"].strip() or v["text"].strip()):
                return
            items.append(v)
        else:
            items[idx] = d.values()
        self.store.set("macros", items)
        self.rebuild()
