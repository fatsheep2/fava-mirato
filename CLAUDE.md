# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Fava Mirato is a template marketplace platform for Fava/Beancount**, not just a single tool. It provides:

- **Template Marketplace**: Browse, install, and manage financial report templates
- **Standardized Template DSL**: JSON-based template definition system
- **Runtime Engine**: Execute BQL queries, render charts, handle user interactions
- **Dependency Management**: Check and manage template dependencies (Python packages, external services)

**Key Concept**: AI features, interactive reports, and static dashboards are all **templates** in the marketplace, not core features. Users can install what they need.

## Development Commands

### Development Server
```bash
# Start Fava with plugin in development mode (recommended)
uv run python dev.py /path/to/ledger.beancount --debug

# With auto-open browser
uv run python dev.py /path/to/ledger.beancount --debug --open-browser

# Specify custom port
uv run python dev.py /path/to/ledger.beancount --port 8080

# Using sample data
uv run python dev.py sample.bean --debug
```

### Dependency Management
```bash
# Sync dependencies (uses uv)
uv sync

# Sync with AI features (Ollama) - only needed if developing AI templates
uv sync --extra ollama

# Install in editable mode
uv pip install -e .
```

### Testing
```bash
# Run tests (if pytest configured)
uv run pytest

# With coverage
uv run pytest --cov=fava_mirato
```

## Core Architecture

### High-Level Design

```
┌─────────────────────────────────────────────────────────────┐
│                    Fava Mirato Core                         │
│              (Template Engine + Marketplace)                │
├─────────────────────────────────────────────────────────────┤
│  • Template Discovery & Loading                             │
│  • Dependency Checking & Management                         │
│  • Template Rendering Engine                                │
│  • Standard API (BQL, Charts, Forms)                        │
│  • Runtime Context (Ledger access)                          │
└─────────────────────────────────────────────────────────────┘
                          ↓ Loads Templates
┌─────────────────────────────────────────────────────────────┐
│           Templates (Local + Remote Repos)                  │
├─────────────────────────────────────────────────────────────┤
│  templates/                                                 │
│  ├── ai-financial-report/      (需要 Ollama)                │
│  │   ├── manifest.json                                      │
│  │   ├── template.json                                      │
│  │   ├── handler.py                                         │
│  │   └── requirements.txt                                   │
│  ├── yearly-overview/          (纯 BQL 模板)                │
│  ├── monthly-analysis/         (交互式模板)                  │
│  └── ...                                                    │
└─────────────────────────────────────────────────────────────┘
```

### Template Structure

Each template is a self-contained directory with:

```
templates/my-template/
├── manifest.json       # Template metadata & dependencies
├── template.json      # Page layout & component definitions
├── handler.py         # (Optional) Custom Python logic
├── requirements.txt   # (Optional) Python dependencies
├── README.md         # Documentation
└── screenshots/      # Preview images
```

### Template Types

1. **Static Report Templates** (纯 BQL)
   - Pre-defined queries executed on load
   - No user input required
   - Example: "Yearly Overview", "Asset Allocation"

2. **Interactive Templates** (需要用户输入)
   - User input forms (date ranges, account filters, etc.)
   - Queries generated from user input
   - Example: "Custom Date Range Analysis"

3. **AI-Driven Templates** (需要外部服务)
   - Natural language input
   - AI generates BQL queries dynamically
   - Requires external services (Ollama, OpenAI, etc.)
   - Example: "AI Financial Report Generator"

4. **Tool Templates** (工具类)
   - Provide utility functions
   - Example: "Plugin Recommender", "Account Explorer"

### Key Components

#### 1. Template Registry (`template_registry.py`)

Manages template discovery, installation, and updates:

```python
class TemplateRegistry:
    def scan_local() -> List[Template]
    def sync_remote(repo_url: str) -> None
    def install_template(template_id: str) -> None
    def list_all() -> List[Template]
    def get_template(template_id: str) -> Template
```

#### 2. Template Loader (`template_loader.py`)

Loads and validates template files:

```python
class TemplateLoader:
    def load(template_id: str) -> LoadedTemplate
    def validate(template: Template) -> ValidationResult
    def reload(template_id: str) -> None
```

#### 3. Dependency Manager (`dependency_manager.py`)

Checks template dependencies:

```python
class DependencyManager:
    def check(template: Template) -> DependencyStatus
    def install_python_packages(packages: List[str]) -> None
    def check_external_service(service: ServiceConfig) -> bool
```

