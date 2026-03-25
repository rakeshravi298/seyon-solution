import os
import uuid
import io
import base64
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from PIL import Image as PILImage
from dotenv import load_dotenv
from google import genai
from google.genai.types import GenerateContentConfig, Part

# Load environment variables
load_dotenv()

import batch_pipeline

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['RESULT_FOLDER'] = 'static/results'
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['RESULT_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

def get_genai_client():
    # Exactly from your code snippet
    # Using 'global' location as requested
    return genai.Client(
        vertexai=True,
        project=os.environ.get('GOOGLE_CLOUD_PROJECT'),
        location="global"
    )

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    if file and file.filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS:
        filename = secure_filename(f"{uuid.uuid4()}_{file.filename}")
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return jsonify({
            'success': True,
            'filename': filename,
            'preview_url': f'/static/uploads/{filename}'
        })
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/generate', methods=['POST'])
def generate_ad():
    data = request.json
    filename = data.get('filename')
    style = data.get('style', 'Clean & Minimal')
    user_prompt = data.get('prompt', '')
    
    if not filename:
        return jsonify({'error': 'No image provided'}), 400

    input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    output_filename = f"ad_{uuid.uuid4().hex}.png"
    output_path = os.path.join(app.config['RESULT_FOLDER'], output_filename)

    try:
        client = get_genai_client()
        
        # Consistent image part for prompt grounding
        with open(input_path, "rb") as f:
            img_bytes = f.read()
        
        mime_type = "image/png" if filename.lower().endswith(".png") else "image/jpeg"
        # Using the Part from google.genai.types as in your snippet
        image_part = Part.from_bytes(data=img_bytes, mime_type=mime_type)

        # STEP 1: AI CREATIVE DIRECTOR PASS
        # We use Gemini 2.5 Flash to STRATEGICALLY analyze the product category and persona
        director_prompt = """
        ACT AS A WORLD-CLASS AD AGENCY CREATIVE DIRECTOR.
        Analyze this specific product. 
        1. Identify the product's primary category and ideal brand persona (e.g., Rugged & Outdoorsy, Sleek & High-Tech, Cozy & Residential, or Professional & Executive).
        2. Based on that persona, describe a unique, cinematic, and highly effective advertisement setting to place this product in.
        3. Do NOT default to "Luxury" unless it's perfect for this item. Use the demographic's natural environment.
        4. Return a JSON object: {"persona": "...", "background_setting": "..."}
        """
        director_resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[image_part, director_prompt]
        )
        
        import json, re
        match = re.search(r'\{.*\}', director_resp.text, re.DOTALL)
        brief = json.loads(match.group()) if match else {"persona": "Professional", "background_setting": "a sleek, modern executive office"}
        
        unique_persona = brief.get('persona', 'Professional')
        unique_setting = brief.get('background_setting', 'a high-end studio')

        # STEP 2: NATIVE IMAGE SYNTHESIS PASS
        professional_prompt = f"""
        ACT AS A PROFESSIONAL PHOTOGRAPHER.
        TASK: Generate a world-class integrated advertisement for this product.
        
        1. THE PRODUCT: The attached specific subject must remain 100% consistent.
        2. THE THEME: {unique_persona}. Style match: {style}.
        3. THE SCENE: {unique_setting}. 
        4. NO TEXT: Do NOT render any text, headlines, logos, or writing of any kind on the image.
        5. {user_prompt}. Cinematic studio lighting, global illumination, and high-fidelity rendering.
        """

        # Using your exact model choice: gemini-2.5-flash-image
        MODEL_ID = "gemini-2.5-flash-image"

        # Using the exact GenerateContentConfig pattern you provided
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=(image_part, professional_prompt),
            config=GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
                candidate_count=1,
            ),
        )

        # Extract and save the high-fidelity ad
        image_found = False
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                gen_img = PILImage.open(io.BytesIO(part.inline_data.data))
                gen_img.save(output_path)
                image_found = True
                break
        
        if not image_found:
             text_resp = response.text if hasattr(response, 'text') else "No image modality returned."
             return jsonify({'error': 'No image in response. AI said: ' + text_resp}), 500

        return jsonify({
            'success': True,
            'ad_url': f'/static/results/{output_filename}',
            'ai_prompt': professional_prompt,
            'brief': brief,
            'model': MODEL_ID
        })

    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

@app.route('/batch_generate', methods=['POST'])
def batch_generate():
    data = request.json
    folder_path = data.get('folder_path')
    style = data.get('style', 'Clean & Minimal')
    
    if not folder_path:
        return jsonify({'error': 'No folder path provided'}), 400
    
    if not os.path.exists(folder_path):
        return jsonify({'error': 'Folder path does not exist on the server'}), 400

    try:
        # 1. Ensure bucket exists
        bucket_name = os.environ.get('STAGING_BUCKET', f"{os.environ.get('GOOGLE_CLOUD_PROJECT')}-batch-staging")
        batch_pipeline.ensure_bucket_exists(bucket_name)
        
        # 2. Prepare and Upload
        input_uri, job_id = batch_pipeline.prepare_batch_input(folder_path, bucket_name, style)
        
        if not input_uri:
            return jsonify({'error': 'No valid images found in the folder.'}), 400
            
        # 3. Start Job
        job_name = batch_pipeline.run_batch_job(input_uri, bucket_name, job_id)
        
        return jsonify({
            'success': True,
            'job_id': job_id,
            'job_name': job_name,
            'message': 'Batch job submitted successfully. Processing may take some time.'
        })

    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
