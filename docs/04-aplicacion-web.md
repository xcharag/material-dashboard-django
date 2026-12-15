# 04 · Aplicación Web (Django)

## Estructura de apps de Django

Un proyecto Django se divide en **apps** (módulos reutilizables). La configuración
global vive en `config/` (`settings.py`, `urls.py`, `wsgi.py`).

| App | Responsabilidad |
|---|---|
| `apps.pages` | Núcleo: pacientes, profesionales, consultas, notas, adjuntos, calendario, sesiones, tarifas, reportes de IA, autenticación y estadísticas EEG. |
| `apps.finance` | Solicitudes de cobro, pagos y cálculo del costo de cada cita (`pricing.py`). |
| `admin_material` | Paquete del tema Material Dashboard: aporta los archivos estáticos (CSS/JS), etiquetas de plantilla y el tema del panel de administración. **Sus rutas de demostración no se incluyen.** |

> Las apps de demostración heredadas de la plantilla base (`charts`, `dyn_dt`,
> `dyn_api`, el modelo `Product` y la herramienta `cli/`) se eliminaron en
> diciembre de 2026 junto con las páginas de ejemplo y el registro público de
> usuarios.

## Enrutamiento (URLs)

El enrutador raíz `config/urls.py` incluye las URLs de cada app:

```python
urlpatterns = [
    path('', include('apps.pages.urls')),
    path('finance/', include('apps.finance.urls')),
    path('admin/', admin.site.urls),
]
```

### Rutas principales (`apps/pages/urls.py`)

| Ruta | Vista | Función |
|---|---|---|
| `/` | `index` | Panel principal (dashboard). |
| `/accounts/login/` | `CustomLoginView` | Inicio de sesión. |
| `/accounts/logout/` | `LogoutView` | Cierre de sesión (**solo POST**, con token CSRF). |
| `/accounts/password-reset/` | vistas de Django | Recuperación de contraseña por correo. |
| `/patients/` | `patients` | Lista y alta de pacientes. |
| `/patients/<id>/edit/`, `/delete/` | `edit_patient`, `delete_patient` | Edición y borrado. |
| `/professionals/` | `professionals` | Gestión de profesionales. |
| `/parameters/` | `parameters` | Tarifa de consulta y catálogo de especialidades. |
| `/parameters/pricing/` | `update_pricing` | Guarda la tarifa por 30 minutos de la clínica (POST, solo administrador). |
| `/consult/` | `consult` | Agenda de consultas. |
| `/consult/list/` | `consult_table` | Tabla de consultas (AJAX). |
| `/start-session/<id>/`, `/end-session/<id>/` | `start_session`, `end_session` | Flujo de atención de una consulta. |
| `/mis-pacientes/` | `my_patients` | Pacientes propios del profesional. |
| `/mis-pacientes/<id>/` | `patient_history` | Historial de un paciente. |
| `/patients/<id>/history-manager/` | `patient_history_manager` | Gestor de historial clínico detallado. |
| `/config/consultorios/` | `config_consultorios` | Configuración de consultorios. |
| `/config/consultorios/calendario/` | `consultorios_calendar` | Calendario de disponibilidad. |
| `/profile/` | `profile` | Perfil del usuario (varias pestañas). |
| `/report/sessions/` | `report_sessions` | Generador de reportes IA + chat. |
| `/report/sessions/chat/` | `report_sessions_chat` | Endpoint AJAX del chat. |
| `/report/sessions/pdf/` | `report_sessions_pdf` | Exportación del reporte a PDF. |
| `/report/eeg/` | `eeg_stats` | Estadísticas EEG. |
| `/report/eeg/download-installer/` | `eeg_download_installer` | Descarga del instalador de escritorio. |

### APIs JSON internas

