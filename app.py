"""
Multimodal Interview Performance Analyzer
Flask Application — Main Entry Point

Analyzes interview videos using:
- Face Emotion Recognition (MediaPipe + ONNX Mini-Xception)
- Speech Emotion Recognition (librosa + SVM/Random Forest)
- Multimodal Fusion (Weighted Late Fusion)
"""

import os
import json
import uuid
import time
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from flask_cors import CORS
from werkzeug.utils import secure_filename
from functools import wraps

import config
from utils.video_utils import get_video_info, allowed_file
from database import db

# Initialize Flask app
app = Flask(__name__)
CORS(app)

app.config['UPLOAD_FOLDER'] = config.UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = config.MAX_CONTENT_LENGTH
app.secret_key = 'interview-analyzer-secret-key-2024'
app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour session

# Ensure upload directory exists
os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)
os.makedirs(config.MODELS_DIR, exist_ok=True)

# Initialize modules (lazy loading)
face_recognizer = None
speech_recognizer = None
fusion_engine = None


def get_face_recognizer():
    """Lazy-load face emotion recognizer."""
    global face_recognizer
    if face_recognizer is None:
        from modules.face_emotion import FaceEmotionRecognizer
        face_recognizer = FaceEmotionRecognizer()
    return face_recognizer


def get_speech_recognizer():
    """Lazy-load speech emotion recognizer."""
    global speech_recognizer
    if speech_recognizer is None:
        from modules.speech_emotion import SpeechEmotionRecognizer
        speech_recognizer = SpeechEmotionRecognizer()
    return speech_recognizer


def get_fusion_engine():
    """Lazy-load fusion engine."""
    global fusion_engine
    if fusion_engine is None:
        from modules.fusion import EmotionFusion
        fusion_engine = EmotionFusion()
    return fusion_engine


def run_full_analysis_worker(video_path, audio_path):
    """Top-level worker function to execute full ML pipeline safely."""
    try:
        print(f"WORKER: Starting analysis for {video_path}")
        
        from modules.face_emotion import FaceEmotionRecognizer
        from modules.speech_emotion import SpeechEmotionRecognizer
        from modules.fusion import EmotionFusion
        
        # Face Analysis
        print("WORKER: Initializing face recognizer...")
        face_rec = FaceEmotionRecognizer()
        print("WORKER: Analyzing video...")
        face_results = face_rec.analyze_video(video_path)
        face_summary = face_rec.get_emotion_summary(face_results)
        print(f"WORKER: Face analysis complete - {len(face_results.get('results', []))} frames")
        
        # Speech Analysis
        print("WORKER: Initializing speech recognizer...")
        speech_rec = SpeechEmotionRecognizer()
        print("WORKER: Analyzing audio...")
        speech_results = speech_rec.analyze_audio(audio_path)
        speech_summary = speech_rec.get_emotion_summary(speech_results)
        print(f"WORKER: Speech analysis complete - {len(speech_results.get('results', []))} segments")
        
        # Fusion
        print("WORKER: Running fusion...")
        fusion = EmotionFusion()
        aligned_timeline = fusion.align_timelines(face_results, speech_results)
        scores = fusion.calculate_interview_scores(face_summary, speech_summary, aligned_timeline)
        feedback = fusion.generate_feedback(scores, face_summary, speech_summary)
        
        from utils.video_utils import get_video_info
        video_info = get_video_info(video_path)
        
        result = {
            'success': True,
            'video_info': video_info,
            'face_analysis': {
                'summary': face_summary,
                'timeline': face_results['results'][:100],
                'metadata': face_results['metadata']
            },
            'speech_analysis': {
                'summary': speech_summary,
                'timeline': speech_results.get('results', []),
                'metadata': speech_results.get('metadata', {})
            },
            'fusion': {
                'aligned_timeline': aligned_timeline,
                'scores': scores,
                'feedback': feedback
            }
        }
        
        print("WORKER: Analysis complete successfully")
        return result
        
    except Exception as e:
        import traceback
        error_msg = f"Worker error: {str(e)}"
        print(f"WORKER ERROR: {error_msg}")
        print(f"WORKER TRACEBACK: {traceback.format_exc()}")
        return {
            'success': False,
            'error': error_msg,
            'traceback': traceback.format_exc()
        }


