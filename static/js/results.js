/**
 * Interview Performance Analyzer — Results Dashboard JavaScript
 * Renders charts, scores, feedback, and timeline from analysis data.
 */

document.addEventListener('DOMContentLoaded', () => {
    const data = sessionStorage.getItem('analysisResults');

    if (!data) {
        console.log('No analysis results found in sessionStorage');
        document.getElementById('noResults').style.display = 'flex';
        return;
    }

    console.log('Analysis results found:', data);
    const results = JSON.parse(data);
    console.log('Parsed results:', results);

    document.getElementById('noResults').style.display = 'none';
    document.getElementById('dashboard').style.display = 'block';

    renderDashboard(results);
});

// ============================================================
// Main Render
// ============================================================
function renderDashboard(data) {
    console.log('=== DASHBOARD RENDER START ===');
    console.log('Full data object:', data);
    
    console.log('Video info:', data.video_info);
    console.log('Fusion scores:', data.fusion?.scores);
    console.log('Face analysis summary:', data.face_analysis?.summary);
    console.log('Speech analysis summary:', data.speech_analysis?.summary);
    console.log('Aligned timeline:', data.fusion?.aligned_timeline);
    console.log('Fusion feedback:', data.fusion?.feedback);

    renderVideoInfo(data.video_info);
    renderOverallScore(data.fusion?.scores, data.fusion?.feedback);
    renderScoreCards(data.fusion?.scores);
    renderTimelineChart(data.fusion?.aligned_timeline);
    renderFaceChart(data.face_analysis?.summary);
    renderSpeechChart(data.speech_analysis?.summary);
    renderComparisonChart(data.face_analysis?.summary, data.speech_analysis?.summary);
    renderFeedback(data.fusion?.feedback);
    renderTimeline(data.fusion?.aligned_timeline);
    
    console.log('=== DASHBOARD RENDER COMPLETE ===');
}

// ============================================================
// Video Info
// ============================================================
function renderVideoInfo(info) {
    if (!info) return;
    const duration = info.duration ? info.duration.toFixed(1) : '?';
    const fps = info.fps ? info.fps.toFixed(0) : '?';
    document.getElementById('videoInfoText').textContent =
        `Duration: ${duration}s • ${fps} FPS • ${info.width}×${info.height}`;
}

// ============================================================
// Overall Score
// ============================================================
function renderOverallScore(scores, feedback) {
    const value = scores.overall_score || 0;

    // Animate number
    animateNumber('overallScoreValue', value);

    // Animate ring
    const ring = document.getElementById('overallRing');
    if (ring) {
        const circumference = 2 * Math.PI * 54; // r=54
        const offset = circumference - (value / 100) * circumference;

        // Add gradient definition
        const svg = ring.closest('svg');
        const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
        const gradient = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
        gradient.setAttribute('id', 'scoreGradient');
        gradient.setAttribute('x1', '0%');
        gradient.setAttribute('y1', '0%');
        gradient.setAttribute('x2', '100%');
        gradient.setAttribute('y2', '100%');

        const stop1 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
        stop1.setAttribute('offset', '0%');
        stop1.setAttribute('stop-color', '#7c5cfc');

        const stop2 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
        stop2.setAttribute('offset', '100%');
        stop2.setAttribute('stop-color', '#00d4aa');

        gradient.appendChild(stop1);
        gradient.appendChild(stop2);
        defs.appendChild(gradient);
        svg.insertBefore(defs, svg.firstChild);

        ring.style.stroke = 'url(#scoreGradient)';
        setTimeout(() => {
            ring.style.strokeDashoffset = offset;
        }, 200);
    }

    // Summary text
    const summaryEl = document.getElementById('summaryText');
    if (summaryEl && feedback) {
        summaryEl.textContent = feedback.overall_summary || '';
    }
}

// ============================================================
// Score Cards
// ============================================================
function renderScoreCards(scores) {
    // Confidence
    animateNumber('confidenceScore', scores.confidence_score || 0);
    animateBar('confidenceFill', scores.confidence_score || 0);

    // Nervousness
    animateNumber('nervousnessScore', scores.nervousness_index || 0);
    animateBar('nervousnessFill', scores.nervousness_index || 0);

    // Engagement
    animateNumber('engagementScore', scores.engagement_score || 0);
    animateBar('engagementFill', scores.engagement_score || 0);

    // Stability
    animateNumber('stabilityScore', scores.emotional_stability || 0);
    animateBar('stabilityFill', scores.emotional_stability || 0);
}

function animateNumber(elementId, target) {
    const el = document.getElementById(elementId);
    if (!el) return;

    let current = 0;
    const step = target / 40;
    const interval = setInterval(() => {
        current += step;
        if (current >= target) {
            current = target;
            clearInterval(interval);
        }
        el.textContent = Math.round(current);
    }, 30);
}

