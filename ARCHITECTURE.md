# MIDAS Civil NX AI Assistant - Architecture Document

## Overview

This system provides a production-quality AI assistant that enables bridge engineers to control MIDAS Civil NX using natural language through Claude Code. The architecture is designed for real engineering work with proper QA/QC, validation, and extensibility.

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Bridge Engineer (User)                    │
└───────────────────────────┬─────────────────────────────────┘
                            │ Natural Language
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                      Claude Code Agent                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ CLAUDE.md    │  │   Skills     │  │  Subagents   │      │
│  │ (Context)    │  │ (Workflows)  │  │ (Complex AI) │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│  ┌──────────────┐  ┌──────────────┐                        │
│  │    Hooks     │  │   Prompts    │                        │
│  │ (Validation) │  │ (Templates)  │                        │
│  └──────────────┘  └──────────────┘                        │
└───────────────────────────┬─────────────────────────────────┘
                            │ MCP Protocol
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                      MCP Server Layer                        │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              MCP Tools (Resources)                    │  │
│  │  • model_create        • load_define                 │  │
│  │  • section_define      • material_define             │  │
│  │  • analysis_run        • results_extract             │  │
│  │  • qa_validate         • code_check                  │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │            MIDAS API Abstraction Layer               │  │
│  │  • Connection Manager  • Session Handler             │  │
│  │  • Error Handler       • Transaction Manager         │  │
│  │  • Unit Manager        • Validation Engine           │  │
│  └──────────────────────────────────────────────────────┘  │
└───────────────────────────┬─────────────────────────────────┘
                            │ COM/API Interface
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              MIDAS Civil NX Open API (COM)                   │
│  • Modeling API          • Analysis API                     │
│  • Database API          • Result API                       │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    MIDAS Civil NX Application                │
└─────────────────────────────────────────────────────────────┘
```

## Component Design

### 1. MCP Server (Core Integration)

**Purpose**: Exposes MIDAS Civil NX functionality through Model Context Protocol

**Key Responsibilities**:
- Maintain persistent connection to MIDAS Civil NX
- Expose tools for modeling, analysis, and result extraction
- Handle unit conversions and validation
- Manage transactions and rollback capabilities
- Provide engineering QA/QC checks

**Technology**: Python 3.12, MCP SDK, pywin32 (for COM)

### 2. MIDAS API Wrapper

**Purpose**: Abstracts MIDAS Civil NX Open API complexity

**Key Components**:
- **Connection Manager**: Handles MIDAS COM object lifecycle
- **Model Manager**: Node, element, material, section operations
- **Load Manager**: Load cases, combinations, vehicle loading
- **Analysis Manager**: Analysis execution and monitoring
- **Result Manager**: Result extraction and post-processing
- **Unit Manager**: Comprehensive unit system (US/SI with conversions)
- **Validation Engine**: Pre-analysis model checks

### 3. Claude Code Integration Layer

#### CLAUDE.md (Project Context)
- System capabilities and workflows
- MIDAS modeling conventions
- AASHTO LRFD references
- Common engineering patterns
- API usage guidelines

#### Skills (Reusable Workflows)
Purpose: Packaged engineering workflows that can be invoked by name

Examples:
- `bridge-modeling`: Create bridge from high-level description
- `load-generation`: Generate AASHTO vehicular loads
- `analysis-runner`: Execute and monitor analysis
- `qa-validator`: Run comprehensive model checks
- `result-extractor`: Extract and format results

#### Subagents (Complex AI Tasks)
Purpose: Autonomous agents for multi-step engineering tasks

Examples:
- `model-builder`: Interprets natural language to create bridge model
- `qa-engineer`: Performs comprehensive QA/QC checks
- `code-checker`: Validates against AASHTO LRFD requirements
- `report-generator`: Creates engineering reports

#### Hooks (Validation Gates)
Purpose: Intercept operations for validation

Examples:
- `pre-analysis-hook`: Validate model before analysis
- `post-model-hook`: Check model after creation
- `unit-check-hook`: Verify unit consistency

### 4. Engineering Knowledge System

**Purpose**: Embed engineering domain knowledge

**Components**:
- **AASHTO LRFD Database**: Code requirements and formulas
- **Design Patterns**: Common bridge configurations
- **Material Database**: Standard materials (concrete, steel, etc.)
- **Section Library**: Standard beam sections (AASHTO girders, etc.)
- **Validation Rules**: Engineering reasonableness checks

### 5. QA/QC Framework

**Purpose**: Ensure engineering integrity

**Validation Levels**:
1. **Syntax Level**: API call format and parameters
2. **Semantic Level**: Engineering reasonableness (span ratios, etc.)
3. **Code Level**: AASHTO LRFD compliance
4. **Results Level**: Analysis result validation

**Checks Include**:
- Unit consistency
- Boundary conditions
- Load path validation
- Deflection limits
- Stress limits
- Geometry reasonableness

## Data Flow

### Typical Workflow: Create Bridge Model

```
1. Engineer: "Create a 3-span continuous bridge, 40m-50m-40m,
              with AASHTO Type IV girders"

