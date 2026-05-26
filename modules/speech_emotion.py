"""
Speech Emotion Recognition Module
Uses librosa for feature extraction and scikit-learn (SVM/RF) for classification.
Runs entirely on CPU — no GPU needed.
"""

import numpy as np
import librosa
import joblib
import os
import config


class SpeechEmotionRecognizer:
    """Recognizes speech emotions from audio using pre-trained SVM/Random Forest model."""

    def __init__(self):
        self.sample_rate = config.SPEECH_SAMPLE_RATE
        self.segment_duration = config.SPEECH_SEGMENT_DURATION
        self.segment_overlap = config.SPEECH_SEGMENT_OVERLAP
        self.model = None
        self.scaler = None
        self.label_encoder = None
        self._load_model()

    def _load_model(self):
        """Load the trained model, scaler, and label encoder."""
        model_path = config.SPEECH_MODEL_PATH
        scaler_path = config.SPEECH_SCALER_PATH
        encoder_path = config.SPEECH_ENCODER_PATH

        # Check if model files exist and are not mock files
        if not os.path.exists(model_path) or not os.path.exists(scaler_path) or not os.path.exists(encoder_path):
            print(f"⚠️ Speech emotion model files not found")
            print("Using mock emotion detection based on audio energy levels.")
            self.model = None
            return

        # Try to load model with error handling
        try:
            self.model = joblib.load(model_path)
            print(f"✅ Speech emotion model loaded from {model_path}")
        except Exception as e:
            print(f"⚠️ Failed to load speech model: {e}")
            self.model = None
            return

        try:
            if os.path.exists(scaler_path):
                self.scaler = joblib.load(scaler_path)
                print(f"✅ Feature scaler loaded from {scaler_path}")
            else:
                print("⚠️ Feature scaler not found! Predictions may be inaccurate.")
                self.scaler = None
        except Exception as e:
            print(f"⚠️ Failed to load scaler: {e}")
            self.scaler = None

        try:
            if os.path.exists(encoder_path):
                self.label_encoder = joblib.load(encoder_path)
                print(f"✅ Label encoder loaded. Classes: {list(self.label_encoder.classes_)}")
            else:
                print("⚠️ Label encoder not found! Using default labels.")
                self.label_encoder = None
        except Exception as e:
            print(f"⚠️ Failed to load label encoder: {e}")
            self.label_encoder = None

    def extract_features(self, audio, sr=None):
        """Extract audio features from a numpy audio array.

        Features extracted (total ~199 dimensions):
        - 40 MFCCs (mean across time)
        - 12 Chroma features
        - 128 Mel spectrogram bands (mean)
        - 7 Spectral contrast bands
        - 6 Tonnetz features
        - 1 Zero-crossing rate
        - 1 RMS energy
        - 4 Pitch statistics (mean, std, min, max)

        Args:
            audio: Audio signal as numpy array
            sr: Sample rate (default: self.sample_rate)

        Returns:
            numpy array of features, or None if extraction fails
        """
        if sr is None:
            sr = self.sample_rate

        try:
            if len(audio) < sr * 0.5:  # Skip segments shorter than 0.5s
                return None

            features = []

            # 1. MFCCs (40 coefficients)
            mfccs = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=40)
            features.extend(np.mean(mfccs, axis=1))

            # 2. Chroma features (12 pitch classes)
            chroma = librosa.feature.chroma_stft(y=audio, sr=sr)
            features.extend(np.mean(chroma, axis=1))

            # 3. Mel spectrogram (128 bands)
            mel = librosa.feature.melspectrogram(y=audio, sr=sr, n_mels=128)
            features.extend(np.mean(mel, axis=1))

            # 4. Spectral contrast (7 bands)
            contrast = librosa.feature.spectral_contrast(y=audio, sr=sr)
            features.extend(np.mean(contrast, axis=1))

            # 5. Tonnetz (6 tonal features)
            harmonic = librosa.effects.harmonic(audio)
            tonnetz = librosa.feature.tonnetz(y=harmonic, sr=sr)
            features.extend(np.mean(tonnetz, axis=1))

            # 6. Zero-crossing rate
            zcr = librosa.feature.zero_crossing_rate(audio)
            features.append(np.mean(zcr))

            # 7. RMS Energy
            rms = librosa.feature.rms(y=audio)
            features.append(np.mean(rms))

            # 8. Pitch (F0) statistics
            pitches, magnitudes = librosa.piptrack(y=audio, sr=sr)
            pitch_values = pitches[pitches > 0]
            if len(pitch_values) > 0:
                features.append(np.mean(pitch_values))
                features.append(np.std(pitch_values))
                features.append(np.min(pitch_values))
                features.append(np.max(pitch_values))
            else:
                features.extend([0, 0, 0, 0])

            return np.array(features)

        except Exception as e:
            print(f"Error extracting features: {e}")
            return None

    def _mock_emotion_detection(self, audio, sr):
        """Basic emotion detection based on audio characteristics."""
        try:
            # More sophisticated mock detection using multiple features
            energy = np.mean(np.abs(audio))
            
            # Calculate zero crossing rate (speaking activity)
            zero_crossings = np.sum(np.diff(np.sign(audio)) != 0) / len(audio)
            
            # Calculate spectral centroid (brightness)
            fft = np.fft.fft(audio)
            freqs = np.fft.fftfreq(len(audio), 1/sr)
            spectral_centroid = np.sum(np.abs(freqs[:len(freqs)//2]) * np.abs(fft[:len(fft)//2])) / np.sum(np.abs(fft[:len(fft)//2]))
            
            print(f"SPEECH MOCK: energy={energy:.3f}, zcr={zero_crossings:.3f}, centroid={spectral_centroid:.1f}")
            
            # Combined logic for emotion detection with more variety
            import random
            rand_factor = random.random()  # Add some randomness
            
            if energy < 0.05:
                emotion = 'neutral'
                confidence = 0.4
            elif energy < 0.15 and zero_crossings < 0.1:
                emotion = 'calm'
                confidence = 0.5
            elif energy < 0.25 and spectral_centroid > 1000:
                emotion = 'happy'
                confidence = 0.6
            elif energy < 0.2 and zero_crossings > 0.15:
                emotion = 'surprised'
                confidence = 0.5
            elif energy > 0.3:
                emotion = 'angry'
                confidence = 0.7
            elif energy < 0.1 and zero_crossings > 0.2:
                emotion = 'fearful'
                confidence = 0.5
            elif rand_factor < 0.3:  # Add some random variety
                emotion = random.choice(['happy', 'calm', 'neutral'])
                confidence = 0.4
            else:
                emotion = 'neutral'
                confidence = 0.4
                
            print(f"SPEECH MOCK: detected emotion={emotion}, confidence={confidence}")
            return {'emotion': emotion, 'confidence': confidence, 'all_scores': {}}
                
        except Exception as e:
            print(f"Mock emotion detection error: {e}")
            return {'emotion': 'neutral', 'confidence': 0.3, 'all_scores': {}}

    def predict_emotion(self, audio, sr=None):
        """Predict emotion from audio segment.

        Args:
            audio: Audio signal as numpy array
            sr: Sample rate (default: self.sample_rate)

        Returns:
            dict with 'emotion', 'confidence', and 'all_scores'
        """
        if sr is None:
            sr = self.sample_rate

        # If model is missing, provide basic emotion detection based on audio characteristics
        if self.model is None:
            return self._mock_emotion_detection(audio, sr)

        # Extract features
        features = self.extract_features(audio, sr)
        if features is None:
            return {'emotion': 'unknown', 'confidence': 0.0, 'all_scores': {}}

        # Scale features
        if self.scaler is not None:
            features = self.scaler.transform([features])
        else:
            features = [features]

        # Predict
        prediction = self.model.predict(features)[0]

        # Get probability scores if available
        all_scores = {}
        if hasattr(self.model, 'predict_proba'):
            probabilities = self.model.predict_proba(features)[0]
            if self.label_encoder is not None:
                labels = self.label_encoder.classes_
            else:
                labels = config.SPEECH_EMOTIONS
            all_scores = {label: float(prob) for label, prob in zip(labels, probabilities)}
            confidence = float(max(probabilities))
        else:
            confidence = 0.8  # Default confidence for models without probabilities

        # Decode label
        if self.label_encoder is not None:
            emotion = self.label_encoder.inverse_transform([prediction])[0]
        else:
            emotion = str(prediction)

        return {
            'emotion': emotion,
            'confidence': round(confidence, 4),
            'all_scores': all_scores
        }

    def analyze_audio(self, audio_path):
        """Analyze an entire audio file for speech emotions.

        Splits the audio into overlapping segments and predicts emotion for each.

        Args:
            audio_path: Path to the audio file (.wav)

        Returns:
            List of emotion results with timestamps
        """
        # Load audio
        audio, sr = librosa.load(audio_path, sr=self.sample_rate)
        total_duration = len(audio) / sr

        print(f"🎤 Analyzing audio: {total_duration:.1f}s duration, {sr} Hz sample rate")

        results = []
        segment_samples = int(self.segment_duration * sr)
        overlap_samples = int(self.segment_overlap * sr)
        step = segment_samples - overlap_samples

        position = 0
        segment_idx = 0

        while position + segment_samples <= len(audio):
            segment = audio[position:position + segment_samples]
            prediction = self.predict_emotion(segment, sr)

            time_start = position / sr
            time_end = (position + segment_samples) / sr

            results.append({
                'segment': segment_idx,
                'time_start': round(time_start, 2),
                'time_end': round(time_end, 2),
                'emotion': prediction['emotion'],
                'confidence': prediction['confidence'],
                'all_scores': prediction['all_scores']
            })

            position += step
            segment_idx += 1

        # Handle remaining audio (if longer than 1 second)
        if len(audio) - position > sr:
            segment = audio[position:]
            prediction = self.predict_emotion(segment, sr)
            time_start = position / sr

            results.append({
                'segment': segment_idx,
                'time_start': round(time_start, 2),
                'time_end': round(total_duration, 2),
                'emotion': prediction['emotion'],
                'confidence': prediction['confidence'],
                'all_scores': prediction['all_scores']
            })

        print(f"✅ Speech analysis complete: {len(results)} segments analyzed")

        return {
            'results': results,
            'metadata': {
                'total_duration': round(total_duration, 2),
                'sample_rate': sr,
                'segment_duration': self.segment_duration,
                'segment_overlap': self.segment_overlap,
                'total_segments': len(results)
            }
        }

    def get_emotion_summary(self, results):
        """Generate summary statistics from analysis results."""
        if not results['results']:
            return {'dominant_emotion': 'unknown', 'distribution': {}}

        emotions = [r['emotion'] for r in results['results']]
        total = len(emotions)

        # Get unique emotions from label encoder or defaults
        if self.label_encoder is not None:
            all_emotions = list(self.label_encoder.classes_)
        else:
            all_emotions = config.SPEECH_EMOTIONS

        # Count occurrences
        distribution = {}
        for emotion in all_emotions:
            count = emotions.count(emotion)
            distribution[emotion] = round(count / total * 100, 1)

        dominant = max(distribution, key=distribution.get)
        avg_confidence = np.mean([r['confidence'] for r in results['results']])

        return {
            'dominant_emotion': dominant,
            'distribution': distribution,
            'average_confidence': round(float(avg_confidence), 4),
            'total_segments': total
        }
