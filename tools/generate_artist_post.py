#!/usr/bin/env python3
"""
generate_artist_post.py - AI Artist Character Consistency Workflow

This script puts a specific AI Artist (Master Identity) into a new scene
found on Pinterest (Style/Pose Reference).

Workflow:
1. Analyze Style Reference with Gemini
2. Generate new image with NanoBanana Pro using Master + Style refs
3. Log to AI_Artist table in Airtable
"""

import os
import sys
import time
import json
import requests
import google.generativeai as genai
from pathlib import Path
from dotenv import load_dotenv

# Get project root
PROJECT_ROOT = Path(__file__).parent.parent
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)

# API Keys
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
KIE_API_KEY = os.getenv("KIE_API_KEY")
AIRTABLE_API_KEY = os.getenv("AIRTABLE_API_KEY")
AIRTABLE_BASE_ID = os.getenv("AIRTABLE_BASE_ID")
DEFAULT_MASTER_URL = os.getenv("DEFAULT_MASTER_URL") # Add your high-res character link to .env

# Kie.ai Endpoints
KIE_CREATE_TASK_URL = "https://api.kie.ai/api/v1/jobs/createTask"
KIE_GET_TASK_URL = "https://api.kie.ai/api/v1/jobs/recordInfo"

def setup_gemini():
    if not GOOGLE_API_KEY:
        print("❌ Error: GOOGLE_API_KEY not found in .env")
        sys.exit(1)
    genai.configure(api_key=GOOGLE_API_KEY)
    return genai.GenerativeModel("gemini-flash-latest")

def upload_to_catbox(file_path: Path) -> str:
    """Upload a local file to Catbox and return the URL"""
    print(f"📤 Uploading {file_path.name} to Catbox...")
    url = "https://catbox.moe/user/api.php"
    files = {
        'reqtype': (None, 'fileupload'),
        'fileToUpload': (file_path.name, open(file_path, 'rb'))
    }
    response = requests.post(url, files=files)
    if response.status_code == 200:
        return response.text.strip()
    print(f"   ❌ Upload failed: {response.status_code}")
    return None

def analyze_style(model, style_ref_url: str):
    """Use Gemini to analyze the style reference image"""
    print("🔍 Analyzing style/pose reference with Gemini...")
    
    # We can either pass the URL if Gemini supports it, or download/pass bits
    # For now, let's assume we fetch the image and pass it
    # Actually, Gemini 1.5 Flash supports image URLs if they are public
    
    prompt = """
    Act as an world-class AI Art Prompt Engineer. Analyze this style reference image and write a highly detailed descriptive prompt. 
    Your goal is to capture the complete 'aesthetic DNA' of the image so it can be replicated.

    Focus on these specific elements:
    1. POSE & FRAMING: Describe the exact body language, angle, and shot type (e.g., 'half-body portrait, leaning against a neutral-toned wall with a slight head tilt').
    2. OUTFIT & TEXTURES: Identify specific materials and patterns. Mention fabric types (e.g., 'crinkled linen, soft silk, heavy denim, intricate wax-print patterns, woven knits').
    3. ACCESSORIES: Look for piercings, jewelry, eyewear, or headwear (e.g., 'gold septum ring, silk headscarf tied in a traditional wrap, bold hoop earrings').
    4. LIGHTING & COLOR: Describe the light quality and the color grading (e.g., 'warm golden-hour sun hitting the face, deep cinematic shadows, muted earthy tones, high-contrast film aesthetic').
    5. CAMERA STYLE: Specify the photographic look (e.g., 'shot on 35mm film, shallow depth of field, sharp focus on eyes, soft bokeh background, slight analog grain').

    RULES:
    - Output ONLY the descriptive prompt. 
    - Do NOT include any introductory or concluding text.
    - Do NOT mention the subject's face or specific identity.
    - Be as descriptive and evocative as possible.
    """
    
    # Fetch the image bytes
    try:
        img_resp = requests.get(style_ref_url)
        if img_resp.status_code == 200:
            # Simple way to pass to Gemini
            from PIL import Image
            import io
            img = Image.open(io.BytesIO(img_resp.content))
            response = model.generate_content([prompt, img])
            return response.text.strip()
    except Exception as e:
        print(f"   ⚠️ Gemini analysis failed: {e}")
        return "A young woman in the style of the reference image."

