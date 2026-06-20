# Technology Stack

## Core Technologies

### 1. Python 3.12
**Purpose**: Primary development language for MCP server

**Why Python?**
- Excellent Windows COM support via `pywin32`
- Rich ecosystem for scientific computing
- Strong type hints (PEP 484+)
- Official MCP SDK available
- Easy to maintain for engineering teams

**Key Libraries**:
- `mcp` - Official MCP SDK for Python
- `pywin32` - Windows COM interface for MIDAS API
- `pydantic` - Data validation and settings
- `typing-extensions` - Enhanced type hints
- `loguru` - Advanced logging
- `pytest` - Testing framework
- `numpy` - Numerical operations
- `pandas` - Data manipulation

### 2. Claude Code
**Purpose**: AI agent and orchestration layer

**Capabilities Used**:
- Natural language understanding
- Tool orchestration via MCP
- Multi-step reasoning
- Context management
- Skills system
- Subagent delegation

### 3. Model Context Protocol (MCP)
**Purpose**: Standard protocol for AI-tool integration

**Why MCP?**
- Native support in Claude Code
- Standardized tool definition
- Resource management
- Built-in validation
- Language agnostic

**Components Used**:
- Tools (for MIDAS operations)
- Resources (for engineering knowledge)
- Prompts (for templates)

### 4. MIDAS Civil NX Open API
**Purpose**: Bridge modeling and analysis engine

**Interface Type**: COM (Component Object Model)

**Key APIs**:
- `midasAPI.Model` - Modeling operations
- `midasAPI.Database` - Data management
- `midasAPI.Analysis` - Analysis execution
- `midasAPI.Result` - Result extraction

## Development Tools

### IDE: Visual Studio Code
**Extensions Required**:
- Python (Microsoft)
- Pylance (type checking)
- Python Test Explorer
- YAML
- Markdown All in One
- Claude Code Extension

### Version Control: Git
**Repository Structure**:
- Main branch for stable releases
- Development branch for active work
- Feature branches for new capabilities

### Package Management: Poetry
**Why Poetry?**
- Modern dependency management
- Virtual environment handling
- Lock file for reproducibility
- Easy publishing (if needed)

**Alternative**: `pip` with `requirements.txt` (simpler but less robust)

### Type Checking: mypy
**Configuration**: Strict mode enabled
- Enforces type hints
- Catches type errors early
- Improves code quality

### Code Quality

**Formatter**: Black
- Consistent code style
- Zero configuration
- Industry standard

**Linter**: Ruff
- Fast Python linter
- Replaces flake8, isort, etc.
- Auto-fix capabilities

**Pre-commit Hooks**:
- Black formatting
- Ruff linting
- mypy type checking
- pytest on changed files

## Testing Stack

### Unit Testing: pytest
**Plugins**:
- `pytest-cov` - Code coverage
- `pytest-mock` - Mocking
- `pytest-asyncio` - Async testing
- `pytest-timeout` - Prevent hanging tests

### Integration Testing
- Test MIDAS API calls with mock server
- Test MCP tool execution
- Test full workflows

### Engineering Validation Testing
- AASHTO code compliance tests
- Unit conversion tests
- Load generation verification
- Known-good model comparisons

## Documentation

### Code Documentation
- **Docstrings**: Google style
- **Type Hints**: Full coverage
- **Comments**: Engineering context

### User Documentation
- **CLAUDE.md**: System context for AI
- **README.md**: Getting started guide
- **API_REFERENCE.md**: Tool documentation
- **WORKFLOWS.md**: Common workflows
- **TROUBLESHOOTING.md**: Common issues

### Engineering Documentation
- **AASHTO_REFERENCE.md**: Code sections
- **VALIDATION_RULES.md**: QA/QC rules
- **UNIT_SYSTEM.md**: Unit conventions

## Deployment

### Development Environment
- Windows 10/11
- MIDAS Civil NX installed
- Python 3.12 virtual environment
- Claude Code CLI

### Production Environment
- Same as development (workstation-based)
- Shared network drive for models
- Version-controlled configuration

### Configuration Management
- `.env` files for local settings
- `config.yaml` for engineering parameters
- `midas_config.json` for MIDAS-specific settings

## Logging and Monitoring

### Logging: Loguru
**Features**:
- Structured logging
- Automatic rotation
- Color-coded output
- Exception catching

**Log Levels**:
- DEBUG: API calls, internal operations
- INFO: User actions, workflow steps
- WARNING: Validation warnings, recoverable errors
- ERROR: Operation failures
- CRITICAL: System failures

### Log Files
- `logs/midas_mcp.log` - Main application log
- `logs/api_calls.log` - MIDAS API call trace
- `logs/validation.log` - QA/QC results
- `logs/errors.log` - Error-only log

### Monitoring
- API call duration tracking
- Error rate monitoring
- Usage statistics
- Performance metrics

## Data Management

