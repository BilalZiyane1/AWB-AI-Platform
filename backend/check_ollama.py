"""Quick Ollama health check."""
import urllib.request
import json
import sys

try:
    r = urllib.request.urlopen("http://localhost:11434/api/tags", timeout=5)
    d = json.loads(r.read())
    models = [m["name"] for m in d.get("models", [])]
    print(f"Ollama OK — Models: {models}")
except Exception as e:
    print(f"Ollama UNREACHABLE: {e}")
    sys.exit(1)