#### 4. Template Engine (`marketplace.py`)

Executes templates:

```python
class MarketTemplateEngine:
    def execute_queries(template, ledger) -> Dict[str, QueryResult]
    def render_template(template, context) -> RenderedPage
    def resolve_placeholders(text, results) -> str
```

#### 5. Template DSL (`template_dsl.py`)

Defines template structure:

```python
@dataclass
class TemplateDefinition:
    id: str
    title: str
    queries: List[QueryDefinition]
    layout: List[Component]  # TextBlock, MetricBlock, ChartBlock, TableBlock
    dependencies: Dict[str, Any]
```

### Template DSL Format

#### manifest.json

```json
{
  "id": "my-template",
  "version": "1.0.0",
  "name": "My Template",
  "name_i18n": {"en": "My Template", "zh": "我的模板"},
  "description": "Template description",
  "author": "author-name",
  "tags": ["report", "interactive"],

  "dependencies": {
    "python_packages": ["ollama>=0.1.0"],
    "external_services": [
      {
        "name": "Ollama",
        "type": "ollama",
        "required": true,
        "check_url": "http://localhost:11434/api/tags"
      }
    ]
  },

  "capabilities": {
    "needs_user_input": false,
    "generates_dynamic_queries": false,
    "uses_ai": false
  }
}
```

#### template.json (Static Report)

```json
{
  "type": "static",
  "queries": [
    {
      "name": "total_income",
      "bql": "SELECT sum(position) WHERE account ~ 'Income'"
    }
  ],
  "layout": [
    {
      "type": "metric",
      "title": "Total Income",
      "value": "{{total_income.sum_position}}"
    },
    {
      "type": "chart",
      "chart_type": "bar",
      "query": "total_income",
      "x_key": "account",
      "y_key": "sum_position"
    }
  ]
}
```

#### template.json (Interactive)

```json
{
  "type": "interactive",
  "input_form": {
    "fields": [
      {
        "name": "natural_query",
        "type": "textarea",
        "label": "Describe what you want",
        "required": true
      }
    ],
    "submit_endpoint": "/api/generate"
  },
  "layout": [
    {"type": "form", "source": "input_form"},
    {"type": "chart", "data_source": "{{query_result}}"}
  ]
}
```

### Data Flow

```
User Action → Fava Route → MiratoExtension
                              ↓
                        Template Registry
                              ↓
                        Load Template
                              ↓
                        Check Dependencies ✓
                              ↓
                   ┌──────────┴──────────┐
                   ↓                     ↓
            Static Template      Interactive Template
                   ↓                     ↓
            Execute Queries      Wait for User Input
                   ↓                     ↓
            Render Layout         Call handler.py
                   ↓                     ↓
                   └──────────┬──────────┘
                              ↓
                        Resolve Placeholders
                              ↓
                        Render HTML
                              ↓
                        Return to User
```

### Configuration

Plugin configuration via `.fava/config.py`:

```python
plugins = ["fava_mirato"]

FAVA_MIRATO_CONFIG = {
    "template_repos": [
        "https://github.com/fatsheep/fava-mirato-templates",
    ],
    "ollama": {
        "url": "http://localhost:11434",
        "model": "llama2"
    },
    "security": {
        "allow_custom_handlers": True,
        "sandbox_mode": True
    }
}
```

**Important**: Do NOT use `option "plugin"` in Beancount files. Use `.fava/config.py` or `custom "fava-extension" "fava_mirato"`.

### Routes

- `/<bfile>/mirato/` - Marketplace home
- `/<bfile>/mirato/templates/` - Template list
- `/<bfile>/mirato/templates/<id>` - Template detail/render page
- `/mirato/api/templates/list` - Get template list (JSON)
- `/mirato/api/templates/install` - Install template (POST)
- `/mirato/api/query` - Execute BQL query (POST)
- `/mirato/static/<file>` - Static assets

## Important Implementation Notes

### Template Development

1. **Create New Template**:
   - Create directory in `fava_mirato/templates/marketplace/<template-id>/`
   - Add `manifest.json` and `template.json`
   - Optionally add `handler.py` for custom logic
   - Add to template registry

