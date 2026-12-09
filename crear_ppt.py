import os
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# Paleta oscura minimalista de alto contraste
BG_DARK     = RGBColor(15, 23, 42)    # #0F172A fondo principal
CARD_BG     = RGBColor(30, 41, 59)    # #1E293B tarjetas
CARD_BORDER = RGBColor(51, 65, 85)    # #334155 borde sutil
TEXT_WHITE  = RGBColor(248, 250, 252) # #F8FAFC texto principal
TEXT_MUTED  = RGBColor(148, 163, 184) # #94A3B8 texto secundario
ACCENT_BLUE = RGBColor(56, 189, 248)  # #38BDF8 acento técnico
ACCENT_OK   = RGBColor(16, 185, 129)  # #10B981 verde SLO / OK
ACCENT_WARN = RGBColor(245, 158, 11)  # #F59E0B ámbar FinOps
ACCENT_ERR  = RGBColor(239, 68, 68)   # #EF4444 rojo alerta / impacto

FONT_MAIN = "Segoe UI"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank_layout = prs.slide_layouts[6]


def set_bg(slide, color=BG_DARK):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color=CARD_BG, border_color=CARD_BORDER, border_pt=1):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    return shape


def add_text(slide, left, top, width, height, text, size=14, bold=False, color=TEXT_WHITE, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_MAIN
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_bullets(slide, left, top, width, height, items, size=13, color=TEXT_WHITE, space_after=8):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.05)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        if isinstance(item, tuple):
            lead, body = item
            r1 = p.add_run()
            r1.text = f"▪ {lead}: "
            r1.font.name = FONT_MAIN
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = ACCENT_BLUE
            r2 = p.add_run()
            r2.text = body
            r2.font.name = FONT_MAIN
            r2.font.size = Pt(size)
            r2.font.color.rgb = color
        else:
            r = p.add_run()
            r.text = f"▪ {item}"
            r.font.name = FONT_MAIN
            r.font.size = Pt(size)
            r.font.color.rgb = color
    return tb


def add_header(slide, title, subtitle, slide_num):
    set_bg(slide)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(0.38), Inches(0.08), Inches(0.58))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT_BLUE
    bar.line.fill.background()

    add_text(slide, 0.78, 0.30, 10.5, 0.45, title, size=24, bold=True, color=TEXT_WHITE)
    add_text(slide, 0.78, 0.73, 10.5, 0.30, subtitle, size=12, color=TEXT_MUTED)

    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.08), Inches(12.13), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = CARD_BORDER
    line.line.fill.background()

    add_text(slide, 0.6, 7.08, 9.0, 0.30, "NexiTrade SpA · Observabilidad Integral y Gobierno FinOps · ADY1103 EFT", size=10, color=TEXT_MUTED)
    add_text(slide, 11.5, 7.08, 1.23, 0.30, f"{slide_num} / 10", size=10, bold=True, color=ACCENT_BLUE, align=PP_ALIGN.RIGHT)


def add_image_fit(slide, rel_path, left, top, max_w, max_h, caption=None):
    box = add_rect(slide, left, top, max_w, max_h, fill_color=RGBColor(17, 24, 39), border_color=CARD_BORDER)
    img_top = top + 0.08
    avail_h = max_h - (0.36 if caption else 0.16)
    avail_w = max_w - 0.16

    if os.path.exists(rel_path):
        with Image.open(rel_path) as im:
            iw, ih = im.size
        ratio = min(avail_w / iw, avail_h / ih)
        w = iw * ratio
        h = ih * ratio
        x = left + (max_w - w) / 2
        y = img_top + (avail_h - h) / 2
        slide.shapes.add_picture(rel_path, Inches(x), Inches(y), width=Inches(w), height=Inches(h))
    else:
        add_text(slide, left + 0.2, top + max_h / 2 - 0.2, max_w - 0.4, 0.4,
                 f"[Imagen no encontrada: {rel_path}]", size=11, color=ACCENT_WARN, align=PP_ALIGN.CENTER)

    if caption:
        add_text(slide, left + 0.1, top + max_h - 0.28, max_w - 0.2, 0.24, caption, size=10, color=TEXT_MUTED, align=PP_ALIGN.CENTER)
    return box


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# ==============================================================================
# SLIDE 1 · PORTADA
# ==============================================================================
s1 = prs.slides.add_slide(blank_layout)
set_bg(s1)

accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.0), Inches(0.0), Inches(0.22), Inches(7.5))
accent.fill.solid()
accent.fill.fore_color.rgb = ACCENT_BLUE
accent.line.fill.background()

add_text(s1, 0.9, 0.95, 11.5, 0.4, "EVALUACIÓN FINAL TRANSVERSAL · MONITOREOS Y OBSERVABILIDAD (ADY1103)", size=12, bold=True, color=ACCENT_BLUE)
add_text(s1, 0.9, 1.55, 11.5, 1.45, "Observabilidad Integral y\nGobierno FinOps en AWS", size=44, bold=True, color=TEXT_WHITE)
add_text(s1, 0.9, 3.25, 11.5, 0.6, "Caso de Estudio: NexiTrade SpA (Rubro Fintech)", size=22, color=TEXT_MUTED)

add_rect(s1, 0.9, 4.35, 11.5, 1.75, fill_color=CARD_BG, border_color=CARD_BORDER)
add_text(s1, 1.2, 4.55, 5.2, 0.35, "Autor", size=11, color=TEXT_MUTED)
add_text(s1, 1.2, 4.85, 5.2, 0.40, "Enzo Soto Ramírez", size=18, bold=True, color=TEXT_WHITE)
add_text(s1, 1.2, 5.35, 5.2, 0.40, "Duoc UC · Diciembre 2026", size=13, color=TEXT_MUTED)

add_text(s1, 6.7, 4.55, 5.4, 0.35, "Infraestructura y Repositorio Público", size=11, color=TEXT_MUTED)
add_text(s1, 6.7, 4.88, 5.4, 0.35, "AWS us-east-1 · EC2 t3.small (i-02b082d1f7e276c8d)", size=13, bold=True, color=TEXT_WHITE)
add_text(s1, 6.7, 5.32, 5.4, 0.40, "github.com/Kuyime/nexitrade-eft-observabilidad", size=13, bold=True, color=ACCENT_BLUE)

add_notes(s1, "Guion (20 s): Hola, soy Enzo Soto Ramírez. En esta presentación demostraré la arquitectura híbrida de observabilidad y gobierno FinOps implementada en AWS para NexiTrade SpA, validando con el sistema en vivo cómo detectamos un incidente crítico en menos de dos minutos.")


# ==============================================================================
# SLIDE 2 · PROBLEMA DE NEGOCIO Y SLO / SLA
# ==============================================================================
s2 = prs.slides.add_slide(blank_layout)
add_header(s2, "Contexto del Negocio y Compromisos de Confiabilidad", "Impacto financiero de incidentes 5xx y metas SLO / SLA de NexiTrade SpA", 2)

kpis = [
    ("USD 83.200", "Impacto por incidente", "USD 249.600/año (3 incidentes)", ACCENT_ERR),
    ("≥ 99,00%", "SLO Disponibilidad", "Errores 5xx ≤ 1,00% (432 min/mes)", ACCENT_OK),
    ("≤ 1,5 s", "SLO Latencia p95", "Respuesta crítica en /trade y /settle", ACCENT_BLUE),
    ("≥ 88,0%", "SLA Conversión", "Disponibilidad comercial ≥ 98,0%", ACCENT_WARN),
]
for idx, (val, lbl, sub, col) in enumerate(kpis):
    x = 0.6 + idx * 3.09
    add_rect(s2, x, 1.35, 2.86, 1.75)
    top_strip = s2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.35), Inches(2.86), Inches(0.08))
    top_strip.fill.solid()
    top_strip.fill.fore_color.rgb = col
    top_strip.line.fill.background()
    add_text(s2, x + 0.15, 1.55, 2.56, 0.55, val, size=28, bold=True, color=col, align=PP_ALIGN.CENTER)
    add_text(s2, x + 0.15, 2.15, 2.56, 0.35, lbl, size=13, bold=True, color=TEXT_WHITE, align=PP_ALIGN.CENTER)
    add_text(s2, x + 0.15, 2.52, 2.56, 0.45, sub, size=10.5, color=TEXT_MUTED, align=PP_ALIGN.CENTER)

