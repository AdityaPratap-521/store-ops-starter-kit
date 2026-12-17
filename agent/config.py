
import os

from dotenv import load_dotenv

load_dotenv()

# Mock Store API configuration
STORE_API_URL = os.getenv(
    "STORE_API_URL", "http://127.0.0.1:8100"
).rstrip("/")

# HTTP request configuration
REQUEST_TIMEOUT = 10.0
MAX_RETRIES = 3
RETRY_DELAY = 1.0

# Write verification configuration
PRICE_WRITE_RETRIES = 1
STATUS_VERIFICATION_DELAY = 2.1

# Trace configuration
TRACE_DIR = "traces"

# Groq LLM configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b",
)