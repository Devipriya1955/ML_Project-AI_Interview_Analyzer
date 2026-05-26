"""
Audio Extractor Module
Extracts audio track from video files using moviepy.
"""

import os
import subprocess


def extract_audio(video_path, output_path=None):
    """Extract audio from a video file and save as WAV.

    Args:
        video_path: Path to the input video file
        output_path: Path for the output WAV file (auto-generated if None)

    Returns:
        Path to the extracted audio file
    """
    if output_path is None:
        base = os.path.splitext(video_path)[0]
        output_path = base + '_audio.wav'

    try:
        import imageio_ffmpeg
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        
        cmd = [
            ffmpeg_exe, '-i', video_path,
            '-vn',                    # No video
            '-acodec', 'pcm_s16le',   # WAV codec
            '-ar', '22050',           # Sample rate
            '-ac', '1',               # Mono
            '-y',                     # Overwrite safely
            '-loglevel', 'error',     # Keep console clean
            output_path
        ]
        
        import subprocess
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            # 4294967274 translates to POSIX -22 (EINVAL), meaning missing streams
            if abs(result.returncode) == 22 or result.returncode == 4294967274 or 'does not contain any stream' in result.stderr:
                raise ValueError("No Audio Track Found! You uploaded a silent video. Please use a video where someone is actually speaking.")
            else:
                raise RuntimeError(f"Embedded FFmpeg failed (Code {result.returncode}): {result.stderr.strip()}")
                
        print(f"✅ Audio extracted via embedded ffmpeg: {output_path}")
        return output_path

    except Exception as e:
        raise RuntimeError(str(e))
