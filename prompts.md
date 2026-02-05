# Smart Cloner Prompts

This file stores the prompts used to set up the Smart Cloner project and its specialized tools.

## 1. Project Initialization
**Purpose:** Setting up the base folder structure and environment configuration.

> Create a project folder structure for a **"Smart Cloner"** agent that recreates viral videos with new products/characters.
> 
> Create the following folders in my current workspace:
> 
> 1. `inputs/` - Where I'll put reference videos and photos
> 2. `outputs/` - Where generated images, videos, and music will go
> 3. `tools/` - For any helper scripts
> 4. `.agent/` - For agent configuration
> 
> Inside `.agent/`, also create:
> - `skills/` folder
> - `workflows/` folder
> 
> Also create:
> - An empty `.env` file (for API keys later)
> 
> Just create the folders and confirm what you made.

---

## 2. Video Analysis Script (SEALCaM Framework)
**Purpose:** Creating the `analyze_video.py` tool to parse input videos scene-by-scene using the Gemini API.

> Create a tool script called `analyze_video.py` in the `tools/` folder.
> 
> This script should:
> 
> 1. **Setup**: Load the `GOOGLE_API_KEY` from the `.env` file in the root directory.
> 2. **Input**: Accept a video filename as a command-line argument. The script should look for this file inside the `inputs/` folder.
> 3. **Processing**: Use the Gemini API to upload the video file, wait for the processing to complete, and then send a prompt for analysis.
> 4. **Framework**: Use the **SEALCaM** framework to break down the video scene-by-scene. 
> 
> The analysis must extract for each scene:
> - **Scene description**
> - **S**ubject (main focus)
> - **E**nvironment/setting
> - **A**ction (what motion occurs)
> - **L**ighting style
> - **Ca**mera angle/movement
> - **M**usic/sound description
> - **Approximate duration**
> 
> 5. **Output**: Format the entire analysis as a valid YAML structure. Save the result as a `.yaml` file in the `outputs/` folder, using the same base name as the input video.

---

## 3. Product Recreation Prompts
**Purpose:** Using the video analysis and a reference photo to generate AI image and video prompts for a new product.

> Based on the video analysis we just did, create prompts for recreating this video with my new product/character.
> 
> Look at my reference photo in `inputs/` - this is what I want to swap into the video.
> 
> For each scene from the analysis, create:
> 
> 1. **An IMAGE PROMPT** - for generating a static frame with NanoBanana Pro
> 2. **A VIDEO PROMPT** - for animating that frame with Kling 2.6
> 
> Each prompt should:
> - Keep the same environment, lighting, and camera angle from the original
> - Replace the original subject with my new product/character
> - Describe the action/motion clearly for the video prompt
> 
> Format the prompts in a clear list so we can use them in the next steps.

---

## 4. Airtable Tracking Setup
**Purpose:** Setting up an Airtable database to track scenes, prompts, and generated assets.

> Set up Airtable to track our creative cloning project.
> 
> Create a table called "Scenes" with these columns:
> 
> | Field Name | Field Type | Purpose |
> |------------|------------|---------|
> | Project Name | Single line text | Groups scenes by project name |
> | scene | Single line text | Scene identifier like "Scene 1 - Title" |
> | start_image_prompt | Long text | The image generation prompt |
> | video_prompt | Long text | The video motion prompt |
> | start_image | Attachment | Where the generated image will go |
> | scene_video | Attachment | Where the generated video will go |
> 
> Then log the prompts we just created into this table.
> 
> I'll give you my Airtable API key and base ID.

---

## 5. Image Generation Script (NanoBanana Pro)
**Purpose:** Creating a script to generate product images using Kie.ai and automatically logging them to Airtable.

> Create a Python script called `generate_images.py` in the `tools/` folder.
> 
> This script should generate images using the **NanoBanana Pro** model via **Kie.ai API**.
> 
> The script needs to:
> 
> 1. **Upload reference images** (like product photos) to **CatBox** to get a public URL.
> 2. **Generate images using NanoBanana Pro**:
>    - POST to `https://api.kie.ai/api/v1/jobs/createTask`
>    - Model: `"nano-banana-pro"`
>    - Include: `prompt`, `image_input` (reference URLs), `aspect_ratio`, `resolution`
>    - Poll for completion, then get the result URL.
> 3. **Log the generated image to Airtable**:
>    - Find the matching scene record by **Project Name** and **scene name**.
>    - Update the `"start_image"` field with the image URL as an attachment.
> 
> Load API keys from the `.env` file:
> - `KIE_API_KEY`
> - `AIRTABLE_API_KEY`
> - `AIRTABLE_BASE_ID`
> 
> Print friendly progress messages at each step.

---

## 6. Video Generation Script (Kling 2.6)
**Purpose:** Creating a script to generate cinematic videos using Kling 2.6 by pulling start images from Airtable and logging results back.

