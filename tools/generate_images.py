#!/usr/bin/env python3
"""
generate_images.py - Image Generation Tool using Kie.ai NanoBanana Pro

This script generates product images using the NanoBanana Pro model via Kie.ai API,
then logs the results to Airtable.

Usage:
    python generate_images.py <project_name> <scene_name> <prompt> [reference_image]
    
Example:
    python generate_images.py "Lunae Mystique Holiday" "Scene 1 - Cinematic Display" "A luxurious perfume bottle..." inputs/product.png
"""

import os
import sys
import time
import requests
from pathlib import Path
from dotenv import load_dotenv

# Get the project root directory (parent of tools/)
PROJECT_ROOT = Path(__file__).parent.parent
INPUTS_DIR = PROJECT_ROOT / "inputs"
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
CATBOX_UPLOAD_URL = "https://catbox.moe/user/api.php"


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


def upload_to_catbox(image_path: Path) -> str:
    """Upload an image to CatBox and return the public URL"""
    print(f"📤 Uploading {image_path.name} to CatBox...")
    
    with open(image_path, "rb") as f:
        files = {"fileToUpload": f}
        data = {"reqtype": "fileupload"}
        response = requests.post(CATBOX_UPLOAD_URL, files=files, data=data)
    
    if response.status_code == 200 and response.text.startswith("https://"):
        print(f"   ✅ Uploaded: {response.text}")
        return response.text
    else:
        print(f"   ❌ Upload failed: {response.text}")
        return None


def create_image_task(prompt: str, reference_urls: list = None) -> str:
    """Create an image generation task with NanoBanana Pro"""
    print("🎨 Creating image generation task...")
    
    headers = {
        "Authorization": f"Bearer {KIE_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Build payload according to official Kie.ai documentation
    payload = {
        "model": "nano-banana-pro",
        "input": {
            "prompt": prompt,
            "image_input": reference_urls if reference_urls else [],
            "aspect_ratio": "9:16",
            "resolution": "2K",
            "output_format": "png"
        }
    }
    
    if reference_urls:
        print(f"   📎 Using {len(reference_urls)} reference image(s)")
    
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


def poll_for_result(task_id: str, max_attempts: int = 60) -> str:
    """Poll the task status until complete, then return the result URL"""
    print("⏳ Waiting for image generation...")
    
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
                # Kie.ai uses "state" not "status"
                state = data.get("state")
                
                if state == "success":
                    # Parse resultJson to get the URLs
                    import json
                    result_json_str = data.get("resultJson", "{}")
                    try:
                        result_json = json.loads(result_json_str)
                        result_urls = result_json.get("resultUrls", [])
                        if result_urls:
                            result_url = result_urls[0]
                            print(f"   ✅ Image generated!")
                            print(f"   🖼️  URL: {result_url}")
                            return result_url
                    except json.JSONDecodeError:
                        print(f"   ⚠️ Could not parse resultJson: {result_json_str}")
                    return None
                    
                elif state == "failed":
                    fail_msg = data.get("failMsg", "Unknown error")
                    print(f"   ❌ Task failed: {fail_msg}")
                    return None
                elif state == "pending" or state == "processing":
                    print(f"   ⏳ Status: {state} (attempt {attempt + 1}/{max_attempts})")
                else:
                    print(f"   ⏳ Status: {state} (attempt {attempt + 1}/{max_attempts})")
            else:
                print(f"   ⚠️ API response: {response_data.get('msg')}")
        else:
            print(f"   ⚠️ Poll error: {response.status_code}")
        
        time.sleep(5)
    
    print("   ❌ Timeout waiting for image generation")
    return None


def update_airtable_record(project_name: str, scene_name: str, image_url: str):
    """Find the matching scene record and update the start_image field"""
    print(f"📝 Updating Airtable record for '{scene_name}'...")
    
    headers = {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # First, find the record
    table_url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/Scenes"
    filter_formula = f"AND({{Project Name}}='{project_name}', {{scene}}='{scene_name}')"
    
    response = requests.get(
        table_url,
        headers=headers,
        params={"filterByFormula": filter_formula}
    )
    
    if response.status_code != 200:
        print(f"   ❌ Failed to search records: {response.text}")
        return False
    
    records = response.json().get("records", [])
    
    if not records:
        print(f"   ❌ No matching record found for '{project_name}' / '{scene_name}'")
        return False
    
    record_id = records[0]["id"]
    print(f"   Found record: {record_id}")
    
    # Update the record with the image attachment
    update_url = f"{table_url}/{record_id}"
    update_data = {
        "fields": {
            "start_image": [{"url": image_url}]
        }
    }
    
    response = requests.patch(update_url, headers=headers, json=update_data)
    
    if response.status_code == 200:
        print("   ✅ Airtable updated successfully!")
        return True
    else:
        print(f"   ❌ Failed to update record: {response.text}")
        return False


def main():
    print("=" * 60)
    print("🎨 Smart Cloner - Image Generator")
    print("   Using NanoBanana Pro via Kie.ai")
    print("=" * 60)
    print()
    
    # Check arguments
    if len(sys.argv) < 4:
        print("Usage: python generate_images.py <project_name> <scene_name> <prompt> [reference_image]")
        print("\nExample:")
        print('  python generate_images.py "Lunae Mystique Holiday" "Scene 1 - Cinematic Display" "A luxurious perfume bottle..." inputs/product.png')
        sys.exit(1)
    
    project_name = sys.argv[1]
    scene_name = sys.argv[2]
    prompt = sys.argv[3]
    reference_image = sys.argv[4] if len(sys.argv) > 4 else None
    
    check_credentials()
    
    # Upload reference image if provided
    reference_urls = []
    if reference_image:
        ref_path = Path(reference_image)
        if not ref_path.is_absolute():
            ref_path = PROJECT_ROOT / reference_image
        
        if ref_path.exists():
            url = upload_to_catbox(ref_path)
            if url:
                reference_urls.append(url)
        else:
            print(f"⚠️ Reference image not found: {ref_path}")
    
    # Create generation task
    task_id = create_image_task(prompt, reference_urls)
    if not task_id:
        print("❌ Failed to create generation task")
        sys.exit(1)
    
    # Poll for result
    result_url = poll_for_result(task_id)
    if not result_url:
        print("❌ Failed to get generated image")
        sys.exit(1)
    
    # Update Airtable
    update_airtable_record(project_name, scene_name, result_url)
    
    print()
    print("=" * 60)
    print("✨ Image Generation Complete!")
    print(f"   Project: {project_name}")
    print(f"   Scene: {scene_name}")
    print(f"   Image URL: {result_url}")
    print("=" * 60)


if __name__ == "__main__":
    main()
