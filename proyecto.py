import time
import altair as alt  # Para los gráficos interactivos de la sección de evolución temporal
import matplotlib.pyplot as plt  # Para la creación y personalización de los gráficos estáticos
import matplotlib.ticker as mticker  # Para darle formato a los ejes de los gráficos (ej. números a Millones 'M' o miles 'k')
import numpy as np  # Para cálculos matemáticos avanzados (línea de tendencia y correlaciones)
import pandas as pd  # Para la manipulación, limpieza y filtrado de la base de datos (DataFrames)
import seaborn as sns  # Librería basada en matplotlib para optimizar estilos visuales
import streamlit as st  # Framework principal para construir la interfaz web interactiva

# =========================================================
# 1. CONFIGURACIÓN DE LA PÁGINA
# =========================================================
st.set_page_config(
    page_title="Mercado Laboral Bogotá",  # Título que se muestra en la pestaña del navegador
    page_icon="📊",  # Ícono de la pestaña
    layout="wide",  # Distribución de pantalla completa
    initial_sidebar_state="expanded",  # Forza a que la barra lateral aparezca abierta al cargar
)
st.markdown(
    """
    <div style="text-align: center; padding: 10px;">
        <h1 style="color: #ffffff; font-size: 3rem; font-weight: 700;">📈 Dashboard del Mercado Laboral - Bogotá 📊</h1>
    </div>
""",
    unsafe_allow_html=True,
)
# =========================================================
# 2. PROCESO DE ETL: CARGAR, LIMPIAR Y PREPROCESAR DATOS
# =========================================================
# Lee el archivo Excel. Asegúrate de que 'DB_ML.xlsx' esté en la misma carpeta que este script.
df_ventas = pd.read_excel("DB_ML.xlsx")

# --- PASO A: LIMPIEZA DE COLUMNAS (Normalización) ---
# Elimina espacios en blanco accidentales al inicio/final y reduce dobles espacios a uno solo
df_ventas.columns = df_ventas.columns.str.strip().str.replace("  ", " ")

# --- PASO B: TRATAMIENTO DE VALORES NULOS ---
df_ventas = df_ventas.dropna(how="all")  # Elimina filas completamente vacías si existen
df_ventas = df_ventas.fillna(0)  # Rellena celdas vacías con 0 para no romper cálculos

# --- PASO C: CORRECCIÓN DE TIPOS DE DATOS (Casteo de variables de población) ---
# Redondea y convierte a enteros las variables absolutas, ya que no existen fracciones de personas
columnas_personas = [
    "Poblacion total GEIH DANE",
    "Poblacion en edad de trabajar",
    "Fuerza de trabajo",
    "Ocupados",
    "Desocupados",
    "Subocupados",
    "Fuerza de trabajo potencial",
]
for col in columnas_personas:
    if col in df_ventas.columns:
        df_ventas[col] = df_ventas[col].round().astype(int)


# --- PASO E: FEATURE ENGINEERING (Construcción de nuevas variables) ---
# Crea una columna de texto combinando el código de periodo y el trimestre para los gráficos
df_ventas["Periodo_str"] = (
    df_ventas["Periodo"].astype(str)
    + " "
    + df_ventas["Trimestre móvil cronológico"].astype(str)
)


# Función auxiliar para extraer el año de forma limpia eliminando caracteres extra o guiones
def extraer_anio(val):
    val = str(val).strip()
    if "-" in val:
        return int(val.split("-")[0].strip())
    return int(val.strip())


# Genera la columna artificial 'Año' para habilitar un filtro limpio en la interfaz web
df_ventas["Año"] = df_ventas["Trimestre móvil cronológico"].apply(extraer_anio)


# =========================================================
# 3. BARRA LATERAL — FILTROS DINÁMICOS
# =========================================================
st.sidebar.header("Filtros Principales 🔍")
st.sidebar.markdown("---")

min_anio = int(df_ventas["Año"].min())
max_anio = int(df_ventas["Año"].max())