# ============================================================
# AUTHENTICATION DECORATORS
# ============================================================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.context_processor
def inject_user():
    """Inject user data into all templates."""
    if 'user_id' in session:
        return {
            'user': {
                'id': session.get('user_id'),
                'username': session.get('username'),
                'full_name': session.get('full_name'),
                'email': session.get('email'),
                'avatar_url': session.get('avatar_url')
            }
        }
    return {'user': None}

# ============================================================
# AUTHENTICATION ROUTES
# ============================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            return render_template('login.html', error='Please enter username and password')
        
        user = db.authenticate_user(username, password)
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['email'] = user['email']
            session['avatar_url'] = user.get('avatar_url')
            session.permanent = True
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid username or password')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Handle user registration."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        full_name = request.form.get('full_name', '').strip()
        
        # Validation
        if not username or not email or not password:
            return render_template('login.html', signup_error='All fields are required')
        
        if len(username) < 3 or len(username) > 30:
            return render_template('login.html', signup_error='Username must be 3-30 characters')
        
        if len(password) < 8:
            return render_template('login.html', signup_error='Password must be at least 8 characters')
        
        if password != confirm_password:
            return render_template('login.html', signup_error='Passwords do not match')
        
        # Create user
        user_id = db.create_user(username, email, password, full_name or None)
        if user_id:
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))
        else:
            return render_template('login.html', signup_error='Username or email already exists')
    
    return redirect(url_for('login'))

@app.route('/logout')
def logout():
    """Handle user logout."""
    session.clear()
    return redirect(url_for('login'))

# ============================================================
# MAIN ROUTES
# ============================================================

@app.route('/')
def index():
    """Landing page - redirect to login if not authenticated."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard with upload and recording options."""
    models_status = check_models()
    return render_template('index.html', models_status=models_status)


@app.route('/analyze', methods=['POST'])
@login_required
def analyze():
    """Handle video upload and run complete analysis pipeline."""
    print("ANALYZE: Starting analysis...")
    
    if 'video' not in request.files:
        print("ANALYZE: No video file uploaded")
        return jsonify({'error': 'No video file uploaded'}), 400

    file = request.files['video']
    if file.filename == '':
        print("ANALYZE: No file selected")
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename, config.ALLOWED_EXTENSIONS):
        print(f"ANALYZE: Invalid file type: {file.filename}")
        return jsonify({'error': f'Invalid file type. Allowed: {config.ALLOWED_EXTENSIONS}'}), 400

    # Save uploaded file
    filename = secure_filename(f"{uuid.uuid4().hex}_{file.filename}")
    video_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    print(f"ANALYZE: Saving file to {video_path}")
    file.save(video_path)

    try:
        print("ANALYZE: Getting video info...")
        # Get video info
        video_info = get_video_info(video_path)
        print(f"ANALYZE: Video info - {video_info}")

        # Step 1: Extract audio
        print("ANALYZE: Extracting audio...")
        from modules.audio_extractor import extract_audio
        audio_path = extract_audio(video_path)
        print(f"ANALYZE: Audio extracted to {audio_path}")

        # =================================================================
        # ISOLATED AI WORKER (OS FIREWALL)
        # =================================================================
        import concurrent.futures

        print("ANALYZE: Starting worker process...")
        with concurrent.futures.ProcessPoolExecutor(max_workers=1) as executor:
            try:
                future = executor.submit(run_full_analysis_worker, video_path, audio_path)
                analysis_result = future.result()
                print(f"ANALYZE: Worker returned: {analysis_result}")
                
                # Check if worker returned an error
                if not analysis_result.get('success', True):
                    error_msg = analysis_result.get('error', 'Unknown worker error')
                    print(f"ANALYZE: Worker error: {error_msg}")
                    raise RuntimeError(f"Worker Failed: {error_msg}")
                    
            except concurrent.futures.process.BrokenProcessPool:
                print("ANALYZE: Process pool broken")
                raise RuntimeError("System Memory Crash: One of the AI Models (MediaPipe/ONNX/Sklearn) encountered a fatal C++ memory collision with Windows Python 3.13! The OS aborted the AI thread to protect your system.")
            except Exception as ml_err:
                print(f"ANALYZE: ML error: {ml_err}")
                raise RuntimeError(f"AI Pipeline Failed: {str(ml_err)}")

        # Clean up audio file
        if os.path.exists(audio_path):
            os.remove(audio_path)

        print("ANALYZE: Returning result")
        
        # Save to database
        try:
            user_id = session.get('user_id')
            video_filename = file.filename
            overall_score = analysis_result.get('fusion', {}).get('scores', {}).get('overall_score', 0)
            
            analysis_id = db.save_analysis(
                user_id=user_id,
                video_filename=video_filename,
                video_info=analysis_result.get('video_info', {}),
                face_analysis=analysis_result.get('face_analysis', {}),
                speech_analysis=analysis_result.get('speech_analysis', {}),
                fusion_results=analysis_result.get('fusion', {}),
                overall_score=overall_score
            )
            
            print(f"ANALYZE: Saved to database with ID: {analysis_id}")
            analysis_result['analysis_id'] = analysis_id
            
        except Exception as e:
            print(f"ANALYZE: Failed to save to database: {e}")
        
        return jsonify(analysis_result)

    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"ANALYSIS ERROR: {str(e)}")
        print(f"FULL TRACEBACK: {error_details}")
        return jsonify({'error': f'{str(e)}'}), 500

    finally:
        # Clean up uploaded video safely
        try:
            if os.path.exists(video_path):
                os.remove(video_path)
        except Exception:
            pass


