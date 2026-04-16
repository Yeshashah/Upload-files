import os
import uuid
import logging
from flask import Flask, render_template, request, jsonify, flash
import boto3
from botocore.exceptions import NoCredentialsError, PartialCredentialsError, ClientError
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'default-secret-key-for-dev')

# Configuration
S3_BUCKET = os.environ.get('S3_BUCKET_NAME')
AWS_REGION = os.environ.get('AWS_REGION', 'ap-south-1')
AWS_ACCESS_KEY = os.environ.get('AWS_ACCESS_KEY_ID')
AWS_SECRET_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')

MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB limit
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'docx', 'doc', 'xls', 'xlsx', 'zip'}

app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Initialize S3 client
try:
    if AWS_ACCESS_KEY and AWS_SECRET_KEY:
        logger.info("Initializing S3 client with explicit credentials")
        s3_client = boto3.client(
            's3',
            region_name=AWS_REGION,
            aws_access_key_id=AWS_ACCESS_KEY,
            aws_secret_access_key=AWS_SECRET_KEY
        )
    else:
        logger.info("Initializing S3 client with default credential provider (IAM Role/local config)")
        s3_client = boto3.client('s3', region_name=AWS_REGION)
except Exception as e:
    logger.error(f"Failed to initialize S3 client: {e}")
    s3_client = None

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def generate_unique_filename(filename):
    ext = filename.rsplit('.', 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}_{secure_filename(filename)}"
    return unique_name

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if not s3_client:
        return jsonify({'error': 'S3 client not initialized. Check AWS configuration.'}), 500

    if 'files' not in request.files:
        return jsonify({'error': 'No file part in the request'}), 400

    files = request.files.getlist('files')
    
    if not files or files[0].filename == '':
        return jsonify({'error': 'No files selected for upload'}), 400

    uploaded_files = []
    errors = []

    for file in files:
        if file and allowed_file(file.filename):
            try:
                unique_name = generate_unique_filename(file.filename)
                
                # Upload to S3
                s3_client.upload_fileobj(
                    file,
                    S3_BUCKET,
                    unique_name,
                    ExtraArgs={
                        "ContentType": file.content_type
                    }
                )
                
                uploaded_files.append({
                    'original_name': file.filename,
                    's3_key': unique_name
                })
                logger.info(f"Successfully uploaded {file.filename} as {unique_name} to {S3_BUCKET}")
                
            except ClientError as e:
                logger.error(f"S3 ClientError uploading {file.filename}: {e}")
                errors.append(f"Failed to upload {file.filename}: {str(e)}")
            except Exception as e:
                logger.error(f"Unexpected error uploading {file.filename}: {e}")
                errors.append(f"Internal error uploading {file.filename}")
        else:
            errors.append(f"File type not allowed for {file.filename}")

    if errors and not uploaded_files:
        return jsonify({'error': 'Upload failed', 'details': errors}), 400
    
    return jsonify({
        'message': 'Upload completed' if not errors else 'Upload completed with some errors',
        'uploaded_files': uploaded_files,
        'errors': errors
    }), 200

@app.route('/files', methods=['GET'])
def list_files():
    if not s3_client:
        return jsonify({'error': 'S3 client not initialized'}), 500

    try:
        response = s3_client.list_objects_v2(Bucket=S3_BUCKET)
        files = []
        if 'Contents' in response:
            for obj in response['Contents']:
                files.append({
                    'key': obj['Key'],
                    'last_modified': obj['LastModified'].isoformat(),
                    'size': obj['Size']
                })
        
        # Sort by last modified descending
        files.sort(key=lambda x: x['last_modified'], reverse=True)
        
        return jsonify({'files': files}), 200
    except ClientError as e:
        logger.error(f"Error listing files from S3: {e}")
        return jsonify({'error': str(e)}), 500
    except Exception as e:
        logger.error(f"Unexpected error listing files: {e}")
        return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Ensure S3_BUCKET is set
    if not S3_BUCKET:
        logger.warning("S3_BUCKET_NAME environment variable is not set!")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
