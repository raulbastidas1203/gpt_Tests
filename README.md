# 🖐️ Aplicación de Detección de Manos - Conteo de Dedos y Reconocimiento de Gestos

Una aplicación avanzada en tiempo real que detecta y rastrea ambas manos (izquierda y derecha), cuenta los dedos levantados y reconoce gestos usando **MediaPipe Hands** para landmarks y **MediaPipe Gesture Recognizer** (Deep Learning) para gestos.

## ✨ Características

### 🔢 Conteo de Dedos
- Detecta automáticamente ambas manos (izquierda y derecha)
- Cuenta los dedos levantados en cada mano
- Calcula el total de dedos levantados
- Identifica individualmente cada dedo (pulgar, índice, medio, anular, meñique)

### 🤚 Gestos Reconocibles (MediaPipe Gesture Recognizer)

La aplicación detecta los siguientes gestos con **Deep Learning** (máxima precisión):

| Gesto | Emoji | Descripción |
|-------|-------|-------------|
| Thumbs Up | 👍 | Pulgar levantado hacia arriba |
| Thumbs Down | 👎 | Pulgar levantado hacia abajo |
| Victory | ✌️ | Dos dedos (índice y medio) separados |
| OK Sign | 👌 | Pulgar e índice formando un círculo |
| Pointing Up | ☝️ | Índice levantado (apuntando) |
| Closed Fist | ✊ | Todos los dedos cerrados |
| Open Palm | ✋ | Mano completamente abierta |
| ILoveYou | 🤟 | Signo de "te amo" |

### 📊 Información en Tiempo Real
- FPS (fotogramas por segundo)
- Número de manos detectadas
- Conteo de dedos por mano (izquierda/derecha)
- Gestos detectados en tiempo real con **confianza** (confidence score)
- Visualización de landmarks de manos
- Identificación de mano (izquierda/derecha)

## 📋 Estructura del Proyecto

```
hand_gesture_recognition/
├── main.py                      # Aplicación principal
├── finger_counter.py            # Módulo de conteo de dedos
├── gesture_detector.py          # Módulo de reconocimiento de gestos (MediaPipe)
├── gesture_recognizer.task      # Modelo entrenado (descargado automáticamente)
├── README.md                    # Este archivo
├── requirements.txt             # Dependencias del proyecto
└── comparacion_gestos.md        # Comparación de métodos
```

## 🚀 Instalación

### Requisitos Previos
- Python 3.8 o superior
- Cámara web
- pip (gestor de paquetes de Python)
- ~250MB de espacio (para el modelo de gestos)

### Pasos de Instalación

1. **Clonar o descargar el repositorio**
   ```bash
   cd hand_gesture_recognition
   ```

2. **Crear entorno virtual (opcional pero recomendado)**
   ```bash
   python -m venv venv
   source venv/bin/activate  # En Linux/Mac
   venv\Scripts\activate     # En Windows
   ```

3. **Instalar dependencias**
   ```bash
   pip install -r requirements.txt
   ```

   O instalar manualmente:
   ```bash
   pip install mediapipe>=0.10.0 opencv-python numpy
   ```

4. **Descargar el modelo de gestos**
   
   La aplicación lo descarga automáticamente al iniciar. Si quieres descargarlo manualmente:
   
   ```bash
   # Windows
   powershell -Command "Invoke-WebRequest -Uri 'https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task' -OutFile 'gesture_recognizer.task'"
   
   # Linux/Mac
   wget https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task
   ```

## 🎮 Uso

### Ejecutar la Aplicación

```bash
python main.py
```

### Controles
- **Q**: Salir de la aplicación

### Interfaz
- **Panel Superior Izquierdo**: Muestra el conteo de dedos por mano
- **Panel Superior Derecho**: Muestra los gestos detectados con confianza
- **Esquina Inferior Derecha**: FPS actual
- **Esquina Inferior Izquierda**: Número de manos detectadas
- **Líneas verdes**: Landmarks y conexiones de dedos

## 📦 Dependencias

