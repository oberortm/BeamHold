"""Colours, sizes and stylesheet. Follows the light or dark setting of the system."""
from PySide6.QtCore import Qt, QLibraryInfo, QTranslator
from PySide6.QtGui import QColor, QGuiApplication

LIGHT = {
    "ground": "#f5f7f5", "field": "#ffffff", "ink": "#1b2420", "muted": "#566159",
    "line": "#dce2de", "edge": "#849089", "hover": "#e9eeea", "press": "#dce4df",
    "action": "#253d32", "action_hover": "#355342", "on_action": "#ffffff",
    "live": "#2b7350", "live_fill": "#d0eadd", "hold": "#1d6c99", "error": "#a5401c",
    "bezel": "#26332d", "empty": "#e6ebe7",
}
DARK = {
    "ground": "#151b19", "field": "#1f2724", "ink": "#e8eeea", "muted": "#a0ada6",
    "line": "#2c3632", "edge": "#6a7972", "hover": "#2a3430", "press": "#35413c",
    "action": "#82e4c4", "action_hover": "#9cecd2", "on_action": "#10201b",
    "live": "#82e4c4", "live_fill": "#21453a", "hold": "#8fd0f2", "error": "#f2a07e",
    "bezel": "#6f8078", "empty": "#1f2724",
}

SHEET = """
QMainWindow, QWidget#root {{ background: {ground}; }}
QWidget {{ font-size: 13px; color: {ink}; }}
QLabel {{ background: transparent; }}
QLabel#headline {{ font-size: 24px; font-weight: 600; }}
QLabel#detail {{ font-size: 14px; color: {muted}; }}
QLabel#detail[problem="true"] {{ color: {error}; }}
QLabel#caption {{ font-weight: 600; }}
QLabel#small {{ font-size: 12px; color: {muted}; }}
QLabel#small[result="ok"] {{ color: {live}; }}
QLabel#small[result="failed"] {{ color: {error}; }}
QFrame#divider {{ background: {line}; border: none; }}
QPushButton {{ background: {field}; border: 1px solid {edge}; border-radius: 8px; padding: 0 16px; min-height: 42px; font-weight: 500; }}
QPushButton:hover {{ background: {hover}; }}
QPushButton:pressed {{ background: {press}; }}
QPushButton:focus {{ border: 2px solid {hold}; padding: 0 15px; min-height: 40px; }}
QPushButton:disabled {{ color: {muted}; background: {ground}; border-color: {line}; }}
QPushButton[primary="true"] {{ background: {action}; color: {on_action}; border-color: {action}; font-size: 14px; font-weight: 600; }}
QPushButton[primary="true"]:hover {{ background: {action_hover}; }}
QPushButton[primary="true"]:focus {{ border-color: {action}; }}
QPushButton[primary="true"]:disabled {{ background: {empty}; color: {muted}; border-color: {empty}; }}
QComboBox, QKeySequenceEdit QLineEdit {{ background: {field}; border: 1px solid {edge}; border-radius: 8px; padding: 0 10px; min-height: 34px; }}
QComboBox:hover {{ background: {hover}; }}
QComboBox:focus, QKeySequenceEdit QLineEdit:focus {{ border: 2px solid {hold}; padding: 0 9px; min-height: 32px; }}
QComboBox:disabled {{ color: {muted}; background: {ground}; border-color: {line}; }}
QComboBox::drop-down {{ border: none; width: 28px; }}
QComboBox::down-arrow {{ image: none; }}
QComboBox QAbstractItemView {{ background: {field}; color: {ink}; border: 1px solid {edge}; selection-background-color: {press}; selection-color: {ink}; }}
QPushButton#apply {{ min-height: 34px; }}
QPushButton#apply:focus {{ min-height: 32px; }}
QMenu {{ background: {field}; border: 1px solid {edge}; }}
QMenu::item {{ padding: 8px 20px; color: {ink}; }}
QMenu::item:selected {{ background: {press}; }}
"""


def colors():
    dark = QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    return DARK if dark else LIGHT


def color(name):
    return QColor(colors()[name])


def stylesheet():
    return SHEET.format(**colors())


def use_german_key_names(app):
    """Show Strg and Umschalt instead of Ctrl and Shift, if Qt's German texts are installed."""
    translator = QTranslator(app)
    if translator.load("qtbase_de", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(translator)
