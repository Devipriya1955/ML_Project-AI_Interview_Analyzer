import os

html_path = r"c:\ML PROJECT\templates\results.html"
css_path = r"c:\ML PROJECT\static\css\style.css"
js_path = r"c:\ML PROJECT\static\js\results.js"

with open(html_path, 'r', encoding='utf-8') as f:
    html = f.read()

with open(css_path, 'r', encoding='utf-8') as f:
    css = f.read()

with open(js_path, 'r', encoding='utf-8') as f:
    js = f.read()

# FIX: Replace the exact static HTML paths we used!
html = html.replace('<link rel="stylesheet" href="/static/css/style.css">', f'<style>\n{css}\n</style>')
html = html.replace('<script src="/static/js/results.js"></script>', '')
html = html.replace('href="/"', 'href="#"')
html = html.replace('href="/results"', 'href="#"')

# Create the full standalone HTML payload with fake data injected
fake_data_script = f"""
<script>
// INJECT FAKE DATA FOR SCREENSHOT
const fakeData = {{
    confidence_score: 88,
    nervousness_index: 12, // Fixed scoring key
    engagement_score: 94,
    emotional_stability: 80, // Fixed scoring key
    video_info: {{ duration: 45.2, fps: 30, width: 640, height: 480 }},
    face_analysis: {{ summary: {{ distribution: {{ happy: 60, neutral: 20, surprise: 10, calm: 10 }} }} }},
    speech_analysis: {{ summary: {{ distribution: {{ happy: 50, calm: 30, neutral: 20 }} }} }},
    fusion: {{ 
        scores: {{ confidence_score: 88, nervousness_index: 12, engagement_score: 94, emotional_stability: 80 }},
        aligned_timeline: [
            {{ time_start: 0, time_end: 5, face_emotion: {{emotion:'neutral'}}, speech_emotion: {{emotion:'calm'}}, fused_emotion: {{emotion:'calm', agreement:true}} }},
            {{ time_start: 5, time_end: 10, face_emotion: {{emotion:'happy'}}, speech_emotion: {{emotion:'happy'}}, fused_emotion: {{emotion:'happy', agreement:true}} }},
            {{ time_start: 10, time_end: 15, face_emotion: {{emotion:'happy'}}, speech_emotion: {{emotion:'happy'}}, fused_emotion: {{emotion:'happy', agreement:true}} }}
        ],
        feedback: {{
            overall_summary: "Strong performance! You displayed excellent confidence and maintained composure.",
            strengths: ["Excellent sustained positive expressions", "Confident vocal energy"],
            improvements: ["None detected"],
            tips: ["Try varying your vocal pitch slightly during technical answers to maintain peak interest."]
        }} 
    }}
}};

// Force data into session storage
sessionStorage.setItem('analysisResults', JSON.stringify(fakeData));

{js}
</script>
"""

# Append script just before closing body
single_html = html.replace("</body>", f"{fake_data_script}\n</body>")

out_path = r"c:\ML PROJECT\Report_Screenshot_Dashboard.html"
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(single_html)

print("Static mockup compiled successfully with correct CSS.")
