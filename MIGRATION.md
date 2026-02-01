# Migration Guide: Mistral Vibe to Softnix Code Agent

## Overview

This project is a fork of Mistral Vibe with the following key changes:
1. **Renamed** from `mistral-vibe` to `softnix-code-agent`
2. **OpenAI API Support**: Added native backend for OpenAI-compatible providers
3. **Home Directory**: Changed from `~/.vibe` to `~/.softnix`
4. **CLI Command**: Changed from `vibe` to `softnix-agent`

## Breaking Changes

### 1. Package Name
- **Old**: `mistral-vibe`
- **New**: `softnix-code-agent`

```bash
# Old
uv tool install mistral-vibe
vibe --help

# New
uv tool install softnix-code-agent
softnix-agent --help
```

### 2. Configuration Directory
- **Old**: `~/.vibe/`
- **New**: `~/.softnix/`

Files that need to be migrated:
- `~/.vibe/config.toml` → `~/.softnix/config.toml`
- `~/.vibe/.env` → `~/.softnix/.env`
- `~/.vibe/agents/` → `~/.softnix/agents/`
- `~/.vibe/prompts/` → `~/.softnix/prompts/`
- `~/.vibe/skills/` → `~/.softnix/skills/`
- `~/.vibe/logs/` → `~/.softnix/logs/`

**Migration script**:
```bash
# Backup old config
mv ~/.vibe ~/.vibe.backup

# Create new directory
mkdir -p ~/.softnix

# Copy files (if desired)
cp -r ~/.vibe.backup/* ~/.softnix/

# Update ignore file names
mv ~/.softnix/.vibeignore ~/.softnix/.softnixignore 2>/dev/null || true
```

### 3. Project Local Directory
- **Old**: `.vibe/` in project root
- **New**: `.softnix/` in project root

```bash
# Rename project-local directories
mv .vibe .softnix
```

### 4. Environment Variable
- **Old**: `VIBE_HOME`
- **New**: `SOFTNIX_HOME`

```bash
# Update your shell config
export SOFTNIX_HOME="$HOME/.softnix"
```

### 5. Python Imports
- **Old**: `from vibe import ...`
- **New**: `from softnix_code_agent import ...`

## New Features

### OpenAI Backend

The new `openai` backend provides native support for OpenAI-compatible APIs:

```toml
# ~/.softnix/config.toml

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
name = "local"
api_base = "http://localhost:1234/v1"
api_key_env_var = ""  # No API key needed for local models
backend = "openai"

[[models]]
name = "gpt-4o"
provider = "openai"

[[models]]
name = "deepseek-chat"
provider = "deepseek"

[[models]]
name = "local-model"
provider = "local"
alias = "default"
```

### Backend Comparison

| Backend | Best For | Notes |
|---------|----------|-------|
| `mistral` | Mistral AI API | Native Mistral SDK, best for Mistral models |
| `openai` | OpenAI, DeepSeek, Local models | OpenAI SDK, broad compatibility |
| `generic` | Custom HTTP implementations | HTTP-based, requires more setup |

## Backward Compatibility

### Still Supported
- All original Mistral Vibe tools (`read_file`, `write_file`, `grep`, `bash`, etc.)
- All agent profiles (`default`, `plan`, `accept-edits`, `auto-approve`)
- Skills system
- MCP server support
- Session management

### Not Changed
- Tool calling API
- Message format
- Configuration file format (TOML)
- System prompt format (Markdown)

## Quick Migration Checklist

1. [ ] Install new package: `uv tool install softnix-code-agent`
2. [ ] Migrate config: `mv ~/.vibe ~/.softnix`
3. [ ] Update environment: Change `VIBE_HOME` to `SOFTNIX_HOME`
4. [ ] Rename project dirs: `mv .vibe .softnix` (if applicable)
5. [ ] Update scripts: Replace `vibe` with `softnix-agent`
6. [ ] (Optional) Add OpenAI providers to config

## Troubleshooting

### "Module not found" errors
Make sure you've uninstalled the old package:
```bash
uv tool uninstall mistral-vibe
uv tool install softnix-code-agent
```

### Config not found
Ensure your config is in the new location:
```bash
ls ~/.softnix/config.toml
```

### Import errors in custom tools/skills
Update imports in your custom code:
```python
# Old
from vibe.core.tools import BaseTool

# New
from softnix_code_agent.core.tools import BaseTool
```

## Support

For issues related to the Softnix Code Agent fork:
- GitHub Issues: https://github.com/softnix/softnix-code-agent/issues

For original Mistral Vibe issues:
- Original Repository: https://github.com/mistralai/mistral-vibe
