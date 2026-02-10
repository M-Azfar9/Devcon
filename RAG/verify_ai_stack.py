
import os
import django
import sys
from pathlib import Path

# Add project root to sys.path
project_root = Path(__file__).resolve().parent.parent
sys.path.append(str(project_root))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "EventManagement.settings")
django.setup()

import numpy as np
from chatbot.services.embedding_service import EmbeddingService
from chatbot.services.llm_service import LLMService

def test_imports():
    print("Testing imports...")
    try:
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        from langchain_huggingface import HuggingFaceEndpoint
        print("✅ LangChain imports successful")
    except ImportError as e:
        print(f"❌ LangChain imports failed: {e}")

def test_embedding_service_init():
    print("\nTesting EmbeddingService initialization...")
    try:
        service = EmbeddingService()
        if service.is_configured:
            print("✅ EmbeddingService initialized and configured (API key found)")
        else:
            print("⚠️ EmbeddingService initialized but not configured (API key missing)")
    except Exception as e:
        print(f"❌ EmbeddingService initialization failed: {e}")

def test_llm_service_init():
    print("\nTesting LLMService initialization...")
    try:
        service = LLMService()
        if service.is_configured:
            print("✅ LLMService initialized and configured (API token found)")
        else:
            print("⚠️ LLMService initialized but not configured (API token missing)")
    except Exception as e:
        print(f"❌ LLMService initialization failed: {e}")

if __name__ == "__main__":
    test_imports()
    test_embedding_service_init()
    test_llm_service_init()
