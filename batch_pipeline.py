import os
import time
import json
import uuid
from typing import List
from google import genai
from google.cloud import storage
from google.genai.types import GenerateContentConfig, Part
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

PROJECT_ID = os.environ.get('GOOGLE_CLOUD_PROJECT')
LOCATION = os.environ.get('GOOGLE_CLOUD_LOCATION', 'us-central1')
# For batching, we need a GCS bucket. 
# We'll try to use one named after the project if not provided.
STAGING_BUCKET = os.environ.get('STAGING_BUCKET', f"{PROJECT_ID}-batch-staging")

def get_genai_client():
    return genai.Client(
        vertexai=True,
        project=PROJECT_ID,
        location="global" # Using global as in app.py
    )

def ensure_bucket_exists(bucket_name):
    storage_client = storage.Client(project=PROJECT_ID)
    try:
        bucket = storage_client.get_bucket(bucket_name)
        print(f"Using existing bucket: {bucket_name}")
    except Exception:
        print(f"Creating bucket: {bucket_name}")
        bucket = storage_client.create_bucket(bucket_name, location=LOCATION)
    return bucket

def upload_to_gcs(bucket_name, local_path, remote_path):
    storage_client = storage.Client(project=PROJECT_ID)
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(remote_path)
    blob.upload_from_filename(local_path)
    return f"gs://{bucket_name}/{remote_path}"

def prepare_batch_input(image_folder: str, bucket_name: str, style: str = "Clean & Minimal"):
    """
    Scans a folder for images, uploads them to GCS, and creates a JSONL input file.
    """
    job_id = uuid.uuid4().hex[:8]
    input_records = []
    
    allowed_extensions = {'.png', '.jpg', '.jpeg', '.webp'}
    images = [f for f in os.listdir(image_folder) if os.path.splitext(f)[1].lower() in allowed_extensions]
    
    if not images:
        print("No images found in the folder.")
        return None, None

    print(f"Found {len(images)} images. Uploading to GCS...")
    
    # Base prompt consolidating the two-step logic from app.py
    # We ask the model to do analysis and generation in one go
    base_prompt = f"""
    ACT AS A WORLD-CLASS AD AGENCY CREATIVE DIRECTOR AND PHOTOGRAPHER.
    
    TASK:
    1. ANALYZE this specific product image. Identify the primary category and ideal brand persona.
    2. DESCRIBE a unique, cinematic background setting for this product.
    3. GENERATE a world-class integrated advertisement image. 
       - Style: {style}.
       - Preserving the product 100% exactly as in the input.
       - Place it in the identified background setting.
       - USE cinematic studio lighting and high-fidelity rendering.
       - NO TEXT: Do not render any text, logos, or writing.
    
    Return the generated advertisement as an IMAGE modality.
    """

    for img_name in images:
        local_path = os.path.join(image_folder, img_name)
        remote_path = f"batch_jobs/{job_id}/inputs/{img_name}"
        gcs_uri = upload_to_gcs(bucket_name, local_path, remote_path)
        
        # Determine mime type
        ext = os.path.splitext(img_name)[1].lower()
        mime_type = "image/png" if ext == ".png" else "image/jpeg"
        
        # Create the JSONL record for Gemini Batch API
        # Format: {"contents": [{"role": "user", "parts": [{"file_uri": "...", "mime_type": "..."}, {"text": "..."}]}]}
        record = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"file_uri": gcs_uri, "mime_type": mime_type},
                        {"text": base_prompt}
                    ]
                }
            ]
        }
        input_records.append(json.dumps(record))

    # Save JSONL locally then upload
    jsonl_filename = f"requests_{job_id}.jsonl"
    with open(jsonl_filename, "w") as f:
        f.write("\n".join(input_records))
    
    jsonl_gcs_uri = upload_to_gcs(bucket_name, jsonl_filename, f"batch_jobs/{job_id}/input.jsonl")
    os.remove(jsonl_filename)
    
    return jsonl_gcs_uri, job_id

