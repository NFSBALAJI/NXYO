# 📝 Plan: Integrating Previous Thread Messages into LawKPI SQL Agent

## **Objective**
Enhance the LawKPI SQL Agent to utilize the last 3 previous user messages and agent responses in the current thread as additional context for generating the current response. This will improve continuity, context-awareness, and the quality of multi-turn interactions, while maintaining compatibility with the agent’s LLM-inferred persona and streaming architecture.

---

## **Background & Reference**
- The current agent plan (see `LAWKPI_AGENT_PLAN.md`) focuses on single-turn query analysis, LLM-inferred personas, terminology mapping, and streaming responses.
- There is no explicit support for using prior thread messages or responses as context in the current implementation.
- Multi-turn context is essential for handling follow-up questions, clarifications, and maintaining conversational coherence.

---

## **Design Principles**
- **Thread-Aware Context**: The agent should access and utilize the last 3 user/agent message pairs in the current thread.
- **Persona Consistency**: Previous messages should inform persona inference and terminology mapping, supporting more accurate analytical perspective detection.
- **Streaming Compatibility**: The integration must not disrupt the agent’s streaming response and chart generation pipeline.
- **Backward Compatibility**: The agent should still function for single-turn queries if no prior context is available.

---

## **Integration Points (Referencing Agent Plan)**
1. **Internal State Management**  
   - Extend `_LawKPIAgentState` to include a `thread_history` field containing the last 3 message/response pairs.
   - Ensure this field is updated at each turn.

2. **Workflow Update**  
   - Update the internal LangGraph workflow (see Section 4.1 in the plan) to:
     - Accept `thread_history` as part of the state.
     - Pass `thread_history` to all relevant workflow nodes, especially:
       - `_detect_stakeholder_context_node`
       - `_interpret_terminology_node`
       - `_analyze_query_node`
       - `_generate_stakeholder_response_node`

3. **Persona Inference & Query Analysis**  
   - Modify persona inference logic to consider patterns and terminology from previous messages, not just the current query.
   - Use prior context to resolve ambiguous references (e.g., pronouns, "as above", "same as before").

4. **Prompt Engineering**  
   - Update prompt templates in `lawkpi_prompts.py` to include a section for recent thread history.
   - Ensure all prompt categories (terminology, SQL generation, response formatting) can leverage prior context.

5. **Clarification & Engagement**  
   - Use previous messages to reduce unnecessary clarification requests and improve engagement continuity.
   - Stream educational and process transparency content that references prior discussion when relevant.

6. **Testing & Validation**  
   - Add multi-turn conversation scenarios to the testing strategy (see Section 10 in the plan).
   - Validate that the agent maintains context and persona consistency across turns.

---

## **Implementation Steps**
1. **State & Data Model**
   - Add `thread_history` to `_LawKPIAgentState`.
   - Define structure: list of dicts with `user_message` and `agent_response`.

2. **API & Interface**
   - Update `process_query` method to accept and process thread history.
   - Ensure API endpoints can pass thread context to the agent.

3. **Workflow & Node Updates**
   - Pass `thread_history` through all workflow nodes.
   - Update context detection and terminology mapping to use thread history.

4. **Prompt Updates**
   - Refactor prompt templates to include a formatted thread history section.

5. **Testing**
   - Create test cases for follow-up questions, context carryover, and clarification reduction.

---

## **Notes**
- All changes should be documented in the agent’s code and user documentation.
- The approach should remain modular and maintainable, in line with the existing agent plan.

---

## 🚀 **Implementation Strategy: Minimum Testable Versions (MTVs) for Thread Context Integration**

### **MTV-TC1: Basic Thread History State Management** 
*Target: 1-2 days development*

**Foundation**: Thread history data structure and state management

**Key Features:**
- Extend `_LawKPIAgentState` to include `thread_history` field
- Add thread history data validation and formatting
- Update agent initialization to handle thread context
- Basic thread history retrieval from unified SQLite database
- Thread history limitation to last 3 message pairs

**Success Criteria:**
- Agent accepts thread history in `process_query()` method
- Thread history stored and maintained in agent state
- State management works with unified SQLite checkpointer
- No breaking changes to existing single-turn functionality

