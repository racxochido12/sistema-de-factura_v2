"""Hojas de estilo (QSS) centralizadas para los temas claro y oscuro.

Se aplican una sola vez a toda la aplicación con ``QApplication.setStyleSheet``.
Los widgets no llevan estilos en línea: se diferencian con propiedades, p. ej.
``boton.setProperty("variante", "peligro")`` → ``QPushButton[variante="peligro"]``.
"""

PALETAS = {
    "claro": {
        "fondo": "#f0f4f7", "superficie": "#ffffff", "alterno": "#f5f8fc", "texto": "#263238",
        "texto_suave": "#607d8b", "borde": "#bbdefb", "acento": "#0d47a1", "foco": "#2196f3",
        "cabecera": "#0d47a1", "seleccion": "#bbdefb", "texto_seleccion": "#0d47a1",
        "deshabilitado": "#b0bec5",
    },
    "oscuro": {
        "fondo": "#1f2327", "superficie": "#2b3035", "alterno": "#323840", "texto": "#eceff1",
        "texto_suave": "#90a4ae", "borde": "#455a64", "acento": "#64b5f6", "foco": "#42a5f5",
        "cabecera": "#1565c0", "seleccion": "#1e4f86", "texto_seleccion": "#ffffff",
        "deshabilitado": "#546e7a",
    },
}

# Colores de los botones por variante: (normal, hover, presionado)
VARIANTES_BOTON = {
    "primario":  ("#1976d2", "#1565c0", "#0d47a1"),
    "exito":     ("#43a047", "#388e3c", "#2e7d32"),
    "peligro":   ("#e53935", "#d32f2f", "#b71c1c"),
    "aviso":     ("#fb8c00", "#f57c00", "#e65100"),
    "info":      ("#00acc1", "#0097a7", "#00838f"),
    "secundario": ("#8e24aa", "#7b1fa2", "#6a1b9a"),
    "neutro":    ("#78909c", "#607d8b", "#546e7a"),
}


def _qss_botones():
    reglas = []
    for nombre, (normal, hover, presionado) in VARIANTES_BOTON.items():
        reglas.append(f"""
        QPushButton[variante="{nombre}"] {{ background-color: {normal}; }}
        QPushButton[variante="{nombre}"]:hover {{ background-color: {hover}; }}
        QPushButton[variante="{nombre}"]:pressed {{ background-color: {presionado}; }}""")
    return "\n".join(reglas)


def hoja_de_estilo(tema: str) -> str:
    c = PALETAS[tema]
    return f"""
    QWidget {{ background-color: {c['fondo']}; color: {c['texto']};
               font-family: "Segoe UI", "Noto Sans", Arial; font-size: 10pt; }}
    QLabel#titulo {{ color: {c['acento']}; font-size: 18pt; font-weight: bold; }}
    QLabel#acento {{ color: {c['acento']}; font-weight: bold; }}
    QLabel#total {{ color: {c['acento']}; font-size: 13pt; font-weight: bold; }}
    QLabel#suave {{ color: {c['texto_suave']}; }}
    QFrame#separador {{ background-color: {c['acento']}; max-height: 2px; border: none; }}

    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit, QPlainTextEdit {{
        background-color: {c['superficie']}; color: {c['texto']};
        border: 1px solid {c['borde']}; border-radius: 5px; padding: 5px; min-height: 22px; }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {{
        border: 2px solid {c['foco']}; }}
    QComboBox QAbstractItemView {{ background-color: {c['superficie']};
        selection-background-color: {c['seleccion']}; selection-color: {c['texto_seleccion']}; }}

    QTableWidget {{ background-color: {c['superficie']}; alternate-background-color: {c['alterno']};
        gridline-color: {c['borde']}; border: 1px solid {c['borde']}; border-radius: 6px;
        selection-background-color: {c['seleccion']}; selection-color: {c['texto_seleccion']}; }}
    QTableWidget QWidget {{ background-color: transparent; }}
    QHeaderView::section {{ background-color: {c['cabecera']}; color: white; padding: 6px;
        border: none; font-weight: bold; }}
    QTableCornerButton::section {{ background-color: {c['cabecera']}; border: none; }}

    QPushButton {{ background-color: #1976d2; color: white; border: none; border-radius: 8px;
        padding: 9px 14px; font-weight: bold; }}
    QPushButton:hover {{ background-color: #1565c0; }}
    QPushButton:disabled {{ background-color: {c['deshabilitado']}; color: #eceff1; }}
    QPushButton[tabla="true"] {{ padding: 4px 8px; border-radius: 5px; font-weight: normal; }}
    {_qss_botones()}

    QCheckBox {{ background: transparent; }}
    QGroupBox {{ border: 1px solid {c['borde']}; border-radius: 6px; margin-top: 14px; padding-top: 8px; }}
    QGroupBox::title {{ subcontrol-origin: margin; left: 10px; color: {c['acento']}; font-weight: bold; }}
    QTextBrowser {{ background-color: {c['superficie']}; }}
    QToolTip {{ background-color: {c['superficie']}; color: {c['texto']}; border: 1px solid {c['borde']}; }}
    """
