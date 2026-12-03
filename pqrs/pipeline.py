import holidays
import numpy as np
import pandas as pd

from . import config
from .anonimizador import anonimizar
from .clasificador import clasificar

COL_TEXTO = ["mensaje", "texto", "descripcion", "descripción", "pqrs", "asunto"]


def cargar_archivo(origen, nombre: str) -> pd.DataFrame:
    nombre = nombre.lower()
    if nombre.endswith((".xlsx", ".xls")):
        return pd.read_excel(origen)
    if nombre.endswith(".csv"):
        try:
            return pd.read_csv(origen, sep=None, engine="python", encoding="utf-8-sig")
        except UnicodeDecodeError:
            if hasattr(origen, "seek"):
                origen.seek(0)
            return pd.read_csv(origen, sep=None, engine="python", encoding="latin-1")
    raise ValueError("Usa un archivo CSV o Excel (.xlsx).")

def detectar_columna_texto(df: pd.DataFrame):
    mapa = {str(c).strip().lower(): c for c in df.columns}
    for c in COL_TEXTO:
        if c in mapa:
            return mapa[c]
    return None

def preparar(df: pd.DataFrame, col_texto: str, hoy: pd.Timestamp) -> pd.DataFrame:
    base = df[df[col_texto].notna() & (df[col_texto].astype(str).str.strip() != "")].reset_index(drop=True)
    out = pd.DataFrame({"_n": range(len(base))})
    mapa = {str(c).strip().lower(): c for c in base.columns}
    out["id_pqrs"] = base[mapa["id"]].astype(str) if "id" in mapa else [f"PQRS-{i+1:04d}" for i in range(len(base))]
    if "fecha" in mapa:
        out["fecha_radicacion"] = pd.to_datetime(base[mapa["fecha"]], errors="coerce").fillna(hoy).dt.normalize()
    else:
        out["fecha_radicacion"] = hoy
    # Solo se conserva el texto anonimizado (minimización de datos)
    out["texto_anonimizado"] = base[col_texto].astype(str).map(anonimizar)
    return out

def agregar_sla(df: pd.DataFrame, hoy: pd.Timestamp) -> pd.DataFrame:
    df = df.copy()
    fechas = df["fecha_radicacion"].to_numpy().astype("datetime64[D]")
    anios = list(range(int(df["fecha_radicacion"].dt.year.min()) - 1, hoy.year + 2))
    festivos = np.array(sorted(holidays.country_holidays("CO", years=anios).keys()), dtype="datetime64[D]")

    legal = np.busday_offset(fechas, config.DIAS_LEGALES, roll="forward", holidays=festivos)
    meta = df["urgencia"].map(config.DIAS_META).fillna(8).astype(int).to_numpy()
    objetivo = np.busday_offset(fechas, meta, roll="forward", holidays=festivos)
    restantes = np.busday_count(np.datetime64(hoy.date()), legal, holidays=festivos)

    df["fecha_objetivo_interno"] = pd.to_datetime(objetivo)
    df["fecha_limite_legal"] = pd.to_datetime(legal)
    df["dias_restantes_legal"] = restantes
    df["estado_sla"] = np.select([restantes < 0, restantes <= 2], ["Vencida", "Por vencer"], "En término")
    return df

def agregar_prioridad(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    bono = df["estado_sla"].map({"Vencida": 30, "Por vencer": 20, "En término": 0})
    df["puntaje_prioridad"] = df["urgencia"].map(config.PESO_URGENCIA) + bono
    return df.sort_values(["puntaje_prioridad", "fecha_radicacion"], ascending=[False, True]).reset_index(drop=True)


def calcular_kpis(df: pd.DataFrame) -> dict:
    return {
        "total": len(df),
        "criticas": int((df["urgencia"] == "Crítica").sum()),
        "altas": int((df["urgencia"] == "Alta").sum()),
        "vencidas": int((df["estado_sla"] == "Vencida").sum()),
        "pct_revision": round(100 * df["requiere_revision"].mean(), 1),
        "por_secretaria": df["secretaria"].value_counts().to_dict(),
        "por_urgencia": {u: int((df["urgencia"] == u).sum()) for u in config.URGENCIAS},
        "por_tipo": df["tipo"].value_counts().to_dict(),
    }


def ejecutar(df_crudo: pd.DataFrame, col_texto: str, api_key: str, progress_cb=None, hoy=None):
    hoy = (hoy or pd.Timestamp.today()).normalize()
    base = preparar(df_crudo, col_texto, hoy)
    items = list(zip(base["_n"].tolist(), base["texto_anonimizado"].tolist()))

    res = clasificar(items, api_key, progress_cb)
    clas = pd.DataFrame.from_dict(res, orient="index").drop(columns=["id"])
    clas.index.name = "_n"
    df = base.merge(clas, left_on="_n", right_index=True, how="left").drop(columns=["_n"])

    df["requiere_revision"] = (df["confianza"] < config.UMBRAL_CONFIANZA) | (df["secretaria"] == config.SECRETARIA_DEFAULT)
    df = agregar_prioridad(agregar_sla(df, hoy))
    return df, calcular_kpis(df)

