"""
Aplicación principal para control de brazo robótico mediante gestos
Usa MediaPipe para detección de manos, conteo de dedos y reconocimiento de gestos
Implementa una máquina de estados para controlar el brazo robótico
"""

import cv2
import mediapipe as mp
import time

# Intentar importar serial, si no está disponible, la app funcionará sin comunicación serial
try:
    import serial
    SERIAL_AVAILABLE = True
except ImportError:
    print("⚠️ pyserial no está instalado. Instálalo con: pip install pyserial")
    print("   La aplicación funcionará sin comunicación serial")
    SERIAL_AVAILABLE = False
    serial = None

from finger_counter import FingerCounter
from gesture_detector import GestureRecognizer

# ==================== CONSTANTES ====================
# Configuración del puerto serie para comunicación con ESP32
SERIAL_PORT = "COM3"  # Cambiar según el puerto del ESP32
SERIAL_BAUDRATE = 115200
SERIAL_TIMEOUT = 1

# Tiempos de los estados (en segundos)
SELECT_AXIS_DURATION = 10.0  # 10 segundos para seleccionar eje
COUNT_FINGERS_DURATION = 10.0  # 10 segundos para contar dedos
CHOOSE_DIRECTION_DURATION = 10.0  # 10 segundos para elegir dirección

# Estados de la máquina de estados
STATE_WAIT_ILY = "WAIT_ILY"
STATE_SELECT_AXIS = "SELECT_AXIS"
STATE_COUNT_FINGERS = "COUNT_FINGERS"
STATE_CHOOSE_DIRECTION = "CHOOSE_DIRECTION"
STATE_SEND_COMMAND = "SEND_COMMAND"

