"""Dashboard de la mesa de servicio de TI: comunicación de los resultados del EDA de la Tarea 3.

Curso Programación para el Análisis de Datos (203008069), UNAD.
Ejecución local: streamlit run app.py
"""

from pathlib import Path
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

# ---------------------------------------------------------------------------
# Configuración general
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Mesa de servicio de TI | Dashboard",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Colores neutros (semitransparentes) para que tarjetas y gráficas se lean igual en tema claro y oscuro
TEMA = {"superficie": "rgba(127,127,127,0.07)", "borde": "rgba(127,127,127,0.28)", "texto2": "inherit; opacity: .78",
        "titulo": "#257de0", "aviso": "rgba(242,166,0,0.14)", "aviso_texto": "inherit", "linea": "rgba(0,0,0,0)"}

BASE = Path(__file__).parent
RUTA_DATOS = BASE / "data" / "tickets_mesa_servicio.csv"
RUTA_NARRATIVA = BASE / "narrativa.md"
URL_REPOSITORIO = "https://github.com/jdcocuyb/dashboard-mesa-servicio-ti"

# Paleta categórica validada para daltonismo (orden fijo; el color sigue a la entidad, no al rango)
AZUL, NARANJA, AGUAMARINA, AMARILLO = "#257de0", "#f47230", "#00b894", "#f2a600"
GRIS_TEXTO, GRIS_GRILLA, ROJO_REF = "#8a8f98", "rgba(127,127,127,0.22)", "#dc3c3d"
COLOR_MEDIO = {"Remoto": AZUL, "Presencial": NARANJA}
COLOR_CANAL = {"Portal de autoservicio": AZUL, "Teléfono": NARANJA,
               "Correo electrónico": AGUAMARINA, "Formulario": AMARILLO}

# Equivalencias en lenguaje común para las etiquetas del export de GLPI
CANAL = {"helpdesk": "Portal de autoservicio", "Phone": "Teléfono", "E-Mail": "Correo electrónico",
         "Formcreator": "Formulario", "Written": "Otro", "Other": "Otro"}
MEDIO = {"Remoto": "Remoto", "Onsite": "Presencial"}
CATEGORIA = {"Ingreso Colaboradores  (ONBOARDING)": "Ingreso de colaboradores",
             "RETIRO OFFBOARDING": "Retiro de colaboradores",
             "Servicios Claro": "Servicios del operador móvil"}
PRIORIDAD = {"Alta": "Alta", "Mediana": "Mediana"}

REF_GENERAL, REF_INGRESO = 72, 120          # Tiempos de referencia de la Tarea 3 (horas)
MIN_HORAS = 1 / 60                          # Piso de 1 minuto para las escalas logarítmicas
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

# Marcas legibles para un eje de tiempo en escala logarítmica
TICKS_HORAS = [MIN_HORAS, 10 / 60, 1, 8, 24, 72, 168, 720, 2160, 8760]
TICKS_TEXTO = ["1 min", "10 min", "1 h", "8 h", "1 día", "3 días", "1 semana", "1 mes", "3 meses", "1 año"]


# ---------------------------------------------------------------------------
# Formato en español
# ---------------------------------------------------------------------------
def num(valor, dec=0):
    """Número con punto de miles y coma decimal."""
    texto = f"{valor:,.{dec}f}"
    return texto.replace(",", " ").replace(".", ",").replace(" ", ".")


def duracion(horas):
    """Horas expresadas en la unidad más natural para un lector no técnico."""
    if pd.isna(horas):
        return "—"
    if horas < 1:
        return f"{num(horas * 60)} min"
    if horas < 48:
        return f"{num(horas, 1)} h"
    return f"{num(horas / 24, 1)} días"


def mes_texto(mes):
    anio, numero = mes.split("-")
    return f"{MESES[int(numero) - 1]} {anio}"


# ---------------------------------------------------------------------------
# Datos y narrativa
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Cargando los tickets…")
def cargar_datos(ruta):
    df = pd.read_csv(ruta, parse_dates=["fecha_apertura"])
    df["canal"] = df["fuente"].map(CANAL).fillna("Otro")
    df["medio"] = df["medio_atencion"].map(MEDIO).fillna("Sin registro")
    df["categoria"] = df["categoria_n1"].replace(CATEGORIA).fillna("Sin categoría")
    pequenas = df["categoria"].value_counts().loc[lambda s: s < 50].index
    df["categoria"] = df["categoria"].where(~df["categoria"].isin(pequenas), "Otras")
    df["prioridad_txt"] = df["prioridad"].map(PRIORIDAD).fillna("Baja y otras")
    df["registro"] = df["autor_es_tecnico"].map({1: "Registrado por el técnico que lo resolvió",
                                                 0: "Registrado por otra persona"})
    df["mes"] = df["fecha_apertura"].dt.strftime("%Y-%m")   # Texto AAAA-MM: valor estable para el control deslizante
    df["hora"] = df["fecha_apertura"].dt.hour
    df["referencia_h"] = np.where(df["categoria"] == "Ingreso de colaboradores", REF_INGRESO, REF_GENERAL)
    df["a_tiempo"] = df["horas_solucion"] <= df["referencia_h"]    # Sin solución registrada cuenta como fuera de tiempo
    return df


