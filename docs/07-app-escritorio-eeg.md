# 07 · Aplicación de Escritorio EEG

La aplicación de escritorio (`EEGDesktopApp`) captura la señal EEG de la diadema
**Neurosky Mindwave Mobile 2**, la procesa en tiempo real, clasifica la emoción del
paciente con una red neuronal y guarda la sesión en la base de datos compartida.

## ¿Por qué una app de escritorio y no web?

- El navegador **no puede** abrir puertos serie/Bluetooth por seguridad.
- La inferencia con TensorFlow se ejecuta **localmente** en tiempo real.

## Arquitectura: pywebview en capas

`pywebview` muestra una interfaz **HTML/CSS/JS** dentro de una ventana nativa, pero
la lógica corre en **Python**. El puente entre ambos mundos es el objeto `Api`.

El backend está organizado en **capas** (ver
[15 · Patrones de Diseño](15-patrones-diseno.md)): cada capa tiene una única
responsabilidad y solo depende de la de abajo.

```
┌──────────────────────────────────────────────────────────┐
│  Ventana pywebview                                         │
│  ┌────────────────────────┐   window.pywebview.api.*      │
│  │ Frontend (HTML/JS)      │ ───────────────────────────► │
│  │ dashboard, sesiones,    │                              │
│  │ configuración           │ ◄─────────────────────────── │
│  └────────────────────────┘      (respuestas JSON)        │
│                                                            │
│  Backend (Python) — organizado en capas:                  │
│  ┌────────────────────────────────────────────────────┐  │
│  │ presentation   → clase Api (puente con el frontend) │  │
│  │ application    → SessionManager (grabar sesión)     │  │
│  │ domain         → predictor (CNN/heurística),        │  │
│  │                  feature_extractor                  │  │
│  │ infrastructure → EEGConnector, db_client            │  │
│  │ common         → Observable (publicación/suscrip.)  │  │
│  └────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────┘
```

El punto de entrada es `main.py`, que crea la ventana e inyecta la instancia de
`Api` como `js_api`.

## Componentes del backend

| Capa / Archivo | Responsabilidad |
|---|---|
| `presentation/api.py` | Clase `Api`: expone métodos al frontend (`get_realtime_data`, `connect_device`, `start_session`, `stop_session`, `get_model_info`, `get_diagnostics`, …) y conecta las capas de abajo. |
| `application/session_manager.py` | Controla el ciclo de vida de una grabación y persiste lecturas con un único hilo trabajador. Ver [doc 11](11-integracion-datos.md). |
| `domain/predictor.py` | Estrategias de emoción: `CNNPredictor` (`.h5` + scaler) y `HeuristicPredictor`, con la interfaz común `Predictor`. Ver [doc 10](10-modelo-cnn-emociones.md). |
| `domain/feature_extractor.py` | Convierte el EEG crudo + potencias de banda en un vector de 2548 características. Ver [doc 09](09-procesamiento-senal.md). |
| `infrastructure/eeg_connector.py` | Abre el puerto COM y decodifica el protocolo ThinkGear en un hilo; **notifica** cada cuadro a sus suscriptores. Ver [doc 08](08-neurosky-thinkgear.md). |
| `infrastructure/db_client.py` | Conexión `psycopg2` directa a `ceredb`. |
| `common/observer.py` | Utilidad `Observable` (patrón Observer) usada por el conector. |

## El bucle en tiempo real

Hay dos flujos que conviene distinguir: el *dibujo* de la interfaz (por
*polling*) y el *guardado* de lecturas (por notificación).

**Dibujo (pull).** El frontend hace *polling* cada ~200 ms llamando a
`get_realtime_data()`. En cada llamada, el backend:

1. Toma el último paquete parseado del dispositivo (`get_latest()`) y el buffer de
   señal cruda (`raw_buffer`).
2. Calcula las potencias de banda para mostrar (delta, theta, alpha, beta, gamma).
3. Si hay suficiente señal cruda (≥ 64 muestras), pide una predicción a la
   estrategia activa. La elección CNN/heurística está detrás de la interfaz común
   `Predictor`, así que aquí no hay condicional:

   ```python
   self._last_emotion = self._predictor.predict(raw_buf, pkt)
   ```
4. Devuelve al frontend todo lo necesario para pintar: forma de onda, potencias,
   emoción, atención/meditación, estado de la sesión y **diagnóstico de conexión**.

**Guardado (push / Observer).** El guardado ya no depende del *polling*.
`EEGConnector` **notifica** cada cuadro completo a sus suscriptores; `Api` está
suscrito y, si hay una sesión activa, arma la lectura y se la pasa a
`SessionManager`, que la encola. Un **único hilo trabajador** consume esa cola y
escribe en la base de datos. Así el dato se guarda en cuanto existe y desaparecen
los "hilos por lectura" que antes se creaban en cada tic. Ver
[15 · Patrones de Diseño](15-patrones-diseno.md).

## Carga del modelo en segundo plano

TensorFlow tarda ~30 s en importarse. Para que la ventana abra al instante, la app
arranca con `HeuristicPredictor` y una fábrica (`create_predictor`) carga la CNN en
un **hilo daemon**; al terminar, cambia la estrategia activa a `CNNPredictor`.
Mientras tanto, la heurística cubre las predicciones.

## Interfaz (frontend)

| Página | Contenido |
|---|---|
| `dashboard.html` | Señal EEG cruda, estado emocional (con precisión del modelo y etiqueta "estimado"), potencias de banda, atención/meditación, estado de datos del dispositivo. |
| `sessions.html` | Historial de sesiones grabadas. |
| `settings.html` | Selección de puerto COM, datos del operador y conexión a la base de datos. |

Continúa en → [08 · Neurosky y el Protocolo ThinkGear](08-neurosky-thinkgear.md).
