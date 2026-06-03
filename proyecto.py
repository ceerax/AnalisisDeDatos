import matplotlib.pyplot as plt  # Para la creación y personalización de los gráficos estáticos
import matplotlib.ticker as mticker  # Para darle formato a los ejes de los gráficos (ej. números a Millones 'M' o miles 'k')
import numpy as np  # Para cálculos matemáticos avanzados (línea de tendencia y correlaciones)
import pandas as pd  # Para la manipulación, limpieza y filtrado de la base de datos (DataFrames)
import seaborn as sns  # Librería basada en matplotlib para optimizar estilos visuales
import streamlit as st  # Framework principal para construir la interfaz web interactiva

# =========================================================
# 1. CONFIGURACIÓN DE LA PÁGINA
# =========================================================
# Configura los parámetros iniciales de la pestaña del navegador
st.set_page_config(
    page_title="Mercado Laboral Bogotá",  # Título que se muestra en la pestaña del navegador
    page_icon="📊",  # Ícono de la pestaña
    layout="wide",  # Distribución de pantalla completa (aprovecha mejor el espacio)
    initial_sidebar_state="expanded",  # Forza a que la barra lateral de filtros aparezca abierta al cargar
)
st.title(
    "📊 Dashboard del Mercado Laboral - Bogotá"
)  # Título principal visible en la web

# =========================================================
# 2. CARGAR Y PREPROCESAR DATOS
# =========================================================
# Lee el archivo Excel. Asegúrate de que el archivo 'DB_ML.xlsx' esté en la misma carpeta que este script.
df_ventas = pd.read_excel("DB_ML.xlsx")

# ORDEN CRONOLÓGICO: Organiza los datos de menor a mayor periodo.
# Esto garantiza que la última fila (.iloc[-1]) represente rigurosamente el dato más reciente de la historia.
if "Periodo" in df_ventas.columns:
    df_ventas = df_ventas.sort_values(by="Periodo").reset_index(drop=True)

# Crea una columna de texto combinando el código de periodo y el nombre del trimestre para usarla en los gráficos
df_ventas["Periodo_str"] = (
    df_ventas["Periodo"].astype(str)
    + " "
    + df_ventas["Trimestre móvil cronológico"].astype(str)
)


# FUNCIÓN AUXILIAR: Extrae el año numérico de la columna "Trimestre móvil cronológico"
# Maneja casos donde el texto tiene guiones (ej. "2024-03" -> 2024) para poder usar el año como un filtro limpio
def extraer_anio(val):
    val = str(val).strip()
    if "-" in val:
        return int(val.split("-")[0].strip())
    return int(val.strip())


# Aplica la función de extracción fila por fila y guarda el resultado en una nueva columna llamada "Año"
df_ventas["Año"] = df_ventas["Trimestre móvil cronológico"].apply(extraer_anio)

# =========================================================
# 3. BARRA LATERAL — LOS 2 FILTROS FÁCILES DE EXPLICAR
# =========================================================
st.sidebar.header("Filtros Principales 🔍")
st.sidebar.markdown("---")

# FILTRO 1: Obtiene los años únicos ordenados y crea un selector múltiple.
# Al pasar 'default=años_disponibles', la aplicación arranca mostrando todos los años cargados.
años_disponibles = sorted(df_ventas["Año"].unique())
años_sel = st.sidebar.multiselect(
    "📅 Selecciona el Año(s)",
    options=años_disponibles,
    default=años_disponibles,
)

# FILTRO 2: Obtiene los trimestres únicos. Usa 'format_func' para transformar el número entero a texto elegante en la lista.
trimestres_disponibles = sorted(df_ventas["Trimestre"].unique())
trim_sel = st.sidebar.multiselect(
    "📆 Selecciona el Trimestre(s)",
    options=trimestres_disponibles,
    default=trimestres_disponibles,
    format_func=lambda x: f"Trimestre {x}",  # Convierte ej: 1 en "Trimestre 1"
)

# =========================================================
# 4. APLICACIÓN DE FILTROS AND CONTROL DE ERRORES
# =========================================================
# CONTROL DE VACÍO: Si el usuario desmarca todos los años o trimestres, detiene la app con un mensaje amistoso.
if not años_sel or not trim_sel:
    st.warning("⚠️ Por favor, selecciona al menos un Año y un Trimestre.")
    st.stop()  # Detiene la ejecución del script inmediatamente

# VECTORIZACIÓN CON PANDAS: Filtra la base de datos original usando la condición lógica .isin()
df_filtrado = df_ventas[
    df_ventas["Año"].isin(años_sel) & df_ventas["Trimestre"].isin(trim_sel)
].reset_index(drop=True)

