"""
descargar_datos_vix.py
======================
Descarga las series FRED para el taller de predicción de VIX
y las guarda como CSV en ./data/

Uso:
    pip install fredapi pandas
    python descargar_datos_vix.py --api_key TU_API_KEY

API key gratuita en: https://fred.stlouisfed.org/docs/api/api_key.html

Nota sobre P/E ratio:
    FRED no tiene el Shiller CAPE directamente descargable por API
    en todas las cuentas. Lo incluimos manualmente desde:
    http://www.econ.yale.edu/~shiller/data.htm  (pestaña "ie_data.xls")
    o lo aproximamos con CAPE de Quandl/Nasdaq Data Link si está disponible.
    Como alternativa, el script usa T10YIE (breakeven inflación 10Y) como
    proxy de apetito de riesgo, que sí está en FRED.
"""

import argparse
import os
import pandas as pd
from fredapi import Fred

# ── Series a descargar ────────────────────────────────────────────────────────
SERIES = {
    "VIXCLS":        "vix",               # VIX (CBOE) — volatilidad implícita S&P500
    "SP500":         "sp500",             # S&P 500 nivel
    "BAMLH0A0HYM2":  "spread_hy",         # Spread High Yield OAS (bps)
    "T10Y2Y":        "spread_10y2y",      # Curva de tasas 10Y-2Y (%)
    "FEDFUNDS":      "fed_funds",         # Fed Funds Rate (%)
    "DCOILWTICO":    "petroleo_wti",      # Precio WTI (USD/barril)
    "T10YIE":        "breakeven_10y",     # Breakeven inflación 10Y — proxy de PE/riesgo
}

START = "1990-01-01"
END   = "2024-12-31"


def descargar(api_key: str, output_dir: str = "data"):
    os.makedirs(output_dir, exist_ok=True)
    fred = Fred(api_key=api_key)

    dfs = {}
    for serie_id, nombre in SERIES.items():
        print(f"  Descargando {serie_id} ({nombre})...", end=" ")
        try:
            s = fred.get_series(serie_id, observation_start=START, observation_end=END)
            s.name = nombre
            dfs[nombre] = s
            ruta = os.path.join(output_dir, f"{nombre}.csv")
            s.to_csv(ruta, header=True, index_label="fecha")
            print(f"✅  {len(s)} obs → {ruta}")
        except Exception as e:
            print(f"⚠️  Error: {e}")

    # ── Panel semanal ─────────────────────────────────────────────────────────
    panel = pd.DataFrame(dfs)
    panel.index = pd.to_datetime(panel.index)

    # Resamplear a frecuencia semanal (viernes), forward-fill máximo 4 días
    panel_w = panel.resample("W-FRI").last()
    panel_w.ffill(limit=4, inplace=True)

    # Calcular retorno semanal del S&P500
    panel_w["sp500_ret"] = panel_w["sp500"].pct_change() * 100   # en %

    # Target: VIX de la semana siguiente
    panel_w["vix_t1"] = panel_w["vix"].shift(-1)

    # Limpiar
    panel_w.dropna(inplace=True)

    ruta_panel = os.path.join(output_dir, "panel_semanal_vix.csv")
    panel_w.to_csv(ruta_panel, index_label="fecha")
    print(f"\n✅  Panel semanal: {panel_w.shape[0]} semanas × {panel_w.shape[1]} variables")
    print(f"    Guardado en:    {ruta_panel}")
    print(f"    Rango:          {panel_w.index[0].date()} → {panel_w.index[-1].date()}")
    print(f"    Columnas:       {list(panel_w.columns)}")
    return panel_w


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Descarga datos FRED para taller VIX")
    parser.add_argument("--api_key",    required=True,  help="API key de FRED")
    parser.add_argument("--output_dir", default="data", help="Carpeta de salida")
    args = parser.parse_args()

    print("\n🔽  Descargando series FRED para el taller VIX...\n")
    panel = descargar(args.api_key, args.output_dir)
    print("\n🎉  ¡Listo! Abre el notebook y corre la celda de carga de datos.")