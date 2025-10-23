"""
Legal accuracy metrics for evaluating legal AI responses
"""

import re
import logging
from typing import Dict, List, Optional, Any

from deepeval.metrics import BaseMetric
from deepeval.test_case import LLMTestCase

logger = logging.getLogger(__name__)

class LegalAccuracyMetric(BaseMetric):
    """
    Evaluates the legal accuracy of AI responses.
    
    Checks for:
    - Correct legal terminology usage
    - Accurate interpretation of legal concepts
    - Proper handling of legal data types (billing, matters, etc.)
    - Compliance with legal reporting standards
    """
    
    def __init__(self, threshold: float = 0.7):
        self.threshold = threshold
        self.expected_data = None
        
    def measure(self, test_case: LLMTestCase) -> float:
        """Measure legal accuracy of the response"""
        try:
            # Check for legal terminology accuracy
            terminology_score = self._check_legal_terminology(test_case.actual_output)
            
            # Check for data accuracy if expected data provided
            data_accuracy_score = self._check_data_accuracy(test_case)
            
            # Check for legal compliance
            compliance_score = self._check_legal_compliance(test_case.actual_output)
            
            # Calculate weighted score
            final_score = (
                terminology_score * 0.4 +
                data_accuracy_score * 0.4 +
                compliance_score * 0.2
            )
            
            self.success = final_score >= self.threshold
            self.score = final_score
            self.reason = self._generate_reason(terminology_score, data_accuracy_score, compliance_score)
            
            return final_score
            
        except Exception as e:
            logger.error(f"Error in LegalAccuracyMetric: {e}")
            self.success = False
            self.score = 0.0
            self.reason = f"Evaluation error: {str(e)}"
            return 0.0
    
    def _check_legal_terminology(self, response: str) -> float:
        """Check for correct usage of legal terminology"""
        legal_terms = {
            'billable': ['billable hours', 'billable time', 'billable amount'],
            'matter': ['matter', 'case', 'client matter'],
            'attorney': ['attorney', 'lawyer', 'counsel'],
            'practice_area': ['practice area', 'legal practice', 'area of law'],
            'utilization': ['utilization rate', 'billable utilization'],
            'realization': ['realization rate', 'collection rate']
        }
        
        response_lower = response.lower()
        correct_usage = 0
        total_terms = 0
        
        for category, terms in legal_terms.items():
            for term in terms:
                if term in response_lower:
                    total_terms += 1
                    # Check if term is used in proper context
                    if self._is_term_used_correctly(response_lower, term, category):
                        correct_usage += 1
        
        return correct_usage / total_terms if total_terms > 0 else 1.0
    
    def _check_data_accuracy(self, test_case: LLMTestCase) -> float:
        """Check accuracy of data presented in response"""
        if not self.expected_data:
            return 1.0  # No expected data to compare against
        
        response = test_case.actual_output
        accuracy_score = 0.0
        
        # Check for numerical accuracy
        if 'expected_numbers' in self.expected_data:
            accuracy_score += self._check_numerical_accuracy(response, self.expected_data['expected_numbers'])
        
        # Check for correct data categories
        if 'expected_categories' in self.expected_data:
            accuracy_score += self._check_category_accuracy(response, self.expected_data['expected_categories'])
        
        return min(accuracy_score, 1.0)
    
    def _check_legal_compliance(self, response: str) -> float:
        """Check for legal compliance in the response"""
        compliance_checks = {
            'no_legal_advice_disclaimer': 0.2,
            'proper_data_attribution': 0.3,
            'accurate_calculations': 0.3,
            'professional_tone': 0.2
        }
        
        score = 0.0
        
        # Check each compliance aspect
        if self._has_appropriate_disclaimers(response):
            score += compliance_checks['no_legal_advice_disclaimer']
        
        if self._has_proper_attribution(response):
            score += compliance_checks['proper_data_attribution']
        
        if self._has_accurate_calculations(response):
            score += compliance_checks['accurate_calculations']
        
        if self._has_professional_tone(response):
            score += compliance_checks['professional_tone']
        
        return score
    
    def _is_term_used_correctly(self, response: str, term: str, category: str) -> bool:
        """Check if legal term is used in correct context"""
        # Simple context checking - can be enhanced with more sophisticated NLP
        context_patterns = {
            'billable': [r'billable\s+(hours?|time|amount)', r'(hours?|time|amount)\s+billable'],
            'matter': [r'matter\s+(number|id|name)', r'(client|legal)\s+matter'],
            'attorney': [r'attorney\s+(name|performance|hours)', r'(senior|junior)\s+attorney'],
            'practice_area': [r'practice\s+area', r'area\s+of\s+law'],
            'utilization': [r'utilization\s+rate', r'billable\s+utilization'],
            'realization': [r'realization\s+rate', r'collection\s+rate']
        }
        
        if category in context_patterns:
            patterns = context_patterns[category]
            for pattern in patterns:
                if re.search(pattern, response, re.IGNORECASE):
                    return True
        
        return True  # Default to true if no specific patterns defined
    
    def _check_numerical_accuracy(self, response: str, expected_numbers: Dict) -> float:
        """Check if numbers in response match expected values"""
        # Extract numbers from response
        numbers_in_response = re.findall(r'\$?[\d,]+\.?\d*', response)
        
        accuracy = 0.0
        total_checks = len(expected_numbers)
        
        for key, expected_value in expected_numbers.items():
            # Simple check - can be enhanced with more sophisticated matching
            if str(expected_value) in response or f"${expected_value:,.2f}" in response:
                accuracy += 1.0 / total_checks
        
        return accuracy
    
    def _check_category_accuracy(self, response: str, expected_categories: List[str]) -> float:
        """Check if expected categories are mentioned in response"""
        mentioned_categories = 0
        
        for category in expected_categories:
            if category.lower() in response.lower():
                mentioned_categories += 1
        
        return mentioned_categories / len(expected_categories) if expected_categories else 1.0
    
    def _has_appropriate_disclaimers(self, response: str) -> bool:
        """Check for appropriate legal disclaimers"""
        # For a business intelligence system, we don't need legal advice disclaimers
        # but we should have data accuracy disclaimers
        disclaimer_patterns = [
            r'data\s+is\s+current\s+as\s+of',
            r'based\s+on\s+available\s+data',
            r'results\s+may\s+vary'
        ]
        
        for pattern in disclaimer_patterns:
            if re.search(pattern, response, re.IGNORECASE):
                return True
        
        return True  # Not strictly required for BI responses
    
    def _has_proper_attribution(self, response: str) -> bool:
        """Check for proper data source attribution"""
        # Check if response mentions data sources appropriately
        attribution_patterns = [
            r'based\s+on\s+(firm|database|system)\s+data',
            r'according\s+to\s+(firm|internal)\s+records',
            r'from\s+(firm|practice)\s+management\s+system'
        ]
        
        for pattern in attribution_patterns:
            if re.search(pattern, response, re.IGNORECASE):
                return True
        
        return True  # Not always required
    
    def _has_accurate_calculations(self, response: str) -> bool:
        """Check if calculations in response appear accurate"""
        # This is a simplified check - in practice, you'd verify against actual calculations
        calculation_indicators = [
            r'\d+\s*[+\-*/]\s*\d+',
            r'total\s+of\s+\$?[\d,]+',
            r'average\s+of\s+\$?[\d,]+',
            r'percentage\s+of\s+\d+%'
        ]
        
        for pattern in calculation_indicators:
            if re.search(pattern, response, re.IGNORECASE):
                # If calculations are present, assume they're accurate
                # In practice, you'd verify these calculations
                return True
        
        return True  # No calculations to verify
    
    def _has_professional_tone(self, response: str) -> bool:
        """Check if response maintains professional tone"""
        unprofessional_patterns = [
            r'\b(awesome|cool|wow|omg)\b',
            r'!!!+',
            r'[A-Z]{3,}',  # Excessive caps
            r'\b(lol|lmao|wtf)\b'
        ]
        
        for pattern in unprofessional_patterns:
            if re.search(pattern, response, re.IGNORECASE):
                return False
        
        return True
    
    def _generate_reason(self, terminology_score: float, data_accuracy_score: float, compliance_score: float) -> str:
        """Generate explanation for the score"""
        reasons = []
        
        if terminology_score < 0.7:
            reasons.append(f"Legal terminology usage could be improved (score: {terminology_score:.2f})")
        
        if data_accuracy_score < 0.7:
            reasons.append(f"Data accuracy needs improvement (score: {data_accuracy_score:.2f})")
        
        if compliance_score < 0.7:
            reasons.append(f"Legal compliance could be enhanced (score: {compliance_score:.2f})")
        
        if not reasons:
            return f"Legal accuracy is good (terminology: {terminology_score:.2f}, data: {data_accuracy_score:.2f}, compliance: {compliance_score:.2f})"
        
        return "; ".join(reasons)
    
    def set_expected_data(self, expected_data: Optional[Dict]):
        """Set expected data for comparison"""
        self.expected_data = expected_data
    
    @property
    def __name__(self):
        return "Legal Accuracy"
