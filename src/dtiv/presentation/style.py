"""DTIV visual design system.

The v0.1 interface is intentionally light, neutral and editorial.  The only
strong chromatic accent is the neon-red selection/action color chosen for the
product.  Keeping tokens in one module prevents page-by-page visual drift.
"""

COLORS = {
    "background": "#F2F2F2",
    "surface": "#FFFFFF",
    "sidebar": "#E6E6E6",
    "sidebar_hover": "#ECECEC",
    "text": "#111111",
    "muted": "#666666",
    "border": "#D0D0D0",
    "border_strong": "#B8B8B8",
    "accent": "#FF1744",
    "accent_hover": "#FF315D",
    "accent_pressed": "#E80035",
    "accent_soft": "#FFE3EA",
    "disabled": "#999999",
}

APP_FONT_FAMILY = '"Segoe UI Variable", "Segoe UI", Arial, sans-serif'
ACCENT_COLOR = COLORS["accent"]

DTIV_STYLESHEET = f"""
QWidget {{
    background-color: {COLORS['background']};
    color: {COLORS['text']};
    font-family: {APP_FONT_FAMILY};
    font-size: 14px;
}}

QMainWindow, QDialog {{
    background-color: {COLORS['background']};
}}

#contentStack {{
    background-color: {COLORS['background']};
}}

#sidebar {{
    min-width: 232px;
    max-width: 232px;
    background-color: {COLORS['sidebar']};
    border-right: 1px solid {COLORS['border']};
}}

#brandPanel, #brandIcon, #brandTextPanel {{
    background: transparent;
}}

#brandTitle {{
    background: transparent;
    color: {COLORS['text']};
    font-size: 20px;
    font-weight: 700;
}}

#brandSubtitle {{
    background: transparent;
    color: {COLORS['muted']};
    font-size: 11px;
}}

#pageTitle {{
    color: {COLORS['text']};
    font-size: 28px;
    font-weight: 700;
    margin-bottom: 4px;
}}

#sectionTitle {{
    color: {COLORS['text']};
    font-size: 18px;
    font-weight: 650;
}}

#mutedText {{
    color: {COLORS['muted']};
}}

#summaryText {{
    color: #444444;
    font-weight: 600;
}}

#aboutCard {{
    background-color: #FFFFFF;
    border: 1px solid #D0D0D0;
    border-radius: 12px;
}}

/* Keep the complete About hero white, including nested labels/panels. */
QWidget#aboutCard QWidget, QWidget#aboutCard QLabel {{
    background-color: #FFFFFF;
}}

#aboutProduct {{
    color: #111111;
    font-size: 24px;
    font-weight: 700;
}}

#libraryPreview {{
    background-color: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    padding: 12px;
    min-width: 300px;
    min-height: 300px;
}}

QListWidget#navList {{
    background: transparent;
    border: none;
    outline: none;
    padding: 4px;
}}

QListWidget#navList::item {{
    background: transparent;
    color: {COLORS['text']};
    border: 1px solid transparent;
    border-left: 3px solid transparent;
    border-radius: 8px;
    padding: 11px 12px;
    margin: 2px 0;
}}

QListWidget#navList::item:hover {{
    background-color: {COLORS['sidebar_hover']};
}}

QListWidget#navList::item:selected {{
    background-color: {COLORS['surface']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['border']};
    border-left: 3px solid {COLORS['accent']};
    font-weight: 650;
}}

QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox {{
    background-color: {COLORS['surface']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 8px 10px;
    selection-background-color: {COLORS['accent']};
    selection-color: {COLORS['text']};
}}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus {{
    border: 2px solid {COLORS['accent']};
    padding: 7px 9px;
}}

QComboBox::drop-down {{
    border: none;
    width: 28px;
}}

QPushButton {{
    background-color: {COLORS['surface']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 8px 14px;
    min-height: 20px;
    font-weight: 600;
}}

QPushButton:hover {{
    background-color: #FAFAFA;
    border-color: {COLORS['border_strong']};
}}

QPushButton:pressed {{
    background-color: #EDEDED;
}}

QPushButton:focus {{
    border: 2px solid {COLORS['accent']};
    padding: 7px 13px;
}}

QPushButton[role="primary"] {{
    background-color: {COLORS['accent']};
    color: {COLORS['text']};
    border-color: {COLORS['accent']};
}}

QPushButton[role="primary"]:hover {{
    background-color: {COLORS['accent_hover']};
    border-color: {COLORS['accent_hover']};
}}

QPushButton[role="primary"]:pressed {{
    background-color: {COLORS['accent_pressed']};
    border-color: {COLORS['accent_pressed']};
}}

QPushButton[role="accentOutline"] {{
    background-color: {COLORS['surface']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['accent']};
}}

QPushButton[role="accentOutline"]:hover {{
    background-color: {COLORS['accent_soft']};
}}

QPushButton[role="danger"] {{
    background-color: {COLORS['surface']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['accent']};
}}

QPushButton[role="danger"]:hover {{
    background-color: {COLORS['accent_soft']};
}}

QPushButton:disabled {{
    background-color: #E8E8E8;
    color: {COLORS['disabled']};
    border-color: #D9D9D9;
}}

QTableWidget {{
    background-color: {COLORS['surface']};
    alternate-background-color: #FAFAFA;
    color: {COLORS['text']};
    border: 1px solid {COLORS['border']};
    border-radius: 9px;
    gridline-color: #E4E4E4;
    selection-background-color: {COLORS['accent_soft']};
    selection-color: {COLORS['text']};
}}

QTableWidget::item {{
    padding: 7px;
}}

QTableWidget::item:selected {{
    background-color: {COLORS['accent_soft']};
    color: {COLORS['text']};
}}

QHeaderView::section {{
    background-color: #EAEAEA;
    color: {COLORS['text']};
    border: none;
    border-right: 1px solid #DADADA;
    border-bottom: 1px solid {COLORS['border']};
    padding: 8px;
    font-weight: 650;
}}

QListWidget {{
    background-color: {COLORS['surface']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['border']};
    border-radius: 9px;
    outline: none;
    padding: 5px;
}}

QListWidget::item {{
    padding: 8px 10px;
    border-radius: 6px;
}}

QListWidget::item:selected {{
    background-color: {COLORS['accent_soft']};
    color: {COLORS['text']};
}}

/* Saved is the visual heart of DTIV. Selected media receives the neon-red frame. */
QListWidget#savedGrid, QListWidget#collectionGrid {{
    background-color: {COLORS['background']};
    border: none;
    outline: none;
}}

QListWidget#savedGrid::item, QListWidget#collectionGrid::item {{
    background-color: {COLORS['surface']};
    color: {COLORS['text']};
    border: 1px solid #D8D8D8;
    border-radius: 11px;
    padding: 10px;
    margin: 4px;
}}

QListWidget#savedGrid::item:hover, QListWidget#collectionGrid::item:hover {{
    background-color: #FAFAFA;
    border-color: {COLORS['border_strong']};
}}

QListWidget#savedGrid::item:selected, QListWidget#collectionGrid::item:selected {{
    background-color: {COLORS['surface']};
    color: {COLORS['text']};
    border: 3px solid {COLORS['accent']};
}}

QScrollBar:vertical {{
    background: transparent;
    width: 12px;
    margin: 2px;
}}

QScrollBar::handle:vertical {{
    background: #C5C5C5;
    min-height: 30px;
    border-radius: 5px;
}}

QScrollBar::handle:vertical:hover {{
    background: #AAAAAA;
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
    height: 0px;
}}

QSplitter::handle {{
    background-color: {COLORS['border']};
    width: 1px;
}}

QToolTip {{
    background-color: #111111;
    color: #FFFFFF;
    border: none;
    padding: 6px;
}}
"""

