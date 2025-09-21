"""
Quick test for Groq API integration status.
"""
import sys
import os
from pathlib import Path

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Environment variables loaded from .env file")
except ImportError:
    print("⚠️  python-dotenv not available, using system environment variables only")

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

def test_groq_client():
    """Test Groq client standalone."""
    try:
        # Check if API key is available
        api_key = os.getenv("GROQ_API_KEY")
        if api_key:
            masked_key = api_key[:8] + "..." + api_key[-4:] if len(api_key) > 12 else "***"
            print(f"✅ GROQ_API_KEY found: {masked_key}")
        else:
            print("❌ GROQ_API_KEY not found in environment variables")
            return False
        
        from frameworks.groq_client import GroqClient
        
        print("✅ GroqClient import successful")
        
        # Test model validation
        client = GroqClient()
        
        available_models = client.AVAILABLE_MODELS
        print(f"✅ Available models loaded: {len(available_models)} models")
        
        # Test model switching
        client.set_model("llama-3.1-8b-instant")
        print(f"✅ Model switching works: {client.model}")
        
        return True
        
    except Exception as e:
        print(f"❌ GroqClient test failed: {e}")
        return False


def test_schemas():
    """Test schemas module."""
    try:
        from schemas import BookMeta, ChapterInfo, OneHourBookOutput
        
        print("✅ Schemas import successful")
        
        # Test creating BookMeta
        book_meta = BookMeta(
            title="Test Book",
            author="Test Author",
            is_public_domain=True
        )
        
        print(f"✅ BookMeta creation works: {book_meta.title}")
        
        return True
        
    except Exception as e:
        print(f"❌ Schemas test failed: {e}")
        return False


def test_config():
    """Test configuration loading."""
    try:
        from utils.io import load_config
        
        config = load_config("configs/settings.yaml")
        llm_config = config.get("llm", {})
        
        print("✅ Configuration loading successful")
        print(f"   Provider: {llm_config.get('provider', 'Unknown')}")
        print(f"   Model: {llm_config.get('model', 'Unknown')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("🧪 GROQ INTEGRATION TEST")
    print("=" * 40)
    
    tests = [
        ("Groq Client", test_groq_client),
        ("Schemas", test_schemas),
        ("Configuration", test_config)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n🔍 Testing {test_name}...")
        if test_func():
            passed += 1
        
    print(f"\n📊 RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Groq integration is working correctly.")
        return 0
    else:
        print("⚠️  Some tests failed. Check the errors above.")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)