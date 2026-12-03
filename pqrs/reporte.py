from io import BytesIO

import pandas as pd
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import config

COLOR_URGENCIA = {"Crítica": "F8B4B4", "Alta": "FCD9A8", "Media": "FFF2B3", "Baja": "CDEBC5"}


def _formato(ws):
    for celda in ws[1]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="1F3864")
        celda.alignment = Alignment(horizontal="center", wrap_text=True)
    ws.freeze_panes = "A2"
    if ws.max_row > 1:
        ws.auto_filter.ref = ws.dimensions
    for col in ws.columns:
        ancho = max(len(str(c.value)) if c.value is not None else 0 for c in col[:60])
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(ancho + 2, 12), 60)
    cabeceras = [c.value for c in ws[1]]
    if "urgencia" in cabeceras:
        col = cabeceras.index("urgencia") + 1
        for fila in range(2, ws.max_row + 1):
            c = ws.cell(row=fila, column=col)
            if c.value in COLOR_URGENCIA:
                c.fill = PatternFill("solid", fgColor=COLOR_URGENCIA[c.value])
                c.font = Font(bold=True)

def generar_excel(df: pd.DataFrame) -> bytes:
    buf = BytesIO()
    cruz = pd.crosstab(df["secretaria"], df["urgencia"]).reindex(columns=config.URGENCIAS, fill_value=0)
    cruz.index.name = "Secretaría"

    with pd.ExcelWriter(buf, engine="openpyxl", datetime_format="YYYY-MM-DD") as w:
        df.to_excel(w, sheet_name="Detalle", index=False)
        df[df["urgencia"].isin(["Crítica", "Alta"])].to_excel(w, sheet_name="Prioritarias", index=False)
        df[df["requiere_revision"]].to_excel(w, sheet_name="Revision_Manual", index=False)
        cruz.to_excel(w, sheet_name="Por_Secretaria")

        wb = w.book
        for nombre in ("Detalle", "Prioritarias", "Revision_Manual", "Por_Secretaria"):
            _formato(wb[nombre])

        ws = wb["Por_Secretaria"]
        grafico = BarChart()
        grafico.type, grafico.grouping, grafico.overlap = "bar", "stacked", 100
        grafico.title = "PQRS por secretaría y urgencia"
        grafico.add_data(Reference(ws, min_col=2, max_col=1 + len(config.URGENCIAS), min_row=1, max_row=1 + len(cruz)),
                         titles_from_data=True)
        grafico.set_categories(Reference(ws, min_col=1, min_row=2, max_row=1 + len(cruz)))
        grafico.height, grafico.width = 10, 20
        ws.add_chart(grafico, "H2")
    return buf.getvalue()