2. **Template Handler Pattern** (for interactive/AI templates):
   ```python
   from fava_mirato.template_api import TemplateHandler

   class MyHandler(TemplateHandler):
       def check_dependencies(self) -> dict:
           """Check if dependencies are available"""
           pass

       async def handle_request(self, user_input, context) -> dict:
           """Process user input and return results"""
           # Access ledger via context
           accounts = context.get_accounts()
           result = context.execute_bql(query)
           return {"query_result": result}
   ```

3. **Dependency Checking**:
   - Always check dependencies before rendering template
   - Show user-friendly error if dependencies missing
   - Provide installation instructions

4. **BQL Query Execution**:
   - Use `context.execute_bql()` or `ledger.query_shell.execute_query_serialised()`
   - Always validate queries before execution
   - Handle both `QueryResultTable` and `QueryResultText`

5. **Placeholder Resolution**:
   - Format: `{{query_name.field_name}}`
   - Resolved from first record of query results
   - Used in TextBlock and MetricBlock components

### Marketplace Architecture

1. **Template Discovery**:
   - Scan local `fava_mirato/templates/marketplace/`
   - Fetch remote `registry.json` from GitHub repos
   - Cache template metadata

2. **Template Installation**:
   - Download template files to `~/.fava-mirato/templates/`
   - Install Python dependencies via pip
   - Register in local template database

3. **Version Management**:
   - Check remote for updates
   - Support multiple versions installed simultaneously
   - Allow rollback to previous versions

### Security Considerations

1. **Custom Handlers**:
   - Sandboxed execution (if `sandbox_mode: true`)
   - Limit filesystem access
   - Timeout long-running operations

2. **BQL Validation**:
   - Validate all user-generated queries
   - Prevent injection attacks
   - Rate limit query execution

3. **Template Sources**:
   - Verify template signatures (future)
   - Allow only trusted repos by default
   - Warn users about third-party templates

## File Structure

```
fava_mirato/
├── plugin.py              # Main extension entry point
├── template_registry.py   # Template discovery & management
├── template_loader.py     # Template loading & validation
├── dependency_manager.py  # Dependency checking
├── template_dsl.py       # Template DSL definitions
├── marketplace.py        # Template execution engine
├── api.py               # API routes
├── ollama_client.py     # Ollama integration (for AI templates)
├── template_manager.py  # (Legacy) Old template system
├── templates/           # HTML templates & marketplace templates
│   ├── marketplace/     # JSON template definitions
│   │   ├── yearly_overview.json
│   │   └── ai-financial-report/
│   │       ├── manifest.json
│   │       ├── template.json
│   │       └── handler.py
│   ├── mirato_marketplace_list.html
│   └── mirato_marketplace_detail.html
└── static/             # JS/CSS assets
```

## Common Development Tasks

### Adding a Static BQL Template

1. Create `fava_mirato/templates/marketplace/my-template.json`:
```json
{
  "id": "my-template",
  "title": "My Template",
  "description": "...",
  "queries": [
    {"name": "q1", "bql": "SELECT ..."}
  ],
  "layout": [
    {"type": "metric", "title": "...", "value": "{{q1.field}}"}
  ]
}
```

2. Restart Fava - template appears automatically

### Adding an Interactive Template with Handler

1. Create directory: `fava_mirato/templates/marketplace/my-interactive/`
2. Add `manifest.json` (with dependencies)
3. Add `template.json` (with input_form)
4. Add `handler.py` (implement TemplateHandler)
5. Register handler in `template_loader.py`

### Adding a New Component Type

1. Add dataclass in `template_dsl.py`
2. Update `Component` union type
3. Add loader in `_load_component()`
4. Add renderer in `plugin.py` or template HTML
5. Add frontend JavaScript if needed

### Testing Template Dependencies

```python
# In template handler
def check_dependencies(self):
    try:
        import required_package
        return {"available": True}
    except ImportError:
        return {
            "available": False,
            "error": "Please install: pip install required_package"
        }
```

## Debugging

- Use `--debug` flag for auto-reload
- Check browser console for JavaScript errors
- Check terminal for Python exceptions
- Template loading errors appear in marketplace list
- Use `/mirato/api/templates/validate/<id>` to test template validity

## Future Roadmap

1. **Phase 1**: Core marketplace architecture (current)
2. **Phase 2**: Separate template repository (`fava-mirato-templates`)
3. **Phase 3**: AI template implementation with Ollama
4. **Phase 4**: Template versioning and auto-updates
5. **Phase 5**: Template sandboxing and security
6. **Phase 6**: Community template submission system
