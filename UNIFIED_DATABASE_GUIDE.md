# Unified SQLite Database: Chat History + LangGraph Checkpointer

## Overview

This solution enables you to use your existing chat history SQLite database as a LangGraph checkpointer, allowing both chat storage and workflow state management in a single database file.

## ✅ What This Achieves

- **Single Database**: Both chat history and workflow checkpoints in one SQLite file
- **Preserved Data**: All existing chat history remains intact and accessible
- **Workflow Persistence**: LangGraph workflows can save and resume state
- **Thread Organization**: Both chat messages and workflow states organized by thread_id
- **Backward Compatibility**: Existing chat functionality unchanged

## 📊 Database Schema

The unified database contains these tables:

### Existing Tables (Preserved)
```sql
chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    message TEXT NOT NULL,
    response TEXT NOT NULL,
    thread_id TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    schema TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### New Tables (Added for LangGraph)
```sql
checkpoints (
    thread_id TEXT NOT NULL,
    checkpoint_ns TEXT NOT NULL DEFAULT '',
    checkpoint_id TEXT NOT NULL,
    parent_checkpoint_id TEXT,
    type TEXT,
    checkpoint BLOB,
    metadata BLOB,
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
);

writes (
    thread_id TEXT NOT NULL,
    checkpoint_ns TEXT NOT NULL DEFAULT '',
    checkpoint_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    idx INTEGER NOT NULL,
    channel TEXT NOT NULL,
    type TEXT,
    value BLOB,
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)
);
```

## 🚀 Quick Start

### 1. Initialize the Unified Database
```bash
cd /path/to/nyxo-backend
python backend/init_unified_db.py
```

### 2. Use in Your Code

#### Basic Usage
```python
from backend.unified_db_manager import create_database_manager

# Create unified database manager
db_manager = create_database_manager()

# Use chat functionality (existing)
db_manager.save_chat_message(
    message="What is our revenue?",
    response="Revenue is $5.2M",
    thread_id="user-thread-123",
    user_id="user123"
)

# Get chat history (existing)
history = db_manager.get_chat_history(thread_id="user-thread-123")

# Use workflow with checkpointer (new)
from backend.workflow import get_workflow

workflow = get_workflow()
result = workflow.invoke(
    {"query": "Analyze legal trends"},
    config={"configurable": {"thread_id": "user-thread-123"}}
)

db_manager.close()
```

#### Advanced Workflow Usage
```python
from backend.workflow import get_workflow

# Get workflow with unified checkpointer
workflow = get_workflow()

# Configure for specific thread
thread_config = {
    "configurable": {
        "thread_id": "analysis-session-456",
    }
}

# Stream workflow execution with checkpointing
for chunk in workflow.stream({"query": "Monthly revenue analysis"}, config=thread_config):
    print(f"Step completed: {list(chunk.keys())}")

# Resume from last checkpoint if needed
state = workflow.get_state(config=thread_config)
print(f"Current state: {state.values}")
```

## 📈 Benefits

### 1. **Data Consolidation**
- Single database file for all conversation and workflow data
- Simplified backup and maintenance
- Consistent thread-based organization

### 2. **Workflow Persistence**
- Workflows can be paused and resumed
- Long-running analyses can survive restarts
- Human-in-the-loop interactions supported

### 3. **Enhanced Analytics**
- Correlate chat conversations with workflow executions
- Track user interaction patterns across both systems
- Unified reporting and monitoring

### 4. **Resource Efficiency**
- Reduced database connections
- Shared connection pooling
- Lower memory footprint

## 🔧 Implementation Details

### File Structure
```
backend/
├── unified_sqlite_checkpointer.py  # Core unified checkpointer
├── unified_db_manager.py           # High-level management utilities  
├── init_unified_db.py             # Database initialization
├── test_unified_db.py             # Testing utilities
├── demo_unified_usage.py          # Usage demonstration
└── workflow.py                    # Updated to use unified checkpointer
```

### Key Classes

#### `UnifiedSQLiteCheckpointer`
- Manages single SQLite connection for both purposes
- Provides separate interfaces for chat and workflow operations
- Handles thread-safe database access

#### `UnifiedDatabaseManager`
- High-level API for database operations
- Convenience methods for common tasks
- Statistics and monitoring capabilities

### Thread Safety
The implementation uses `check_same_thread=False` for SQLite connections to enable cross-thread usage. This is safe because:
- Single connection is shared consistently
- Proper connection lifecycle management
- LangGraph handles its own thread safety

## 📊 Monitoring and Statistics

### Thread Statistics
```python
# Get comprehensive thread statistics
stats = db_manager.get_thread_statistics("thread-123")
print(stats)
# Output:
# {
#     'thread_id': 'thread-123',
#     'chat_messages': 15,
#     'workflow_checkpoints': 8,
#     'workflow_writes': 23,
#     'last_chat_activity': '2025-07-05 10:30:00',
#     'has_workflow_data': True
# }
```

### Database Overview
```python
# List all threads with activity
all_threads = db_manager.list_all_threads()
for thread in all_threads:
    print(f"Thread {thread['thread_id']}: "
          f"Chat={thread['chat_messages']}, "
          f"Workflow={thread['workflow_checkpoints']}")
```

## 🧹 Maintenance

### Cleanup Old Checkpoints
```python
# Remove checkpoints older than 30 days (keeps chat history)
deleted_count = db_manager.cleanup_old_checkpoints(days_old=30)
print(f"Deleted {deleted_count} old checkpoints")
```

### Database Health Check
```python
# Verify database integrity
connection = db_manager.connection
cursor = connection.cursor()

# Check table existence
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
required = {'chat_history', 'users', 'checkpoints', 'writes'}
print(f"Tables OK: {required.issubset(set(tables))}")

# Check record counts
for table in required:
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    print(f"{table}: {cursor.fetchone()[0]} records")
```

## 🔄 Migration from MemorySaver

If you were previously using MemorySaver, the transition is seamless:

### Before
```python
from langgraph.checkpoint.memory import MemorySaver

workflow = StateGraph(State)
checkpointer = MemorySaver()
compiled_workflow = workflow.compile(checkpointer=checkpointer)
```

### After
```python
from backend.unified_sqlite_checkpointer import create_unified_checkpointer

workflow = StateGraph(State)
unified_checkpointer = create_unified_checkpointer()
checkpointer = unified_checkpointer.get_checkpointer()
compiled_workflow = workflow.compile(checkpointer=checkpointer)
```

## ⚠️ Important Notes

1. **Backup**: Always backup your database before running the initialization
2. **Testing**: Test thoroughly in development before production deployment
3. **Monitoring**: Monitor database size growth with checkpointing enabled
4. **Cleanup**: Implement regular cleanup of old checkpoints to manage size

## 🎯 Use Cases

### 1. **Long-Running Analysis**
- Multi-step legal research workflows
- Complex data analysis pipelines
- Human review and approval steps

### 2. **Conversational AI with Memory**
- Chatbots that remember workflow state
- Interactive analysis sessions
- Progressive query refinement

### 3. **Audit and Compliance**
- Complete conversation and processing history
- Reproducible analysis workflows
- Regulatory compliance documentation

## 📝 Testing

Run the provided test scripts to verify functionality:

```bash
# Test basic functionality
python backend/test_unified_db.py

# See comprehensive demonstration
python backend/demo_unified_usage.py
```

This unified approach gives you the best of both worlds: preserved chat history functionality with powerful workflow state management, all in a single, efficiently managed SQLite database.
