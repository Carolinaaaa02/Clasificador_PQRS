import argparse
from datetime import datetime
from pathlib import Path

from pqrs import config
from pqrs.pipeline import cargar_archivo, detectar_columna_texto, ejecutar
from pqrs.reporte import generar_excel


def main():
    p = argparse.ArgumentParser(description="Clasificador de PQRS – Alcaldía de Funza")
    p.add_argument("--input", "-i", required=True, help="CSV o Excel con los mensajes")
    p.add_argument("--col-texto", help="Columna con el mensaje (se autodetecta)")
    args = p.parse_args()

    df = cargar_archivo(args.input, args.input)
    col = args.col_texto or detectar_columna_texto(df)
    if not col:
        p.error("No encontré la columna de texto. Usa --col-texto NOMBRE")
    print(f"{len(df)} filas cargadas. Columna de texto: {col}")

    resultado, kpis = ejecutar(
        df, col, config.GEMINI_API_KEY,
        progress_cb=lambda h, t: print(f"\r  Clasificando {h}/{t}", end="", flush=True),
    )
    print(f"\n\nTotal: {kpis['total']} | Críticas: {kpis['criticas']} | Altas: {kpis['altas']} | "
          f"Vencidas: {kpis['vencidas']} | A revisión: {kpis['pct_revision']}%")
    for sec, n in kpis["por_secretaria"].items():
        print(f"  {sec:<36}{n}")

    Path("output").mkdir(exist_ok=True)
    ruta = Path("output") / f"reporte_pqrs_{datetime.now():%Y%m%d_%H%M}.xlsx"
    ruta.write_bytes(generar_excel(resultado))
    print(f"\n✔ Reporte: {ruta}")


if __name__ == "__main__":
    main()

