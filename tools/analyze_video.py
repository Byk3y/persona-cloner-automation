#!/usr/bin/env python3
"""
analyze_video.py - Video Analysis Tool using Gemini API and SEALCaM Framework

This script analyzes a video file using Google's Gemini API and breaks it down
scene-by-scene using the SEALCaM framework (Subject, Environment, Action, 
Lighting, Camera, Music/Sound).

Usage:
    python analyze_video.py <video_filename>
    
Example:
    python analyze_video.py my_viral_video.mp4
"""

import os
import sys
import time
import yaml
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai

# Get the project root directory (parent of tools/)
PROJECT_ROOT = Path(__file__).parent.parent
INPUTS_DIR = PROJECT_ROOT / "inputs"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
ENV_FILE = PROJECT_ROOT / ".env"

# Load environment variables
load_dotenv(ENV_FILE)

def setup_gemini():
    """Configure the Gemini API with the API key from .env"""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("❌ Error: GOOGLE_API_KEY not found in .env file")
        print(f"   Please add your API key to: {ENV_FILE}")
        sys.exit(1)
    
    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-flash-latest")

def upload_video(video_path: Path):
    """Upload video to Gemini and wait for processing"""
    print(f"📤 Uploading video: {video_path.name}")
    
    video_file = genai.upload_file(path=str(video_path))
    print(f"   Upload started... (URI: {video_file.uri})")
    
    # Wait for processing to complete
    while video_file.state.name == "PROCESSING":
        print("   ⏳ Processing video...")
        time.sleep(5)
        video_file = genai.get_file(video_file.name)
    
    if video_file.state.name == "FAILED":
        print(f"❌ Error: Video processing failed")
        sys.exit(1)
    
    print("   ✅ Video ready for analysis")
    return video_file

def analyze_video(model, video_file):
    """Send the video to Gemini with the SEALCaM analysis prompt"""
    print("🔍 Analyzing video with SEALCaM framework...")
    
    prompt = """
Analyze this video scene-by-scene using the SEALCaM framework.

For EACH distinct scene in the video, provide:
- scene_number: (integer)
- scene_description: A brief overall description of the scene
- subject: The main focus/subject of the scene (person, object, etc.)
- environment: The setting/location/background
- action: What motion or activity occurs
- lighting: The lighting style (natural, dramatic, soft, harsh, etc.)
- camera: Camera angle and any movement (pan, zoom, static, etc.)
- duration_seconds: Approximate duration of this scene in seconds

Also provide an overall analysis:
- total_scenes: Number of scenes
- total_duration_seconds: Approximate total video duration
- music_sound: Description of the audio/music throughout the video
- overall_mood: The general mood/tone of the video
- viral_elements: What makes this video engaging or viral-worthy

IMPORTANT: Output your response as valid YAML only. Do not include any markdown formatting, 
code blocks, or explanatory text. Start directly with the YAML content.

Structure your output exactly like this:
video_analysis:
  metadata:
    total_scenes: <number>
    total_duration_seconds: <number>
    music_sound: "<description>"
    overall_mood: "<mood>"
    viral_elements: "<elements>"
  scenes:
    - scene_number: 1
      scene_description: "<description>"
      subject: "<subject>"
      environment: "<environment>"
      action: "<action>"
      lighting: "<lighting>"
      camera: "<camera>"
      duration_seconds: <number>
    - scene_number: 2
      ...
"""
    
    response = model.generate_content([video_file, prompt])
    return response.text

def parse_and_save_yaml(yaml_content: str, output_path: Path):
    """Parse the YAML response and save to file"""
    print(f"💾 Saving analysis to: {output_path.name}")
    
    # Clean up the response (remove any markdown code blocks if present)
    cleaned_content = yaml_content.strip()
    if cleaned_content.startswith("```"):
        # Remove markdown code block formatting
        lines = cleaned_content.split("\n")
        cleaned_content = "\n".join(lines[1:-1])
    
    # Validate YAML
    try:
        parsed_yaml = yaml.safe_load(cleaned_content)
    except yaml.YAMLError as e:
        print(f"⚠️  Warning: YAML parsing issue: {e}")
        print("   Saving raw response anyway...")
        parsed_yaml = None
    
    # Save to file
    with open(output_path, "w") as f:
        if parsed_yaml:
            yaml.dump(parsed_yaml, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
        else:
            f.write(cleaned_content)
    
    print(f"   ✅ Analysis saved!")
    return parsed_yaml

def main():
    # Check command line arguments
    if len(sys.argv) < 2:
        print("Usage: python analyze_video.py <video_filename>")
        print("Example: python analyze_video.py my_video.mp4")
        print(f"\nPlace your video files in: {INPUTS_DIR}")
        sys.exit(1)
    
    video_filename = sys.argv[1]
    video_path = INPUTS_DIR / video_filename
    
    # Check if video exists
    if not video_path.exists():
        print(f"❌ Error: Video not found: {video_path}")
        print(f"   Please place your video in the inputs/ folder")
        sys.exit(1)
    
    # Ensure outputs directory exists
    OUTPUTS_DIR.mkdir(exist_ok=True)
    
    # Setup output path
    output_filename = video_path.stem + "_analysis.yaml"
    output_path = OUTPUTS_DIR / output_filename
    
    print("=" * 50)
    print("🎬 Smart Cloner - Video Analyzer")
    print("   Using SEALCaM Framework")
    print("=" * 50)
    print()
    
    # Run the analysis pipeline
    model = setup_gemini()
    video_file = upload_video(video_path)
    yaml_response = analyze_video(model, video_file)
    analysis = parse_and_save_yaml(yaml_response, output_path)
    
    print()
    print("=" * 50)
    print("✨ Analysis Complete!")
    print(f"   Input:  {video_path}")
    print(f"   Output: {output_path}")
    print("=" * 50)
    
    # Print a summary if parsing was successful
    if analysis and "video_analysis" in analysis:
        metadata = analysis["video_analysis"].get("metadata", {})
        print(f"\n📊 Summary:")
        print(f"   Scenes detected: {metadata.get('total_scenes', 'N/A')}")
        print(f"   Duration: ~{metadata.get('total_duration_seconds', 'N/A')} seconds")
        print(f"   Mood: {metadata.get('overall_mood', 'N/A')}")

if __name__ == "__main__":
    main()
