#!/usr/bin/env python3
"""
combine_all.py - Video Concatenation Tool using FFmpeg

This script combines multiple video clips into one final video using FFmpeg.
Optionally adds background music with a fade-out effect.

Usage:
    python combine_all.py <output_name> <video1> <video2> ... [--music <audio_file>]
    
Examples:
    python combine_all.py "final_ad" outputs/scene1.mp4 outputs/scene2.mp4 outputs/scene3.mp4
    python combine_all.py "final_ad" outputs/scene1.mp4 outputs/scene2.mp4 --music inputs/background.mp3

Note: This is a local tool using FFmpeg - no API keys or costs involved.
"""

import os
import sys
import subprocess
import tempfile
from pathlib import Path

# Get the project root directory (parent of tools/)
PROJECT_ROOT = Path(__file__).parent.parent
OUTPUTS_DIR = PROJECT_ROOT / "outputs"


def check_ffmpeg():
    """Verify FFmpeg is installed on the system"""
    print("🔍 Checking FFmpeg installation...")
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            version_line = result.stdout.split('\n')[0]
            print(f"   ✅ {version_line}")
            return True
    except FileNotFoundError:
        pass
    
    print("   ❌ FFmpeg not found. Please install FFmpeg first.")
    print("   On macOS: brew install ffmpeg")
    print("   On Ubuntu: sudo apt install ffmpeg")
    return False


def get_video_duration(video_path: Path) -> float:
    """Get the duration of a video file in seconds"""
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(video_path)
            ],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            return float(result.stdout.strip())
    except (FileNotFoundError, ValueError):
        pass
    return 0


def create_concat_file(video_files: list, temp_file: Path):
    """Create a text file listing all video paths for FFmpeg concat demuxer"""
    print("📝 Creating video list file...")
    with open(temp_file, "w") as f:
        for video in video_files:
            # FFmpeg concat requires escaped paths
            escaped_path = str(video).replace("'", "'\\''")
            f.write(f"file '{escaped_path}'\n")
    print(f"   ✅ Listed {len(video_files)} video files")


def concatenate_videos(video_files: list, output_path: Path, concat_file: Path) -> bool:
    """Concatenate video files using FFmpeg concat demuxer"""
    print("🎬 Concatenating videos...")
    
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-c", "copy",
        str(output_path)
    ]
    
    print(f"   Command: {' '.join(cmd)}")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"   ✅ Videos concatenated successfully")
        return True
    else:
        print(f"   ❌ FFmpeg error:")
        print(result.stderr)
        return False


def add_music_with_fadeout(video_path: Path, music_path: Path, output_path: Path, fade_duration: float = 2.0) -> bool:
    """Add background music to video with a fade-out at the end"""
    print("🎵 Adding background music...")
    
    # Get video duration for fade calculation
    video_duration = get_video_duration(video_path)
    if video_duration <= 0:
        print("   ⚠️ Could not determine video duration, using default")
        video_duration = 30  # fallback
    
    fade_start = max(0, video_duration - fade_duration)
    print(f"   Video duration: {video_duration:.1f}s")
    print(f"   Fade-out starts at: {fade_start:.1f}s")
    
    # FFmpeg command with audio fade-out and -shortest flag
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(music_path),
        "-filter_complex",
        f"[1:a]afade=t=out:st={fade_start}:d={fade_duration}[audio]",
        "-map", "0:v",
        "-map", "[audio]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(output_path)
    ]
    
    print(f"   Adding music with {fade_duration}s fade-out...")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"   ✅ Music added successfully")
        return True
    else:
        print(f"   ❌ FFmpeg error:")
        print(result.stderr)
        return False


def cleanup_temp_files(*files):
    """Remove temporary files"""
    print("🧹 Cleaning up temporary files...")
    for file_path in files:
        try:
            if file_path and Path(file_path).exists():
                os.remove(file_path)
                print(f"   Removed: {file_path}")
        except OSError as e:
            print(f"   ⚠️ Could not remove {file_path}: {e}")


def main():
    print("=" * 60)
    print("🎬 Smart Cloner - Video Combiner")
    print("   Using FFmpeg (local processing, no API costs)")
    print("=" * 60)
    print()
    
    # Parse arguments
    args = sys.argv[1:]
    
    if len(args) < 2:
        print("Usage: python combine_all.py <output_name> <video1> <video2> ... [--music <audio_file>]")
        print("\nExamples:")
        print('  python combine_all.py "final_ad" outputs/scene1.mp4 outputs/scene2.mp4')
        print('  python combine_all.py "final_ad" outputs/scene1.mp4 outputs/scene2.mp4 --music inputs/music.mp3')
        sys.exit(1)
    
    output_name = args[0]
    
    # Parse video files and optional music
    video_files = []
    music_file = None
    i = 1
    while i < len(args):
        if args[i] == "--music" and i + 1 < len(args):
            music_file = Path(args[i + 1])
            if not music_file.is_absolute():
                music_file = PROJECT_ROOT / music_file
            i += 2
        else:
            video_path = Path(args[i])
            if not video_path.is_absolute():
                video_path = PROJECT_ROOT / video_path
            video_files.append(video_path)
            i += 1
    
    if len(video_files) < 1:
        print("❌ Please provide at least one video file")
        sys.exit(1)
    
    # Check FFmpeg
    if not check_ffmpeg():
        sys.exit(1)
    
    # Validate input files
    print("\n📁 Validating input files...")
    for video in video_files:
        if not video.exists():
            print(f"   ❌ Video not found: {video}")
            sys.exit(1)
        print(f"   ✅ {video.name}")
    
    if music_file:
        if not music_file.exists():
            print(f"   ❌ Music file not found: {music_file}")
            sys.exit(1)
        print(f"   🎵 Music: {music_file.name}")
    
    print()
    
    # Create output paths
    OUTPUTS_DIR.mkdir(exist_ok=True)
    final_output = OUTPUTS_DIR / f"{output_name}.mp4"
    
    # Create temporary files
    concat_file = OUTPUTS_DIR / f"_concat_list_{output_name}.txt"
    intermediate_video = OUTPUTS_DIR / f"_intermediate_{output_name}.mp4" if music_file else None
    
    try:
        # Step 1: Create concat file
        create_concat_file(video_files, concat_file)
        
        # Step 2: Concatenate videos
        if music_file:
            # Concatenate to intermediate file first
            if not concatenate_videos(video_files, intermediate_video, concat_file):
                print("❌ Failed to concatenate videos")
                sys.exit(1)
            
            # Step 3: Add music with fade-out
            if not add_music_with_fadeout(intermediate_video, music_file, final_output):
                print("❌ Failed to add music")
                sys.exit(1)
        else:
            # No music - just concatenate directly to output
            if not concatenate_videos(video_files, final_output, concat_file):
                print("❌ Failed to concatenate videos")
                sys.exit(1)
        
        print()
        print("=" * 60)
        print("✨ Video Combination Complete!")
        print(f"   Output: {final_output}")
        
        # Get final duration
        duration = get_video_duration(final_output)
        if duration > 0:
            print(f"   Duration: {duration:.1f} seconds")
        
        # Get file size
        size_mb = final_output.stat().st_size / (1024 * 1024)
        print(f"   Size: {size_mb:.1f} MB")
        print("=" * 60)
        
    finally:
        # Step 5: Cleanup temporary files
        cleanup_temp_files(concat_file, intermediate_video)


if __name__ == "__main__":
    main()