# Saved preview/lightbox (v0.1.1)
PREVIEW_QSS = r"""
QDialog#savedPreviewDialog {
    background: #F3F3F3;
}
QWidget#previewCanvas {
    background: #FFFFFF;
    border: 1px solid #D8D8D8;
    border-radius: 12px;
}
QScrollArea#previewScroll {
    background: #F3F3F3;
    border: none;
}
QLabel#previewIdentity {
    color: #111111;
    font-size: 15px;
    font-weight: 700;
}
QLabel#previewCaption {
    color: #303030;
    background: #FFFFFF;
    border: 1px solid #E0E0E0;
    border-radius: 8px;
    padding: 10px;
}
"""

DASHBOARD_QSS = r"""
QScrollArea#dashboardScroll, QWidget#dashboardContent {
    background-color: transparent;
    border: none;
}
QFrame#versionCard {
    background-color: #FFFFFF;
    border: 1px solid #D0D0D0;
    border-radius: 12px;
}
QFrame#versionCard QLabel {
    background-color: #FFFFFF;
}
QLabel#versionHeading {
    color: #111111;
    font-size: 18px;
    font-weight: 700;
}
QLabel#versionBadge {
    background-color: #FFE3EA;
    color: #111111;
    border: 1px solid #FF1744;
    border-radius: 7px;
    padding: 4px 8px;
    font-size: 11px;
    font-weight: 700;
}
QLabel#versionBullet {
    color: #222222;
    font-size: 14px;
}
"""

DTIV_STYLESHEET += PREVIEW_QSS + DASHBOARD_QSS

# Compatibility alias for code or external notes from dev.12 and earlier.
DEV_STYLESHEET = DTIV_STYLESHEET