| Paquete | Versión | Descripción |
|---------|---------|-------------|
| mediapipe | >=0.10.0 | Detección de manos + Reconocimiento de gestos (IA) |
| opencv-python | >=4.5.0 | Procesamiento de video y visualización |
| numpy | >=1.19.0 | Operaciones numéricas |

## 🔧 Arquitectura Técnica

### Módulo: `finger_counter.py`

**Clase: `FingerCounter`**
- Usa MediaPipe Hands para detectar manos
- Extrae 21 landmarks por mano
- Determina qué dedos están levantados mediante comparación de coordenadas Y
- Diferencia entre mano izquierda y derecha
- Retorna información detallada de cada dedo

**Métodos principales:**
- `count_fingers()`: Cuenta dedos en una mano específica
- `get_both_hands_info()`: Obtiene información de ambas manos

### Módulo: `gesture_detector.py`

**Clase: `GestureRecognizer`**
- Carga el modelo entrenado `gesture_recognizer.task`
- Usa **Deep Learning** (TensorFlow Lite) para reconocer gestos
- Procesa frames de video en tiempo real
- Retorna el gesto detectado con confianza (0-1)
- Identifica la mano (izquierda/derecha) para cada gesto

**Métodos principales:**
- `__init__()`: Carga el modelo de gestos
- `recognize_gestures_from_image()`: Detecta gestos en una imagen
- `format_gesture_result()`: Formatea resultados para visualización
- `release()`: Libera recursos del modelo

### Aplicación Principal: `main.py`

**Clase: `HandDetectionApp`**
- Captura video en tiempo real de la cámara
- Integra detección de dedos (MediaPipe Hands)
- Integra reconocimiento de gestos (MediaPipe Gesture Recognizer)
- Dibuja información y landmarks en los frames
- Calcula y muestra FPS
- Maneja la interfaz de usuario

**Flujo:**
```
Captura frame
    ↓
Detección de manos (Landmarks)
    ↓
Conteo de dedos
    ↓
Reconocimiento de gestos (IA)
    ↓
Formateo de resultados
    ↓
Dibujo en pantalla
    ↓
Mostrar frame
```

## 🎓 Cómo Funciona

### 1️⃣ Detección de Manos
- MediaPipe detecta **21 puntos clave** (landmarks) por mano
- Identifica si es mano izquierda o derecha
- Máxima resolución en 1280x720

### 2️⃣ Conteo de Dedos
- Compara posición Y de punta vs articulación PIP
- Si Y(punta) < Y(articulación) → dedo levantado
- Se repite para todos los dedos

### 3️⃣ Reconocimiento de Gestos (IA)
- El modelo `gesture_recognizer.task` está entrenado con **Deep Learning**
- Analiza la forma de la mano en tiempo real
- Retorna el gesto más probable con confianza
- 8 gestos predefinidos optimizados

## 🎯 Ventajas de MediaPipe Gesture Recognizer

✅ **Muy Preciso**: Entrenado con redes neuronales
✅ **Rápido**: Optimizado con TensorFlow Lite
✅ **Confianza**: Incluye scores (0-1) para cada gesto
✅ **Offline**: Funciona sin conexión a internet
✅ **Soporte Oficial**: Mantenido por Google/MediaPipe
✅ **Mejores Gestos**: Reconoce gestos complejos y variados

## 🐛 Solución de Problemas

| Problema | Solución |
|----------|----------|
| "Modelo no encontrado" | La app lo descarga automáticamente al iniciar |
| "No module named 'mediapipe'" | Ejecute: `pip install mediapipe>=0.10.0` |
| "No module named 'cv2'" | Ejecute: `pip install opencv-python` |
| Cámara no funciona | Verifique permisos de cámara y que no esté en uso |
| Bajo FPS | Reduzca la resolución o cierre otras aplicaciones |
| Gestos no detectados | Asegúrese de tener buena iluminación y manos completamente visibles |

## 🚀 Mejoras Futuras

- [ ] Soporte para gestos personalizados entrenados
- [ ] Grabación de video con detecciones
- [ ] Estadísticas en tiempo real
- [ ] Exportación de datos
- [ ] Interfaz gráfica mejorada
- [ ] Detección de poses complejas
- [ ] Modo de calibración