años_sel = st.sidebar.slider(
    "📅 Selecciona el Rango de Años",
    min_value=min_anio,
    max_value=max_anio,
    value=(min_anio, max_anio),
    help="Desliza los extremos para definir la ventana histórica de análisis.",
)

# 2. FILTRO DE TRIMESTRES (Múltiple)
trimestres_disponibles = sorted(df_ventas["Trimestre"].unique())
trim_sel = st.sidebar.multiselect(
    "📆 Selecciona el Trimestre(s)",
    options=trimestres_disponibles,
    default=trimestres_disponibles,
    format_func=lambda x: f"Trimestre {x}",
    help="Puedes seleccionar uno o varios trimestres para evaluar la estacionalidad.",
)


# =========================================================
# 4. APLICACIÓN DE FILTROS Y CONTROL DE ERRORES
# =========================================================
if not trim_sel:
    st.warning("⚠️ Por favor, selecciona al menos un Trimestre.")
    st.stop()

with st.spinner("⏳ Procesando métricas y actualizando gráficos..."):
    # time.sleep(6)
    df_filtrado = df_ventas[
        (df_ventas["Año"] >= años_sel[0])
        & (df_ventas["Año"] <= años_sel[1])
        & df_ventas["Trimestre"].isin(trim_sel)
    ].reset_index(drop=True)

if df_filtrado.empty:
    st.warning(
        "⚠️ No hay datos disponibles para la combinación de filtros seleccionada."
    )
    st.stop()

st.sidebar.markdown("---")
st.sidebar.markdown(f"📊 **{len(df_filtrado)}** registros encontrados")

st.sidebar.markdown("---")
st.sidebar.subheader("Opciones de Exportación 💾")


# 1. BOTÓN PROFESIONAL: Descargar los datos filtrados a Excel/CSV
@st.cache_data
def convertir_df(df):
    return df.to_csv(index=False).encode("utf-8")


csv_datos = convertir_df(df_filtrado)

if st.sidebar.download_button(
    label="📥 Descargar Datos Filtrados (CSV)",
    data=csv_datos,
    file_name="datos_mercado_laboral_filtrados.csv",
    mime="text/csv",
):
    st.toast("¡Archivo descargado correctamente!", icon="✅")

st.sidebar.markdown("---")

# 2. EL BOTÓN DIVERTIDO: Los globitos de celebración
if st.sidebar.button("🎉 Finalizar Exposición"):
    st.balloons()  # ¡Esta es la magia que lanza los globos!
    # st.snow() # (También existe este si en vez de globos prefieres que caiga nieve)
    st.sidebar.success("¡Excelente trabajo equipo!")

# =========================================================
# 5. ESTILOS CSS GLOBALES Y RENDERIZADO DE KPIS
# =========================================================
st.markdown("---")

