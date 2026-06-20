# Complete Folder Structure

## Overview
This document shows the complete folder structure for the MIDAS Civil NX AI Assistant project.

## Root Structure

```
midas-mcp/
├── .claude/                    # Claude Code integration files
├── src/                        # Source code
├── tests/                      # Test suite
├── docs/                       # Documentation
├── examples/                   # Example workflows
├── knowledge_base/            # Engineering knowledge
├── logs/                       # Log files (gitignored)
├── .venv/                      # Virtual environment (gitignored)
├── .git/                       # Git repository
│
├── ARCHITECTURE.md            # System architecture
├── TECH_STACK.md             # Technology decisions
├── FOLDER_STRUCTURE.md       # This file
├── ROADMAP.md                # Development roadmap
├── README.md                 # Getting started guide
├── LICENSE                   # License file
├── .gitignore               # Git ignore rules
├── .env                      # Local environment (gitignored)
├── .env.example             # Environment template
│
├── pyproject.toml           # Poetry configuration
├── requirements.txt         # Pip requirements (if not using Poetry)
├── setup.py                 # Package setup
├── mypy.ini                 # Type checker config
├── pytest.ini               # Test configuration
├── .pre-commit-config.yaml  # Pre-commit hooks
└── ruff.toml                # Linter configuration
```

## .claude/ - Claude Code Integration

```
.claude/
├── CLAUDE.md                 # Main AI context document
├── claude_desktop_config.json  # Claude Desktop MCP configuration
│
├── skills/                   # Reusable workflow skills
│   ├── README.md            # Skills overview
│   ├── bridge-modeling.md   # Bridge creation workflow
│   ├── load-generation.md   # Load definition workflow
│   ├── analysis-runner.md   # Analysis execution workflow
│   ├── qa-validator.md      # QA/QC workflow
│   ├── result-extractor.md  # Result extraction workflow
│   └── code-checker.md      # AASHTO compliance workflow
│
├── subagents/               # Specialized AI agents
│   ├── README.md           # Subagent overview
│   ├── model-builder/      # Model creation agent
│   │   ├── prompt.md
│   │   └── config.json
│   ├── qa-engineer/        # QA/QC agent
│   │   ├── prompt.md
│   │   └── config.json
│   ├── code-checker/       # AASHTO validation agent
│   │   ├── prompt.md
│   │   └── config.json
│   └── report-generator/   # Report creation agent
│       ├── prompt.md
│       └── config.json
│
├── hooks/                   # Validation and workflow hooks
│   ├── README.md
│   ├── pre-analysis.sh     # Pre-analysis validation
│   ├── post-model.sh       # Post-modeling checks
│   ├── unit-check.sh       # Unit consistency check
│   └── backup-trigger.sh   # Auto-backup hook
│
└── prompts/                 # Reusable prompt templates
    ├── README.md
    ├── create-bridge.md
    ├── define-loads.md
    ├── run-analysis.md
    └── extract-results.md
```

## src/midas_mcp/ - Main Source Code

```
src/
└── midas_mcp/
    ├── __init__.py          # Package initialization
    ├── server.py            # MCP server entry point
    ├── config.py            # Configuration management
    ├── exceptions.py        # Custom exceptions
    ├── constants.py         # Engineering constants
    │
    ├── midas/              # MIDAS API wrapper layer
    │   ├── __init__.py
    │   ├── connection.py   # Connection manager
    │   ├── model.py        # Model operations (nodes, elements)
    │   ├── materials.py    # Material definitions
    │   ├── sections.py     # Section definitions
    │   ├── loads.py        # Load case and load definitions
    │   ├── analysis.py     # Analysis execution
    │   ├── results.py      # Result extraction
    │   ├── database.py     # Database operations
    │   ├── units.py        # Unit management
    │   └── transaction.py  # Transaction/rollback support
    │
    ├── tools/              # MCP tool definitions
    │   ├── __init__.py
    │   ├── base.py         # Base tool class
    │   ├── model_tools.py  # Model creation tools
    │   ├── load_tools.py   # Load definition tools
    │   ├── analysis_tools.py  # Analysis tools
    │   ├── result_tools.py    # Result extraction tools
    │   ├── qa_tools.py        # QA/QC tools
    │   ├── utility_tools.py   # Utility functions
    │   └── registry.py        # Tool registration
    │
    ├── validators/         # Validation and QA/QC
    │   ├── __init__.py
    │   ├── base.py         # Base validator
    │   ├── model_validator.py    # Model validation
    │   ├── load_validator.py     # Load validation
    │   ├── unit_validator.py     # Unit consistency
    │   ├── geometry_validator.py # Geometry checks
    │   ├── code_validator.py     # AASHTO compliance
    │   └── rules/                # Validation rules
    │       ├── __init__.py
    │       ├── geometry_rules.json
    │       ├── material_rules.json
    │       └── load_rules.json
    │
    ├── knowledge/          # Engineering knowledge base
    │   ├── __init__.py
    │   ├── aashto/         # AASHTO LRFD knowledge
    │   │   ├── __init__.py
    │   │   ├── loads.py    # Load requirements
    │   │   ├── materials.py   # Material specs
    │   │   ├── sections.py    # Section requirements
    │   │   └── factors.py     # Load factors
    │   ├── materials/      # Material database
    │   │   ├── concrete.json
    │   │   ├── steel.json
    │   │   └── rebar.json
    │   ├── sections/       # Section library
    │   │   ├── aashto_girders.json
    │   │   ├── steel_shapes.json
    │   │   └── custom_sections.json
    │   └── templates/      # Bridge templates
    │       ├── simple_span.json
    │       ├── continuous.json
    │       └── curved_bridge.json
    │
    ├── utils/              # Utility modules
    │   ├── __init__.py
    │   ├── logging.py      # Logging configuration
    │   ├── units.py        # Unit conversion utilities
    │   ├── geometry.py     # Geometric calculations
    │   ├── math_utils.py   # Mathematical utilities
    │   └── file_utils.py   # File operations
    │
    └── models/             # Pydantic data models
        ├── __init__.py
        ├── midas_models.py    # MIDAS data structures
        ├── tool_models.py     # MCP tool schemas
        ├── config_models.py   # Configuration schemas
        └── engineering_models.py  # Engineering data types
```