> Create a Python script called `generate_videos.py` in the `tools/` folder.
> 
> This script should generate videos using **Kling 2.6 (image-to-video)** via **Kie.ai API**.
> 
> ⚠️ **IMPORTANT:** Video generation costs money. Always ask the user for approval BEFORE generating any videos.
> 
> The script needs to:
> 
> 1. **Get the image URL from Airtable**:
>    - Fetch the scene record from Airtable using **Project Name** and **scene name**.
>    - Get the URL from the `"start_image"` attachment field (this is the image we generated in Step 5).
> 
> 2. **Generate video from that image using Kling 2.6**:
>    - POST to `https://api.kie.ai/api/v1/jobs/createTask`
>    - Model: `"kling-2.6/image-to-video"`
>    - **CRITICAL:** The `"image_urls"` field in the payload MUST contain the image URL fetched from Airtable.
>    - Poll for completion (wait 2-4 minutes).
>    - Get the result video URL.
> 
> 3. **Log the generated video to Airtable**:
>    - Update the same scene record.
>    - Set the `"scene_video"` field with the video URL as an attachment.
> 
> 4. **Download the video locally**:
>    - Save the generated video file to the `outputs/` folder.
> 
> Load API keys from the `.env` file:
> - `KIE_API_KEY`
> - `AIRTABLE_API_KEY`
> - `AIRTABLE_BASE_ID`
> 
> Print friendly progress messages at each step.

---

## 7. Video Concatenation Script (FFmpeg)
**Purpose:** Creating a local tool to combine multiple video clips into a single final video with optional background music.

> Create a Python script called `combine_all.py` in the `tools/` folder.
> 
> This script should combine multiple video clips into one final video using **FFmpeg**.
> 
> The script needs to:
> 
> 1. **Take a list of video files**: Provide the clips generated in previous steps.
> 2. **Concatenate them using FFmpeg**:
>    - Create a text file listing all the video paths.
>    - Use FFmpeg **concat demuxer** to join them.
>    - Example command: `ffmpeg -f concat -safe 0 -i videos.txt -c copy output.mp4`
> 3. **Optionally add background music**:
>    - If a music file is provided, overlay it on the video.
>    - Add a **2-second fade-out** at the end so the music doesn't cut abruptly.
>    - Use the `-shortest` flag so the audio stops when the video ends.
> 4. **Save the final video** to the `outputs/` folder.
> 5. **Clean up temporary files**: Remove the `videos.txt` list file and any intermediate files.
> 
> **Requirements**:
> - FFmpeg must be installed on the system.
> - Print friendly progress messages.
> - Handle errors gracefully (e.g., if FFmpeg fails, show the error message).
> 
> **Note**: This is a local tool using FFmpeg - no API keys or costs involved.

---

## 8. Skill Packaging (SKILL.md)
**Purpose:** Packaging the entire Smart Cloner workflow into a reusable skill for future sessions.

> Package everything we've built today into a reusable skill. Create a `SKILL.md` file in `.agent/skills/smart-cloner/SKILL.md`.
> 
> The skill file should include:
> 
> 1. **YAML Frontmatter** at the top:
>    ```yaml
>    ---
>    name: Smart Cloner
>    description: A framework for recreating viral videos with new products using AI-driven analysis and generation.
>    ---
>    ```
> 2. **Overview**: What does this skill help the user accomplish?
> 3. **Folder Structure**: Explain what each folder is for (`inputs/`, `outputs/`, `tools/`, `.agent/`).
> 4. **Environment Variables**: Document all required keys in `.env`.
> 5. **Available Tools**: List any scripts/tools we created and what they do.
> 6. **API/Integration Details**: Document any APIs used including:
>    - Endpoints
>    - Required parameters
>    - Example payloads
> 7. **Database/Storage Schema**: Document the Airtable 'Scenes' table structure.
> 8. **Quick Start**: Simple instructions to get started.
> 
> Make the skill file comprehensive enough that a future Antigravity session can read it and know exactly how to run this workflow without any additional context.

---

## 9. AI Artist Character Consistency
**Purpose:** Creating an automated "Style Cloning" workflow that puts a specific character (AI Artist) into various scenes/styles found on Pinterest.

> Create a Python script called `generate_artist_post.py` in the `tools/` folder.
> 
> This script should use **Character Consistency** techniques to generate photos of a specific "AI Artist" based on style/pose references.
> 
> The script needs to:
> 
> 1. **Identify the Master Identity**:
>    - Use a local path or Airtable URL for the "Master Reference" image (an actual picture of the character).
> 
> 2. **Analyze the Style/Pose Reference**:
>    - Take a Pinterest URL or local image as the "Style Reference".
>    - Use **Gemini API** to analyze the style reference and extract a descriptive prompt (lighting, outfit, pose, background).
> 
> 3. **Generate the Image**:
>    - POST to Kie.ai using a model that supports character consistency (e.g., `nano-banana-pro` or `ideogram-character`).
>    - **CRITICAL:** Pass both the Master ID and the Style Reference as `image_input`.
>    - Combine the character's name with the Gemini-generated style prompt.
> 
> 4. **Log to Airtable**:
>    - Create a new record in a table named `AI_Artist`.
>    - Log the source URL, the style analysis, the original style reference, and the final generated image.
> 
> Load API keys from the `.env` file.
> 
> Print friendly progress messages at each step.
