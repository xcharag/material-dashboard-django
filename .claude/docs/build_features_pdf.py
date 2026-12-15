import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                                Table, TableStyle, PageBreak, KeepTogether, NextPageTemplate)

OUT = sys.argv[1]

pdfmetrics.registerFont(TTFont('Arial', 'C:/Windows/Fonts/arial.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Bold', 'C:/Windows/Fonts/arialbd.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Italic', 'C:/Windows/Fonts/ariali.ttf'))
from reportlab.lib.fonts import addMapping
addMapping('Arial', 0, 0, 'Arial'); addMapping('Arial', 1, 0, 'Arial-Bold'); addMapping('Arial', 0, 1, 'Arial-Italic')

INK = colors.HexColor('#1F2A37')
MUTED = colors.HexColor('#5B6675')
ACCENT = colors.HexColor('#0F766E')
ACCENT_LIGHT = colors.HexColor('#E6F4F2')
RULE = colors.HexColor('#D5DCE3')
ZEBRA = colors.HexColor('#F5F7F9')

base = dict(fontName='Arial', textColor=INK)
S = {
    'body': ParagraphStyle('body', fontSize=10, leading=14.5, spaceAfter=6, **base),
    'small': ParagraphStyle('small', fontSize=8.5, leading=11.5, **base),
    'cell': ParagraphStyle('cell', fontSize=8.8, leading=11.8, **base),
    'cellb': ParagraphStyle('cellb', fontSize=8.8, leading=11.8, fontName='Arial-Bold', textColor=colors.white),
    'h1': ParagraphStyle('h1', fontName='Arial-Bold', fontSize=17, leading=21, textColor=ACCENT, spaceBefore=14, spaceAfter=10, keepWithNext=1),
    'h2': ParagraphStyle('h2', fontName='Arial-Bold', fontSize=12.5, leading=16, textColor=INK, spaceBefore=12, spaceAfter=5, keepWithNext=1),
    'bullet': ParagraphStyle('bullet', fontSize=10, leading=14, leftIndent=14, bulletIndent=3, spaceAfter=2.5, **base),
    'meta': ParagraphStyle('meta', fontSize=8.5, leading=11, textColor=MUTED, fontName='Arial', spaceAfter=8),
    'cover_t': ParagraphStyle('ct', fontName='Arial-Bold', fontSize=34, leading=40, textColor=colors.white),
    'cover_s': ParagraphStyle('cs', fontName='Arial', fontSize=15, leading=21, textColor=colors.white),
    'cover_m': ParagraphStyle('cm', fontName='Arial', fontSize=10.5, leading=15, textColor=colors.HexColor('#CDEBE7')),
    'toc': ParagraphStyle('toc', fontSize=10.5, leading=17, **base),
}

W, H = A4
M = 2.1 * cm


def cover(c, doc):
    c.saveState()
    c.setFillColor(ACCENT); c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(colors.HexColor('#0B5E58')); c.rect(0, 0, W, 5.2 * cm, stroke=0, fill=1)
    c.restoreState()


def page(c, doc):
    c.saveState()
    c.setStrokeColor(RULE); c.setLineWidth(0.6)
    c.line(M, H - 1.4 * cm, W - M, H - 1.4 * cm)
    c.setFont('Arial', 8); c.setFillColor(MUTED)
    c.drawString(M, H - 1.2 * cm, 'CereDB · Funcionalidades del sistema')
    c.drawRightString(W - M, 1.2 * cm, f'Página {doc.page}')
    c.drawString(M, 1.2 * cm, 'Sistema de gestión clínica con IA y monitoreo EEG')
    c.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=M, rightMargin=M, topMargin=2.1 * cm, bottomMargin=2 * cm,
                      title='CereDB — Funcionalidades del sistema', author='Proyecto de tesis CereDB',
                      subject='Descripción funcional del sistema de gestión clínica CereDB')
frame = Frame(M, 2 * cm, W - 2 * M, H - 4.1 * cm, id='f')
cframe = Frame(M, 6 * cm, W - 2 * M, H - 10 * cm, id='c')
doc.addPageTemplates([PageTemplate('cover', [cframe], onPage=cover), PageTemplate('main', [frame], onPage=page)])

st = []
P = lambda t, s='body': Paragraph(t, S[s])


def bullets(items):
    return [Paragraph(i, S['bullet'], bulletText='•') for i in items]


