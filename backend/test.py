import uuid
from http.client import responses

from langgraph.types import Command

from backend.state import State
from backend.workflow import get_workflow
from backend.workflow_methods import make_category_decision
from llm_model import GroqLLM
from IPython.display import Image, display
from oracle_db import OracleDB


def print_query_plan(plan):
    """Pretty prints the QueryPlan structure."""
    if not plan or not hasattr(plan, 'steps'):
        print("No valid plan to display")
        return

    print("\n📋 Query Plan:\n")
    for i, step in enumerate(plan.steps, 1):
        print("├── Description:", step.description)
        print("├── Reasoning:", step.reasoning)
        print("└── Action Items:")
        for j, action in enumerate(step.action_items, 1):
            print(f"    {j}. {action}")
        print()

state = State({'query':'What is height of burj khalifa?'})

# For testing, let get_workflow create its own checkpointer
chain = get_workflow()
# Save the graph to a file instead of displaying directly
# graph = chain.get_graph()
# print(graph.draw_ascii())

thread_config = {
    "configurable": {
        "thread_id": "thread-id-1",
    }
}
# user_input = ""
# state = chain.invoke({"query": state['query']}, config=thread_config)
# image = Image(chain.get_graph().draw_mermaid_png())
# with open("workflow_graph.png", "wb") as f:
#     f.write(image.data)




# # Using stream() to directly surface the `__interrupt__` information.
for chunk in chain.stream({"query": state['query']}, config=thread_config):
    print(chunk)
state = chain.get_state(config=thread_config)
print(state.values['answer'])
# print_query_plan(state['plan'])



# oradb = OracleDB()
# with oradb.connect():
#     print("Connected to Database")
