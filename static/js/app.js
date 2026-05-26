/**
 * Interview Performance Analyzer — Main App JavaScript
 * Handles file upload, webcam recording, and analysis submission.
 */

document.addEventListener('DOMContentLoaded', () => {
    initModelStatus();
    initFileUpload();
    initWebcam();
    initParticles();
    initQuickActions();
});

// ============================================================
// Model Status Check
// ============================================================
async function initModelStatus() {
    try {
        const res = await fetch('/check-models');
        const status = await res.json();

        const faceDot = document.querySelector('#faceModelStatus .status-dot');
        const speechDot = document.querySelector('#speechModelStatus .status-dot');

        if (faceDot) {
            faceDot.classList.add(status.face_model ? 'ready' : 'missing');
        }
        if (speechDot) {
            speechDot.classList.add(status.speech_model ? 'ready' : 'missing');
        }
    } catch (e) {
        console.log('Could not check model status:', e);
    }
}

// ============================================================
// File Upload
// ============================================================
let selectedFile = null;

function initFileUpload() {
    const dropzone = document.getElementById('dropzone');
    const videoInput = document.getElementById('videoInput');
    const browseBtn = document.getElementById('browseBtn');
    const analyzeBtn = document.getElementById('analyzeBtn');
    const removeBtn = document.getElementById('removeFile');

    if (!dropzone) return;

    // Browse button
    browseBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        videoInput.value = ''; // Reset value to allow re-selection of same file
        videoInput.click();
    });

    // Dropzone click
    dropzone.addEventListener('click', () => {
        if (!selectedFile) {
            videoInput.value = '';
            videoInput.click();
        }
    });

    // File input change
    videoInput.addEventListener('change', (e) => {
        if (e.target.files[0]) {
            handleFileSelect(e.target.files[0]);
        }
    });

    // Drag and drop
    dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.classList.add('dragover');
    });

    dropzone.addEventListener('dragleave', () => {
        dropzone.classList.remove('dragover');
    });

    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
        if (e.dataTransfer.files[0]) {
            handleFileSelect(e.dataTransfer.files[0]);
        }
    });

    // Remove file
    removeBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        clearFileSelection();
    });

    // Analyze button
    analyzeBtn.addEventListener('click', () => {
        if (selectedFile) {
            uploadAndAnalyze(selectedFile);
        }
    });
}

function handleFileSelect(file) {
    // Validate file type (more relaxed check)
    const fileType = file.type || '';
    const fileName = file.name || '';
    const isVideo = fileType.startsWith('video/') || 
                    /\.(mp4|avi|mov|webm|mkv|wmv)$/i.test(fileName);
    
    if (!isVideo) {
        alert('Please select a valid video file (MP4, AVI, MOV, WebM, MKV)');
        return;
    }

    // Validate file size (200MB max)
    if (file.size > 200 * 1024 * 1024) {
        alert('File too large. Maximum size is 200MB.');
        return;
    }

    selectedFile = file;

    // Update UI
    document.getElementById('dropzoneContent').style.display = 'none';
    document.getElementById('fileSelected').style.display = 'flex';
    document.getElementById('fileName').textContent = file.name;
    document.getElementById('fileSize').textContent = formatFileSize(file.size);
    document.getElementById('analyzeBtn').disabled = false;
}

function clearFileSelection() {
    selectedFile = null;
    document.getElementById('videoInput').value = '';
    document.getElementById('dropzoneContent').style.display = 'flex';
    document.getElementById('fileSelected').style.display = 'none';
    document.getElementById('analyzeBtn').disabled = true;
}

