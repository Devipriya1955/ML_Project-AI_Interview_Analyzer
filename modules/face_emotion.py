"""
Face Emotion Recognition Module
Uses MediaPipe for face detection and ONNX Runtime for emotion classification.
Designed to run efficiently on CPU (Intel i5 + Iris Graphics).
"""

import cv2
import numpy as np
import onnxruntime as ort
import mediapipe as mp
import json
import os
import config


class FaceEmotionRecognizer:
    """Recognizes facial emotions from video frames using a lightweight Mini-Xception model."""

    def __init__(self):
        self.emotion_labels = config.FACE_EMOTIONS
        self.img_size = config.FACE_IMG_SIZE
        self.confidence_threshold = config.FACE_CONFIDENCE_THRESHOLD

        # Initialize Face Detection (MediaPipe with OpenCV Fallback)
        self.face_detector = None
        self.detector_type = "mediapipe"
        
        try:
            import mediapipe as mp
            self.mp_face_detection = mp.solutions.face_detection
            self.face_detector = self.mp_face_detection.FaceDetection(
                model_selection=0,
                min_detection_confidence=0.5
            )
            print("✅ Using MediaPipe for face detection")
        except (AttributeError, ImportError, Exception) as e:
            print(f"⚠️ MediaPipe initialization failed: {e}")
            print("🔄 Switching to OpenCV Haar Cascade fallback detector...")
            self.detector_type = "opencv"
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_detector = cv2.CascadeClassifier(cascade_path)
            if self.face_detector.empty():
                print("❌ OpenCV Haar Cascade failed to load! Face detection is disabled.")
                self.face_detector = None
            else:
                print("✅ Using OpenCV Haar Cascade for face detection")

        # Load ONNX model
        self.session = None
        self.input_name = None
        self.output_name = None
        self._load_model()

    def _load_model(self):
        """Load the ONNX face emotion model."""
        model_path = config.FACE_MODEL_PATH

        if not os.path.exists(model_path):
            print(f"⚠️ Face emotion model not found at: {model_path}")
            print("Please train the model using the Colab notebook and place it in the models/ folder.")
            return

        # Use CPU execution provider
        self.session = ort.InferenceSession(
            model_path,
            providers=['CPUExecutionProvider']
        )
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name
        print(f"✅ Face emotion model loaded from {model_path}")

    def detect_face(self, frame):
        """Detect face in a frame using MediaPipe or OpenCV fallback."""
        if self.face_detector is None:
            return None

        h, w, _ = frame.shape
        
        if self.detector_type == "mediapipe":
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_detector.process(rgb_frame)

            if results.detections:
                detection = results.detections[0]  # Take first detected face
                bbox = detection.location_data.relative_bounding_box

                # Convert relative coordinates to absolute
                x = max(0, int(bbox.xmin * w))
                y = max(0, int(bbox.ymin * h))
                face_w = min(int(bbox.width * w), w - x)
                face_h = min(int(bbox.height * h), h - y)

                if face_w > 10 and face_h > 10:
                    face_crop = frame[y:y+face_h, x:x+face_w]
                    face_gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
                    face_resized = cv2.resize(face_gray, (self.img_size, self.img_size))
                    return face_resized
        
        else: # OpenCV Fallback
            gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_detector.detectMultiScale(gray_frame, 1.1, 4)
            
            if len(faces) > 0:
                # Use the largest face detected
                (x, y, face_w, face_h) = max(faces, key=lambda f: f[2] * f[3])
                face_crop = frame[y:y+face_h, x:x+face_w]
                face_gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
                face_resized = cv2.resize(face_gray, (self.img_size, self.img_size))
                return face_resized

        return None

    def predict_emotion(self, face_img):
        """Predict emotion from a preprocessed face image.

        Args:
            face_img: Grayscale face image, 48x48

        Returns:
            dict with 'emotion' (str) and 'confidence' (float) and 'all_scores' (dict)
        """
        if self.session is None:
            return {'emotion': 'neutral', 'confidence': 0.0, 'all_scores': {}}

        # Preprocess: normalize and reshape for ONNX model
        face_input = face_img.astype(np.float32) / 255.0
        face_input = face_input.reshape(1, self.img_size, self.img_size, 1)

        # Run inference
        result = self.session.run([self.output_name], {self.input_name: face_input})
        probabilities = result[0][0]

        # Get predicted emotion
        emotion_idx = np.argmax(probabilities)
        emotion = self.emotion_labels[emotion_idx]
        confidence = float(probabilities[emotion_idx])

        # All scores
        all_scores = {label: float(prob) for label, prob in zip(self.emotion_labels, probabilities)}

        return {
            'emotion': emotion,
            'confidence': confidence,
            'all_scores': all_scores
        }

    def analyze_video(self, video_path, frame_skip=None):
        """Analyze an entire video file for facial emotions.

        Args:
            video_path: Path to the video file
            frame_skip: Analyze every Nth frame (default: config.FACE_FRAME_SKIP)

        Returns:
            List of emotion results with timestamps
        """
        if frame_skip is None:
            frame_skip = config.FACE_FRAME_SKIP

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps if fps > 0 else 0

        results = []
        frame_count = 0
        analyzed_count = 0

        print(f"📹 Analyzing video: {total_frames} frames, {fps:.1f} FPS, {duration:.1f}s duration")
        print(f"   Frame skip: {frame_skip} (analyzing every {frame_skip}th frame)")

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # STABILITY FIX: Downscale 4K/large frames to prevent MediaPipe C++ Segfaults
            h, w = frame.shape[:2]
            if max(h, w) > 1280:
                scale = 1280.0 / max(h, w)
                frame = cv2.resize(frame, (int(w * scale), int(h * scale)))

            if frame_count % frame_skip == 0:
                face = self.detect_face(frame)
                if face is not None:
                    prediction = self.predict_emotion(face)
                    timestamp = frame_count / fps if fps > 0 else 0

                    results.append({
                        'timestamp': round(timestamp, 2),
                        'frame': frame_count,
                        'emotion': prediction['emotion'],
                        'confidence': round(prediction['confidence'], 4),
                        'all_scores': prediction['all_scores']
                    })
                    analyzed_count += 1

            frame_count += 1

        cap.release()

        print(f"✅ Face analysis complete: {analyzed_count} frames analyzed out of {frame_count} total")

        return {
            'results': results,
            'metadata': {
                'total_frames': frame_count,
                'analyzed_frames': analyzed_count,
                'fps': fps,
                'duration': round(duration, 2),
                'frame_skip': frame_skip
            }
        }

    def get_emotion_summary(self, results):
        """Generate summary statistics from analysis results.

        Args:
            results: Output from analyze_video()

        Returns:
            dict with emotion distribution, dominant emotion, etc.
        """
        if not results['results']:
            return {'dominant_emotion': 'unknown', 'distribution': {}}

        emotions = [r['emotion'] for r in results['results']]
        total = len(emotions)

        # Count occurrences
        distribution = {}
        for emotion in self.emotion_labels:
            count = emotions.count(emotion)
            distribution[emotion] = round(count / total * 100, 1)

        # Dominant emotion
        dominant = max(distribution, key=distribution.get)

        # Average confidence
        avg_confidence = np.mean([r['confidence'] for r in results['results']])

        return {
            'dominant_emotion': dominant,
            'distribution': distribution,
            'average_confidence': round(float(avg_confidence), 4),
            'total_detections': total
        }