**Test Scenarios:**
- Single query (no history) → works as before
- Query with 1 previous exchange → history accessible in state
- Query with 3+ previous exchanges → only last 3 retained

---

### **MTV-TC2: Context-Aware Persona Inference**
*Target: 2-3 days development*

**Enhancement**: Multi-turn persona detection and consistency

**Key Features:**
- Update `_detect_stakeholder_context_node()` to analyze thread history patterns
- Persona consistency tracking across conversation turns
- Terminology pattern recognition from previous messages
- Context-aware confidence scoring for persona inference
- Thread-based persona memory and evolution

**Success Criteria:**
- Persona inference considers previous 3 message pairs
- Persona consistency maintained across related queries
- Improved persona detection accuracy with conversation context
- Context-aware confidence indicators in logging

**Test Conversations:**
- Turn 1: "What's our utilization rate?" (Managing Partner-style)
- Turn 2: "How does that compare to revenue?" (should maintain/evolve to CFO-style)
- Turn 3: "Show me the quarterly trends" (should maintain established context)

---

### **MTV-TC3: Enhanced Terminology Resolution**
*Target: 2-3 days development*

**Enhancement**: Context-aware terminology interpretation and reference resolution

**Key Features:**
- Update `_interpret_terminology_node()` with thread history analysis
- Pronoun and reference resolution ("it", "that metric", "same analysis")
- Context-carried terminology preferences from previous queries
- Reduced ambiguity through historical context
- Thread-aware clarification request system

**Success Criteria:**
- Resolves ambiguous references using thread context
- Maintains terminology consistency across turns
- Reduces unnecessary clarification requests
- Context-aware terminology mapping with 95%+ accuracy

**Test Conversations:**
- Turn 1: "Show me attorney performance metrics"
- Turn 2: "How does it compare to last quarter?" (resolves "it" to attorney performance)
- Turn 3: "Break that down by practice area" (resolves "that" to quarterly attorney performance)

---

### **MTV-TC4: Contextual Query Analysis and SQL Enhancement**
*Target: 3-4 days development*

**Enhancement**: Thread-aware query understanding and SQL generation

**Key Features:**
- Update `_analyze_query_node()` with conversation context analysis
- Thread-aware SQL generation building on previous queries
- Context-carried filters and parameters from previous queries
- Enhanced query decomposition using thread history
- Conversation-aware data relationships and joins

**Success Criteria:**
- Understands implicit references to previous data requests
- Generates SQL that builds logically on previous queries
- Maintains context-appropriate data filtering and grouping
- Handles follow-up questions without losing context

**Test Conversations:**
- Turn 1: "Show revenue by practice area for Q1"
- Turn 2: "Now show the same for Q2" (should maintain practice area focus and structure)
- Turn 3: "Compare both quarters" (should combine previous Q1 and Q2 data)

---

### **MTV-TC5: Context-Enhanced Response Generation and Streaming**
*Target: 2-3 days development*

**Enhancement**: Thread-aware response formatting and user engagement

**Key Features:**
- Update `_generate_stakeholder_response_node()` with conversation continuity
- Thread-aware response formatting that references previous discussions
- Context-enhanced user engagement content
- Conversation-aware chart generation building on previous visualizations
- Thread-consistent terminology and analytical perspective in responses

**Success Criteria:**
- Responses reference and build on previous conversation elements
- Maintains conversational flow and context acknowledgment
- Chart generation considers previous visualizations for consistency
- User engagement content avoids repetition and builds on previous insights

**Test Experience:**
- Turn 1: User asks about utilization → Agent provides comprehensive analysis
- Turn 2: User asks follow-up → Agent references previous analysis, builds incrementally
- Turn 3: User asks comparison → Agent seamlessly integrates previous context

---

### **MTV-TC6: Production-Ready Multi-Turn Integration**
*Target: 2-3 days development*

**Complete Integration**: Full thread context system with monitoring and optimization

**Key Features:**
- Complete prompt template updates in `lawkpi_prompts.py` for thread context
- Performance optimization for thread history processing
- Enhanced logging for multi-turn conversation tracking
- Error handling for corrupted or incomplete thread history
- Thread context cleanup and memory management

**Success Criteria:**
- All prompt templates effectively utilize thread context
- Performance impact <10% for thread context processing
- Comprehensive logging tracks conversation evolution
- Graceful handling of edge cases and errors
- Production-ready multi-turn conversation capabilities