function animateBar(elementId, percentage) {
    const el = document.getElementById(elementId);
    if (!el) return;

    setTimeout(() => {
        el.style.width = percentage + '%';
    }, 300);
}

// ============================================================
// Emotion Colors Mapping
// ============================================================
const EMOTION_COLORS = {
    angry: '#ff6b6b',
    disgust: '#1dd1a1',
    fear: '#a55eea',
    fearful: '#a55eea',
    happy: '#feca57',
    neutral: '#8b8ca0',
    sad: '#54a0ff',
    surprise: '#ff9ff3',
    surprised: '#ff9ff3',
    calm: '#48dbfb',
    unknown: '#5a5b70'
};

function getEmotionColor(emotion) {
    return EMOTION_COLORS[emotion] || '#8b8ca0';
}

// ============================================================
// Timeline Chart
// ============================================================
function renderTimelineChart(timeline) {
    const ctx = document.getElementById('timelineChart');
    if (!ctx || !timeline || timeline.length === 0) {
        console.log('Timeline chart: No data available', { ctx, timeline });
        return;
    }

    console.log('Timeline data:', timeline);

    // Map emotions to numeric values for y-axis
    const emotionMap = {
        happy: 7, calm: 6, neutral: 5, surprised: 4,
        sad: 3, fearful: 2, angry: 1, disgust: 0, unknown: -1
    };

    const labels = timeline.map(t => `${t.time_start}s-${t.time_end}s`);
    const faceData = timeline.map(t => {
        const emotion = t.face_emotion?.emotion || 'unknown';
        return emotionMap[emotion];
    });
    const speechData = timeline.map(t => {
        const emotion = t.speech_emotion?.emotion || 'unknown';
        return emotionMap[emotion];
    });
    const fusedData = timeline.map(t => {
        const emotion = t.fused_emotion?.emotion || 'unknown';
        return emotionMap[emotion];
    });

    console.log('Chart data:', { labels, faceData, speechData, fusedData });

    new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Fused Emotion',
                    data: fusedData,
                    borderColor: '#7c5cfc',
                    backgroundColor: 'rgba(124, 92, 252, 0.1)',
                    borderWidth: 3,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 5,
                    pointBackgroundColor: '#7c5cfc'
                },
                {
                    label: 'Face Emotion',
                    data: faceData,
                    borderColor: '#00d4aa',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    tension: 0.4,
                    pointRadius: 3,
                    pointBackgroundColor: '#00d4aa'
                },
                {
                    label: 'Speech Emotion',
                    data: speechData,
                    borderColor: '#feca57',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    tension: 0.4,
                    pointRadius: 3,
                    pointBackgroundColor: '#feca57'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: '#8b8ca0', font: { family: 'Inter' } }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#5a5b70', font: { family: 'Inter', size: 11 } }
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: {
                        color: '#5a5b70',
                        font: { family: 'Inter', size: 11 },
                        callback: (val) => {
                            const labels = ['disgust', 'angry', 'fearful', 'sad', 'surprised', 'neutral', 'calm', 'happy'];
                            return labels[val] || '';
                        },
                        stepSize: 1
                    },
                    min: -0.5,
                    max: 7.5
                }
            }
        }
    });
}

// ============================================================
// Face Emotion Doughnut Chart
// ============================================================
function renderFaceChart(summary) {
    const ctx = document.getElementById('faceChart');
    console.log('Face chart - ctx:', ctx, 'summary:', summary);
    
    if (!ctx || !summary || !summary.distribution) {
        console.log('Face chart: Missing data', { ctx, hasSummary: !!summary, hasDistribution: !!(summary?.distribution) });
        return;
    }

    const dist = summary.distribution;
    console.log('Face chart distribution:', dist);
    
    const labels = Object.keys(dist);
    const values = Object.values(dist);
    const colors = labels.map(l => getEmotionColor(l));
    
    console.log('Face chart data:', { labels, values, colors });

    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels.map(l => l.charAt(0).toUpperCase() + l.slice(1)),
            datasets: [{
                data: values,
                backgroundColor: colors,
                borderColor: 'rgba(10, 10, 26, 0.8)',
                borderWidth: 3,
                hoverOffset: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '55%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: '#8b8ca0',
                        font: { family: 'Inter', size: 11 },
                        padding: 12,
                        usePointStyle: true,
                        pointStyleWidth: 8
                    }
                }
            }
        }
    });
}

