# -*- mode: python ; coding: utf-8 -*-
# Empaquetado con PyInstaller:  pyinstaller facturacion.spec
# Resultado: dist/SistemaFacturacion/  (carpeta con el ejecutable y sus dependencias)

a = Analysis(
    ["main.py"],
    datas=[("assets", "assets")],
    hiddenimports=["ui.cliente", "ui.producto", "ui.factura", "ui.correo", "ui.emisor"],
    excludes=["tkinter", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="SistemaFacturacion",
    icon="assets/logo.png",
    console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="SistemaFacturacion")
