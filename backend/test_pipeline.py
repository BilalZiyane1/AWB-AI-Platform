"""Quick test: POST the sample PDF to /analyze-loan and print progress."""
import urllib.request
import json
import time
import sys

PDF_PATH = r"C:\Users\b.ziyane\Desktop\new\backend\sample_loan_application.pdf"
URL = "http://localhost:8000/analyze-loan"

# Build multipart form data manually
import uuid
boundary = uuid.uuid4().hex
filename = "sample_loan_application.pdf"

with open(PDF_PATH, "rb") as f:
    pdf_data = f.read()

body = (
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
    f"Content-Type: application/pdf\r\n"
    f"\r\n"
).encode() + pdf_data + f"\r\n--{boundary}--\r\n".encode()

headers = {
    "Content-Type": f"multipart/form-data; boundary={boundary}",
}

req = urllib.request.Request(URL, data=body, headers=headers, method="POST")

print(f"[{time.strftime('%H:%M:%S')}] Sending PDF to /analyze-loan...")
sys.stdout.flush()

try:
    start = time.time()
    resp = urllib.request.urlopen(req, timeout=180)  # 3-minute timeout
    elapsed = time.time() - start
    result = json.loads(resp.read().decode())
    print(f"[{time.strftime('%H:%M:%S')}] SUCCESS in {elapsed:.1f}s:")
    print(json.dumps(result, indent=2))
except Exception as e:
    elapsed = time.time() - start
    print(f"[{time.strftime('%H:%M:%S')}] FAILED after {elapsed:.1f}s: {e}")