2. Claude Code:
   - Parses intent using Skills/Subagents
   - Validates inputs using Hooks
   - Calls MCP tools in sequence

3. MCP Server:
   - model_create("3-span-bridge")
   - section_define("AASHTO-IV")
   - node_create([coordinates])
   - element_create([connectivity])
   - qa_validate("model-geometry")

4. MIDAS API Wrapper:
   - Converts to MIDAS API calls
   - Manages units (m → mm for MIDAS)
   - Executes transactions
   - Validates results

5. MIDAS Civil NX:
   - Creates model elements
   - Updates database
   - Returns status

6. Response Flow:
   - MIDAS → API Wrapper → MCP Server → Claude Code → Engineer
   - Includes validation results and recommendations
```

## Design Principles

### 1. Safety First
- All destructive operations require confirmation
- Transaction support with rollback
- Comprehensive logging
- Validation at every layer

### 2. Engineering Accuracy
- Strict unit management
- AASHTO LRFD compliance
- Material property validation
- Load factor verification

### 3. Maintainability
- Clear separation of concerns
- Comprehensive documentation
- Type hints and contracts
- Unit tests for all components

### 4. Extensibility
- Plugin architecture for new tools
- Template system for new bridge types
- Configurable validation rules
- Extensible knowledge base

### 5. Production Quality
- Error handling and recovery
- Performance monitoring
- Usage logging
- Version management

## Technology Decisions

### Why MCP?
- Standard protocol for AI-tool integration
- Built-in support in Claude Code
- Extensible tool system
- Language agnostic

### Why Python?
- Excellent COM support (pywin32)
- Rich scientific libraries (NumPy, SciPy)
- Strong typing support (type hints)
- MCP SDK available

### Why Claude Code?
- Natural language understanding
- Multi-step reasoning
- Tool orchestration
- Context management

### Why Skills/Subagents?
- Reusable engineering workflows
- Complex autonomous tasks
- Domain-specific reasoning
- Separation of concerns

## Security Considerations

1. **File System Access**: MCP server restricted to project directories
2. **MIDAS Access**: Read/write permissions managed by MIDAS
3. **API Validation**: All inputs validated before MIDAS API calls
4. **Audit Trail**: All operations logged with timestamps
5. **Confirmation Gates**: Destructive operations require approval

## Performance Considerations

1. **Connection Pooling**: Maintain persistent MIDAS connection
2. **Batch Operations**: Group API calls where possible
3. **Caching**: Cache section properties, material data
4. **Lazy Loading**: Load results on demand
5. **Progress Reporting**: For long-running analysis

## Error Handling Strategy

### Error Categories
1. **API Errors**: MIDAS API call failures
2. **Validation Errors**: Engineering rule violations
3. **Connection Errors**: MIDAS communication issues
4. **Data Errors**: Invalid input parameters

### Handling Approach
- Graceful degradation
- Clear error messages with engineering context
- Suggested fixes
- Rollback capability
- Detailed logging

## Limitations and Risks

### Known Limitations
1. **MIDAS Dependency**: Requires MIDAS Civil NX running
2. **COM Threading**: Single-threaded COM calls
3. **Windows Only**: COM interface is Windows-specific
4. **Version Compatibility**: Tied to MIDAS API version

### Risk Mitigation
1. **Version Checks**: Verify MIDAS version on startup
2. **Connection Recovery**: Auto-reconnect on failures
3. **Data Validation**: Prevent invalid model states
4. **Testing**: Comprehensive unit and integration tests

## Future Extensions

### Planned Features
- LRFR (Load Rating) automation
- AASHTO design check automation
- Quantity takeoff and cost estimation
- Report generation (PDF/Word)
- Multi-bridge project management
- Parametric design optimization

### Integration Opportunities
- CAD integration (AutoCAD, Civil 3D)
- BIM integration (Revit)
- Drawing generation
- Database export (Excel, CSV)
- Cloud storage integration

## Success Metrics

1. **Engineering Accuracy**: 100% validation pass rate
2. **Time Savings**: 50%+ reduction in modeling time
3. **Error Reduction**: 80%+ reduction in modeling errors
4. **User Adoption**: Team-wide usage within 3 months
5. **Extensibility**: New bridge type added in < 1 day

## Conclusion

This architecture provides a solid foundation for production-quality AI assistance in bridge engineering. The layered approach ensures safety, accuracy, and maintainability while remaining extensible for future needs.

The combination of MCP for tool integration, Claude Code for natural language understanding, and comprehensive engineering knowledge creates a powerful system that can genuinely assist bridge engineers in their daily work.
