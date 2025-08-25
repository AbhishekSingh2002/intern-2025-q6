"""
Demo script showing rate limiting functionality.
"""
import os
import time
from dotenv import load_dotenv
from src.main import RateLimitedChatbot, RateLimitedException

def demo():
    try:
        load_dotenv()
        
        # Debug: Print environment variables
        print("Current working directory:", os.getcwd())
        print("Environment variables:", os.environ.get("OPENAI_API_KEY") is not None)
        
        # Use environment variable for API key
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("Error: OPENAI_API_KEY not found in environment variables")
            print("Please ensure you have a .env file with OPENAI_API_KEY=your_api_key")
            return
            
        # Create chatbot with very low rate limit for demo (3 requests per 30 seconds)
        chatbot = RateLimitedChatbot(api_key, memory_k=4, rate_limit=3, rate_period=30.0)
        
        print("=== Rate Limiting Demo ===")
        print("Rate limit: 3 requests per 30 seconds")
        print("This demo will show rate limiting in action.\n")
        
        demo_messages = [
            "Hello, can you help me understand rate limiting?",
            "What happens when I send too many requests?",
            "This is my third request in quick succession.",
            "This fourth request should trigger rate limiting!",
            "And this fifth request will definitely be blocked."
        ]
        
        for i, message in enumerate(demo_messages, 1):
            print(f"Request {i}: {message}")
            
            try:
                response = chatbot.chat(message)
                print(f"✓ Success: {response[:100]}...")
                
                # Show rate limit status
                status = chatbot.get_rate_limit_status()
                print(f"   Tokens remaining: {status['current_tokens']}/{status['capacity']}")
                
            except RateLimitedException as e:
                print(f"✗ Rate limited! Retry after {e.retry_after:.1f} seconds")
                
                # Show what happens when we wait
                if i == 4:  # Wait for the 4th request
                    print(f"   Waiting {e.retry_after:.1f} seconds...")
                    time.sleep(e.retry_after + 1)  # Wait a bit longer
                    
                    print("   Trying again after waiting:")
                    try:
                        response = chatbot.chat(message)
                        print(f"   ✓ Success after waiting: {response[:50]}...")
                    except Exception as ex:
                        print(f"   ✗ Still failed: {ex}")
            
            except Exception as e:
                print(f"✗ Error: {str(e)}")
                import traceback
                traceback.print_exc()
            
            print("-" * 50)
            time.sleep(1)  # Small delay between requests for demo clarity
            
    except Exception as e:
        print(f"Error in demo: {str(e)}")
        import traceback
        traceback.print_exc()
        return
    

if __name__ == "__main__":
    demo()
