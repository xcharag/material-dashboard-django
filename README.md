# Sistema de Gestión Clínica — Tesis Web App

Aplicación web para la gestión de consultas clínicas, pacientes, profesionales, cobros con tarifa configurable y reportes con asistente IA. Construida con Django 4.2, Bootstrap 5 (Material Dashboard) y la API de OpenAI.

📖 Documentación técnica completa: **https://xcharag.github.io/material-dashboard-django/**

---

## Tabla de contenidos

- [Requisitos](#requisitos)
- [Configuración inicial](#configuración-inicial)
- [Levantar el servidor](#levantar-el-servidor)
- [Variables de entorno](#variables-de-entorno)
- [Base de datos](#base-de-datos)
- [Comandos útiles](#comandos-útiles)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Módulos y rutas](#módulos-y-rutas)
- [Citas y tarifas](#citas-y-tarifas)
- [Funcionalidad IA](#funcionalidad-ia)
- [Pruebas responsive](#pruebas-responsive)
- [Notas de despliegue](#notas-de-despliegue)

---

## Requisitos

- Python 3.12+
- pip
- PostgreSQL (producción) o SQLite (desarrollo local)
- Clave API de OpenAI (para el módulo de reportes IA)

---

## Configuración inicial

```bash
# 1. Clonar el repositorio
git clone <url-del-repo>
cd material-dashboard-django

# 2. Crear y activar entorno virtual
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Copiar el archivo de entorno y completar los valores
copy env.sample .env
# Editar .env con tus credenciales (ver sección Variables de entorno)

# 5. Aplicar migraciones
python manage.py migrate

# 6. Crear superusuario (admin)
python manage.py createsuperuser
```

---

## Levantar el servidor

```bash
# Desarrollo (recarga automática)
python manage.py runserver

# Puerto personalizado
python manage.py runserver 0.0.0.0:8080
```

Abre el navegador en **http://127.0.0.1:8000/**

---

## Variables de entorno

Copia `env.sample` a `.env` y rellena los campos:

```env
# Modo de depuración (True en desarrollo, False en producción)
DEBUG=True

# Clave secreta Django (genera una con: python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
SECRET_KEY=tu_clave_secreta_aqui

# Base de datos PostgreSQL (si no se define, usa SQLite por defecto)
DB_ENGINE=postgresql
DB_HOST=localhost
DB_NAME=nombre_base_datos
DB_USERNAME=usuario
DB_PASS=contraseña
DB_PORT=5432

# OpenAI (necesario para el módulo de reportes IA)
OPENAI_API_KEY=sk-proj-...

# Correo electrónico (para recuperación de contraseña)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=tu-email@gmail.com
EMAIL_HOST_PASSWORD=tu-contraseña-de-aplicacion
DEFAULT_FROM_EMAIL=noreply@tudominio.com
```

> Si `DB_ENGINE` no está definido, Django usa **SQLite** (`db.sqlite3`) automáticamente — útil para desarrollo local sin instalar PostgreSQL.

---

## Base de datos

```bash
# Aplicar todas las migraciones pendientes
python manage.py migrate

# Crear nuevas migraciones tras cambios en modelos
python manage.py makemigrations

# Ver el estado de las migraciones
python manage.py showmigrations

# Revertir a una migración específica
python manage.py migrate pages 0015
```

### Reset completo (desarrollo)

```bash
# Elimina la base SQLite y vuelve a migrar desde cero
del db.sqlite3
python manage.py migrate
python manage.py createsuperuser
```

---

## Comandos útiles

### Gestión de usuarios

```bash
# Crear superusuario
python manage.py createsuperuser

# Cambiar contraseña de un usuario existente
python manage.py changepassword oscar

# Abrir shell interactivo de Django
python manage.py shell
```

### Shell — operaciones comunes

```python
# Acceder al shell
python manage.py shell

# Listar todos los usuarios
from django.contrib.auth.models import User
User.objects.all()

# Resetear conversaciones IA de todos los threads
from apps.pages.models import PatientAIThread, PatientAIMessage
PatientAIMessage.objects.all().delete()
PatientAIThread.objects.all().update(openai_conversation_id='', context='', context_consult_count=0, context_note_count=0, context_attachment_count=0)

# Listar pacientes
from apps.pages.models import Patient
Patient.objects.all().values('id', 'first_name', 'last_name')
```

### Archivos estáticos

```bash
# Recolectar estáticos para producción
python manage.py collectstatic --no-input
```

### Verificación del proyecto

```bash
# Comprobar que no hay errores de configuración
python manage.py check

# Verificar migraciones sin aplicar
python manage.py migrate --check

# Pruebas unitarias (tarifas, disponibilidad, agendamiento) — siempre sobre SQLite en memoria
python manage.py test apps.finance.tests apps.pages.tests
```

### Datos de demostración

```bash
# Llena una base SQLite vacía con pacientes, citas, pagos y sesiones EEG de ejemplo.
# Se niega a ejecutarse sobre PostgreSQL.
SQLITE_PATH=/tmp/demo.sqlite3 python manage.py migrate
SQLITE_PATH=/tmp/demo.sqlite3 python manage.py seed_demo
```

Usuarios creados (contraseña `demo-pass-123`): `demo_admin`, `demo_secretary`, `demo_psychologist`.
Son solo para pruebas locales; **nunca** los uses en producción.

---

## Estructura del proyecto

```
├── apps/
│   ├── pages/          # Módulo principal — pacientes, profesionales, citas, sesiones, IA
│   │   └── utils/availability.py   # Horarios libres (grilla de 15 min)
│   └── finance/        # Cobros y pagos
│       └── pricing.py              # Cálculo del costo por duración
├── config/
│   ├── settings.py     # Configuración Django
│   ├── urls.py         # URLs raíz
│   └── wsgi.py
├── static/
│   ├── css/
│   │   ├── app.css             # Capa de estilos global (tokens, layout, responsive)
│   │   └── custom-combo.css    # Widget combobox personalizado
│   └── js/
│       ├── app.js              # Menú lateral móvil, etiquetas flotantes, tablas con scroll
│       ├── appointment-time.js # Hora de inicio/fin de la cita con costo en vivo
│       └── custom-combo.js     # Lógica del combobox
├── templates/
│   ├── layouts/        # base.html, base_auth_layout.html, auth_card.html
│   ├── pages/          # Vistas del sistema clínico
│   └── includes/       # head, scripts, sidebar, navegación, toasts
├── tests/responsive/   # Pruebas responsive con Playwright
├── docs/               # Documentación técnica (MkDocs → GitHub Pages)
├── media/              # Archivos subidos (adjuntos de consultas, fotos de perfil)
├── manage.py
├── requirements.txt
└── .env                # Variables de entorno (no commitear)
```

---

## Módulos y rutas

| URL | Descripción |
|-----|-------------|
| `/` | Dashboard principal |
| `/accounts/login/` | Inicio de sesión |
| `/accounts/logout/` | Cierre de sesión (solo POST) |
| `/accounts/password-reset/` | Recuperación de contraseña por correo |
| `/patients/` | Gestión de pacientes |
| `/patients/<id>/history-manager/` | Notas y adjuntos de las sesiones atendidas |
| `/professionals/` | Gestión de profesionales (incluye tarifa propia por 30 min) |
| `/parameters/` | Tarifa de consulta de la clínica y catálogo de especialidades |
| `/consult/` | Gestión de citas (crear, editar, cancelar, filtrar) |
| `/start-session/<id>/` | Workspace de sesión clínica (notas + adjuntos) |
| `/mis-pacientes/` | Vista de pacientes asignados al profesional |
| `/mis-pacientes/<id>/` | Historial clínico de un paciente |
| `/config/consultorios/` | Configuración de consultorios |
| `/config/consultorios/calendario/` | Calendario de citas por consultorio |
| `/report/sessions/` | Reporte IA — resumen clínico y chat |
| `/report/sessions/pdf/` | Descarga del reporte en PDF |
| `/report/eeg/` | Estadísticas EEG y descarga de la app de escritorio |
| `/finance/` | Resumen financiero, cobros (`/finance/requests/`) y pagos (`/finance/payments/`) |
| `/profile/` | Perfil del usuario (información, horario, contactos, galería, seguridad) |
| `/admin/` | Panel de administración Django |

No hay registro público: las cuentas las crea el administrador desde **Profesionales**.

---

## Citas y tarifas

- **Duración libre:** al agendar o editar una cita se elige **hora de inicio** y **hora de fin** en pasos de 15 minutos (de 15 min a 8 horas). Solo se ofrecen horarios libres del profesional; en el calendario, arrastrar sobre un rango completa ambas horas.
- **Costo automático:** `costo = tarifa por 30 min × minutos ÷ 30`. Ejemplo con Bs 250: 45 min = Bs 375, 1 h 15 min = Bs 625. El formulario muestra la duración y el costo en vivo.
- **Tarifa de la clínica:** se configura en **Parámetros → Tarifa de consulta** (por defecto Bs 250 por 30 min).
- **Tarifa por profesional (opcional):** en **Profesionales → Editar → Tarifa por 30 min**; vacía = usa la de la clínica.
- **Recálculo:** si cambia la duración o el profesional de una cita, su cobro se recalcula mientras no tenga pagos; con pagos registrados, el monto queda fijo. Cambiar la tarifa no modifica citas existentes.
- **Validación:** el servidor rechaza citas que se superpongan con otra cita activa del mismo profesional o consultorio. Las citas canceladas liberan su horario.

---

## Funcionalidad IA

El módulo de **Reporte de Sesiones** usa la **Responses API de OpenAI** con **Conversations** para mantener el contexto del paciente de forma persistente entre mensajes.

### Flujo

1. Seleccionar paciente → clic en **"Generar Resumen"**
2. El sistema construye el contexto clínico (consultas, notas, adjuntos) y crea una **Conversation en OpenAI** (`conv_...`)
3. El ID de la conversación se guarda en `PatientAIThread.openai_conversation_id`
4. Cada pregunta en el chat pasa solo el mensaje nuevo — OpenAI gestiona el historial completo en el servidor
5. Los mensajes también se persisten localmente en `PatientAIMessage` para el PDF y la visualización

### Reset de conversaciones IA

Si necesitas empezar desde cero (p.ej. tras cambio de modelo):

```python
python manage.py shell
from apps.pages.models import PatientAIThread, PatientAIMessage
PatientAIMessage.objects.all().delete()
PatientAIThread.objects.all().update(openai_conversation_id='', context='', context_consult_count=0, context_note_count=0, context_attachment_count=0)
```

### Reprocesar adjuntos

Si los archivos del paciente no están subidos a OpenAI, usa el botón **"Reprocesar Adjuntos"** en la página de reporte, o mediante API:

```
POST /report/sessions/reupload/
patient=<id>
```

---

## Pruebas responsive

Suite de Playwright que levanta Django contra una base SQLite temporal (nunca toca la base
real), la llena con datos de demostración (`manage.py seed_demo`) y recorre cada página con
los tres roles en tres tamaños de pantalla: teléfono (375 px), tablet (768 px) y escritorio
(1440 px). Falla si una página devuelve error, si genera desbordamiento horizontal, si hay
errores de JavaScript o si el menú lateral se superpone al contenido.

```bash
npm install
npx playwright install chromium
npm run test:responsive          # ejecuta la suite
npm run test:responsive:report   # abre el reporte HTML con capturas de cada página
```

---

## Notas de despliegue

### Docker

```bash
docker-compose up --build
```

### Variables adicionales para producción

```env
DEBUG=False
SECRET_KEY=clave-larga-y-aleatoria
RENDER_EXTERNAL_HOSTNAME=tu-app.onrender.com
```

### Render

El archivo `render.yaml` contiene la configuración lista para desplegar en [Render](https://render.com). Conecta el repositorio y configura las variables de entorno en el dashboard de Render.

### Actualizar una instalación existente

Respalda la base de datos y aplica las migraciones (en Render, `build.sh` las ejecuta en cada despliegue):

```bash
python manage.py migrate
```

Las migraciones `pages.0022_delete_product` (elimina la tabla de demostración `Product`) y `pages.0023_clinic_pricing` (tarifa de la clínica y tarifa por profesional) son de diciembre de 2026.

### Colectar estáticos antes de desplegar

```bash
python manage.py collectstatic --no-input
```

---

## Stack tecnológico

| Componente | Tecnología |
|------------|------------|
| Framework | Django 4.2.9 |
| Python | 3.12+ |
| UI | Bootstrap 5 + Material Dashboard |
| Base de datos | PostgreSQL (prod) / SQLite (dev) |
| IA | OpenAI Responses API + Conversations |
| PDF | xhtml2pdf |
| Íconos | Material Symbols Rounded |
| Servidor | Gunicorn + WhiteNoise |
| Pruebas | Django TestCase + Playwright |
