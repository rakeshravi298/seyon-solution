# AdCraft Studio — AI-Powered Advertisement Generator

A modern, web-based application designed for a stationery company to generate professional ad creatives using AI.

## Features
- **Modern UI**: A premium, state-of-the-art interface with glassmorphism and modern typography.
- **Smart Upload**: Simple drag-and-drop or select product images (JPG, PNG, WEBP).
- **AI Background Removal**: Automatically isolates the product from its original background.
- **Creative Ad Generation**: Generates contextual backgrounds based on presets (**Clean & Minimal**, **Bold & Vibrant**, **Warm & Lifestyle**).
- **High Resolution Outputs**: Professional grade ad creatives in 1:1 or 16:9 aspect ratios.

## Google Cloud Authentication

This application uses **Vertex AI** for product analysis (Gemini) and background generation (Imagen 3). 
To run it, make sure you have the following set up:

1.  **Google Cloud Project**: Have a project with **Vertex AI API** enabled.
3.  **Authentication**:
    Create a `.env` file in the root directory and add your GCP project ID:
    ```env
    GOOGLE_CLOUD_PROJECT=your-project-id
    GOOGLE_CLOUD_LOCATION=us-central1
    ```
    Alternatively, set the environment variable:
    ```bash
    $env:GOOGLE_CLOUD_PROJECT="your-project-id"  # For PowerShell
    ```

## Step-by-Step setup:

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Application**:
   ```bash
   python app.py
   ```

3. **Access the App**:
   Open `http://localhost:5000` in your browser.

## Technical Details
- **Gemini 1.5 Pro/Flash**: Used for image analysis and generating contextual background prompts.
- **Imagen 3**: Used for generating high-quality creative backgrounds for stationery products.
- **rembg & Pillow**: Used for background removal and layering the original product safely onto the AI-generated background to maintain faithfulness.

---
&copy; 2026 AdCraft Studio.
