# Deployment Guide: AWS S3 File Upload Application

Follow these steps to deploy the application on an AWS EC2 instance (Ubuntu) with S3 integration.

## 1. Create S3 Bucket
1. Log in to the **AWS Management Console**.
2. Navigate to **S3** and click **Create bucket**.
3. Enter a unique **Bucket name** (e.g., `my-secure-upload-bucket-2024`).
4. Select your preferred **Region**.
5. Keep "Block all public access" **On** (The app uses IAM roles, so the bucket doesn't need to be public).
6. Click **Create bucket**.

## 2. Configure IAM Role
1. Navigate to **IAM** > **Policies** > **Create policy**.
2. Click **JSON** and paste the content from `iam_policy.json` (Replace `YOUR_BUCKET_NAME` with your actual bucket name).
3. Name it `S3UploadPolicy` and create it.
4. Navigate to **IAM** > **Roles** > **Create role**.
5. Select **AWS service** and choice **EC2**.
6. Search for and attach the `S3UploadPolicy` you just created.
7. Name the role `EC2S3UploadRole` and create it.

## 3. Launch EC2 Instance
1. Navigate to **EC2** > **Instances** > **Launch instances**.
2. Choose **Ubuntu Server 22.04 LTS**.
3. Select an instance type (e.g., `t2.micro` for free tier).
4. Select/Create a **Key pair**.
5. In **Network settings**, ensure **Allow HTTP traffic from the internet** is checked.
6. Under **Advanced details**, find **IAM instance profile** and select `EC2S3UploadRole`.
7. Launch the instance.

## 4. Prepare Security Group
1. Go to your instance's **Security Groups**.
2. Edit **Inbound rules**.
3. Add a rule: **Custom TCP**, Port **5000**, Source **0.0.0.0/0** (or your IP).
4. Save rules.

## 5. Install Python & Dependencies
Connect to your EC2 via SSH:
```bash
sudo apt update
sudo apt install python3-pip python3-venv -y

# Clone your code or transfer it to the server
# cd Upload_App

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## 6. Configure Environment Variables
Create a `.env` file in the project root:
```bash
S3_BUCKET_NAME=your-bucket-name
AWS_REGION=your-region-code (e.g., us-east-1)
FLASK_SECRET_KEY=generate-a-random-string
```

## 7. Run the Application
### Development Mode:
```bash
python3 app.py
```
The app will be accessible at `http://YOUR_EC2_PUBLIC_IP:5000`

### Production Mode (Recommended):
Use Gunicorn to run the app reliably:
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## 8. Logging and Monitoring
- App logs will be printed to the terminal or handled by your logger.
- Verify uploads by checking your S3 bucket in the AWS console.
