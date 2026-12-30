"""
Panel de Registro de Entrega de Productos Terminados, KPIs y Cierre Ejecutivo
-----------------------------------------------------------------------------
Lee los registros desde Google Sheets mediante gspread nativo (Sheet1, Meta
y Costos). CantidadAtendida se mantiene solo como referencia visual en tablas;
Cierre Ejecutivo se centra en cantidades entregadas, costo 072, comparativas
por negocio, almacenes destino, comparativa mes a mes, Pareto financiero y PDF.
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
# Estilos CSS (Estilo Ejecutivo + Encabezado nativo oculto + sin saltos en S/)
# --------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500;600;700&display=swap');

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

    .exec-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left-width: 5px;
        border-left-style: solid;
        border-radius: 14px;
        padding: 16px 18px;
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
        font-size: clamp(1.15rem, 1.55vw, 1.55rem);
        font-weight: 700;
        color: #0F172A;
        line-height: 1.15;
        white-space: nowrap;
    }
    .exec-label {
        font-size: 0.84rem;
        font-weight: 700;
        color: #1E293B;
        margin-top: 8px;
    }
    .exec-sub {
        font-size: 0.75rem;
        color: #64748B;
        margin-top: 4px;
    }

    .narrative-box {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-left: 5px solid #251B8C;
        border-radius: 14px;
        padding: 18px 22px;
        margin-bottom: 1.25rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }
    .narrative-title {
        font-size: 0.82rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: #251B8C;
        margin-bottom: 8px;
    }
    .narrative-item {
        font-size: 0.92rem;
        color: #1E293B;
        margin-bottom: 6px;
        line-height: 1.45;
    }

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
# Funciones de gráficos
# --------------------------------------------------------------------------
def crear_grafico_pareto(df_input: pd.DataFrame, metrica: str = "Cantidad", titulo_prefijo: str = ""):
    if df_input is None or df_input.empty:
        return None

    df_pareto = (
        df_input.groupby("Descripción del artículo")[metrica]
        .sum()
        .reset_index()
        .sort_values(metrica, ascending=False)
    )

    total_val = df_pareto[metrica].sum()
    if total_val == 0:
        return None

    df_pareto["% Acumulado"] = (df_pareto[metrica].cumsum() / total_val) * 100
    df_plot = df_pareto.head(20).copy()

    y_label = "Valor (S/)" if metrica == "Valor_Total" else "Unidades Entregadas"

    fig_barras = px.bar(
        df_plot,
        x="Descripción del artículo",
        y=metrica,
        title=f"{titulo_prefijo}Top 20 SKUs por {y_label}",
        labels={"Descripción del artículo": "Producto", metrica: y_label},
        color_discrete_sequence=["#251B8C"],
    )
    fig_barras.update_layout(
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        xaxis=dict(tickangle=-45),
        margin=dict(l=10, r=10, t=40, b=80),
        height=340,
    )

    fig_linea = px.line(
        df_plot,
        x="Descripción del artículo",
        y="% Acumulado",
        title=f"{titulo_prefijo}Curva Acumulada Pareto (Meta: 80%)",
        labels={"Descripción del artículo": "Producto", "% Acumulado": "% Acumulado"},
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
        height=340,
    )

    return fig_barras, fig_linea


# --------------------------------------------------------------------------
# PDF Diario (Pivote por Fecha)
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

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=14, textColor=colors.HexColor("#251B8C"), spaceAfter=2
    )
    subtitle_style = ParagraphStyle(
        "DocSubTitle", parent=styles["Normal"], fontName="Helvetica", fontSize=8, textColor=colors.HexColor("#5A6B7A"), spaceAfter=6
    )
    cell_header_style = ParagraphStyle("HeaderCell", fontName="Helvetica-Bold", fontSize=7, textColor=colors.white, alignment=1)
    cell_header_left = ParagraphStyle("HeaderCellLeft", fontName="Helvetica-Bold", fontSize=7, textColor=colors.white, alignment=0)
    cell_body_left = ParagraphStyle("BodyCellLeft", fontName="Helvetica", fontSize=6.5, leading=8, textColor=colors.HexColor("#1B2A38"), alignment=0)
    cell_body_center = ParagraphStyle("BodyCellCenter", fontName="Helvetica", fontSize=6.5, leading=8, textColor=colors.HexColor("#1B2A38"), alignment=1)

    fecha_emision = datetime.now().strftime("%d/%m/%Y %H:%M")
    story = [
        Paragraph("Resumen de Entregas por Artículo y Día", title_style),
        Paragraph(f"Filtros: {filtros_info} | Generado el: {fecha_emision}", subtitle_style),
        Spacer(1, 4),
    ]

    columnas = list(df_pivote.columns)
    headers = [
        Paragraph(col, cell_header_left if col in ["Número de artículo", "Descripción del artículo"] else cell_header_style)
        for col in columnas
    ]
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
    ancho_fecha = min(2.5 * cm, (ancho_disponible - ancho_codigo - ancho_desc) / num_fechas) if num_fechas > 0 else 2.0 * cm
    col_widths = [ancho_codigo, ancho_desc] + [ancho_fecha] * num_fechas

    table = Table(table_data, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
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
    )
    story.append(table)
    doc.build(story)
    buffer.seek(0)
    return buffer


# --------------------------------------------------------------------------
# PDF Ejecutivo de Cierre (incluye filtros origen, destino, negocio y mes a mes)
# --------------------------------------------------------------------------
def generar_pdf_cierre_ejecutivo(
    resumen_kpis: dict,
    lineas_narrativa: list[str],
    df_mensual: pd.DataFrame,
    df_negocio: pd.DataFrame,
    df_top_productos: pd.DataFrame,
    df_top_almacenes: pd.DataFrame,
    filtros_txt: str,
) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        rightMargin=0.9 * cm,
        leftMargin=0.9 * cm,
        topMargin=0.9 * cm,
        bottomMargin=0.9 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("ExecTitle", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=16, textColor=colors.HexColor("#251B8C"), spaceAfter=2)
    sub_style = ParagraphStyle("ExecSub", parent=styles["Normal"], fontName="Helvetica", fontSize=8.0, textColor=colors.HexColor("#475569"), spaceAfter=8)
    sec_style = ParagraphStyle("ExecSec", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, textColor=colors.HexColor("#0F172A"), spaceBefore=8, spaceAfter=4)
    body_style = ParagraphStyle("ExecBody", parent=styles["Normal"], fontName="Helvetica", fontSize=8.2, leading=11.5, textColor=colors.HexColor("#1E293B"), spaceAfter=3)

    story = [
        Paragraph("Informe Ejecutivo de Cierre — Entrega de Productos Terminados", title_style),
        Paragraph(
            f"{filtros_txt} | Costo base: Almacén 072 | Emitido: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            sub_style,
        ),
    ]

    kpi_table_data = [
        ["Documentos", "SKUs Movidos", "Días Operativos", "Unidades Entregadas", "Valor Total (S/)", "Costo Prom. / Und"],
        [
            f"{resumen_kpis['docs']:,}",
            f"{resumen_kpis['skus']:,}",
            f"{resumen_kpis['dias']:,}",
            f"{resumen_kpis['unidades']:,.0f}",
            f"S/ {resumen_kpis['valor_total']:,.2f}",
            f"S/ {resumen_kpis['costo_prom_und']:,.2f}",
        ],
    ]
    kpi_tbl = Table(kpi_table_data, colWidths=[3.3 * cm, 3.2 * cm, 3.2 * cm, 4.8 * cm, 5.2 * cm, 4.8 * cm])
    kpi_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#251B8C")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#F8FAFC")),
                ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(kpi_tbl)

    story.append(Paragraph("Resumen Ejecutivo en Texto", sec_style))
    for linea in lineas_narrativa:
        story.append(Paragraph(f"• {linea}", body_style))

    if not df_mensual.empty:
        story.append(Paragraph("Comparativa Mes a Mes", sec_style))
        mes_rows = [["Mes", "Docs", "Unidades", "Var % Und", "Valor Total (S/)", "Var % Valor", "Costo Prom. / Und"]]
        for _, r in df_mensual.iterrows():
            var_u = "-" if pd.isna(r["Var % Und"]) else f"{r['Var % Und']:+.1f}%"
            var_v = "-" if pd.isna(r["Var % Valor"]) else f"{r['Var % Valor']:+.1f}%"
            mes_rows.append(
                [
                    str(r["Mes"]),
                    f"{int(r['Docs']):,}",
                    f"{r['Cantidad']:,.0f}",
                    var_u,
                    f"S/ {r['Valor_Total']:,.2f}",
                    var_v,
                    f"S/ {r['Costo_Prom_Und']:,.2f}",
                ]
            )
        mes_tbl = Table(mes_rows, colWidths=[3.2 * cm, 2.2 * cm, 3.8 * cm, 2.8 * cm, 5.0 * cm, 2.8 * cm, 4.6 * cm])
        mes_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                    ("ALIGN", (0, 0), (0, -1), "LEFT"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F0FDFA")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ]
            )
        )
        story.append(mes_tbl)

    if not df_negocio.empty:
        story.append(Paragraph("Comparativa por Negocio (Unidades vs. Valor S/)", sec_style))
        neg_rows = [["Negocio", "Docs", "SKUs", "Unidades", "% Unidades", "Valor (S/)", "% Valor", "Costo Prom. / Und"]]
        for _, r in df_negocio.iterrows():
            neg_rows.append(
                [
                    str(r["Negocio"]),
                    f"{int(r['Docs']):,}",
                    f"{int(r['SKUs']):,}",
                    f"{r['Cantidad']:,.0f}",
                    f"{r['% Unidades']:.1f}%",
                    f"S/ {r['Valor_Total']:,.2f}",
                    f"{r['% Valor']:.1f}%",
                    f"S/ {r['Costo_Prom_Und']:,.2f}",
                ]
            )
        neg_tbl = Table(neg_rows, colWidths=[3.4 * cm, 2.0 * cm, 2.0 * cm, 3.8 * cm, 2.8 * cm, 4.4 * cm, 2.6 * cm, 3.4 * cm])
        neg_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#3725A8")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                    ("ALIGN", (0, 0), (0, -1), "LEFT"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ]
            )
        )
        story.append(neg_tbl)

    if not df_top_productos.empty:
        story.append(Spacer(1, 6))
        story.append(Paragraph("Top 10 Productos por Valor (S/)", sec_style))
        prod_rows = [["Código", "Artículo", "Negocio", "Unidades", "Costo 072", "Valor Total (S/)", "% Valor"]]
        for _, r in df_top_productos.head(10).iterrows():
            prod_rows.append(
                [
                    str(r["Número de artículo"]),
                    str(r["Descripción del artículo"])[:40],
                    str(r["Negocio"]),
                    f"{r['Cantidad']:,.0f}",
                    f"S/ {r['Costo_Unitario']:,.2f}",
                    f"S/ {r['Valor_Total']:,.2f}",
                    f"{r['% Valor']:.1f}%",
                ]
            )
        prod_tbl = Table(prod_rows, colWidths=[2.8 * cm, 9.6 * cm, 2.5 * cm, 3.0 * cm, 2.5 * cm, 3.6 * cm, 2.4 * cm])
        prod_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#251B8C")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                    ("ALIGN", (3, 0), (-1, -1), "RIGHT"),
                    ("ALIGN", (0, 0), (2, -1), "LEFT"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ]
            )
        )
        story.append(prod_tbl)

    if not df_top_almacenes.empty:
        story.append(Spacer(1, 6))
        story.append(Paragraph("Top 8 Almacenes Destino por Valor (S/)", sec_style))
        alm_rows = [["Almacén Destino", "Docs", "Unidades", "Valor Total (S/)", "% Valor"]]
        for _, r in df_top_almacenes.head(8).iterrows():
            alm_rows.append(
                [
                    str(r["Código de almacén"]),
                    f"{int(r['Docs']):,}",
                    f"{r['Cantidad']:,.0f}",
                    f"S/ {r['Valor_Total']:,.2f}",
                    f"{r['% Valor']:.1f}%",
                ]
            )
        alm_tbl = Table(alm_rows, colWidths=[5.0 * cm, 3.5 * cm, 5.5 * cm, 6.5 * cm, 5.9 * cm])
        alm_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#059669")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                    ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                    ("ALIGN", (0, 0), (0, -1), "LEFT"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#ECFDF5")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ]
            )
        )
        story.append(alm_tbl)

    doc.build(story)
    buffer.seek(0)
    return buffer


# --------------------------------------------------------------------------
# Carga NATIVA de datos, Meta y Costos con gspread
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


@st.cache_data(ttl=300, show_spinner="Cargando datos, costos y última actualización…")
def load_data() -> tuple[pd.DataFrame, str, int]:
    ultima_actualizacion = "Sin registro"
    mapa_costos: dict[str, float] = {}

    try:
        sh = _get_gspread_spreadsheet()
        data = sh.worksheet("Sheet1").get_all_records()
        df = pd.DataFrame(data)

        try:
            val_meta = sh.worksheet("Meta").acell("B1").value
            if val_meta and str(val_meta).strip():
                ultima_actualizacion = str(val_meta).strip()
        except Exception:
            ultima_actualizacion = "Sin registro"

        try:
            costos_records = sh.worksheet("Costos").get_all_records()
            df_costos = pd.DataFrame(costos_records)
            if not df_costos.empty and "Número de artículo" in df_costos.columns:
                col_costo = "Costo_072" if "Costo_072" in df_costos.columns else df_costos.columns[-1]
                df_costos["Número de artículo"] = df_costos["Número de artículo"].astype(str).str.strip()
                df_costos[col_costo] = pd.to_numeric(df_costos[col_costo], errors="coerce").fillna(0.0)
                mapa_costos = dict(zip(df_costos["Número de artículo"], df_costos[col_costo]))
        except Exception:
            mapa_costos = {}

    except Exception as e:
        st.error(f"Error al conectar con Google Sheets: {e}")
        st.stop()

    df = df.dropna(how="all")
    faltantes = [c for c in REQUIRED_COLS if c not in df.columns]
    if faltantes:
        st.error("Faltan columnas en la hoja de cálculo: " + ", ".join(faltantes))
        st.stop()

    df["Fecha de vencimiento"] = pd.to_datetime(df["Fecha de vencimiento"], errors="coerce").dt.date

    for col in ["Cantidad", "CantidadAtendida", "CantidadPendiente"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    for col in [
        "De código de almacén",
        "Código de almacén",
        "Status de documento",
        "Número de documento",
        "Número de artículo",
        "Descripción del artículo",
    ]:
        df[col] = df[col].astype(str).str.strip()

    if "Negocio" in df.columns:
        df["Negocio"] = df["Negocio"].astype(str).str.strip()
    else:
        df["Negocio"] = "B2C"

    excluir = (
        (df["Status de documento"] == "C")
        & (df["CantidadPendiente"] > 0)
        & (df["CantidadAtendida"] == 0)
    )
    df = df[~excluir].copy()

    df["Costo_Unitario"] = df["Número de artículo"].map(mapa_costos).fillna(0.0)
    df["Valor_Total"] = df["Cantidad"] * df["Costo_Unitario"]

    skus_sin_costo = int(df.groupby("Número de artículo")["Costo_Unitario"].first().eq(0).sum())

    return df, ultima_actualizacion, skus_sin_costo


df, ultima_actualizacion, skus_sin_costo = load_data()

if df.empty:
    st.warning("No quedaron registros disponibles.")
    st.stop()

# ==========================================================================
# BANNER EJECUTIVO SUPERIOR Y NAVEGACIÓN DE 3 VISTAS
# ==========================================================================
fechas_base = pd.to_datetime(df["Fecha de vencimiento"].dropna())
min_f_base = fechas_base.min().strftime("%d/%m/%Y") if not fechas_base.empty else "-"
max_f_base = fechas_base.max().strftime("%d/%m/%Y") if not fechas_base.empty else "-"
total_docs_base = df["Número de documento"].nunique()

if st.session_state.pagina_actual == "registro":
    titulo_banner = "Entrega de productos terminados"
    kicker_banner = "LOGÍSTICA · DESPACHO Y ALMACENES"
    vista_chip = "Vista: Registro"
elif st.session_state.pagina_actual == "kpis":
    titulo_banner = "Indicadores operativos y KPIs"
    kicker_banner = "LOGÍSTICA · ANALÍTICA Y CURVA ABC"
    vista_chip = "Vista: KPIs"
else:
    titulo_banner = "Cierre Ejecutivo & Valorización (072)"
    kicker_banner = "GERENCIA · RESUMEN FINANCIERO Y OPERATIVO"
    vista_chip = "Vista: Cierre Ejecutivo"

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

b1, b2, b3, b_ref = st.columns([1.4, 1.4, 1.7, 1.1])
with b1:
    if st.button("📦 Registro", use_container_width=True, type="primary" if st.session_state.pagina_actual == "registro" else "secondary"):
        st.session_state.pagina_actual = "registro"
        st.rerun()
with b2:
    if st.button("📊 KPIs", use_container_width=True, type="primary" if st.session_state.pagina_actual == "kpis" else "secondary"):
        st.session_state.pagina_actual = "kpis"
        st.rerun()
with b3:
    if st.button("💼 Cierre Ejecutivo (S/)", use_container_width=True, type="primary" if st.session_state.pagina_actual == "cierre" else "secondary"):
        st.session_state.pagina_actual = "cierre"
        st.rerun()
with b_ref:
    if st.button("🔄 Actualizar", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ==========================================================================
# VISTA 1: REGISTRO DE ENTREGAS Y TABLAS (CantidadAtendida solo referencial)
# ==========================================================================
if st.session_state.pagina_actual == "registro":

    fechas_validas = pd.to_datetime(df["Fecha de vencimiento"].dropna())
    min_fecha = fechas_validas.min().date() if not fechas_validas.empty else datetime.now().date()
    max_fecha = fechas_validas.max().date() if not fechas_validas.empty else datetime.now().date()

    st.markdown('<div class="filter-panel">', unsafe_allow_html=True)
    col1, col2, col3, col_neg_reg = st.columns([2, 1.5, 1.5, 1.5])

    with col1:
        rango_fechas = st.date_input(
            "Fecha de vencimiento", value=(min_fecha, max_fecha), min_value=min_fecha, max_value=max_fecha, format="DD/MM/YYYY", key="reg_fechas"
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
    df_de_almacen = df_fecha if de_almacen_sel == "TODOS" else df_fecha[df_fecha["De código de almacén"] == de_almacen_sel]

    with col3:
        almacenes = sorted(df_de_almacen["Código de almacén"].dropna().unique())
        almacenes_sel = st.multiselect("Almacén destino", options=almacenes, default=[], key="reg_a_alm")
    df_almacen = df_de_almacen if not almacenes_sel else df_de_almacen[df_de_almacen["Código de almacén"].isin(almacenes_sel)]

    with col_neg_reg:
        opciones_negocio_reg = ["TODOS"] + sorted([x for x in df_almacen["Negocio"].dropna().unique() if str(x) != "nan"])
        negocio_sel_reg = st.selectbox("Negocio", options=opciones_negocio_reg, key="reg_negocio")
    df_negocio_reg = df_almacen if negocio_sel_reg == "TODOS" else df_almacen[df_almacen["Negocio"] == negocio_sel_reg]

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
        df_sel = df_sel[df_sel["Número de documento"].str.contains(doc_sel.strip(), case=False, na=False)]
    if art_sel.strip():
        df_sel = df_sel[df_sel["Número de artículo"].str.contains(art_sel.strip(), case=False, na=False)]
    if desc_sel.strip():
        df_sel = df_sel[df_sel["Descripción del artículo"].str.contains(desc_sel.strip(), case=False, na=False)]

    n_documentos = df_sel["Número de documento"].nunique()
    n_articulos = df_sel["Número de artículo"].nunique()
    cantidad_total = df_sel["Cantidad"].sum()
    valor_total_sel = df_sel["Valor_Total"].sum()

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(f'<div class="exec-card accent-indigo"><div class="exec-value">{n_documentos:,}</div><div class="exec-label">Documentos</div><div class="exec-sub">Órdenes / entregas filtradas</div></div>', unsafe_allow_html=True)
    with m2:
        st.markdown(f'<div class="exec-card accent-amber"><div class="exec-value">{n_articulos:,}</div><div class="exec-label">Artículos distintos</div><div class="exec-sub">SKUs con movimiento</div></div>', unsafe_allow_html=True)
    with m3:
        st.markdown(f'<div class="exec-card accent-green"><div class="exec-card-top"><div class="exec-value">{cantidad_total:,.0f}</div><span class="badge-meta">VOLUMEN</span></div><div class="exec-label">Cantidad total</div><div class="exec-sub">Unidades programadas / entregadas</div></div>', unsafe_allow_html=True)
    with m4:
        st.markdown(f'<div class="exec-card accent-blue"><div class="exec-value">S/ {valor_total_sel:,.0f}</div><div class="exec-label">Valorizado (072)</div><div class="exec-sub">Costo unitario × Cantidad</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="section-title">Detalle de Entregas (CantidadAtendida solo referencial)</div>', unsafe_allow_html=True)
    tabla_cols = [
        "Número de documento",
        "Fecha de vencimiento",
        "Número de artículo",
        "Descripción del artículo",
        "Cantidad",
        "CantidadAtendida",
        "Costo_Unitario",
        "Valor_Total",
        "Negocio",
    ]
    st.dataframe(
        df_sel[tabla_cols].sort_values("Número de documento"),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Fecha de vencimiento": st.column_config.DateColumn(format="DD/MM/YYYY"),
            "Cantidad": st.column_config.NumberColumn(format="%.2f"),
            "CantidadAtendida": st.column_config.NumberColumn("Atendida (ref.)", format="%.2f"),
            "Costo_Unitario": st.column_config.NumberColumn("Costo 072", format="S/ %.2f"),
            "Valor_Total": st.column_config.NumberColumn("Valor (S/)", format="S/ %.2f"),
        },
    )

    st.markdown('<div class="section-title">Resumen de Cantidad por Día y Artículo</div>', unsafe_allow_html=True)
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
        pivote.insert(0, "Total", pivote.sum(axis=1))
        pivote = pivote.reset_index()

        st.dataframe(pivote, use_container_width=True, hide_index=True, column_config={"Total": st.column_config.NumberColumn("Total", format="%.2f")})

        if isinstance(rango_fechas, (tuple, list)) and len(rango_fechas) == 2:
            fecha_txt = f"{rango_fechas[0].strftime('%d/%m/%Y')} a {rango_fechas[1].strftime('%d/%m/%Y')}"
        elif isinstance(rango_fechas, (tuple, list)) and len(rango_fechas) == 1:
            fecha_txt = rango_fechas[0].strftime("%d/%m/%Y")
        else:
            fecha_txt = "TODAS"
        txt_destinos = ", ".join(almacenes_sel) if almacenes_sel else "TODOS"
        filtros_str = f"Fecha: {fecha_txt} | De: {de_almacen_sel} | A: {txt_destinos} | Negocio: {negocio_sel_reg}"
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
# VISTA 2: DASHBOARD DE INDICADORES (KPIs Y PARETO POR UNIDADES)
# ==========================================================================
elif st.session_state.pagina_actual == "kpis":

    fechas_validas_kpi = pd.to_datetime(df["Fecha de vencimiento"].dropna())
    min_fecha_k = fechas_validas_kpi.min().date() if not fechas_validas_kpi.empty else datetime.now().date()
    max_fecha_k = fechas_validas_kpi.max().date() if not fechas_validas_kpi.empty else datetime.now().date()

    st.markdown('<div class="filter-panel">', unsafe_allow_html=True)
    ck1, ck2, ck3, ck_neg = st.columns([2, 1.5, 1.5, 1.5])
    with ck1:
        rango_kpi = st.date_input("Rango de fechas", value=(min_fecha_k, max_fecha_k), min_value=min_fecha_k, max_value=max_fecha_k, format="DD/MM/YYYY", key="kpi_fechas")

    if isinstance(rango_kpi, (tuple, list)) and len(rango_kpi) == 2:
        df_kpi = df[(pd.to_datetime(df["Fecha de vencimiento"]) >= pd.to_datetime(rango_kpi[0])) & (pd.to_datetime(df["Fecha de vencimiento"]) <= pd.to_datetime(rango_kpi[1]))]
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
        a_alm_kpi = st.multiselect("Almacén destino", options=almacenes_k, default=[], key="kpi_a_alm")
    if a_alm_kpi:
        df_kpi = df_kpi[df_kpi["Código de almacén"].isin(a_alm_kpi)]

    with ck_neg:
        opciones_negocio_kpi = ["TODOS"] + sorted([x for x in df_kpi["Negocio"].dropna().unique() if str(x) != "nan"])
        negocio_kpi = st.selectbox("Negocio", options=opciones_negocio_kpi, key="kpi_negocio")
    if negocio_kpi != "TODOS":
        df_kpi = df_kpi[df_kpi["Negocio"] == negocio_kpi]

    ck4, ck5 = st.columns(2)
    with ck4:
        art_kpi = st.text_input("Código de artículo", value="", placeholder="Ej: M6020039", key="kpi_art")
    with ck5:
        desc_kpi = st.text_input("Descripción del artículo", value="", placeholder="Ej: ALFAJOR", key="kpi_desc")
    st.markdown("</div>", unsafe_allow_html=True)

    if art_kpi.strip():
        df_kpi = df_kpi[df_kpi["Número de artículo"].str.contains(art_kpi.strip(), case=False, na=False)]
    if desc_kpi.strip():
        df_kpi = df_kpi[df_kpi["Descripción del artículo"].str.contains(desc_kpi.strip(), case=False, na=False)]

    if df_kpi.empty:
        st.warning("No hay registros para los filtros seleccionados.")
    else:
        total_unidades = df_kpi["Cantidad"].sum()
        total_docs = df_kpi["Número de documento"].nunique()
        total_dias_actividad = df_kpi["Fecha de vencimiento"].nunique()
        total_sku = df_kpi["Número de artículo"].nunique()
        total_almacenes_kpi = df_kpi["Código de almacén"].nunique()

        prom_prod_por_doc = df_kpi.groupby("Número de documento")["Número de artículo"].nunique().mean() if total_docs > 0 else 0
        prom_prod_por_dia = df_kpi.groupby("Fecha de vencimiento")["Número de artículo"].nunique().mean() if total_dias_actividad > 0 else 0

        def _pct_neg(nombre):
            return (df_kpi[df_kpi["Negocio"] == nombre]["Cantidad"].sum() / total_unidades * 100) if total_unidades > 0 else 0

        kpi1, kpi2, kpi3, kpi4 = st.columns(4)
        with kpi1:
            st.markdown(f'<div class="exec-card accent-indigo"><div class="exec-value">{prom_prod_por_doc:.1f}</div><div class="exec-label">Promedio productos / doc</div><div class="exec-sub">Ítems distintos por documento</div></div>', unsafe_allow_html=True)
        with kpi2:
            st.markdown(f'<div class="exec-card accent-blue"><div class="exec-value">{prom_prod_por_dia:.1f}</div><div class="exec-label">Promedio productos / día</div><div class="exec-sub">Ítems distintos por fecha</div></div>', unsafe_allow_html=True)
        with kpi3:
            st.markdown(f'<div class="exec-card accent-amber"><div class="exec-value">{total_sku:,}</div><div class="exec-label">Variedad de SKUs</div><div class="exec-sub">Catálogo movido en el rango</div></div>', unsafe_allow_html=True)
        with kpi4:
            st.markdown(f'<div class="exec-card accent-green"><div class="exec-value">{total_dias_actividad}</div><div class="exec-label">Días operativos</div><div class="exec-sub">{total_almacenes_kpi} destinos activos</div></div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        kpi5, kpi6, kpi7, kpi8, kpi9 = st.columns(5)
        with kpi5:
            st.markdown(f'<div class="exec-card accent-indigo"><div class="exec-value">{total_unidades:,.0f}</div><div class="exec-label">Unidades totales</div><div class="exec-sub">Volumen acumulado</div></div>', unsafe_allow_html=True)
        with kpi6:
            st.markdown(f'<div class="exec-card accent-blue"><div class="exec-value">{_pct_neg("B2B"):.1f}%</div><div class="exec-label">Mix B2B</div><div class="exec-sub">Participación en volumen</div></div>', unsafe_allow_html=True)
        with kpi7:
            st.markdown(f'<div class="exec-card accent-violet"><div class="exec-value">{_pct_neg("B2C"):.1f}%</div><div class="exec-label">Mix B2C</div><div class="exec-sub">Participación en volumen</div></div>', unsafe_allow_html=True)
        with kpi8:
            st.markdown(f'<div class="exec-card accent-green"><div class="exec-value">{_pct_neg("SALADO"):.1f}%</div><div class="exec-label">Mix SALADO</div><div class="exec-sub">Participación en volumen</div></div>', unsafe_allow_html=True)
        with kpi9:
            st.markdown(f'<div class="exec-card accent-cyan"><div class="exec-value">{_pct_neg("FROYO"):.1f}%</div><div class="exec-label">Mix FROYO</div><div class="exec-sub">Participación en volumen</div></div>', unsafe_allow_html=True)

        st.markdown('<div class="section-title">Gráficos Operativos</div>', unsafe_allow_html=True)
        col_chart1, col_chart2, col_chart3 = st.columns([1.5, 1.5, 1])

        with col_chart1:
            st.markdown("### 🏆 Top 10 Productos por Volumen")
            top_productos = df_kpi.groupby("Descripción del artículo")["Cantidad"].sum().reset_index().sort_values("Cantidad", ascending=False).head(10)
            fig_top10 = px.bar(top_productos, x="Descripción del artículo", y="Cantidad", color_discrete_sequence=["#251B8C"])
            fig_top10.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", xaxis=dict(categoryorder="total descending", tickangle=-45), margin=dict(l=10, r=10, t=10, b=80), height=320)
            st.plotly_chart(fig_top10, use_container_width=True)

        with col_chart2:
            st.markdown("### 📅 Comportamiento Diario")
            evolucion_volumen = df_kpi.groupby("Fecha de vencimiento")["Cantidad"].sum().reset_index()
            st.line_chart(evolucion_volumen, x="Fecha de vencimiento", y="Cantidad", color="#2563EB")

        with col_chart3:
            st.markdown("### 🍩 Mix por Negocio")
            if total_unidades > 0:
                df_pie = df_kpi.groupby("Negocio")["Cantidad"].sum().reset_index()
                fig_pie = px.pie(
                    df_pie,
                    values="Cantidad",
                    names="Negocio",
                    hole=0.45,
                    color="Negocio",
                    color_discrete_map={"B2B": "#2563EB", "B2C": "#7C3AED", "CAMPAÑA": "#D97706", "SALADO": "#059669", "FROYO": "#0891B2"},
                )
                fig_pie.update_traces(textinfo="percent+label", textposition="inside")
                fig_pie.update_layout(paper_bgcolor="#FFFFFF", showlegend=False, margin=dict(t=10, b=10, l=10, r=10), height=280)
                st.plotly_chart(fig_pie, use_container_width=True)

        st.markdown('<div class="section-title">Análisis de Concentración Pareto (Curva ABC)</div>', unsafe_allow_html=True)
        res_pareto = crear_grafico_pareto(df_kpi, metrica="Cantidad")
        if res_pareto:
            st.plotly_chart(res_pareto[0], use_container_width=True)
            st.plotly_chart(res_pareto[1], use_container_width=True)

# ==========================================================================
# VISTA 3: CIERRE EJECUTIVO (Costo 072, Destinos, Negocio y Mes a Mes)
# ==========================================================================
elif st.session_state.pagina_actual == "cierre":

    fechas_c = pd.to_datetime(df["Fecha de vencimiento"].dropna())
    min_fc = fechas_c.min().date() if not fechas_c.empty else datetime.now().date()
    max_fc = fechas_c.max().date() if not fechas_c.empty else datetime.now().date()

    st.markdown('<div class="filter-panel">', unsafe_allow_html=True)
    cc1, cc2, cc3, cc4 = st.columns([2, 1.3, 1.7, 1.3])
    with cc1:
        rango_cierre = st.date_input(
            "Periodo de cierre",
            value=(min_fc, max_fc),
            min_value=min_fc,
            max_value=max_fc,
            format="DD/MM/YYYY",
            key="cierre_fechas",
        )

    df_c_base = df.copy()
    if isinstance(rango_cierre, (tuple, list)) and len(rango_cierre) == 2:
        f_ini, f_fin = pd.to_datetime(rango_cierre[0]), pd.to_datetime(rango_cierre[1])
        df_c_base = df_c_base[
            (pd.to_datetime(df_c_base["Fecha de vencimiento"]) >= f_ini)
            & (pd.to_datetime(df_c_base["Fecha de vencimiento"]) <= f_fin)
        ]
        rango_txt = f"{rango_cierre[0].strftime('%d/%m/%Y')} al {rango_cierre[1].strftime('%d/%m/%Y')}"
    else:
        rango_txt = f"{min_fc.strftime('%d/%m/%Y')} al {max_fc.strftime('%d/%m/%Y')}"

    with cc2:
        de_alm_c = st.selectbox(
            "Almacén origen",
            options=["TODOS"] + sorted(df_c_base["De código de almacén"].dropna().unique()),
            key="cierre_de_alm",
        )
    if de_alm_c != "TODOS":
        df_c_base = df_c_base[df_c_base["De código de almacén"] == de_alm_c]

    with cc3:
        almacenes_c = sorted(df_c_base["Código de almacén"].dropna().unique())
        a_alm_c = st.multiselect(
            "Almacén destino",
            options=almacenes_c,
            default=[],
            key="cierre_a_alm",
        )

    with cc4:
        neg_c = st.selectbox(
            "Negocio",
            options=["TODOS"] + sorted([x for x in df_c_base["Negocio"].dropna().unique() if str(x) != "nan"]),
            key="cierre_neg",
        )
    st.markdown("</div>", unsafe_allow_html=True)

    df_c = df_c_base.copy()
    if a_alm_c:
        df_c = df_c[df_c["Código de almacén"].isin(a_alm_c)]
    if neg_c != "TODOS":
        df_c = df_c[df_c["Negocio"] == neg_c]

    txt_destinos_c = ", ".join(a_alm_c) if a_alm_c else "TODOS"
    filtros_cierre_txt = f"Periodo: {rango_txt} | Origen: {de_alm_c} | Destino: {txt_destinos_c} | Negocio: {neg_c}"

    if df_c.empty:
        st.warning("No hay datos para los filtros seleccionados.")
    else:
        total_docs_c = df_c["Número de documento"].nunique()
        total_und_c = df_c["Cantidad"].sum()
        valor_total_c = df_c["Valor_Total"].sum()
        total_skus_c = df_c["Número de artículo"].nunique()
        total_dias_c = df_c["Fecha de vencimiento"].nunique()
        costo_prom_und = (valor_total_c / total_und_c) if total_und_c > 0 else 0.0
        valor_prom_doc = (valor_total_c / total_docs_c) if total_docs_c > 0 else 0.0

        # Comparativa Mes a Mes
        df_m_tmp = df_c.copy()
        df_m_tmp["Mes_Period"] = pd.to_datetime(df_m_tmp["Fecha de vencimiento"]).dt.to_period("M")
        df_mensual = (
            df_m_tmp.groupby("Mes_Period")
            .agg(
                Docs=("Número de documento", "nunique"),
                Cantidad=("Cantidad", "sum"),
                Valor_Total=("Valor_Total", "sum"),
            )
            .reset_index()
            .sort_values("Mes_Period")
        )
        df_mensual["Mes"] = df_mensual["Mes_Period"].astype(str)
        df_mensual["Var % Und"] = df_mensual["Cantidad"].pct_change() * 100
        df_mensual["Var % Valor"] = df_mensual["Valor_Total"].pct_change() * 100
        df_mensual["Costo_Prom_Und"] = df_mensual.apply(
            lambda r: (r["Valor_Total"] / r["Cantidad"]) if r["Cantidad"] > 0 else 0.0, axis=1
        )
        df_mensual = df_mensual[["Mes", "Docs", "Cantidad", "Var % Und", "Valor_Total", "Var % Valor", "Costo_Prom_Und"]]

        # Comparativa por negocio
        df_neg_comp = (
            df_c.groupby("Negocio")
            .agg(
                Docs=("Número de documento", "nunique"),
                SKUs=("Número de artículo", "nunique"),
                Cantidad=("Cantidad", "sum"),
                Valor_Total=("Valor_Total", "sum"),
            )
            .reset_index()
            .sort_values("Valor_Total", ascending=False)
        )
        df_neg_comp["% Unidades"] = (df_neg_comp["Cantidad"] / total_und_c * 100) if total_und_c > 0 else 0.0
        df_neg_comp["% Valor"] = (df_neg_comp["Valor_Total"] / valor_total_c * 100) if valor_total_c > 0 else 0.0
        df_neg_comp["Costo_Prom_Und"] = df_neg_comp.apply(
            lambda r: (r["Valor_Total"] / r["Cantidad"]) if r["Cantidad"] > 0 else 0.0, axis=1
        )

        # Top productos por valor
        df_top_prod = (
            df_c.groupby(["Número de artículo", "Descripción del artículo", "Negocio", "Costo_Unitario"])["Cantidad"]
            .sum()
            .reset_index()
        )
        df_top_prod["Valor_Total"] = df_top_prod["Cantidad"] * df_top_prod["Costo_Unitario"]
        df_top_prod = df_top_prod.sort_values("Valor_Total", ascending=False)
        df_top_prod["% Valor"] = (df_top_prod["Valor_Total"] / valor_total_c * 100) if valor_total_c > 0 else 0.0

        # Top almacenes destino
        df_top_alm = (
            df_c.groupby("Código de almacén")
            .agg(
                Docs=("Número de documento", "nunique"),
                Cantidad=("Cantidad", "sum"),
                Valor_Total=("Valor_Total", "sum"),
            )
            .reset_index()
            .sort_values("Valor_Total", ascending=False)
        )
        df_top_alm["% Valor"] = (df_top_alm["Valor_Total"] / valor_total_c * 100) if valor_total_c > 0 else 0.0

        # Texto de comparativa mensual
        if len(df_mensual) >= 2:
            ult = df_mensual.iloc[-1]
            prev = df_mensual.iloc[-2]
            delta_txt = (
                f"{ult['Mes']} vs {prev['Mes']}: "
                f"{ult['Var % Valor']:+.1f}% en valor (S/ {ult['Valor_Total']:,.0f} vs S/ {prev['Valor_Total']:,.0f}) "
                f"y {ult['Var % Und']:+.1f}% en unidades"
            )
        else:
            delta_txt = f"Periodo en un solo mes ({df_mensual.iloc[0]['Mes']})" if not df_mensual.empty else "Sin datos mensuales"

        # Pareto 80% real por valor
        df_p_calc = df_top_prod.sort_values("Valor_Total", ascending=False).copy()
        if valor_total_c > 0:
            df_p_calc["acum_pct"] = df_p_calc["Valor_Total"].cumsum() / valor_total_c * 100
            skus_pareto_80 = min(int((df_p_calc["acum_pct"] <= 80).sum() + 1), len(df_p_calc))
        else:
            skus_pareto_80 = 0

        neg_lider = df_neg_comp.iloc[0]["Negocio"] if not df_neg_comp.empty else "-"
        pct_lider_val = df_neg_comp.iloc[0]["% Valor"] if not df_neg_comp.empty else 0.0
        alm_lider = df_top_alm.iloc[0]["Código de almacén"] if not df_top_alm.empty else "-"
        pct_alm_val = df_top_alm.iloc[0]["% Valor"] if not df_top_alm.empty else 0.0

        df_diario = (
            df_c.groupby("Fecha de vencimiento")
            .agg(Cantidad=("Cantidad", "sum"), Valor_Total=("Valor_Total", "sum"))
            .reset_index()
        )
        df_diario["Fecha_dt"] = pd.to_datetime(df_diario["Fecha de vencimiento"])
        dia_pico_row = df_diario.sort_values("Valor_Total", ascending=False).iloc[0]
        dia_pico_txt = f"{pd.to_datetime(dia_pico_row['Fecha de vencimiento']).strftime('%d/%m/%Y')} (S/ {dia_pico_row['Valor_Total']:,.0f})"

        lineas_narrativa = [
            f"<b>Liderazgo por negocio:</b> {neg_lider} concentra el {pct_lider_val:.1f}% del valor total (S/ {valor_total_c:,.2f}), con costo promedio de S/ {costo_prom_und:,.2f} por unidad.",
            f"<b>Concentración (Pareto 80/20):</b> {skus_pareto_80} SKUs explican el 80% del valor financiero movido en el periodo.",
            f"<b>Comparativa mensual:</b> {delta_txt}. Día pico de valorización: {dia_pico_txt}.",
            f"<b>Destino principal:</b> Almacén {alm_lider} concentra el {pct_alm_val:.1f}% del valor despachado. Cobertura de costos: {skus_sin_costo} SKUs sin costo 072.",
        ]

        st.markdown(
            '<div class="narrative-box"><div class="narrative-title">Resumen Ejecutivo Automático para Gerencia</div>'
            + "".join(f'<div class="narrative-item">• {x}</div>' for x in lineas_narrativa)
            + "</div>",
            unsafe_allow_html=True,
        )

        k1, k2, k3, k4, k5, k6 = st.columns(6)
        with k1:
            st.markdown(f'<div class="exec-card accent-indigo"><div class="exec-value">S/&nbsp;{valor_total_c:,.0f}</div><div class="exec-label">Valor total (072)</div><div class="exec-sub">Costo × Cantidad</div></div>', unsafe_allow_html=True)
        with k2:
            st.markdown(f'<div class="exec-card accent-green"><div class="exec-value">{total_und_c:,.0f}</div><div class="exec-label">Unidades entregadas</div><div class="exec-sub">{total_dias_c} días activos</div></div>', unsafe_allow_html=True)
        with k3:
            st.markdown(f'<div class="exec-card accent-blue"><div class="exec-value">S/&nbsp;{costo_prom_und:,.2f}</div><div class="exec-label">Costo prom. / und</div><div class="exec-sub">Ponderado del mix</div></div>', unsafe_allow_html=True)
        with k4:
            st.markdown(f'<div class="exec-card accent-violet"><div class="exec-value">S/&nbsp;{valor_prom_doc:,.0f}</div><div class="exec-label">Valor prom. / doc</div><div class="exec-sub">{total_docs_c:,} documentos</div></div>', unsafe_allow_html=True)
        with k5:
            st.markdown(f'<div class="exec-card accent-cyan"><div class="exec-value">{total_skus_c:,}</div><div class="exec-label">SKUs movidos</div><div class="exec-sub">Pareto 80%: {skus_pareto_80}</div></div>', unsafe_allow_html=True)
        with k6:
            st.markdown(f'<div class="exec-card accent-amber"><div class="exec-value">{skus_sin_costo}</div><div class="exec-label">SKUs sin costo 072</div><div class="exec-sub">Revisar en Costos</div></div>', unsafe_allow_html=True)

        # ---- Comparativa Mes a Mes ----
        st.markdown('<div class="section-title">Comparativa Mes a Mes (Valor S/ y Unidades)</div>', unsafe_allow_html=True)
        m_g1, m_g2 = st.columns(2)
        with m_g1:
            fig_mes_val = px.bar(
                df_mensual,
                x="Mes",
                y="Valor_Total",
                title="Valor Total por Mes (S/)",
                text_auto=".2s",
                color_discrete_sequence=["#251B8C"],
            )
            fig_mes_val.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", height=300, margin=dict(t=40, b=20, l=10, r=10))
            st.plotly_chart(fig_mes_val, use_container_width=True)

        with m_g2:
            fig_mes_und = px.bar(
                df_mensual,
                x="Mes",
                y="Cantidad",
                title="Unidades Entregadas por Mes",
                text_auto=".2s",
                color_discrete_sequence=["#059669"],
            )
            fig_mes_und.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", height=300, margin=dict(t=40, b=20, l=10, r=10))
            st.plotly_chart(fig_mes_und, use_container_width=True)

        st.dataframe(
            df_mensual,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Docs": st.column_config.NumberColumn("Docs", format="%d"),
                "Cantidad": st.column_config.NumberColumn("Unidades", format="%.0f"),
                "Var % Und": st.column_config.NumberColumn("Var % Und", format="%+.1f %%"),
                "Valor_Total": st.column_config.NumberColumn("Valor Total (S/)", format="S/ %.2f"),
                "Var % Valor": st.column_config.NumberColumn("Var % Valor", format="%+.1f %%"),
                "Costo_Prom_Und": st.column_config.NumberColumn("Costo Prom. / Und", format="S/ %.2f"),
            },
        )

        # ---- Comparativa por Negocio ----
        st.markdown('<div class="section-title">Comparativa por Negocio: Volumen (%) vs. Valor (S/ %)</div>', unsafe_allow_html=True)
        c_g1, c_g2 = st.columns(2)
        with c_g1:
            fig_comp = px.bar(
                df_neg_comp.melt(id_vars="Negocio", value_vars=["% Unidades", "% Valor"], var_name="Métrica", value_name="Porcentaje"),
                x="Negocio",
                y="Porcentaje",
                color="Métrica",
                barmode="group",
                color_discrete_sequence=["#251B8C", "#059669"],
            )
            fig_comp.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", height=320, margin=dict(t=20, b=30, l=10, r=10))
            st.plotly_chart(fig_comp, use_container_width=True)

        with c_g2:
            fig_costo_neg = px.bar(
                df_neg_comp.sort_values("Costo_Prom_Und", ascending=False),
                x="Negocio",
                y="Costo_Prom_Und",
                title="Costo Promedio por Unidad (S/) por Negocio",
                color_discrete_sequence=["#7C3AED"],
            )
            fig_costo_neg.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", height=320, margin=dict(t=40, b=30, l=10, r=10))
            st.plotly_chart(fig_costo_neg, use_container_width=True)

        st.dataframe(
            df_neg_comp,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Docs": st.column_config.NumberColumn("Docs", format="%d"),
                "SKUs": st.column_config.NumberColumn("SKUs", format="%d"),
                "Cantidad": st.column_config.NumberColumn("Unidades", format="%.0f"),
                "% Unidades": st.column_config.NumberColumn("% Unidades", format="%.1f %%"),
                "Valor_Total": st.column_config.NumberColumn("Valor Total (S/)", format="S/ %.2f"),
                "% Valor": st.column_config.NumberColumn("% Valor", format="%.1f %%"),
                "Costo_Prom_Und": st.column_config.NumberColumn("Costo Prom. / Und", format="S/ %.2f"),
            },
        )

        # ---- Evolución diaria y Destinos ----
        st.markdown('<div class="section-title">Evolución Diaria en Valor (S/) y Destinos</div>', unsafe_allow_html=True)
        e1, e2 = st.columns([1.6, 1])
        with e1:
            fig_evol_s = px.area(
                df_diario.sort_values("Fecha_dt"),
                x="Fecha_dt",
                y="Valor_Total",
                title="Evolución Diaria Valorizada (S/)",
                labels={"Fecha_dt": "Fecha", "Valor_Total": "Valor (S/)"},
                color_discrete_sequence=["#251B8C"],
            )
            fig_evol_s.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", height=320, margin=dict(t=40, b=20, l=10, r=10))
            st.plotly_chart(fig_evol_s, use_container_width=True)

        with e2:
            fig_alm = px.bar(
                df_top_alm.head(10).sort_values("Valor_Total", ascending=True),
                x="Valor_Total",
                y="Código de almacén",
                orientation="h",
                title="Top 10 Almacenes Destino por Valor (S/)",
                color_discrete_sequence=["#059669"],
            )
            fig_alm.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", height=320, margin=dict(t=40, b=20, l=10, r=10))
            st.plotly_chart(fig_alm, use_container_width=True)

        st.markdown('<div class="section-title">Pareto ABC por Valor Financiero (S/)</div>', unsafe_allow_html=True)
        res_pareto_s = crear_grafico_pareto(df_c, metrica="Valor_Total", titulo_prefijo="Financiero — ")
        if res_pareto_s:
            st.plotly_chart(res_pareto_s[0], use_container_width=True)
            st.plotly_chart(res_pareto_s[1], use_container_width=True)
        else:
            st.info("Sin valores en S/ para graficar Pareto financiero.")

        st.markdown('<div class="section-title">Ranking de Productos por Valor (S/)</div>', unsafe_allow_html=True)
        st.dataframe(
            df_top_prod.head(25),
            use_container_width=True,
            hide_index=True,
            column_config={
                "Costo_Unitario": st.column_config.NumberColumn("Costo 072", format="S/ %.2f"),
                "Cantidad": st.column_config.NumberColumn("Unidades", format="%.2f"),
                "Valor_Total": st.column_config.NumberColumn("Valor Total (S/)", format="S/ %.2f"),
                "% Valor": st.column_config.NumberColumn("% Valor", format="%.2f %%"),
            },
        )

        pdf_exec = generar_pdf_cierre_ejecutivo(
            resumen_kpis={
                "docs": total_docs_c,
                "skus": total_skus_c,
                "dias": total_dias_c,
                "unidades": total_und_c,
                "valor_total": valor_total_c,
                "costo_prom_und": costo_prom_und,
            },
            lineas_narrativa=[x.replace("<b>", "").replace("</b>", "") for x in lineas_narrativa],
            df_mensual=df_mensual,
            df_negocio=df_neg_comp,
            df_top_productos=df_top_prod,
            df_top_almacenes=df_top_alm,
            filtros_txt=filtros_cierre_txt,
        )

        st.download_button(
            label="📑 Descargar Informe Ejecutivo de Cierre (PDF)",
            data=pdf_exec,
            file_name=f"cierre_ejecutivo_072_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
