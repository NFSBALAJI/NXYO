# Backend Directory Structure

This directory contains the organized backend modules for the Nyxo application.

## Directory Structure

```
backend/
├── __init__.py
├── README.md
├── core/                    # Core application modules
│   ├── __init__.py
│   ├── config.py           # Configuration settings
│   ├── auth.py             # Authentication and JWT handling
│   └── utils.py            # General utility functions
├── database/               # Database-related modules
│   ├── __init__.py
│   ├── sqlite_db.py        # SQLite database operations
│   ├── oracle_db.py        # Oracle database operations
│   ├── oracle_synonym_database.py
│   ├── unified_db_manager.py
│   ├── unified_sqlite_checkpointer.py
│   ├── database_engagement.py
│   ├── database_progress_system.py
│   ├── db_tools.py
│   ├── init_sqlite_db.py
│   ├── init_unified_db.py
│   └── dump_chat_history.py
├── ai/                     # AI and LLM related modules
│   ├── __init__.py
│   ├── llm_model.py        # LLM model configurations
│   ├── ai_tools.py         # AI utility functions
│   ├── exploration.py      # AI exploration logic
│   ├── category_decision.py
│   ├── terminology_enhancement.py
│   ├── simple_vector_search.py
│   ├── plan.py
│   ├── workflow.py
│   └── Prompts.py          # AI prompt templates
├── user_management/        # User management modules
│   ├── __init__.py
│   ├── user_agent_pool.py
│   ├── user_connection_pool.py
│   └── user_pool_utils.py
├── streaming/              # Streaming and progress modules
│   ├── __init__.py
│   ├── progress_streaming.py
│   └── state.py
├── logging/                # Logging modules
│   ├── __init__.py
│   ├── logging_config.py
│   └── logger_utils.py
└── data/                   # Data files
    └── roles.json
```

## Module Categories

### Core (`core/`)
- **config.py**: Application configuration and environment variables
- **auth.py**: JWT authentication and user authorization
- **utils.py**: General utility functions used across the application

### Database (`database/`)
- **sqlite_db.py**: SQLite database operations and user management
- **oracle_db.py**: Oracle database connectivity and operations
- **oracle_synonym_database.py**: Oracle synonym handling
- **unified_db_manager.py**: Unified database management interface
- **database_engagement.py**: User engagement tracking
- **database_progress_system.py**: Progress tracking system
- **db_tools.py**: Database utility tools
- **init_*.py**: Database initialization scripts
- **dump_chat_history.py**: Chat history export utilities

### AI (`ai/`)
- **llm_model.py**: LLM model configurations (Groq, OpenAI)
- **ai_tools.py**: AI utility functions and helpers
- **exploration.py**: AI exploration and analysis logic
- **category_decision.py**: Category classification logic
- **terminology_enhancement.py**: Terminology processing
- **simple_vector_search.py**: Vector search functionality
- **plan.py**: AI planning and strategy
- **workflow.py**: AI workflow management
- **Prompts.py**: AI prompt templates and configurations

### User Management (`user_management/`)
- **user_agent_pool.py**: User agent pool management
- **user_connection_pool.py**: User connection pooling
- **user_pool_utils.py**: User pool utility functions

### Streaming (`streaming/`)
- **progress_streaming.py**: Real-time progress streaming
- **state.py**: Application state management

### Logging (`logging/`)
- **logging_config.py**: Logging configuration and setup
- **logger_utils.py**: Logging utility functions

### Data (`data/`)
- **roles.json**: User role definitions and permissions

## Migration Notes

When migrating from the old flat structure:
1. Update all import statements to reflect the new module paths
2. Update any relative imports to use the new directory structure
3. Ensure all `__init__.py` files are created in each subdirectory
4. Test all functionality after migration to ensure imports work correctly

## Benefits of This Structure

1. **Better Organization**: Related functionality is grouped together
2. **Easier Navigation**: Developers can quickly find relevant modules
3. **Improved Maintainability**: Changes to specific areas are isolated
4. **Scalability**: New modules can be added to appropriate categories
5. **Clear Separation of Concerns**: Each directory has a specific purpose 