add_rect(s2, 0.6, 3.40, 5.9, 3.40)
add_text(s2, 0.85, 3.60, 5.4, 0.4, "Problema Operativo Identificado", size=16, bold=True, color=ACCENT_ERR)
add_bullets(s2, 0.85, 4.10, 5.4, 2.55, [
    ("Operación en tiempo real", "Ejecución (/api/trade) y liquidación (/api/settle) de órdenes bursátiles."),
    ("Causa raíz recurrente", "Fallas de resolución DNS y fuga de descriptores (FDs) que escalan a HTTP 503/500."),
    ("Brecha previa", "Sin correlación entre infraestructura, logs y negocio, el tiempo de detección (MTTD) escalaba a horas."),
], size=13, space_after=12)

add_rect(s2, 6.83, 3.40, 5.9, 3.40)
add_text(s2, 7.08, 3.60, 5.4, 0.4, "Objetivo de la Solución", size=16, bold=True, color=ACCENT_OK)
add_bullets(s2, 7.08, 4.10, 5.4, 2.55, [
    ("Detección temprana (< 2 min)", "Alertar automáticamente al cruzar el 1% de errores 5xx antes de romper el SLA."),
    ("Trazabilidad auditable", "Cadena completa desde el evento JSON de error hasta el correo SNS recibido."),
    ("Control FinOps", "Visibilidad del gasto por servicio/ambiente y alarma diaria ante anomalías en ECS."),
], size=13, space_after=12)

add_notes(s2, "Guion (40 s): NexiTrade opera órdenes bursátiles críticas. Cada incidente de DNS y errores 5xx le cuesta 83.200 dólares. Fijamos un SLO de 99% de disponibilidad y latencia p95 menor a 1,5 segundos para proteger el SLA de conversión de al menos 88%.")


# ==============================================================================
# SLIDE 3 · ARQUITECTURA HÍBRIDA Y SEGURIDAD
# ==============================================================================
s3 = prs.slides.add_slide(blank_layout)
add_header(s3, "Arquitectura Híbrida de Observabilidad y Seguridad", "Integración Open Source (Docker) + Servicios Nativos de AWS en us-east-1", 3)

stages = [
    ("1. Origen · EC2 t3.small", ACCENT_BLUE, [
        "Simulador Fintech (:8000/metrics)",
        "Logs JSON (sre_transactions.log)",
        "CloudWatch Agent (RAM y Disco /)",
        "Red directa: network_mode: host",
    ]),
    ("2. Recolección y Almacenamiento", ACCENT_WARN, [
        "Prometheus v2.45.0 (scrape 15s, ret. 15d)",
        "CloudWatch Logs (/sre-lab/transacciones, 7d)",
        "Filtro métrico: { $.level = \"ERROR\" }",
        "Namespaces: SRELab/EC2, Incidente, FinOpsLab",
    ]),
    ("3. Visualización y Alertamiento", ACCENT_OK, [
        "Grafana 10.0.3 (3 tableros + alerta SLO)",
        "Dashboard Unificado CloudWatch",
        "Alarmas: 5xx (>=12/min) y Costo (>USD 50/d)",
        "Notificación externa: Amazon SNS Email",
    ]),
]
for idx, (st_title, col, bullets) in enumerate(stages):
    x = 0.6 + idx * 4.18
    add_rect(s3, x, 1.35, 3.77, 2.65)
    add_text(s3, x + 0.18, 1.50, 3.4, 0.38, st_title, size=14, bold=True, color=col)
    add_bullets(s3, x + 0.18, 1.95, 3.4, 1.95, bullets, size=11.5, space_after=7)
    if idx < 2:
        add_text(s3, x + 3.78, 2.35, 0.38, 0.5, "➜", size=24, bold=True, color=ACCENT_BLUE, align=PP_ALIGN.CENTER)