| Ruta | Uso |
|---|---|
| `/api/available-slots/` | Horarios libres para agendar. Parámetros: `date`, `duration`, `step` (minutos), `professional_id` (administración) y `exclude` (cita que se está editando). Devuelve `slots`, `free_ranges`, `rate` (tarifa por 30 min del profesional), `currency`, `step`, `min_duration` y `max_duration`. |
| `/api/calendar/events/` | Eventos del calendario (FullCalendar). |
| `/consult/update-time/<id>/` | Reprogramar por arrastre en el calendario. |
| `/consult/edit/<id>/`, `/cancel/<id>/`, `/delete/<id>/` | Operaciones sobre consultas. La edición recibe `time` y `end_time`. |
| `/patient/<id>/color/` | Cambiar color del paciente en el calendario. |

## Autenticación y roles

- La autenticación usa el sistema estándar de Django (`User`). Cada `Professional`
  se enlaza 1:1 con un `User`.
- El **rol** (`Professional.role`) distingue `psychologist`, `psychiatrist` y
  `secretary`. La secretaría tiene acceso administrativo pero está **excluida del
  módulo de IA** (verificación `_is_secretary()` en las vistas).
- Todas las vistas sensibles usan el decorador `@login_required`. Las vistas de IA
  validan además que el profesional autenticado sea el dueño del thread.
- No existe registro público: las cuentas las crea el administrador desde
  **Profesionales**. El cierre de sesión se hace por POST desde el menú lateral o el
  menú de usuario.

## Agendamiento de citas

Los formularios de **Nueva cita** y **Editar cita** (página Citas y panel lateral del
Calendario) piden **hora de inicio** y **hora de fin** en pasos de 15 minutos:

1. Al elegir fecha (y profesional, si es administración), `appointment-time.js`
   consulta `/api/available-slots/` y llena las horas de inicio disponibles.
2. La lista de **hora de fin** solo ofrece horas hasta el final del bloque libre que
   contiene la hora de inicio (máximo 8 horas).
3. Un recuadro muestra en vivo la **duración y el costo** (tarifa × minutos ÷ 30).
4. En el calendario, arrastrar sobre un rango de horas abre el formulario con inicio y
   fin ya completados.

El servidor recalcula la duración (`_appointment_minutes`), valida que sea múltiplo de
15 y esté entre 15 minutos y 8 horas, y rechaza la cita si se superpone con otra cita
activa del mismo profesional o del mismo consultorio (`_schedule_conflict`).

## Frontend

- **Material Dashboard 5** (Bootstrap 5) como base visual.
- Plantillas en `templates/` (layouts base + páginas). Los bloques
  `{% block extrastyle %}` y `{% block extra_js %}` permiten CSS/JS por página.
- **ApexCharts** para los gráficos (estadísticas EEG, finanzas).
- Capa de estilos global en `static/css/app.css` (tokens de diseño, menú lateral,
  barra superior y ajustes móviles) y `static/js/app.js` (menú lateral tipo cajón en
  pantallas < 1200 px, tablas con desplazamiento horizontal).
- `static/js/appointment-time.js`: selectores de hora de inicio/fin con costo en vivo.
- Otros JS/CSS propios: combos (`custom-combo.js`), barra de carga y *toasts*.
  La librería `apexcharts.min.js` vive en `static/assets/js/plugins/`.
- `templates/includes/head.html` y `scripts.html` reemplazan a los del paquete
  `admin_material`; las páginas de acceso usan `layouts/auth_card.html`.
- Idioma español; zona horaria `America/La_Paz`.

## Comandos habituales

```bash
python manage.py runserver          # servidor de desarrollo
python manage.py migrate            # aplicar migraciones
python manage.py makemigrations     # generar migraciones al cambiar modelos
python manage.py collectstatic      # recolectar estáticos (producción)
python manage.py createsuperuser    # crear administrador
python manage.py test apps.finance.tests apps.pages.tests   # pruebas unitarias
python manage.py seed_demo          # datos de demostración (solo SQLite)
```

Continúa en → [05 · Módulo de Finanzas](05-modulo-finanzas.md).