def table(header, rows, widths, first_bold=False):
    data = [[Paragraph(h, S['cellb']) for h in header]]
    for r in rows:
        data.append([Paragraph(('<b>%s</b>' % x) if (first_bold and j == 0) else x, S['cell']) for j, x in enumerate(r)])
    t = Table(data, colWidths=widths, repeatRows=1)
    style = [('BACKGROUND', (0, 0), (-1, 0), ACCENT), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
             ('LINEBELOW', (0, 0), (-1, -1), 0.4, RULE), ('TOPPADDING', (0, 0), (-1, -1), 4),
             ('BOTTOMPADDING', (0, 0), (-1, -1), 4), ('LEFTPADDING', (0, 0), (-1, -1), 5), ('RIGHTPADDING', (0, 0), (-1, -1), 5)]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(('BACKGROUND', (0, i), (-1, i), ZEBRA))
    t.setStyle(TableStyle(style))
    return t


def callout(text):
    t = Table([[Paragraph(text, S['body'])]], colWidths=[W - 2 * M])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), ACCENT_LIGHT), ('LINEBEFORE', (0, 0), (0, -1), 3, ACCENT),
                           ('LEFTPADDING', (0, 0), (-1, -1), 10), ('TOPPADDING', (0, 0), (-1, -1), 7), ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
    return t


def module(title, route, desc, items):
    block = [P(title, 'h2')]
    if route:
        block.append(P('Ruta: ' + route, 'meta'))
    block.append(P(desc))
    block += bullets(items)
    return KeepTogether(block)

FW = W - 2 * M

# ---------------- Cover ----------------
st += [P('CereDB', 'cover_t'), Spacer(1, 10),
       P('Sistema de gestión clínica con reportes de inteligencia artificial y monitoreo EEG de emociones', 'cover_s'),
       Spacer(1, 26),
       P('Documento de funcionalidades del sistema', 'cover_m'),
       P('Aplicación web Django 4.2 · Aplicación de escritorio EEG · Base de datos PostgreSQL compartida', 'cover_m'),
       Spacer(1, 150),
       P('Proyecto de tesis · Diciembre 2026', 'cover_m'),
       NextPageTemplate('main'), PageBreak()]

# ---------------- TOC ----------------
st.append(P('Contenido', 'h1'))
toc = ['1. Resumen del sistema', '2. Arquitectura general', '3. Usuarios y roles',
       '4. Módulos funcionales de la aplicación web', '5. Aplicación de escritorio EEG',
       '6. Ciclo de vida de una consulta', '7. Tecnologías utilizadas', '8. Despliegue y operación']
st += [P(t, 'toc') for t in toc]
st.append(Spacer(1, 18))
st.append(callout('<b>En una frase:</b> CereDB reúne en una sola plataforma la agenda, el expediente clínico, '
                  'los cobros, un asistente de IA que analiza el historial de cada paciente y las estadísticas '
                  'emocionales obtenidas con una diadema EEG, para psicólogos y psiquiatras en Bolivia.'))
st.append(PageBreak())

# ---------------- 1 ----------------
st.append(P('1. Resumen del sistema', 'h1'))
st.append(P('CereDB es un sistema de gestión clínica orientado a profesionales de salud mental (psicólogos y '
            'psiquiatras) y a su personal de secretaría. Fue diseñado para el contexto boliviano: interfaz en '
            'español (locale <i>es-bo</i>), zona horaria America/La_Paz y moneda por defecto el boliviano (BOB).'))
st.append(P('El sistema centraliza todo lo que ocurre alrededor de la atención de un paciente:'))
st += bullets(['Registro de <b>pacientes</b> y <b>profesionales</b>, con especialidades y consultorios.',
               '<b>Agendamiento de citas</b> con validación de disponibilidad y calendario por consultorio.',
               '<b>Sesión clínica</b> con notas y documentos adjuntos (exámenes, resultados, informes).',
               '<b>Historial clínico</b> completo por paciente.',
               '<b>Gestión financiera</b>: cobros esperados por consulta y pagos parciales o totales.',
               '<b>Reportes con IA</b>: un asistente que resume el expediente y responde preguntas usando RAG.',
               '<b>Monitoreo EEG</b>: detección de emociones con una red neuronal y estadísticas en la web.'])
