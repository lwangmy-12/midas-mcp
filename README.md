# MIDAS Civil NX AI Assistant

> Production-quality AI assistant for bridge engineers to control MIDAS Civil NX using natural language

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

## Overview

This system enables bridge engineers to use natural language to:
- Create bridge models
- Define loads (AASHTO LRFD compliant)
- Run structural analysis
- Extract and analyze results
- Perform QA/QC validation
- Check code compliance

**Example interactions:**
```
You: "Create a 3-span continuous bridge, 40m-50m-40m, with AASHTO Type IV girders"
AI: [Creates complete bridge model with proper geometry, materials, and sections]

You: "Apply AASHTO HL-93 loading and run analysis"
AI: [Generates vehicular loads, creates load combinations, runs analysis]

You: "Check if deflections meet AASHTO limits"
AI: [Extracts deflections, compares to AASHTO 2.5.2.6.2, reports compliance]
```

## Architecture

```
Bridge Engineer (Natural Language)
           ↓
    Claude Code (AI Agent)
           ↓
    MCP Server (Tool Interface)
           ↓
    MIDAS API Wrapper
           ↓
MIDAS Civil NX (Analysis Engine)
```

### Key Components

- **MCP Server**: Exposes MIDAS functionality through Model Context Protocol
- **Claude Code**: AI agent for natural language understanding and orchestration
- **Skills**: Reusable engineering workflows (bridge modeling, QA/QC, etc.)
- **Subagents**: Autonomous agents for complex tasks (model building, code checking)
- **Validators**: Engineering QA/QC and AASHTO LRFD compliance checking
- **Knowledge Base**: AASHTO LRFD data, material database, section library

## Features

### Current Capabilities
- ✅ Bridge geometry creation from natural language
- ✅ AASHTO girder section library
- ✅ Material database (concrete, steel, rebar)
- ✅ AASHTO HL-93 load generation
- ✅ Load combination per AASHTO LRFD
- ✅ Linear static analysis
- ✅ Result extraction (reactions, forces, deflections)
- ✅ QA/QC validation
- ✅ Unit management (US/SI)
- ✅ Transaction support (rollback capability)

### Planned Features
- 🔄 LRFR (Load Rating) automation
- 🔄 AASHTO design checks (Section 5, 6)
- 🔄 Report generation (PDF, Word)
- 🔄 Quantity takeoff
- 🔄 CAD integration
- 🔄 Parametric optimization

## Requirements

### Software
- **Windows 10/11** (required for MIDAS COM API)
- **MIDAS Civil NX 2023+** (installed and licensed)
- **Python 3.12+**
- **Claude Code** (latest version)
- **Git**

### Python Packages
See `requirements.txt` or `pyproject.toml`

## Installation

### Step 1: Clone Repository

```bash
git clone https://github.com/your-org/midas-mcp.git
cd midas-mcp
```

### Step 2: Create Virtual Environment

```bash
# Using venv
python -m venv .venv
.venv\Scripts\activate

# Or using conda
conda create -n midas-mcp python=3.12
conda activate midas-mcp
```

### Step 3: Install Dependencies

**Option A: Using pip**
```bash
pip install -r requirements.txt
```

**Option B: Using Poetry**
```bash
poetry install
```

### Step 4: Configure Environment

Create `.env` file from template:
```bash
copy .env.example .env
```

Edit `.env`:
```env
MIDAS_INSTALL_PATH=C:\Program Files\MIDAS\Civil NX 2024
MIDAS_AUTO_CONNECT=true
DEFAULT_UNIT_SYSTEM=US
LOG_LEVEL=INFO
```

### Step 5: Configure Claude Code

Edit `.claude/claude_desktop_config.json` to register the MCP server:

```json
{
  "mcpServers": {
    "midas-civil": {
      "command": "python",
      "args": [
        "D:\\001 CMU\\MCP\\MIDAS\\midas mcp\\src\\midas_mcp\\server.py"
      ],
      "env": {
        "PYTHONPATH": "D:\\001 CMU\\MCP\\MIDAS\\midas mcp\\src"
      }
    }
  }
}
```

### Step 6: Test Installation

```bash
# Test MIDAS connection
python -m pytest tests/unit/test_connection.py

# Test MCP server
python src/midas_mcp/server.py --test

# Test with Claude Code
# (Start MIDAS Civil NX first)
claude-code
> Use midas-civil to create a simple test model
```

## Usage

### Starting the System

1. **Start MIDAS Civil NX**
   - Open MIDAS Civil NX application
   - Either open existing model or prepare for new model

2. **Start Claude Code**
   ```bash
   claude-code
   ```

3. **Verify connection**
   ```
   You: "Check MIDAS connection"
   AI: [Verifies connection to MIDAS Civil NX]
   ```

### Basic Workflows

#### Create a Bridge Model

```
You: "Create a simple span bridge, 30 meters long, with 5 AASHTO Type IV girders
      spaced at 2.4 meters. Use 4000 psi concrete and Grade 60 rebar."

AI: [Creates complete bridge model with:
     - Proper coordinate system
     - Nodes at correct locations
     - Beam elements for girders
     - AASHTO Type IV sections assigned
     - Materials defined
     - Boundary conditions applied]
```

#### Apply Loads and Run Analysis

```
You: "Apply self-weight, AASHTO HL-93 loading, and run linear static analysis"

AI: [Creates load cases, applies loads, runs analysis, reports results]
```

#### Validate and Check Results

```
You: "Run QA/QC validation and check if the bridge meets AASHTO deflection limits"

AI: [Performs comprehensive validation, extracts deflections, compares to code limits,
     reports compliance with AASHTO 2.5.2.6.2]
```

### Advanced Workflows

