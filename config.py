"""Configuration settings for the Interview Performance Analyzer."""
import os

# Base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Upload settings
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'webm', 'mkv', 'wav', 'mp3'}
MAX_CONTENT_LENGTH = 1024 * 1024 * 1024  # 1 GB max upload

# Model paths
MODELS_DIR = os.path.join(BASE_DIR, 'models')
FACE_MODEL_PATH = os.path.join(MODELS_DIR, 'face_emotion_model.onnx')
FACE_METADATA_PATH = os.path.join(MODELS_DIR, 'face_model_metadata.json')
SPEECH_MODEL_PATH = os.path.join(MODELS_DIR, 'speech_emotion_model.pkl')
SPEECH_SCALER_PATH = os.path.join(MODELS_DIR, 'speech_scaler.pkl')
SPEECH_ENCODER_PATH = os.path.join(MODELS_DIR, 'speech_label_encoder.pkl')

# Face emotion settings
FACE_FRAME_SKIP = 10       # Analyze every Nth frame (10 = ~3 FPS from 30 FPS video)
FACE_IMG_SIZE = 48          # Input size for Mini-Xception model
FACE_CONFIDENCE_THRESHOLD = 0.3  # Minimum detection confidence

# Speech emotion settings
SPEECH_SEGMENT_DURATION = 4.0    # Seconds per audio segment
SPEECH_SEGMENT_OVERLAP = 0.5     # Overlap between segments
SPEECH_SAMPLE_RATE = 22050       # Audio sample rate

# Fusion settings
FACE_WEIGHT = 0.5    # Weight for face emotion in fusion
SPEECH_WEIGHT = 0.5  # Weight for speech emotion in fusion

# Emotion labels (must match training)
FACE_EMOTIONS = ['angry', 'disgust', 'fear', 'happy', 'neutral', 'sad', 'surprise']
SPEECH_EMOTIONS = ['angry', 'calm', 'disgust', 'fearful', 'happy', 'neutral', 'sad', 'surprised']

# Unified emotion mapping (map both modalities to common labels)
UNIFIED_EMOTIONS = {
    'angry': 'angry',
    'calm': 'calm',
    'disgust': 'disgust',
    'fear': 'fearful',
    'fearful': 'fearful',
    'happy': 'happy',
    'neutral': 'neutral',
    'sad': 'sad',
    'surprise': 'surprised',
    'surprised': 'surprised'
}

# Interview performance metrics
POSITIVE_EMOTIONS = ['happy', 'calm', 'neutral']
NEGATIVE_EMOTIONS = ['angry', 'fearful', 'sad', 'disgust']
NERVOUS_INDICATORS = ['fearful', 'surprised', 'sad']