st.append(Spacer(1, 6))
st.append(table(['Indicador', 'Valor'], [
    ['Aplicaciones', '2 (web Django + escritorio Python)'],
    ['Entidades de datos principales', '17 modelos de dominio (pacientes, consultas, finanzas, IA, EEG, disponibilidad)'],
    ['Pantallas y endpoints web', 'Unas 50 rutas'],
    ['Roles de usuario', 'Administrador, Secretaría, Psicólogo, Psiquiatra'],
    ['Precisión del modelo de emociones', '97,66 % en el conjunto de prueba (3 clases)'],
], [FW * 0.4, FW * 0.6], first_bold=True))

# ---------------- 2 ----------------
st.append(PageBreak()); st.append(P('2. Arquitectura general', 'h1'))
st.append(P('El proyecto está compuesto por <b>dos programas independientes</b> que comparten una única base de '
            'datos PostgreSQL. Una sesión grabada en la aplicación de escritorio aparece automáticamente en la web, '
            'sin sincronización manual.'))
arch = Table([
    [P('<b>Aplicación web (Django 4.2)</b><br/>Gestión clínica, agenda, finanzas, IA y estadísticas EEG. '
       'Accesible desde cualquier navegador.', 'cell'),
     P('<b>Aplicación de escritorio EEG</b><br/>Lee la diadema Neurosky por Bluetooth, procesa la señal y '
       'clasifica emociones con una CNN.', 'cell')],
    [P('<b>Base de datos PostgreSQL compartida («ceredb»)</b><br/>La web usa el ORM de Django; el escritorio '
       'escribe con SQL directo (psycopg2) en las mismas tablas.', 'cell'), ''],
    [P('<b>OpenAI (nube)</b>: Files API, Vector Stores, Conversations y Responses API, usado únicamente por el '
       'módulo de reportes con IA de la web.', 'cell'), ''],
], colWidths=[FW / 2, FW / 2])
arch.setStyle(TableStyle([('SPAN', (0, 1), (1, 1)), ('SPAN', (0, 2), (1, 2)),
                          ('BOX', (0, 0), (-1, -1), 0.8, ACCENT), ('INNERGRID', (0, 0), (-1, -1), 0.8, ACCENT),
                          ('BACKGROUND', (0, 1), (-1, 1), ACCENT_LIGHT), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                          ('TOPPADDING', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                          ('LEFTPADDING', (0, 0), (-1, -1), 8)]))
st += [arch, Spacer(1, 8)]
st.append(P('<b>¿Por qué dos aplicaciones?</b> Un navegador no puede acceder a puertos serie/Bluetooth por '
            'seguridad, y la red neuronal necesita ejecutarse localmente en tiempo real. Por eso la captura EEG vive '
            'en una aplicación nativa, y la gestión y visualización en la web.'))
st.append(P('Módulos internos de la aplicación web', 'h2'))
st.append(table(['Módulo', 'Responsabilidad'], [
    ['pages', 'Núcleo: pacientes, profesionales, consultas, sesiones, calendario, perfil, IA, estadísticas EEG y autenticación.'],
    ['finance', 'Solicitudes de cobro y pagos; creación automática del cobro al registrar una consulta.'],
    ['Panel de administración', 'Django Admin con tema Jazzmin + Material.'],
], [FW * 0.25, FW * 0.75], first_bold=True))
st.append(PageBreak())

# ---------------- 3 ----------------
st.append(P('3. Usuarios y roles', 'h1'))
st.append(P('Cada profesional se vincula 1:1 con una cuenta de usuario. El rol determina qué secciones puede ver y '
            'qué datos se muestran: un profesional solo trabaja con <b>sus propios pacientes y citas</b>.'))
Y, N, L = 'Sí', 'No', 'Solo propios'
st.append(table(['Funcionalidad', 'Administrador', 'Secretaría', 'Psicólogo / Psiquiatra'], [
    ['Panel principal', 'Global', 'Global', L],
    ['Pacientes (alta, edición)', Y, Y, L],
    ['Agenda de citas', Y, Y, L],
    ['Calendario de consultorios', Y, Y, Y],
    ['Profesionales y especialidades', Y, N, N],
    ['Configuración de consultorios', Y, 'Solo por URL', N],
    ['Sesión clínica (notas y adjuntos)', Y, N, L],
    ['Historial clínico del paciente', Y, N, L],
    ['Finanzas (cobros y pagos)', Y, Y, N],
    ['Reportes con IA', Y, N, L],
    ['Estadísticas EEG', Y, Y, Y],
    ['Perfil y disponibilidad', Y, Y, Y],
], [FW * 0.37, FW * 0.19, FW * 0.19, FW * 0.25], first_bold=True))
st.append(Spacer(1, 6))
st.append(callout('La secretaría tiene acceso administrativo (agenda, cobros), pero está <b>excluida del contenido '
                  'clínico</b>: no ve notas, adjuntos, historial ni el asistente de IA.'))
st.append(PageBreak())

# ---------------- 4 ----------------
st.append(P('4. Módulos funcionales de la aplicación web', 'h1'))
st.append(module('4.1 Autenticación y cuenta', '/accounts/login/ · /accounts/password-reset/ · /accounts/username-recovery/',
    'Acceso seguro al sistema con las herramientas estándar de Django.', [
    'Inicio y cierre de sesión (el cierre usa POST, protegido contra CSRF).',
    'Recuperación de contraseña por correo electrónico (enlace con token).',
    'Recuperación del nombre de usuario a partir del correo.',
    'Cambio de contraseña desde el perfil (mínimo 8 caracteres, la sesión se mantiene activa).']))
st.append(module('4.2 Panel principal (dashboard)', '/',
    'Vista de inicio con indicadores adaptados al rol del usuario.', [
    'Citas de hoy y cuántas siguen pendientes.',
    'Total de pacientes y comparación de citas de esta semana contra la anterior.',
    'Próximas 5 citas pendientes y 5 pacientes registrados más recientemente.',
    'Cobros pendientes (solo administración).',
    'Gráfico de barras con las citas de los últimos 7 días.']))
st.append(module('4.3 Gestión de pacientes', '/patients/ · /mis-pacientes/',
    'Registro completo de pacientes con asignación a un profesional responsable.', [
    'Alta, edición y eliminación de pacientes (nombre, contacto, fecha de nacimiento, dirección).',
    'Asignación del paciente a un profesional.',
    'Color personalizado por paciente para identificarlo en el calendario.',
    '«Mis pacientes»: listado del profesional con número de consultas y total pagado por paciente.']))
st.append(module('4.4 Profesionales, especialidades y consultorios', '/professionals/ · /parameters/ · /config/consultorios/',
    'Catálogos administrativos de la clínica.', [
    'Alta y gestión de profesionales con rol: psicólogo, psiquiatra o secretaría.',
    'Ficha completa del profesional: documento de identidad, matrícula, formación, experiencia, idiomas.',
    'Catálogo de especialidades (relación muchos a muchos con los profesionales).',
    'Registro de consultorios con dirección y estado activo/inactivo.']))
st.append(module('4.5 Agenda de citas', '/consult/',
    'Programación y seguimiento de las consultas.', [
    'Creación de citas con paciente, profesional, consultorio, fecha, hora y duración.',
    'Validaciones: no se permiten fechas pasadas ni dos citas en el mismo consultorio, fecha y hora.',
    'Sugerencia de horarios libres según la disponibilidad del profesional.',
    'Filtros por paciente, consultorio, fecha y estado; tabla dinámica (AJAX).',
    'Edición, cancelación, eliminación y reprogramación de citas.',
    'Las citas pendientes cuya hora ya pasó se marcan automáticamente como «No atendida».']))
st.append(module('4.6 Calendario y disponibilidad', '/config/consultorios/calendario/ · /api/available-slots/',
    'Visualización de la ocupación de los consultorios y cálculo de horarios disponibles.', [
    'Vistas por día, semana y mes, de 07:00 a 21:00 en bloques de 30 minutos.',
    'Una columna por consultorio en la vista diaria; las citas ocupan tantas filas como su duración.',
    'Reprogramación arrastrando la cita en el calendario.',
    'Horario semanal del profesional (por día: abierto/cerrado, hora de inicio y fin).',
    'Excepciones por fecha: día cerrado o rango de horas bloqueado.',
    'Cálculo automático de horarios libres que descuenta citas existentes y excepciones.']))
st.append(module('4.7 Sesión clínica', '/start-session/&lt;id&gt;/ · /end-session/&lt;id&gt;/',
    'Espacio de trabajo del profesional durante la atención del paciente.', [
    'Al abrir la sesión la cita pasa a «Atendida»; al finalizarla, a «Terminada».',
    'Notas clínicas con título y contenido: crear, editar y eliminar.',
    'Documentos adjuntos clasificados en Notas, Exámenes, Resultados y Documentos.',
    'Renombrar y eliminar adjuntos; solo el autor (o el administrador) puede modificarlos.',
    'Permite el registro retrospectivo en consultas ya terminadas; las canceladas están bloqueadas.']))
st.append(module('4.8 Historial clínico', '/mis-pacientes/&lt;id&gt;/ · /patients/&lt;id&gt;/history-manager/',
    'Línea de tiempo con toda la información clínica del paciente.', [
    'Todas las consultas del paciente con su estado y el monto pagado.',
    'Notas y adjuntos agrupados por consulta.',
    'Gestor de historial con las notas y documentos de las sesiones atendidas.']))
st.append(module('4.9 Finanzas', '/finance/ · /finance/requests/ · /finance/payments/',
    'Control de cobros y pagos vinculados a cada consulta.', [
    'Cada consulta genera automáticamente una solicitud de cobro (sugerencia: 250 BOB por cada 30 minutos).',
    'Registro de pagos parciales o totales en efectivo, tarjeta o QR, con referencia y notas.',
    'Estado calculado automáticamente: Pendiente, Parcial o Pagado, con saldo restante.',
    'Panel financiero: número de cobros por estado y total recaudado en los últimos 30 días.',
    'Listado de pagos con filtro por rango de fechas y total acumulado.']))
st.append(module('4.10 Reportes clínicos con inteligencia artificial', '/report/sessions/',
    'Asistente que analiza el expediente de un paciente mediante <i>Retrieval-Augmented Generation</i> (RAG) sobre OpenAI.', [
    'El profesional elige un paciente y obtiene un <b>resumen clínico estructurado</b>.',
    'Las notas y adjuntos se indexan en un <i>vector store</i> propio del paciente.',
    '<b>Chat</b> en lenguaje natural sobre el historial; las respuestas se basan en los documentos reales.',
    'Historial de conversación guardado en OpenAI y también en la base de datos local.',
    'Optimización: si el expediente no cambió, se reutiliza el resumen anterior sin volver a indexar.',
    'Exportación del resumen a <b>PDF</b>.',
    'Seguridad: cada profesional solo accede a sus hilos; la secretaría está excluida.']))
st.append(module('4.11 Estadísticas EEG', '/report/eeg/',
    'Visualización de las sesiones de monitoreo grabadas con la aplicación de escritorio.', [
    'Filtro por paciente; tarjetas con total de sesiones y pacientes con datos EEG.',
    'Distribución de emociones dominantes (Positivo, Neutral, Negativo) en un gráfico de dona.',
    'Potencia promedio de las bandas delta, theta, alfa, beta y gamma por sesión.',
    'Evolución de los índices de Atención y Meditación por sesión.',
    'Tabla de sesiones: fecha, paciente, operador, duración, emoción dominante y número de lecturas.',
    'Descarga del instalador de la aplicación de escritorio desde la propia web.']))
st.append(module('4.12 Perfil del profesional', '/profile/',
    'Gestión de los datos propios del usuario, organizada en pestañas.', [
    'Información personal y foto de perfil, biografía, documento, matrícula y formación.',
    'Especialidades, horario semanal de atención y excepciones por fecha.',
    'Contactos públicos (sitio web, teléfono, correo, redes sociales) y galería de imágenes.',
    'Seguridad: cambio de contraseña.']))
st.append(module('4.13 Administración', '/admin/',
    'Panel de administración de Django con tema visual Jazzmin y Material para la gestión directa de los datos.', []))
st.append(PageBreak())

# ---------------- 5 ----------------
st.append(P('5. Aplicación de escritorio EEG', 'h1'))
st.append(P('Programa nativo de Windows (Python + pywebview) que captura la señal cerebral del dispositivo '
            '<b>Neurosky MindWave Mobile 2</b> y estima la emoción del paciente en tiempo real.'))
st += bullets([
    'Conexión por Bluetooth (puerto serie, 57600 baudios) y decodificación del protocolo ThinkGear.',
    'Panel en tiempo real: señal EEG cruda, potencias de banda, índices de atención y meditación, emoción actual y estado de conexión.',
    'Extracción de un vector de 2548 características a partir de la señal.',
    'Clasificación con una <b>red neuronal convolucional (Conv1D)</b> en tres emociones: Positivo, Neutral y Negativo.',
    'Mientras el modelo se carga (unos 30 s) se usa una heurística basada en las bandas de frecuencia.',
    'Grabación de sesiones por paciente y operador; cada lectura (~5 por segundo) se guarda en la base compartida.',
    'Al cerrar la sesión se calcula la emoción dominante y se genera un respaldo local en JSON.',
    'Historial de sesiones y pantalla de configuración (puerto COM, operador, base de datos).'])
st.append(P('Modelo de emociones', 'h2'))
st.append(table(['Aspecto', 'Detalle'], [
    ['Dataset', 'EEG Brainwave Dataset — Feeling Emotions (2132 muestras, 3 clases balanceadas)'],
    ['Arquitectura', '3 bloques Conv1D (64 filtros) + MaxPooling + SpatialDropout, Dense(64), salida Softmax(3)'],
    ['Entrenamiento', 'Adam, división 80/20 estratificada, EarlyStopping y ReduceLROnPlateau'],
    ['Resultado', '97,66 % de precisión en prueba (pérdida 0,093)'],
    ['Nota', 'El dataset proviene de un equipo de 4 canales; con la diadema de 1 canal la predicción se marca como «estimada».'],
], [FW * 0.22, FW * 0.78], first_bold=True))
st.append(Spacer(1, 4))

# ---------------- 6 ----------------
st.append(P('6. Ciclo de vida de una consulta', 'h1'))
st.append(table(['Paso', 'Qué ocurre', 'Estado'], [
    ['1. Agendar', 'Se crea la cita validando disponibilidad; se genera la solicitud de cobro automáticamente.', 'Pendiente'],
    ['2. Atender', 'El profesional abre la sesión clínica, registra notas y adjunta documentos.', 'Atendida'],
    ['3. Monitorear (opcional)', 'Se graba una sesión EEG con la aplicación de escritorio.', '—'],
    ['4. Finalizar', 'El profesional cierra la sesión.', 'Terminada'],
    ['5. Cobrar', 'Secretaría registra uno o varios pagos hasta cubrir el monto.', 'Cobro: Parcial → Pagado'],
    ['6. Analizar', 'El profesional consulta el resumen de IA, conversa con el asistente y exporta el PDF.', '—'],
    ['Alternativas', 'Si la hora pasa sin atención: No atendida. Si se anula: Cancelada.', 'No atendida / Cancelada'],
], [FW * 0.2, FW * 0.55, FW * 0.25], first_bold=True))

# ---------------- 7 ----------------
st.append(P('7. Tecnologías utilizadas', 'h1'))
st.append(table(['Capa', 'Tecnologías'], [
    ['Backend web', 'Python, Django 4.2'],
    ['Frontend web', 'Bootstrap 5 (Material Dashboard), ApexCharts, FullCalendar, JavaScript'],
    ['Base de datos', 'PostgreSQL (SQLite para desarrollo local)'],
    ['Inteligencia artificial', 'OpenAI: Responses API, Conversations, Files API, Vector Stores (modelo gpt-5-mini)'],
    ['Reportes', 'xhtml2pdf y Markdown para la exportación a PDF'],
    ['Escritorio EEG', 'pywebview, pyserial, NumPy, SciPy, TensorFlow/Keras, scikit-learn, psycopg2, PyInstaller'],
    ['Infraestructura', 'Gunicorn, WhiteNoise, Docker + Nginx, Render.com'],
    ['Pruebas', 'Playwright: cada página, con los 3 roles, en teléfono, tablet y escritorio'],
], [FW * 0.25, FW * 0.75], first_bold=True))

# ---------------- 8 ----------------
st.append(P('8. Despliegue y operación', 'h1'))
st += bullets([
    '<b>Render.com</b>: script de construcción (instalación, archivos estáticos y migraciones) y servidor Gunicorn.',
    '<b>Docker Compose</b>: Django detrás de un proxy inverso Nginx (puerto 5085).',
    'Configuración por variables de entorno: clave secreta, base de datos, API de OpenAI y correo SMTP.',
    'Comandos de mantenimiento: carga de horarios de disponibilidad y limpieza de consultas.',
    'Documentación técnica completa en español publicada con MkDocs.',
    'La aplicación de escritorio se distribuye como ejecutable (PyInstaller), descargable desde la web.'])

doc.build(st)
print('ok', OUT)
