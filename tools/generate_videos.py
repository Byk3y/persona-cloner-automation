#!/usr/bin/env python3
"""
generate_videos.py - Video Generation Tool using Kling 2.6

This script generates videos from start images using Kling 2.6 (image-to-video) via Kie.ai API.
It fetches the start image from Airtable, generates the video, and logs the result back.

⚠️ IMPORTANT: Video generation costs money. The script will always ask for approval before generating.

Usage:
    python generate_videos.py <project_name> <scene_name> <video_prompt>
    
Example:
    python generate_videos.py "Lunae Mystique Holiday" "Scene 1 - Cinematic Display" "Snow falls gently..."
"""

import os
import sys
import time
import json
import requests
from pathlib import Path
from dotenv import load_dotenv

# Get the project root directory (parent of tools/)
PROJECT_ROOT = Path(__file__).parent.parent
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
ENV_FILE = PROJECT_ROOT / ".env"

# Load environment variables
load_dotenv(ENV_FILE)

KIE_API_KEY = os.getenv("KIE_API_KEY")
AIRTABLE_API_KEY = os.getenv("AIRTABLE_API_KEY")
AIRTABLE_BASE_ID = os.getenv("AIRTABLE_BASE_ID")

# API Endpoints
KIE_CREATE_TASK_URL = "https://api.kie.ai/api/v1/jobs/createTask"
KIE_GET_TASK_URL = "https://api.kie.ai/api/v1/jobs/recordInfo"


def check_credentials():
    """Verify all required API keys are present"""
    missing = []
    if not KIE_API_KEY:
        missing.append("KIE_API_KEY")
    if not AIRTABLE_API_KEY:
        missing.append("AIRTABLE_API_KEY")
    if not AIRTABLE_BASE_ID:
        missing.append("AIRTABLE_BASE_ID")
    
    if missing:
        print(f"❌ Error: Missing API keys in .env: {', '.join(missing)}")
        sys.exit(1)
    print("✅ All API keys loaded")


def get_image_from_airtable(project_name: str, scene_name: str) -> tuple:
    """Fetch the scene record from Airtable and get the start_image URL"""
    print(f"📥 Fetching image from Airtable...")
    print(f"   Project: {project_name}")
    print(f"   Scene: {scene_name}")
    
    headers = {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json"
    }
    
    table_url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/Scenes"
    filter_formula = f"AND({{Project Name}}='{project_name}', {{scene}}='{scene_name}')"
    
    response = requests.get(
        table_url,
        headers=headers,
        params={"filterByFormula": filter_formula}
    )
    
    if response.status_code != 200:
        print(f"   ❌ Failed to fetch from Airtable: {response.text}")
        return None, None
    
    records = response.json().get("records", [])
    
    if not records:
        print(f"   ❌ No matching record found")
        return None, None
    
    record = records[0]
    record_id = record["id"]
    fields = record.get("fields", {})
    
    # Get the start_image attachment URL
    start_images = fields.get("start_image", [])
    if not start_images:
        print(f"   ❌ No start_image found in record")
        return record_id, None
    
    image_url = start_images[0].get("url")
    print(f"   ✅ Found image: {image_url[:60]}...")
    return record_id, image_url


