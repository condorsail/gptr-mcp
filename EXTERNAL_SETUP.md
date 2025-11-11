# Using External GPT Researcher

This guide explains how to configure the MCP server to connect to an externally hosted GPT Researcher instance instead of running research locally.

## Why Use External GPT Researcher?

- **Centralized Configuration**: Manage all GPT Researcher settings in one place
- **Resource Optimization**: Offload research processing to a dedicated server
- **IP Management**: Use your external server's IP for web research instead of local resources
- **Shared Infrastructure**: Multiple MCP instances can connect to the same research backend

## Configuration

### 1. Update Environment Variables

Edit your `.env` file and add the following:

```bash
# Enable external mode
GPTR_USE_EXTERNAL=true

# Your external GPT Researcher URL
GPTR_EXTERNAL_URL=http://your-external-server:8000

# Optional: Request timeout in seconds (default: 300)
GPTR_EXTERNAL_TIMEOUT=300
```

### 2. API Key Requirements

When using external mode, the MCP server no longer needs local API keys for research (OpenAI, Tavily, etc.) since the external server handles that. However:

- **If using Docker/SSE mode**: You may still need `OPENAI_API_KEY` for other MCP operations
- **The external server**: Must have all necessary API keys configured

You can optionally remove or comment out these in your local `.env`:
```bash
# Not needed locally when using external mode
# OPENAI_API_KEY=...
# TAVILY_API_KEY=...
```

## External GPT Researcher API Requirements

Your external GPT Researcher server must expose the following HTTP endpoints:

### Required Endpoints

#### 1. Health Check
```
GET /health
Response: { "status": "healthy" }
```

#### 2. Research Endpoint
```
POST /api/research
Content-Type: application/json

Request Body:
{
  "query": "Your research query",
  "report_type": "research_report",
  "report_source": "web"
}

Response:
{
  "context": "Research context text...",
  "sources": [
    {
      "url": "https://example.com",
      "title": "Source Title",
      "content": "Source content..."
    }
  ],
  "source_urls": ["https://example.com", ...]
}
```

#### 3. Quick Search Endpoint
```
POST /api/search
Content-Type: application/json

Request Body:
{
  "query": "Search query"
}

Response:
{
  "results": [
    {
      "url": "https://example.com",
      "title": "Result Title",
      "snippet": "Result snippet..."
    }
  ]
}
```

#### 4. Report Generation Endpoint
```
POST /api/report
Content-Type: application/json

Request Body:
{
  "query": "Original query",
  "context": "Research context",
  "custom_prompt": "Optional custom prompt"
}

Response:
{
  "report": "Generated report content..."
}
```

## Customizing the External Client

If your external GPT Researcher uses different endpoints or response formats, you can modify the `external_client.py` file:

### Example: Different Endpoint Structure

```python
# In external_client.py, update the endpoint URLs:

async def conduct_research(self) -> None:
    # Change from /api/research to your endpoint
    endpoint = f"{self.base_url}/custom/research/endpoint"
    # ... rest of the method
```

### Example: Different Response Format

```python
# In external_client.py, update the response parsing:

data = response.json()

# If your API returns data in a different structure:
self.context = data.get("research_data", {}).get("text", "")
self.sources = data.get("research_data", {}).get("citations", [])
```

## Testing Your Setup

### 1. Test External Server Connectivity

```bash
# Test health endpoint
curl http://your-external-server:8000/health

# Expected response:
# {"status": "healthy"}
```

### 2. Test Research Endpoint

```bash
curl -X POST http://your-external-server:8000/api/research \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is artificial intelligence?",
    "report_type": "research_report",
    "report_source": "web"
  }'
```

### 3. Start the MCP Server

```bash
python server.py
```

You should see:
```
Using EXTERNAL GPT Researcher client
🚀 GPT Researcher MCP Server starting with stdio transport...
Initialized external client connecting to: http://your-external-server:8000
```

### 4. Test with Claude Desktop

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "gptr-mcp": {
      "command": "python",
      "args": ["/absolute/path/to/server.py"],
      "env": {
        "GPTR_USE_EXTERNAL": "true",
        "GPTR_EXTERNAL_URL": "http://your-external-server:8000"
      }
    }
  }
}
```

Then ask Claude to perform research, and it will use your external server!

## Troubleshooting

### Connection Refused / Timeout

**Problem**: Cannot connect to external server

**Solutions**:
1. Verify the external server is running: `curl http://your-server:8000/health`
2. Check firewall settings allow connections
3. Verify the URL in `GPTR_EXTERNAL_URL` is correct
4. Try increasing `GPTR_EXTERNAL_TIMEOUT` for slow networks

### API Endpoint Errors

**Problem**: Getting 404 or 500 errors from external API

**Solutions**:
1. Verify your external GPT Researcher exposes the required endpoints
2. Check the endpoint paths in `external_client.py` match your server
3. Review external server logs for errors
4. Test endpoints directly with curl to verify they work

### Response Format Mismatch

**Problem**: MCP server crashes with parsing errors

**Solutions**:
1. Check the response format from your external API
2. Update `external_client.py` to match your API's response structure
3. Add logging to see the actual response: `logger.info(f"Response: {data}")`

### Still Using Local Research

**Problem**: Server is still running research locally

**Solutions**:
1. Verify `GPTR_USE_EXTERNAL=true` is set in your `.env`
2. Check the server logs for "Using EXTERNAL GPT Researcher client"
3. Make sure you restarted the MCP server after changing configuration

## Security Considerations

### Authentication

If your external GPT Researcher requires authentication:

1. Add auth configuration to `.env`:
```bash
GPTR_EXTERNAL_API_KEY=your_api_key
```

2. Update `external_client.py` to include auth headers:
```python
headers = {
    "Authorization": f"Bearer {os.getenv('GPTR_EXTERNAL_API_KEY')}"
}

response = await client.post(endpoint, json=payload, headers=headers)
```

### HTTPS/TLS

For production use, always use HTTPS:

```bash
GPTR_EXTERNAL_URL=https://your-secure-server.com
```

### Network Security

- Use VPN or private network for internal deployments
- Configure firewall rules to restrict access to external server
- Consider using mutual TLS for additional security

## Advanced: Load Balancing

If you have multiple external GPT Researcher instances, you can implement load balancing:

1. Set up a load balancer (nginx, HAProxy, AWS ALB, etc.)
2. Point `GPTR_EXTERNAL_URL` to the load balancer
3. The load balancer distributes requests across multiple backend servers

## Need Help?

- **External API doesn't match**: Share your API documentation and we can customize `external_client.py`
- **Different authentication**: Describe your auth method and we can integrate it
- **Custom requirements**: Open an issue with details about your setup
