
import os
import shutil
import cv2
import gridfs
from flask import Flask, request, render_template, send_file, jsonify
from pymongo import MongoClient
from bson.objectid import ObjectId
from PIL import Image
import io

# --- Configuration ---
app = Flask(__name__)

# Connect to local MongoDB
try:
    client = MongoClient("mongodb://localhost:27017/")
    db = client.flipbook_factory
    fs = gridfs.GridFS(db)
    # Test connection
    client.server_info()
    print("MongoDB connection successful.")
except Exception as e:
    print(f"Error connecting to MongoDB: {e}")
    # Exit or handle the error appropriately if the DB is essential

TEMP_PROCESSING_DIR = "temp_processing_space"

# --- Core Processing Functions ---

def extract_frames(video_path, frame_rate, temp_dir):
    if not os.path.exists(temp_dir):
        os.makedirs(temp_dir)

    video_capture = cv2.VideoCapture(video_path)
    if not video_capture.isOpened():
        raise IOError(f"Could not open video file: {video_path}")

    video_fps = video_capture.get(cv2.CAP_PROP_FPS)
    capture_interval = int(video_fps / frame_rate) if frame_rate > 0 else 1
    if capture_interval == 0: capture_interval = 1

    frame_count = 0
    saved_frame_count = 0
    while True:
        success, frame = video_capture.read()
        if not success: break
        if frame_count % capture_interval == 0:
            frame_filename = os.path.join(temp_dir, f"frame_{saved_frame_count:05d}.jpg")
            cv2.imwrite(frame_filename, frame)
            saved_frame_count += 1
        frame_count += 1

    video_capture.release()
    return saved_frame_count

def create_pdf_in_memory(temp_dir, num_frames):
    if num_frames == 0: return None

    images = []
    first_image = None
    for i in range(num_frames):
        frame_filename = os.path.join(temp_dir, f"frame_{i:05d}.jpg")
        if os.path.exists(frame_filename):
            image = Image.open(frame_filename).convert("RGB")
            if first_image is None:
                first_image = image
            else:
                images.append(image)

    if first_image:
        pdf_buffer = io.BytesIO()
        first_image.save(pdf_buffer, "PDF", save_all=True, append_images=images)
        pdf_buffer.seek(0)
        return pdf_buffer
    return None

# --- Flask Routes ---

@app.route('/')
def index():
    """Render the main upload page."""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_and_process():
    """Handle video upload, process it, and return a download link."""
    if 'video' not in request.files:
        return jsonify({"error": "No video file provided"}), 400

    video_file = request.files['video']
    if video_file.filename == '':
        return jsonify({"error": "No video file selected"}), 400

    try:
        frame_rate = int(request.form.get('frame_rate', 10))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid frame rate"}), 400

    # 1. Save uploaded video to a temporary local file
    if not os.path.exists(TEMP_PROCESSING_DIR):
        os.makedirs(TEMP_PROCESSING_DIR)
    
    temp_video_path = os.path.join(TEMP_PROCESSING_DIR, video_file.filename)
    video_file.save(temp_video_path)

    # Note: Storing the uploaded video in GridFS first and then reading it back
    # adds complexity. For this self-contained app, we'll process from a temp file.

    pdf_id = None
    try:
        # 2. Extract frames
        frames_dir = os.path.join(TEMP_PROCESSING_DIR, "frames")
        num_frames = extract_frames(temp_video_path, frame_rate, frames_dir)

        # 3. Create PDF in memory
        pdf_buffer = create_pdf_in_memory(frames_dir, num_frames)

        if pdf_buffer:
            # 4. Save PDF from memory to GridFS
            pdf_id = fs.put(pdf_buffer, filename=f"{os.path.splitext(video_file.filename)[0]}.pdf")
        else:
            return jsonify({"error": "Could not generate PDF, no frames extracted."}), 500

    except Exception as e:
        # Clean up and report error
        if os.path.exists(TEMP_PROCESSING_DIR):
            shutil.rmtree(TEMP_PROCESSING_DIR)
        return jsonify({"error": f"An error occurred during processing: {e}"}), 500
    finally:
        # 5. Clean up temporary files
        if os.path.exists(TEMP_PROCESSING_DIR):
            shutil.rmtree(TEMP_PROCESSING_DIR)

    # 6. Return download URL
    return jsonify({"download_url": f"/download/{pdf_id}"})

@app.route('/download/<file_id>')
def download_file(file_id):
    """Serve a file from GridFS for download."""
    try:
        grid_out = fs.get(ObjectId(file_id))
        return send_file(io.BytesIO(grid_out.read()), download_name=grid_out.filename, as_attachment=True, mimetype='application/pdf')
    except Exception as e:
        return jsonify({"error": f"Could not retrieve file: {e}"}), 404

if __name__ == '__main__':
    # Ensure the temp directory is clean on start, just in case
    if os.path.exists(TEMP_PROCESSING_DIR):
        shutil.rmtree(TEMP_PROCESSING_DIR)
    app.run(debug=True, port=5001)
