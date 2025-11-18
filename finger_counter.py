"""
Módulo para contar dedos en ambas manos (izquierda y derecha)
"""

import mediapipe as mp
import numpy as np

class FingerCounter:
    """Cuenta los dedos levantados en ambas manos"""
    
    # Índices de los landmarks del dedo
    # MediaPipe Hand Landmarks: 
    # 0: Muñeca, 1-4: Pulgar, 5-8: Índice, 9-12: Medio, 13-16: Anular, 17-20: Meñique
    FINGER_TIPS = [4, 8, 12, 16, 20]
    FINGER_PIP = [3, 7, 11, 15, 19]
    FINGER_NAMES = ['Pulgar', 'Índice', 'Medio', 'Anular', 'Meñique']
    
    def __init__(self):
        """Inicializa el contador de dedos"""
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            model_complexity=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
    
    def count_fingers(self, hand_landmarks, handedness):
        """
        Cuenta los dedos levantados en una mano
        
        Args:
            hand_landmarks: Landmarks de la mano (NormalizedLandmarkList)
            handedness: 'Left' o 'Right'
            
        Returns:
            dict: Información de dedos levantados
        """
        fingers_up = []
        landmarks = hand_landmarks.landmark
        
        # Pulgar (caso especial porque funciona diferente en mano izquierda y derecha)
        if handedness == 'Right':
            # Mano derecha: si x del tip > x del PIP, está levantado
            if landmarks[self.FINGER_TIPS[0]].x < landmarks[self.FINGER_PIP[0]].x:
                fingers_up.append(1)
            else:
                fingers_up.append(0)
        else:
            # Mano izquierda: si x del tip < x del PIP, está levantado
            if landmarks[self.FINGER_TIPS[0]].x > landmarks[self.FINGER_PIP[0]].x:
                fingers_up.append(1)
            else:
                fingers_up.append(0)
        
        # Otros dedos (2-5)
        for i in range(1, 5):
            tip = landmarks[self.FINGER_TIPS[i]]
            pip = landmarks[self.FINGER_PIP[i]]
            
            # Si la punta está más arriba que la articulación PIP, está levantado
            if tip.y < pip.y:
                fingers_up.append(1)
            else:
                fingers_up.append(0)
        
        return {
            'count': sum(fingers_up),
            'fingers': fingers_up,
            'details': [
                {'name': self.FINGER_NAMES[i], 'raised': bool(fingers_up[i])}
                for i in range(5)
            ]
        }
    
    def get_both_hands_info(self, results):
        """
        Obtiene información de dedos para ambas manos
        
        Args:
            results: Resultados de MediaPipe Hands
            
        Returns:
            dict: Información de ambas manos
        """
        hands_info = {
            'left': None,
            'right': None,
            'total_fingers': 0,
            'detected_hands': len(results.multi_hand_landmarks) if results.multi_hand_landmarks else 0
        }
        
        if results.multi_hand_landmarks and results.multi_handedness:
            for hand_landmarks, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
                hand_label = handedness.classification[0].label.lower()
                finger_info = self.count_fingers(hand_landmarks, handedness.classification[0].label)
                
                if hand_label == 'left':
                    hands_info['left'] = finger_info
                else:
                    hands_info['right'] = finger_info
            
            # Calcular total de dedos
            left_count = hands_info['left']['count'] if hands_info['left'] else 0
            right_count = hands_info['right']['count'] if hands_info['right'] else 0
            hands_info['total_fingers'] = left_count + right_count
        
        return hands_info
    
    def release(self):
        """Libera los recursos de MediaPipe"""
        self.hands.close()
