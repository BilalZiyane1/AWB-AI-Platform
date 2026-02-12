"""Test each step independently to find the bottleneck."""
import time
import sys

sys.path.insert(0, r"C:\Users\b.ziyane\Desktop\new\backend")

# Step 1: PDF extraction
print(f"[{time.strftime('%H:%M:%S')}] Step 1: Extracting PDF text...")
sys.stdout.flush()
t = time.time()
from services.pdf_service import extract_text_from_pdf
text = extract_text_from_pdf(r"C:\Users\b.ziyane\Desktop\new\backend\sample_loan_application.pdf")
print(f"  Done in {time.time()-t:.1f}s — {len(text)} chars extracted")
print(f"  First 200 chars: {text[:200]}")
sys.stdout.flush()

# Step 2: LLM JSON extraction
print(f"\n[{time.strftime('%H:%M:%S')}] Step 2: Calling Llama 3.2 for JSON extraction...")
sys.stdout.flush()
t = time.time()
from services.llama_service import invoke_llm_json

prompt = f"Extract the applicant information from this loan application:\n\n{text[:3000]}"
system = 'Extract these fields as JSON only. No extra text.\n{"full_name":"string","email":"string","national_id":"string","monthly_income":number,"requested_loan_amount":number,"employment_status":"string","employer_name":"string or null","existing_loans":integer,"credit_score":integer 0-900}\nReturn ONLY the JSON object.'

try:
    result = invoke_llm_json(system, prompt)
    print(f"  Done in {time.time()-t:.1f}s")
    print(f"  Result: {result}")
except Exception as e:
    print(f"  FAILED in {time.time()-t:.1f}s: {e}")
sys.stdout.flush()

# Step 3: Quick LLM text call (explanation)
print(f"\n[{time.strftime('%H:%M:%S')}] Step 3: Testing simple LLM text call...")
sys.stdout.flush()
t = time.time()
from services.llama_service import invoke_llm
try:
    resp = invoke_llm("Reply in one sentence.", "Say hello.")
    print(f"  Done in {time.time()-t:.1f}s: {resp}")
except Exception as e:
    print(f"  FAILED in {time.time()-t:.1f}s: {e}")

print(f"\n[{time.strftime('%H:%M:%S')}] All steps completed.")
