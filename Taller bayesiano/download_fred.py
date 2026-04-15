"""
descargar_datos_fred.py
=======================
Descarga las 6 series de FRED necesarias para el taller bayesiano
y las guarda como CSV en la carpeta ./data/

Uso:
    pip install fredapi pandas
    python descargar_datos_fred.py --api_key TU_API_KEY_AQUI

API key gratuita en: https://fred.stlouisfed.org/docs/api/api_key.html
(registro toma ~1 minuto)
"""

import argparse
import os
import pandas as pd
from fredapi import Fred

# ── Series a descargar ────────────────────────────────────────────────────────
SERIES = {
    "DRSFRMACBS":   "mora_hipotecaria",       # Delinquency rate, single-family, %
    "CSUSHPISA":    "precio_vivienda",         # Case-Shiller HPI, national, index
    "UNRATE":       "desempleo",               # Civilian unemployment rate, %
    "MORTGAGE30US": "tasa_hipotecaria_30y",    # 30-year fixed mortgage rate, %
    "FEDFUNDS":     "tasa_fed_funds",          # Effective federal funds rate, %
    "A191RL1Q225SBEA": "crecimiento_pib",      # Real GDP growth rate, % ann.
}

# Rango temporal: Q1 1991 – Q4 2023 (cubre ciclos completos + crisis 2008)
START = "1991-01-01"
END   = "2023-12-31"


def descargar(api_key: str, output_dir: str = "data"):
    os.makedirs(output_dir, exist_ok=True)
    fred = Fred(api_key=api_key)

    dfs = {}
    for serie_id, nombre in SERIES.items():
        print(f"  Descargando {serie_id} ({nombre})...", end=" ")
        s = fred.get_series(serie_id, observation_start=START, observation_end=END)
        s.name = nombre
        dfs[nombre] = s
        ruta = os.path.join(output_dir, f"{nombre}.csv")
        s.to_csv(ruta, header=True, index_label="fecha")
        print(f"✅  {len(s)} observaciones → {ruta}")

    # ── Panel combinado (trimestral, interpolando las series mensuales) ────────
    panel = pd.DataFrame(dfs)
    panel.index = pd.to_datetime(panel.index)

    # Resamplear todo a frecuencia trimestral (fin de trimestre)
    panel_q = panel.resample("QE").mean()
    panel_q.dropna(how="all", inplace=True)

    # Forward-fill gaps pequeños (max 1 trimestre)
    panel_q.ffill(limit=1, inplace=True)
    panel_q.dropna(inplace=True)

    ruta_panel = os.path.join(output_dir, "panel_trimestral.csv")
    panel_q.to_csv(ruta_panel, index_label="fecha")
    print(f"\n✅  Panel combinado: {panel_q.shape[0]} trimestres × {panel_q.shape[1]} variables")
    print(f"    Guardado en: {ruta_panel}")
    print(f"\n    Columnas: {list(panel_q.columns)}")
    print(f"    Rango:    {panel_q.index[0].date()} → {panel_q.index[-1].date()}")
    return panel_q


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Descarga datos FRED para taller bayesiano")
    parser.add_argument("--api_key", required=True, help="API key de FRED")
    parser.add_argument("--output_dir", default="data", help="Carpeta de salida (default: ./data)")
    args = parser.parse_args()

    print("\n🔽  Descargando series de FRED...\n")
    panel = descargar(args.api_key, args.output_dir)
    print("\n🎉  ¡Listo! Abre el notebook y corre la celda de carga de datos.")