add_rect(s3, 0.6, 4.28, 5.9, 2.52)
add_text(s3, 0.85, 4.45, 5.4, 0.38, "Seguridad y Principio de Mínimo Privilegio", size=15, bold=True, color=ACCENT_BLUE)
add_bullets(s3, 0.85, 4.90, 5.4, 1.8, [
    ("Firewall restrictivo", "Security Group limitado a IP fija (/32) en puertos 22, 3000 y 9090 (cero 0.0.0.0/0)."),
    ("Cero credenciales estáticas", "Autenticación temporal mediante IAM Role (LabRole) para agente, CLI y Grafana."),
    ("Repositorio limpio", ".gitignore bloquea llaves .pem, logs y entornos virtuales."),
], size=12, space_after=8)

add_rect(s3, 6.83, 4.28, 5.9, 2.52)
add_text(s3, 7.08, 4.45, 5.4, 0.38, "Justificación del Enfoque Híbrido", size=15, bold=True, color=ACCENT_OK)
add_bullets(s3, 7.08, 4.90, 5.4, 1.8, [
    ("Alta resolución sin sobrecosto", "Prometheus recolecta métricas de app cada 15s sin pagar métricas personalizadas."),
    ("Visibilidad completa del SO", "CloudWatch Agent cubre RAM y Disco raíz no expuestos por el hipervisor EC2."),
    ("Alertas fuera de banda", "CloudWatch + SNS garantizan entrega por correo aunque nadie mire el monitor."),
], size=12, space_after=8)

add_notes(s3, "Guion (50 s): Esta es la arquitectura híbrida desplegada en EC2 t3.small. Usamos Docker con network_mode host para Prometheus y Grafana, y CloudWatch Agent para RAM, disco y envío de logs JSON. A nivel de seguridad cerramos los puertos solo a nuestra IP /32 y autenticamos sin Access Keys usando IAM Role.")


# ==============================================================================
# SLIDE 4 · PROMETHEUS Y CONSULTAS PROMQL
# ==============================================================================
s4 = prs.slides.add_slide(blank_layout)
add_header(s4, "Recolección en Tiempo Real: Prometheus y PromQL", "Validación de targets UP y diagnóstico técnico mediante consultas PromQL", 4)

add_rect(s4, 0.6, 1.30, 4.2, 5.50)
add_text(s4, 0.82, 1.48, 3.8, 0.38, "Scraping y Métricas Clave", size=15, bold=True, color=ACCENT_BLUE)
add_bullets(s4, 0.82, 1.95, 3.8, 4.65, [
    ("Jobs UP (15s)", "prometheus (:9090) y simulador_negocio (:8000/metrics) saludables."),
    ("Tráfico HTTP", "http_requests_total segmentado por status_code y endpoint."),
    ("Fuga de recursos", "process_fds_open evidencia escalada de descriptores abiertos durante el incidente."),
    ("Latencia p95", "histogram_quantile(0.95, ...) detecta quiebre del umbral de 1,5 s."),
    ("Resolución DNS", "network_dns_resolution_ms confirma la degradación en la causa raíz."),
], size=12, space_after=12)

add_image_fit(s4, "evidencias/prometheus/Captura de pantalla 2026-12-07 225926.png", 5.0, 1.30, 7.73, 2.55, "Prometheus /targets: prometheus y simulador_negocio en estado UP")
add_image_fit(s4, "evidencias/prometheus/Captura de pantalla 2026-12-08 213322.png", 5.0, 4.03, 3.78, 2.77, "PromQL: Tráfico y fuga de recursos")
add_image_fit(s4, "evidencias/prometheus/Captura de pantalla 2026-12-08 213436.png", 8.95, 4.03, 3.78, 2.77, "PromQL: Latencia DNS durante incidente")