## tests/ - Test Suite

```
tests/
├── __init__.py
├── conftest.py              # Pytest configuration and fixtures
├── test_config.py           # Test configuration
│
├── unit/                    # Unit tests
│   ├── __init__.py
│   ├── test_connection.py   # Connection manager tests
│   ├── test_units.py        # Unit conversion tests
│   ├── test_validators.py   # Validation tests
│   ├── test_models.py       # Data model tests
│   └── test_utils.py        # Utility tests
│
├── integration/             # Integration tests
│   ├── __init__.py
│   ├── test_midas_api.py    # MIDAS API integration
│   ├── test_mcp_tools.py    # MCP tool integration
│   └── test_workflows.py    # End-to-end workflows
│
├── engineering/             # Engineering validation tests
│   ├── __init__.py
│   ├── test_aashto.py       # AASHTO compliance
│   ├── test_load_generation.py  # Load accuracy
│   ├── test_analysis.py     # Analysis validation
│   └── test_known_models.py # Known-good comparisons
│
├── fixtures/                # Test data
│   ├── test_models/         # Sample MIDAS models
│   ├── test_data/           # Test input data
│   └── expected_results/    # Expected outputs
│
└── mocks/                   # Mock objects
    ├── __init__.py
    ├── mock_midas.py        # Mock MIDAS API
    └── mock_mcp.py          # Mock MCP server
```

## docs/ - Documentation

```
docs/
├── README.md                # Documentation index
│
├── user_guide/              # User documentation
│   ├── getting_started.md   # Setup and installation
│   ├── basic_workflows.md   # Common workflows
│   ├── advanced_usage.md    # Advanced features
│   └── troubleshooting.md   # Common issues
│
├── api_reference/           # API documentation
│   ├── mcp_tools.md         # MCP tool reference
│   ├── midas_wrapper.md     # MIDAS API wrapper
│   └── validators.md        # Validation API
│
├── engineering/             # Engineering documentation
│   ├── aashto_reference.md  # AASHTO code sections
│   ├── validation_rules.md  # QA/QC rules
│   ├── unit_system.md       # Unit conventions
│   ├── load_patterns.md     # Standard load patterns
│   └── material_specs.md    # Material specifications
│
├── developer/               # Developer documentation
│   ├── contributing.md      # Contribution guide
│   ├── adding_tools.md      # How to add MCP tools
│   ├── adding_validators.md # How to add validators
│   ├── testing_guide.md     # Testing guidelines
│   └── release_process.md   # Release procedures
│
└── architecture/            # Architecture documentation
    ├── system_overview.md   # High-level overview
    ├── data_flow.md         # Data flow diagrams
    ├── component_design.md  # Component details
    └── decision_log.md      # Design decisions
```

## examples/ - Example Workflows