def create_video_task(image_url: str, prompt: str) -> str:
    """Create a video generation task with Kling 2.6"""
    print("🎬 Creating video generation task...")
    
    headers = {
        "Authorization": f"Bearer {KIE_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Build payload for Kling 2.6 image-to-video
    payload = {
        "model": "kling-2.6/image-to-video",
        "input": {
            "prompt": prompt,
            "image_urls": [image_url],
            "duration": "5",
            "sound": False
        }
    }
    
    print(f"   📎 Using image: {image_url[:50]}...")
    print(f"   📝 Prompt: {prompt[:80]}...")
    
    response = requests.post(KIE_CREATE_TASK_URL, headers=headers, json=payload)
    
    if response.status_code == 200:
        response_data = response.json()
        if response_data.get("code") == 200:
            task_id = response_data.get("data", {}).get("taskId")
            print(f"   ✅ Task created: {task_id}")
            return task_id
        else:
            print(f"   ❌ API Error: {response_data.get('msg')}")
            return None
    else:
        print(f"   ❌ Failed to create task: {response.status_code}")
        print(f"   Response: {response.text}")
        return None


def poll_for_result(task_id: str, max_attempts: int = 120) -> str:
    """Poll the task status until complete, then return the result URL"""
    print("⏳ Waiting for video generation (this may take 2-4 minutes)...")
    
    headers = {
        "Authorization": f"Bearer {KIE_API_KEY}",
        "Content-Type": "application/json"
    }
    
    for attempt in range(max_attempts):
        response = requests.get(
            KIE_GET_TASK_URL,
            headers=headers,
            params={"taskId": task_id}
        )
        
        if response.status_code == 200:
            response_data = response.json()
            
            if response_data.get("code") == 200:
                data = response_data.get("data", {})
                state = data.get("state")
                
                if state == "success":
                    # Parse resultJson to get the video URL
                    result_json_str = data.get("resultJson", "{}")
                    try:
                        result_json = json.loads(result_json_str)
                        result_urls = result_json.get("resultUrls", [])
                        if result_urls:
                            result_url = result_urls[0]
                            print(f"   ✅ Video generated!")
                            print(f"   🎥 URL: {result_url}")
                            return result_url
                    except json.JSONDecodeError:
                        print(f"   ⚠️ Could not parse resultJson")
                    return None
                    
                elif state == "failed":
                    fail_msg = data.get("failMsg", "Unknown error")
                    print(f"   ❌ Task failed: {fail_msg}")
                    return None
                else:
                    # Still processing
                    elapsed = (attempt + 1) * 5
                    print(f"   ⏳ Status: {state} ({elapsed}s elapsed)")
            else:
                print(f"   ⚠️ API response: {response_data.get('msg')}")
        else:
            print(f"   ⚠️ Poll error: {response.status_code}")
        
        time.sleep(5)
    
    print("   ❌ Timeout waiting for video generation")
    return None


def update_airtable_with_video(record_id: str, video_url: str):
    """Update the Airtable record with the generated video"""
    print(f"📝 Updating Airtable record with video...")
    
    headers = {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json"
    }
    
    table_url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/Scenes/{record_id}"
    update_data = {
        "fields": {
            "scene_video": [{"url": video_url}]
        }
    }
    
    response = requests.patch(table_url, headers=headers, json=update_data)
    
    if response.status_code == 200:
        print("   ✅ Airtable updated successfully!")
        return True
    else:
        print(f"   ❌ Failed to update record: {response.text}")
        return False


def download_video(video_url: str, project_name: str, scene_name: str) -> Path:
    """Download the video file locally to outputs/"""
    print(f"📥 Downloading video locally...")
    
    # Create a safe filename
    safe_project = "".join(c for c in project_name if c.isalnum() or c in " -_").strip()
    safe_scene = "".join(c for c in scene_name if c.isalnum() or c in " -_").strip()
    filename = f"{safe_project}_{safe_scene}.mp4"
    output_path = OUTPUTS_DIR / filename
    
    response = requests.get(video_url, stream=True)
    
    if response.status_code == 200:
        with open(output_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"   ✅ Saved to: {output_path}")
        return output_path
    else:
        print(f"   ❌ Failed to download: {response.status_code}")
        return None


def main():
    print("=" * 60)
    print("🎬 Smart Cloner - Video Generator")
    print("   Using Kling 2.6 via Kie.ai")
    print("=" * 60)
    print()
    
    # Check arguments
    if len(sys.argv) < 4:
        print("Usage: python generate_videos.py <project_name> <scene_name> <video_prompt>")
        print("\nExample:")
        print('  python generate_videos.py "Lunae Mystique Holiday" "Scene 1 - Cinematic Display" "Snow falls gently..."')
        sys.exit(1)
    
    project_name = sys.argv[1]
    scene_name = sys.argv[2]
    video_prompt = sys.argv[3]
    
    check_credentials()
    
    # Step 1: Get the image URL from Airtable
    record_id, image_url = get_image_from_airtable(project_name, scene_name)
    if not image_url:
        print("❌ Could not get start image from Airtable")
        sys.exit(1)
    
    # ⚠️ IMPORTANT: Ask for user approval before generating (costs money!)
    print()
    print("=" * 60)
    print("⚠️  VIDEO GENERATION COSTS MONEY!")
    print("=" * 60)
    print(f"   Project: {project_name}")
    print(f"   Scene: {scene_name}")
    print(f"   Image: {image_url[:50]}...")
    print(f"   Prompt: {video_prompt[:60]}...")
    print()
    
    approval = input("Do you want to proceed with video generation? (yes/no): ").strip().lower()
    if approval not in ["yes", "y"]:
        print("❌ Video generation cancelled by user.")
        sys.exit(0)
    
    print()
    
    # Step 2: Create video generation task
    task_id = create_video_task(image_url, video_prompt)
    if not task_id:
        print("❌ Failed to create video generation task")
        sys.exit(1)
    
    # Step 3: Poll for result
    video_url = poll_for_result(task_id)
    if not video_url:
        print("❌ Failed to get generated video")
        sys.exit(1)
    
    # Step 4: Update Airtable with the video
    update_airtable_with_video(record_id, video_url)
    
    # Step 5: Download the video locally
    output_path = download_video(video_url, project_name, scene_name)
    
    print()
    print("=" * 60)
    print("✨ Video Generation Complete!")
    print(f"   Project: {project_name}")
    print(f"   Scene: {scene_name}")
    print(f"   Video URL: {video_url}")
    if output_path:
        print(f"   Local file: {output_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()