add_notes(s4, "Guion (30 s): En Prometheus verificamos ambos jobs en UP haciendo scraping cada 15 segundos. Las consultas PromQL muestran claramente la curva del incidente en descriptores de archivo, latencia p95 y resolución DNS.")


# ==============================================================================
# SLIDE 5 · DASHBOARDS UNIFICADOS (INFRAESTRUCTURA Y NEGOCIO)
# ==============================================================================
s5 = prs.slides.add_slide(blank_layout)
add_header(s5, "Visualización Unificada por Audiencia en Grafana", "Correlación entre causa raíz técnica (SRE) e impacto comercial (Gerencia)", 5)

add_rect(s5, 0.6, 1.30, 5.92, 1.15)
add_text(s5, 0.80, 1.40, 5.5, 0.32, "Vista Técnica · Infraestructura (Prometheus + CloudWatch)", size=13.5, bold=True, color=ACCENT_BLUE)
add_text(s5, 0.80, 1.74, 5.5, 0.65, "Integra CPU del proceso, FDs abiertos, hilos y latencia p95 desde Prometheus junto a CPU de EC2, Memoria RAM y Disco (/) desde CloudWatch.", size=11, color=TEXT_MUTED)
add_image_fit(s5, "evidencias/dashboards/NexiTrade - Infraestructura (Técnico).png", 0.6, 2.58, 5.92, 4.22, "NexiTrade - Infraestructura (Técnico)")

add_rect(s5, 6.81, 1.30, 5.92, 1.15)
add_text(s5, 7.01, 1.40, 5.5, 0.32, "Vista Ejecutiva · Negocio (SLO y SLA en Vivo)", size=13.5, bold=True, color=ACCENT_OK)
add_text(s5, 7.01, 1.74, 5.5, 0.65, "Traduce los errores técnicos a órdenes intentadas, exitosas y mermas, comparando en vivo la tasa de conversión (SLA ≥ 88%) y errores 5xx (SLO ≤ 1%).", size=11, color=TEXT_MUTED)
add_image_fit(s5, "evidencias/dashboards/NexiTrade - Negocio (Ejecutivo).png", 6.81, 2.58, 5.92, 4.22, "NexiTrade - Negocio (Ejecutivo)")

add_notes(s5, "Guion (35 s): En Grafana separamos los tableros por audiencia. A la izquierda, el equipo técnico correlaciona métricas de Prometheus con RAM y disco de CloudWatch. A la derecha, gerencia ve de inmediato la caída de conversión y el salto de errores 5xx sobre el SLO.")


# ==============================================================================
# SLIDE 6 · ALERTAMIENTO BASADO EN SLO
# ==============================================================================
s6 = prs.slides.add_slide(blank_layout)
add_header(s6, "Alertamiento Matemático Basado en SLO", "Reglas anti-ruido en Grafana y CloudWatch derivadas del presupuesto de error", 6)

add_rect(s6, 0.6, 1.30, 4.85, 5.50)
add_text(s6, 0.82, 1.48, 4.4, 0.38, "Fundamentación de Umbrales", size=15, bold=True, color=ACCENT_ERR)
add_bullets(s6, 0.82, 1.95, 4.4, 4.7, [
    ("Derivación del SLO 99%", "A 20 req/s (1.200 req/min), el 1% máximo permitido equivale exactamente a 12 ERROR/min."),
    ("Alarma CloudWatch", "alarma-errores-incidente-eft: EventosIncidente ≥ 12 en 1 min (notBreaching) → SNS."),
    ("Alerta Grafana", "Alerta-Errores-5xx-SLO-NexiTrade sobre ratio PromQL 5xx > 0.01."),
    ("Control anti-ruido", "Evaluación cada 1m con Pending de 2m para ignorar micro-picos."),
    ("Resultado real", "Disparó a estado Firing marcando 0.31021 (31,02% de errores 5xx)."),
], size=12, space_after=11)