## 📊 Comparación: Manual vs MediaPipe Gesture

Ver `comparacion_gestos.md` para comparación detallada entre el método manual y MediaPipe Gesture Recognizer.

## 📄 Licencia

Este proyecto está disponible bajo licencia MIT.

## 👨‍💻 Autor

Desarrollado con ❤️ usando MediaPipe y OpenCV

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor, siéntase libre de abrir issues o pull requests.

## 📚 Referencias

- [MediaPipe Gesture Recognizer](https://ai.google.dev/edge/mediapipe/solutions/vision/gesture_recognizer)
- [MediaPipe Hands](https://google.github.io/mediapipe/solutions/hands.html)
- [OpenCV Documentation](https://docs.opencv.org/)
- [NumPy Documentation](https://numpy.org/doc/)

---

**¡Disfruta detectando gestos con IA y contando dedos en ambas manos! 🎉**


## ✨ Características

### 🔢 Conteo de Dedos
- Detecta automáticamente ambas manos (izquierda y derecha)
- Cuenta los dedos levantados en cada mano
- Calcula el total de dedos levantados
- Identifica individualmente cada dedo (pulgar, índice, medio, anular, meñique)

### 🤚 Gestos Reconocibles

La aplicación detecta los siguientes gestos:

| Gesto | Emoji | Descripción |
|-------|-------|-------------|
| Paz/Victoria | ✌️ | Dos dedos (índice y medio) separados |
| Llamada/OK | 🤙 | Pulgar, índice y meñique levantados |
| Pulgar Arriba | 👍 | Solo pulgar levantado hacia arriba |
| Pulgar Abajo | 👎 | Solo pulgar levantado hacia abajo |
| Puño | ✊ | Todos los dedos cerrados |
| Mano Abierta | ✋ | Todos los dedos levantados y separados |
| Roca/Metal | 🤘 | Índice y meñique levantados (gesto rock) |
| Apuntando | ☝️ | Solo índice levantado |
| Pistola | 🔫 | Índice y medio levantados juntos |
| Corazón | ❤️ | Pulgar, índice y medio levantados |

### 📊 Información en Tiempo Real
- FPS (fotogramas por segundo)
- Número de manos detectadas
- Conteo de dedos por mano (izquierda/derecha)
- Gestos detectados en tiempo real
- Visualización de landmarks de manos

## 📋 Estructura del Proyecto

```
hand_gesture_recognition/
├── main.py                 # Aplicación principal
├── finger_counter.py       # Módulo de conteo de dedos
├── gesture_detector.py     # Módulo de reconocimiento de gestos
├── README.md              # Este archivo
└── requirements.txt       # Dependencias del proyecto
```

## 🚀 Instalación

### Requisitos Previos
- Python 3.8 o superior
- Cámara web
- pip (gestor de paquetes de Python)

### Pasos de Instalación

1. **Clonar o descargar el repositorio**
   ```bash
   cd hand_gesture_recognition
   ```

2. **Crear entorno virtual (opcional pero recomendado)**
   ```bash
   python -m venv venv
   source venv/bin/activate  # En Linux/Mac
   venv\Scripts\activate     # En Windows
   ```

3. **Instalar dependencias**
   ```bash
   pip install -r requirements.txt
   ```

   O instalar manualmente:
   ```bash
   pip install mediapipe opencv-python numpy
   ```

## 🎮 Uso

### Ejecutar la Aplicación

```bash
python main.py
```

### Controles
- **Q**: Salir de la aplicación

### Interfaz
- **Panel Superior Izquierdo**: Muestra el conteo de dedos por mano
- **Panel Superior Derecho**: Muestra los gestos detectados
- **Esquina Inferior Derecha**: FPS actual
- **Esquina Inferior Izquierda**: Número de manos detectadas

## 📦 Dependencias

| Paquete | Versión | Descripción |
|---------|---------|-------------|
| mediapipe | >=0.8.0 | Detección de manos y landmarks |
| opencv-python | >=4.5.0 | Procesamiento de video y visualización |
| numpy | >=1.19.0 | Operaciones numéricas |

## 🔧 Detalles Técnicos

### Módulo: `finger_counter.py`

**Clase: `FingerCounter`**
- Detecta y rastrea manos usando MediaPipe Hands
- Cuenta dedos levantados basándose en posiciones de landmarks
- Diferencia entre mano izquierda y derecha
- Devuelve información detallada de cada dedo

**Métodos principales:**
- `count_fingers()`: Cuenta dedos en una mano específica
- `get_both_hands_info()`: Obtiene información de ambas manos
- `release()`: Libera recursos

### Módulo: `gesture_detector.py`

**Clase: `GestureRecognizer`**
- Reconoce gestos mediante análisis de posiciones de landmarks
- Calcula distancias entre puntos de referencia
- Calcula ángulos entre puntos
- Analiza la posición de dedos levantados/cerrados

**Métodos principales:**
- `distance()`: Calcula distancia euclidiana entre puntos
- `angle_between_points()`: Calcula ángulo entre tres puntos
- `recognize_gesture()`: Reconoce gesto de una mano
- `recognize_gesture_both_hands()`: Reconoce gestos de ambas manos

### Aplicación Principal: `main.py`

**Clase: `HandDetectionApp`**
- Gestiona la captura de video en tiempo real
- Integra detección de dedos y gestos
- Dibuja información y landmarks en los frames
- Maneja la interfaz de usuario

## 🎯 Algoritmos de Detección

### Detección de Dedos Levantados
- Compara la posición Y de la punta del dedo con la articulación PIP
- Si Y(punta) < Y(PIP), el dedo está levantado
- Para el pulgar, se compara la posición X (varía según mano izquierda/derecha)

### Reconocimiento de Gestos
1. Calcula distancias entre puntos clave (tips de dedos)
2. Verifica cuáles dedos están levantados
3. Analiza separación entre dedos
4. Compara con patrones conocidos de gestos
5. Retorna el nombre del gesto detectado

## 📸 MediaPipe Hands Landmarks

MediaPipe proporciona 21 landmarks por mano:

```
0: Muñeca
1-4: Pulgar (base, primera articulación, segunda articulación, punta)
5-8: Índice
9-12: Medio
13-16: Anular
17-20: Meñique
```

## 🐛 Solución de Problemas

| Problema | Solución |
|----------|----------|
| "No module named 'mediapipe'" | Ejecute: `pip install mediapipe` |
| "No module named 'cv2'" | Ejecute: `pip install opencv-python` |
| Cámara no funciona | Verifique permisos de cámara y que no esté en uso |
| Bajo FPS | Reduzca la resolución o cierre otras aplicaciones |
| Detección imprecisa | Asegúrese de tener buena iluminación y manos visibles |

## 🎓 Casos de Uso

- **Educación**: Aprender sobre visión por computadora
- **Juegos**: Interacción con gestos en videojuegos
- **Control**: Controlar aplicaciones con gestos de mano
- **Accesibilidad**: Interface sin contacto
- **Análisis**: Estudiar lenguaje de signos

## 🚀 Mejoras Futuras

- [ ] Agregar más gestos personalizados
- [ ] Soporte para poses complejas (múltiples manos combinadas)
- [ ] Grabación de gestos personalizados
- [ ] Interfaz gráfica mejorada
- [ ] Detección de velocidad de gestos
- [ ] Soporte para diferentes idiomas
- [ ] Exportación de estadísticas
- [ ] Modo de calibración personalizada

## 📄 Licencia

Este proyecto está disponible bajo licencia MIT.

## 👨‍💻 Autor

Desarrollado con ❤️ usando MediaPipe y OpenCV

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor, siéntase libre de abrir issues o pull requests.

## 📚 Referencias

- [MediaPipe Hands Documentation](https://google.github.io/mediapipe/solutions/hands.html)
- [OpenCV Documentation](https://docs.opencv.org/)
- [NumPy Documentation](https://numpy.org/doc/)

---

**¡Disfruta detectando gestos con ambas manos! 🎉**
