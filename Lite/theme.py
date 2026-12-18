"""The look: the Barnacle Console skin (one Qt stylesheet).

Colours are named once in T; change a value here and the whole app follows.
Buttons are flat grey plates with light text; colour is used only as an
accent (a button's text colour), never as a fill. Icon buttons are naked
line-art glyphs: idle grey, bright on hover.
"""

import sys
from pathlib import Path

T = {
    "chrome": "#1A1A1A",    # window ground, title bar, tab row, preview box
    "panel": "#212121",     # dialogs
    "row": "#2E2E2E",       # hover on quiet things (tab heads)
    "input": "#303030",     # text fields, menus, tooltips
    "rule": "#3A3A3A",      # dividers, the rule under the tabs
    "button": "#424242",    # buttons
    "selected": "#4A4A4A",  # selected / checked fill
    "hover": "#5A5A5A",     # hover fill, focus edge, dim title-bar text
    "pressed": "#6A6A6A",   # pressed fill
    "hint": "#7C7C7C",      # hints, disabled text
    "idle": "#8A8F98",      # idle line-art icons, rings
    "tab": "#8E8E8E",       # idle tab text
    "title": "#B8B8B8",     # the window title
    "section": "#C8C8C8",   # tab underline, section headers, selected edge
    "text": "#D4D4D4",      # normal text
    "lit": "#E0E0E0",       # lit icons, checked indicators, tap flash
    "strong": "#F0F0F0",    # active tab text
    "amber": "#E0A030",     # an armed / actively-changing control only
    "warn": "#FF5F52",      # destructive hover only
}

_QSS = """
QWidget {{ background-color: {chrome}; color: {text};
          font-family: Arial; font-size: {px}px; }}
QPushButton {{ background-color: {button}; color: {text};
              border: none; padding: 6px 12px; border-radius: 4px; }}
QPushButton:hover {{ background-color: {hover}; }}
QPushButton:pressed {{ background-color: {pressed}; }}
QPushButton:disabled {{ background-color: {row}; color: {hint}; }}
QPushButton#tab {{ padding: 3px 12px; border-radius: 0px; color: {tab};
                  background-color: transparent;
                  border: none; border-bottom: 2px solid transparent; }}
QPushButton#tab:hover {{ background-color: {row}; color: {text}; }}
QPushButton#tab[active="true"] {{ background-color: transparent; color: {strong};
                                 border-bottom: 2px solid {section}; }}
QLineEdit {{ background-color: {input}; color: {text};
            border: 1px solid transparent; border-radius: 6px; padding: 4px 6px; }}
QLineEdit:focus {{ border: 1px solid {hover}; }}
QLineEdit:disabled {{ background-color: #262626; color: {pressed}; }}
QPlainTextEdit {{ background-color: {input}; color: {text};
                 border: 1px solid transparent; border-radius: 6px; padding: 5px; }}
QPlainTextEdit:focus {{ border: 1px solid {hover}; }}
QPlainTextEdit#preview {{ background: {chrome}; border: none; }}
QToolTip {{ background-color: {input}; color: {text};
           border: 1px solid {hover}; padding: 4px 6px; }}
QComboBox {{ background-color: {input}; color: {text}; border: none;
             border-radius: 6px; padding: 4px 6px; padding-right: 24px; }}
QSpinBox {{ background-color: {input}; color: {text}; border: 1px solid transparent;
            border-radius: 6px; padding: 4px 6px; }}
QSpinBox:focus {{ border: 1px solid {hover}; }}
QComboBox QAbstractItemView {{ background-color: {input}; color: {text};
                              selection-background-color: {hover}; }}
QRadioButton::indicator, QCheckBox::indicator {{
    width: 14px; height: 14px; border: 1px solid {idle}; background: {input}; }}
QRadioButton::indicator {{ border-radius: 8px; }}
QCheckBox::indicator {{ border-radius: 3px; }}
QRadioButton::indicator:hover, QCheckBox::indicator:hover {{ border-color: {lit}; }}
QRadioButton::indicator:checked, QCheckBox::indicator:checked {{
    border-color: {lit}; background: {lit}; }}
QCheckBox {{ spacing: 8px; }}
QMenu {{ background-color: {input}; color: {text}; border: 1px solid {rule}; padding: 4px; }}
QMenu::item {{ padding: 5px 18px; border-radius: 4px; }}
QMenu::item:selected {{ background-color: {hover}; }}
QLabel#hint {{ color: {hint}; font-size: {hint_px}px; }}
QLabel#section {{ color: {section}; font-size: {hint_px}px; font-weight: 600;
                 letter-spacing: 1px; padding-top: 10px; }}
QSplitter::handle {{ background-color: {rule}; }}
QScrollArea {{ border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0px; }}
QScrollBar::handle:vertical {{ background: #FFFFFF; border-radius: 3px; min-height: 30px;
                              margin: 0px 2px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; background: transparent; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ height: 0px; }}
"""

# The combo's chevron sits on a small plate. Styling ::drop-down removes
# Qt's own arrow, so this rule is only added when the arrow image exists.
_COMBO = """
QComboBox::drop-down {{ subcontrol-origin: border; subcontrol-position: center right;
                       width: 20px; margin: 3px; border: none;
                       border-radius: 4px; background-color: {button}; }}
QComboBox::drop-down:hover {{ background-color: {hover}; }}
QComboBox::down-arrow {{ image: url("{arrow}"); width: 10px; height: 10px; }}
QComboBox::down-arrow:on {{ top: 1px; }}
"""
ARROW = Path(__file__).resolve().parent / "assets" / "chevron_down.svg"


def qss(px=12):
    px = int(px)
    out = _QSS.format(px=px, hint_px=max(9, px - 1), **T)
    if sys.platform == "darwin":
        # The Mac system face (Qt picks Arial first if it is not named), and
        # 11 px boxes, which sit level with that face's text.
        out = out.replace("font-family: Arial;", "font-family: '.AppleSystemUIFont';")
        out = out.replace("width: 14px; height: 14px;", "width: 11px; height: 11px;")
    if ARROW.is_file():
        out += _COMBO.format(arrow=ARROW.as_posix(), **T)
    return out
