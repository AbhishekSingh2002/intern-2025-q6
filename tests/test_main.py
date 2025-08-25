import pytest
import time
import threading
from unittest.mock import patch, Mock
import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from main import TokenBucket, RateLimitedChatbot, RateLimitedException

class TestTokenBucket:
    
    def test_initialization(self):
        """Test token bucket initialization."""
        bucket = TokenBucket(capacity=10, refill_rate=5, refill_period=60)
        assert bucket.capacity == 10
        assert bucket.tokens == 10
        assert bucket.refill_rate == 5
        assert bucket.refill_period == 60
    
    def test_consume_success(self):
        """Test successful token consumption."""
        bucket = TokenBucket(capacity=10, refill_rate=5)
        
        assert bucket.consume(1) == True
        assert bucket.tokens == 9
        
        assert bucket.consume(5) == True
        assert bucket.tokens == 4
    
    def test_consume_insufficient_tokens(self):
        """Test token consumption when insufficient tokens."""
        bucket = TokenBucket(capacity=5, refill_rate=5)
        
        # Consume all tokens
        assert bucket.consume(5) == True
        assert bucket.tokens == 0
        
        # Try to consume more
        assert bucket.consume(1) == False
        assert bucket.tokens == 0
    
    def test_refill_mechanism(self):
        """Test token refill over time."""
        bucket = TokenBucket(capacity=10, refill_rate=10, refill_period=1.0)  # 1 second period
        
        # Consume all tokens
        bucket.consume(10)
        assert bucket.tokens == 0
        
        # Manually set last_refill to simulate time passage
        bucket.last_refill = time.time() - 1.5  # 1.5 seconds ago
        
        # Force refill check
        bucket._refill()
        
        # Should have refilled tokens
        assert bucket.tokens == 10  # Full refill after 1.5 seconds
    
    def test_get_status(self):
        """Test getting bucket status."""
        bucket = TokenBucket(capacity=10, refill_rate=5, refill_period=60)
        bucket.consume(3)
        
        status = bucket.get_status()
        
        assert status["current_tokens"] == 7
        assert status["capacity"] == 10
        assert status["refill_rate"] == 5
        assert status["refill_period"] == 60
        assert "time_until_next_refill" in status
    
    def test_thread_safety(self):
        """Test thread safety of token bucket."""
        bucket = TokenBucket(capacity=100, refill_rate=10)
        results = []
        
        def consume_tokens():
            for _ in range(10):
                results.append(bucket.consume(1))
        
        # Create multiple threads
        threads = [threading.Thread(target=consume_tokens) for _ in range(5)]
        
        # Start all threads
        for thread in threads:
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        # Check results
        successful_consumptions = sum(results)
        assert successful_consumptions <= 100  # Can't exceed capacity
        assert bucket.tokens == 100 - successful_consumptions

class TestRateLimitedChatbot:
    
    @pytest.fixture
    def chatbot(self):
        return RateLimitedChatbot("test_api_key", memory_k=2, rate_limit=5, rate_period=60)
    
    def test_initialization(self, chatbot):
        """Test chatbot initialization."""
        assert chatbot.conversation_count == 0
        status = chatbot.get_rate_limit_status()
        assert status["capacity"] == 5
        assert status["current_tokens"] == 5
    
    @patch('main.ChatOpenAI')
    def test_chat_within_limit(self, mock_chat_anthropic, chatbot):
        """Test chat functionality within rate limit."""
        # Mock the chat model
        mock_response = Mock()
        mock_response.content = "Hello! How can I help you?"
        mock_chat_anthropic.return_value.return_value = mock_response
        chatbot.chat_model = mock_chat_anthropic.return_value
        
        response = chatbot.chat("Hello")
        
        assert response == "Hello! How can I help you?"
        assert chatbot.conversation_count == 1
        
        # Check that token was consumed
        status = chatbot.get_rate_limit_status()
        assert status["current_tokens"] == 4
    
    @patch('main.ChatOpenAI')
    def test_chat_rate_limit_exceeded(self, mock_chat_anthropic, chatbot):
        """Test rate limit enforcement."""
        # Mock the chat model
        mock_response = Mock()
        mock_response.content = "Response"
        mock_chat_anthropic.return_value.return_value = mock_response
        chatbot.chat_model = mock_chat_anthropic.return_value
        
        # Consume all tokens
        for i in range(5):
            response = chatbot.chat(f"Message {i+1}")
            assert "Response" in response
        
        # Next request should be rate limited
        with pytest.raises(RateLimitedException):
            chatbot.chat("This should be rate limited")
    
    def test_get_conversation_history(self, chatbot):
        """Test conversation history retrieval."""
        # Initially empty
        history = chatbot.get_conversation_history()
        assert history == "No conversation history."
        
        # Add some messages manually for testing
        chatbot.memory.chat_memory.add_user_message("Test message")
        chatbot.memory.chat_memory.add_ai_message("Test response")
        
        history = chatbot.get_conversation_history()
        assert "User: Test message" in history
        assert "Assistant: Test response" in history
    
    def test_clear_memory(self, chatbot):
        """Test memory clearing."""
        # Add some data
        chatbot.memory.chat_memory.add_user_message("Test")
        chatbot.conversation_count = 3
        
        # Clear memory
        chatbot.clear_memory()
        
        assert len(chatbot.memory.chat_memory.messages) == 0
        assert chatbot.conversation_count == 0
