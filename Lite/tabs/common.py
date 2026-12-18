"""Shared bits for the tabs: colours, the item-button look, the edit dialog."""

from PySide6.QtCore import QPointF, QRectF, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel, QLineEdit,
                               QPlainTextEdit, QPushButton, QSizePolicy, QVBoxLayout, QWidget)

from theme import T

# Text colours for item buttons (an accent on the grey plate, never a fill).
COLORS = {
    "none": T["text"],
    "teal": "#26A69A",
    "aqua": "#00B8D4",
    "blue": "#64B5F6",
    "indigo": "#7986CB",
    "violet": "#BA68C8",
    "pink": "#EF9A9A",
    "red": "#FF5722",
    "orange": "#FFA000",
    "yellow": "#EED33E",
}
# "Sort by colour" order (uncoloured last).
COLOR_ORDER = {k: i for i, k in enumerate(list(COLORS)[1:] + ["none"])}


def style_item_button(btn, color="none", selected=False):
    """Grey plate, coloured text; selected = a small fill lift + a bright edge."""
    c = COLORS.get(color, T["text"])
    if selected:
        btn.setStyleSheet(
            "QPushButton{background:%s;color:%s;border:1px solid %s;border-radius:6px;"
            "padding:5px;text-align:left;}QPushButton:hover{background:%s;}"
            % (T["selected"], c, T["section"], T["hover"]))
    else:
        btn.setStyleSheet(
            "QPushButton{background:%s;color:%s;border:1px solid transparent;border-radius:6px;"
            "padding:5px;text-align:left;}QPushButton:hover{background:%s;}"
            "QPushButton:pressed{background:%s;color:%s;}"
            % (T["button"], c, T["hover"], T["lit"], T["input"]))


def flash(btn, restore):
    """The tap confirm: the button blinks light for 110 ms, then restore() re-styles it."""
    btn.setStyleSheet("QPushButton{background:%s;color:%s;border:1px solid %s;"
                      "border-radius:6px;padding:5px;text-align:left;}"
                      % (T["lit"], T["input"], T["lit"]))
    QTimer.singleShot(110, restore)


class ItemButton(QPushButton):
    """A grid button: left-click = clicked, right-click = rightClicked (on release);
    the caption is elided with "..." to fit the cell."""

    rightClicked = Signal()

    def __init__(self, caption, parent=None):
        super().__init__(parent)
        self._full = caption
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setToolTip(caption)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.setText(self.fontMetrics().elidedText(self._full, Qt.TextElideMode.ElideRight,
                                                   max(10, self.width() - 14)))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            event.accept()
            if self.rect().contains(event.position().toPoint()):
                QTimer.singleShot(0, self, self.rightClicked.emit)   # open dialogs after the click
            return
        super().mouseReleaseEvent(event)


def install_tooltip_dash():
    """Tooltips are WRITTEN "Name -- what it does" (source stays ASCII) and
    SHOWN with an en dash, "Name \u2013 what it does". Call once, before any
    widget is built."""
    from PySide6.QtGui import QAction
    for cls in (QWidget, QAction):
        orig = cls.setToolTip

        def set_tip(self, text, _orig=orig):
            return _orig(self, str(text).replace(" -- ", " \u2013 "))
        cls.setToolTip = set_tip


class TabHead(QPushButton):
    """A tab head: left-click = clicked, right-click = rightClicked (on release)."""

    rightClicked = Signal()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            event.accept()
            if self.rect().contains(event.position().toPoint()):
                QTimer.singleShot(0, self, self.rightClicked.emit)
            return
        super().mouseReleaseEvent(event)


class TabRow(QWidget):
    """The row the tab heads sit in. It draws the divider along its own bottom
    pixel, so the active head's underline rides ON the divider."""

    def paintEvent(self, _event):
        p = QPainter(self)
        p.fillRect(0, self.height() - 1, self.width(), 1, QColor(T["rule"]))
        p.end()


def ok_cancel(dialog):
    """Save / Cancel, right-aligned; Enter = Save."""
    row = QHBoxLayout()
    row.addStretch(1)
    save = QPushButton("Save")
    save.setDefault(True)
    save.clicked.connect(dialog.accept)
    cancel = QPushButton("Cancel")
    cancel.clicked.connect(dialog.reject)
    row.addWidget(save)
    row.addWidget(cancel)
    return row


