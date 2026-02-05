# Smart Cloner Pro 🎨

Smart Cloner Pro is a high-performance AI automation suite designed to generate consistent character posts from Pinterest references. By maintaining 100% identity consistency while adopting styles, poses, and lighting from reference images, it empowers creators to scale their AI persona's social presence with a "one-click" workflow.

## 🚀 Key Features

- **🎯 One-Click Clipper**: A custom browser bookmarklet that captures high-res Pinterest data instantly.
- **☁️ Cloud-Native Intake**: Seamless integration with n8n and Airtable for distributed data handling.
- **🧠 Expert Style Analysis**: Leverages Google Gemini to extract "Aesthetic DNA" (fabrics, camera settings, lighting).
- **👷 Dedicated Python Worker**: Asynchronous processing pipeline using Kie.ai (nano-banana-pro) for high-fidelity image synthesis.
- **🗃️ Headless CMS**: Uses Airtable as a centralized dashboard for monitoring and quality control.

## 🛠️ Tech Stack

- **Language**: Python 3.10+
- **Orchestration**: n8n
- **Database**: Airtable
- **AI Models**: Google Gemini (Analysis) & Kie.ai Nano-Banana-Pro (Generation)

## 📦 Setup & Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/Byk3y/persona-cloner-automation.git
   cd persona-cloner-automation
   ```

2. **Configure Environment Variables**:
   Create a `.env` file in the root directory:
   ```env
   GOOGLE_API_KEY=your_key
   KIE_API_KEY=your_key
   AIRTABLE_API_KEY=your_key
   AIRTABLE_BASE_ID=your_id
   DEFAULT_MASTER_URL=your_character_url
   ```

3. **Install Dependencies**:
   ```bash
   pip install requests pillow python-dotenv google-generativeai
   ```

4. **Run the Worker**:
   ```bash
   python3 tools/process_new_posts.py
   ```

## 📐 Architecture

1. **Intake**: Browser Bookmarklet ➔ n8n Webhook ➔ Airtable.
2. **Analysis**: Python Worker ➔ Gemini Vision API.
3. **Generation**: Python Worker ➔ Kie.ai Nano-Banana-Pro.
4. **Delivery**: Kie.ai ➔ Python Worker ➔ Airtable (Final Result).

---
*Developed for the next generation of AI content creators.*