**Production Test Scenarios:**
- Long conversations (10+ turns) with context maintenance
- Interrupted conversations resuming with context
- Mixed persona conversations (CEO → CFO → Managing Partner)
- Edge cases with corrupted thread history
- Performance under concurrent multi-turn conversations

---

## 📊 **Thread Context MTV Implementation Sequence**

### **Week 1: Foundation and Core Context (MTV-TC1 + MTV-TC2)**
**Days 1-2**: Basic thread history state management and data structures
**Days 3-5**: Context-aware persona inference and consistency tracking

### **Week 2: Enhanced Understanding (MTV-TC3 + MTV-TC4)**
**Days 6-8**: Context-aware terminology resolution and reference handling
**Days 9-12**: Thread-aware query analysis and SQL generation enhancement

### **Week 3: Complete Integration (MTV-TC5 + MTV-TC6)**
**Days 13-15**: Context-enhanced response generation and streaming
**Days 16-18**: Production integration with optimization and monitoring

---

## 🎯 **Success Metrics by Thread Context MTV**

### **MTV-TC1 Metrics:**
- Thread history processing time < 100ms
- Zero state management errors with thread context
- 100% backward compatibility with single-turn queries

### **MTV-TC2 Metrics:**
- Persona consistency across turns > 90%
- Context-enhanced persona detection accuracy > 85%
- Reduced persona switching without logical reason by 80%

### **MTV-TC3 Metrics:**
- Reference resolution accuracy > 95%
- Clarification request reduction > 60%
- Context-carried terminology consistency > 90%

### **MTV-TC4 Metrics:**
- Context-aware SQL generation accuracy > 90%
- Follow-up query processing time < 8 seconds
- Data relationship understanding in multi-turn > 85%

### **MTV-TC5 Metrics:**
- Conversation continuity rating > 4/5
- Context reference accuracy in responses > 90%
- User satisfaction with multi-turn interactions > 4/5

### **MTV-TC6 Metrics:**
- Multi-turn conversation uptime > 99%
- Thread context processing overhead < 10%
- Long conversation (10+ turns) success rate > 95%

---

## 🔧 **Thread Context Technical Integration Points**

### **Enhanced State Management**
```python
class _LawKPIAgentState:
    # ...existing fields...
    thread_history: List[Dict[str, Any]]  # Last 3 user/agent message pairs
    persona_evolution: Dict[str, Any]      # Track persona changes over conversation
    terminology_context: Dict[str, Any]    # Carry terminology preferences across turns
    conversation_metadata: Dict[str, Any]  # Turn count, conversation themes, etc.
```

### **Workflow Node Enhancements**
```python
def _detect_stakeholder_context_node(self, state: _LawKPIAgentState) -> dict:
    # Enhanced with thread history analysis
    current_query = state.current_query
    thread_history = state.thread_history
    
    # Analyze conversation patterns for persona consistency
    persona_indicators = self._analyze_thread_persona_patterns(thread_history)
    current_indicators = self._analyze_query_patterns(current_query)
    
    # Combine context for more accurate persona inference
    inferred_persona = self._infer_persona_with_context(
        current_indicators, 
        persona_indicators,
        state.persona_evolution
    )
```

### **Enhanced Prompt Templates**
```python
THREAD_CONTEXT_PROMPT_TEMPLATE = """
Previous Conversation Context:
{thread_history_formatted}

Current Query: {current_query}

Based on the conversation history and current query:
1. Maintain persona consistency from previous exchanges
2. Resolve any references to previous discussions
3. Build upon previous analysis when relevant
4. Avoid repeating information already provided
"""
```

### **Performance Optimization**
- **Thread History Caching**: Cache processed thread context to avoid recomputation
- **Selective Context Loading**: Load only relevant portions of thread history based on query type
- **Context Compression**: Summarize older messages while preserving key context
- **Incremental Processing**: Process new messages incrementally rather than reprocessing full history

---

## **References**
- See `LAWKPI_AGENT_PLAN.md` for current architecture, workflow, and design patterns.
- Ensure compatibility with all phases and features described in the plan, especially LLM-inferred personas, terminology mapping, and streaming response generation.

---
