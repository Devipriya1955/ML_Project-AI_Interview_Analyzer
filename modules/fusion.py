"""
Multimodal Fusion Module
Combines facial and speech emotion results using weighted late fusion.
Generates interview performance scores and actionable feedback.
"""

import numpy as np
import config


class EmotionFusion:
    """Fuses face and speech emotion results into unified interview metrics."""

    def __init__(self, face_weight=None, speech_weight=None):
        self.face_weight = face_weight or config.FACE_WEIGHT
        self.speech_weight = speech_weight or config.SPEECH_WEIGHT

    def align_timelines(self, face_results, speech_results):
        """Align face and speech results to common time intervals.

        Creates 5-second windows and maps both modality results into them.

        Args:
            face_results: Output from FaceEmotionRecognizer.analyze_video()
            speech_results: Output from SpeechEmotionRecognizer.analyze_audio()

        Returns:
            List of aligned time-window results
        """
        face_data = face_results.get('results', [])
        speech_data = speech_results.get('results', [])

        if not face_data and not speech_data:
            return []

        # Determine total duration
        face_duration = face_results.get('metadata', {}).get('duration', 0)
        speech_duration = speech_results.get('metadata', {}).get('total_duration', 0)
        total_duration = max(face_duration, speech_duration)

        if total_duration == 0:
            return []

        # Create 5-second windows
        window_size = 5.0
        aligned = []

        t = 0
        while t < total_duration:
            window_end = min(t + window_size, total_duration)

            # Get face emotions in this window
            window_face = [
                r for r in face_data
                if t <= r['timestamp'] < window_end
            ]

            # Get speech emotions in this window
            window_speech = [
                r for r in speech_data
                if t <= r.get('time_start', 0) < window_end
            ]

            # Aggregate face emotions in this window
            face_emotion = self._aggregate_emotions(window_face, 'emotion')
            speech_emotion = self._aggregate_emotions(window_speech, 'emotion')

            # Fuse
            fused_emotion = self._fuse_emotions(face_emotion, speech_emotion)

            aligned.append({
                'time_start': round(t, 2),
                'time_end': round(window_end, 2),
                'face_emotion': face_emotion,
                'speech_emotion': speech_emotion,
                'fused_emotion': fused_emotion
            })

            t += window_size

        return aligned

    def _aggregate_emotions(self, items, key='emotion'):
        """Find the most frequent emotion in a list of results."""
        if not items:
            return {'emotion': 'unknown', 'confidence': 0.0}

        emotions = [item[key] for item in items]
        # Find mode
        from collections import Counter
        counter = Counter(emotions)
        dominant = counter.most_common(1)[0][0]
        frequency = counter.most_common(1)[0][1] / len(emotions)

        avg_conf = np.mean([item.get('confidence', 0.5) for item in items])

        return {
            'emotion': dominant,
            'confidence': round(float(avg_conf), 4),
            'frequency': round(frequency, 4)
        }

    def _fuse_emotions(self, face_emotion, speech_emotion):
        """Fuse face and speech emotions using weighted voting."""
        # Map to unified labels
        face_label = config.UNIFIED_EMOTIONS.get(
            face_emotion['emotion'], face_emotion['emotion']
        )
        speech_label = config.UNIFIED_EMOTIONS.get(
            speech_emotion['emotion'], speech_emotion['emotion']
        )

        face_conf = face_emotion['confidence'] * self.face_weight
        speech_conf = speech_emotion['confidence'] * self.speech_weight

        # If both agree, boost confidence
        if face_label == speech_label:
            return {
                'emotion': face_label,
                'confidence': round(min(face_conf + speech_conf, 1.0), 4),
                'agreement': True
            }

        # If they disagree, pick the one with higher weighted confidence
        if face_conf >= speech_conf:
            return {
                'emotion': face_label,
                'confidence': round(face_conf, 4),
                'agreement': False,
                'alternative': speech_label
            }
        else:
            return {
                'emotion': speech_label,
                'confidence': round(speech_conf, 4),
                'agreement': False,
                'alternative': face_label
            }

    def calculate_interview_scores(self, face_summary, speech_summary, aligned_timeline):
        """Calculate comprehensive interview performance scores.

        Returns scores from 0-100 for:
        - confidence_score: How confident the candidate appears
        - nervousness_index: How nervous the candidate seems
        - engagement_score: How emotionally engaged/expressive
        - emotional_stability: How consistent emotions are over time
        - overall_score: Weighted combination of all scores
        """
        scores = {}

        # Combine distributions
        face_dist = face_summary.get('distribution', {})
        speech_dist = speech_summary.get('distribution', {})

        # Merge distributions with weights
        all_emotions = set(list(face_dist.keys()) + list(speech_dist.keys()))
        merged_dist = {}
        for emotion in all_emotions:
            unified = config.UNIFIED_EMOTIONS.get(emotion, emotion)
            face_val = face_dist.get(emotion, 0) * self.face_weight
            speech_val = speech_dist.get(emotion, 0) * self.speech_weight
            merged_dist[unified] = merged_dist.get(unified, 0) + face_val + speech_val

        # --- Confidence Score (0-100) ---
        positive_pct = sum(merged_dist.get(e, 0) for e in config.POSITIVE_EMOTIONS)
        negative_pct = sum(merged_dist.get(e, 0) for e in config.NEGATIVE_EMOTIONS)
        scores['confidence_score'] = round(
            min(max((positive_pct / max(positive_pct + negative_pct, 1)) * 100, 0), 100)
        )

        # --- Nervousness Index (0-100) --- higher = more nervous
        nervous_pct = sum(merged_dist.get(e, 0) for e in config.NERVOUS_INDICATORS)
        total_pct = sum(merged_dist.values()) or 1
        scores['nervousness_index'] = round(
            min(max((nervous_pct / total_pct) * 100, 0), 100)
        )

        # --- Engagement Score (0-100) ---
        # Based on emotional variety and expressiveness
        non_neutral = 100 - merged_dist.get('neutral', 0)
        emotion_variety = len([v for v in merged_dist.values() if v > 5])
        scores['engagement_score'] = round(
            min(max(non_neutral * 0.6 + emotion_variety * 8, 0), 100)
        )

        # --- Emotional Stability (0-100) --- higher = more stable
        if aligned_timeline:
            emotions_sequence = [
                w['fused_emotion']['emotion'] for w in aligned_timeline
                if w['fused_emotion']['emotion'] != 'unknown'
            ]
            if len(emotions_sequence) > 1:
                # Count transitions (changes between consecutive emotions)
                transitions = sum(
                    1 for i in range(1, len(emotions_sequence))
                    if emotions_sequence[i] != emotions_sequence[i-1]
                )
                transition_rate = transitions / (len(emotions_sequence) - 1)
                scores['emotional_stability'] = round(
                    max((1 - transition_rate) * 100, 0)
                )
            else:
                scores['emotional_stability'] = 80
        else:
            scores['emotional_stability'] = 50

        # --- Overall Score (weighted) ---
        scores['overall_score'] = round(
            scores['confidence_score'] * 0.35 +
            (100 - scores['nervousness_index']) * 0.25 +
            scores['engagement_score'] * 0.2 +
            scores['emotional_stability'] * 0.2
        )

        return scores

    def generate_feedback(self, scores, face_summary, speech_summary):
        """Generate actionable text feedback based on scores.

        Returns:
            dict with 'strengths', 'improvements', and 'tips'
        """
        feedback = {
            'strengths': [],
            'improvements': [],
            'tips': []
        }

        # Confidence feedback
        if scores['confidence_score'] >= 70:
            feedback['strengths'].append(
                "You appear confident and composed during the interview. "
                "Your positive emotional expressions convey self-assurance."
            )
        elif scores['confidence_score'] >= 40:
            feedback['improvements'].append(
                "Your confidence level is moderate. Try to maintain more "
                "positive expressions and steady eye contact."
            )
            feedback['tips'].append(
                "Practice power posing before interviews — stand tall with "
                "hands on hips for 2 minutes to boost confidence hormones."
            )
        else:
            feedback['improvements'].append(
                "Low confidence detected. You may be showing signs of "
                "self-doubt through your facial expressions and voice tone."
            )
            feedback['tips'].append(
                "Record yourself answering common interview questions and "
                "review the recordings to identify areas for improvement."
            )

        # Nervousness feedback
        if scores['nervousness_index'] <= 30:
            feedback['strengths'].append(
                "Excellent composure! You show minimal signs of nervousness, "
                "which makes you appear professional and reliable."
            )
        elif scores['nervousness_index'] <= 60:
            feedback['improvements'].append(
                "Moderate nervousness detected. Some anxiety is normal, but "
                "try to manage visible signs of stress."
            )
            feedback['tips'].append(
                "Use the 4-7-8 breathing technique before answering: "
                "Inhale 4 seconds, hold 7 seconds, exhale 8 seconds."
            )
        else:
            feedback['improvements'].append(
                "High nervousness detected. Your emotional expressions suggest "
                "significant anxiety which may impact interviewer perception."
            )
            feedback['tips'].append(
                "Practice mock interviews with friends or use this tool regularly. "
                "Familiarity with the interview setting reduces anxiety over time."
            )

        # Engagement feedback
        if scores['engagement_score'] >= 60:
            feedback['strengths'].append(
                "Good emotional engagement! Your expressions show you're "
                "actively involved in the conversation."
            )
        else:
            feedback['improvements'].append(
                "Low engagement detected. You may appear disinterested or "
                "emotionally flat. Show more enthusiasm when discussing topics."
            )
            feedback['tips'].append(
                "Smile naturally when greeting and discussing achievements. "
                "Use hand gestures to emphasize key points."
            )

        # Stability feedback
        if scores['emotional_stability'] >= 70:
            feedback['strengths'].append(
                "Your emotional state is consistent throughout the interview, "
                "projecting a stable and dependable personality."
            )
        else:
            feedback['improvements'].append(
                "Frequent emotional fluctuations detected. Try to maintain "
                "a more consistent emotional baseline."
            )

        # Overall summary
        overall = scores['overall_score']
        if overall >= 75:
            feedback['overall_summary'] = (
                "🌟 Excellent performance! You demonstrate strong interview skills "
                "with good emotional control and confidence."
            )
        elif overall >= 50:
            feedback['overall_summary'] = (
                "👍 Good performance with room for improvement. Focus on the areas "
                "highlighted above to elevate your interview skills."
            )
        else:
            feedback['overall_summary'] = (
                "📈 There are several areas for improvement. Regular practice and "
                "awareness of your emotional expressions will help significantly."
            )

        return feedback

    def full_analysis(self, face_results, speech_results):
        """Run the complete fusion and analysis pipeline.

        Args:
            face_results: Output from FaceEmotionRecognizer.analyze_video()
            speech_results: Output from SpeechEmotionRecognizer.analyze_audio()

        Returns:
            Complete analysis results dict
        """
        from modules.face_emotion import FaceEmotionRecognizer
        from modules.speech_emotion import SpeechEmotionRecognizer

        # Get summaries
        face_recognizer = FaceEmotionRecognizer.__new__(FaceEmotionRecognizer)
        face_recognizer.emotion_labels = config.FACE_EMOTIONS
        face_summary = face_recognizer.get_emotion_summary(face_results)

        speech_recognizer = SpeechEmotionRecognizer.__new__(SpeechEmotionRecognizer)
        speech_recognizer.label_encoder = None
        speech_summary = speech_recognizer.get_emotion_summary(speech_results)

        # Align timelines
        aligned = self.align_timelines(face_results, speech_results)

        # Calculate scores
        scores = self.calculate_interview_scores(face_summary, speech_summary, aligned)

        # Generate feedback
        feedback = self.generate_feedback(scores, face_summary, speech_summary)

        return {
            'face_summary': face_summary,
            'speech_summary': speech_summary,
            'aligned_timeline': aligned,
            'scores': scores,
            'feedback': feedback
        }