st.markdown(
    """
    <style>
    [data-testid="stMetric"] {
        background-color: #1a1d2e !important;
        border: 0.5px solid #2d3561 !important;
        border-radius: 12px !important;
        padding: 1rem 1.25rem !important;
    }
    [data-testid="stMetricLabel"] {
        font-size: 11px !important;
        color: #6b7db3 !important;
        letter-spacing: 0.8px !important;
        text-transform: uppercase !important;
    }
   [data-testid="stMetricValue"] {
        font-size: 28px !important;
        font-weight: 600 !important;
        color: #e8eaf6 !important;
    }
     
    [data-testid="stTabs"] button {
        font-size: 16px !important;
        font-weight: 600 !important;
        padding-bottom: 10px !important;
        transition: color 0.3s ease-in-out;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

ultimo = df_filtrado.iloc[-1]
penultimo = df_filtrado.iloc[-2] if len(df_filtrado) > 1 else df_filtrado.iloc[0]

k1, k2, k3, k4 = st.columns(4)


def mostrar_metric_dinamica(columna_st, titulo, columna_df, icono, invertir=False):
    val = float(ultimo[columna_df])
    ant = float(penultimo[columna_df])
    diff = val - ant

    with columna_st:
        st.metric(
            label=f"{icono} {titulo}",
            value=f"{val:.1f}%",
            delta=f"{diff:+.2f}% vs anterior" if abs(diff) >= 0.001 else "Sin cambios",
            delta_color="normal" if not invertir else "inverse",
        )


mostrar_metric_dinamica(
    k1, "Tasa de ocupación", "Tasa de ocupacion", "💼", invertir=False
)
mostrar_metric_dinamica(
    k2, "Tasa de desocupación", "Tasa de desocupacion", "📉", invertir=True
)
mostrar_metric_dinamica(
    k3, "Tasa de informalidad", "Tasa de informalidad DANE", "🏪", invertir=True
)
mostrar_metric_dinamica(
    k4,
    "Tasa global de participación",
    "Tasa global de participacion",
    "👥",
    invertir=False,
)

# =========================================================
# 6. TABLA DE CONSULTA EXPANDIBLE
# =========================================================
st.markdown("---")
with st.expander("📋 Ver tabla de datos filtrada"):
    st.dataframe(
        df_filtrado.drop(columns=["Año"], errors="ignore"),
        use_container_width=True,
    )

# =========================================================
# 7.Evolución temporal
# =========================================================
st.markdown("---")
st.header("📌 Evolución temporal")

tab1, tab2, tab3 = st.tabs(
    ["📉 Desempleo", "🏆 Mejor y Peor Momento", "🏪 Informalidad"]
)

# --- Tab 1: Evolución de la Tasa de Desempleo ---
with tab1:
    st.subheader("📉 Evolución de la Tasa de Desempleo")
    df_chart_desempleo = df_filtrado[["Periodo_str", "Tasa de desocupacion"]].copy()

    chart_desempleo = (
        alt.Chart(df_chart_desempleo)
        .mark_line(point=True)
        .encode(
            x=alt.X("Periodo_str:N", title="Periodo", sort=None),
            y=alt.Y(
                "Tasa de desocupacion:Q",
                title="Tasa de Desempleo (%)",
                scale=alt.Scale(zero=False),
            ),
            tooltip=[
                alt.Tooltip("Periodo_str:N", title="Periodo"),
                alt.Tooltip(
                    "Tasa de desocupacion:Q", title="Desempleo (%)", format=".2f"
                ),
            ],
        )
        .properties(height=450)
        .interactive()
    )
    st.altair_chart(chart_desempleo, use_container_width=True)

    if len(df_filtrado) >= 2:
        inicio = df_filtrado["Tasa de desocupacion"].iloc[0]
        fin = df_filtrado["Tasa de desocupacion"].iloc[-1]
        cambio = fin - inicio

        if cambio > 0:
            st.error(
                f"📈 La tasa de desempleo aumentó {cambio:.2f} puntos porcentuales durante el período seleccionado."
            )
        elif cambio < 0:
            st.success(
                f"📉 La tasa de desempleo disminuyó {abs(cambio):.2f} puntos porcentuales durante el período seleccionado."
            )
        else:
            st.info("La tasa de desempleo permaneció estable.")


# --- Tab 2: Mejor y Peor Momento ---
with tab2:
    st.subheader("Mejor y Peor Momento del Mercado Laboral")
    peor = df_filtrado.loc[df_filtrado["Tasa de desocupacion"].idxmax()]
    mejor = df_filtrado.loc[df_filtrado["Tasa de desocupacion"].idxmin()]

    col_peor, col_mejor = st.columns(2)
    with col_peor:
        st.error("📉 Peor Momento")
        st.metric("Tasa de Desempleo", f"{peor['Tasa de desocupacion']:.2f}%")
        st.write(f"Periodo: {peor['Periodo_str']}")

    with col_mejor:
        st.success("📈 Mejor Momento")
        st.metric("Tasa de Desempleo", f"{mejor['Tasa de desocupacion']:.2f}%")
        st.write(f"Periodo: {mejor['Periodo_str']}")


# --- Tab 3: Evolución de la Tasa de Informalidad ---
with tab3:
    st.subheader("🏪 Evolución de la Informalidad")
    df_chart_informalidad = df_filtrado[
        ["Periodo_str", "Tasa de informalidad DANE"]
    ].copy()
    promedio = df_chart_informalidad["Tasa de informalidad DANE"].mean()

    linea_informalidad = (
        alt.Chart(df_chart_informalidad)
        .mark_line(point=True)
        .encode(
            x=alt.X("Periodo_str:N", title="Periodo", sort=None),
            y=alt.Y(
                "Tasa de informalidad DANE:Q",
                title="Informalidad (%)",
                scale=alt.Scale(zero=False),
            ),
            tooltip=[
                "Periodo_str",
                alt.Tooltip("Tasa de informalidad DANE:Q", format=".2f"),
            ],
        )
    )

    linea_promedio = (
        alt.Chart(pd.DataFrame({"Promedio": [promedio]}))
        .mark_rule(strokeDash=[5, 5])
        .encode(y="Promedio:Q")
    )

    st.altair_chart(
        (linea_informalidad + linea_promedio).properties(height=450),
        use_container_width=True,
    )

# =========================================================
# 8.  ANÁLISIS DE ESTRUCTURA Y POBLACIÓN
# =========================================================
st.markdown("---")
st.header("📌 Análisis de Estructura del Empleo")

# Creamos solo 2 columnas para los dos primeros gráficos de tu compañera
col3, col4 = st.columns(2)

# ----------------------------------------------------------
# GRÁFICO 1 — ¿Qué proporción del empleo es asalariado vs no asalariado?
# ----------------------------------------------------------
with col3:
    st.markdown("#### ¿Cómo se divide el empleo entre asalariados y no asalariados?")

    fig3, ax3 = plt.subplots(figsize=(6, 3.8))
    fig3.patch.set_facecolor("#0f1117")
    ax3.set_facecolor("#0f1117")

    sal = df_filtrado["Tasa ocupados asalariados"].values
    no_sal = df_filtrado["Tasa ocupados no asalariados"].values
    x = range(len(df_filtrado))

    ax3.bar(x, sal, color="#42a5f5", label="Asalariados", alpha=0.9)
    ax3.bar(x, no_sal, color="#ffa726", label="No asalariados", alpha=0.9, bottom=sal)

    media_sal = sal.mean()
    ax3.axhline(
        media_sal,
        color="#90caf9",
        linewidth=1,
        linestyle="--",
        alpha=0.6,
        label=f"Media asal. {media_sal:.1f}%",
    )

    paso = max(1, len(df_filtrado) // 6)
    ax3.set_xticks(list(x)[::paso])
    ax3.set_xticklabels(
        df_filtrado["Periodo_str"].values[::paso],
        rotation=35,
        ha="right",
        fontsize=7,
        color="#6b7db3",
    )
    ax3.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax3.tick_params(axis="y", colors="#6b7db3", labelsize=8)
    ax3.spines[:].set_visible(False)
    ax3.grid(axis="y", color="#2d3561", linewidth=0.5, linestyle="--")
    ax3.legend(
        fontsize=7,
        facecolor="#1a1d2e",
        labelcolor="#b0bec5",
        framealpha=0.5,
        loc="lower right",
    )
    ax3.set_ylim(0, 110)

    st.pyplot(fig3)
    plt.close()

    cambio_sal = sal[-1] - sal[0]
    signo_sal = "▲ Aumentó" if cambio_sal > 0 else "▼ Disminuyó"
    color_sal = "#42a5f5" if cambio_sal > 0 else "#ef5350"
    st.markdown(
        f'<p style="color:{color_sal}; font-size:13px;">'
        f"Empleo asalariado: {signo_sal} {abs(cambio_sal):.1f} pp en el rango | "
        f"Última lectura: <b>{sal[-1]:.1f}%</b> asal. / <b>{no_sal[-1]:.1f}%</b> no asal.</p>",
        unsafe_allow_html=True,
    )

# ----------------------------------------------------------
# GRÁFICO 2 — ¿Cuántas personas están fuera de la fuerza laboral?
# ----------------------------------------------------------
with col4:
    st.markdown("#### ¿Cuántas personas están fuera de la fuerza laboral?")

    fig4, ax4 = plt.subplots(figsize=(6, 3.8))
    fig4.patch.set_facecolor("#0f1117")
    ax4.set_facecolor("#0f1117")

    y_ft = df_filtrado["Fuerza de trabajo"].values
    y_inact = df_filtrado["Poblacion fuera de la fuerza laboral"].values
    x = range(len(df_filtrado))

    ax4.fill_between(x, 0, y_ft, alpha=0.55, color="#66bb6a", label="Fuerza de trabajo")
    ax4.fill_between(
        x, y_ft, y_ft + y_inact, alpha=0.55, color="#ab47bc", label="Fuera de la FL"
    )
    ax4.plot(x, y_ft, color="#66bb6a", linewidth=1.8)
    ax4.plot(x, y_ft + y_inact, color="#ab47bc", linewidth=1.8)

    paso = max(1, len(df_filtrado) // 6)
    ax4.set_xticks(list(x)[::paso])
    ax4.set_xticklabels(
        df_filtrado["Periodo_str"].values[::paso],
        rotation=35,
        ha="right",
        fontsize=7,
        color="#6b7db3",
    )
    ax4.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v/1e6:.1f}M"))
    ax4.tick_params(axis="y", colors="#6b7db3", labelsize=8)
    ax4.spines[:].set_visible(False)
    ax4.grid(axis="y", color="#2d3561", linewidth=0.5, linestyle="--")
    ax4.legend(fontsize=7, facecolor="#1a1d2e", labelcolor="#b0bec5", framealpha=0.5)

    st.pyplot(fig4)
    plt.close()

    pct_inact_ult = (y_inact[-1] / (y_ft[-1] + y_inact[-1])) * 100
    pct_inact_pri = (y_inact[0] / (y_ft[0] + y_inact[0])) * 100
    cambio_inact = pct_inact_ult - pct_inact_pri
    color_inact = (
        "#ab47bc"
        if abs(cambio_inact) < 1
        else ("#ef5350" if cambio_inact > 0 else "#66bb6a")
    )
    st.markdown(
        f'<p style="color:{color_inact}; font-size:13px;">'
        f"Inactivos sobre PET: <b>{pct_inact_ult:.1f}%</b> (último período) | "
        f"Variación: {cambio_inact:+.1f} pp vs inicio del rango</p>",
        unsafe_allow_html=True,
    )

# ----------------------------------------------------------
# GRÁFICO 3 — ¿Cuál es el peso de los informales sobre el total de ocupados?
# ----------------------------------------------------------
st.markdown("<br>", unsafe_allow_html=True)  # Pequeño espacio para separar
st.markdown("#### ¿Qué peso tienen los informales sobre el total de ocupados?")

fig5, (ax5a, ax5b) = plt.subplots(
    1,
    2,
    figsize=(10, 4),
    gridspec_kw={"width_ratios": [1, 1.5]},
)
fig5.patch.set_facecolor("#0f1117")
for ax in (ax5a, ax5b):
    ax.set_facecolor("#0f1117")

# Panel izquierdo: Donut del último período
inf_ult = float(df_filtrado["Total informales DANE"].iloc[-1])
ocup_ult = float(df_filtrado["Ocupados"].iloc[-1])
formal_ult = ocup_ult - inf_ult

wedges, texts, autotexts = ax5a.pie(
    [inf_ult, formal_ult],
    labels=["Informales", "Formales"],
    autopct="%1.1f%%",
    startangle=90,
    colors=["#ef5350", "#26c6da"],
    wedgeprops={"width": 0.55, "edgecolor": "#0f1117", "linewidth": 2},
    textprops={"color": "#b0bec5", "fontsize": 8},  # Texto de labels un poco más grande
)
for at in autotexts:
    at.set_color("#ffffff")
    at.set_fontsize(9)
    at.set_fontweight("bold")
ax5a.set_title(
    f"Último período\n{df_filtrado['Periodo_str'].iloc[-1]}",
    color="#6b7db3",
    fontsize=9,
    pad=6,
)

# Panel derecho: Evolución de la tasa de informalidad
tasa_inf = df_filtrado["Tasa de informalidad DANE"].values
x = range(len(df_filtrado))

ax5b.fill_between(x, tasa_inf, alpha=0.15, color="#ef5350")
ax5b.plot(x, tasa_inf, color="#ef5350", linewidth=2.5, marker="o", markersize=3.5)

if len(df_filtrado) > 1:
    z = np.polyfit(list(x), tasa_inf, 1)
    p = np.poly1d(z)
    ax5b.plot(
        x,
        p(list(x)),
        "--",
        color="#ffab91",
        linewidth=1.5,
        alpha=0.7,
        label="Tendencia",
    )
    ax5b.legend(fontsize=8, facecolor="#1a1d2e", labelcolor="#b0bec5", framealpha=0.5)

paso = max(1, len(df_filtrado) // 5)
ax5b.set_xticks(list(x)[::paso])
ax5b.set_xticklabels(
    df_filtrado["Periodo_str"].values[::paso],
    rotation=35,
    ha="right",
    fontsize=8,
    color="#6b7db3",
)
ax5b.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax5b.tick_params(axis="y", colors="#6b7db3", labelsize=8)
ax5b.spines[:].set_visible(False)
ax5b.grid(axis="y", color="#2d3561", linewidth=0.5, linestyle="--")
ax5b.set_title("Evolución tasa de informalidad", color="#6b7db3", fontsize=9, pad=6)

plt.tight_layout(pad=1.5)
st.pyplot(fig5)
plt.close()

cambio_inf = tasa_inf[-1] - tasa_inf[0]
color_inf = "#ef5350" if cambio_inf > 0 else "#66bb6a"
signo_inf = "▲ Aumentó" if cambio_inf > 0 else "▼ Disminuyó"
st.markdown(
    f'<p style="color:{color_inf}; font-size:14px;">'
    f"Informalidad {signo_inf} {abs(cambio_inf):.1f} pp en el rango | "
    f"Última tasa: <b>{tasa_inf[-1]:.1f}%</b></p>",
    unsafe_allow_html=True,
)

# =========================================================
# 9.BLOQUE DE ANALÍTICA Y GRÁFICOS ESTADÍSTICOS (MATPLOTLIB)
# =========================================================
st.markdown("---")
st.header("📊 Comparativas Avanzadas")

col1, col2 = st.columns(2)

# COLUMNA 1: GRÁFICO DE TENDENCIA (Tu gráfica)
with col1:
    st.markdown("#### ¿La fuerza de trabajo potencial ha crecido?")

    fig1, ax1 = plt.subplots(figsize=(6, 3.5))
    fig1.patch.set_facecolor("#0f1117")
    ax1.set_facecolor("#0f1117")

    x = range(len(df_filtrado))
    y = df_filtrado["Fuerza de trabajo potencial"].values

    ax1.fill_between(x, y, alpha=0.15, color="#4db6ac")
    ax1.plot(x, y, color="#4db6ac", linewidth=2.5, marker="o", markersize=3)

    if len(df_filtrado) > 1:
        z = np.polyfit(list(x), y, 1)
        p = np.poly1d(z)
        ax1.plot(
            x,
            p(list(x)),
            "--",
            color="#80cbc4",
            linewidth=1.2,
            alpha=0.7,
            label="Tendencia",
        )
        ax1.legend(
            fontsize=8, facecolor="#1a1d2e", labelcolor="#b0bec5", framealpha=0.5
        )

    paso = max(1, len(df_filtrado) // 6)
    ax1.set_xticks(list(x)[::paso])
    ax1.set_xticklabels(
        df_filtrado["Periodo_str"].values[::paso],
        rotation=35,
        ha="right",
        fontsize=7,
        color="#6b7db3",
    )

    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v/1e6:.2f}M"))
    ax1.tick_params(axis="y", colors="#6b7db3", labelsize=8)
    ax1.spines[:].set_visible(False)
    ax1.grid(axis="y", color="#2d3561", linewidth=0.5, linestyle="--")

    st.pyplot(fig1)
    plt.close()

    cambio = y[-1] - y[0]
    pct = (cambio / y[0]) * 100 if y[0] != 0 else 0
    color_txt = "#4caf50" if cambio > 0 else "#ef5350"
    signo = "▲ Creció" if cambio > 0 else "▼ Disminuyó"
    st.markdown(
        f'<p style="color:{color_txt}; font-size:13px;">'
        f"{signo} {abs(pct):.1f}% en el rango filtrado "
        f"({y[0]/1e6:.2f}M → {y[-1]/1e6:.2f}M)</p>",
        unsafe_allow_html=True,
    )

# COLUMNA 2: ANÁLISIS DE CORRELACIÓN
with col2:
    st.markdown("#### ¿Los subocupados aumentan en períodos de crisis?")

    fig2, ax2 = plt.subplots(figsize=(6, 3.5))
    fig2.patch.set_facecolor("#0f1117")
    ax2.set_facecolor("#0f1117")

    x = range(len(df_filtrado))
    y_sub = df_filtrado["Subocupados"].values
    y_des = df_filtrado["Desocupados"].values

    ax2.plot(
        x,
        y_sub,
        color="#ffa726",
        linewidth=2.5,
        marker="o",
        markersize=3,
        label="Subocupados",
    )
    ax2.plot(
        x,
        y_des,
        color="#ef5350",
        linewidth=2.5,
        marker="s",
        markersize=3,
        label="Desocupados",
    )
    ax2.fill_between(x, y_sub, y_des, alpha=0.07, color="#ffffff")
    ax2.legend(fontsize=8, facecolor="#1a1d2e", labelcolor="#b0bec5", framealpha=0.5)

    ax2.set_xticks(list(x)[::paso])
    ax2.set_xticklabels(
        df_filtrado["Periodo_str"].values[::paso],
        rotation=35,
        ha="right",
        fontsize=7,
        color="#6b7db3",
    )
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v/1e3:.0f}k"))
    ax2.tick_params(axis="y", colors="#6b7db3", labelsize=8)
    ax2.spines[:].set_visible(False)
    ax2.grid(axis="y", color="#2d3561", linewidth=0.5, linestyle="--")

    st.pyplot(fig2)
    plt.close()

    if len(df_filtrado) > 1 and np.std(y_sub) > 0 and np.std(y_des) > 0:
        corr = np.corrcoef(y_sub, y_des)[0, 1]
        if corr > 0.6:
            msg = f"Alta correlación positiva ({corr:.2f}) — suben juntos en crisis."
            color_txt = "#ffa726"
        elif corr < -0.3:
            msg = f"Correlación negativa ({corr:.2f}) — cuando uno sube, el otro baja."
            color_txt = "#4db6ac"
        else:
            msg = f"Correlación baja ({corr:.2f}) — se mueven de forma independiente."
            color_txt = "#b0bec5"
    else:
        msg = "Datos insuficientes para calcular correlación estadística."
        color_txt = "#b0bec5"

    st.markdown(
        f'<p style="color:{color_txt}; font-size:13px;">📌 {msg}</p>',
        unsafe_allow_html=True,
    )

st.caption("Fuente: GEIH — DANE · Mercado laboral Bogotá")