add_image_fit(s6, "evidencias/alertas/Captura de pantalla 2026-12-07 231011.png", 5.68, 1.30, 7.05, 2.40, "Regla Alerta-Errores-5xx-SLO-NexiTrade en estado Firing (evaluación 1m)")
add_image_fit(s6, "evidencias/alertas/Captura de pantalla 2026-12-07 231122.png", 5.68, 3.88, 7.05, 2.92, "Consulta PromQL, valor medido 0.31021 y condición Threshold Is above 0.01")

add_notes(s6, "Guion (40 s): Ningún umbral fue arbitrario. Con 1.200 transacciones por minuto, el 1% del SLO son exactamente 12 errores por minuto en CloudWatch. En Grafana usamos el ratio PromQL con umbral 0.01 y ventana Pending de 2 minutos; durante el incidente llegó a 31% y pasó a rojo Firing.")


# ==============================================================================
# SLIDE 7 · TRAZABILIDAD COMPLETA (6 ESLABONES)
# ==============================================================================
s7 = prs.slides.add_slide(blank_layout)
add_header(s7, "Trazabilidad Extremo a Extremo (6 Eslabones)", "Cadena auditable verificada en la ventana 2026-12-08 01:55 – 02:15 UTC", 7)

steps = [
    ("01 · Log JSON", "ERROR HTTP 503\n/api/settle\n02:00:54 UTC"),
    ("02 · Log Group", "/sre-lab/transacciones\nRetención 7 días\nStream EC2"),
    ("03 · Filtro", "errores-5xx-eft\n{ $.level = \"ERROR\" }\nValor = 1"),
    ("04 · Métrica", "SRELab/Incidente\nEventosIncidente\nPico: 436/min"),
    ("05 · Alarma", "Umbral ≥ 12/min\nEstado ALARM\n02:02 – 02:13 UTC"),
    ("06 · Correo SNS", "OK -> ALARM\nDato 66.0 ≥ 12.0\n02:02:37 UTC"),
]
for idx, (st_h, st_b) in enumerate(steps):
    x = 0.6 + idx * 2.05
    col = ACCENT_ERR if idx >= 4 else ACCENT_BLUE
    add_rect(s7, x, 1.30, 1.88, 1.55)
    add_text(s7, x + 0.08, 1.40, 1.72, 0.32, st_h, size=11.5, bold=True, color=col, align=PP_ALIGN.CENTER)
    add_text(s7, x + 0.08, 1.78, 1.72, 0.98, st_b, size=10, color=TEXT_WHITE, align=PP_ALIGN.CENTER)
    if idx < 5:
        add_text(s7, x + 1.86, 1.85, 0.22, 0.35, "›", size=18, bold=True, color=TEXT_MUTED, align=PP_ALIGN.CENTER)

add_image_fit(s7, "evidencias/trazabilidad/01_evento_log.png", 0.6, 3.08, 3.92, 3.72, "01 · Evento JSON ERROR 503 (02:00:54 UTC)")
add_image_fit(s7, "evidencias/trazabilidad/05_evento_log.png", 4.71, 3.08, 3.92, 3.72, "05 · Alarma CloudWatch en rojo ALARM")
add_image_fit(s7, "evidencias/trazabilidad/06_correo_sns.png", 8.82, 3.08, 3.92, 3.72, "06 · Correo real SNS (02:02:37 UTC)")

add_notes(s7, "Guion (45 s): Aquí se demuestra la trazabilidad completa con horas exactas: a las 02:00:54 UTC entra el log JSON de error 503 en CloudWatch Logs, el filtro métrico lo convierte en EventosIncidente, la alarma detecta 66 errores sobre el umbral de 12 y a las 02:02:37 UTC recibimos el correo oficial en Gmail. MTTD menor a 2 minutos.")


# ==============================================================================
# SLIDE 8 · TRANSICIÓN A DEMOSTRACIÓN EN VIVO
# ==============================================================================
s8 = prs.slides.add_slide(blank_layout)
add_header(s8, "Demostración en Vivo del Sistema", "Recorrido operativo en tiempo real sobre AWS, Prometheus, Grafana y GitHub", 8)