class TabSettingsDialog(QDialog):
    """Right-click-a-tab settings. spec = [(key, label, kind, default)], kind
    "int" (a box under its label) or "check"; values() -> {key: value}."""

    def __init__(self, title, spec, store, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self._spec = spec
        self._w = {}
        lay = QVBoxLayout(self)
        for key, label, kind, default in spec:
            if kind == "int":
                lay.addWidget(QLabel(label))
                w = QLineEdit(str(store.get(key, default)))
            else:
                w = QCheckBox(label)
                w.setChecked(bool(store.get(key, default)))
            lay.addWidget(w)
            self._w[key] = w
        lay.addLayout(ok_cancel(self))

    def values(self, limits):
        out = {}
        for key, _label, kind, default in self._spec:
            w = self._w[key]
            if kind == "int":
                lo, hi = limits.get(key, (1, 999))
                try:
                    out[key] = max(lo, min(hi, int(w.text())))
                except ValueError:
                    out[key] = default
            else:
                out[key] = w.isChecked()
        return out


class ColorSwatchRow(QWidget):
    """'Color:' + a 'None' button + nine colour swatches; click to pick.
    The picked one wears a light border."""

    def __init__(self, initial="none", parent=None):
        super().__init__(parent)
        self._color = initial if initial in COLORS else "none"
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        lay.addWidget(QLabel("Color:"))
        self._swatches = {}
        for key in COLORS:
            sw = QPushButton("None" if key == "none" else "")
            sw.setAutoDefault(False)        # Enter must mean Save, never "None"
            sw.setFixedSize(70 if key == "none" else 28, 26)
            sw.clicked.connect(lambda _c=False, k=key: self._pick(k))
            self._swatches[key] = sw
            lay.addWidget(sw)
        lay.addStretch(1)
        self._refresh()

    def _pick(self, key):
        self._color = key
        self._refresh()

    def _refresh(self):
        for key, sw in self._swatches.items():
            fill = T["button"] if key == "none" else COLORS[key]
            ink = "#212121" if key in ("yellow", "aqua") else T["text"]
            if key == self._color:
                sw.setStyleSheet("QPushButton{background:%s;color:%s;"
                                 "border:2px solid %s;border-radius:4px;}"
                                 % (fill, ink, T["lit"]))
            else:
                sw.setStyleSheet("QPushButton{background:%s;color:%s;border:none;"
                                 "border-radius:4px;}"
                                 "QPushButton:hover{border:1px solid %s;}"
                                 % (fill, ink, T["idle"]))

    def color(self):
        return self._color


class EditDialog(QDialog):
    """Edit one item: one box per field (the field's hint is the placeholder),
    the colour swatches, then Save / Cancel. fields = [(key, placeholder,
    multiline)]; values = {key: text}. Saving an item with every box empty
    clears it (result_kind "delete"); otherwise result_kind is "save"."""

    def __init__(self, title, fields, values=None, deletable=False, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        values = values or {}
        self.result_kind = None
        self._deletable = deletable
        self._edits = {}
        lay = QVBoxLayout(self)
        tall = False
        for key, placeholder, multiline in fields:
            if multiline:
                w = QPlainTextEdit(values.get(key, ""))
                lay.addWidget(w, 1)
                tall = True
            else:
                w = QLineEdit(values.get(key, ""))
                lay.addWidget(w)
            w.setPlaceholderText(placeholder)
            self._edits[key] = w
        self.swatches = ColorSwatchRow(values.get("color", "none") or "none")
        lay.addWidget(self.swatches)
        row = QHBoxLayout()
        row.addStretch(1)
        save = QPushButton("Save")
        save.setDefault(True)
        save.clicked.connect(self._save)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        row.addWidget(save)
        row.addWidget(cancel)
        lay.addLayout(row)
        self.resize(560, 460 + (20 if len(fields) > 2 else 0) if tall else 200)

    def _save(self):
        v = self.values()
        empty = not any(str(v[k]).strip() for k in self._edits)
        self.result_kind = "delete" if (empty and self._deletable) else "save"
        self.accept()

    def values(self):
        out = {}
        for key, w in self._edits.items():
            out[key] = (w.toPlainText() if isinstance(w, QPlainTextEdit) else w.text()).strip()
        out["color"] = self.swatches.color()
        return out


class IconButton(QPushButton):
    """A naked line-art icon (no plate): 22 px glyph in a 32 x 28 cell,
    idle grey, bright on hover / press; the words live in the tooltip.
    flash() is the 110 ms tap confirm. kind: copy, clear, save, load, settings.
    ADD AN ICON: one more `elif k == ...` in paintEvent, drawn in a 24-unit box."""

    def __init__(self, kind, tip, parent=None, size=(32, 28)):
        super().__init__("", parent)
        self._kind = kind
        self._hover = False
        self._flash = False
        self.setToolTip(tip)
        self.setFixedSize(*size)
        self.setStyleSheet("QPushButton { background: transparent; border: none; }")

    def flash(self):
        self._flash = True
        self.update()

        def back():
            self._flash = False
            self.update()
        QTimer.singleShot(110, back)

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self._flash:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(T["lit"]))
            p.drawRoundedRect(self.rect(), 4, 4)
            color = QColor(T["input"])
        else:
            color = QColor(T["lit"] if (self._hover or self.isDown()) else T["idle"])
        pen = QPen(color, 1.75)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        s = 22.0
        p.translate((self.width() - s) / 2.0, (self.height() - s) / 2.0)
        p.scale(s / 24.0, s / 24.0)
        k = self._kind
        if k == "copy":                 # two plates
            p.drawRoundedRect(QRectF(8.5, 8.5, 11.5, 11.5), 2, 2)
            path = QPainterPath()
            path.moveTo(5.5, 15.5)
            path.quadTo(3.5, 15.5, 3.5, 13.5)
            path.lineTo(3.5, 5.5)
            path.quadTo(3.5, 3.5, 5.5, 3.5)
            path.lineTo(13.5, 3.5)
            path.quadTo(15.5, 3.5, 15.5, 5.5)
            p.drawPath(path)
        elif k == "clear":              # trash can
            p.drawLine(QPointF(5, 7), QPointF(19, 7))
            p.drawLine(QPointF(10, 4.5), QPointF(14, 4.5))
            path = QPainterPath()
            path.moveTo(6.5, 7)
            path.lineTo(7.5, 20.5)
            path.lineTo(16.5, 20.5)
            path.lineTo(17.5, 7)
            p.drawPath(path)
            p.drawLine(QPointF(10.5, 10.5), QPointF(10.8, 17))
            p.drawLine(QPointF(13.5, 10.5), QPointF(13.2, 17))
        elif k == "save":               # arrow down into a tray
            path = QPainterPath()
            path.moveTo(4, 15)
            path.lineTo(4, 18)
            path.quadTo(4, 20, 6, 20)
            path.lineTo(18, 20)
            path.quadTo(20, 20, 20, 18)
            path.lineTo(20, 15)
            p.drawPath(path)
            p.drawLine(QPointF(12, 3.5), QPointF(12, 14.5))
            p.drawLine(QPointF(8, 10.5), QPointF(12, 14.5))
            p.drawLine(QPointF(16, 10.5), QPointF(12, 14.5))
        elif k == "load":               # folder
            path = QPainterPath()
            path.moveTo(3.5, 18.5)
            path.lineTo(3.5, 6.5)
            path.quadTo(3.5, 5, 5, 5)
            path.lineTo(9, 5)
            path.lineTo(11, 7.5)
            path.lineTo(19, 7.5)
            path.quadTo(20.5, 7.5, 20.5, 9)
            path.lineTo(20.5, 18.5)
            path.closeSubpath()
            p.drawPath(path)
        elif k == "settings":           # three sliders with staggered knobs
            for y, kx in ((6.5, 15.0), (12.0, 9.0), (17.5, 13.0)):
                p.drawLine(QPointF(4.5, y), QPointF(19.5, y))
                p.drawLine(QPointF(kx, y - 2.6), QPointF(kx, y + 2.6))
        p.end()