def run_batch_job(input_uri: str, bucket_name: str, job_id: str):
    client = get_genai_client()
    output_uri = f"gs://{bucket_name}/batch_jobs/{job_id}/results"
    
    print(f"Starting Batch Job: {job_id}")
    # Using gemini-1.5-flash for batch as it is highly stable and supported for batch
    # The user's 'gemini-2.5-flash-image' might work if it supports batch, 
    # but 1.5-flash is a safe bet for batch multimodal.
    # I will try to use the user's model if they have a specific preference, 
    # but for now I'll use 2.0-flash if possible or 1.5-flash.
    
    # We check for MODEL_ID from environment or use what app.py uses
    model_id = os.environ.get('BATCH_MODEL_ID', 'gemini-2.5-flash-image')
    
    try:
        # Create a batch prediction job
        # Note: The 'google-genai' SDK syntax for batch:
        job = client.batches.create(
            model=model_id,
            src=input_uri,
            dest=output_uri
        )
        print(f"Job created. ID: {job.name}")
        return job.name
    except Exception as e:
        print(f"Error starting batch job: {e}")
        return None

def monitor_job(job_name: str):
    client = get_genai_client()
    print(f"Monitoring job: {job_name}...")
    while True:
        job = client.batches.get(name=job_name)
        print(f"Status: {job.state}")
        if job.state in ['SUCCEEDED', 'FAILED', 'CANCELLED']:
            break
        time.sleep(30)
    return job.state

def download_results(job_id: str, bucket_name: str, local_dest: str):
    storage_client = storage.Client(project=PROJECT_ID)
    bucket = storage_client.bucket(bucket_name)
    blobs = bucket.list_blobs(prefix=f"batch_jobs/{job_id}/results/")
    
    os.makedirs(local_dest, exist_ok=True)
    
    count = 0
    for blob in blobs:
        if blob.name.endswith(".jsonl"):
            # Result JSONL contains the model responses
            print(f"Parsing result file: {blob.name}")
            content = blob.download_as_text()
            for line in content.splitlines():
                if not line.strip(): continue
                result = json.loads(line)
                # Check for image in response
                # Format: result['response']['candidates'][0]['content']['parts']
                try:
                    parts = result['response']['candidates'][0]['content']['parts']
                    for part in parts:
                        if 'inline_data' in part:
                            # Save binary image
                            import base64
                            img_data = base64.b64decode(part['inline_data']['data'])
                            # Use original filename if possible, otherwise uuid
                            out_name = f"result_{uuid.uuid4().hex}.png"
                            with open(os.path.join(local_dest, out_name), "wb") as f:
                                f.write(img_data)
                            count += 1
                except Exception as e:
                    print(f"Error parsing line: {e}")
    
    print(f"Downloaded {count} images to {local_dest}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run batch ad generation on a folder of images.")
    parser.add_argument("folder", help="Path to the folder containing product images")
    parser.add_argument("--style", default="Clean & Minimal", help="Ad style preset")
    parser.add_argument("--wait", action="store_true", help="Wait for job completion")
    
    args = parser.parse_args()
    
    ensure_bucket_exists(STAGING_BUCKET)
    input_uri, job_id = prepare_batch_input(args.folder, STAGING_BUCKET, args.style)
    
    if input_uri:
        job_name = run_batch_job(input_uri, STAGING_BUCKET, job_id)
        if job_name and args.wait:
            status = monitor_job(job_name)
            if status == 'SUCCEEDED':
                dest_folder = os.path.join("static", "batch_results", job_id)
                download_results(job_id, STAGING_BUCKET, dest_folder)
            else:
                print(f"Job ended with status: {status}")
        elif job_name:
            print(f"\nBatch job submitted successfully.")
            print(f"Job Name: {job_name}")
            print(f"You can monitor it using: python batch_pipeline.py --monitor {job_name}")
