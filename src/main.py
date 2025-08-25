import os
import time
import threading
from typing import Dict, Optional
from dotenv import load_dotenv
import openai
from typing import List, Dict, Any, Optional
import structlog

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

class TokenBucket:
    """
    Thread-safe token bucket implementation for rate limiting.
    """
    
    def __init__(self, capacity: int, refill_rate: float, refill_period: float = 60.0):
        """
        Initialize token bucket.
        
        Args:
            capacity: Maximum number of tokens in bucket
            refill_rate: Number of tokens to add per refill_period
            refill_period: Time period for refill in seconds (default: 60s)
        """
        self.capacity = capacity
        self.tokens = capacity
        self.refill_rate = refill_rate
        self.refill_period = refill_period
        self.last_refill = time.time()
        self.lock = threading.Lock()
        
        logger.info(
            "Token bucket initialized",
            capacity=capacity,
            refill_rate=refill_rate,
            refill_period=refill_period
        )
    
    def _refill(self):
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_refill
        
        if elapsed >= self.refill_period:
            periods_elapsed = elapsed / self.refill_period
            tokens_to_add = int(periods_elapsed * self.refill_rate)
            
            if tokens_to_add > 0:
                old_tokens = self.tokens
                self.tokens = min(self.capacity, self.tokens + tokens_to_add)
                self.last_refill = now
                
                logger.info(
                    "Token bucket refilled",
                    tokens_added=tokens_to_add,
                    old_tokens=old_tokens,
                    new_tokens=self.tokens,
                    elapsed_seconds=elapsed
                )
    
    def consume(self, tokens: int = 1) -> bool:
        """
        Attempt to consume tokens from bucket.
        
        Args:
            tokens: Number of tokens to consume
            
        Returns:
            True if tokens were consumed, False if insufficient tokens
        """
        with self.lock:
            self._refill()
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                logger.info(
                    "Tokens consumed",
                    tokens_consumed=tokens,
                    remaining_tokens=self.tokens
                )
                return True
            else:
                logger.warning(
                    "Token consumption failed - insufficient tokens",
                    tokens_requested=tokens,
                    available_tokens=self.tokens
                )
                return False
    
    def get_status(self) -> Dict[str, any]:
        """Get current bucket status."""
        with self.lock:
            self._refill()
            time_until_next_refill = self.refill_period - (time.time() - self.last_refill)
            
            return {
                "current_tokens": self.tokens,
                "capacity": self.capacity,
                "refill_rate": self.refill_rate,
                "refill_period": self.refill_period,
                "time_until_next_refill": max(0, time_until_next_refill),
                "next_refill": self.last_refill + self.refill_period
            }

class RateLimitedException(Exception):
    """Exception raised when rate limit is exceeded."""
    
    def __init__(self, retry_after: Optional[float] = None):
        self.retry_after = retry_after
        super().__init__("Rate limit exceeded")

