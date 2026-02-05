import os
import requests
from dotenv import load_dotenv

# Load credentials
load_dotenv()

AIRTABLE_API_KEY = os.getenv("AIRTABLE_API_KEY")
AIRTABLE_BASE_ID = os.getenv("AIRTABLE_BASE_ID")
TABLE_NAME = "Scenes"

def log_scene_to_airtable():
    if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
        print("❌ Error: Airtable credentials missing in .env")
        return

    url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{TABLE_NAME}"
    headers = {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json"
    }

    # Data to log
    record_data = {
        "records": [
            {
                "fields": {
                    "Project Name": "Lunae Mystique Holiday",
                    "scene": "Scene 1 - Cinematic Display",
                    "start_image_prompt": "A cinematic holiday product display featuring a luxurious 'Lunae Mystique' perfume bottle with a crescent moon-shaped purple and blue galaxy glass body, gold ornate detailing, and crystal ball accents. The bottle stands grandly on a platform of stacked white gift boxes tied with dark ribbons. The setting is a stylized winter scene with a deep blue night sky background, falling snow and sparkling stars. Dramatic spotlight illuminates the bottle creating a warm golden glow from its gold base and cap, contrasting with the cool blue and white snowy environment. Static, centered, low-angle shot emphasizing the grandeur and luxury of the bottle display.",
                    "video_prompt": "A 3-second cinematic product video. Camera holds static on a low-angle, centered shot of a luxurious 'Lunae Mystique' crescent moon perfume bottle with purple-blue galaxy glass and gold ornate details, standing on stacked white gift boxes. The bottle is dramatically spotlit with a warm golden glow against a deep blue winter night sky. Gentle snow falls continuously in the background, with stars twinkling softly. The light on the bottle subtly shimmers, highlighting the crystal ball accents. No camera movement."
                }
            }
        ]
    }

    print(f"🚀 Logging Lunae Mystique prompts to Airtable table '{TABLE_NAME}'...")
    response = requests.post(url, headers=headers, json=record_data)

    if response.status_code == 200:
        print("✅ Successfully logged to Airtable!")
    elif response.status_code == 404:
        print(f"❌ Error: Table '{TABLE_NAME}' not found.")
        print("   Please ensure you have created a table named 'Scenes' in your Airtable base")
        print("   with the exact column names specified in prompts.md.")
    else:
        print(f"❌ Failed to log: {response.status_code}")
        print(response.text)

if __name__ == "__main__":
    log_scene_to_airtable()
