import uuid
import json
from typing import Dict, Optional
from backend.streaming.state import State
from backend.logging.logging_config import get_component_logger
from backend.database.unified_db_manager import UnifiedDatabaseManager


def lawfirm_rules_node(state: State) -> dict:
    """
    Lawfirm rules node that reads lawfirm-specific rules from database and sets them in the state.
    Uses user_id to identify the user's lawfirm and loads their custom rules.
    """
    # Get thread_id and user_id for logging correlation
    thread_id = getattr(state, '_thread_id', None) or state.get('thread_id') or str(uuid.uuid4())
    user_id = state.get('user_id')
    logger = get_component_logger("lawfirm_rules_node", thread_id=thread_id, user_id=user_id)
    
    logger.info("Entering lawfirm rules node", extra={
        "workflow_step": "lawfirm_rules_node_start",
        "thread_id": thread_id,
        "user_id": user_id
    })
    
    if not user_id:
        logger.error("No user_id found in state", extra={
            "workflow_step": "lawfirm_rules_node_error",
            "thread_id": thread_id
        })
        return {"lawfirm_rules": {"rules": []}, "error": "User authentication required for accessing lawfirm rules"}
    
    try:
        # Get unified database manager to access SQLite database
        db_manager = UnifiedDatabaseManager()
        chat_db = db_manager.get_chat_db()
        
        if not chat_db.connection:
            chat_db.connect()
        
        # Get user with lawfirm information
        user_with_lawfirm = chat_db.get_user_with_lawfirm(int(user_id))
        
        if not user_with_lawfirm:
            logger.warning("User not found in database", extra={
                "workflow_step": "lawfirm_rules_node_user_not_found",
                "thread_id": thread_id,
                "user_id": user_id
            })
            return {"lawfirm_rules": {"rules": []}, "error": "User not found"}
        
        lawfirm_id = user_with_lawfirm.get('lawfirm_id')
        
        if not lawfirm_id:
            logger.info("User has no associated lawfirm", extra={
                "workflow_step": "lawfirm_rules_node_no_lawfirm",
                "thread_id": thread_id,
                "user_id": user_id
            })
            return {"lawfirm_rules": {"rules": []}}
        
        # Get lawfirm data including custom rules
        lawfirm_data = chat_db.get_lawfirm_by_id(lawfirm_id)
        
        if not lawfirm_data:
            logger.warning("Lawfirm not found in database", extra={
                "workflow_step": "lawfirm_rules_node_lawfirm_not_found",
                "thread_id": thread_id,
                "user_id": user_id,
                "lawfirm_id": lawfirm_id
            })
            return {"lawfirm_rules": {"rules": []}, "error": "Lawfirm not found"}
        
        custom_rules_str = lawfirm_data.get('custom_rules')
        
        if not custom_rules_str:
            logger.info("No custom rules found for lawfirm", extra={
                "workflow_step": "lawfirm_rules_node_no_rules",
                "thread_id": thread_id,
                "user_id": user_id,
                "lawfirm_id": lawfirm_id,
                "lawfirm_name": lawfirm_data.get('name')
            })
            # Return empty rules structure instead of None to avoid workflow failures
            return {"lawfirm_rules": {"rules": []}}
        
        # Parse the JSON rules
        try:
            rules_data = json.loads(custom_rules_str)
            
            # Validate the expected structure
            if not isinstance(rules_data, dict) or 'rules' not in rules_data:
                logger.warning("Invalid rules structure: missing 'rules' key, returning empty rules", extra={
                    "workflow_step": "lawfirm_rules_node_invalid_structure",
                    "thread_id": thread_id,
                    "user_id": user_id,
                    "lawfirm_id": lawfirm_id
                })
                return {"lawfirm_rules": {"rules": []}}
            
            rules_list = rules_data.get('rules', [])
            
            if not isinstance(rules_list, list):
                logger.warning("Invalid rules structure: 'rules' must be a list, returning empty rules", extra={
                    "workflow_step": "lawfirm_rules_node_invalid_rules_list",
                    "thread_id": thread_id,
                    "user_id": user_id,
                    "lawfirm_id": lawfirm_id
                })
                return {"lawfirm_rules": {"rules": []}}
            
            # Validate each rule has required fields
            validated_rules = []
            for i, rule in enumerate(rules_list):
                if not isinstance(rule, dict):
                    logger.warning(f"Skipping invalid rule at index {i}: not a dictionary", extra={
                        "workflow_step": "lawfirm_rules_node_invalid_rule",
                        "thread_id": thread_id,
                        "user_id": user_id,
                        "rule_index": i
                    })
                    continue
                
                # Check required fields
                required_fields = ['name', 'description', 'apply']
                missing_fields = [field for field in required_fields if field not in rule]
                
                if missing_fields:
                    logger.warning(f"Skipping invalid rule at index {i}: missing fields {missing_fields}", extra={
                        "workflow_step": "lawfirm_rules_node_missing_fields",
                        "thread_id": thread_id,
                        "user_id": user_id,
                        "rule_index": i,
                        "missing_fields": missing_fields
                    })
                    continue
                
                # Validate 'apply' field values
                apply_value = rule.get('apply', '').lower()
                if apply_value not in ['intelligently', 'always']:
                    logger.warning(f"Rule at index {i} has invalid 'apply' value: {apply_value}. Expected 'intelligently' or 'always'", extra={
                        "workflow_step": "lawfirm_rules_node_invalid_apply",
                        "thread_id": thread_id,
                        "user_id": user_id,
                        "rule_index": i,
                        "apply_value": apply_value
                    })
                    # Still include the rule but log the warning
                
                validated_rules.append(rule)
            
            logger.info("Successfully loaded lawfirm rules", extra={
                "workflow_step": "lawfirm_rules_node_success",
                "thread_id": thread_id,
                "user_id": user_id,
                "lawfirm_id": lawfirm_id,
                "lawfirm_name": lawfirm_data.get('name'),
                "rules_count": len(validated_rules)
            })
            
            return {
                "lawfirm_rules": {
                    "rules": validated_rules
                }
            }
            
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse custom rules JSON: {str(e)}, returning empty rules", extra={
                "workflow_step": "lawfirm_rules_node_json_error",
                "thread_id": thread_id,
                "user_id": user_id,
                "lawfirm_id": lawfirm_id,
                "error": str(e)
            })
            # Return empty rules structure instead of None to avoid workflow failures
            return {"lawfirm_rules": {"rules": []}}
    
    except Exception as e:
        logger.error("Error retrieving lawfirm rules", extra={
            "workflow_step": "lawfirm_rules_node_error",
            "thread_id": thread_id,
            "user_id": user_id,
            "error": str(e)
        })
        # Return empty rules structure instead of None to avoid workflow failures
        return {"lawfirm_rules": {"rules": []}, "error": f"Error retrieving lawfirm rules: {str(e)}"}
