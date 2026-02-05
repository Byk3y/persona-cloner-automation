#!/usr/bin/env python3
"""
create_artist_table.py - Setup the AI Artist table in Airtable

This script creates a new table named "AI_Artist" with the necessary fields
for the character consistency / influencer workflow.
"""

import os
import sys
import requests
from dotenv import load_dotenv
from pathlib import Path

# Get project root
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")

AIRTABLE_API_KEY = os.getenv("AIRTABLE_API_KEY")
AIRTABLE_BASE_ID = os.getenv("AIRTABLE_BASE_ID")

def create_ai_artist_table():
    if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
        print("❌ Error: Airtable credentials missing in .env")
        return

    print(f"🚀 Creating 'AI_Artist' table in Base {AIRTABLE_BASE_ID}...")

    url = f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables"
    headers = {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json"
    }

    # Define the schema for the AI Artist table
    table_data = {
        "name": "AI_Artist",
        "description": "Tracking images and styles for the AI Artist influencer workflow",
        "fields": [
            {
                "name": "Character Name",
                "type": "singleLineText"
            },
            {
                "name": "Source URL",
                "type": "url",
                "description": "Original Pinterest or reference URL"
            },
            {
                "name": "Master Reference",
                "type": "multipleAttachments",
                "description": "Permanent ID photos of the artist"
            },
            {
                "name": "Style Reference",
                "type": "multipleAttachments",
                "description": "The style/pose reference image from Pinterest"
            },
            {
                "name": "Style Analysis",
                "type": "multilineText",
                "description": "Gemini's analysis of the style/pose"
            },
            {
                "name": "Generated Post",
                "type": "multipleAttachments",
                "description": "The final generated high-quality image"
            },
            {
                "name": "Status",
                "type": "singleSelect",
                "options": {
                    "choices": [
                        {"name": "New"},
                        {"name": "Analyzing"},
                        {"name": "Generating"},
                        {"name": "Ready to Post"},
                        {"name": "Posted"}
                    ]
                }
            }
        ]
    }

    response = requests.post(url, headers=headers, json=table_data)

    if response.status_code == 200:
        print("✅ Successfully created 'AI_Artist' table!")
        print("   Fields: Character Name, Source URL, Master Reference, Style Reference, Style Analysis, Generated Post, Status")
    elif response.status_code == 422:
        print("⚠️  Table 'AI_Artist' already exists or there's a schema conflict.")
        print(f"   Response: {response.text}")
    else:
        print(f"❌ Failed to create table: {response.status_code}")
        print(response.text)

if __name__ == "__main__":
    create_ai_artist_table()
