from backend.streaming.state import State


def synthesizer_node(state: State) -> dict:
    completed_context = "\n".join(state["completed_steps"])
    return {"complete_context": completed_context} 