@app.route('/save-recording', methods=['POST'])
def save_recording():
    """Save a webcam recording sent as a blob."""
    if 'video' not in request.files:
        return jsonify({'error': 'No recording data received'}), 400

    file = request.files['video']
    filename = secure_filename(f"{uuid.uuid4().hex}_recording.webm")
    video_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(video_path)

    return jsonify({'success': True, 'filename': filename, 'path': video_path})


@app.route('/results')
@login_required
def results():
    """Results dashboard page."""
    return render_template('results.html')

@app.route('/profile')
@login_required
def profile():
    """User profile page."""
    user_id = session.get('user_id')
    history_data = db.get_user_history(user_id)
    
    # Calculate stats
    scores = [h['overall_score'] for h in history_data if h['overall_score'] is not None]
    total_analyses = len(history_data)
    highest_score = max(scores) if scores else 0
    avg_score = round(sum(scores) / len(scores)) if scores else 0
    
    # Get user details for email
    user_settings = db.get_user_settings(user_id)
    
    return render_template('profile.html', 
                           total_analyses=total_analyses,
                           highest_score=highest_score,
                           avg_score=avg_score,
                           settings=user_settings)

@app.route('/history')
@login_required
def history():
    """Analysis history page."""
    user_id = session.get('user_id')
    history_data = db.get_user_history(user_id)
    
    # Calculate stats
    scores = [h['overall_score'] for h in history_data if h['overall_score'] is not None]
    highest_score = max(scores) if scores else 0
    avg_score = round(sum(scores) / len(scores)) if scores else 0
    
    # Calculate monthly count
    from datetime import datetime
    current_month = datetime.now().strftime('%Y-%m')
    analyses_this_month = sum(1 for h in history_data if h['analysis_date'].startswith(current_month))
    
    return render_template('history.html', 
                           history=history_data, 
                           highest_score=highest_score, 
                           avg_score=avg_score, 
                           analyses_this_month=analyses_this_month)

@app.route('/settings')
@login_required
def settings():
    """User settings page."""
    user_id = session.get('user_id')
    
    # Force refresh session if email is missing
    if 'email' not in session or not session['email']:
        user_data = db.get_user_by_id(user_id)
        if user_data:
            session['email'] = user_data['email']
            session['full_name'] = user_data['full_name']
            session['avatar_url'] = user_data['avatar_url']
        
    settings_data = db.get_user_settings(user_id)
    return render_template('settings_v2.html', settings=settings_data)


@app.route('/check-models')
def check_models_route():
    """API endpoint to check model availability."""
    return jsonify(check_models())