demo_items = [
    ("1", "Infraestructura y Servicios", "Terminal SSH: docker compose ps (Prometheus/Grafana Up), estado del CloudWatch Agent y arranque del simulador Fintech."),
    ("2", "Prometheus en Vivo", "Verificación de /targets en UP y ejecución de consulta PromQL observando la curva del incidente."),
    ("3", "Dashboards Reaccionando", "Recorrido por Grafana (Infraestructura, Negocio y Costos/Pérdidas) más el Dashboard Unificado de CloudWatch."),
    ("4", "Alertas y Notificación SNS", "Regla de Grafana en Firing, transición de alarma-errores-incidente-eft en CloudWatch y correo real en Gmail."),
    ("5", "Repositorio Público", "Revisión rápida de github.com/Kuyime/nexitrade-eft-observabilidad con configuraciones comentadas y evidencias."),
]
for idx, (num, title_d, desc_d) in enumerate(demo_items):
    y = 1.40 + idx * 1.07
    add_rect(s8, 1.1, y, 11.13, 0.90)
    badge = add_rect(s8, 1.28, y + 0.16, 0.58, 0.58, fill_color=ACCENT_BLUE, border_color=None)
    add_text(s8, 1.28, y + 0.24, 0.58, 0.45, num, size=18, bold=True, color=BG_DARK, align=PP_ALIGN.CENTER)
    add_text(s8, 2.05, y + 0.10, 9.8, 0.34, title_d, size=15, bold=True, color=TEXT_WHITE)
    add_text(s8, 2.05, y + 0.44, 9.8, 0.40, desc_d, size=12, color=TEXT_MUTED)

add_notes(s8, "Guion (Cambio de escena en OBS): Ahora paso a mostrar el sistema funcionando en vivo. [Cambiar a la escena de captura de pantalla y seguir los 5 bloques en orden por 3 a 4 minutos, luego volver a la Diapositiva 9].")


# ==============================================================================
# SLIDE 9 · GOBIERNO FINOPS Y CONTROL DE COSTOS
# ==============================================================================
s9 = prs.slides.add_slide(blank_layout)
add_header(s9, "Gobierno FinOps y Control Presupuestario", "Análisis de gasto en 13 días (FinOpsLab/Costos), anomalía ECS y alarma diaria", 9)

add_rect(s9, 0.6, 1.30, 5.25, 5.50)
add_text(s9, 0.82, 1.45, 4.8, 0.36, "Gasto Total Observado: USD 1.699,69", size=16, bold=True, color=ACCENT_WARN)
add_text(s9, 0.82, 1.82, 4.8, 0.30, "Producción: USD 1.481,29 (87,15%) · Desarrollo: USD 218,40 (12,85%)", size=11, color=TEXT_MUTED)

add_bullets(s9, 0.82, 2.22, 4.8, 4.45, [
    ("Top 3 Producción", "ECS (USD 546,60 · 36,9%), DynamoDB (USD 289,28) y ElastiCache (USD 230,74)."),
    ("Anomalía detectada", "ECS registró pico de USD 9,012/h el 27 nov, casi duplicando Media+3σ (USD 4,596/h) y superando USD 60/día."),
    ("Alarma presupuestaria", "alarma-costo-eft configurada en UnblendedCost > USD 50/día sobre ECS Producción (~19% sobre la media de USD 42,05/día)."),
    ("Gobierno por Tags", "Project=ADY1103-EFT, Rubro=Fintech, Environment=Produccion, Owner=EnzoSoto."),
    ("Optimización Dev", "Apagado fuera de horario hábil y fines de semana proyecta 40%–55% de ahorro (~USD 200–275/mes)."),
], size=11.5, space_after=9)

