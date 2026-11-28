import os
import sys
import tempfile
from pathlib import Path

# Configuración antes de importar Qt o el proyecto
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["FACTURACION_DATA"] = tempfile.mkdtemp(prefix="facturacion_test_")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from db import conexion, repositorio  # noqa: E402


@pytest.fixture(autouse=True)
def db():
    """Cada prueba usa una base de datos nueva en memoria."""
    conexion.configurar(":memory:")
    yield
    conexion.cerrar()


@pytest.fixture
def datos_demo():
    repositorio.insertar_datos_prueba()


@pytest.fixture(scope="session")
def qapp_args():
    return ["pytest"]


@pytest.fixture(autouse=True, scope="session")
def _qsettings_aislados(tmp_path_factory):
    """QSettings escribe en una carpeta temporal, no en la configuración real del usuario."""
    try:
        from PySide6.QtCore import QCoreApplication, QSettings
    except ImportError:
        yield
        return
    QCoreApplication.setOrganizationName("FacturacionPruebas")
    QCoreApplication.setApplicationName("Pruebas")
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path_factory.mktemp("qs")))
    yield
