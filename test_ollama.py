"""Test Ollama connection and response."""
import httpx
import base64
import io
from PIL import Image, ImageDraw

def test_ollama_connection():
    """Test basic Ollama connection."""
    print("Testing Ollama connection...")
    
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get("http://localhost:11434/api/tags")
            print(f"✓ Connection successful: {response.status_code}")
            print(f"✓ Models: {response.json()}")
            return True
    except httpx.ConnectError as e:
        print(f"✗ Connection failed: {e}")
        print("  → Make sure 'ollama serve' is running in another terminal")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def test_ollama_chat_text_only():
    """Test chat endpoint with text only."""
    print("\nTesting Ollama chat (text only)...")
    
    try:
        with httpx.Client(timeout=30.0) as client:
            payload = {
                "model": "llava:7b",
                "messages": [
                    {
                        "role": "user",
                        "content": "What is 2+2? Answer in one word."
                    }
                ],
                "stream": False
            }
            
            response = client.post(
                "http://localhost:11434/api/chat",
                json=payload
            )
            
            print(f"✓ Status: {response.status_code}")
            result = response.json()
            content = result.get("message", {}).get("content", "")
            print(f"✓ Response: {content[:100]}")
            return True
            
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def test_ollama_chat_with_image():
    """Test chat endpoint with image."""
    print("\nTesting Ollama chat (with image)...")
    
    try:
        # Create a simple test image
        img = Image.new('RGB', (100, 100), color='white')
        draw = ImageDraw.Draw(img)
        draw.text((10, 40), "TEST", fill='black')
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=85)
        img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        print(f"✓ Created test image: {len(img_base64)} bytes base64")
        
        with httpx.Client(timeout=60.0) as client:
            payload = {
                "model": "llava:7b",
                "messages": [
                    {
                        "role": "user",
                        "content": "Describe this image briefly.",
                        "images": [img_base64]
                    }
                ],
                "stream": False
            }
            
            print("  Sending request to Ollama...")
            response = client.post(
                "http://localhost:11434/api/chat",
                json=payload
            )
            
            print(f"✓ Status: {response.status_code}")
            result = response.json()
            content = result.get("message", {}).get("content", "")
            print(f"✓ Response: {content[:200]}")
            return True
            
    except httpx.TimeoutException:
        print("✗ Timeout: Model took too long to respond")
        print("  → First request may take 30-60 seconds as model loads")
        return False
    except httpx.HTTPStatusError as e:
        print(f"✗ HTTP Error {e.response.status_code}: {e.response.text[:200]}")
        return False
    except Exception as e:
        print(f"✗ Error: {type(e).__name__}: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Nexus Agent - Ollama Connection Test")
    print("=" * 50)
    
    # Run tests
    test1 = test_ollama_connection()
    if not test1:
        print("\n❌ Basic connection failed. Start Ollama first!")
        exit(1)
    
    test2 = test_ollama_chat_text_only()
    if not test2:
        print("\n❌ Text chat failed. Check Ollama logs!")
        exit(1)
    
    test3 = test_ollama_chat_with_image()
    if not test3:
        print("\n❌ Image chat failed. This is what Nexus uses!")
        exit(1)
    
    print("\n" + "=" * 50)
    print("✅ All tests passed! Ollama is working correctly.")
    print("=" * 50)
    print("\nYou can now run: streamlit run app.py")
