import os
import requests
from dotenv import load_dotenv

load_dotenv()

AIRTABLE_API_KEY = os.getenv("AIRTABLE_API_KEY")
AIRTABLE_BASE_ID = os.getenv("AIRTABLE_BASE_ID")

def verify_and_log():
    url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/Scenes"
    headers = {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Try to GET the table records first
    print(f"Checking table 'Scenes' in base {AIRTABLE_BASE_ID}...")
    response = requests.get(url, headers=headers)
    print(f"GET Status: {response.status_code}")
    
    if response.status_code == 200:
        print("Table found! Retrying log...")
        record_data = {
            "records": [
                {
                    "fields": {
                        "Project Name": "Lunae Mystique Holiday",
                        "scene": "Scene 1 - Cinematic Display",
                        "start_image_prompt": "A cinematic holiday product display featuring a luxurious 'Lunae Mystique' perfume bottle...",
                        "video_prompt": "A 3-second cinematic product video. Camera holds static on a low-angle..."
                    }
                }
            ]
        }
        post_response = requests.post(url, headers=headers, json=record_data)
        print(f"POST Status: {post_response.status_code}")
        if post_response.status_code == 200:
            print("✅ Data logged successfully!")
        else:
            print(f"❌ Error logging data: {post_response.text}")
    else:
        print(f"❌ Error getting table: {response.text}")

if __name__ == "__main__":
    verify_and_log()