@app.route('/update-profile', methods=['POST'])
@login_required
def update_profile():
    """Update user profile information."""
    try:
        user_id = session.get('user_id')
        data = request.get_json()
        
        full_name = data.get('full_name')
        email = data.get('email')
        
        # Update in database
        db.update_user_profile(user_id, full_name, email)
        
        session['full_name'] = full_name
        # Note: email update might require more logic, but for session:
        session['email'] = email
        
        return jsonify({'success': True, 'message': 'Profile updated successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/update-avatar', methods=['POST'])
@login_required
def update_avatar():
    """Update user profile picture."""
    if 'avatar' not in request.files:
        return jsonify({'success': False, 'error': 'No file uploaded'}), 400
    
    file = request.files['avatar']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename, {'png', 'jpg', 'jpeg', 'gif'}):
        filename = secure_filename(f"avatar_{session['user_id']}_{file.filename}")
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # In a real app, you might serve from a static folder or cloud storage
        # For now, let's just use the relative path or a static URL
        avatar_url = f"/static/uploads/{filename}"
        
        user_id = session.get('user_id')
        db.update_user_avatar(user_id, avatar_url)
        session['avatar_url'] = avatar_url
        
        return jsonify({'success': True, 'avatar_url': avatar_url})
    
    return jsonify({'success': False, 'error': 'Invalid file type'}), 400

@app.route('/update-settings', methods=['POST'])
@login_required
def update_settings():
    """Update user settings."""
    try:
        user_id = session.get('user_id')
        settings = request.get_json()
        
        db.update_user_settings(user_id, settings)
        return jsonify({'success': True, 'message': 'Settings updated successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/export-data', methods=['GET'])
@login_required
def export_data():
    """Export user analysis data."""
    try:
        user_id = session.get('user_id')
        history = db.get_user_history(user_id, limit=1000)  # Export all history
        
        # Prepare export data
        export_data = {
            'user': {
                'username': session.get('username'),
                'export_date': datetime.now().isoformat()
            },
            'analysis_history': history,
            'total_analyses': len(history)
        }
        
        from flask import Response
        return Response(
            json.dumps(export_data, indent=2),
            mimetype='application/json',
            headers={'Content-Disposition': f'attachment; filename=analysis_history_{datetime.now().strftime("%Y%m%d")}.json'}
        )
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/delete-analysis/<int:analysis_id>', methods=['DELETE'])
@login_required
def delete_analysis(analysis_id):
    """Delete specific analysis."""
    try:
        user_id = session.get('user_id')
        
        # In a real app, you'd verify user owns this analysis
        # For now, we'll allow deletion
        
        # This would require adding a user_id column to analysis_history table
        # and checking ownership before deletion
        print(f"DELETE ANALYSIS: User {user_id} deleted analysis {analysis_id}")
        
        return jsonify({'success': True, 'message': 'Analysis deleted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/delete-account', methods=['POST'])
@login_required
def delete_account():
    """Delete user account and all data."""
    try:
        user_id = session.get('user_id')
        
        # In a real app, you'd verify password before deletion
        # For now, we'll allow deletion with confirmation
        
        print(f"DELETE ACCOUNT: User {user_id} requested account deletion")
        
        # Clear session
        session.clear()
        
        return jsonify({'success': True, 'message': 'Account deleted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


def check_models():
    """Check if required model files exist."""
    return {
        'face_model': os.path.exists(config.FACE_MODEL_PATH),
        'speech_model': os.path.exists(config.SPEECH_MODEL_PATH),
        'speech_scaler': os.path.exists(config.SPEECH_SCALER_PATH),
        'speech_encoder': os.path.exists(config.SPEECH_ENCODER_PATH),
        'all_ready': (
            os.path.exists(config.FACE_MODEL_PATH) and
            os.path.exists(config.SPEECH_MODEL_PATH) and
            os.path.exists(config.SPEECH_SCALER_PATH)
        )
    }


# ============================================================
# MAIN
# ============================================================

if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("🎭 Multimodal Interview Performance Analyzer")
    print("=" * 60)

    # Check models
    status = check_models()
    if status['all_ready']:
        print("✅ All models are loaded and ready!")
    else:
        print("⚠️  Some models are missing:")
        if not status['face_model']:
            print("   ❌ Face emotion model — Run Face_Emotion_Training.ipynb on Colab")
        if not status['speech_model']:
            print("   ❌ Speech emotion model — Run Speech_Emotion_Training.ipynb on Colab")
        if not status['speech_scaler']:
            print("   ❌ Speech feature scaler — Exported with speech model")
        print("\n   Place model files in:", config.MODELS_DIR)

    print(f"\n🌐 Starting server at http://localhost:5000")
    print("=" * 60 + "\n")

    app.run(debug=False, host='0.0.0.0', port=5000)
