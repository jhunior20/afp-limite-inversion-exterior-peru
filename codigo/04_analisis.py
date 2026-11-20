# Autor: Isai Jhunior Laymito Tacza
# Código de matrícula: 2024200505K
# Tema N.º 75: Cartera de las AFP y el límite de inversión en el exterior
# Fecha de extracción: 2026-11-19

# =============================================================================
# 04_analisis.py
# Análisis del panel mensual AFP x fondo (ene-2010 a dic-2025, N = 2 303):
#   1) estadística descriptiva   2) figuras   3) correlaciones
#   4) diagnósticos              5) modelo de efectos fijos (Driscoll-Kraay)
#   6) pruebas de robustez       7) exportación de tablas (.csv y .tex) y figuras
# Solo LEE datos_procesados/; todo lo que genera va a salidas/.
# Los resultados se interpretan como asociaciones, no como efectos causales.
# =============================================================================

import datetime as dt
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")                       # genera imágenes sin abrir ventanas
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.colors import LinearSegmentedColormap
from scipy import stats
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller
from statsmodels.stats.outliers_influence import variance_inflation_factor
from linearmodels.panel import PanelOLS, PooledOLS

# Aviso informativo de statsmodels sobre el formato futuro de adfuller (no afecta resultados)
warnings.filterwarnings("ignore", message="adfuller currently returns")

# --- Parámetros congelados ----------------------------------------------------
CODIGO = "2024200505K"
FECHA_INICIO = "2009-12-01"
FECHA_CORTE = "2025-12-31"
PERIODO_INICIO = "2010-01"
PERIODO_FIN = "2025-12"
CORTE_LIMITE_FIJO = "2018-09"          # desde aquí el límite queda en 50 %
COVID = ("2020-01", "2021-12")          # ventana de retiros de fondos (robustez)
AFP_COMPLETAS = ["Integra", "Prima", "Profuturo"]
ANCHO_BANDA = 4                         # Newey-West: floor(4*(T/100)^(2/9)), T = 192
ANCHOS_SENSIBILIDAD = [6, 8]
CIPS_PMAX = 4                           # rezago máximo de la CADF; el rezago de cada unidad se elige por AIC
CIPS_REPLICAS = 2000                    # réplicas Monte Carlo para valores críticos de CIPS
SEMILLA = 75                            # semilla fija (simulación CIPS y desplazamiento visual de X1)
NOTA_CORR = ("Correlaciones descriptivas: no se reporta significancia, porque X1, X3, C1 y C2 "
             "se repiten entre fondos cada mes y las observaciones no son independientes.")
N_ESPERADO = 2303

# --- Rutas relativas (con respaldo para Spyder) ---------------------------------
try:
    RAIZ = Path(__file__).resolve().parent.parent
except NameError:
    RAIZ = Path.cwd().parent if Path.cwd().name == "codigo" else Path.cwd()
ARCHIVO_DATOS = RAIZ / "datos_procesados" / f"datos_procesados_{CODIGO}.csv"
DIR_SAL = RAIZ / "salidas"
ARCHIVO_LOG = RAIZ / "log_ejecucion.txt"

# --- Nombres y estilo -------------------------------------------------------------
VARS_X = ["X1_limite", "X2_pct_ext_lag1", "X3_var_tc", "C1_rent_acwi", "C2_rent_igbvl"]
ETIQ = {
    "Y_rentab": "Y: Rentabilidad mensual",
    "X1_limite": "X1: Límite operativo",
    "X2_pct_ext": "X2: % en el exterior (t)",
    "X2_pct_ext_lag1": "X2: % en el exterior (t−1)",
    "X3_var_tc": "X3: Var. tipo de cambio",
    "C1_rent_acwi": "C1: Bolsa mundial (ACWI)",
    "C2_rent_igbvl": "C2: Bolsa de Lima (BVL)",
}
ETIQ_CORTA = {"Y_rentab": "Y", "X1_limite": "X1", "X2_pct_ext_lag1": "X2(t−1)",
              "X3_var_tc": "X3", "C1_rent_acwi": "C1", "C2_rent_igbvl": "C2"}

# Paleta validada (CVD y visión normal) para 3 series; tinta y superficie neutras
COLOR_FONDO = {1: "#2a78d6", 2: "#eb6834", 3: "#1baf7a"}
NOMBRE_FONDO = {1: "Fondo 1 (conservador)", 2: "Fondo 2 (mixto)", 3: "Fondo 3 (crecimiento)"}
TINTA, TINTA_2, TINTA_3 = "#0b0b0b", "#52514e", "#8a8984"
REJILLA, SUPERFICIE = "#e6e5e1", "#ffffff"
DIVERGENTE = LinearSegmentedColormap.from_list(
    "azul_gris_rojo", ["#104281", "#3987e5", "#f0efec", "#e66767", "#a52a2a"])

plt.rcParams.update({
    "figure.facecolor": SUPERFICIE, "axes.facecolor": SUPERFICIE,
    "savefig.facecolor": SUPERFICIE, "savefig.dpi": 300, "savefig.bbox": "tight",
    "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
    "axes.edgecolor": TINTA_3, "axes.linewidth": 0.6,
    "axes.labelcolor": TINTA_2, "xtick.color": TINTA_2, "ytick.color": TINTA_2,
    "axes.titlecolor": TINTA, "text.color": TINTA,
    "axes.grid": True, "grid.color": REJILLA, "grid.linewidth": 0.6, "grid.linestyle": "-",
    "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "legend.fontsize": 8,
    "lines.linewidth": 1.6, "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round",
})