```
examples/
├── README.md                # Examples overview
│
├── basic/                   # Basic examples
│   ├── 01_simple_bridge.py  # Simple span bridge
│   ├── 02_add_loads.py      # Load definition
│   ├── 03_run_analysis.py   # Analysis execution
│   └── 04_extract_results.py # Result extraction
│
├── advanced/                # Advanced examples
│   ├── continuous_bridge.py  # Multi-span bridge
│   ├── curved_bridge.py      # Curved geometry
│   ├── staged_construction.py # Construction stages
│   └── load_rating.py        # LRFR example
│
├── workflows/               # Complete workflows
│   ├── new_bridge_design.py  # Full design workflow
│   ├── qa_validation.py      # Comprehensive QA/QC
│   └── report_generation.py  # Report creation
│
└── notebooks/               # Jupyter notebooks
    ├── tutorial.ipynb       # Interactive tutorial
    ├── validation_demo.ipynb # Validation examples
    └── result_analysis.ipynb # Result processing
```

## knowledge_base/ - Engineering Knowledge

```
knowledge_base/
├── README.md                # Knowledge base overview
│
├── aashto/                  # AASHTO LRFD data
│   ├── lrfd_9th/            # 9th edition
│   │   ├── section_3_loads.json
│   │   ├── section_5_concrete.json
│   │   ├── section_6_steel.json
│   │   └── table_data.json
│   └── lrfr_3rd/            # LRFR 3rd edition
│       └── rating_factors.json
│
├── materials/               # Material database
│   ├── concrete/
│   │   ├── standard_grades.json
│   │   ├── properties.json
│   │   └── durability.json
│   ├── steel/
│   │   ├── astm_grades.json
│   │   ├── sections.json
│   │   └── properties.json
│   └── rebar/
│       └── astm_specs.json
│
├── sections/                # Section library
│   ├── precast/
│   │   ├── aashto_girders.json
│   │   ├── box_girders.json
│   │   └── deck_sections.json
│   └── steel/
│       ├── w_shapes.json
│       ├── plate_girders.json
│       └── composite_sections.json
│
├── loads/                   # Load data
│   ├── vehicle/
│   │   ├── hl93.json        # AASHTO HL-93
│   │   ├── design_trucks.json
│   │   └── lane_loads.json
│   └── environmental/
│       ├── wind_loads.json
│       └── seismic_zones.json
│
└── templates/               # Bridge templates
    ├── bridge_types/
    │   ├── simple_span.json
    │   ├── continuous_multi_span.json
    │   ├── curved_alignment.json
    │   └── skewed_bridge.json
    └── analysis_cases/
        ├── service_limit.json
        ├── strength_limit.json
        └── fatigue_limit.json
```

## logs/ - Log Files (gitignored)

```
logs/
├── .gitkeep                 # Keep directory in git
├── midas_mcp.log            # Main application log
├── api_calls.log            # MIDAS API trace
├── validation.log           # QA/QC results
├── errors.log               # Error log
└── archive/                 # Archived logs
    └── (rotated log files)
```

## Configuration Files (Root Level)

### pyproject.toml
Poetry/project configuration with dependencies, scripts, and metadata

### requirements.txt
Pip-compatible requirements list (alternative to Poetry)

### setup.py
Package setup for editable installation

### .env.example
Template for environment variables:
```
MIDAS_INSTALL_PATH=C:\Program Files\MIDAS\Civil NX 2024
MIDAS_AUTO_CONNECT=true
DEFAULT_UNIT_SYSTEM=US
LOG_LEVEL=INFO
```

### .gitignore
Ignores:
- .venv/
- .env
- logs/*.log
- __pycache__/
- *.pyc
- .pytest_cache/
- .mypy_cache/
- .coverage
- dist/
- build/

### mypy.ini
```ini
[mypy]
python_version = 3.12
strict = True
warn_return_any = True
warn_unused_configs = True
```

### pytest.ini
```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = --cov=src/midas_mcp --cov-report=html
```

### ruff.toml
```toml
line-length = 100
target-version = "py312"
select = ["E", "F", "I", "N", "W"]
```

## Total File Count Estimate

- Configuration files: ~15
- Source code files: ~60
- Test files: ~30
- Documentation files: ~25
- Knowledge base files: ~40
- Example files: ~15
- Claude integration files: ~20

**Total: ~205 files** (excluding generated files, logs, and .venv)

## Key Principles

1. **Separation of Concerns**: Clear boundaries between layers
2. **Discoverability**: Logical organization, README in each directory
3. **Maintainability**: Consistent structure, clear naming
4. **Extensibility**: Easy to add new tools, validators, templates
5. **Production Ready**: Proper testing, logging, configuration

## Next Steps

When implementing, we'll create these directories and files in phases:
1. Phase 1: Root structure and basic src/ layout
2. Phase 2: MIDAS API wrapper
3. Phase 3: MCP tools
4. Phase 4: Claude integration (.claude/)
5. Phase 5: Knowledge base
6. Phase 6: Testing infrastructure
7. Phase 7: Documentation
8. Phase 8: Production hardening

Each phase will be fully tested before proceeding to the next.
