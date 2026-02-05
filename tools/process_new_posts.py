import os
import time
import requests
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai
from PIL import Image
import io

# Import functions from our main generator script
from generate_artist_post import (
    analyze_style, 
    create_generation_task, 
    get_task_status, 
    KIE_API_KEY, 
    AIRTABLE_API_KEY, 
    AIRTABLE_BASE_ID
)

load_dotenv()

# Configure APIs
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
model = genai.GenerativeModel('gemini-1.5-flash-latest')

AIRTABLE_URL = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/AI_Artist"
HEADERS = {
    "Authorization": f"Bearer {AIRTABLE_API_KEY}",
    "Content-Type": "application/json"
}

def get_new_records():
    """Fetch records from Airtable with status 'New'"""
    params = {
        "filterByFormula": "{Status} = 'New'"
    }
    try:
        response = requests.get(AIRTABLE_URL, headers=HEADERS, params=params)
        if response.status_code == 200:
            return response.json().get("records", [])
        print(f"❌ Failed to fetch records: {response.text}")
    except Exception as e:
        print(f"❌ Error connecting to Airtable: {e}")
    return []

def update_status(record_id, status, fields=None):
    """Update the status and other fields of a record"""
    data = {
        "records": [{
            "id": record_id,
            "fields": {"Status": status}
        }]
    }
    if fields:
        data["records"][0]["fields"].update(fields)
    
    requests.patch(AIRTABLE_URL, headers=HEADERS, json=data)

def process_record(record):
    """Process a single record: Analysis -> Generation"""
    record_id = record['id']
    fields = record['fields']
    
    char_name = fields.get("Character Name", "koyesaid")
    style_ref_list = fields.get("Style Reference", [])
    master_ref_list = fields.get("Master Reference", [])
    
    # 0. Check for master reference, fallback to .env if empty
    master_url = None
    if master_ref_list:
        master_url = master_ref_list[0]['url']
    elif os.getenv("DEFAULT_MASTER_URL"):
        master_url = os.getenv("DEFAULT_MASTER_URL")
        print(f"   ℹ️ Using default master character from .env")
    
    if not style_ref_list or not master_url:
        print(f"⚠️ Skipping record {record_id}: Missing references.")
        # We wait 5 seconds and check again in case Airtable automation is slow
        return

    style_url = style_ref_list[0]['url']
    source_url = fields.get("Source URL", "")

    print(f"\n🚀 Processing new clip for '{char_name}'...")
    
    # 1. Update status to Analyzing
    update_status(record_id, "Analyzing")
    
    # 2. Gemini Style Analysis
    try:
        analysis = analyze_style(model, style_url)
        print(f"📝 Analysis complete: {analysis[:50]}...")
    except Exception as e:
        print(f"   ❌ Gemini Error: {e}")
        update_status(record_id, "Failed (Gemini Error)")
        return
    
    # 3. Create Generation Task
    update_status(record_id, "Generating", {"Style Analysis": analysis})
    try:
        task_id = create_generation_task(master_url, style_url, analysis, char_name)
    except Exception as e:
        print(f"   ❌ Kie.ai Error: {e}")
        update_status(record_id, "Failed (Kie API Error)")
        return
    
    if not task_id:
        update_status(record_id, "Failed (Task Creation)")
        return

    # 4. Poll for results
    print(f"⏳ Waiting for AI generation (Task: {task_id})...")
    start_time = time.time()
    while time.time() - start_time < 300:  # 5 minute timeout
        status_data = get_task_status(task_id)
        if status_data and status_data.get("status") == "succeeded":
            gen_url = status_data.get("output")
            print(f"✅ Post Generated: {gen_url}")
            
            # 5. Final Log back to the SAME record
            update_status(record_id, "Ready to Post", {
                "Generated Post": [{"url": gen_url}]
            })
            return
        elif status_data and status_data.get("status") == "failed":
            print(f"❌ Generation failed in Kie.ai: {status_data.get('error')}")
            update_status(record_id, "Failed (AI Error)")
            return
            
        time.sleep(10) # Wait 10 seconds before polling again
    
    update_status(record_id, "Failed (Timeout)")

def main():
    print("🤖 AI Artist Watcher is running...")
    print("Watching Airtable for 'New' posts. Press Ctrl+C to stop.")
    
    while True:
        records = get_new_records()
        if records:
            print(f"📦 Found {len(records)} potential new posts.")
            for record in records:
                try:
                    process_record(record)
                except Exception as e:
                    print(f"💥 Error processing record: {e}")
        
        time.sleep(10) # Check every 10 seconds

if __name__ == "__main__":
    main()
