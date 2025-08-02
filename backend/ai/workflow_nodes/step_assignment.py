from backend.streaming.state import State
from langgraph.types import Send


def assign_steps_node(state: State):
    return [Send("explorer_node",{'step' : s }) for s in state['plan'].steps] 