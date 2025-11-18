"""
Módulo para reconocer gestos usando MediaPipe Gesture Recognizer
- Reconoce gestos predefinidos entrenados con IA
"""

import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.core import base_options as base_options_module
import numpy as np
import os

class GestureRecognizer:
    """Reconoce gestos de manos usando MediaPipe Gesture Recognizer"""
    
    # Mapeo de nombres de gestos (sin emojis - OpenCV no los soporta bien)
    # MediaPipe puede usar diferentes nombres, así que mapeamos variantes
    GESTURE_NAMES = {
        'Thumbs_Up': 'Thumbs Up',
        'Thumbs_Down': 'Thumbs Down',
        'Victory': 'Victory',
        'OK_Sign': 'OK Sign',
        'Ok': 'OK Sign',  # Variante del nombre
        'Pointing_Up': 'Pointing Up',
        'Closed_Fist': 'Closed Fist',
        'Open_Palm': 'Open Palm',
        'ILoveYou': 'I Love You'
    }
    
    def __init__(self):
        """Inicializa el reconocedor de gestos usando MediaPipe"""
        try:
            # Obtener la ruta del modelo (usa el directorio actual)
            model_filename = 'gesture_recognizer.task'
            
            # Intentar ruta relativa primero
            if not os.path.exists(model_filename):
                # Si no está en el directorio actual, buscar en el script dir
                script_dir = os.path.dirname(os.path.abspath(__file__))
                model_filename = os.path.join(script_dir, model_filename)
            
            if not os.path.exists(model_filename):
                raise FileNotFoundError(
                    f"Modelo no encontrado. Búsqueda en:\n"
                    f"  1. Directorio actual: gesture_recognizer.task\n"
                    f"  2. Script dir: {os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gesture_recognizer.task')}\n"
                    "Descarga el modelo con: "
                    "wget https://storage.googleapis.com/mediapipe-models/gesture_recognizer/"
                    "gesture_recognizer/float16/1/gesture_recognizer.task"
                )
            
            # Configurar opciones del reconocedor
            # Leer el archivo del modelo como bytes y pasarlo como buffer para evitar
            # problemas de concatenación de rutas en Windows con MediaPipe
            with open(model_filename, 'rb') as f:
                model_bytes = f.read()

            base_options = base_options_module.BaseOptions(model_asset_buffer=model_bytes)
            options = vision.GestureRecognizerOptions(
                base_options=base_options,
                running_mode=vision.RunningMode.VIDEO
            )
            
            # Crear el reconocedor
            self.recognizer = vision.GestureRecognizer.create_from_options(options)
            print("✓ MediaPipe Gesture Recognizer inicializado correctamente")
            
        except Exception as e:
            print(f"❌ Error al inicializar GestureRecognizer: {e}")
            self.recognizer = None
    
    def recognize_gesture(self, hand_landmarks, handedness):
        """
        Reconoce gesto de una mano (interfaz compatible)
        
        Args:
            hand_landmarks: Landmarks de la mano
            handedness: 'Left' o 'Right'
            
        Returns:
            str: Nombre del gesto reconocido
        """
        # Esta función se mantiene por compatibilidad
        # El reconocimiento real se hace en recognize_gesture_both_hands con imágenes
        return "Gesto Desconocido"
    
    def recognize_gestures_from_image(self, image, timestamp_ms=0):
        """
        Reconoce gestos desde una imagen
        
        Args:
            image: Imagen RGB (numpy array) - ya convertida desde main.py
            timestamp_ms: Timestamp en milisegundos
            
        Returns:
            Resultado de MediaPipe GestureRecognizer o None
        """
        if self.recognizer is None:
            return None
        
        try:
            # La imagen ya viene en RGB desde main.py
            # Asegurar que es uint8 y tiene el formato correcto
            if image.dtype != np.uint8:
                # Si está en rango 0-1, convertir a 0-255
                if image.max() <= 1.0:
                    image = (image * 255).astype(np.uint8)
                else:
                    image = image.astype(np.uint8)
            
            # Asegurar que la imagen es contigua en memoria
            if not image.flags['C_CONTIGUOUS']:
                image = np.ascontiguousarray(image)
            
            # Crear objeto de imagen de MediaPipe
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image)
            
            # Reconocer gestos (detecta automáticamente múltiples manos)
            results = self.recognizer.recognize_for_video(mp_image, timestamp_ms)
            
            return results
            
        except Exception as e:
            # Solo imprimir errores críticos, no en cada frame
            if "Error" in str(type(e).__name__) or "Exception" in str(type(e).__name__):
                print(f"❌ Error al reconocer gestos: {e}")
            return None
    
    def recognize_gesture_both_hands(self, hand_landmarks_list, handedness_list):
        """
        Interfaz compatible con versión anterior
        
        Args:
            hand_landmarks_list: Lista de landmarks de ambas manos
            handedness_list: Lista de handedness
            
        Returns:
            dict: Información de gestos de ambas manos
        """
        gestures = {
            'left': None,
            'right': None,
            'combined': None
        }
        
        # Procesar cada mano si hay landmarks
        if len(hand_landmarks_list) >= 1:
            for i, (hand_landmarks, handedness) in enumerate(zip(hand_landmarks_list, handedness_list)):
                hand_label = handedness.classification[0].label.lower()
                gesture = "Detectando..."
                
                if hand_label == 'left':
                    gestures['left'] = gesture
                else:
                    gestures['right'] = gesture
        
        return gestures
    
    def format_gesture_result(self, gesture_result):
        """
        Formatea el resultado de gestos para mostrar
        
        Args:
            gesture_result: Resultado de MediaPipe GestureRecognizer
            
        Returns:
            dict: Gestos formateados por mano
        """
        gestures_info = {
            'left': None,
            'right': None,
            'all_gestures': []
        }
        
        if gesture_result is None:
            return gestures_info
        
        # Verificar que hay gestos detectados
        if not hasattr(gesture_result, 'gestures') or not gesture_result.gestures:
            return gestures_info
        
        try:
            # Procesar cada gesto detectado (puede haber múltiples manos)
            # gesture_result.gestures es una lista de listas (una lista de gestos por cada mano)
            # gesture_result.handedness es una lista de listas (una lista de handedness por cada mano)
            
            num_hands = len(gesture_result.gestures) if gesture_result.gestures else 0
            
            # Diccionario temporal para almacenar gestos por mano antes de asignar
            temp_gestures = {}
            
            # Procesar TODAS las manos detectadas
            for hand_idx in range(num_hands):
                gesture_list = gesture_result.gestures[hand_idx] if hand_idx < len(gesture_result.gestures) else None
                handedness_list = gesture_result.handedness[hand_idx] if hand_idx < len(gesture_result.handedness) else None
                
                if gesture_list and len(gesture_list) > 0:
                    # Obtener el gesto con mayor confianza
                    top_gesture = gesture_list[0]
                    gesture_name = top_gesture.category_name
                    confidence = top_gesture.score
                    
                    # Obtener handedness (izquierda o derecha) de MediaPipe
                    hand_detected = 'unknown'
                    if handedness_list and len(handedness_list) > 0:
                        hand_detected = handedness_list[0].category_name.lower()
                    
                    # IMPORTANTE: Invertir el handedness porque el frame está volteado horizontalmente
                    # El conteo de dedos funciona bien porque usa la misma lógica invertida
                    # Para que los gestos coincidan con el conteo, debemos invertir aquí también
                    if hand_detected == 'left':
                        hand = 'right'  # Invertir: left -> right
                    elif hand_detected == 'right':
                        hand = 'left'   # Invertir: right -> left
                    else:
                        hand = 'unknown'
                    
                    # Filtrar gestos con confianza muy baja (reducido para mejor detección)
                    if confidence < 0.2:
                        continue
                    
                    # Obtener nombre legible del gesto (sin emojis - OpenCV no los soporta)
                    display_name = self.GESTURE_NAMES.get(gesture_name, gesture_name.replace('_', ' '))
                    gesture_text = f"{display_name} ({confidence:.0%})"
                    
                    gestures_info['all_gestures'].append({
                        'name': gesture_name,
                        'text': gesture_text,
                        'confidence': confidence,
                        'hand': hand
                    })
                    
                    # Almacenar en diccionario temporal por mano (mantener ambas manos)
                    # Usar el hand invertido para que coincida con el conteo de dedos
                    if hand == 'left':
                        # Siempre actualizar para mantener ambas manos visibles
                        temp_gestures['left'] = {'text': gesture_text, 'confidence': confidence}
                    elif hand == 'right':
                        # Siempre actualizar para mantener ambas manos visibles
                        temp_gestures['right'] = {'text': gesture_text, 'confidence': confidence}
            
            # Asignar los gestos finales (mantener ambas manos simultáneamente)
            if 'left' in temp_gestures:
                gestures_info['left'] = temp_gestures['left']['text']
            if 'right' in temp_gestures:
                gestures_info['right'] = temp_gestures['right']['text']
        
        except Exception as e:
            print(f"⚠️ Error al formatear resultado: {e}")
            import traceback
            traceback.print_exc()
        
        return gestures_info
    
    def release(self):
        """Libera los recursos"""
        if self.recognizer:
            self.recognizer.close()
            print("✓ GestureRecognizer cerrado")

