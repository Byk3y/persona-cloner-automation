import os
import requests
from dotenv import load_dotenv

load_dotenv()

AIRTABLE_API_KEY = os.getenv("AIRTABLE_API_KEY")
AIRTABLE_BASE_ID = os.getenv("AIRTABLE_BASE_ID")

def create_scenes_table():
    if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
        print("❌ Error: Airtable credentials missing in .env")
        return

    # Airtable Metadata API endpoint for creating tables
    url = f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables"
    headers = {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json"
    }

    schema = {
        "name": "Scenes",
        "description": "Table to track Smart Cloner scenes and prompts",
        "fields": [
            {
                "name": "Project Name",
                "type": "singleLineText"
            },
            {
                "name": "scene",
                "type": "singleLineText"
            },
            {
                "name": "start_image_prompt",
                "type": "multilineText"
            },
            {
                "name": "video_prompt",
                "type": "multilineText"
            },
            {
                "name": "start_image",
                "type": "multipleAttachments"
            },
            {
                "name": "scene_video",
                "type": "multipleAttachments"
            }
        ]
    }

    print(f"🛠️ Attempting to create 'Scenes' table in base {AIRTABLE_BASE_ID}...")
    response = requests.post(url, headers=headers, json=schema)

    if response.status_code == 200:
        print("✅ Successfully created 'Scenes' table!")
        return True
    else:
        print(f"❌ Failed to create table: {response.status_code}")
        print(response.text)
        if response.status_code == 403:
            print("\n💡 NOTE: To allow me to create tables, your Airtable Token needs the 'schema.bases:write' scope.")
        return False

if __name__ == "__main__":
    create_scenes_table()