class HandDetectionApp:
    """Aplicación principal con máquina de estados para control de brazo robótico"""
    
    def __init__(self):
        """Inicializa la aplicación"""
        self.finger_counter = FingerCounter()
        self.gesture_recognizer = GestureRecognizer()
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_hands = mp.solutions.hands
        
        # Colores para dibujar
        self.GREEN = (0, 255, 0)
        self.RED = (0, 0, 255)
        self.BLUE = (255, 0, 0)
        self.YELLOW = (0, 255, 255)
        self.CYAN = (255, 255, 0)
        self.WHITE = (255, 255, 255)
        self.BLACK = (0, 0, 0)
        
        # Variable para timestamp de video
        self.frame_count = 0
        
        # ==================== MÁQUINA DE ESTADOS ====================
        self.state = STATE_WAIT_ILY  # Estado inicial
        self.start_time = None  # Tiempo de inicio del estado actual
        
        # Variables para almacenar datos del comando
        self.axis_id = None  # 0-3: Carro, Base, Art. larga, Art. corta
        self.fingers_value = None  # Valor de dedos (0-10)
        self.direction = None  # 0 = horario, 2 = antihorario
        
        # Variables temporales para estados
        self.last_axis_selection = None
        self.last_fingers_value = None
        self.last_direction_selection = None
        
        # Variable para almacenar el último comando enviado (para visualización)
        self.last_command_sent = None
        self.last_command_interpretation = None
        
        # Inicializar puerto serie
        self.serial_port = None
        self.init_serial()
    
    def init_serial(self):
        """Inicializa la comunicación serial con el ESP32"""
        if not SERIAL_AVAILABLE:
            print("⚠️ pyserial no disponible. La aplicación funcionará sin comunicación serial")
            self.serial_port = None
            return
        
        try:
            self.serial_port = serial.Serial(
                port=SERIAL_PORT,
                baudrate=SERIAL_BAUDRATE,
                timeout=SERIAL_TIMEOUT
            )
            print(f"✓ Puerto serie {SERIAL_PORT} abierto correctamente a {SERIAL_BAUDRATE} baudios")
        except serial.SerialException as e:
            print(f"⚠️ No se pudo abrir el puerto serie {SERIAL_PORT}: {e}")
            print("   La aplicación continuará sin comunicación serial")
            self.serial_port = None
        except Exception as e:
            print(f"⚠️ Error al inicializar puerto serie: {e}")
            self.serial_port = None
    
    def send_command_to_esp32(self, axis_id, fingers_value, direction):
        """
        Envía comando al ESP32 por puerto serie
        
        Args:
            axis_id: ID del eje (0-3)
            fingers_value: Valor de dedos (0-10)
            direction: Dirección (0 para horario, 2 para antihorario)
        
        Returns:
            bool: True si se envió correctamente, False en caso contrario
        """
        # Validar dirección: 0 = Horario, 2 = Antihorario
        direction_number = direction if direction in (0, 2) else 0
        
        # Formato: "<axis_id>,<fingers_value>,<direction_number>\n"
        # Ejemplo: "2,5,0\n" (horario) o "2,5,2\n" (antihorario)
        command = f"{axis_id},{fingers_value},{direction_number}\n"
        
        # Guardar comando para visualización
        self.last_command_sent = command.strip()
        
        # Crear interpretación del comando
        axis_names = ["Carro", "Base", "Art. larga", "Art. corta"]
        axis_name = axis_names[axis_id] if 0 <= axis_id < len(axis_names) else "Eje desconocido"
        # Thumbs Up = horario (0), Thumbs Down = antihorario (2)
        direction_text = "horario (0)" if direction_number == 0 else "antihorario (2)"
        steps = fingers_value * 5
        interpretation = f"Se mueve el {axis_name} {steps} pasos en sentido {direction_text}"
        self.last_command_interpretation = interpretation
        
        if self.serial_port is None or not self.serial_port.is_open:
            print(f"⚠️ Puerto serie no disponible. Comando que se enviaría: {command.strip()}")
            print(f"   Interpretación: {interpretation}")
            return False
        
        try:
            self.serial_port.write(command.encode('utf-8'))
            print(f"✓ Comando enviado: {command.strip()}")
            print(f"   Interpretación: {interpretation}")
            return True
        except Exception as e:
            print(f"❌ Error al enviar comando: {e}")
            return False
    
    def check_gesture_detected(self, gestures_info, gesture_name):
        """
        Verifica si un gesto específico está detectado en alguna mano
        
        Args:
            gestures_info: Información de gestos formateada
            gesture_name: Nombre del gesto a buscar (ej: "I Love You", "Thumbs Up", "Thumbs_Down")
        
        Returns:
            bool: True si el gesto está detectado, False en caso contrario
        """
        if not gestures_info or not gestures_info.get('all_gestures'):
            return False
        
        # Normalizar el nombre del gesto a buscar (aceptar tanto con espacio como con guión bajo)
        search_name = gesture_name.lower().replace(' ', '_').replace('-', '_')
        
        for gesture in gestures_info['all_gestures']:
            gesture_name_lower = gesture['name'].lower()
            gesture_text_lower = gesture['text'].lower()
            
            # Buscar el nombre exacto o variantes
            if (search_name in gesture_name_lower or 
                search_name.replace('_', ' ') in gesture_name_lower or
                search_name.replace('_', ' ') in gesture_text_lower or
                gesture_name.lower() in gesture_name_lower or
                gesture_name.lower() in gesture_text_lower):
                return True
        return False
    
    def get_stable_finger_count(self, hands_info):
        """
        Obtiene el conteo de dedos total (suma de ambas manos, máximo 10)
        
        Args:
            hands_info: Información de ambas manos
        
        Returns:
            int: Conteo total de dedos (0-10)
        """
        if not hands_info:
            return 0
        
        total = hands_info.get('total_fingers', 0)
        # Limitar a máximo 10 dedos (5 por mano)
        return min(total, 10)
    
    def process_state_wait_ily(self, gestures_info):
        """
        Procesa el estado WAIT_ILY
        Espera a que se detecte el gesto "I Love You"
        
        Args:
            gestures_info: Información de gestos detectados
        
        Returns:
            bool: True si debe cambiar de estado, False en caso contrario
        """
        # Verificar si se detecta "I Love You" o "ILoveYou"
        if self.check_gesture_detected(gestures_info, "ILoveYou") or \
           self.check_gesture_detected(gestures_info, "I Love You"):
            self.start_time = time.time()
            return True  # Cambiar de estado
        return False
    
    def process_state_select_axis(self, hands_info):
        """
        Procesa el estado SELECT_AXIS
        Permite seleccionar el eje usando conteo de dedos (0-3) durante 10 segundos
        
        Args:
            hands_info: Información de ambas manos
        
        Returns:
            int o None: ID del eje seleccionado (0-3) o None si aún no terminó el tiempo
        """
        if self.start_time is None:
            self.start_time = time.time()
            self.last_axis_selection = None
        
        elapsed = time.time() - self.start_time
        
        # Durante los 10 segundos, actualizar el valor actual
        if elapsed < SELECT_AXIS_DURATION:
            current_fingers = self.get_stable_finger_count(hands_info)
            # Solo considerar valores de 0 a 3
            if current_fingers <= 3:
                self.last_axis_selection = current_fingers
            return None  # Aún no termina
        
        # Al terminar los 10 segundos, retornar el último valor registrado
        if self.last_axis_selection is not None:
            return self.last_axis_selection
        return 0  # Valor por defecto si no se detectó nada
    
    def process_state_count_fingers(self, hands_info):
        """
        Procesa el estado COUNT_FINGERS
        Toma el valor de dedos al final de 10 segundos
        
        Args:
            hands_info: Información de ambas manos
        
        Returns:
            int o None: Valor final de dedos o None si aún no terminó el tiempo
        """
        if self.start_time is None:
            self.start_time = time.time()
            self.last_fingers_value = None
        
        elapsed = time.time() - self.start_time
        
        # Durante los 10 segundos, actualizar el valor actual
        if elapsed < COUNT_FINGERS_DURATION:
            current_fingers = self.get_stable_finger_count(hands_info)
            self.last_fingers_value = current_fingers
            return None  # Aún no termina
        
        # Al terminar los 10 segundos, retornar el último valor registrado
        if self.last_fingers_value is not None:
            return self.last_fingers_value
        return 0  # Valor por defecto si no se detectó nada
    
    def process_state_choose_direction(self, gestures_info):
        """
        Procesa el estado CHOOSE_DIRECTION
        Detecta Thumbs Up o Thumbs Down durante 10 segundos
        Thumbs Up = horario (1), Thumbs Down = antihorario (-1)
        
        Args:
            gestures_info: Información de gestos detectados
        
        Returns:
            int o None: 1 para Thumbs Up (horario), -1 para Thumbs Down (antihorario), None si aún no termina
        """
        if self.start_time is None:
            self.start_time = time.time()
        
        elapsed = time.time() - self.start_time
        
        if elapsed < CHOOSE_DIRECTION_DURATION:
            # Detectar gestos durante el tiempo (actualizar con el último detectado)
            # IMPORTANTE: Verificar ambos gestos en cada frame para actualizar correctamente
            # Buscar tanto "Thumbs_Up" como "Thumbs Up" (MediaPipe usa guión bajo)
            thumbs_up_detected = (self.check_gesture_detected(gestures_info, "Thumbs_Up") or 
                                 self.check_gesture_detected(gestures_info, "Thumbs Up"))
            thumbs_down_detected = (self.check_gesture_detected(gestures_info, "Thumbs_Down") or 
                                   self.check_gesture_detected(gestures_info, "Thumbs Down"))
            
            if thumbs_up_detected:
                self.direction = 1  # Horario
            elif thumbs_down_detected:
                self.direction = -1  # Antihorario
            # Si no se detecta ninguno, mantener el último valor detectado
            
            # Debug temporal para ver qué se está detectando
            if thumbs_up_detected or thumbs_down_detected:
                detected = "Thumbs Up" if thumbs_up_detected else "Thumbs Down"
                print(f"  [DEBUG] Gestos detectados: {detected}, direction={self.direction}")
            
            return None  # Aún no termina
        
        # Al terminar los 10 segundos, retornar el último valor registrado
        # Si no se detectó nada, usar dirección por defecto (1 = horario)
        if self.direction is None:
            self.direction = 1
            print("⚠️ No se detectó dirección, usando horario por defecto")
        
        print(f"✓ Dirección final detectada: {self.direction} ({'Horario' if self.direction == 1 else 'Antihorario'})")
        return self.direction
    
    def draw_state_info(self, frame, hands_info, gestures_info, fps):
        """
        Dibuja información del estado actual y datos en el frame
        
        Args:
            frame: Frame de OpenCV
            hands_info: Información de ambas manos
            gestures_info: Información de gestos
            fps: FPS actual
        """
        h, w, _ = frame.shape
        
        # ==================== PANEL DE ESTADO (Centro superior) ====================
        state_panel_y = 10
        state_panel_height = 120
        cv2.rectangle(frame, (w//2 - 300, state_panel_y), (w//2 + 300, state_panel_y + state_panel_height), 
                      self.BLUE, -1)
        cv2.rectangle(frame, (w//2 - 300, state_panel_y), (w//2 + 300, state_panel_y + state_panel_height), 
                      self.YELLOW, 2)
        
        # Estado actual
        cv2.putText(frame, f'ESTADO: {self.state}', (w//2 - 280, state_panel_y + 35),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, self.YELLOW, 2)
        
        # Instrucciones según el estado
        y_offset = state_panel_y + 70
        if self.state == STATE_WAIT_ILY:
            cv2.putText(frame, 'Muestra el gesto I LOVE YOU para iniciar', 
                       (w//2 - 280, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.WHITE, 2)
        
        elif self.state == STATE_SELECT_AXIS:
            if self.start_time is not None:
                elapsed = time.time() - self.start_time
                remaining = max(0, SELECT_AXIS_DURATION - elapsed)
                instruction = 'Selecciona eje (0: Carro, 1: Base, 2: Art. larga, 3: Art. corta)'
                cv2.putText(frame, instruction, (w//2 - 280, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.WHITE, 1)
                y_offset += 25
                cv2.putText(frame, 'Usa el conteo de dedos (0-3 dedos)', 
                           (w//2 - 280, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.CYAN, 1)
                y_offset += 25
                cv2.putText(frame, f'Tiempo restante: {remaining:.1f}s', 
                           (w//2 - 280, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.CYAN, 2)
            if self.axis_id is not None:
                axis_names = ["Carro", "Base", "Art. larga", "Art. corta"]
                cv2.putText(frame, f'Eje seleccionado: {axis_names[self.axis_id]}', 
                           (w//2 - 280, y_offset + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.GREEN, 2)
        
        elif self.state == STATE_COUNT_FINGERS:
            if self.start_time is not None:
                elapsed = time.time() - self.start_time
                remaining = max(0, COUNT_FINGERS_DURATION - elapsed)
                instruction = f'Manten la posicion de los dedos ({COUNT_FINGERS_DURATION}s)'
                cv2.putText(frame, instruction, (w//2 - 280, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.WHITE, 1)
                cv2.putText(frame, f'Tiempo restante: {remaining:.1f}s', 
                           (w//2 - 280, y_offset + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.CYAN, 2)
        
        elif self.state == STATE_CHOOSE_DIRECTION:
            if self.start_time is not None:
                elapsed = time.time() - self.start_time
                remaining = max(0, CHOOSE_DIRECTION_DURATION - elapsed)
                instruction = 'Muestra Thumbs Up (horario) o Thumbs Down (antihorario)'
                cv2.putText(frame, instruction, (w//2 - 280, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.WHITE, 1)
                y_offset += 20
                cv2.putText(frame, 'Thumbs Up = Horario (+1) | Thumbs Down = Antihorario (-1)', 
                           (w//2 - 280, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.45, self.CYAN, 1)
                y_offset += 25
                cv2.putText(frame, f'Tiempo restante: {remaining:.1f}s', 
                           (w//2 - 280, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.CYAN, 2)
                if self.direction is not None:
                    dir_text = "Horario (+1) (Thumbs Up)" if self.direction == 1 else "Antihorario (-1) (Thumbs Down)"
                    cv2.putText(frame, f'Direccion: {dir_text}', 
                               (w//2 - 280, y_offset + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.GREEN, 1)
        
        elif self.state == STATE_SEND_COMMAND:
            if self.axis_id is not None and self.fingers_value is not None and self.direction is not None:
                axis_names = ["Carro", "Base", "Art. larga", "Art. corta"]
                command_text = f'Comando enviado: eje={axis_names[self.axis_id]}, dedos={self.fingers_value}, dir={self.direction}'
                cv2.putText(frame, command_text, (w//2 - 280, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.GREEN, 2)
        
        # ==================== PANEL DE INFORMACIÓN (Esquina superior izquierda) ====================
        cv2.rectangle(frame, (10, h - 200), (350, h - 10), self.BLUE, -1)
        cv2.putText(frame, 'INFORMACION', (20, h - 170),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, self.YELLOW, 2)
        
        info_y = h - 140
        if hands_info['left']:
            cv2.putText(frame, f"Izq: {hands_info['left']['count']} dedos",
                       (20, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.GREEN, 1)
            info_y += 25
        if hands_info['right']:
            cv2.putText(frame, f"Der: {hands_info['right']['count']} dedos",
                       (20, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.GREEN, 1)
            info_y += 25
        if hands_info['detected_hands'] > 0:
            cv2.putText(frame, f"Total: {hands_info['total_fingers']} dedos",
                       (20, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.YELLOW, 2)
            info_y += 30
        
        # Mostrar gestos detectados
        if gestures_info.get('left'):
            cv2.putText(frame, f"Izq: {gestures_info['left']}",
                       (20, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.CYAN, 1)
            info_y += 25
        if gestures_info.get('right'):
            cv2.putText(frame, f"Der: {gestures_info['right']}",
                       (20, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.CYAN, 1)
        
        # FPS
        cv2.putText(frame, f'FPS: {fps:.1f}', (w - 150, h - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, self.GREEN, 2)
        
        # ==================== PANEL DE COMANDO SERIAL (Esquina inferior derecha) ====================
        if self.last_command_sent is not None:
            # Panel para mostrar el comando enviado
            cmd_panel_x = w - 500
            cmd_panel_y = h - 150
            cmd_panel_width = 490
            cmd_panel_height = 140
            
            cv2.rectangle(frame, (cmd_panel_x, cmd_panel_y), (w - 10, h - 10), 
                         self.RED, -1)
            cv2.rectangle(frame, (cmd_panel_x, cmd_panel_y), (w - 10, h - 10), 
                         self.YELLOW, 2)
            
            # Título (más grande)
            cv2.putText(frame, 'COMANDO SERIAL', (cmd_panel_x + 10, cmd_panel_y + 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, self.YELLOW, 2)
            
            # Comando enviado (tal cual se manda al serial) - más grande
            cmd_y = cmd_panel_y + 60
            cv2.putText(frame, f'Serial: {self.last_command_sent}', 
                       (cmd_panel_x + 10, cmd_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.WHITE, 2)
            
            # Interpretación - más grande
            cmd_y += 30
            cv2.putText(frame, 'Interpretacion:', 
                       (cmd_panel_x + 10, cmd_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.CYAN, 2)
            cmd_y += 30
            cv2.putText(frame, self.last_command_interpretation, 
                       (cmd_panel_x + 10, cmd_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.GREEN, 2)
    
    def draw_hand_landmarks(self, frame, hand_landmarks, handedness):
        """Dibuja los landmarks de la mano"""
        self.mp_drawing.draw_landmarks(
            frame,
            hand_landmarks,
            self.mp_hands.HAND_CONNECTIONS,
            self.mp_drawing.DrawingSpec(color=self.BLUE, thickness=2, circle_radius=1),
            self.mp_drawing.DrawingSpec(color=self.GREEN, thickness=2)
        )
    
    def run(self, video_source=0):
        """
        Ejecuta la aplicación principal con máquina de estados
        
        Args:
            video_source: Índice de cámara (0 = cámara por defecto) o ruta a video
        """
        cap = cv2.VideoCapture(video_source)
        
        # Configurar resolución de cámara
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Variables para FPS
        prev_frame_time = 0
        
        print("🎥 Aplicación de control de brazo robótico iniciada")
        print("📋 Máquina de estados activada")
        print(f"📡 Puerto serie: {SERIAL_PORT} ({SERIAL_BAUDRATE} baudios)")
        print("\n🛑 Presiona 'Q' para salir\n")
        
        try:
            while cap.isOpened():
                success, frame = cap.read()
                
                if not success:
                    print("⚠️ No se puede leer el frame de la cámara")
                    break
                
                # Voltear frame horizontalmente para selfie view
                frame = cv2.flip(frame, 1)
                
                # Convertir BGR a RGB
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Detección de manos (Landmarks)
                results = self.finger_counter.hands.process(rgb_frame)
                
                # Contar dedos
                hands_info = self.finger_counter.get_both_hands_info(results)
                
                # Reconocer gestos con MediaPipe Gesture Recognizer
                timestamp_ms = int(self.frame_count * 33.33)  # ~30 FPS
                gesture_result = self.gesture_recognizer.recognize_gestures_from_image(rgb_frame, timestamp_ms)
                gestures_info = self.gesture_recognizer.format_gesture_result(gesture_result)
                
                # Dibujar landmarks
                if results.multi_hand_landmarks:
                    for hand_landmarks in results.multi_hand_landmarks:
                        self.draw_hand_landmarks(frame, hand_landmarks, None)
                
                # ==================== MÁQUINA DE ESTADOS ====================
                if self.state == STATE_WAIT_ILY:
                    if self.process_state_wait_ily(gestures_info):
                        self.state = STATE_SELECT_AXIS
                        self.axis_id = None
                        self.last_axis_selection = None
                        self.start_time = None
                        print("✓ Gesto I LOVE YOU detectado. Cambiando a SELECT_AXIS")
                
                elif self.state == STATE_SELECT_AXIS:
                    selected_axis = self.process_state_select_axis(hands_info)
                    if selected_axis is not None:
                        self.axis_id = selected_axis
                        self.state = STATE_COUNT_FINGERS
                        self.start_time = None
                        self.fingers_readings = []
                        axis_names = ["Carro", "Base", "Art. larga", "Art. corta"]
                        print(f"✓ Eje seleccionado: {axis_names[self.axis_id]} (ID: {self.axis_id})")
                
                elif self.state == STATE_COUNT_FINGERS:
                    fingers_result = self.process_state_count_fingers(hands_info)
                    if fingers_result is not None:
                        self.fingers_value = fingers_result
                        self.state = STATE_CHOOSE_DIRECTION
                        self.start_time = None
                        self.direction = None
                        print(f"✓ Valor de dedos fijado: {self.fingers_value}")
                
                elif self.state == STATE_CHOOSE_DIRECTION:
                    direction_result = self.process_state_choose_direction(gestures_info)
                    if direction_result is not None:
                        # Asegurar que self.direction tenga el valor correcto
                        self.direction = direction_result
                        self.state = STATE_SEND_COMMAND
                        direction_name = "Horario (H)" if self.direction == 1 else "Antihorario (A)"
                        print(f"✓ Dirección fijada: {self.direction} ({direction_name})")
                
                elif self.state == STATE_SEND_COMMAND:
                    # Enviar comando al ESP32
                    success = self.send_command_to_esp32(self.axis_id, self.fingers_value, self.direction)
                    
                    # Resetear variables y volver al estado inicial
                    self.state = STATE_WAIT_ILY
                    self.axis_id = None
                    self.fingers_value = None
                    self.direction = None
                    self.start_time = None
                    self.last_axis_selection = None
                    self.last_fingers_value = None
                    print("✓ Comando enviado. Volviendo a WAIT_ILY")
                
                # Calcular FPS
                current_frame_time = time.time()
                fps = 1 / (current_frame_time - prev_frame_time) if (current_frame_time - prev_frame_time) > 0 else 0
                prev_frame_time = current_frame_time
                
                # Dibujar información del estado
                self.draw_state_info(frame, hands_info, gestures_info, fps)
                
                # Mostrar frame
                cv2.imshow('Control de Brazo Robotico - Maquina de Estados', frame)
                
                # Salir con 'q'
                if cv2.waitKey(5) & 0xFF == ord('q'):
                    print("\n✅ Aplicación cerrada por el usuario")
                    break
                
                self.frame_count += 1
        
        except Exception as e:
            print(f"❌ Error durante la ejecución: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            # Liberar recursos
            cap.release()
            cv2.destroyAllWindows()
            self.finger_counter.release()
            self.gesture_recognizer.release()
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()
                print("✓ Puerto serie cerrado")
            print("✓ Recursos liberados correctamente")

if __name__ == "__main__":
    app = HandDetectionApp()
    app.run()