### Configuration Files
- **YAML**: Human-readable config
- **JSON**: MIDAS-compatible data
- **TOML**: Project metadata (pyproject.toml)

### Data Validation: Pydantic
**Usage**:
- API request/response models
- Configuration validation
- Engineering parameter validation
- Type coercion and validation

### Data Storage
- **SQLite**: Local cache for materials, sections
- **JSON Files**: Engineering knowledge base
- **MIDAS Files**: Native .mcb format

## Engineering Libraries

### Units: Pint
**Purpose**: Unit management and conversion

**Features**:
- Dimensional analysis
- Unit conversion
- Unit validation
- US/SI support

### Numerical: NumPy
**Usage**:
- Matrix operations
- Coordinate transformations
- Load calculations
- Result processing

### Data Analysis: Pandas
**Usage**:
- Result tabulation
- Data export (Excel, CSV)
- Statistical analysis
- Report generation

## Security

### Input Validation
- Pydantic models for all inputs
- Regular expressions for string validation
- Range checks for numerical values
- Whitelist approach for file paths

### API Security
- No external network access required
- Local COM communication only
- User authentication via Windows
- File system restrictions

### Secrets Management
- No secrets required for basic operation
- Future: Windows Credential Manager for cloud features

## Performance

### Optimization Strategies
1. **Connection Pooling**: Single MIDAS instance
2. **Lazy Loading**: Load data on demand
3. **Caching**: Material/section database
4. **Batch Operations**: Group API calls
5. **Async Operations**: Where MIDAS API supports

### Expected Performance
- Model creation: < 1 second
- Load definition: < 2 seconds
- Analysis: Depends on model size (MIDAS controlled)
- Result extraction: < 5 seconds

## Directory Structure

```
midas-mcp/
├── pyproject.toml          # Poetry/pip configuration
├── setup.py                # Package setup
├── README.md               # Main documentation
├── ARCHITECTURE.md         # This document
├── .env.example            # Environment template
├── .gitignore             # Git ignore rules
│
├── src/
│   └── midas_mcp/
│       ├── __init__.py
│       ├── server.py       # MCP server entry point
│       ├── config.py       # Configuration management
│       │
│       ├── midas/          # MIDAS API wrapper
│       ├── tools/          # MCP tools
│       ├── validators/     # Validation logic
│       ├── knowledge/      # Engineering knowledge
│       └── utils/          # Utilities
│
├── .claude/                # Claude Code integration
│   ├── CLAUDE.md          # AI context
│   ├── skills/            # Reusable workflows
│   ├── subagents/         # Complex AI tasks
│   └── hooks/             # Validation hooks
│
├── tests/                  # Test suite
├── docs/                   # Documentation
├── examples/              # Example usage
├── knowledge_base/        # Engineering data
└── logs/                  # Log files
```

## Dependencies Summary

### Production Dependencies
```
mcp>=0.9.0
pywin32>=306
pydantic>=2.0
pint>=0.23
numpy>=1.26
pandas>=2.1
loguru>=0.7
python-dotenv>=1.0
pyyaml>=6.0
```

### Development Dependencies
```
pytest>=7.4
pytest-cov>=4.1
pytest-mock>=3.12
pytest-asyncio>=0.21
mypy>=1.7
black>=23.12
ruff>=0.1
pre-commit>=3.5
```

## Version Requirements

- **Python**: 3.12+ (for latest type hints)
- **MIDAS Civil NX**: 2023+ (API compatibility)
- **Windows**: 10/11 (COM support)
- **Claude Code**: Latest version

## Future Technology Considerations

### Potential Additions
1. **FastAPI**: REST API for web interface
2. **PostgreSQL**: Centralized project database
3. **Redis**: Caching layer for multi-user
4. **Docker**: Containerization (if MIDAS supports)
5. **React**: Web-based UI
6. **Streamlit**: Quick dashboard prototyping

### Integration Targets
1. **AutoCAD COM API**: Drawing generation
2. **Excel COM API**: Report automation
3. **Word COM API**: Document generation
4. **Cloud Storage APIs**: Model backup

## Decision Log

### Why Not JavaScript/TypeScript?
- Limited COM support on Windows
- Python better for scientific computing
- Engineering team more familiar with Python

### Why Not C#?
- Python has better MCP SDK
- Easier for non-CS engineers to maintain
- Excellent scientific libraries

### Why Not REST API instead of MCP?
- MCP is standardized for AI tools
- Native Claude Code support
- Less boilerplate than REST

### Why Not gRPC?
- MCP is designed for AI-tool communication
- Simpler than gRPC for this use case
- Better Claude Code integration

## Conclusion

This technology stack balances:
- **Production Quality**: Robust, tested technologies
- **Engineering Fit**: Tools engineers understand
- **Maintainability**: Clear, typed, well-documented code
- **Performance**: Fast enough for interactive use
- **Extensibility**: Easy to add new features

All chosen technologies are mature, well-supported, and appropriate for a production engineering system.