class RateLimitedChatbot:
    """
    Chatbot with rate limiting using token bucket algorithm.
    """
    
    def __init__(self, api_key: str, memory_k: int = 4, rate_limit: int = 10, rate_period: float = 60.0):
        """
        Initialize rate-limited chatbot.
        
        Args:
            api_key: OpenAI API key
            memory_k: Number of conversation exchanges to remember
            rate_limit: Maximum requests per rate_period
            rate_period: Time period for rate limit in seconds
        """
        self.api_key = api_key
        self.model_name = "gpt-3.5-turbo"
        self.max_tokens = 500
        self.temperature = 0.7
        self.memory = []
        self.memory_k = memory_k
        
        # Initialize the OpenAI client
        self.client = openai.OpenAI(api_key=api_key)
        
        # Initialize token bucket for rate limiting
        self.rate_limiter = TokenBucket(
            capacity=rate_limit,
            refill_rate=rate_limit,
            refill_period=rate_period
        )
        
        self.conversation_count = 0
        
        logger.info(
            "Rate-limited chatbot initialized",
            memory_k=memory_k,
            rate_limit=rate_limit,
            rate_period=rate_period
        )
    
    def chat(self, user_input: str) -> str:
        """
        Process user input with rate limiting.
        
        Args:
            user_input: User's message
            
        Returns:
            AI response string
            
        Raises:
            RateLimitedException: If rate limit is exceeded
        """
        # Check rate limit
        if not self.rate_limiter.consume():
            status = self.rate_limiter.get_status()
            retry_after = status['time_until_next_refill']
            logger.warning(
                "Rate limit exceeded",
                retry_after=retry_after,
                current_tokens=status['current_tokens'],
                capacity=status['capacity']
            )
            raise RateLimitedException(retry_after=retry_after)
        
        try:
            # Add user message to memory
            self.memory.append({"role": "user", "content": user_input})
            
            # Get recent messages based on memory_k
            recent_messages = self.memory[-self.memory_k:]
            
            # Generate response using the standard OpenAI API
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=recent_messages,
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            # Get the response content
            response_content = response.choices[0].message.content
            
            # Add assistant response to memory
            self.memory.append({"role": "assistant", "content": response_content})
            
            self.conversation_count += 1
            logger.info("Chat response generated", conversation_count=self.conversation_count)
            
            return response_content
            
        except openai.RateLimitError as e:
            error_msg = "Rate limit reached. Please try again later."
            logger.error("OpenAI rate limit error", error=str(e))
            return error_msg
            
        except openai.APIError as e:
            if "insufficient_quota" in str(e).lower():
                error_msg = "API quota exceeded. Please check your OpenAI account billing details."
                logger.error("OpenAI API quota exceeded", error=str(e))
                return error_msg
            else:
                error_msg = f"OpenAI API error: {str(e)}"
                logger.error("OpenAI API error", error=str(e))
                return error_msg
                
        except Exception as e:
            error_msg = f"An unexpected error occurred: {str(e)}"
            logger.error(
                "Error processing chat",
                conversation_count=self.conversation_count,
                error=str(e)
            )
            return error_msg
    
    def get_rate_limit_status(self) -> Dict[str, any]:
        """Get current rate limit status."""
        return self.rate_limiter.get_status()
    
    def get_conversation_history(self) -> str:
        """Get formatted conversation history."""
        messages = self.memory.chat_memory.messages
        if not messages:
            return "No conversation history."
        
        history = []
        for message in messages:
            if isinstance(message, HumanMessage):
                history.append(f"User: {message.content}")
            elif isinstance(message, AIMessage):
                history.append(f"Assistant: {message.content}")
        
        return "\n".join(history)
    
    def clear_memory(self):
        """Clear conversation memory."""
        self.memory.clear()
        self.conversation_count = 0
        logger.info("Conversation memory cleared")

def main():
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPEN_AI_API_KEY not found in environment variables. Please set it in your .env file or environment variables.")
    
    # Initialize chatbot with 10 requests per minute rate limit
    chatbot = RateLimitedChatbot(api_key, memory_k=4, rate_limit=10, rate_period=60.0)
    
    print("=== Rate-Limited Memory Chatbot ===")
    print("Rate limit: 10 requests per minute")
    print("Memory: Last 4 exchanges")
    print("Commands: 'quit', 'clear', 'history', 'status', 'test-limit'")
    print("-" * 60)
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            elif user_input.lower() == 'clear':
                chatbot.clear_memory()
                print("✓ Memory cleared!")
                continue
            elif user_input.lower() == 'history':
                history = chatbot.get_conversation_history()
                print("\n--- Conversation History ---")
                print(history)
                print("--- End History ---")
                continue
            elif user_input.lower() == 'status':
                status = chatbot.get_rate_limit_status()
                print(f"\n--- Rate Limit Status ---")
                print(f"Current tokens: {status['current_tokens']}/{status['capacity']}")
                print(f"Refill rate: {status['refill_rate']} tokens per {status['refill_period']} seconds")
                print(f"Time until next refill: {status['time_until_next_refill']:.1f} seconds")
                print("--- End Status ---")
                continue
            elif user_input.lower() == 'test-limit':
                print("\n--- Testing Rate Limit ---")
                print("Sending multiple rapid requests to test rate limiting...")
                
                for i in range(12):  # Send more than the limit
                    try:
                        response = chatbot.chat(f"Test message {i+1}")
                        print(f"✓ Request {i+1}: Success")
                    except RateLimitedException as e:
                        print(f"✗ Request {i+1}: Rate limited (retry after {e.retry_after:.1f}s)")
                        break
                    except Exception as e:
                        print(f"✗ Request {i+1}: Error - {e}")
                        break
                
                print("--- End Test ---")
                continue
            elif not user_input:
                print("Please enter a message.")
                continue
            
            # Regular chat
            try:
                response = chatbot.chat(user_input)
                print(f"\nAssistant: {response}")
            except RateLimitedException as e:
                print(f"\n🚫 Rate limit exceeded! Please wait {e.retry_after:.1f} seconds before trying again.")
            except Exception as e:
                print(f"\n❌ Error: {e}")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            logger.error("Unexpected error in main loop", error=str(e))
            print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    main()