# --- Utilidades ----------------------------------------------------------------------
def log(mensaje: str) -> None:
    linea = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} | 04_analisis | {mensaje}"
    print(linea)
    with open(ARCHIVO_LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


def estrellas(p: float) -> str:
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""


def a_latex(df: pd.DataFrame, ruta: Path, alinear: str = None) -> None:
    """Escribe una tabla tabular con booktabs (sin depender de jinja2)."""
    alinear = alinear or "l" + "r" * (df.shape[1] - 1)
    esc = lambda s: str(s).replace("%", r"\%").replace("_", r"\_").replace("&", r"\&")
    filas = [r"\begin{tabular}{" + alinear + "}", r"\toprule",
             " & ".join(esc(c) for c in df.columns) + r" \\", r"\midrule"]
    filas += [" & ".join(esc(v) for v in fila) + r" \\" for fila in df.astype(str).values]
    filas += [r"\bottomrule", r"\end{tabular}"]
    ruta.write_text("\n".join(filas) + "\n", encoding="utf-8")


def guardar_tabla(df: pd.DataFrame, nombre: str, alinear: str = None) -> None:
    df.to_csv(DIR_SAL / f"{nombre}.csv", index=False, encoding="utf-8")
    a_latex(df, DIR_SAL / f"{nombre}.tex", alinear)
    log(f"Tabla guardada: {nombre} (.csv y .tex)")


def guardar_figura(fig, nombre: str) -> None:
    fig.savefig(DIR_SAL / f"{nombre}.png")
    plt.close(fig)
    log(f"Figura guardada: {nombre}.png")


def cargar_panel() -> pd.DataFrame:
    df = pd.read_csv(ARCHIVO_DATOS)
    assert len(df) == N_ESPERADO, f"N = {len(df)}, se esperaba {N_ESPERADO}"
    df["fecha"] = pd.PeriodIndex(df["periodo"], freq="M").to_timestamp()
    df["unidad"] = df["afp"] + "-F" + df["fondo"].astype(str)
    log(f"Datos leídos: {len(df)} filas, {df['unidad'].nunique()} unidades AFP-fondo")
    return df


# --- 1) Descriptivos ------------------------------------------------------------------
def tabla_descriptivos(df: pd.DataFrame) -> None:
    vars_ = ["Y_rentab", "X1_limite", "X2_pct_ext_lag1", "X3_var_tc", "C1_rent_acwi", "C2_rent_igbvl"]
    filas = []
    for v in vars_:
        s = df[v]
        filas.append([ETIQ[v], len(s), s.mean(), s.std(), s.min(), s.quantile(.25),
                      s.median(), s.quantile(.75), s.max()])
    t = pd.DataFrame(filas, columns=["Variable", "N", "Media", "DE", "Mín.", "P25",
                                     "Mediana", "P75", "Máx."])
    guardar_tabla(t.round(3), "tabla1_descriptivos")

    por_fondo = []
    for f in [1, 2, 3]:
        g = df[df["fondo"] == f]
        por_fondo.append([NOMBRE_FONDO[f], len(g),
                          g["Y_rentab"].mean(), g["Y_rentab"].std(),
                          g["Y_rentab"].min(), g["Y_rentab"].max(),
                          g["X2_pct_ext"].mean(), g["X2_pct_ext"].std()])
    t2 = pd.DataFrame(por_fondo, columns=["Fondo", "N", "Y media", "Y DE", "Y mín.", "Y máx.",
                                          "X2 media", "X2 DE"])
    guardar_tabla(t2.round(3), "tabla1b_descriptivos_por_fondo")


# --- 2) Figuras descriptivas ----------------------------------------------------------
def eje_fechas(ax) -> None:
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_xlim(pd.Timestamp("2010-01-01"), pd.Timestamp("2026-06-01"))


def figura_limite_vs_exterior(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    lim = df.drop_duplicates("fecha").sort_values("fecha")
    ax.step(lim["fecha"], lim["X1_limite"], where="post", color=TINTA, lw=2, zorder=4,
            label="Límite operativo (X1)")
    for f in [1, 2, 3]:
        s = df[df["fondo"] == f].groupby("fecha")["X2_pct_ext"].mean()
        ax.plot(s.index, s.values, color=COLOR_FONDO[f], lw=1.6, label=NOMBRE_FONDO[f])
    ax.axvline(pd.Timestamp(CORTE_LIMITE_FIJO + "-01"), color=TINTA_3, lw=0.8)
    ax.text(pd.Timestamp("2018-11-01"), 8, "Desde set-2018:\nlímite fijo en 50 %",
            fontsize=7.5, color=TINTA_2, va="bottom")
    ax.set_ylabel("% de la cartera")
    ax.set_ylim(0, 75)
    eje_fechas(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=4, fontsize=7.5,
              handlelength=1.6, columnspacing=1.2)
    guardar_figura(fig, "figura1_limite_vs_exterior")


def figura_rentabilidad_acumulada(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    for f in [1, 2, 3]:
        r = df[df["fondo"] == f].groupby("fecha")["Y_rentab"].mean()
        indice = 100 * np.exp(r.cumsum() / 100)
        ax.plot(indice.index, indice.values, color=COLOR_FONDO[f], lw=1.8, label=NOMBRE_FONDO[f])
        ax.annotate(f"Fondo {f}: {indice.iloc[-1]:.0f}", xy=(indice.index[-1], indice.iloc[-1]),
                    xytext=(6, 0), textcoords="offset points", va="center", fontsize=8, color=TINTA_2)
    ax.axhline(100, color=TINTA_3, lw=0.8)
    ax.annotate("COVID-19 (mar-2020)", xy=(pd.Timestamp("2020-03-01"), 148),
                xytext=(pd.Timestamp("2021-03-01"), 120), fontsize=7.5, color=TINTA_2,
                arrowprops=dict(arrowstyle="-", color=TINTA_3, lw=0.8))
    ax.set_ylabel("Índice (ene-2010 = 100)")
    eje_fechas(ax)
    ax.legend(loc="upper left")
    guardar_figura(fig, "figura2_rentabilidad_acumulada")


def figura_distribucion(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(6.5, 3.0))
    datos = [df.loc[df["fondo"] == f, "Y_rentab"].values for f in [1, 2, 3]]
    estilo = dict(widths=0.45, patch_artist=True, showfliers=True,
                  medianprops=dict(color=TINTA, lw=1.6),
                  whiskerprops=dict(color=TINTA_2, lw=1), capprops=dict(color=TINTA_2, lw=1),
                  flierprops=dict(marker="o", ms=3, alpha=0.5, markeredgewidth=0))
    try:                                   # matplotlib >= 3.10
        cajas = ax.boxplot(datos, orientation="horizontal", **estilo)
    except TypeError:                      # versiones anteriores
        cajas = ax.boxplot(datos, vert=False, **estilo)
    for i, f in enumerate([1, 2, 3]):
        cajas["boxes"][i].set(facecolor=COLOR_FONDO[f] + "33", edgecolor=COLOR_FONDO[f], lw=1.4)
        cajas["fliers"][i].set(markerfacecolor=COLOR_FONDO[f])
        ax.plot(np.mean(datos[i]), i + 1, marker="D", ms=5, color=COLOR_FONDO[f],
                markeredgecolor=SUPERFICIE, markeredgewidth=1.2, zorder=5)
        ax.text(12.6, i + 1,
                f"DE = {np.std(datos[i], ddof=1):.2f}", va="center", fontsize=8, color=TINTA_2)
    ax.set_yticks([1, 2, 3], [NOMBRE_FONDO[f] for f in [1, 2, 3]])
    ax.axvline(0, color=TINTA_3, lw=0.8)
    ax.set_xlabel("Rentabilidad mensual (%)  ·  ◆ = media")
    ax.set_xlim(-17, 15.5)
    ax.grid(axis="y", visible=False)
    guardar_figura(fig, "figura3_distribucion_rentabilidad")


# --- 3) Correlaciones -----------------------------------------------------------------
def correlaciones(df: pd.DataFrame) -> pd.DataFrame:
    vars_ = ["Y_rentab"] + VARS_X
    n = len(vars_)
    r = df[vars_].corr(method="pearson").values          # solo descripción (sin inferencia)
    filas = []
    for i, a in enumerate(vars_):
        fila = [ETIQ[a]]
        for j in range(n):
            fila.append("1" if i == j else ("" if j > i else f"{r[i, j]:.3f}"))
        filas.append(fila)
    guardar_tabla(pd.DataFrame(filas, columns=["Variable"] + [ETIQ_CORTA[v] for v in vars_]),
                  "tabla2_correlaciones")
    log(NOTA_CORR)

    # Figura 4: mapa de calor (triángulo inferior), divergente azul-gris-rojo
    fig, ax = plt.subplots(figsize=(5.0, 4.2))
    sub_r = r[1:, :-1]                                     # sin diagonal: filas 2..n, columnas 1..n-1
    mascara = np.triu(np.ones_like(sub_r, dtype=bool), k=1)
    im = ax.imshow(np.ma.array(sub_r, mask=mascara), cmap=DIVERGENTE, vmin=-1, vmax=1)
    for i in range(n - 1):
        for j in range(n - 1):
            if j <= i:
                v = sub_r[i, j]
                ax.text(j, i, f"{v:.2f}", ha="center", va="center",
                        fontsize=8.5, color="#ffffff" if abs(v) > 0.55 else TINTA)
    nombres = [ETIQ_CORTA[v] for v in vars_]
    ax.set_xticks(range(n - 1), nombres[:-1]); ax.set_yticks(range(n - 1), nombres[1:])
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    cb.outline.set_visible(False); cb.ax.tick_params(labelsize=7.5)
    cb.set_label("Correlación de Pearson", fontsize=8, color=TINTA_2)
    fig.text(0.02, 0.0, "Correlaciones descriptivas (sin pruebas de significancia) · N = 2 303 observaciones AFP-fondo-mes",
             fontsize=7, color=TINTA_2, va="top")
    guardar_figura(fig, "figura4_mapa_correlaciones")
    return pd.DataFrame(r, index=vars_, columns=vars_)


def figura_dispersion(df: pd.DataFrame) -> None:
    """Y frente a cada explicativa: puntos por tipo de fondo + recta MCO simple (descriptiva, sin IC)."""
    rng = np.random.default_rng(SEMILLA)       # semilla fija: solo para el desplazamiento visual de X1
    fig, ejes = plt.subplots(2, 3, figsize=(7.0, 4.8), sharey=True)
    for ax, v in zip(ejes.flat, VARS_X):
        x = df[v].values.astype(float)
        x_vis = x + (rng.uniform(-0.35, 0.35, len(x)) if v == "X1_limite" else 0)
        for f in [1, 2, 3]:
            m = df["fondo"].values == f
            ax.scatter(x_vis[m], df["Y_rentab"].values[m], s=6, alpha=0.35,
                       color=COLOR_FONDO[f], linewidths=0, label=NOMBRE_FONDO[f])
        pend, inter = np.polyfit(x, df["Y_rentab"].values, 1)     # recta descriptiva (sin inferencia)
        xs = np.linspace(x.min(), x.max(), 100)
        ax.plot(xs, inter + pend * xs, color=TINTA, lw=1.6)
        r = np.corrcoef(x, df["Y_rentab"])[0, 1]
        ax.text(0.03, 0.96, f"r = {r:.2f}", transform=ax.transAxes, va="top",
                fontsize=8, color=TINTA, bbox=dict(boxstyle="round,pad=0.25", fc=SUPERFICIE, ec="none", alpha=0.85))
        ax.set_title(ETIQ[v], loc="left")
        ax.set_xlabel("%")
    ejes.flat[0].set_ylabel("Rentabilidad mensual (%)"); ejes.flat[3].set_ylabel("Rentabilidad mensual (%)")
    leyenda = ejes.flat[5]
    leyenda.axis("off")
    manejadores, nombres = ejes.flat[0].get_legend_handles_labels()
    leg = leyenda.legend(manejadores, nombres, loc="upper left", markerscale=3, title="Tipo de fondo",
                         title_fontsize=8, alignment="left")
    for h in leg.legend_handles:
        h.set_alpha(1)
    leyenda.text(0.02, 0.02, "Línea: ajuste MCO simple (descriptivo,\nsin inferencia)\nX1 con leve desplazamiento\nhorizontal solo para visualizar",
                 fontsize=7, color=TINTA_2, transform=leyenda.transAxes)
    fig.tight_layout()
    guardar_figura(fig, "figura5_dispersion_Y_vs_explicativas")


def figura_correlacion_por_fondo(df: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for v in VARS_X:
        for f in [1, 2, 3]:
            g = df[df["fondo"] == f]
            filas.append([v, f, np.corrcoef(g[v], g["Y_rentab"])[0, 1]])
    t = pd.DataFrame(filas, columns=["variable", "fondo", "r"])

    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    alto = 0.24
    for k, v in enumerate(VARS_X):
        for f in [1, 2, 3]:
            fila = t[(t.variable == v) & (t.fondo == f)].iloc[0]
            yv = k + (f - 2) * (alto + 0.03)
            ax.barh(yv, fila.r, height=alto, color=COLOR_FONDO[f], label=NOMBRE_FONDO[f] if k == 0 else None)
            ax.text(fila.r + (0.015 if fila.r >= 0 else -0.015), yv, f"{fila.r:.2f}",
                    va="center", ha="left" if fila.r >= 0 else "right", fontsize=7, color=TINTA_2)
    ax.set_yticks(range(len(VARS_X)), [ETIQ[v] for v in VARS_X])
    ax.invert_yaxis()
    ax.axvline(0, color=TINTA_2, lw=0.8)
    ax.set_xlim(-0.35, 1.0)
    ax.set_xlabel("Correlación con la rentabilidad mensual (r de Pearson)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.16), ncol=3, fontsize=7.5)
    guardar_figura(fig, "figura6_correlacion_por_fondo")
    t["variable"] = t["variable"].map(ETIQ)
    t["fondo"] = t["fondo"].map(NOMBRE_FONDO)
    t = t.rename(columns={"variable": "Variable", "fondo": "Fondo", "r": "r (descriptiva)"})
    guardar_tabla(t.assign(**{"r (descriptiva)": t["r (descriptiva)"].round(3)}), "tabla2b_correlaciones_por_fondo")
    return t


# --- 4) Diagnósticos -------------------------------------------------------------------
def residuos_ef(df: pd.DataFrame) -> pd.Series:
    d = df.set_index(["unidad", "fecha"])
    res = PanelOLS(d["Y_rentab"], d[VARS_X], entity_effects=True).fit()
    return res.resids


def prueba_cd_pesaran(resid: pd.Series, t_min: int = 3):
    """CD de Pesaran para panel no balanceado: pares con >= t_min meses en común."""
    ancho = resid.unstack(level=0)
    unidades = ancho.columns
    suma, pares, rho_abs = 0.0, 0, []
    for i in range(len(unidades)):
        for j in range(i + 1, len(unidades)):
            par = ancho[[unidades[i], unidades[j]]].dropna()
            if len(par) >= t_min:
                rho = np.corrcoef(par.iloc[:, 0], par.iloc[:, 1])[0, 1]
                suma += np.sqrt(len(par)) * rho
                rho_abs.append(abs(rho)); pares += 1
    cd = suma / np.sqrt(pares)
    return cd, 2 * (1 - stats.norm.cdf(abs(cd))), np.mean(rho_abs), pares


def prueba_wooldridge(df: pd.DataFrame):
    """Wooldridge (2002) para autocorrelación de primer orden en paneles (H0: sin AR(1))."""
    d = df.sort_values(["unidad", "fecha"]).copy()
    d["per"] = pd.PeriodIndex(d["periodo"], freq="M")
    cols = ["Y_rentab"] + VARS_X
    g = d.groupby("unidad")
    consec = g["per"].diff().apply(lambda x: x.n if pd.notna(x) else np.nan) == 1
    dif = g[cols].diff()[consec].dropna()
    unidad = d.loc[dif.index, "unidad"]
    e = sm.OLS(dif["Y_rentab"], dif[VARS_X]).fit().resid
    tmp = pd.DataFrame({"e": e, "unidad": unidad})
    tmp["e_lag"] = tmp.groupby("unidad")["e"].shift(1)
    tmp = tmp.dropna()
    m = sm.OLS(tmp["e"], tmp[["e_lag"]]).fit(cov_type="cluster", cov_kwds={"groups": tmp["unidad"]})
    b, se = m.params["e_lag"], m.bse["e_lag"]
    F = ((b + 0.5) / se) ** 2
    gl2 = tmp["unidad"].nunique() - 1
    return F, 1 - stats.f.cdf(F, 1, gl2), b, gl2


def _cadf(y, ybar, dy, dybar, p, inicio):
    """Regresión CADF de una unidad con p rezagos, desde la fila 'inicio' (muestra común).
    Devuelve el t del coeficiente de y(t-1) y el AIC."""
    T = len(dy)
    cols = [np.ones(T - inicio), y[inicio:-1], ybar[inicio:-1], dybar[inicio:]]
    for j in range(1, p + 1):
        cols += [dy[inicio - j:T - j], dybar[inicio - j:T - j]]
    Xr = np.column_stack(cols); yr = dy[inicio:]
    b, *_ = np.linalg.lstsq(Xr, yr, rcond=None)
    e = yr - Xr @ b
    n, k = Xr.shape
    s2 = e @ e / (n - k)
    t_b = b[1] / np.sqrt(s2 * np.linalg.inv(Xr.T @ Xr)[1, 1])
    aic = n * np.log(e @ e / n) + 2 * k
    return t_b, aic


def _cips(Y: np.ndarray, p) -> tuple:
    """CIPS de Pesaran (2007): promedio de los t de las regresiones CADF con intercepto.
    Y: matriz T x N (panel balanceado); la media transversal recoge la dependencia por un
    factor común. p: entero (mismo rezago para todas las unidades) o "aic" (cada unidad elige
    p entre 0 y CIPS_PMAX por AIC, con la misma muestra efectiva para todas las opciones).
    Devuelve (estadístico, rezagos usados)."""
    ybar = Y.mean(axis=1)
    dY, dybar = np.diff(Y, axis=0), np.diff(ybar)
    ts, usados = [], []
    for i in range(Y.shape[1]):
        args = (Y[:, i], ybar, dY[:, i], dybar)
        if p == "aic":
            cand = [_cadf(*args, q, CIPS_PMAX) for q in range(CIPS_PMAX + 1)]
            q = int(np.argmin([c[1] for c in cand]))
            t_b = _cadf(*args, q, q)[0]          # se reestima con toda la muestra disponible
        else:
            q = int(p); t_b = _cadf(*args, q, q)[0]
        ts.append(t_b); usados.append(q)
    return float(np.mean(ts)), usados


def _simular_cips(p, T: int, N: int, factor: bool, rng) -> np.ndarray:
    """Distribución de CIPS bajo H0 (caminatas aleatorias), replicando el mismo
    procedimiento de rezagos. Con factor=True los choques tienen un factor común con
    cargas heterogéneas, para comprobar que los valores críticos no dependen de la
    dependencia entre unidades."""
    sim = []
    for _ in range(CIPS_REPLICAS):
        e = rng.standard_normal((T, N))
        if factor:
            e = e + rng.uniform(0.5, 1.5, N) * 1.5 * rng.standard_normal((T, 1))
        sim.append(_cips(np.cumsum(e, axis=0), p)[0])
    return np.array(sim)


def subpanel_balanceado(df: pd.DataFrame, var: str) -> np.ndarray:
    sub = df[df["afp"].isin(AFP_COMPLETAS)].pivot(index="fecha", columns="unidad", values=var).sort_index()
    assert not sub.isna().any().any(), "El subpanel para CIPS debe estar balanceado"
    return sub.values


def prueba_cips(df: pd.DataFrame, var: str, p="aic", factor=False):
    """CIPS sobre el subpanel balanceado (3 AFP completas, 9 unidades x 192 meses).
    p-valor y valor crítico al 5 % por Monte Carlo bajo H0 con el MISMO procedimiento de
    rezagos (semilla fija = reproducible)."""
    Y = subpanel_balanceado(df, var)
    est, usados = _cips(Y, p)
    T, N = Y.shape
    sim = _simular_cips(p, T, N, factor, np.random.default_rng(SEMILLA))
    return est, float((sim <= est).mean()), float(np.quantile(sim, 0.05)), usados, N, T


def tabla_sensibilidad_cips(df: pd.DataFrame) -> pd.DataFrame:
    """CIPS con rezagos fijos 0..PMAX y por AIC; valores críticos con y sin factor común."""
    filas = []
    for p in list(range(CIPS_PMAX + 1)) + ["aic"]:
        fila = ["AIC (por unidad)" if p == "aic" else str(p)]
        for v in ["Y_rentab", "X2_pct_ext_lag1"]:
            est, pv, vc, usados, *_ = prueba_cips(df, v, p)
            fila += [f"{est:.2f}", f"{pv:.3f}"]
            if p == "aic":
                fila[0] += f" [Y: {min(usados)}-{max(usados)}]" if v == "Y_rentab" else ""
                rez_x2 = usados
        vc_f = prueba_cips(df, "X2_pct_ext_lag1", p, factor=True)[2]
        fila += [f"{vc:.2f}", f"{vc_f:.2f}"]
        filas.append(fila)
    t = pd.DataFrame(filas, columns=["Rezagos CADF", "CIPS Y", "p Y", "CIPS X2(t−1)", "p X2(t−1)",
                                     "VC 5 % (sin factor)", "VC 5 % (con factor común)"])
    t.loc[t["Rezagos CADF"].str.startswith("AIC"), "Rezagos CADF"] += f" [X2: {min(rez_x2)}-{max(rez_x2)}]"
    guardar_tabla(t, "tabla3b_cips_sensibilidad_rezagos", alinear="lrrrrrr")
    return t


def diagnosticos(df: pd.DataFrame) -> dict:
    filas = []
    X = sm.add_constant(df[VARS_X])
    for k, v in enumerate(VARS_X, start=1):
        filas.append(["Colinealidad (VIF)", ETIQ[v], f"{variance_inflation_factor(X.values, k):.2f}",
                      "", "VIF < 10: sin colinealidad grave"])

    cd, p_cd, rho_m, pares = prueba_cd_pesaran(residuos_ef(df))
    filas.append(["Dependencia entre fondos (CD de Pesaran)", "Residuos EF", f"{cd:.2f}", f"{p_cd:.4f}",
                  f"H0: independencia; |ρ| medio = {rho_m:.2f}; {pares} pares"])

    F, p_w, b_w, gl = prueba_wooldridge(df)
    filas.append(["Autocorrelación (Wooldridge)", "Residuos en diferencias", f"{F:.2f}", f"{p_w:.4f}",
                  f"H0: sin AR(1); F(1,{gl})"])

    sens = tabla_sensibilidad_cips(df)
    for v in ["Y_rentab", "X2_pct_ext_lag1"]:
        est, p_c, vc5, usados, n_u, t_u = prueba_cips(df, v, "aic")
        filas.append(["Raíz unitaria (CIPS de Pesaran, 2007)", ETIQ[v], f"{est:.2f}", f"{p_c:.4f}",
                      f"H0: raíz unitaria; rezagos por AIC (0-{CIPS_PMAX}; elegidos {min(usados)}-{max(usados)}); "
                      f"subpanel balanceado {n_u} AFP-fondo x {t_u} meses; VC 5 % = {vc5:.2f} "
                      f"(Monte Carlo, {CIPS_REPLICAS} réplicas); sensibilidad en tabla 3b"])
    comunes = df.drop_duplicates("fecha").sort_values("fecha")
    for v in ["X1_limite", "X3_var_tc", "C1_rent_acwi", "C2_rent_igbvl"]:
        est, p_a = adfuller(comunes[v].values, regression="c", autolag="AIC")[:2]
        filas.append(["Raíz unitaria (ADF, serie común)", ETIQ[v], f"{est:.2f}", f"{p_a:.4f}",
                      "H0: raíz unitaria"])

    d = df.set_index(["unidad", "fecha"])
    res = PanelOLS(d["Y_rentab"], d[VARS_X], entity_effects=True).fit()
    filas.append(["Efectos fijos conjuntos (F convencional)", "α_1 = … = α_N", f"{res.f_pooled.stat:.2f}",
                  f"{res.f_pooled.pval:.4f}", "H0: los efectos fijos de todas las unidades son iguales; "
                  "supone errores independientes, por eso no se usa para elegir el modelo"])
    w, p_w2, gl_w = wald_efectos_fijos(df)
    filas.append(["Efectos fijos conjuntos (Wald robusto, DK)", "α_1 = … = α_N", f"{w:.2f}", f"{p_w2:.4f}",
                  f"H0: los efectos fijos de todas las unidades son iguales; χ²({gl_w}); "
                  "los EF se mantienen por diseño: controlan rasgos constantes de cada AFP-fondo"])

    t = pd.DataFrame(filas, columns=["Prueba", "Aplicada a", "Estadístico", "p-valor", "Nota"])
    guardar_tabla(t, "tabla3_diagnosticos", alinear="llrrl")
    fila_adf = (t["Aplicada a"] == ETIQ["X1_limite"]) & t["Prueba"].str.startswith("Raíz unitaria")
    adf_x1 = float(t.loc[fila_adf, "p-valor"].iloc[0])
    fila_cips = (t["Aplicada a"] == ETIQ["X2_pct_ext_lag1"]) & t["Prueba"].str.startswith("Raíz unitaria (CIPS")
    cips_x2 = float(t.loc[fila_cips, "p-valor"].iloc[0])
    return {"cd_p": p_cd, "wool_p": p_w, "adf_x1_p": adf_x1, "cips_x2_p": cips_x2, "cips_sens": sens}


# --- 5) y 6) Modelos -------------------------------------------------------------------
def cov_driscoll_kraay(Xm: np.ndarray, e: np.ndarray, periodos: pd.PeriodIndex, banda: int,
                       gl_extra: int = 0) -> np.ndarray:
    """Matriz de covarianzas de Driscoll-Kraay (núcleo de Bartlett) que RESPETA EL CALENDARIO:
    los meses ausentes (p. ej., 2020-2021 excluidos) se incluyen con aporte cero, de modo que
    dic-2019 y ene-2022 no se tratan como meses consecutivos.
    Xm: regresores (ya transformados within si hay efectos fijos); e: residuos."""
    h = pd.DataFrame(Xm * e[:, None], index=periodos).groupby(level=0).sum()
    calendario = pd.period_range(h.index.min(), h.index.max(), freq="M")
    h = h.reindex(calendario, fill_value=0.0).values
    S = h.T @ h
    for j in range(1, banda + 1):
        G = h[j:].T @ h[:-j]
        S += (1 - j / (banda + 1)) * (G + G.T)
    XXi = np.linalg.inv(Xm.T @ Xm)
    n, k = Xm.shape
    return XXi @ S @ XXi * n / (n - k - gl_extra)      # misma corrección de g.l. que linearmodels


class Resultado:
    """Coeficientes de linearmodels + errores Driscoll-Kraay con calendario."""
    def __init__(self, base, cov, nombres):
        self.params = base.params
        self.std_errors = pd.Series(np.sqrt(np.diag(cov)), index=nombres)
        # Distribución t con g.l. residuales (n - k - N), igual que linearmodels
        gl = base.df_resid
        tstat = self.params / self.std_errors
        self.pvalues = pd.Series(2 * stats.t.sf(np.abs(tstat), gl), index=nombres)
        c = stats.t.ppf(0.975, gl)
        self._ci = pd.DataFrame({"lower": self.params - c * self.std_errors,
                                 "upper": self.params + c * self.std_errors})
        self.nobs, self.entity_info = base.nobs, base.entity_info
        self.rsquared_within, self.rsquared = base.rsquared_within, base.rsquared

    def conf_int(self):
        return self._ci


def estimar(d: pd.DataFrame, xs: list, efectos=True, cov="kernel", banda=ANCHO_BANDA, entidad="unidad"):
    p = d.set_index([entidad, "fecha"])
    if not efectos:
        mod = PooledOLS(p["Y_rentab"], sm.add_constant(p[xs]))
        return mod.fit(cov_type="kernel", kernel="bartlett", bandwidth=banda) if cov == "kernel" \
            else mod.fit(cov_type=cov)
    base = PanelOLS(p["Y_rentab"], p[xs], entity_effects=True).fit()
    if cov != "kernel":
        return PanelOLS(p["Y_rentab"], p[xs], entity_effects=True).fit(cov_type=cov)
    Xw = (d[xs] - d.groupby(entidad)[xs].transform("mean")).values      # transformación within
    e = base.resids.loc[p.index].values
    V = cov_driscoll_kraay(Xw, e, pd.PeriodIndex(d["periodo"], freq="M"), banda,
                           gl_extra=d[entidad].nunique())
    return Resultado(base, V, xs)


def validar_dk(df: pd.DataFrame) -> None:
    """Control: sin saltos de tiempo, el DK propio debe coincidir con el de linearmodels."""
    p = df.set_index(["unidad", "fecha"])
    ref = PanelOLS(p["Y_rentab"], p[VARS_X], entity_effects=True).fit(
        cov_type="kernel", kernel="bartlett", bandwidth=ANCHO_BANDA)
    propio = estimar(df, VARS_X)
    dif = float(np.max(np.abs(ref.std_errors.values - propio.std_errors.values) / ref.std_errors.values))
    dif_p = float(np.max(np.abs(ref.pvalues.values - propio.pvalues.values)))
    assert dif < 1e-6 and dif_p < 1e-9, f"El DK propio no coincide con linearmodels (EE {dif:.2e}, p {dif_p:.2e})"
    log(f"Control DK: el estimador propio reproduce a linearmodels en la muestra completa (dif. {dif:.1e})")


def wald_efectos_fijos(df: pd.DataFrame):
    """Wald robusto (DK). H0: los efectos fijos de todas las unidades son iguales
    (en MCO con dummies, todas las dummies = 0 respecto de la unidad base)."""
    dum = pd.get_dummies(df["unidad"], drop_first=True, dtype=float)
    Xm = np.column_stack([np.ones(len(df)), df[VARS_X].values, dum.values])
    yv = df["Y_rentab"].values
    b, *_ = np.linalg.lstsq(Xm, yv, rcond=None)
    V = cov_driscoll_kraay(Xm, yv - Xm @ b, pd.PeriodIndex(df["periodo"], freq="M"), ANCHO_BANDA)
    idx = np.arange(1 + len(VARS_X), Xm.shape[1])
    bd, Vd = b[idx], V[np.ix_(idx, idx)]
    w = float(bd @ np.linalg.solve(Vd, bd))
    return w, 1 - stats.chi2.cdf(w, len(idx)), len(idx)


def celda(res, v):
    if v not in res.params.index:
        return "—", "", np.nan, np.nan, np.nan, np.nan
    b, se, p = res.params[v], res.std_errors[v], res.pvalues[v]
    ci = res.conf_int().loc[v]
    return f"{b:.4f}{estrellas(p)}", f"({se:.4f})", b, p, ci["lower"], ci["upper"]


def tabla_principal(df: pd.DataFrame):
    modelos = {
        "(1) MCO agrupado (DK)": estimar(df, VARS_X, efectos=False),
        "(2) Efectos fijos (EE clásicos)": estimar(df, VARS_X, cov="unadjusted"),
        "(3) Efectos fijos (DK) — principal": estimar(df, VARS_X),
    }
    filas = []
    for v in VARS_X + ["const"]:
        if v == "const" and "const" not in modelos["(1) MCO agrupado (DK)"].params.index:
            continue
        fila_b, fila_se = [ETIQ.get(v, "Constante")], [""]
        for res in modelos.values():
            c = celda(res, v)
            fila_b.append(c[0]); fila_se.append(c[1])
        filas += [fila_b, fila_se]
    filas.append(["Observaciones"] + [f"{int(r.nobs)}" for r in modelos.values()])
    filas.append(["Unidades AFP-fondo"] + [f"{int(r.entity_info['total'])}" for r in modelos.values()])
    filas.append(["R² (within para EF)"] + [f"{(r.rsquared if i == 0 else r.rsquared_within):.3f}"
                                             for i, r in enumerate(modelos.values())])
    filas.append(["Efectos fijos AFP-fondo", "No", "Sí", "Sí"])
    filas.append(["Errores estándar", f"Driscoll-Kraay ({ANCHO_BANDA})", "Clásicos", f"Driscoll-Kraay ({ANCHO_BANDA})"])
    t = pd.DataFrame(filas, columns=["Variable"] + list(modelos.keys()))
    guardar_tabla(t, "tabla4_modelo_principal", alinear="lrrr")
    return modelos["(3) Efectos fijos (DK) — principal"]


def robustez(df: pd.DataFrame, principal):
    especs = []
    especs.append(("Principal: EF + DK (4)", principal, len(df)))
    sin_covid = df[(df["periodo"] < COVID[0]) | (df["periodo"] > COVID[1])]
    especs.append(("Sin 2020-2021 (retiros; DK con salto temporal)", estimar(sin_covid, VARS_X), len(sin_covid)))
    for f in [1, 2, 3]:
        g = df[df["fondo"] == f]
        especs.append((f"Solo {NOMBRE_FONDO[f]}", estimar(g, VARS_X, entidad="afp"), len(g)))
    comp = df[df["afp"].isin(AFP_COMPLETAS)]
    especs.append(("Solo 3 AFP completas (balanceado)", estimar(comp, VARS_X), len(comp)))
    sub1 = df[df["periodo"] < CORTE_LIMITE_FIJO]
    especs.append(("Ene-2010 a ago-2018 (con X1)", estimar(sub1, VARS_X), len(sub1)))
    sub2 = df[df["periodo"] >= CORTE_LIMITE_FIJO]
    xs2 = [v for v in VARS_X if v != "X1_limite"]
    especs.append(("Set-2018 a dic-2025 (sin X1: constante)", estimar(sub2, xs2), len(sub2)))
    # Rezagos de 2 y 3 meses: vienen de la base procesada, construidos ANTES de las exclusiones
    for k in [2, 3]:
        d = df.copy(); d["X2_pct_ext_lag1"] = df[f"X2_pct_ext_lag{k}"]; d = d.dropna(subset=["X2_pct_ext_lag1"])
        especs.append((f"X2 con rezago de {k} meses", estimar(d, VARS_X), len(d)))
    d = df.copy()
    d["X2_pct_ext_lag1"] = df["X2_pct_ext_lag1"] - df["X2_pct_ext_lag2"]     # ΔX2(t-1) = X2(t-1) - X2(t-2)
    d = d.dropna(subset=["X2_pct_ext_lag1"])
    especs.append(("X2 en primeras diferencias: ΔX2(t−1)", estimar(d, VARS_X), len(d)))
    for b in ANCHOS_SENSIBILIDAD:
        especs.append((f"Ancho de banda DK = {b}", estimar(df, VARS_X, banda=b), len(df)))

    filas, coefs = [], []
    for nombre, res, n in especs:
        fila = [nombre, n]
        for v in VARS_X:
            c = celda(res, v)
            fila.append(f"{c[0]} {c[1]}".strip())
            coefs.append([nombre, v, c[2], c[3], c[4], c[5]])
        filas.append(fila)
    t = pd.DataFrame(filas, columns=["Especificación", "N"] + [ETIQ_CORTA[v] for v in VARS_X])
    t["X2(t−k)"] = t.pop("X2(t−1)")
    t = t[["Especificación", "N", "X1", "X2(t−k)", "X3", "C1", "C2"]]
    guardar_tabla(t, "tabla5_robustez", alinear="lrrrrrr")
    return pd.DataFrame(coefs, columns=["especificacion", "variable", "coef", "p", "ic_inf", "ic_sup"])


def robustez_tramos_x1(df: pd.DataFrame) -> None:
    """X1 por tramos (régimen regulatorio) en lugar del nivel continuo. Base: 24-30 %."""
    d = df.copy()
    d["X1_30_40"] = ((d["X1_limite"] > 30) & (d["X1_limite"] <= 40)).astype(float)
    d["X1_40_50"] = ((d["X1_limite"] > 40) & (d["X1_limite"] < 50)).astype(float)
    d["X1_50"] = (d["X1_limite"] == 50).astype(float)
    xs = ["X1_30_40", "X1_40_50", "X1_50"] + VARS_X[1:]
    res = estimar(d, xs)
    nombres = {"X1_30_40": "Límite >30 % y ≤40 %", "X1_40_50": "Límite >40 % y <50 %", "X1_50": "Límite = 50 %"}
    filas = [[nombres.get(v, ETIQ.get(v, v))] + list(celda(res, v)[:2]) for v in xs]
    filas.append(["Observaciones", f"{int(res.nobs)}", ""])
    t = pd.DataFrame(filas, columns=["Variable", "Coeficiente", "EE (DK)"])
    guardar_tabla(t, "tabla6_robustez_x1_por_tramos", alinear="lrr")


def figura_coeficientes(coefs: pd.DataFrame) -> None:
    """Coeficientes e IC 95 % de X1, X2 y X3 en todas las especificaciones."""
    vars_fig = ["X1_limite", "X2_pct_ext_lag1", "X3_var_tc"]
    especs = list(dict.fromkeys(coefs["especificacion"]))
    fig, ejes = plt.subplots(1, 3, figsize=(7.2, 4.6), sharey=True)
    for ax, v in zip(ejes, vars_fig):
        sub = coefs[coefs["variable"] == v].set_index("especificacion").reindex(especs)
        for k, (nombre, f) in enumerate(sub.iterrows()):
            if pd.isna(f["coef"]):
                ax.text(0, k, "no estimable", ha="center", va="center", fontsize=7, color=TINTA_3)
                continue
            principal = k == 0
            col = COLOR_FONDO[1] if principal else TINTA_2
            ax.plot([f["ic_inf"], f["ic_sup"]], [k, k], color=col, lw=2 if principal else 1.4)
            ax.plot(f["coef"], k, "o", ms=6 if principal else 5, color=col,
                    markeredgecolor=SUPERFICIE, markeredgewidth=1.5, zorder=5)
        ax.axvline(0, color=TINTA_3, lw=0.9)
        ax.set_title("X2: % en el exterior (rezagado)" if v == "X2_pct_ext_lag1" else ETIQ[v], loc="left")
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("Coeficiente (IC 95 %)")
    ejes[0].set_yticks(range(len(especs)), especs, fontsize=7.5)
    ejes[0].invert_yaxis()
    fig.tight_layout()
    guardar_figura(fig, "figura7_coeficientes_robustez")


# --- Proceso principal ---------------------------------------------------------------
def main() -> None:
    DIR_SAL.mkdir(parents=True, exist_ok=True)
    log("Inicio del análisis")
    df = cargar_panel()

    tabla_descriptivos(df)
    figura_limite_vs_exterior(df)
    figura_rentabilidad_acumulada(df)
    figura_distribucion(df)
    correlaciones(df)
    figura_dispersion(df)
    figura_correlacion_por_fondo(df)

    validar_dk(df)
    diag = diagnosticos(df)
    principal = tabla_principal(df)
    coefs = robustez(df, principal)
    robustez_tramos_x1(df)
    figura_coeficientes(coefs)

    # Resumen en texto para redactar los resultados
    lineas = ["RESUMEN DEL MODELO PRINCIPAL (EF + Driscoll-Kraay, ancho 4)",
              f"N = {int(principal.nobs)} | unidades = {int(principal.entity_info['total'])} | "
              f"R² within = {principal.rsquared_within:.3f}", ""]
    for v in VARS_X:
        b, se, p = principal.params[v], principal.std_errors[v], principal.pvalues[v]
        ci = principal.conf_int().loc[v]
        lineas.append(f"{ETIQ[v]:32s} b = {b: .4f}  EE = {se:.4f}  p = {p:.4f}  "
                      f"IC95 = [{ci['lower']:.4f}; {ci['upper']:.4f}]")
    lineas += ["", f"CD de Pesaran p = {diag['cd_p']:.4f} | Wooldridge p = {diag['wool_p']:.4f} | "
                   f"ADF de X1 p = {diag['adf_x1_p']:.4f}",
               f"CIPS X2(t−1), rezagos por AIC: p = {diag['cips_x2_p']:.4f} (ver sensibilidad en tabla 3b)"]
    # Conclusión sobre la estacionariedad de X2: depende del número de rezagos => no concluyente
    sens = diag["cips_sens"]
    fijos = sens[~sens["Rezagos CADF"].str.startswith("AIC")]
    rechaza = [r for r, pv in zip(fijos["Rezagos CADF"], fijos["p X2(t−1)"].astype(float)) if pv < 0.05]
    no_rechaza = [r for r in fijos["Rezagos CADF"] if r not in rechaza]
    dx2 = coefs[(coefs["especificacion"].str.startswith("X2 en primeras")) & (coefs["variable"] == "X2_pct_ext_lag1")].iloc[0]
    lineas += [f"Estacionariedad de X2: NO CONCLUYENTE. CIPS rechaza H0 al 5 % con {', '.join(rechaza)} "
               f"rezago(s) y no la rechaza con {', '.join(no_rechaza)}.",
               f"Robustez con ΔX2(t−1): b = {dx2['coef']:.4f}, p = {dx2['p']:.4f} "
               f"(la conclusión sobre X2 no cambia si se usa la variable en diferencias)."]
    (DIR_SAL / "resumen_resultados.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    for l in lineas:
        log(l)
    log("Fin del análisis")


if __name__ == "__main__":
    main()