def cargar_narrativa(ruta):
    """Lee narrativa.md: cada sección empieza con '## clave'. Los comentarios HTML se descartan.
    Sin caché: el archivo es pequeño y así cualquier cambio en el repositorio se refleja de inmediato."""
    if not ruta.exists():
        return {}
    texto = re.sub(r"<!--.*?-->", "", ruta.read_text(encoding="utf-8"), flags=re.S)
    partes = re.split(r"^##\s+(\w+)\s*$", texto, flags=re.M)
    return {clave: cuerpo.strip() for clave, cuerpo in zip(partes[1::2], partes[2::2])}


# ---------------------------------------------------------------------------
# Estilos
# ---------------------------------------------------------------------------
st.html(("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
  html, body, .stApp, .stMarkdown p, .stMarkdown li, h1, h2, h3, label, input, button p,
  [data-testid="stMetricValue"], [data-testid="stMetricLabel"] p { font-family: 'Inter', sans-serif; }
  .stApp h1, .stApp h2, .stApp h3, .stApp h4 { font-family: 'Inter', sans-serif !important; letter-spacing: -0.01em; }
  .block-container { padding-top: 3.2rem; padding-bottom: 3rem; max-width: 1320px; }
  .hero { background: linear-gradient(120deg, #0e3d7e 0%, #1b64be 55%, #257de0 100%);
          color: #fff; border-radius: 16px; padding: 28px 32px; margin-bottom: 18px; }
  .hero .etiqueta { font-size: .78rem; letter-spacing: .08em; text-transform: uppercase; opacity: .85; }
  .hero h1 { color: #fff; font-size: 1.9rem; font-weight: 700; margin: 6px 0 8px 0; padding: 0; }
  .hero p { margin: 0; font-size: 1rem; opacity: .92; max-width: 860px; line-height: 1.5; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 4px 0 14px 0; }
  .chip { background: #e8f1fc; color: #0f4a96; border-radius: 999px; padding: 3px 11px; font-size: .8rem; }
  .chip.neutro { background: #eef0f3; color: #4a4a4a; }
  [data-testid="stMetric"] { background: __SUP__; border-radius: 12px; }
  [data-testid="stMetricLabel"] p { font-size: .82rem; color: __TX2__; }
  [data-testid="stMetricValue"] { font-size: 1.65rem; font-weight: 600; }
  .tarjeta { background: __SUP__; border: 1px solid __BOR__; border-radius: 14px; padding: 20px 24px; margin-bottom: 14px; }
  .tarjeta h3 { margin-top: 0; font-size: 1.1rem; color: __TIT__; }
  .pregunta { display: inline-block; background: #257de0; color: #fff; border-radius: 8px;
              font-size: .75rem; font-weight: 600; padding: 2px 9px; margin-bottom: 8px; }
  .pendiente { background: __AVI__; border: 1px dashed #f2a600; border-radius: 12px;
               padding: 14px 18px; color: __AVT__; font-size: .92rem; margin-bottom: 14px; }
  .nota-hallazgos { border-left: 4px solid #257de0; background: __SUP__; border-radius: 8px;
                    padding: 10px 16px; margin: 4px 0 14px 0; font-size: .9rem; }
  .lectura { color: __TX2__; font-size: .88rem; margin: -6px 0 18px 0; }
  .veredicto { border-left: 5px solid #257de0; background: __SUP__; border-radius: 10px;
               padding: 16px 20px; margin: 10px 0 16px 0; font-size: 1.02rem; line-height: 1.55; }
  .pie { color: __TX2__; font-size: .8rem; border-top: 1px solid __BOR__; padding-top: 12px; margin-top: 28px; }
  section[data-testid="stSidebar"] { border-right: 1px solid __BOR__; }
</style>
""").replace("__SUP__", TEMA["superficie"]).replace("__BOR__", TEMA["borde"])
        .replace("__TX2__", TEMA["texto2"]).replace("__TIT__", TEMA["titulo"])
        .replace("__AVI__", TEMA["aviso"]).replace("__AVT__", TEMA["aviso_texto"]))


# ---------------------------------------------------------------------------
# Estilo común de las gráficas
# ---------------------------------------------------------------------------
CONFIG_PLOTLY = {"displaylogo": False, "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"]}


def estilo(fig, titulo, alto=420, leyenda=True):
    fig.update_layout(
        title={"text": titulo, "x": 0, "xanchor": "left", "y": 0.985, "yanchor": "top", "font": {"size": 16}},
        height=alto, margin={"l": 10, "r": 20, "t": 84 if leyenda else 56, "b": 10},
        separators=",.", hoverlabel={"font_size": 13},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.01, "xanchor": "left", "x": 0, "title": None},
        showlegend=leyenda, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font={"family": "Inter, sans-serif"},
    )
    fig.update_xaxes(gridcolor=GRIS_GRILLA, zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor=GRIS_GRILLA, zeroline=False, automargin=True)
    return fig


def eje_tiempo(fig, eje="y", titulo="Tiempo hasta la solución", maximo=15000):
    # En un eje logarítmico de Plotly el rango se expresa en log10: de 1 minuto a algo más de 1 año
    ajuste = {"type": "log", "tickvals": TICKS_HORAS, "ticktext": TICKS_TEXTO, "title": titulo,
              "range": [np.log10(MIN_HORAS) - 0.15, np.log10(maximo)]}
    (fig.update_yaxes if eje == "y" else fig.update_xaxes)(**ajuste)
    return fig


def eje_meses(fig, fechas):
    """Marcas del eje temporal cada dos meses con nombres en español."""
    fechas = sorted(pd.to_datetime(pd.Series(fechas)).unique())
    marcas = fechas[::2]
    fig.update_xaxes(tickvals=marcas, ticktext=[f"{MESES[f.month - 1]}<br>{f.year}" if i == 0 or f.month <= 2
                                                 else MESES[f.month - 1] for i, f in enumerate(marcas)])
    return fig


def mostrar(fig):
    st.plotly_chart(fig, width="stretch", config=CONFIG_PLOTLY, theme="streamlit")  # El tema de Streamlit ajusta textos y fondos al modo claro u oscuro


def sin_datos(n_min=1, d=None):
    if d is None or len(d) < n_min:
        st.info("No hay suficientes tickets con los filtros actuales para construir esta gráfica.")
        return True
    return False


# ---------------------------------------------------------------------------
# Gráficas (las mismas de la Tarea 3, Parte 3, ahora interactivas)
# ---------------------------------------------------------------------------
def g_categorias(d):
    """Tarea 3, gráfico 3.1: volumen de tickets por categoría."""
    conteo = d["categoria"].value_counts()
    top = conteo.head(10)
    if len(conteo) > 10:
        top["Otras categorías"] = conteo.iloc[10:].sum()
    top = top[::-1]
    pct = top / top.sum() * 100
    fig = go.Figure(go.Bar(
        x=top.values, y=top.index, orientation="h", marker={"color": AZUL, "cornerradius": 4},
        text=[f"{num(v)} ({num(p, 1)} %)" for v, p in zip(top.values, pct)], textposition="outside",
        textfont={"size": 12}, cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:,.0f} tickets<extra></extra>",
    ))
    fig.update_xaxes(title="Número de tickets", range=[0, top.max() * 1.38], tickformat=",.0f")
    return estilo(fig, "¿Qué tipo de solicitudes llegan a la mesa de servicio?", alto=460, leyenda=False)


def resumen_caja(serie):
    q1, med, q3 = serie.quantile([0.25, 0.5, 0.75])
    iqr = q3 - q1
    inferior = serie[serie >= q1 - 1.5 * iqr].min()
    superior = serie[serie <= q3 + 1.5 * iqr].max()
    return q1, med, q3, inferior, superior


def g_caja_medio(d):
    """Tarea 3, gráfico 3.2: distribución del tiempo de solución por medio de atención.
    Las cajas se calculan aquí (cuartiles y bigotes de 1,5 IQR) para no enviar decenas de miles de puntos al navegador."""
    fig = go.Figure()
    for medio in ["Remoto", "Presencial"]:
        serie = d.loc[d["medio"] == medio, "horas_solucion"].dropna().clip(lower=MIN_HORAS)
        if len(serie) < 5:
            continue
        q1, med, q3, inf, sup = resumen_caja(serie)
        fig.add_trace(go.Box(
            x=[medio], q1=[q1], median=[med], q3=[q3], lowerfence=[inf], upperfence=[sup],
            name=medio, marker_color=COLOR_MEDIO[medio], fillcolor=COLOR_MEDIO[medio] + "55",
            line={"width": 2.5, "color": COLOR_MEDIO[medio]}, width=0.45, boxpoints=False,
            hovertemplate=(f"<b>{medio}</b><br>{num(len(serie))} tickets<br>"
                           f"La mitad se resuelve en menos de {duracion(med)}<br>"
                           f"El 25 % más rápido: menos de {duracion(q1)}<br>"
                           f"El 25 % más lento: más de {duracion(q3)}<extra></extra>"),
        ))
    fig.add_hline(y=REF_GENERAL, line={"color": ROJO_REF, "dash": "dash", "width": 2},
                  annotation_text="Tiempo de referencia: 3 días", annotation_position="top right",
                  annotation_font_color=ROJO_REF)
    eje_tiempo(fig, maximo=2500)
    fig.update_xaxes(title="Forma de atención")
    return estilo(fig, "¿Cuánto tarda la solución según la forma de atención?", leyenda=False)


def g_mediana_categoria_medio(d):
    """Tarea 3, gráfico 3.8: tiempo típico por categoría y medio de atención."""
    base = d[d["medio"].isin(["Remoto", "Presencial"])].dropna(subset=["horas_solucion"])
    top = base["categoria"].value_counts().head(8).index
    base = base[base["categoria"].isin(top)]
    tabla = base.groupby(["categoria", "medio"])["horas_solucion"].agg(["median", "size"]).reset_index()
    orden = base.groupby("categoria")["horas_solucion"].median().sort_values().index.tolist()
    fig = go.Figure()
    for medio in ["Remoto", "Presencial"]:
        parte = tabla[tabla["medio"] == medio].set_index("categoria").reindex(orden)
        fig.add_trace(go.Bar(
            x=orden, y=parte["median"].clip(lower=MIN_HORAS), name=medio,
            marker={"color": COLOR_MEDIO[medio], "cornerradius": 4, "line": {"color": TEMA["linea"], "width": 2}},
            customdata=np.stack([[duracion(v) for v in parte["median"]],
                                 [num(v) if pd.notna(v) else "0" for v in parte["size"]]], axis=-1),
            hovertemplate="<b>%{x}</b> · " + medio + "<br>Tiempo típico: %{customdata[0]}"
                          "<br>Tickets: %{customdata[1]}<extra></extra>",
        ))
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.08)
    eje_tiempo(fig, titulo="Tiempo típico (mediana)", maximo=1500)
    fig.update_xaxes(title=None, tickangle=-25)
    return estilo(fig, "Tiempo típico de solución por tipo de solicitud y forma de atención", alto=460)


def g_tendencia_canal(d):
    """Tarea 3, gráfico 3.7: evolución mensual por canal de entrada."""
    base = d[d["canal"].isin(COLOR_CANAL)]
    tabla = base.groupby(["mes", "canal"]).size().unstack(fill_value=0)
    fig = go.Figure()
    for canal, color in COLOR_CANAL.items():
        if canal not in tabla:
            continue
        fig.add_trace(go.Scatter(
            x=pd.to_datetime(tabla.index), y=tabla[canal], name=canal, mode="lines+markers",
            line={"color": color, "width": 2}, marker={"size": 8, "line": {"color": TEMA["linea"], "width": 2}},
            customdata=[mes_texto(m) for m in tabla.index],
            hovertemplate="%{customdata}<br><b>" + canal + "</b>: %{y:,.0f} tickets<extra></extra>",
        ))
        fig.update_xaxes(title=None)
    eje_meses(fig, pd.to_datetime(tabla.index))
    fig.update_yaxes(title="Tickets por mes", rangemode="tozero")
    return estilo(fig, "¿Por qué canales llegan las solicitudes cada mes?")


def g_distribucion_medio(d):
    """Tarea 3, gráfico 3.9: forma de la distribución del tiempo por medio de atención.
    En lugar de la curva de densidad se usan intervalos con nombre, más fáciles de leer para una audiencia no técnica."""
    cortes = [-0.001, 10 / 60, 1, 8, 24, 72, 168, 720, np.inf]
    nombres = ["Menos de 10 min", "10 a 60 min", "1 a 8 h", "8 a 24 h", "1 a 3 días",
               "3 a 7 días", "1 a 4 semanas", "Más de 1 mes"]
    fig = go.Figure()
    for medio in ["Remoto", "Presencial"]:
        serie = d.loc[d["medio"] == medio, "horas_solucion"].dropna()
        if len(serie) < 30:
            continue
        pct = pd.cut(serie, cortes, labels=nombres).value_counts(normalize=True, sort=False) * 100
        fig.add_trace(go.Bar(
            x=nombres, y=pct.values, name=medio,
            marker={"color": COLOR_MEDIO[medio], "cornerradius": 4, "line": {"color": TEMA["linea"], "width": 2}},
            hovertemplate=f"<b>{medio}</b> · %{{x}}<br>%{{y:.1f}} % de sus tickets<extra></extra>",
        ))
    fig.add_vrect(x0=4.5, x1=7.5, fillcolor=ROJO_REF, opacity=0.06, line_width=0,
                  annotation_text="Más de 3 días (referencia general)", annotation_position="top left",
                  annotation_font_color=ROJO_REF)
    fig.update_layout(barmode="group", bargap=0.22, bargroupgap=0.06)
    fig.update_xaxes(title="Tiempo hasta la solución")
    fig.update_yaxes(title="Porcentaje de los tickets del grupo", ticksuffix=" %", rangemode="tozero")
    return estilo(fig, "¿Cómo se reparten los tiempos de solución en cada forma de atención?", alto=420)


def g_cumplimiento_categoria(d):
    """Porcentaje de tickets resueltos dentro del tiempo de referencia, por categoría (Tarea 3, sección 1.6)."""
    # Tipos con al menos 400 tickets en la selección (incluye el ingreso de colaboradores, con referencia de 5 días)
    conteo = d["categoria"].value_counts()
    top = conteo[conteo >= 400].index if (conteo >= 400).sum() >= 3 else conteo.head(10).index
    tabla = (d[d["categoria"].isin(top)].groupby("categoria")["a_tiempo"]
             .agg(["mean", "size"]).sort_values("mean"))
    fig = go.Figure(go.Bar(
        x=tabla["mean"] * 100, y=tabla.index, orientation="h", marker={"color": AZUL, "cornerradius": 4},
        text=[f"{num(v * 100, 1)} %" for v in tabla["mean"]], textposition="outside", cliponaxis=False,
        
        customdata=[num(v) for v in tabla["size"]],
        hovertemplate="<b>%{y}</b><br>%{x:.1f} % resuelto a tiempo<br>%{customdata} tickets<extra></extra>",
    ))
    global_pct = d["a_tiempo"].mean() * 100
    fig.add_vline(x=global_pct, line={"color": GRIS_TEXTO, "dash": "dot", "width": 2},
                  annotation_text=f"Promedio: {num(global_pct, 1)} %", annotation_position="top",
                  annotation_font_color=GRIS_TEXTO)
    fig.update_xaxes(title="Tickets resueltos dentro del tiempo esperado (%)", range=[0, 112], ticksuffix=" %")
    return estilo(fig, "¿Qué tipos de solicitud se resuelven a tiempo?", alto=520, leyenda=False)


def g_cumplimiento_mensual(d):
    tabla = d.groupby("mes")["a_tiempo"].mean() * 100
    fig = go.Figure(go.Scatter(
        x=pd.to_datetime(tabla.index), y=tabla.values, mode="lines+markers", name="A tiempo",
        line={"color": AZUL, "width": 2}, marker={"size": 8, "line": {"color": TEMA["linea"], "width": 2}},
        customdata=[mes_texto(m) for m in tabla.index],
        hovertemplate="%{customdata}<br>%{y:.1f} % resuelto a tiempo<extra></extra>",
    ))
    fig.update_xaxes(title=None)
    eje_meses(fig, pd.to_datetime(tabla.index))
    fig.update_yaxes(title="Resueltos a tiempo (%)", range=[0, 100], ticksuffix=" %")
    return estilo(fig, "Porcentaje de tickets resueltos a tiempo, mes a mes", alto=360, leyenda=False)


def g_dispersion(d):
    """Tarea 3, gráfico 3.4: palabras de la descripción frente al tiempo de solución."""
    base = d.dropna(subset=["horas_solucion"])
    muestra = base.sample(min(5000, len(base)), random_state=42)
    fig = go.Figure()
    for etiqueta, color in [("Registrado por otra persona", NARANJA),
                            ("Registrado por el técnico que lo resolvió", AZUL)]:
        parte = muestra[muestra["registro"] == etiqueta]
        fig.add_trace(go.Scattergl(
            x=parte["palabras_descripcion"].clip(lower=1), y=parte["horas_solucion"].clip(lower=MIN_HORAS),
            mode="markers", name=etiqueta, marker={"color": color, "size": 6, "opacity": 0.35},
            customdata=[duracion(h) for h in parte["horas_solucion"]],
            hovertemplate="%{x:,.0f} palabras · resuelto en %{customdata}<extra></extra>",
        ))
    fig.update_xaxes(type="log", title="Palabras en la descripción del caso",
                     tickvals=[1, 10, 100, 1000], ticktext=["1", "10", "100", "1.000"])
    eje_tiempo(fig)
    return estilo(fig, f"Descripciones más largas y tiempos de solución (muestra de {num(len(muestra))} tickets)", alto=460)


@st.cache_data(max_entries=20, show_spinner=False)
def csv_descarga(clave, _tabla):
    """El CSV se genera una vez por combinación de filtros (clave) y no en cada interacción."""
    return _tabla.to_csv(index=False).encode("utf-8")


def lectura(texto):
    st.markdown(f'<p class="lectura">{texto}</p>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Carga
# ---------------------------------------------------------------------------
try:
    datos = cargar_datos(RUTA_DATOS)
except (FileNotFoundError, KeyError, ValueError) as error:
    st.error("No fue posible cargar los datos de los tickets. Verifica que el archivo "
             f"data/tickets_mesa_servicio.csv exista y conserve sus columnas originales. Detalle: {error}")
    st.stop()
narrativa = cargar_narrativa(RUTA_NARRATIVA)
meses = sorted(datos["mes"].unique())

# ---------------------------------------------------------------------------
# Sidebar: filtros
# ---------------------------------------------------------------------------
# Restablecer filtros: cambiar el sufijo de las claves hace que Streamlit cree los controles de nuevo con sus valores iniciales
st.session_state.setdefault("version_filtros", 0)


def restablecer():
    st.session_state["version_filtros"] += 1


v = st.session_state["version_filtros"]

with st.sidebar:
    st.markdown("### Filtros")
    st.caption("Todas las cifras y gráficas se recalculan con la selección.")

    periodo = st.select_slider("Periodo de apertura", options=meses, value=(meses[0], meses[-1]),
                               format_func=mes_texto, key=f"periodo_{v}")
    if isinstance(periodo, str):          # Si ambos extremos coinciden, el control puede devolver un solo valor
        periodo = (periodo, periodo)
    hora = st.slider("Hora del día en que se abrió el ticket", 0, 23, (0, 23), key=f"hora_{v}", format="%d h",
                     help="0 h es medianoche; 22 h a 6 h corresponde al turno nocturno.")
    turno = st.selectbox("Turno", ["Todo el día", "Diurno (6 h a 22 h)", "Nocturno (22 h a 6 h)"],
                         key=f"turno_{v}", help="El turno nocturno cruza la medianoche, por eso tiene su propio filtro.")
    categorias = st.multiselect("Tipo de solicitud", sorted(datos["categoria"].unique()),
                                placeholder="Todos los tipos", key=f"categorias_{v}")
    canales = st.multiselect("Canal de entrada", sorted(datos["canal"].unique()),
                             placeholder="Todos los canales", key=f"canales_{v}")
    medio = st.selectbox("Forma de atención", ["Todas", "Remoto", "Presencial", "Sin registro"], key=f"medio_{v}")
    prioridad = st.selectbox("Prioridad", ["Todas", "Alta", "Mediana", "Baja y otras"], key=f"prioridad_{v}")
    st.button("Restablecer filtros", on_click=restablecer, width="stretch", icon=":material/restart_alt:")

    st.divider()
    st.caption("Datos: tickets resueltos de una mesa de servicio de TI, seudonimizados. "
               "Enero de 2025 a septiembre de 2026.")

mascara = (datos["mes"].between(*periodo)) & (datos["hora"].between(*hora))
if turno.startswith("Diurno"):
    mascara &= datos["hora"].between(6, 21)
elif turno.startswith("Nocturno"):
    mascara &= (datos["hora"] >= 22) | (datos["hora"] < 6)
if categorias:
    mascara &= datos["categoria"].isin(categorias)
if canales:
    mascara &= datos["canal"].isin(canales)
if medio != "Todas":
    mascara &= datos["medio"] == medio
if prioridad != "Todas":
    mascara &= datos["prioridad_txt"] == prioridad
df = datos[mascara]

# ---------------------------------------------------------------------------
# Encabezado e indicadores
# ---------------------------------------------------------------------------
st.html(f"""
<div class="hero">
  <div class="etiqueta">Análisis exploratorio · Mesa de servicio de TI</div>
  <h1>¿Cuánto tarda en resolverse una solicitud de soporte?</h1>
  <p>{num(len(datos))} tickets de soporte de TI de una empresa colombiana del sector lácteo, abiertos entre
  enero de 2025 y septiembre de 2026: qué se pide, por dónde llega, cuánto tarda la solución y qué casos se demoran.</p>
</div>
""")

chips = [f"{mes_texto(periodo[0])} – {mes_texto(periodo[1])}", f"{hora[0]} h a {hora[1]} h"]
if turno != "Todo el día":
    chips.append(f"Turno {turno.split()[0].lower()}")
chips += categorias or ["Todos los tipos"]
chips += canales or ["Todos los canales"]
chips += [f"Atención: {medio}", f"Prioridad: {prioridad}"]
st.html('<div class="chips">' + "".join(
    f'<span class="chip{"" if i < 2 or not c.startswith("Tod") else " neutro"}">{c}</span>'
    for i, c in enumerate(chips)) + "</div>")

if df.empty:
    st.warning("Ningún ticket cumple los filtros seleccionados. Amplía la selección o usa «Restablecer filtros».")
    st.stop()

horas = df["horas_solucion"].dropna()
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Tickets", num(len(df)), border=True,
          help="Conteo de registros que cumplen los filtros activos.")
k2.metric("Mediana (típico)", duracion(horas.median()), border=True,
          help="La mitad de los tickets se resuelve en menos de este tiempo. Es la mejor referencia del caso común.")
k3.metric("Media (promedio)", duracion(horas.mean()), border=True,
          help="Promedio aritmético. Es mucho mayor que la mediana porque unos pocos casos tardan semanas o meses.")
k4.metric("Variabilidad", duracion(horas.std()), border=True,
          help="Desviación estándar del tiempo de solución: qué tan distintos son los tiempos entre tickets. "
               "Un valor alto indica tiempos muy desiguales.")
k5.metric("Resueltos a tiempo", f"{num(df['a_tiempo'].mean() * 100, 1)} %", border=True,
          help="Tickets resueltos en 72 horas o menos (120 horas para ingreso de colaboradores).")

# ---------------------------------------------------------------------------
# Secciones
# ---------------------------------------------------------------------------
t_explora, t_visual, t_prueba, t_hallazgos, t_acerca = st.tabs(
    ["Exploración de datos", "Visualizaciones", "Validación estadística", "Hallazgos", "Acerca del análisis"])

# --- Exploración -----------------------------------------------------------------
with t_explora:
    st.subheader("Tickets según los filtros activos")
    lectura("La tabla muestra cada ticket con sus características principales. "
            "Se puede ordenar al hacer clic en una columna y buscar con el ícono de lupa.")
    tabla = (df[["fecha_apertura", "categoria", "canal", "medio", "prioridad_txt",
                 "palabras_descripcion", "horas_solucion", "a_tiempo"]]
             .sort_values("fecha_apertura", ascending=False))
    st.dataframe(
        tabla, hide_index=True, height=420, width="stretch",
        column_config={
            "fecha_apertura": st.column_config.DatetimeColumn("Apertura", format="DD/MM/YYYY HH:mm"),
            "categoria": "Tipo de solicitud", "canal": "Canal", "medio": "Atención",
            "prioridad_txt": "Prioridad",
            "palabras_descripcion": st.column_config.NumberColumn("Palabras en la descripción", format="%d"),
            "horas_solucion": st.column_config.NumberColumn("Horas hasta la solución", format="%.2f"),
            "a_tiempo": st.column_config.CheckboxColumn("¿A tiempo?"),
        },
    )
    c1, c2 = st.columns([3, 1])
    c1.caption(f"{num(len(tabla))} tickets · {num(df['horas_solucion'].isna().sum())} sin hora de solución registrada.")
    clave_filtros = (periodo, hora, turno, tuple(categorias), tuple(canales), medio, prioridad)
    c2.download_button("Descargar selección (CSV)", csv_descarga(clave_filtros, tabla),
                       "tickets_filtrados.csv", "text/csv", width="stretch", icon=":material/download:")

    st.subheader("Resumen por tipo de solicitud")
    resumen = (df.groupby("categoria")
               .agg(tickets=("categoria", "size"), mediana=("horas_solucion", "median"),
                    media=("horas_solucion", "mean"), desviacion=("horas_solucion", "std"),
                    a_tiempo=("a_tiempo", "mean"))
               .sort_values("tickets", ascending=False).reset_index())
    resumen["a_tiempo"] *= 100
    st.dataframe(
        resumen, hide_index=True, width="stretch",
        column_config={
            "categoria": "Tipo de solicitud",
            "tickets": st.column_config.NumberColumn("Tickets", format="%d"),
            "mediana": st.column_config.NumberColumn("Mediana (h)", format="%.2f"),
            "media": st.column_config.NumberColumn("Media (h)", format="%.1f"),
            "desviacion": st.column_config.NumberColumn("Desviación estándar (h)", format="%.1f"),
            "a_tiempo": st.column_config.ProgressColumn("Resueltos a tiempo", format="%.1f %%",
                                                         min_value=0, max_value=100),
        },
    )

# --- Visualizaciones -------------------------------------------------------------
with t_visual:
    c1, c2 = st.columns(2, gap="large")
    with c1:
        mostrar(g_categorias(df))
        lectura("Cada barra es un tipo de solicitud; su largo indica cuántos tickets hubo. "
                "El porcentaje es la parte del total que representa.")
    with c2:
        if not sin_datos(5, df[df["medio"].isin(["Remoto", "Presencial"])]):
            mostrar(g_caja_medio(df))
            lectura("La caja agrupa a la mitad central de los tickets y la línea interna marca el tiempo típico; "
                    "la línea roja punteada es el tiempo de referencia de 3 días. "
                    "Cada marca del eje equivale a un salto de unidad (de minutos a horas, de horas a días), "
                    "por eso la misma distancia vertical representa diferencias cada vez más grandes. Así caben en "
                    "la misma gráfica casos de minutos y casos de meses.")

    if not sin_datos(5, df[df["medio"].isin(["Remoto", "Presencial"])]):
        mostrar(g_mediana_categoria_medio(df))
        lectura("Para cada tipo de solicitud se compara el tiempo típico de los casos atendidos de forma remota "
                "y presencial. Al pasar el cursor se ve cuántos tickets hay detrás de cada barra: "
                "las barras con pocos tickets deben leerse con cautela.")

    fig_canales = g_tendencia_canal(df)
    mostrar(fig_canales)
    lectura("Cada línea es un canal de entrada. Permite ver si un canal gana o pierde participación con el tiempo.")

# --- Validación estadística ------------------------------------------------------
with t_prueba:
    st.subheader("¿La atención presencial tarda más que la remota, o la diferencia es casualidad?")
    lectura("Esta sección repite la prueba estadística de la Tarea 3 (prueba t de Welch) con los tickets de los "
            "filtros activos. La prueba responde una sola pregunta: si la diferencia de tiempos entre los dos "
            "grupos es lo bastante grande como para descartar que se deba al azar.")

    remoto = df.loc[df["medio"] == "Remoto", "horas_solucion"].dropna()
    presencial = df.loc[df["medio"] == "Presencial", "horas_solucion"].dropna()

    if min(len(remoto), len(presencial)) < 30:
        st.info("La prueba necesita al menos 30 tickets remotos y 30 presenciales con los filtros actuales. "
                "Si filtraste por forma de atención, selecciona «Todas».")
    else:
        levene = stats.levene(presencial, remoto)
        welch = stats.ttest_ind(presencial, remoto, equal_var=False)
        welch_log = stats.ttest_ind(np.log1p(presencial), np.log1p(remoto), equal_var=False)
        significativa = welch.pvalue < 0.05

        g1, g2 = st.columns(2)
        for col, nombre, serie in [(g1, "Remoto", remoto), (g2, "Presencial", presencial)]:
            with col.container(border=True):
                st.markdown(f"**{nombre}** · {num(len(serie))} tickets")
                a, b = st.columns(2)
                a.metric("Tiempo típico", duracion(serie.median()))
                b.metric("Tiempo promedio", duracion(serie.mean()))

        if significativa:
            mensaje = (f"Un ticket presencial típico tarda <b>{duracion(presencial.median())}</b>, frente a "
                       f"<b>{duracion(remoto.median())}</b> en uno remoto. La prueba indica que una diferencia así "
                       "<b>muy difícilmente aparecería por casualidad</b>: los dos grupos realmente se comportan distinto.")
        else:
            mensaje = (f"Un ticket presencial típico tarda {duracion(presencial.median())}, frente a "
                       f"{duracion(remoto.median())} en uno remoto. Con esta selección, la prueba <b>no permite "
                       "afirmar</b> que la diferencia sea real: podría deberse al azar.")
        st.html(f'<div class="veredicto">{mensaje}</div>')

        mostrar(g_distribucion_medio(df))
        lectura("Cada par de barras compara qué parte de los tickets de cada grupo cae en un mismo intervalo de tiempo. "
                "Las barras de un mismo color suman 100 %.")

        st.markdown(
            "**Lo que la prueba no dice.** No demuestra que ir al sitio *cause* la demora. Los casos presenciales "
            "suelen ser de otro tipo (equipos, impresión, instalaciones) y pueden depender de repuestos o de la "
            "disponibilidad del usuario. La prueba confirma que la diferencia existe; las razones hay que buscarlas "
            "en el tipo de caso, como muestra la gráfica por tipo de solicitud de la pestaña «Visualizaciones».")

        with st.expander("Detalle técnico de la prueba"):
            p_txt = "< 0,001" if welch.pvalue < 0.001 else num(welch.pvalue, 3)
            st.markdown(f"""
- Hipótesis nula: la media del tiempo de solución es igual en atención remota y presencial. Nivel de significancia: 0,05.
- Prueba de Levene (igualdad de varianzas): estadístico = {num(levene.statistic, 2)}; p {'< 0,001' if levene.pvalue < 0.001 else '= ' + num(levene.pvalue, 3)}. Las varianzas {'son distintas' if levene.pvalue < 0.05 else 'no difieren'}, por lo que se usa la versión de Welch, que no supone varianzas iguales.
- Prueba t de Welch: t = {num(welch.statistic, 2)}; p {p_txt if p_txt.startswith('<') else '= ' + p_txt}. Decisión: {'se rechaza' if significativa else 'no se rechaza'} la hipótesis nula.
- Verificación de robustez sobre log(1 + horas), que reduce el peso de los casos extremos: t = {num(welch_log.statistic, 2)}; p {'< 0,001' if welch_log.pvalue < 0.001 else '= ' + num(welch_log.pvalue, 3)}.
- La prueba compara promedios: presencial {duracion(presencial.mean())} frente a remoto {duracion(remoto.mean())}. El mensaje principal usa los tiempos típicos (medianas), que representan mejor el caso común porque los promedios están inflados por los casos que tardan meses.
- Con la base completa (sin filtros), la Tarea 3 obtuvo t = 23,18 y p ≈ 2 × 10⁻¹¹⁶.
""")

# --- Hallazgos -------------------------------------------------------------------
def seccion(clave, numero, pregunta):
    texto = narrativa.get(clave, "")
    if texto:
        with st.container(border=True):
            st.markdown(f'<span class="pregunta">{numero}</span>', unsafe_allow_html=True)
            st.markdown(f"### {pregunta}")
            st.markdown(texto)
    else:
        st.html(f'<div class="pendiente"><b>{pregunta}</b><br>Sección pendiente de redacción en '
                f'<code>narrativa.md</code> (clave <code>{clave}</code>).</div>')


with t_hallazgos:
    # Los textos son conclusiones sobre la base completa; las gráficas responden a los filtros
    activos = []
    if tuple(periodo) != (meses[0], meses[-1]):
        activos.append(f"{mes_texto(periodo[0])} – {mes_texto(periodo[1])}")
    if tuple(hora) != (0, 23):
        activos.append(f"{hora[0]} h a {hora[1]} h")
    if turno != "Todo el día":
        activos.append(f"turno {turno.split()[0].lower()}")
    activos += list(categorias) + list(canales)
    if medio != "Todas":
        activos.append(f"atención {medio.lower()}")
    if prioridad != "Todas":
        activos.append(f"prioridad {prioridad.lower()}")

    st.html(f'''<div class="nota-hallazgos">Los textos de esta pestaña describen la <b>base completa</b>
    ({num(len(datos))} tickets, enero de 2025 a septiembre de 2026). Las gráficas se actualizan con los filtros.</div>''')
    if activos:
        st.warning(f"Hay filtros activos ({', '.join(activos)}): las gráficas muestran {num(len(df))} tickets, "
                   "por lo que sus cifras pueden diferir de las que mencionan los textos. "
                   "Usa «Restablecer filtros» para ver las gráficas con la base completa.",
                   icon=":material/filter_alt:")

    seccion("que_analice", "1", "¿Qué analicé?")
    seccion("que_encontre", "2", "¿Qué encontré?")
    h1, h2 = st.columns(2, gap="large")
    with h1:
        mostrar(g_cumplimiento_categoria(df))
    with h2:
        mostrar(g_cumplimiento_mensual(df))
    seccion("que_significa", "3", "¿Qué significa?")
    seccion("que_recomiendo", "4", "¿Qué se recomendaría?")

    st.divider()
    st.markdown("### ¿Las descripciones más largas anticipan una solución más lenta?")
    seccion("correlacion", "Detalle", "Descripción del caso y tiempo de solución")
    mostrar(g_dispersion(df))
    lectura("Cada punto es un ticket. Los puntos azules son casos que el propio técnico registró y resolvió; "
            "los naranjas, casos registrados por otra persona.")

# --- Acerca del análisis ---------------------------------------------------------
with t_acerca:
    a1, a2 = st.columns([3, 2], gap="large")
    with a1:
        st.markdown(f"""
### Sobre los datos
- **Origen:** export de la herramienta de gestión de tickets (GLPI) de la mesa de servicio de TI de una empresa colombiana del sector lácteo, usado con autorización para fines académicos.
- **Periodo:** tickets abiertos entre el 1 de enero de 2025 y el 30 de septiembre de 2026 ({num(len(datos))} tickets).
- **Privacidad:** el archivo publicado no contiene nombres, correos, descripciones ni códigos de personas. Solo incluye la fecha de apertura, el tipo de solicitud, el canal, la forma de atención, la prioridad, si el técnico registró el caso, el número de palabras de la descripción y el tiempo de solución.
- **Tiempo de referencia:** 72 horas (3 días) para los casos generales y 120 horas (5 días) para el ingreso de colaboradores. Son referencias operativas definidas en el análisis, no los acuerdos de servicio contractuales.

### Limitaciones
- Solo hay tickets ya resueltos: los casos que seguían abiertos no aparecen, lo que puede hacer ver más rápidos los últimos meses.
- Los tiempos están en horas calendario (incluyen noches y fines de semana), no en horas hábiles.
- El export no distingue incidentes de requerimientos, que normalmente tienen tiempos esperados distintos.
- El {num(datos['medio'].eq('Sin registro').mean() * 100, 1)} % de los tickets no tiene registrada la forma de atención.
""")
    with a2:
        st.markdown(f"""
### Proyecto
Este dashboard es la extensión comunicativa del análisis exploratorio de datos (EDA) de la Tarea 3: los mismos datos y conclusiones, presentados para quien toma decisiones en la mesa de servicio.

- **Autor:** Julián David Cocuy Berón
- **Curso:** Programación para el Análisis de Datos (203008069), grupo 24
- **Universidad:** Universidad Nacional Abierta y a Distancia (UNAD)
- **Fecha:** diciembre de 2026
- **Código fuente:** [repositorio en GitHub]({URL_REPOSITORIO})

Construido con Python, pandas, SciPy, Plotly y Streamlit.
""")

st.html('<div class="pie">Dashboard académico · UNAD · Programación para el Análisis de Datos · '
        'Los datos están seudonimizados y no identifican personas.</div>')
