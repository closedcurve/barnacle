"""Prompts tab: three input boxes + a grid of toggles -> one composed prompt.

Each toggle = {label, text, color}, saved under the store key "prompts".
Left-click selects ONE toggle (click again to deselect); right-click edits
it, and right-clicking an empty slot creates one. The preview shows what
Copy / Push will send:

- If the toggle's text contains <input1>, <input2> (or <input>) or
  <direction>, the boxes are filled into it like a template.
- Otherwise the toggle's text and the three boxes are joined with blank lines.

Settings (right-click the tab head): prompt_rows (grid rows, 4 per row), prompt_sort_color.
"""

import re
from pathlib import Path

from PySide6.QtWidgets import (QApplication, QFileDialog, QGridLayout, QHBoxLayout, QLabel,
                               QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget)

from tabs.common import (COLOR_ORDER, EditDialog, IconButton, ItemButton, TabSettingsDialog,
                         flash, style_item_button)

COLUMNS = 4
TOKENS = ("<input1>", "<input2>", "<input>", "<direction>")
FIELDS = [("label", "Enter button text...", False),
          ("text", "Text this button inserts (may use <input1> <input2> <direction>)...", True)]


class PromptsTab(QWidget):
    def __init__(self, store, push=None, parent=None):
        super().__init__(parent)
        self.store = store
        self.push_fn = push
        self.selected = None                  # STORE index of the selected toggle
        self.buttons = []                     # (button, store index or None)

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 10)
        root.setSpacing(6)
        hint = QLabel("Below is your Prompt. You can fill or clear, copy to clipboard.")
        hint.setObjectName("hint")
        root.addWidget(hint)

        self.in1 = self._box("Optional <input1>", 90)
        self.in2 = self._box("Optional <input2>", 90)
        self.direction = self._box("Optional <direction>", 150)
        for b in (self.in1, self.in2, self.direction):
            root.addWidget(b)

        actions = QHBoxLayout()
        actions.setSpacing(2)
        # Push is the important action and keeps its words; the four filing
        # verbs are line-art icons (words in the tooltips).
        self.push_btn = QPushButton("Push")
        self.push_btn.setMinimumWidth(54)
        self.push_btn.clicked.connect(self.push)
        self.push_btn.setVisible(push is not None)
        actions.addWidget(self.push_btn)
        actions.addSpacing(12)
        for kind, tip, slot in (("copy", "Copy prompt to clipboard", self.copy),
                                ("clear", "Clear inputs and selection", self.clear),
                                ("save", "Save prompt to file", self.save_prompt),
                                ("load", "Load saved prompt", self.load_prompt)):
            b = IconButton(kind, tip)
            b.clicked.connect(slot)
            if kind == "copy":
                b.clicked.connect(b.flash)
            actions.addWidget(b)
        actions.addStretch(1)
        root.addLayout(actions)

        hint2 = QLabel("Optional toggles. Left-click to preview, right-click to edit.")
        hint2.setObjectName("hint")
        root.addWidget(hint2)
        self.grid = QGridLayout()
        self.grid.setSpacing(4)
        for c in range(COLUMNS):
            self.grid.setColumnStretch(c, 1)
        root.addLayout(self.grid)

        self.preview = QPlainTextEdit()
        self.preview.setObjectName("preview")
        self.preview.setReadOnly(True)
        root.addWidget(self.preview, 1)
        self.rebuild()

    def _box(self, placeholder, height):
        b = QPlainTextEdit()
        b.setPlaceholderText(placeholder)
        b.setFixedHeight(height)
        b.textChanged.connect(self.refresh)
        return b

    # ---- data ---------------------------------------------------------------
    def items(self):
        return [dict(it) for it in self.store.get("prompts", []) if isinstance(it, dict)]

    def order(self, items):
        """Display order as store indexes; the stored order is never rewritten."""
        by_color = self.store.get("prompt_sort_color", False)

        def key(i):
            it = items[i]
            return (not it.get("label", "").strip(),
                    COLOR_ORDER.get(it.get("color", "none"), 99) if by_color else 0,
                    it.get("label", "").lower())
        return sorted(range(len(items)), key=key)

    # ---- grid ---------------------------------------------------------------
    def rebuild(self):
        for b, _i in self.buttons:
            b.hide()
            b.deleteLater()
        self.buttons = []
        items = self.items()
        if self.selected is not None and self.selected >= len(items):
            self.selected = None
        slots = max(1, int(self.store.get("prompt_rows", 5))) * COLUMNS
        shown = self.order(items)[:slots]
        for pos in range(slots):
            idx = shown[pos] if pos < len(shown) else None
            it = items[idx] if idx is not None else {}
            b = ItemButton(it.get("label", ""))
            b.clicked.connect(lambda _c=False, i=idx: self.select(i))
            b.rightClicked.connect(lambda i=idx: self.edit(i))
            style_item_button(b, it.get("color", "none"), idx is not None and idx == self.selected)
            self.grid.addWidget(b, pos // COLUMNS, pos % COLUMNS)
            self.buttons.append((b, idx))
        self.refresh()

    def restyle(self):
        items = self.items()
        for b, i in self.buttons:
            color = items[i].get("color", "none") if i is not None else "none"
            style_item_button(b, color, i is not None and i == self.selected)

    def select(self, idx):
        if idx is None:
            return
        self.selected = None if self.selected == idx else idx
        self.restyle()
        self.refresh()

    def edit(self, idx):
        items = self.items()
        d = EditDialog("Edit Button", FIELDS,
                       items[idx] if idx is not None else {}, deletable=idx is not None,
                       parent=self)
        if not d.exec():
            return
        if d.result_kind == "delete":
            if QMessageBox.question(self, "Delete", "Delete this toggle?") \
                    != QMessageBox.StandardButton.Yes:
                return
            del items[idx]
            if self.selected == idx:
                self.selected = None
            elif self.selected is not None and self.selected > idx:
                self.selected -= 1
        elif idx is None:
            v = d.values()
            if not (v["label"].strip() or v["text"].strip()):
                return
            items.append(v)
        else:
            items[idx] = d.values()
        self.store.set("prompts", items)
        self.rebuild()

    def open_settings(self):
        d = TabSettingsDialog("Prompt Tab Settings",
                              [("prompt_rows", "Number of Prompt Rows:", "int", 5),
                               ("prompt_sort_color", "Sort by Color", "check", False)],
                              self.store, self)
        if d.exec():
            for k, v in d.values({"prompt_rows": (1, 12)}).items():
                self.store.set(k, v)
            self.rebuild()

    # ---- compose ------------------------------------------------------------
    def compose(self):
        i1, i2 = self.in1.toPlainText().strip(), self.in2.toPlainText().strip()
        d = self.direction.toPlainText().strip()
        items = self.items()
        tmpl = items[self.selected].get("text", "") if self.selected is not None else ""
        if tmpl and any(t in tmpl for t in TOKENS):
            return (tmpl.replace("<input1>", i1).replace("<input2>", i2)
                    .replace("<input>", i1).replace("<direction>", d))
        return "\n\n".join(p for p in (tmpl.strip(), i1, i2, d) if p)

    def refresh(self):
        self.preview.setPlainText(self.compose())

    # ---- actions ------------------------------------------------------------
    def status(self, msg):
        getattr(self.window(), "note", print)(msg)

    def copy(self):
        QApplication.clipboard().setText(self.compose())
        self.status("Copied")

    def push(self):
        text = self.compose()
        if not text:
            self.status("Nothing to push -- the prompt is empty")
            return
        send = bool(self.store.get("push_sends", False))
        self.push_fn(text, send=send,
                     done=lambda r: self.status("Pushed to chat" if r == "ok"
                                                else "Open a chat first (no message box found)"))
        flash(self.push_btn, lambda: self.push_btn.setStyleSheet(""))

    def clear(self):
        for b in (self.in1, self.in2, self.direction):
            b.clear()
        self.selected = None
        self.restyle()
        self.refresh()

    def save_prompt(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save prompt", "prompt.txt", "Text (*.txt)")
        if not path:
            return
        Path(path).write_text("----- INPUT1 -----\n%s\n----- INPUT2 -----\n%s\n"
                              "----- DIRECTION -----\n%s\n"
                              % (self.in1.toPlainText(), self.in2.toPlainText(),
                                 self.direction.toPlainText()), encoding="utf-8")
        self.status("Saved")

    def load_prompt(self):
        path, _ = QFileDialog.getOpenFileName(self, "Load prompt", "", "Text (*.txt)")
        if not path:
            return
        m = re.search(r"----- INPUT1 -----\n(.*?)\n----- INPUT2 -----\n(.*?)\n"
                      r"----- DIRECTION -----\n(.*?)\n?$",
                      Path(path).read_text(encoding="utf-8"), re.DOTALL)
        if not m:
            QMessageBox.warning(self, "Load prompt", "That file was not saved by Barnacle ConsoleLite.")
            return
        self.in1.setPlainText(m.group(1))
        self.in2.setPlainText(m.group(2))
        self.direction.setPlainText(m.group(3))
