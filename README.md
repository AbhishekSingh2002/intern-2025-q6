# Rate-Limited Chatbot with OpenAI

A production-ready chatbot implementation featuring in-memory token bucket rate limiting for OpenAI's API, with proper error handling for rate limits and quota management.

## 🚀 Features

- 🤖 **OpenAI Integration** - Works with GPT-3.5-turbo model
- 🪣 **Token Bucket Algorithm** - Configurable capacity and refill rate
- 🔒 **Thread-Safe** - Safe for concurrent access with proper locking
- ⏱️ **Precise Rate Limiting** - Configurable requests per time period
- 💾 **Conversation Memory** - Maintains context of last N exchanges
- 📊 **Rate Limit Status** - Real-time monitoring of rate limit status
- 🛡️ **Robust Error Handling** - Comprehensive error management for API issues
- 📝 **Structured Logging** - JSON-formatted logs for observability

## 🏗️ Project Structure

```
intern-2025-q6/
├── src/
│   └── main.py           # Main application code with rate limiting
├── tests/
│   └── test_main.py      # Test cases
├── .env.example          # Example environment variables
├── demo.py               # Demo script showing rate limiting in action
├── requirements.txt      # Project dependencies
└── README.md             # This file
```

## 🛠️ Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/intern-2025-q6.git
   cd intern-2025-q6
   ```
   
   Or create a new project and copy the files:
   ```bash
   mkdir my-chatbot && cd my-chatbot
   # Copy the project files here
   ```

2. **Set up a virtual environment** (recommended)
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\Activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   
   Or install the latest versions:
   ```bash
   pip install openai python-dotenv structlog
   ```

4. **Configure environment variables**
   ```bash
   # Create a .env file with your OpenAI API key
   echo "OPENAI_API_KEY=your_api_key_here" > .env
   ```
   
   Replace `your_api_key_here` with your actual OpenAI API key. Make sure your account has sufficient quota.

## 🚦 Usage

### Running the Chatbot
```bash
python -m src.main
```

### Available Commands
- `help` - Show available commands
- `clear` - Clear conversation memory
- `history` - View conversation history
- `status` - Show rate limit status
- `test-limit` - Test rate limiting
- `quit`/`exit` - Exit the application

### Running Tests
```bash
pytest tests/ -v
```

### Running the Demo
```bash
python demo.py
```

## 🚨 Rate Limiting

The chatbot implements a token bucket algorithm for rate limiting:

```python
# Example: 3 requests per 30 seconds
chatbot = RateLimitedChatbot(
    api_key="your-api-key",
    rate_limit=3,      # 3 requests
    rate_period=30.0,  # per 30 seconds
    memory_k=4         # remember last 4 exchanges
)
```

## 📚 API Reference

### `TokenBucket` Class
Implements the token bucket algorithm for rate limiting.

**Parameters:**
- `capacity` (int): Maximum number of tokens in the bucket
- `refill_rate` (float): Number of tokens to add per refill period
- `refill_period` (float): Time period for refill in seconds (default: 60.0)

### `RateLimitedChatbot` Class
Chatbot with built-in rate limiting for OpenAI's API.

**Parameters:**
- `api_key` (str): OpenAI API key
- `memory_k` (int): Number of conversation exchanges to remember (default: 4)
- `rate_limit` (int): Maximum requests per rate_period (default: 10)
- `rate_period` (float): Time period for rate limit in seconds (default: 60.0)
- `model_name` (str): OpenAI model to use (default: "gpt-3.5-turbo")
- `max_tokens` (int): Maximum tokens in response (default: 500)
- `temperature` (float): Response randomness (0.0 to 2.0, default: 0.7)

## 🔄 Rate Limiting Details

The token bucket algorithm works as follows:

1. **Initial State**: Bucket starts full (capacity = rate_limit)
2. **Request Handling**:
   - Each request consumes 1 token
   - If tokens are available, request is processed
   - If no tokens, request is rejected with 429 status
3. **Refill Mechanism**:
   - Tokens are refilled continuously based on time elapsed
   - Refill rate = (elapsed_time / rate_period) * rate_limit

## 🧪 Testing

Run the full test suite:
```bash
pytest tests/ -v --cov=src --cov-report=term-missing
```

Test coverage includes:
- Token bucket mechanics
- Thread safety
- Rate limit enforcement
- Error handling
- Memory management

## 📝 License

MIT License - See [LICENSE](LICENSE) for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a new Pull Request

## 📧 Contact

For questions or feedback, please open an issue or contact [your-email@example.com](mailto:your-email@example.com)

## Setup

1. Create a virtual environment (recommended):
   ```bash
   # Windows
   python -m venv venv
   .\venv\Scripts\activate
   
   # macOS/Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the project root with your OpenAI API key:
   ```
   OPENAI_API_KEY=your_api_key_here
   ```
   
   Or set it as an environment variable:
   ```bash
   # Windows
   set OPENAI_API_KEY=your_api_key_here
   
   # macOS/Linux
   export OPENAI_API_KEY=your_api_key_here
   ```

## Running the Chatbot

To start the chatbot:
```bash
python -m src.main
```

## Demo

Run the automated rate limiting demo:
```bash
python demo.py
```


## Usage Example

```python
from src.main import RateLimitedChatbot, RateLimitedException
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize the chatbot
chatbot = RateLimitedChatbot(
    api_key=os.getenv("OPENAI_API_KEY"),  # Load from environment
    rate_limit=10,      # 10 requests
    rate_period=60.0,   # per 60 seconds
    model_name="gpt-3.5-turbo"  # or "gpt-4"
)

try:
    response = chatbot.chat("Hello!")
    print(response)
except RateLimitedException as e:
    print(f"Rate limited! Retry after {e.retry_after:.1f} seconds")
```

## Project Structure

```
intern-2025-q6/
├── src/
│   └── main.py           # Main implementation
├── tests/
│   └── test_main.py      # Unit tests
├── demo.py               # Demo script
├── requirements.txt      # Dependencies
├── .env                 # Environment variables (create this)
└── README.md            # This file
```

## Available Models

The chatbot supports all OpenAI chat models. By default, it uses `gpt-3.5-turbo`. To use a different model, specify it when initializing the chatbot:

```python
chatbot = RateLimitedChatbot(
    api_key="your_api_key",
    model_name="gpt-4",  # or any other OpenAI chat model
    rate_limit=10,
    rate_period=60.0
)
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