function formatFileSize(bytes) {
    if (bytes >= 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    if (bytes >= 1024) return (bytes / 1024).toFixed(0) + ' KB';
    return bytes + ' B';
}

// ============================================================
// Upload and Analyze
// ============================================================
async function uploadAndAnalyze(file) {
    if (!file) return;

    const modal = document.getElementById('processingModal');
    const statusText = document.getElementById('processingStatus');
    const progressFill = document.getElementById('progressFill');

    modal.style.display = 'flex';
    document.body.style.overflow = 'hidden'; // Prevent background scrolling
    statusText.textContent = 'Uploading video and extracting audio...';
    progressFill.style.width = '10%';
    updateProcessingStep(1);

    const formData = new FormData();
    formData.append('video', file);

    try {
        // Start API call
        const response = await fetch('/analyze', {
            method: 'POST',
            body: formData
        });

        // Update progress while waiting for response
        statusText.textContent = 'Analyzing facial expressions (30-60 seconds)...';
        progressFill.style.width = '40%';
        updateProcessingStep(2);

        // Wait a bit to show progress
        await new Promise(resolve => setTimeout(resolve, 2000));

        statusText.textContent = 'Analyzing speech patterns (20-40 seconds)...';
        progressFill.style.width = '70%';
        updateProcessingStep(3);

        // Wait a bit more
        await new Promise(resolve => setTimeout(resolve, 1500));

        statusText.textContent = 'Fusing results and generating feedback...';
        progressFill.style.width = '90%';
        updateProcessingStep(4);

        if (!response.ok) {
            throw new Error('Analysis failed');
        }

        const result = await response.json();

        if (result.error) {
            throw new Error(result.error);
        }

        progressFill.style.width = '100%';
        statusText.textContent = 'Analysis complete!';

        // Store results and redirect
        sessionStorage.setItem('analysisResults', JSON.stringify(result));

        setTimeout(() => {
            window.location.href = '/results';
        }, 800);

    } catch (error) {
        modal.style.display = 'none';
        document.body.style.overflow = ''; // Restore scrolling
        console.error('Analysis error:', error);
        alert('Analysis failed: ' + (error.message || error));
    }
}

function updateProcessingStep(activeStep) {
    for (let i = 1; i <= 4; i++) {
        const step = document.getElementById(`step${i}`);
        if (!step) continue;
        step.classList.remove('active', 'done');
        if (i < activeStep) step.classList.add('done');
        if (i === activeStep) step.classList.add('active');
    }
}

// ============================================================
// Webcam Recording
// ============================================================
let mediaStream = null;
let mediaRecorder = null;
let recordedChunks = [];
let recordingTimer = null;
let recordingSeconds = 0;

function initWebcam() {
    const startBtn = document.getElementById('startWebcamBtn');
    const recordBtn = document.getElementById('recordBtn');
    const stopBtn = document.getElementById('stopRecordBtn');
    const analyzeRecBtn = document.getElementById('analyzeRecordingBtn');

    if (!startBtn) return;

    startBtn.addEventListener('click', startWebcam);
    recordBtn.addEventListener('click', startRecording);
    stopBtn.addEventListener('click', stopRecording);
    analyzeRecBtn.addEventListener('click', analyzeRecording);
}

async function startWebcam() {
    try {
        mediaStream = await navigator.mediaDevices.getUserMedia({
            video: { width: 1280, height: 720, facingMode: 'user' },
            audio: true
        });

        const preview = document.getElementById('webcamPreview');
        preview.srcObject = mediaStream;

        document.getElementById('webcamOverlay').style.display = 'none';
        document.getElementById('recordingControls').style.display = 'flex';

    } catch (err) {
        alert('Could not access camera/microphone. Please grant permission and try again.');
        console.error('Webcam error:', err);
    }
}

function startRecording() {
    recordedChunks = [];
    recordingSeconds = 0;

    const options = { mimeType: 'video/webm;codecs=vp9,opus' };

    try {
        mediaRecorder = new MediaRecorder(mediaStream, options);
    } catch (e) {
        mediaRecorder = new MediaRecorder(mediaStream);
    }

    mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) recordedChunks.push(e.data);
    };

    mediaRecorder.onstop = () => {
        clearInterval(recordingTimer);
    };

    mediaRecorder.start(1000); // Collect data every second

    // Update UI
    document.getElementById('recordBtn').style.display = 'none';
    document.getElementById('stopRecordBtn').style.display = 'inline-flex';

    // Start timer
    recordingTimer = setInterval(() => {
        recordingSeconds++;
        const mins = Math.floor(recordingSeconds / 60).toString().padStart(2, '0');
        const secs = (recordingSeconds % 60).toString().padStart(2, '0');
        document.getElementById('recordingTimer').textContent = `${mins}:${secs}`;
    }, 1000);
}

function stopRecording() {
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
        mediaRecorder.stop();
    }

    // Stop all tracks
    if (mediaStream) {
        mediaStream.getTracks().forEach(track => track.stop());
    }

    // Update UI
    document.getElementById('recordBtn').style.display = 'inline-flex';
    document.getElementById('stopRecordBtn').style.display = 'none';
    document.getElementById('analyzeRecordingBtn').disabled = false;

    // Show overlay again
    const overlay = document.getElementById('webcamOverlay');
    overlay.style.display = 'flex';
    overlay.innerHTML = '<div style="text-align:center;color:white;"><div style="font-size:48px;margin-bottom:12px;">✅</div><p>Recording saved! Click "Analyze Recording" below.</p></div>';
}

async function analyzeRecording() {
    if (recordedChunks.length === 0) {
        alert('No recording to analyze. Please record first.');
        return;
    }

    const blob = new Blob(recordedChunks, { type: 'video/webm' });
    const file = new File([blob], 'recording.webm', { type: 'video/webm' });

    uploadAndAnalyze(file);
}

// ============================================================
// Background Particles
// ============================================================
function initParticles() {
    const container = document.getElementById('particles');
    if (!container) return;

    for (let i = 0; i < 30; i++) {
        const particle = document.createElement('div');
        particle.style.cssText = `
            position: absolute;
            width: ${Math.random() * 3 + 1}px;
            height: ${Math.random() * 3 + 1}px;
            background: rgba(124, 92, 252, ${Math.random() * 0.3 + 0.1});
            border-radius: 50%;
            left: ${Math.random() * 100}%;
            top: ${Math.random() * 100}%;
            animation: floatParticle ${Math.random() * 20 + 15}s linear infinite;
            animation-delay: -${Math.random() * 20}s;
        `;
        container.appendChild(particle);
    }

    // Add CSS animation
    const style = document.createElement('style');
    style.textContent = `
        @keyframes floatParticle {
            0% { transform: translateY(100vh) translateX(0); opacity: 0; }
            10% { opacity: 1; }
            90% { opacity: 1; }
            100% { transform: translateY(-100px) translateX(${Math.random() * 200 - 100}px); opacity: 0; }
        }
    `;
    document.head.appendChild(style);
}

// ============================================================
// Quick Actions
// ============================================================
function initQuickActions() {
    const quickBtn = document.getElementById('quickAnalyzeBtn');
    const uploadSection = document.getElementById('uploadSection');

    if (quickBtn && uploadSection) {
        quickBtn.addEventListener('click', (e) => {
            e.preventDefault();
            uploadSection.scrollIntoView({ behavior: 'smooth' });
        });
    }
}
