import pandas as pd
import streamlit as st

from pqrs import config
from pqrs.pipeline import cargar_archivo, detectar_columna_texto, ejecutar
from pqrs.reporte import generar_excel

# 1. Configuración de página institucional
st.set_page_config(
    page_title="Gestión Inteligente de PQRS | Alcaldía de Funza",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. Estilos CSS personalizados (Identidad institucional verde/dorado/neutro)
st.markdown(
    """
    <style>
    /* Encabezado institucional */
    .header-funza {
        background: linear-gradient(135deg, #0B4F32 0%, #147A4E 100%);
        padding: 1.6rem 2rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 1.5rem;
        border-bottom: 5px solid #D4AF37;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
    }
    .header-funza h1 {
        color: white !important;
        margin: 0;
        font-size: 1.9rem;
        font-weight: 700;
        letter-spacing: -0.5px;
    }
    .header-funza p {
        color: #E2F1EA;
        margin: 0.4rem 0 0 0;
        font-size: 1rem;
    }
    /* Tarjetas de KPIs */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 5px solid #147A4E;
        padding: 14px 18px;
        border-radius: 10px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
    }
    div[data-testid="stMetricLabel"] {
        font-weight: 600;
        color: #475569;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# Función para colorear los niveles de urgencia en la tabla
def estilo_urgencia(valor: str) -> str:
    estilos = {
        "Crítica": "background-color: #FEE2E2; color: #991B1B; font-weight: 700;",  # Rojo
        "Alta": "background-color: #FFEDD5; color: #9A3412; font-weight: 700;",     # Naranja
        "Media": "background-color: #FEF9C3; color: #854D0E; font-weight: 700;",    # Amarillo
        "Baja": "background-color: #DCFCE7; color: #166534; font-weight: 700;",     # Verde
    }
    return estilos.get(valor, "")


# 3. Barra lateral institucional (sin exposición de API Key)
with st.sidebar:
    st.markdown("### 🏛️ Alcaldía de Funza")
    st.caption("Cundinamarca · Oficina de Atención al Ciudadano")
    st.divider()

    st.markdown("#### Parámetros del Sistema")
    st.info(
        f"**Motor de IA:** `{config.MODELO}`\n\n"
        f"**Plazo legal estándar:** {config.DIAS_LEGALES} días hábiles\n\n"
        f"**Umbral de revisión:** < {int(config.UMBRAL_CONFIANZA * 100)}% confianza"
    )

    st.divider()
    st.caption(
        "Sistema de apoyo a la clasificación y priorización de PQRS. "
        "Los casos con baja confianza se enrutan automáticamente para validación humana."
    )

# 4. Banner Principal
st.markdown(
    """
    <div class="header-funza">
        <h1>Sistema Inteligente de Gestión de PQRS</h1>
        <p>Alcaldía Municipal de Funza · Clasificación automática por Secretaría, Nivel de Urgencia y Control de Tiempos (SLA)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# 5. Carga de archivo
with st.container(border=True):
    st.subheader("1. Carga de solicitudes ciudadanas")
    archivo = st.file_uploader(
        "Adjunte el archivo exportado desde el sistema de radicación (CSV o Excel)",
        type=["csv", "xlsx", "xls"],
    )

    if archivo:
        df_crudo = cargar_archivo(archivo, archivo.name)
        sugerida = detectar_columna_texto(df_crudo)
        cols = list(df_crudo.columns)

        c_col, c_info = st.columns([2, 3])
        with c_col:
            col = st.selectbox(
                "Seleccione la columna con el mensaje del ciudadano:",
                cols,
                index=cols.index(sugerida) if sugerida in cols else 0,
            )
        with c_info:
            st.write("")
            st.write("")
            st.success(f"Archivo cargado: **{len(df_crudo)} registros** listos para procesar.")

        with st.expander("Vista previa de los datos cargados (primeras 5 filas)"):
            st.dataframe(df_crudo.head(), use_container_width=True, hide_index=True)

        if st.button("Iniciar Clasificación Inteligente", type="primary", use_container_width=True):
            try:
                barra = st.progress(0.0, text="Iniciando análisis con IA…")
                df, kpis = ejecutar(
                    df_crudo,
                    col,
                    config.GEMINI_API_KEY,
                    progress_cb=lambda h, t: barra.progress(h / t, text=f"Procesando solicitudes: {h} de {t}…"),
                )
                barra.empty()
                st.session_state["resultado"] = (df, kpis)
                st.toast("¡Clasificación completada con éxito!")
            except Exception as e:
                st.error(f"Ocurrió un error durante el análisis: {e}")

# 6. Panel de Resultados
if "resultado" in st.session_state:
    df, kpis = st.session_state["resultado"]

    st.divider()
    st.subheader("Tablero Ejecutivo de Seguimiento")

    # Tarjetas de indicadores
    c = st.columns(5)
    c[0].metric("Total Radicadas", kpis["total"])
    c[1].metric(
        "Urgencia Crítica",
        kpis["criticas"],
        delta="Atención inmediata" if kpis["criticas"] > 0 else None,
        delta_color="inverse",
    )
    c[2].metric("Urgencia Alta", kpis["altas"])
    c[3].metric(
        "Fuera de Término",
        kpis["vencidas"],
        delta="Vencidas" if kpis["vencidas"] > 0 else "Al día",
        delta_color="inverse" if kpis["vencidas"] > 0 else "normal",
    )
    c[4].metric("A Revisión Humana", f"{kpis['pct_revision']}%")

    st.write("")

    # Organización en pestañas
    tab_resumen, tab_detalle = st.tabs(["Distribución y Estadísticas", "Bandeja de Gestión y Filtros"])

    with tab_resumen:
        g1, g2 = st.columns(2)
        with g1:
            with st.container(border=True):
                st.markdown("#### Carga por Secretaría / Dependencia")
                serie_sec = pd.Series(kpis["por_secretaria"]).sort_values(ascending=True)
                st.bar_chart(serie_sec, horizontal=True, color="#147A4E")
        with g2:
            with st.container(border=True):
                st.markdown("#### Distribución por Nivel de Urgencia")
                serie_urg = pd.Series(kpis["por_urgencia"])
                st.bar_chart(serie_urg, color="#D4AF37")

        if "por_tipo" in kpis:
            with st.container(border=True):
                st.markdown("#### Clasificación por Tipología de Solicitud")
                st.bar_chart(pd.Series(kpis["por_tipo"]), color="#0B4F32")

    with tab_detalle:
        st.markdown("#### Filtrar bandeja de entrada")
        f1, f2, f3 = st.columns(3)
        sec = f1.multiselect("Secretaría responsable", sorted(df["secretaria"].unique()), placeholder="Todas las secretarías")
        urg = f2.multiselect("Nivel de urgencia", config.URGENCIAS, placeholder="Todas las urgencias")
        solo_revision = f3.checkbox("Mostrar solo casos que requieren revisión humana")

        vista = df.copy()
        if sec:
            vista = vista[vista["secretaria"].isin(sec)]
        if urg:
            vista = vista[vista["urgencia"].isin(urg)]
        if solo_revision and "requiere_revision" in vista.columns:
            vista = vista[vista["requiere_revision"]]

        st.caption(f"Mostrando **{len(vista)}** de **{len(df)}** solicitudes.")

        # Aplicar estilos de color a la columna 'urgencia'
        vista_estilizada = vista.style.map(estilo_urgencia, subset=["urgencia"])

        st.dataframe(
            vista_estilizada,
            use_container_width=True,
            hide_index=True,
            column_config={
                "confianza": st.column_config.ProgressColumn(
                    "Confianza IA",
                    help="Nivel de seguridad del modelo en la clasificación",
                    format="%.0f%%",
                    min_value=0,
                    max_value=1,
                ),
                "urgencia": st.column_config.TextColumn("Urgencia"),
                "secretaria": st.column_config.TextColumn("Secretaría Asignada"),
                "resumen": st.column_config.TextColumn("Síntesis del Caso", width="large"),
            },
        )

        st.write("")
        col_btn, _ = st.columns([1, 2])
        with col_btn:
            st.download_button(
                "Descargar Reporte Oficial en Excel (.xlsx)",
                generar_excel(vista),
                file_name="reporte_pqrs_funza.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
            )