def create_generation_task(master_url: str, style_url: str, prompt: str, character_name: str):
    """Create a generation task with Kie.ai nano-banana-pro"""
    print("🎨 Generating final post for AI Artist...")
    
    # Combine identity with style prompt
    full_prompt = f"Photo of {character_name}, {prompt}"
    
    headers = {
        "Authorization": f"Bearer {KIE_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "nano-banana-pro",
        "input": {
            "prompt": full_prompt,
            "image_input": [master_url, style_url],
            "aspect_ratio": "9:16",
            "resolution": "1K",
            "output_format": "png"
        }
    }
    
    response = requests.post(KIE_CREATE_TASK_URL, headers=headers, json=payload)
    if response.status_code == 200:
        data = response.json()
        if data.get("code") == 200:
            return data.get("data", {}).get("taskId")
    print(f"   ❌ Task creation failed: {response.text}")
    return None

def get_task_status(task_id: str):
    """Check the status of a specific task once"""
    headers = {"Authorization": f"Bearer {KIE_API_KEY}"}
    try:
        response = requests.get(KIE_GET_TASK_URL, headers=headers, params={"taskId": task_id})
        if response.status_code == 200:
            data = response.json()
            if data.get("code") == 200:
                task_data = data.get("data", {})
                state = task_data.get("state")
                
                result_url = None
                if state == "success":
                    result_json = json.loads(task_data.get("resultJson", "{}"))
                    urls = result_json.get("resultUrls", [])
                    if urls:
                        result_url = urls[0]
                
                return {
                    "status": "succeeded" if state == "success" else "failed" if state == "failed" else "processing",
                    "output": result_url,
                    "error": task_data.get("failMsg")
                }
    except Exception as e:
        print(f"   ⚠️ Error checking status: {e}")
    return {"status": "error"}

def poll_for_image(task_id: str):
    """Poll for the generated image URL"""
    print("⏳ Waiting for image generation...")
    for _ in range(30): # 150 seconds max
        status_data = get_task_status(task_id)
        if status_data["status"] == "succeeded":
            return status_data["output"]
        elif status_data["status"] == "failed":
            return None
        time.sleep(5)
    return None

def log_to_airtable(char_name, source_url, master_url, style_url, analysis, gen_url):
    """Log the result to the AI_Artist table"""
    print("📝 Logging to Airtable...")
    headers = {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json"
    }
    url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/AI_Artist"
    
    payload = {
        "records": [{
            "fields": {
                "Character Name": char_name,
                "Source URL": source_url,
                "Master Reference": [{"url": master_url}],
                "Style Reference": [{"url": style_url}],
                "Style Analysis": analysis,
                "Generated Post": [{"url": gen_url}],
                "Status": "Ready to Post"
            }
        }]
    }
    
    response = requests.post(url, headers=headers, json=payload)
    if response.status_code == 200:
        print("✅ Logged successfully!")
    else:
        print(f"   ❌ Airtable log failed: {response.text}")

def main():
    if len(sys.argv) < 4:
        print("Usage: python generate_artist_post.py <character_name> <master_image_path_or_url> <style_reference_url>")
        print("\nExample:")
        print("  python generate_artist_post.py 'Luna' './inputs/master_luna.png' 'https://pinterest.com/pin/123/'")
        sys.exit(1)
        
    char_name = sys.argv[1]
    master_input = sys.argv[2]
    style_ref_url = sys.argv[3]
    
    model = setup_gemini()
    
    # Process Master Image
    master_url = master_input
    if os.path.exists(master_input):
        master_url = upload_to_catbox(Path(master_input))
        if not master_url:
            print("❌ Failed to upload master image")
            sys.exit(1)
            
    # Step 1: Analyze Style
    style_analysis = analyze_style(model, style_ref_url)
    print(f"📋 Style Prompt: {style_analysis[:100]}...")
    
    # Step 2: Generate
    task_id = create_generation_task(master_url, style_ref_url, style_analysis, char_name)
    if not task_id:
        sys.exit(1)
        
    gen_url = poll_for_image(task_id)
    if not gen_url:
        sys.exit(1)
        
    # Step 3: Log
    log_to_airtable(char_name, style_ref_url, master_url, style_ref_url, style_analysis, gen_url)
    
    print("\n" + "="*50)
    print("✨ AI Artist Post Generated! ✨")
    print(f"Generated Image: {gen_url}")
    print("="*50)

if __name__ == "__main__":
    main()
