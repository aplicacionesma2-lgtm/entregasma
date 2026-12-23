"""
Panel de Registro de Entrega de Productos Terminados & KPIs
------------------------------------------------------------
Lee los registros desde Google Sheets mediante gspread nativo, gestiona
la exploración de entregas, exportación a PDF por fecha y un Dashboard
de Indicadores Ejecutivo con gráficos de Plotly y Curva Pareto (ABC).
"""

from datetime import datetime
from io import BytesIO

import gspread
import pandas as pd
import plotly.express as px
import streamlit as st
from google.oauth2.service_account import Credentials
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# --------------------------------------------------------------------------
# Configuración general de la página
# --------------------------------------------------------------------------
st.set_page_config(
    page_title="Entrega de Productos Terminados",
    page_icon="📦",
    layout="wide",
)

if "pagina_actual" not in st.session_state:
    st.session_state.pagina_actual = "registro"

# --------------------------------------------------------------------------
# Estilos CSS (Estilo Ejecutivo + Encabezado nativo oculto + 4 esquinas)
# --------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500;600;700&display=swap');

    /* Ocultar encabezado y barra superior nativa de Streamlit */
    header[data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    #MainMenu {
        display: none !important;
        visibility: hidden !important;
    }

    html, body, [class*="css"] {
        font-family: 'IBM Plex Sans', sans-serif;
        background-color: #F8FAFC;
    }

    .block-container {
        padding-top: 2rem !important;
        padding-bottom: 2.5rem !important;
    }

    /* Banner superior con las 4 esquinas redondeadas */
    .hero-banner {
        position: relative;
        background: linear-gradient(95deg, #251B8C 0%, #3725A8 55%, #4A2BC2 100%) !important;
        border-radius: 18px !important;
        overflow: hidden !important;
        padding: 24px 28px 36px 28px !important;
        color: #FFFFFF !important;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 16px;
        box-shadow: 0 10px 25px -5px rgba(37, 27, 140, 0.25);
        margin-bottom: 1.1rem;
    }
    .hero-kicker {
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 1.4px;
        text-transform: uppercase;
        color: #C7D2FE;
        margin-bottom: 4px;
    }
    .hero-title {
        font-size: 1.95rem;
        font-weight: 700;
        line-height: 1.15;
        color: #FFFFFF;
        margin: 0;
    }
    .hero-chips {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
    }
    .hero-chip {
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.24);
        color: #FFFFFF;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 6px 12px;
        border-radius: 999px;
        backdrop-filter: blur(6px);
    }
    .hero-updated {
        position: absolute;
        right: 22px;
        bottom: 10px;
        font-size: 0.72rem;
        font-weight: 500;
        color: rgba(255, 255, 255, 0.88);
        letter-spacing: 0.2px;
    }

    /* Tarjetas con acento lateral izquierdo */
    .exec-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left-width: 5px;
        border-left-style: solid;
        border-radius: 14px;
        padding: 18px 20px;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        height: 100%;
    }
    .accent-indigo { border-left-color: #3730A3; }
    .accent-amber  { border-left-color: #D97706; }
    .accent-blue   { border-left-color: #2563EB; }
    .accent-violet { border-left-color: #7C3AED; }
    .accent-green  { border-left-color: #059669; }
    .accent-red    { border-left-color: #DC2626; }
    .accent-cyan   { border-left-color: #0891B2; }

    .exec-card-top {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 8px;
    }
    .exec-value {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 1.85rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.1;
    }
    .exec-label {
        font-size: 0.86rem;
        font-weight: 700;
        color: #1E293B;
        margin-top: 8px;
    }
    .exec-sub {
        font-size: 0.76rem;
        color: #64748B;
        margin-top: 4px;
    }

    /* Badges de estado */
    .badge-critico {
        background: #FEE2E2;
        color: #B91C1C;
        font-size: 0.65rem;
        font-weight: 700;
        padding: 3px 8px;
        border-radius: 999px;
        letter-spacing: 0.5px;
        text-transform: uppercase;
        white-space: nowrap;
    }
    .badge-atencion {
        background: #FEF3C7;
        color: #B45309;
        font-size: 0.65rem;
        font-weight: 700;
        padding: 3px 8px;
        border-radius: 999px;
        letter-spacing: 0.5px;
        text-transform: uppercase;
        white-space: nowrap;
    }
    .badge-meta {
        background: #D1FAE5;
        color: #047857;
        font-size: 0.65rem;
        font-weight: 700;
        padding: 3px 8px;
        border-radius: 999px;
        letter-spacing: 0.5px;
        text-transform: uppercase;
        white-space: nowrap;
    }

    /* Contenedor de filtros y secciones */
    .filter-panel {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 16px 20px 8px 20px;
        margin-bottom: 1.25rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.03);
    }
    .section-title {
        font-weight: 700;
        font-size: 1.05rem;
        color: #0F172A;
        margin: 1.4rem 0 0.6rem 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------
# Función para Generar Análisis Pareto (Curva ABC en dos gráficos limpios)
# --------------------------------------------------------------------------
def crear_grafico_pareto(df_input: pd.DataFrame):
    """
    Genera el análisis Pareto (Top SKUs por Volumen y Porcentaje Acumulado)
    utilizando dos gráficos limpios e independientes para evitar conflictos en Plotly.
    """
    if df_input is None or df_input.empty:
        return None

    df_pareto = (
        df_input.groupby("Descripción del artículo")["Cantidad"]
        .sum()
        .reset_index()
        .sort_values("Cantidad", ascending=False)
    )

    total_vol = df_pareto["Cantidad"].sum()
    if total_vol == 0:
        return None

    df_pareto["% Acumulado"] = (df_pareto["Cantidad"].cumsum() / total_vol) * 100
    df_plot = df_pareto.head(20).copy()

    fig_barras = px.bar(
        df_plot,
        x="Descripción del artículo",
        y="Cantidad",
        title="Volumen Entregado por Producto (Top 20 SKUs)",
        labels={
            "Descripción del artículo": "Producto",
            "Cantidad": "Unidades Entregadas",
        },
        color_discrete_sequence=["#251B8C"],
    )
    fig_barras.update_layout(
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        xaxis=dict(tickangle=-45),
        margin=dict(l=10, r=10, t=40, b=80),
        height=350,
    )

    fig_linea = px.line(
        df_plot,
        x="Descripción del artículo",
        y="% Acumulado",
        title="Curva de Porcentaje Acumulado Pareto (Meta: 80%)",
        labels={
            "Descripción del artículo": "Producto",
            "% Acumulado": "% Acumulado",
        },
        markers=True,
        color_discrete_sequence=["#D97706"],
    )
    fig_linea.add_hline(
        y=80,
        line_dash="dash",
        line_color="#DC2626",
        annotation_text="Corte 80%",
        annotation_position="bottom right",
    )
    fig_linea.update_layout(
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        xaxis=dict(tickangle=-45),
        yaxis=dict(range=[0, 105]),
        margin=dict(l=10, r=10, t=40, b=80),
        height=350,
    )

    return fig_barras, fig_linea


# --------------------------------------------------------------------------
# Función PDF con pivote por Fecha (Landscape)
# --------------------------------------------------------------------------
def generar_pdf_resumen_por_fecha(df_pivote: pd.DataFrame, filtros_info: str) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        rightMargin=0.8 * cm,
        leftMargin=0.8 * cm,
        topMargin=0.8 * cm,
        bottomMargin=0.8 * cm,
    )

    story = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=14,
        textColor=colors.HexColor("#251B8C"),
        spaceAfter=2,
    )

    subtitle_style = ParagraphStyle(
        "DocSubTitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        textColor=colors.HexColor("#5A6B7A"),
        spaceAfter=6,
    )

    cell_header_style = ParagraphStyle(
        "HeaderCell",
        fontName="Helvetica-Bold",
        fontSize=7,
        textColor=colors.white,
        alignment=1,
    )

    cell_header_left = ParagraphStyle(
        "HeaderCellLeft",
        fontName="Helvetica-Bold",
        fontSize=7,
        textColor=colors.white,
        alignment=0,
    )

    cell_body_left = ParagraphStyle(
        "BodyCellLeft",
        fontName="Helvetica",
        fontSize=6.5,
        leading=8,
        textColor=colors.HexColor("#1B2A38"),
        alignment=0,
    )

    cell_body_center = ParagraphStyle(
        "BodyCellCenter",
        fontName="Helvetica",
        fontSize=6.5,
        leading=8,
        textColor=colors.HexColor("#1B2A38"),
        alignment=1,
    )

    fecha_emision = datetime.now().strftime("%d/%m/%Y %H:%M")
    story.append(Paragraph("Resumen de Entregas por Artículo y Día", title_style))
    story.append(Paragraph(f"Filtros: {filtros_info} | Generado el: {fecha_emision}", subtitle_style))
    story.append(Spacer(1, 4))

    columnas = list(df_pivote.columns)
    headers = []
    for col in columnas:
        if col in ["Número de artículo", "Descripción del artículo"]:
            headers.append(Paragraph(col, cell_header_left))
        else:
            headers.append(Paragraph(str(col), cell_header_style))

    table_data = [headers]

    for _, row in df_pivote.iterrows():
        fila = []
        for col in columnas:
            val = row[col]
            if col in ["Número de artículo", "Descripción del artículo"]:
                fila.append(Paragraph(str(val), cell_body_left))
            else:
                txt_val = f"{val:,.0f}" if val > 0 else "-"
                fila.append(Paragraph(txt_val, cell_body_center))
        table_data.append(fila)

    num_fechas = len(columnas) - 2
    ancho_disponible = 26.3 * cm
    ancho_codigo = 2.8 * cm
    ancho_desc = 7.5 * cm

    if num_fechas > 0:
        ancho_fecha = min(2.5 * cm, (ancho_disponible - ancho_codigo - ancho_desc) / num_fechas)
    else:
        ancho_fecha = 2.0 * cm

    col_widths = [ancho_codigo, ancho_desc] + [ancho_fecha] * num_fechas

    table = Table(table_data, colWidths=col_widths, repeatRows=1)

    ts = TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#251B8C")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ]
    )
    table.setStyle(ts)
    story.append(table)

    doc.build(story)
    buffer.seek(0)
    return buffer


# --------------------------------------------------------------------------
# Carga NATIVA de datos y última actualización con gspread
# --------------------------------------------------------------------------
REQUIRED_COLS = [
    "Número de documento",
    "Status de documento",
    "Fecha de vencimiento",
    "Número de artículo",
    "Descripción del artículo",
    "Cantidad",
    "De código de almacén",
    "Código de almacén",
    "CantidadAtendida",
    "CantidadPendiente",
]


def _get_gspread_spreadsheet():
    sec_gsheets = st.secrets["connections"]["gsheets"]
    credentials_dict = dict(sec_gsheets)

    if "private_key" in credentials_dict:
        pk = str(credentials_dict["private_key"])
        credentials_dict["private_key"] = pk.replace("\\n", "\n")

    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]

    creds = Credentials.from_service_account_info(credentials_dict, scopes=scopes)
    client = gspread.authorize(creds)
    spreadsheet_url = credentials_dict.get("spreadsheet")
    return client.open_by_url(spreadsheet_url)


@st.cache_data(ttl=300, show_spinner="Cargando datos desde Google Sheets…")
def load_data() -> tuple[pd.DataFrame, str]:
    ultima_actualizacion = "Sin registro"
    try:
        sh = _get_gspread_spreadsheet()
        worksheet = sh.worksheet("Sheet1")
        data = worksheet.get_all_records()
        df = pd.DataFrame(data)

        try:
            ws_meta = sh.worksheet("Meta")
            val_meta = ws_meta.acell("B1").value
            if val_meta and str(val_meta).strip():
                ultima_actualizacion = str(val_meta).strip()
        except Exception:
            ultima_actualizacion = "Sin registro"
    except Exception as e:
        st.error(f"Error al conectar con Google Sheets: {e}")
        st.stop()

    df = df.dropna(how="all")
    faltantes = [c for c in REQUIRED_COLS if c not in df.columns]
    if faltantes:
        st.error("Faltan columnas en la hoja de cálculo: " + ", ".join(faltantes))
        st.stop()

    df["Fecha de vencimiento"] = pd.to_datetime(
        df["Fecha de vencimiento"], errors="coerce"
    ).dt.date

    for col in ["Cantidad", "CantidadAtendida", "CantidadPendiente"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["De código de almacén"] = df["De código de almacén"].astype(str).str.strip()
    df["Código de almacén"] = df["Código de almacén"].astype(str).str.strip()
    df["Status de documento"] = df["Status de documento"].astype(str).str.strip()
    df["Número de documento"] = df["Número de documento"].astype(str).str.strip()
    df["Número de artículo"] = df["Número de artículo"].astype(str).str.strip()
    df["Descripción del artículo"] = df["Descripción del artículo"].astype(str).str.strip()

    if "Negocio" in df.columns:
        df["Negocio"] = df["Negocio"].astype(str).str.strip()

    excluir = (
        (df["Status de documento"] == "C")
        & (df["CantidadPendiente"] > 0)
        & (df["CantidadAtendida"] == 0)
    )
    df = df[~excluir]
    return df, ultima_actualizacion


df, ultima_actualizacion = load_data()

if df.empty:
    st.warning("No quedaron registros disponibles.")
    st.stop()

# ==========================================================================
# BANNER EJECUTIVO SUPERIOR Y NAVEGACIÓN DE VISTA
# ==========================================================================
fechas_base = pd.to_datetime(df["Fecha de vencimiento"].dropna())
min_f_base = fechas_base.min().strftime("%d/%m/%Y") if not fechas_base.empty else "-"
max_f_base = fechas_base.max().strftime("%d/%m/%Y") if not fechas_base.empty else "-"
total_docs_base = df["Número de documento"].nunique()

if st.session_state.pagina_actual == "registro":
    titulo_banner = "Entrega de productos terminados"
    kicker_banner = "LOGÍSTICA · DESPACHO Y ALMACENES"
    vista_chip = "Vista: Registro"
else:
    titulo_banner = "Indicadores operativos y KPIs"
    kicker_banner = "LOGÍSTICA · ANALÍTICA Y CURVA ABC"
    vista_chip = "Vista: KPIs"

st.markdown(
    f"""
    <div class="hero-banner">
        <div>
            <div class="hero-kicker">{kicker_banner}</div>
            <h1 class="hero-title">{titulo_banner}</h1>
        </div>
        <div class="hero-chips">
            <span class="hero-chip">Vencimiento {min_f_base} al {max_f_base}</span>
            <span class="hero-chip">{total_docs_base:,} documentos</span>
            <span class="hero-chip">{vista_chip}</span>
        </div>
        <div class="hero-updated">Última actualización Sheets: {ultima_actualizacion}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

_, col_btn = st.columns([4.5, 1.5])
with col_btn:
    if st.session_state.pagina_actual == "registro":
        if st.button("📊 Ver Dashboard KPIs", use_container_width=True, type="primary"):
            st.session_state.pagina_actual = "kpis"
            st.rerun()
    else:
        if st.button("📦 Volver a Registro", use_container_width=True, type="secondary"):
            st.session_state.pagina_actual = "registro"
            st.rerun()

# ==========================================================================
# VISTA 1: REGISTRO DE ENTREGAS Y TABLAS
# ==========================================================================
if st.session_state.pagina_actual == "registro":

    fechas_validas = pd.to_datetime(df["Fecha de vencimiento"].dropna())
    min_fecha = fechas_validas.min().date() if not fechas_validas.empty else datetime.now().date()
    max_fecha = fechas_validas.max().date() if not fechas_validas.empty else datetime.now().date()

    st.markdown('<div class="filter-panel">', unsafe_allow_html=True)
    col1, col2, col3, col_neg_reg = st.columns([2, 1.5, 1.5, 1.5])

    with col1:
        rango_fechas = st.date_input(
            "Fecha de vencimiento",
            value=(min_fecha, max_fecha),
            min_value=min_fecha,
            max_value=max_fecha,
            format="DD/MM/YYYY",
            key="reg_fechas",
        )

    if isinstance(rango_fechas, (tuple, list)) and len(rango_fechas) == 2:
        f_inicio, f_fin = rango_fechas
        df_fecha = df[
            (pd.to_datetime(df["Fecha de vencimiento"]) >= pd.to_datetime(f_inicio))
            & (pd.to_datetime(df["Fecha de vencimiento"]) <= pd.to_datetime(f_fin))
        ]
    elif isinstance(rango_fechas, (tuple, list)) and len(rango_fechas) == 1:
        df_fecha = df[pd.to_datetime(df["Fecha de vencimiento"]) == pd.to_datetime(rango_fechas[0])]
    else:
        df_fecha = df.copy()

    with col2:
        de_almacenes = ["TODOS"] + sorted(df_fecha["De código de almacén"].dropna().unique())
        de_almacen_sel = st.selectbox("Almacén origen", options=de_almacenes, key="reg_de_alm")

    df_de_almacen = (
        df_fecha
        if de_almacen_sel == "TODOS"
        else df_fecha[df_fecha["De código de almacén"] == de_almacen_sel]
    )

    with col3:
        almacenes = sorted(df_de_almacen["Código de almacén"].dropna().unique())
        almacenes_sel = st.multiselect(
            "Almacén destino", options=almacenes, default=[], key="reg_a_alm"
        )

    df_almacen = (
        df_de_almacen
        if not almacenes_sel
        else df_de_almacen[df_de_almacen["Código de almacén"].isin(almacenes_sel)]
    )

    with col_neg_reg:
        opciones_negocio_reg = (
            ["TODOS"]
            + sorted([x for x in df_almacen["Negocio"].dropna().unique() if str(x) != "nan"])
            if "Negocio" in df_almacen.columns
            else ["TODOS", "B2B", "B2C", "CAMPAÑA", "SALADO", "FROYO"]
        )
        negocio_sel_reg = st.selectbox("Negocio", options=opciones_negocio_reg, key="reg_negocio")

    df_negocio_reg = (
        df_almacen
        if negocio_sel_reg == "TODOS"
        else df_almacen[df_almacen["Negocio"] == negocio_sel_reg]
    )

    col4, col5, col6 = st.columns(3)

    with col4:
        doc_sel = st.text_input("Número de documento", value="", placeholder="Ej: 105423")

    with col5:
        art_sel = st.text_input("Número de artículo", value="", placeholder="Ej: M6020039")

    with col6:
        desc_sel = st.text_input("Descripción del artículo", value="", placeholder="Ej: ALFAJOR")

    st.markdown("</div>", unsafe_allow_html=True)

    df_sel = df_negocio_reg.copy()

    if doc_sel.strip():
        df_sel = df_sel[
            df_sel["Número de documento"].str.contains(doc_sel.strip(), case=False, na=False)
        ]

    if art_sel.strip():
        df_sel = df_sel[
            df_sel["Número de artículo"].str.contains(art_sel.strip(), case=False, na=False)
        ]

    if desc_sel.strip():
        df_sel = df_sel[
            df_sel["Descripción del artículo"].str.contains(desc_sel.strip(), case=False, na=False)
        ]

    n_documentos = df_sel["Número de documento"].nunique()
    n_articulos = df_sel["Número de artículo"].nunique()
    cantidad_total = df_sel["Cantidad"].sum()
    cantidad_pendiente_total = df_sel["CantidadPendiente"].sum()

    badge_pend = (
        '<span class="badge-critico">CRÍTICO</span>'
        if cantidad_pendiente_total > 0
        else '<span class="badge-meta">AL DÍA</span>'
    )

    m1, m2, m3, m4 = st.columns(4)

    with m1:
        st.markdown(
            f"""
            <div class="exec-card accent-indigo">
                <div class="exec-card-top">
                    <div class="exec-value">{n_documentos:,}</div>
                </div>
                <div class="exec-label">Documentos</div>
                <div class="exec-sub">Órdenes / entregas filtradas</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m2:
        st.markdown(
            f"""
            <div class="exec-card accent-amber">
                <div class="exec-card-top">
                    <div class="exec-value">{n_articulos:,}</div>
                </div>
                <div class="exec-label">Artículos distintos</div>
                <div class="exec-sub">SKUs con movimiento</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m3:
        st.markdown(
            f"""
            <div class="exec-card accent-green">
                <div class="exec-card-top">
                    <div class="exec-value">{cantidad_total:,.0f}</div>
                    <span class="badge-meta">VOLUMEN</span>
                </div>
                <div class="exec-label">Cantidad total</div>
                <div class="exec-sub">Unidades programadas / entregadas</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m4:
        st.markdown(
            f"""
            <div class="exec-card accent-red">
                <div class="exec-card-top">
                    <div class="exec-value">{cantidad_pendiente_total:,.0f}</div>
                    {badge_pend}
                </div>
                <div class="exec-label">Cantidad pendiente</div>
                <div class="exec-sub">Saldo por atender</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-title">Detalle de Entregas</div>', unsafe_allow_html=True)
    tabla_cols = [
        "Número de documento",
        "Fecha de vencimiento",
        "Número de artículo",
        "Descripción del artículo",
        "Cantidad",
        "CantidadAtendida",
        "CantidadPendiente",
    ]
    if "Negocio" in df_sel.columns:
        tabla_cols.append("Negocio")

    st.dataframe(
        df_sel[tabla_cols].sort_values("Número de documento"),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Fecha de vencimiento": st.column_config.DateColumn(format="DD/MM/YYYY"),
            "Cantidad": st.column_config.NumberColumn(format="%.2f"),
            "CantidadAtendida": st.column_config.NumberColumn(format="%.2f"),
            "CantidadPendiente": st.column_config.NumberColumn(format="%.2f"),
        },
    )

    st.markdown(
        '<div class="section-title">Resumen de Cantidad por Día y Artículo</div>',
        unsafe_allow_html=True,
    )

    if not df_sel.empty:
        df_piv = df_sel.copy()
        df_piv["Fecha_Str"] = pd.to_datetime(df_piv["Fecha de vencimiento"]).dt.strftime("%d/%m/%Y")

        pivote = pd.pivot_table(
            df_piv,
            values="Cantidad",
            index=["Número de artículo", "Descripción del artículo"],
            columns="Fecha_Str",
            aggfunc="sum",
            fill_value=0,
        )

        # Calcular suma total por fila y ubicarla junto a la descripción
        pivote.insert(0, "Total", pivote.sum(axis=1))
        pivote = pivote.reset_index()

        st.dataframe(
            pivote,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Total": st.column_config.NumberColumn("Total", format="%.2f"),
            },
        )

        if isinstance(rango_fechas, (tuple, list)) and len(rango_fechas) == 2:
            fecha_txt = (
                f"{rango_fechas[0].strftime('%d/%m/%Y')} a {rango_fechas[1].strftime('%d/%m/%Y')}"
            )
        elif isinstance(rango_fechas, (tuple, list)) and len(rango_fechas) == 1:
            fecha_txt = rango_fechas[0].strftime("%d/%m/%Y")
        else:
            fecha_txt = "TODAS"

        txt_destinos = ", ".join(almacenes_sel) if almacenes_sel else "TODOS"
        filtros_str = (
            f"Fecha: {fecha_txt} | De: {de_almacen_sel} | A: {txt_destinos} | Negocio: {negocio_sel_reg}"
        )
        pdf_bytes = generar_pdf_resumen_por_fecha(pivote, filtros_str)

        col_pdf, _ = st.columns([1.4, 3.6])
        with col_pdf:
            st.download_button(
                label="📄 Exportar Resumen por Día a PDF",
                data=pdf_bytes,
                file_name=f"resumen_diario_articulos_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

# ==========================================================================
# VISTA 2: DASHBOARD DE INDICADORES CON FILTROS EXTENDIDOS Y PARETO
# ==========================================================================
elif st.session_state.pagina_actual == "kpis":

    fechas_validas_kpi = pd.to_datetime(df["Fecha de vencimiento"].dropna())
    min_fecha_k = (
        fechas_validas_kpi.min().date() if not fechas_validas_kpi.empty else datetime.now().date()
    )
    max_fecha_k = (
        fechas_validas_kpi.max().date() if not fechas_validas_kpi.empty else datetime.now().date()
    )

    st.markdown('<div class="filter-panel">', unsafe_allow_html=True)
    ck1, ck2, ck3, ck_neg = st.columns([2, 1.5, 1.5, 1.5])

    with ck1:
        rango_kpi = st.date_input(
            "Rango de fechas",
            value=(min_fecha_k, max_fecha_k),
            min_value=min_fecha_k,
            max_value=max_fecha_k,
            format="DD/MM/YYYY",
            key="kpi_fechas",
        )

    if isinstance(rango_kpi, (tuple, list)) and len(rango_kpi) == 2:
        df_kpi = df[
            (pd.to_datetime(df["Fecha de vencimiento"]) >= pd.to_datetime(rango_kpi[0]))
            & (pd.to_datetime(df["Fecha de vencimiento"]) <= pd.to_datetime(rango_kpi[1]))
        ]
    elif isinstance(rango_kpi, (tuple, list)) and len(rango_kpi) == 1:
        df_kpi = df[pd.to_datetime(df["Fecha de vencimiento"]) == pd.to_datetime(rango_kpi[0])]
    else:
        df_kpi = df.copy()

    with ck2:
        de_almacenes_k = ["TODOS"] + sorted(df_kpi["De código de almacén"].dropna().unique())
        de_alm_kpi = st.selectbox("Almacén origen", options=de_almacenes_k, key="kpi_de_alm")

    if de_alm_kpi != "TODOS":
        df_kpi = df_kpi[df_kpi["De código de almacén"] == de_alm_kpi]

    with ck3:
        almacenes_k = sorted(df_kpi["Código de almacén"].dropna().unique())
        a_alm_kpi = st.multiselect(
            "Almacén destino", options=almacenes_k, default=[], key="kpi_a_alm"
        )

    if a_alm_kpi:
        df_kpi = df_kpi[df_kpi["Código de almacén"].isin(a_alm_kpi)]

    with ck_neg:
        opciones_negocio_kpi = (
            ["TODOS"]
            + sorted([x for x in df_kpi["Negocio"].dropna().unique() if str(x) != "nan"])
            if "Negocio" in df_kpi.columns
            else ["TODOS", "B2B", "B2C", "CAMPAÑA", "SALADO", "FROYO"]
        )
        negocio_kpi = st.selectbox("Negocio", options=opciones_negocio_kpi, key="kpi_negocio")

    if negocio_kpi != "TODOS" and "Negocio" in df_kpi.columns:
        df_kpi = df_kpi[df_kpi["Negocio"] == negocio_kpi]

    ck4, ck5 = st.columns(2)

    with ck4:
        art_kpi = st.text_input(
            "Código de artículo", value="", placeholder="Ej: M6020039", key="kpi_art"
        )

    with ck5:
        desc_kpi = st.text_input(
            "Descripción del artículo", value="", placeholder="Ej: ALFAJOR", key="kpi_desc"
        )

    st.markdown("</div>", unsafe_allow_html=True)

    if art_kpi.strip():
        df_kpi = df_kpi[
            df_kpi["Número de artículo"].str.contains(art_kpi.strip(), case=False, na=False)
        ]

    if desc_kpi.strip():
        df_kpi = df_kpi[
            df_kpi["Descripción del artículo"].str.contains(desc_kpi.strip(), case=False, na=False)
        ]

    if df_kpi.empty:
        st.warning("No hay registros para los filtros seleccionados.")
    else:
        total_unidades = df_kpi["Cantidad"].sum()
        total_docs = df_kpi["Número de documento"].nunique()
        total_dias_actividad = df_kpi["Fecha de vencimiento"].nunique()
        total_sku = df_kpi["Número de artículo"].nunique()

        prom_prod_por_doc = (
            df_kpi.groupby("Número de documento")["Número de artículo"].nunique().mean()
            if total_docs > 0
            else 0
        )
        prom_prod_por_dia = (
            df_kpi.groupby("Fecha de vencimiento")["Número de artículo"].nunique().mean()
            if total_dias_actividad > 0
            else 0
        )

        docs_pendientes = df_kpi.groupby("Número de documento")["CantidadPendiente"].sum()
        docs_completos = (docs_pendientes == 0).sum()
        pct_fill_rate = (docs_completos / total_docs * 100) if total_docs > 0 else 0

        if "Negocio" in df_kpi.columns and total_unidades > 0:
            vol_b2b = df_kpi[df_kpi["Negocio"] == "B2B"]["Cantidad"].sum()
            vol_b2c = df_kpi[df_kpi["Negocio"] == "B2C"]["Cantidad"].sum()
            vol_salado = df_kpi[df_kpi["Negocio"] == "SALADO"]["Cantidad"].sum()
            vol_froyo = df_kpi[df_kpi["Negocio"] == "FROYO"]["Cantidad"].sum()
            pct_b2b = (vol_b2b / total_unidades) * 100
            pct_b2c = (vol_b2c / total_unidades) * 100
            pct_salado = (vol_salado / total_unidades) * 100
            pct_froyo = (vol_froyo / total_unidades) * 100
        else:
            pct_b2b, pct_b2c, pct_salado, pct_froyo = 0, 0, 0, 0

        badge_fill = (
            '<span class="badge-meta">EN META</span>'
            if pct_fill_rate >= 90
            else (
                '<span class="badge-atencion">ATENCIÓN</span>'
                if pct_fill_rate >= 70
                else '<span class="badge-critico">CRÍTICO</span>'
            )
        )

        kpi1, kpi2, kpi3, kpi4 = st.columns(4)

        with kpi1:
            st.markdown(
                f"""
                <div class="exec-card accent-indigo">
                    <div class="exec-value">{prom_prod_por_doc:.1f}</div>
                    <div class="exec-label">Promedio productos / doc</div>
                    <div class="exec-sub">Ítems distintos por documento</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with kpi2:
            st.markdown(
                f"""
                <div class="exec-card accent-blue">
                    <div class="exec-value">{prom_prod_por_dia:.1f}</div>
                    <div class="exec-label">Promedio productos / día</div>
                    <div class="exec-sub">Ítems distintos por fecha</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with kpi3:
            st.markdown(
                f"""
                <div class="exec-card accent-amber">
                    <div class="exec-value">{total_sku:,}</div>
                    <div class="exec-label">Variedad de SKUs</div>
                    <div class="exec-sub">Catálogo movido en el rango</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with kpi4:
            st.markdown(
                f"""
                <div class="exec-card accent-green">
                    <div class="exec-value">{total_dias_actividad}</div>
                    <div class="exec-label">Días operativos</div>
                    <div class="exec-sub">Cobertura de calendario</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<br>", unsafe_allow_html=True)

        kpi5, kpi6, kpi7, kpi8, kpi9 = st.columns(5)

        with kpi5:
            st.markdown(
                f"""
                <div class="exec-card accent-green">
                    <div class="exec-card-top">
                        <div class="exec-value">{pct_fill_rate:.1f}%</div>
                        {badge_fill}
                    </div>
                    <div class="exec-label">Fill Rate</div>
                    <div class="exec-sub">Docs sin saldo pendiente</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with kpi6:
            st.markdown(
                f"""
                <div class="exec-card accent-blue">
                    <div class="exec-value">{pct_b2b:.1f}%</div>
                    <div class="exec-label">Mix B2B</div>
                    <div class="exec-sub">Participación en volumen</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with kpi7:
            st.markdown(
                f"""
                <div class="exec-card accent-violet">
                    <div class="exec-value">{pct_b2c:.1f}%</div>
                    <div class="exec-label">Mix B2C</div>
                    <div class="exec-sub">Participación en volumen</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with kpi8:
            st.markdown(
                f"""
                <div class="exec-card accent-green">
                    <div class="exec-value">{pct_salado:.1f}%</div>
                    <div class="exec-label">Mix SALADO</div>
                    <div class="exec-sub">Participación en volumen</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with kpi9:
            st.markdown(
                f"""
                <div class="exec-card accent-cyan">
                    <div class="exec-value">{pct_froyo:.1f}%</div>
                    <div class="exec-label">Mix FROYO</div>
                    <div class="exec-sub">Participación en volumen</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown('<div class="section-title">Gráficos Operativos</div>', unsafe_allow_html=True)

        col_chart1, col_chart2, col_chart3 = st.columns([1.5, 1.5, 1])

        with col_chart1:
            st.markdown("### 🏆 Top 10 Productos por Volumen")
            top_productos = (
                df_kpi.groupby("Descripción del artículo")["Cantidad"]
                .sum()
                .reset_index()
                .sort_values("Cantidad", ascending=False)
                .head(10)
            )
            fig_top10 = px.bar(
                top_productos,
                x="Descripción del artículo",
                y="Cantidad",
                color_discrete_sequence=["#251B8C"],
            )
            fig_top10.update_layout(
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                xaxis=dict(categoryorder="total descending", tickangle=-45),
                margin=dict(l=10, r=10, t=10, b=80),
                height=320,
            )
            st.plotly_chart(fig_top10, use_container_width=True)

        with col_chart2:
            st.markdown("### 📅 Comportamiento Diario")
            evolucion_volumen = (
                df_kpi.groupby("Fecha de vencimiento")["Cantidad"]
                .sum()
                .reset_index()
            )
            st.line_chart(
                evolucion_volumen,
                x="Fecha de vencimiento",
                y="Cantidad",
                color="#2563EB",
            )

        with col_chart3:
            st.markdown("### 🍩 Mix por Negocio")
            if "Negocio" in df_kpi.columns and total_unidades > 0:
                df_pie = df_kpi.groupby("Negocio")["Cantidad"].sum().reset_index()
                fig_pie = px.pie(
                    df_pie,
                    values="Cantidad",
                    names="Negocio",
                    hole=0.45,
                    color="Negocio",
                    color_discrete_map={
                        "B2B": "#2563EB",
                        "B2C": "#7C3AED",
                        "CAMPAÑA": "#D97706",
                        "SALADO": "#059669",
                        "FROYO": "#0891B2",
                    },
                )
                fig_pie.update_traces(textinfo="percent+label", textposition="inside")
                fig_pie.update_layout(
                    paper_bgcolor="#FFFFFF",
                    showlegend=False,
                    margin=dict(t=10, b=10, l=10, r=10),
                    height=280,
                )
                st.plotly_chart(fig_pie, use_container_width=True)
            else:
                st.info("Sin datos de Negocio")

        st.markdown(
            '<div class="section-title">Análisis de Concentración Pareto (Curva ABC)</div>',
            unsafe_allow_html=True,
        )
        resultado_pareto = crear_grafico_pareto(df_kpi)
        if resultado_pareto:
            fig_barras, fig_linea = resultado_pareto
            st.plotly_chart(fig_barras, use_container_width=True)
            st.plotly_chart(fig_linea, use_container_width=True)
        else:
            st.info("Sin información para generar la curva Pareto.")

        st.markdown(
            '<div class="section-title">Detalle Completo de Productos Entregados (Mayor a Menor)</div>',
            unsafe_allow_html=True,
        )

        detalle_productos = (
            df_kpi.groupby(["Número de artículo", "Descripción del artículo"])
            .agg(
                Cantidad_Entregada=("Cantidad", "sum"),
                Documentos_Asociados=("Número de documento", "nunique"),
            )
            .reset_index()
            .sort_values("Cantidad_Entregada", ascending=False)
        )

        detalle_productos["% Participación"] = (
            (detalle_productos["Cantidad_Entregada"] / total_unidades * 100).round(2)
            if total_unidades > 0
            else 0
        )

        st.dataframe(
            detalle_productos,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Número de artículo": st.column_config.TextColumn("Código Artículo"),
                "Descripción del artículo": st.column_config.TextColumn("Descripción"),
                "Cantidad_Entregada": st.column_config.NumberColumn("Cantidad Total", format="%.2f"),
                "Documentos_Asociados": st.column_config.NumberColumn("Total Docs", format="%d"),
                "% Participación": st.column_config.NumberColumn("% del Total", format="%.2f %%"),
            },
        )