add_image_fit(s9, "evidencias/costos/resumen_finops.png", 6.08, 1.30, 6.65, 2.65, "Resumen oficial FinOps (13 días · Total USD 1.699,69)")
add_image_fit(s9, "evidencias/costos/alarma_costo_ecs.png", 6.08, 4.10, 3.24, 2.70, "alarma-costo-eft (> USD 50/día)")
add_image_fit(s9, "evidencias/costos/costos_desarrollo.png", 9.49, 4.10, 3.24, 2.70, "Ciclo horario en Desarrollo")

add_notes(s9, "Guion (50 s): En la capa FinOps analizamos 13 días con un total de 1.699,69 dólares. ECS concentra el 36,9% de Producción y presentó una anomalía de 9,012 dólares por hora, por lo que fijamos alarma-costo-eft en 50 dólares diarios. Además, el perfil horario de Desarrollo demuestra que automatizar el apagado nocturno y de fin de semana ahorra entre 40% y 55% en ese ambiente.")


# ==============================================================================
# SLIDE 10 · ROI, CONCLUSIONES Y CIERRE
# ==============================================================================
s10 = prs.slides.add_slide(blank_layout)
add_header(s10, "Retorno de Inversión (ROI) y Conclusiones", "Impacto de la observabilidad integral frente al riesgo financiero de NexiTrade SpA", 10)

roi_cards = [
    ("< 0,1%", "Costo vs. Impacto", "Stack (~USD 15/mes) frente a USD 83.200 por incidente", ACCENT_OK),
    ("< 2 min", "MTTD Comprobado", "De evento JSON 503 a alerta SNS recibida en correo", ACCENT_BLUE),
    ("40% – 55%", "Ahorro en Desarrollo", "~USD 200–275/mes apagando recursos fuera de horario", ACCENT_WARN),
]
for idx, (val, ttl, desc, col) in enumerate(roi_cards):
    x = 0.6 + idx * 4.13
    add_rect(s10, x, 1.35, 3.88, 1.95)
    add_text(s10, x + 0.15, 1.52, 3.58, 0.60, val, size=32, bold=True, color=col, align=PP_ALIGN.CENTER)
    add_text(s10, x + 0.15, 2.18, 3.58, 0.35, ttl, size=14, bold=True, color=TEXT_WHITE, align=PP_ALIGN.CENTER)
    add_text(s10, x + 0.15, 2.55, 3.58, 0.55, desc, size=11, color=TEXT_MUTED, align=PP_ALIGN.CENTER)

add_rect(s10, 0.6, 3.60, 12.13, 2.45)
add_text(s10, 0.88, 3.78, 11.5, 0.38, "Conclusiones Clave", size=16, bold=True, color=ACCENT_BLUE)
add_bullets(s10, 0.88, 4.22, 11.5, 1.7, [
    ("Observabilidad accionable", "La arquitectura híbrida correlaciona síntomas técnicos, métricas de negocio y trazabilidad auditable sin depender de observación manual."),
    ("Gobierno sostenible", "El etiquetado FinOps, la retención acotada (7d Logs / 15d Prometheus) y la alarma en ECS previenen sobrecostos silenciosos."),
    ("ROI inmediato", "Detectar y contener un solo incidente mayor paga la infraestructura de observabilidad por años."),
], size=13, space_after=10)

add_rect(s10, 0.6, 6.22, 12.13, 0.65, fill_color=RGBColor(23, 37, 84), border_color=ACCENT_BLUE)
add_text(s10, 0.85, 6.36, 11.6, 0.38, "Repositorio completo (configuraciones comentadas + evidencias): https://github.com/Kuyime/nexitrade-eft-observabilidad", size=13, bold=True, color=TEXT_WHITE, align=PP_ALIGN.CENTER)

add_notes(s10, "Guion (30 s): En conclusión, mantener este stack híbrido cuesta alrededor de 15 dólares al mes, menos del 0,1% de un solo incidente mayor. Con detección bajo dos minutos y control FinOps activo, NexiTrade protege tanto su SLA como su presupuesto cloud. Muchas gracias.")

output_name = "Presentacion_EFT_NexiTrade_SpA.pptx"
prs.save(output_name)
print(f"Presentación generada correctamente: {os.path.abspath(output_name)}")