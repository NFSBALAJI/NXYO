# nyxo-backend

## Packaging

This project uses modern Python packaging standards with `pyproject.toml`. The legacy `setup.py` is maintained for backward compatibility but should not be used directly.

### Building the package

```bash
# Install build dependencies
pip install build

# Build wheel and source distribution
python -m build

# Or use the packaging script
./package.sh -t all
```

### Development setup

```bash
# Install in development mode
pip install -e .
```

## Configuration

### Chat API Timeout

The chat API includes a configurable timeout mechanism to prevent long-running requests from hanging indefinitely.

#### Environment Variables

- `CHAT_API_TIMEOUT_SECONDS`: Maximum duration for chat API requests in seconds (default: 360 = 6 minutes)

#### Example Configuration

Add this to your `.env` file:

```env
CHAT_API_TIMEOUT_SECONDS=360
```

#### How It Works

When a chat request is made:

1. The API will execute the workflow with the specified timeout
2. If the request completes within the timeout, the normal response is returned
3. If the request exceeds the timeout, the API returns: `{"error": "Request timed out, try again later"}`
4. The timeout applies to the entire workflow execution, including all LLM calls and database operations

### Rate Limiting and Retry Handling

The application includes automatic retry mechanisms for handling OpenAI API rate limits (HTTP 429 errors). This is particularly important for the `create_planned_answer_node` and `database_node` functions that communicate with OpenAI.

#### Environment Variables

You can configure the retry behavior using the following environment variables:

- `RATE_LIMIT_MAX_RETRIES`: Maximum number of retry attempts when encountering HTTP 429 errors (default: 3)
- `RATE_LIMIT_SLEEP_SECONDS`: Sleep duration in seconds between retries (default: 30)

#### Example Configuration

Add these to your `.env` file:

```env
RATE_LIMIT_MAX_RETRIES=3
RATE_LIMIT_SLEEP_SECONDS=30
```

#### How It Works

When the application encounters an HTTP 429 rate limit error from OpenAI:

1. It will automatically retry the request up to `RATE_LIMIT_MAX_RETRIES` times
2. Between each retry, it will wait for `RATE_LIMIT_SLEEP_SECONDS` seconds
3. If all retries are exhausted, the original error is raised
4. Non-rate-limit errors are raised immediately without retrying

The retry mechanism is applied to:
- `create_planned_answer_node`: Handles analysis queries with planning and tool usage
- `database_node`: Handles database queries and SQL agent interactions

**Note**: Category decision nodes (`make_category_decision`, `make_query_type_decision`, `choose_role_to_answer_query`, `validate_output_of_query`) do not include retry mechanisms as they use predefined prompts with structured outputs and are unlikely to encounter rate limits.

#### Logging

Rate limit retry attempts are logged with warning level messages that include:
- Current attempt number
- Total number of attempts
- Sleep duration