#### Multi-Span Continuous Bridge

```
You: "Create a 3-span continuous bridge with spans of 40m-50m-40m. Use AASHTO
      Type VI girders. Apply HL-93 loading for maximum negative moment over
      interior supports."

AI: [Creates multi-span model, applies appropriate loading patterns, runs analysis]
```

#### Parametric Study

```
You: "Create models with girder spacing varying from 2.0m to 3.0m in 0.2m increments.
      For each, calculate maximum live load moment."

AI: [Creates multiple models, runs analyses, compiles results]
```

## Project Structure

```
midas-mcp/
├── .claude/                # Claude Code integration
│   ├── CLAUDE.md          # AI context
│   ├── skills/            # Workflow skills
│   ├── subagents/         # Specialized agents
│   └── hooks/             # Validation hooks
│
├── src/midas_mcp/         # Main source code
│   ├── server.py          # MCP server
│   ├── midas/             # MIDAS API wrapper
│   ├── tools/             # MCP tools
│   ├── validators/        # QA/QC validators
│   ├── knowledge/         # Engineering knowledge
│   └── utils/             # Utilities
│
├── tests/                 # Test suite
├── docs/                  # Documentation
├── examples/              # Examples
├── knowledge_base/        # AASHTO data, materials, sections
└── logs/                  # Log files
```

## Documentation

- [Architecture](ARCHITECTURE.md) - System architecture and design
- [Technology Stack](TECH_STACK.md) - Technology decisions
- [Folder Structure](FOLDER_STRUCTURE.md) - Detailed folder structure
- [Roadmap](ROADMAP.md) - Development roadmap
- [Risks and Limitations](RISKS_LIMITATIONS.md) - Known limitations

### User Guides
- [Getting Started](docs/user_guide/getting_started.md)
- [Basic Workflows](docs/user_guide/basic_workflows.md)
- [Advanced Usage](docs/user_guide/advanced_usage.md)
- [Troubleshooting](docs/user_guide/troubleshooting.md)

### Engineering Documentation
- [AASHTO Reference](docs/engineering/aashto_reference.md)
- [Validation Rules](docs/engineering/validation_rules.md)
- [Unit System](docs/engineering/unit_system.md)

### Developer Documentation
- [Contributing](docs/developer/contributing.md)
- [Adding Tools](docs/developer/adding_tools.md)
- [Testing Guide](docs/developer/testing_guide.md)

## Development

### Running Tests

```bash
# All tests
pytest

# Unit tests only
pytest tests/unit/

# Integration tests (requires MIDAS running)
pytest tests/integration/

# With coverage
pytest --cov=src/midas_mcp --cov-report=html
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint code
ruff check src/ tests/

# Type check
mypy src/
```

### Pre-commit Hooks

```bash
# Install hooks
pre-commit install

# Run manually
pre-commit run --all-files
```

## Troubleshooting

### MIDAS Connection Issues

**Problem**: "Cannot connect to MIDAS Civil NX"

**Solutions**:
1. Ensure MIDAS Civil NX is running
2. Check MIDAS_INSTALL_PATH in `.env`
3. Verify MIDAS version is 2023 or newer
4. Try restarting MIDAS

### Unit Conversion Issues

**Problem**: "Dimensions seem wrong in MIDAS"

**Solutions**:
1. Check DEFAULT_UNIT_SYSTEM in `.env`
2. Verify unit system in MIDAS matches expected
3. Use explicit units in commands: "30 meters" vs "30"

### Analysis Errors

**Problem**: "Analysis failed with errors"

**Solutions**:
1. Run QA/QC validation first: "Validate the model"
2. Check for missing boundary conditions
3. Verify load cases are defined
4. Review MIDAS log file

### Performance Issues

**Problem**: "Operations are slow"

**Solutions**:
1. Use batch operations when possible
2. Avoid creating elements one at a time
3. Check MIDAS model size
4. Review logs for repeated API calls

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](docs/developer/contributing.md) for guidelines.

### Development Workflow

1. Create feature branch
2. Make changes with tests
3. Run test suite
4. Update documentation
5. Submit pull request

## License

MIT License - see [LICENSE](LICENSE) file

## Support

- **Issues**: [GitHub Issues](https://github.com/your-org/midas-mcp/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-org/midas-mcp/discussions)
- **Email**: support@your-org.com

## Acknowledgments

- MIDAS IT for MIDAS Civil NX and Open API
- Anthropic for Claude Code and MCP
- AASHTO for LRFD specifications

## Roadmap

See [ROADMAP.md](ROADMAP.md) for detailed development plan.

### Next Releases

**v0.1.0** (Current Phase 1-3)
- ✅ Basic MCP server
- ✅ MIDAS API wrapper
- ✅ Core MCP tools
- ✅ Model creation and analysis

**v0.2.0** (Phase 4-5)
- 🔄 Skills implementation
- 🔄 Subagent system
- 🔄 Advanced workflows

**v0.3.0** (Phase 6-7)
- 🔄 QA/QC framework
- 🔄 AASHTO knowledge base
- 🔄 Code compliance checking

**v1.0.0** (Phase 8)
- 🔄 Production hardening
- 🔄 Complete documentation
- 🔄 Team training
- 🔄 Official release

## Authors

- **Bridge Engineering Team** - Domain expertise
- **Software Development Team** - Implementation

## Citation

If you use this in academic work, please cite:

```bibtex
@software{midas_mcp,
  title = {MIDAS Civil NX AI Assistant},
  author = {Your Organization},
  year = {2024},
  url = {https://github.com/your-org/midas-mcp}
}
```

---

**Status**: 🚧 Under Development (Phase 1)

**Last Updated**: 2024-06-20

**Version**: 0.1.0-alpha
