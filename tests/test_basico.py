import json
import sys
from io import BytesIO
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pqrs import clasificador  # noqa: E402
from pqrs.anonimizador import anonimizar  # noqa: E402
from pqrs.pipeline import ejecutar  # noqa: E402
from pqrs.reporte import generar_excel  # noqa: E402


def falso(prompt, api_key):
    carga = json.loads(prompt.split("<pqrs>")[1].split("</pqrs>")[0])
    return json.dumps([
        {"id": d["id"], "tipo": "Queja", "secretaria": "Salud", "urgencia": "Alta",
         "resumen": "x", "ubicacion": "", "confianza": 0.9}
        for d in carga
    ])


def test_anonimiza():
    t = anonimizar("Cel 3105551234, juan@correo.com, CC 1.012.345.678")
    assert "3105551234" not in t and "juan@correo.com" not in t and "1.012.345.678" not in t


def test_pipeline_y_sla(monkeypatch):
    monkeypatch.setattr(clasificador, "_generar", falso)
    df = pd.DataFrame({"mensaje": ["No hay medicamentos. Cel 3105551234", "Otro mensaje"],
                       "fecha": ["2026-10-20", "2026-12-01"]})
    res, kpis = ejecutar(df, "mensaje", "clave-falsa", hoy=pd.Timestamp("2026-12-02"))
    assert kpis["total"] == 2
    assert not res["texto_anonimizado"].str.contains("3105551234").any()
    assert "Vencida" in set(res["estado_sla"])           # la de octubre ya venció
    assert res["puntaje_prioridad"].is_monotonic_decreasing


def test_excel(monkeypatch):
    monkeypatch.setattr(clasificador, "_generar", falso)
    df = pd.DataFrame({"mensaje": ["Hola"], "fecha": ["2026-11-30"]})
    res, _ = ejecutar(df, "mensaje", "clave-falsa", hoy=pd.Timestamp("2026-12-02"))
    hojas = pd.ExcelFile(BytesIO(generar_excel(res))).sheet_names
    assert {"Detalle", "Prioritarias", "Por_Secretaria"} <= set(hojas)