// ============================================================
// Speech Emotion Doughnut Chart
// ============================================================
function renderSpeechChart(summary) {
    const ctx = document.getElementById('speechChart');
    console.log('Speech chart - ctx:', ctx, 'summary:', summary);
    
    if (!ctx || !summary || !summary.distribution) {
        console.log('Speech chart: Missing data', { ctx, hasSummary: !!summary, hasDistribution: !!(summary?.distribution) });
        return;
    }

    const dist = summary.distribution;
    console.log('Speech chart distribution:', dist);
    
    const labels = Object.keys(dist);
    const values = Object.values(dist);
    const colors = labels.map(l => getEmotionColor(l));
    
    console.log('Speech chart data:', { labels, values, colors });

    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels.map(l => l.charAt(0).toUpperCase() + l.slice(1)),
            datasets: [{
                data: values,
                backgroundColor: colors,
                borderColor: 'rgba(10, 10, 26, 0.8)',
                borderWidth: 3,
                hoverOffset: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '55%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: '#8b8ca0',
                        font: { family: 'Inter', size: 11 },
                        padding: 12,
                        usePointStyle: true,
                        pointStyleWidth: 8
                    }
                }
            }
        }
    });
}

// ============================================================
// Comparison Bar Chart
// ============================================================
function renderComparisonChart(faceSummary, speechSummary) {
    const ctx = document.getElementById('comparisonChart');
    if (!ctx) return;

    const faceDist = faceSummary?.distribution || {};
    const speechDist = speechSummary?.distribution || {};

    // Get all unique emotions
    const allEmotions = [...new Set([...Object.keys(faceDist), ...Object.keys(speechDist)])];
    allEmotions.sort();

    const faceValues = allEmotions.map(e => faceDist[e] || 0);
    const speechValues = allEmotions.map(e => speechDist[e] || 0);

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: allEmotions.map(l => l.charAt(0).toUpperCase() + l.slice(1)),
            datasets: [
                {
                    label: 'Face',
                    data: faceValues,
                    backgroundColor: 'rgba(0, 212, 170, 0.7)',
                    borderColor: '#00d4aa',
                    borderWidth: 1,
                    borderRadius: 6
                },
                {
                    label: 'Speech',
                    data: speechValues,
                    backgroundColor: 'rgba(254, 202, 87, 0.7)',
                    borderColor: '#feca57',
                    borderWidth: 1,
                    borderRadius: 6
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: '#8b8ca0', font: { family: 'Inter' } }
                }
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: '#5a5b70', font: { family: 'Inter', size: 11 } }
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: {
                        color: '#5a5b70',
                        font: { family: 'Inter', size: 11 },
                        callback: (v) => v + '%'
                    }
                }
            }
        }
    });
}

// ============================================================
// Feedback
// ============================================================
function renderFeedback(feedback) {
    if (!feedback) return;

    const strengthsList = document.getElementById('strengthsList');
    const improvementsList = document.getElementById('improvementsList');
    const tipsList = document.getElementById('tipsList');

    if (strengthsList && feedback.strengths) {
        feedback.strengths.forEach(s => {
            const li = document.createElement('li');
            li.textContent = s;
            strengthsList.appendChild(li);
        });
        if (feedback.strengths.length === 0) {
            strengthsList.innerHTML = '<li>Analyze a video to see your strengths</li>';
        }
    }

    if (improvementsList && feedback.improvements) {
        feedback.improvements.forEach(s => {
            const li = document.createElement('li');
            li.textContent = s;
            improvementsList.appendChild(li);
        });
        if (feedback.improvements.length === 0) {
            improvementsList.innerHTML = '<li>No major areas for improvement detected!</li>';
        }
    }

    if (tipsList && feedback.tips) {
        feedback.tips.forEach(s => {
            const li = document.createElement('li');
            li.textContent = s;
            tipsList.appendChild(li);
        });
        if (feedback.tips.length === 0) {
            tipsList.innerHTML = '<li>Keep up the great work!</li>';
        }
    }

    // Overall summary
    const summaryEl = document.getElementById('summaryText');
    if (summaryEl && feedback.overall_summary) {
        summaryEl.textContent = feedback.overall_summary;
    }
}

// ============================================================
// Detailed Timeline Table
// ============================================================
function renderTimeline(timeline) {
    const tbody = document.getElementById('timelineBody');
    if (!tbody || !timeline) return;

    timeline.forEach(item => {
        const row = document.createElement('tr');

        const faceEmotion = item.face_emotion?.emotion || 'unknown';
        const speechEmotion = item.speech_emotion?.emotion || 'unknown';
        const fusedEmotion = item.fused_emotion?.emotion || 'unknown';
        const agreement = item.fused_emotion?.agreement;

        row.innerHTML = `
            <td>${item.time_start}s — ${item.time_end}s</td>
            <td><span class="emotion-badge ${faceEmotion}">${capitalize(faceEmotion)}</span></td>
            <td><span class="emotion-badge ${speechEmotion}">${capitalize(speechEmotion)}</span></td>
            <td><span class="emotion-badge ${fusedEmotion}">${capitalize(fusedEmotion)}</span></td>
            <td><span class="agreement-badge ${agreement ? 'agree' : 'disagree'}">${agreement ? '✓ Agree' : '✗ Differ'}</span></td>
        `;

        tbody.appendChild(row);
    });
}

function capitalize(str) {
    if (!str) return '';
    return str.charAt(0).toUpperCase() + str.slice(1);
}
