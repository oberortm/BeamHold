"""Colours, type and stylesheet of the interface. Follows the light or dark system setting."""
from pathlib import Path

from PySide6.QtCore import Qt, QLibraryInfo, QTranslator
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication

LIGHT = {
    "ground": "#fafaf9", "ink": "#111111", "muted": "#666666", "line": "#d3d3cf",
    "empty": "#ececea", "live": "#dfe5e1", "accent": "#253d32", "on_accent": "#ffffff",
}
DARK = {
    "ground": "#111111", "ink": "#f5f5f3", "muted": "#a3a39f", "line": "#474745",
    "empty": "#2a2a2a", "live": "#21453a", "accent": "#82e4c4", "on_accent": "#111111",
}

# Size in pixels and weight. Every text uses one of these steps.
TYPE = {
    "title": (36, QFont.Weight.Normal),
    "page": (28, QFont.Weight.Normal),
    "text": (17, QFont.Weight.Medium),
    "small": (14, QFont.Weight.Normal),
}

SHEET = """
QMainWindow, QWidget#root, QWidget#page, QScrollArea {{ background: {ground}; border: none; }}
QLabel {{ background: transparent; color: {ink}; }}
QLabel[muted="true"] {{ color: {muted}; }}
QKeySequenceEdit QLineEdit {{ background: transparent; color: {ink}; border: none; padding: 0; selection-background-color: {line}; selection-color: {ink}; }}
QScrollBar:vertical {{ background: transparent; width: 8px; }}
QScrollBar::handle:vertical {{ background: {line}; border-radius: 4px; min-height: 32px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; height: 0; }}
QMenu {{ background: {ground}; border: 1px solid {line}; }}
QMenu::item {{ padding: 8px 20px; color: {ink}; }}
QMenu::item:selected {{ background: {empty}; }}
"""


def colors():
    dark = QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    return DARK if dark else LIGHT


def color(name):
    return QColor(colors()[name])


def stylesheet():
    return SHEET.format(**colors())


def font(step):
    size, weight = TYPE[step]
    # Windows may list the medium cut as a family of its own.
    result = QFont(["Geist Medium", "Geist"] if weight == QFont.Weight.Medium else ["Geist"])
    result.setPixelSize(size)
    result.setWeight(weight)
    return result


def prepare(app):
    """Load the bundled font and Qt's German texts (Strg instead of Ctrl), if installed."""
    if app.property("beamhold_prepared"):
        return
    app.setProperty("beamhold_prepared", True)
    for path in sorted((Path(__file__).parent / "fonts").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(path))
    translator = QTranslator(app)
    if translator.load("qtbase_de", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(translator)