# CONTROL DE COMBINACIÓN VACÍA: Si los filtros seleccionados no cruzan ningún dato real en el Excel.
if df_filtrado.empty:
    st.warning(
        "⚠️ No hay datos disponibles para la combinación de filtros seleccionada."
    )
    st.stop()

# Muestra en la barra lateral un contador dinámico con los registros que sobrevivieron al filtro
st.sidebar.markdown("---")
st.sidebar.markdown(f"📊 **{len(df_filtrado)}** registros encontrados")

# =========================================================
# 5. ESTILOS CSS GLOBALES Y RENDERIZADO DE KPIS (REACTIVO)
# =========================================================
st.markdown("---")

# INYECCIÓN CSS: Modifica el DOM de Streamlit para aplicar un fondo oscuro premium (#1a1d2e),
# bordes suavizados y colores tipográficos corporativos a los componentes st.metric nativos.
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
    </style>
    """,
    unsafe_allow_html=True,
)

# SELECCIÓN DE FILAS PARA CÁLCULO DE VARIACIONES (DELTAS):
# 'ultimo' toma la última fila del conjunto filtrado (periodo actual en pantalla)
ultimo = df_filtrado.iloc[-1]
# 'penultimo' toma la fila inmediatamente anterior para comparar el cambio. Si solo hay 1 fila, usa la misma.
penultimo = df_filtrado.iloc[-2] if len(df_filtrado) > 1 else df_filtrado.iloc[0]

# Divide la pantalla horizontalmente en 4 columnas idénticas para colocar los indicadores
k1, k2, k3, k4 = st.columns(4)


# FUNCIÓN DE KPIS: Automatiza el cálculo del valor, la diferencia y la asignación correcta del color de la flecha.
def mostrar_metric_dinamica(columna_st, titulo, columna_df, icono, invertir=False):
    val = float(ultimo[columna_df])
    ant = float(penultimo[columna_df])
    diff = val - ant  # Calcula el cambio aritmético simple entre periodos

    with columna_st:
        st.metric(
            label=f"{icono} {titulo}",
            value=f"{val:.1f}%",
            # Muestra la variación porcentual con un formato explícito de signo (+ o -)
            delta=f"{diff:+.2f}% vs anterior" if abs(diff) >= 0.001 else "Sin cambios",
            # LÓGICA ECONÓMICA: 'invertir=True' significa que si el indicador SUBE es MALO (flecha roja, ej: Desocupación)
            delta_color="normal" if not invertir else "inverse",
        )


# RENDERIZADO DE CONTENEDORES: Asigna cada métrica a su respectiva columna con su comportamiento correspondiente
mostrar_metric_dinamica(
    k1, "Tasa de ocupación", "Tasa de ocupacion", "💼", invertir=False
)  # Subir es bueno (Verde)
mostrar_metric_dinamica(
    k2, "Tasa de desocupación", "Tasa de desocupacion", "📉", invertir=True
)  # Subir es malo (Rojo)
mostrar_metric_dinamica(
    k3, "Tasa de informalidad", "Tasa  de informalidad DANE ", "🏪", invertir=True
)  # Subir es malo (Rojo)
mostrar_metric_dinamica(
    k4,
    "Tasa global de participación",
    "Tasa global de participacion",
    "👥",
    invertir=False,
)  # Subir es bueno (Verde)

# =========================================================
# 6. TABLA DE CONSULTA EXPANDIBLE
# =========================================================
st.markdown("---")
# Crea un contenedor colapsable para no saturar la vista principal del Dashboard
with st.expander("📋 Ver tabla de datos filtrada"):
    st.dataframe(
        # Elimina la columna 'Año' generada artificialmente para mostrar la tabla limpia e idéntica al archivo original
        df_filtrado.drop(columns=["Año"], errors="ignore"),
        use_container_width=True,  # Ajusta la tabla automáticamente al ancho total de la pantalla
    )

# =========================================================
# 7. BLOQUE DE ANALÍTICA Y GRÁFICOS ESTADÍSTICOS
# =========================================================
st.markdown("---")
st.markdown("### 📊 Comparativas")

col1, col2 = st.columns(2)  # Divide la sección en dos mitades simétricas

# ---------------------------------------------------------
# COLUMNA 1: GRÁFICO DE TENDENCIA (ÁREA Y LÍNEA)
# ---------------------------------------------------------
with col1:
    st.markdown("#### ¿La fuerza de trabajo potencial ha crecido?")

    fig1, ax1 = plt.subplots(
        figsize=(6, 3.5)
    )  # Crea el lienzo del gráfico con proporciones balanceadas
    fig1.patch.set_facecolor(
        "#0f1117"
    )  # Cambia el fondo exterior para que haga juego con el tema oscuro de la app
    ax1.set_facecolor("#0f1117")  # Cambia el fondo interior del gráfico

    x = range(len(df_filtrado))
    y = df_filtrado["Fuerza de trabajo potencial"].values

    ax1.fill_between(
        x, y, alpha=0.15, color="#4db6ac"
    )  # Pinta un área sombreada bajo la curva para mejorar la estética visual
    ax1.plot(
        x, y, color="#4db6ac", linewidth=2.5, marker="o", markersize=3
    )  # Dibuja la línea principal de datos

    # REGRESIÓN LINEAL (LÍNEA DE TENDENCIA):
    if len(df_filtrado) > 1:
        z = np.polyfit(
            list(x), y, 1
        )  # Encuentra la pendiente y la intersección matemática óptima (Mínimos Cuadrados)
        p = np.poly1d(z)  # Construye la ecuación matemática lineal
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

    # FORMATEO DE EJES: Evita la superposición de textos en el eje X cuando hay muchos periodos visibles
    paso = max(
        1, len(df_filtrado) // 6
    )  # Elige saltos lógicos en el eje X para que no se amontonen las etiquetas
    ax1.set_xticks(list(x)[::paso])
    ax1.set_xticklabels(
        df_filtrado["Periodo_str"].values[::paso],
        rotation=35,
        ha="right",
        fontsize=7,
        color="#6b7db3",
    )

    # Convierte números enteros gigantes (ej: 2500000) a formato abreviado legible (ej: 2.50M)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v/1e6:.2f}M"))
    ax1.tick_params(axis="y", colors="#6b7db3", labelsize=8)
    ax1.spines[:].set_visible(
        False
    )  # Remueve los bordes rígidos de la caja del gráfico para darle un estilo minimalista moderno
    ax1.grid(
        axis="y", color="#2d3561", linewidth=0.5, linestyle="--"
    )  # Añade cuadrícula horizontal de guía

    st.pyplot(fig1)  # Envía el gráfico de Matplotlib a la interfaz de Streamlit
    plt.close()  # Libera la memoria del servidor destruyendo el objeto del gráfico

    # MENSAJE DE CONCLUSIÓN DINÁMICO: Calcula el crecimiento o descenso neto porcentual entre el inicio y fin del filtro actual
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

# ---------------------------------------------------------
# COLUMNA 2: ANÁLISIS DE CORRELACIÓN DE VARIABLES
# ---------------------------------------------------------
with col2:
    st.markdown("#### ¿Los subocupados aumentan en períodos de crisis?")

    fig2, ax2 = plt.subplots(figsize=(6, 3.5))
    fig2.patch.set_facecolor("#0f1117")
    ax2.set_facecolor("#0f1117")

    x = range(len(df_filtrado))
    y_sub = df_filtrado["Subocupados"].values
    y_des = df_filtrado["Desocupados"].values

    # Grafica dos series independientes en el mismo plano para comparar sus trayectorias visuales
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
    ax2.fill_between(
        x, y_sub, y_des, alpha=0.07, color="#ffffff"
    )  # Sombra elegante entre ambas líneas
    ax2.legend(fontsize=8, facecolor="#1a1d2e", labelcolor="#b0bec5", framealpha=0.5)

    # Configuración de apariencia estética de los ejes
    ax2.set_xticks(list(x)[::paso])
    ax2.set_xticklabels(
        df_filtrado["Periodo_str"].values[::paso],
        rotation=35,
        ha="right",
        fontsize=7,
        color="#6b7db3",
    )
    # Convierte números de miles (ej: 450000) a formato abreviado (ej: 450k)
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v/1e3:.0f}k"))
    ax2.tick_params(axis="y", colors="#6b7db3", labelsize=8)
    ax2.spines[:].set_visible(False)
    ax2.grid(axis="y", color="#2d3561", linewidth=0.5, linestyle="--")

    st.pyplot(fig2)
    plt.close()

    # COEFICIENTE DE CORRELACIÓN DE PEARSON:
    # Calcula matemáticamente el grado de relación estadística entre las dos variables en el tiempo.
    if len(df_filtrado) > 1 and np.std(y_sub) > 0 and np.std(y_des) > 0:
        corr = np.corrcoef(y_sub, y_des)[
            0, 1
        ]  # Devuelve un número indexado entre -1 y 1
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

# Pie de página con créditos a la entidad que recolectó los datos macroeconómicos (DANE)
st.caption("Fuente: GEIH — DANE · Mercado laboral Bogotá")
