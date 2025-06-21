import json

def get_description_from_role_json(role :str):
    with open('backend/roles.json', 'r') as file:
        data = json.load(file)
        for item in data["roles"]:
            if item["role"] == role:
                return item["description"]
    return None

def check_if_general_or_law(state):
    if "GENERAL" in state['category']:
        return "GENERAL"
    else:
        return "LAW_KPI"

def check_if_data_or_analysis(state):
    if "DATABASE" in state['query_type']:
        return "DATABASE"
    elif "ANALYSIS" in state['query_type']:
        return "ANALYSIS"
    else:
        return "REPORT"
