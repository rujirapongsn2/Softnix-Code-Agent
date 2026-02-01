# Softnix Code Agent

[![PyPI Version](https://img.shields.io/pypi/v/softnix-code-agent)](https://pypi.org/project/softnix-code-agent)
[![Python Version](https://img.shields.io/badge/python-3.12%2B-blue)](https://www.python.org/downloads/release/python-3120/)
[![License](https://img.shields.io/github/license/softnix/softnix-code-agent)](https://github.com/softnix/softnix-code-agent/blob/main/LICENSE)

**Multi-provider CLI coding assistant with OpenAI API support.**

Softnix Code Agent is a fork of Mistral Vibe, enhanced to support multiple LLM providers including OpenAI-compatible APIs. It provides a conversational interface to your codebase, allowing you to use natural language to explore, modify, and interact with your projects.

## Key Features

- **Multi-Provider Support**: Connect to Mistral AI, OpenAI, or any OpenAI-compatible API (DeepSeek, LM Studio, Ollama, etc.)
- **Interactive Chat**: Conversational AI agent that understands your requests
- **Powerful Toolset**: File manipulation, code searching, bash execution, and more
- **OpenAI API Compatible**: Use any provider that supports the OpenAI API format

## Quick Start

### Installation

```bash
# Using uv (recommended)
uv tool install softnix-code-agent

# Using pip
pip install softnix-code-agent
```

### Uninstall (to test local changes)

If you already installed the CLI (so `softnix-agent` is on PATH), uninstall it first to avoid
conflicts with your local source tree changes.

```bash
# If installed via uv tool
uv tool uninstall softnix-code-agent

# If installed via pip
pip uninstall softnix-code-agent
```

### Install from Source (for Development/Testing)

```bash
# Clone the repository
git clone https://github.com/softnix/softnix-code-agent.git
cd softnix-code-agent

# Install runtime + dev dependencies
uv sync --all-extras --group dev
```

Run the CLI directly from the repo:

```bash
uv run softnix-agent
uv run softnix-agent-acp
```

### Usage

```bash
# Start interactive session
softnix-agent

# Run with initial prompt
softnix-agent "Refactor the main function in src/main.py"

# Programmatic mode
softnix-agent --prompt "Analyze this codebase" --output json
```

## Configuration

### OpenAI API Provider Setup

To use OpenAI or any OpenAI-compatible provider, add a provider configuration to your `~/.softnix/config.toml`:

```toml
[[providers]]
name = "openai"
api_base = "https://api.openai.com/v1"
api_key_env_var = "OPENAI_API_KEY"
backend = "openai"

[[providers]]
name = "deepseek"
api_base = "https://api.deepseek.com/v1"
api_key_env_var = "DEEPSEEK_API_KEY"
backend = "openai"

[[providers]]
name = "local-llm"
api_base = "http://localhost:1234/v1"  # LM Studio, Ollama, etc.
api_key_env_var = ""  # Local models often don't need API keys
backend = "openai"

[[models]]
name = "gpt-4o"
provider = "openai"
input_price = 2.5
output_price = 10.0

[[models]]
name = "deepseek-chat"
provider = "deepseek"
input_price = 0.07
output_price = 1.10

[[models]]
name = "local-model"
provider = "local-llm"
alias = "default"
```

### Environment Variables

Set your API keys:

```bash
export OPENAI_API_KEY="your-openai-api-key"
export DEEPSEEK_API_KEY="your-deepseek-api-key"
export MISTRAL_API_KEY="your-mistral-api-key"
```

Or use the setup command:

```bash
softnix-agent --setup
```

## Backends

The agent supports three backend types:

- **`mistral`**: Native Mistral AI API using the official Mistral SDK
- **`openai`**: OpenAI API format using the official OpenAI SDK (recommended for most providers)
- **`generic`**: Generic HTTP backend for custom implementations

### Provider Compatibility

| Provider | Backend | Notes |
|----------|---------|-------|
| OpenAI | `openai` | Full support |
| DeepSeek | `openai` | Full support including reasoning |
| Mistral AI | `mistral` or `openai` | Use `mistral` for best compatibility |
| LM Studio | `openai` | Local OpenAI-compatible server |
| Ollama | `openai` | Use with OpenAI compatibility mode |
| Azure OpenAI | `openai` | Set `api_base` to your Azure endpoint |

## Project Structure

```
softnix_code_agent/
├── cli/           # Command-line interface and TUI
├── core/          # Core agent logic, tools, LLM backends
│   └── llm/
│       └── backend/
│           ├── mistral.py    # Mistral AI backend
│           ├── openai.py     # OpenAI-compatible backend
│           └── generic.py    # Generic HTTP backend
├── acp/           # Agent Client Protocol support
└── setup/         # Onboarding and configuration
```

## Commands

- `softnix-agent` - Start interactive session
- `softnix-agent --setup` - Configure API keys
- `softnix-agent --prompt "..."` - Run in programmatic mode
- `softnix-agent --continue` - Continue last session
- `softnix-agent --agent plan` - Use plan agent (read-only)

## Built-in Tools

- `read_file` - Read file contents
- `write_file` - Write or create files
- `search_replace` - Search and replace in files
- `grep` - Search code with patterns
- `bash` - Execute shell commands
- `todo` - Manage todo lists
- `ask_user_question` - Interactive user questions
- `task` - Delegate to subagents

## Differences from Mistral Vibe

1. **Multi-Provider Support**: Added native OpenAI backend for broader compatibility
2. **Flexible Configuration**: Support for custom reasoning field names
3. **Local Model Support**: Easy configuration for LM Studio, Ollama, and other local servers
4. **Renamed**: All `vibe` references changed to `softnix`
5. **Project Home**: Config directory changed from `~/.vibe` to `~/.softnix`

## License

Apache License 2.0 - See [LICENSE](LICENSE) file

## Acknowledgments

This project is a fork of [Mistral Vibe](https://github.com/mistralai/mistral-vibe) by Mistral AI.
