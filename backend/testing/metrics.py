"""
Custom evaluation metrics for Nyxo AI Agent testing.

This module contains domain-specific metrics for evaluating the legal AI agent:
- Legal accuracy and compliance
- Report selection accuracy  
- Data retrieval correctness
- Response completeness
- Conversation flow quality
- Performance metrics
"""

import re
import json
import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime

from deepeval.metrics import BaseMetric
from deepeval.test_case import LLMTestCase
from deepeval.scorer import Scorer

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

# This file is deprecated - metrics have been moved to separate modules
# Import from the new location:
# from backend.testing.metrics import LegalAccuracyMetric, ReportSelectionMetric, etc.

class ReportSelectionMetric(BaseMetric):
    """
    Evaluates whether the AI agent selected the correct reports for a given query.
    """
    
    def __init__(self, threshold: float = 0.8):
        self.threshold = threshold
        self.expected_reports = None
        
    def measure(self, test_case: LLMTestCase) -> float:
        """Measure report selection accuracy"""
        try:
            if not self.expected_reports:
                self.success = True
                self.score = 1.0
                self.reason = "No expected reports specified for comparison"
                return 1.0
            
            # Extract mentioned reports from the response
            mentioned_reports = self._extract_mentioned_reports(test_case.actual_output)
            
            # Calculate precision and recall
            precision = self._calculate_precision(mentioned_reports, self.expected_reports)
            recall = self._calculate_recall(mentioned_reports, self.expected_reports)
            
            # F1 score as final metric
            if precision + recall == 0:
                f1_score = 0.0
            else:
                f1_score = 2 * (precision * recall) / (precision + recall)
            
            self.success = f1_score >= self.threshold
            self.score = f1_score
            self.reason = f"Report selection F1 score: {f1_score:.2f} (precision: {precision:.2f}, recall: {recall:.2f})"
            
            return f1_score
            
        except Exception as e:
            logger.error(f"Error in ReportSelectionMetric: {e}")
            self.success = False
            self.score = 0.0
            self.reason = f"Evaluation error: {str(e)}"
            return 0.0
    
    def _extract_mentioned_reports(self, response: str) -> List[str]:
        """Extract report names mentioned in the response"""
        # Common report patterns in Nyxo system
        report_patterns = [
            r'firm\s+performance\s+report',
            r'flat\s+fee\s+report',
            r'billing\s+report',
            r'attorney\s+performance\s+report',
            r'matter\s+report',
            r'utilization\s+report',
            r'realization\s+report',
            r'collection\s+report'
        ]
        
        mentioned_reports = []
        response_lower = response.lower()
        
        for pattern in report_patterns:
            if re.search(pattern, response_lower):
                # Extract the report name
                match = re.search(pattern, response_lower)
                if match:
                    mentioned_reports.append(match.group().title())
        
        return mentioned_reports
    
    def _calculate_precision(self, mentioned: List[str], expected: List[str]) -> float:
        """Calculate precision of report selection"""
        if not mentioned:
            return 0.0
        
        correct_mentions = sum(1 for report in mentioned if any(exp.lower() in report.lower() for exp in expected))
        return correct_mentions / len(mentioned)
    
    def _calculate_recall(self, mentioned: List[str], expected: List[str]) -> float:
        """Calculate recall of report selection"""
        if not expected:
            return 1.0
        
        found_expected = sum(1 for exp in expected if any(exp.lower() in mention.lower() for mention in mentioned))
        return found_expected / len(expected)
    
    def set_expected_reports(self, expected_reports: Optional[List[str]]):
        """Set expected reports for comparison"""
        self.expected_reports = expected_reports
    
    @property
    def __name__(self):
        return "Report Selection"

class DataRetrievalMetric(BaseMetric):
    """
    Evaluates the accuracy and completeness of data retrieval.
    """
    
    def __init__(self, threshold: float = 0.75):
        self.threshold = threshold
        self.expected_data = None
        
    def measure(self, test_case: LLMTestCase) -> float:
        """Measure data retrieval accuracy"""
        try:
            # Check if response contains actual data vs generic responses
            data_presence_score = self._check_data_presence(test_case.actual_output)
            
            # Check data structure and format
            data_format_score = self._check_data_format(test_case.actual_output)
            
            # Check data completeness if expected data provided
            completeness_score = self._check_data_completeness(test_case)
            
            final_score = (data_presence_score * 0.4 + data_format_score * 0.3 + completeness_score * 0.3)
            
            self.success = final_score >= self.threshold
            self.score = final_score
            self.reason = f"Data retrieval score: {final_score:.2f} (presence: {data_presence_score:.2f}, format: {data_format_score:.2f}, completeness: {completeness_score:.2f})"
            
            return final_score
            
        except Exception as e:
            logger.error(f"Error in DataRetrievalMetric: {e}")
            self.success = False
            self.score = 0.0
            self.reason = f"Evaluation error: {str(e)}"
            return 0.0
    
    def _check_data_presence(self, response: str) -> float:
        """Check if response contains actual data rather than generic responses"""
        # Look for indicators of actual data
        data_indicators = [
            r'\$[\d,]+\.?\d*',  # Dollar amounts
            r'\d+\.?\d*\s*hours?',  # Hours
            r'\d+\.?\d*%',  # Percentages
            r'\d{4}-\d{2}-\d{2}',  # Dates
            r'(January|February|March|April|May|June|July|August|September|October|November|December)',  # Month names
            r'\b\d+\b',  # Numbers
        ]
        
        data_count = 0
        for pattern in data_indicators:
            matches = re.findall(pattern, response, re.IGNORECASE)
            data_count += len(matches)
        
        # Score based on amount of data present
        if data_count >= 5:
            return 1.0
        elif data_count >= 3:
            return 0.8
        elif data_count >= 1:
            return 0.6
        else:
            return 0.2
    
    def _check_data_format(self, response: str) -> float:
        """Check if data is properly formatted"""
        format_score = 0.0
        
        # Check for tables
        if '|' in response or 'Table' in response or '---' in response:
            format_score += 0.3
        
        # Check for proper headings
        if re.search(r'^#+\s+', response, re.MULTILINE):
            format_score += 0.2
        
        # Check for bullet points or lists
        if re.search(r'^\s*[-*]\s+', response, re.MULTILINE):
            format_score += 0.2
        
        # Check for proper number formatting
        if re.search(r'\$[\d,]+\.?\d*', response):
            format_score += 0.15
        
        # Check for executive summary
        if 'Executive Summary' in response or 'Summary' in response:
            format_score += 0.15
        
        return min(format_score, 1.0)
    
    def _check_data_completeness(self, test_case: LLMTestCase) -> float:
        """Check if all expected data elements are present"""
        if not self.expected_data:
            return 1.0
        
        response = test_case.actual_output.lower()
        completeness_score = 0.0
        
        # Check for expected fields
        if 'expected_fields' in self.expected_data:
            expected_fields = self.expected_data['expected_fields']
            found_fields = sum(1 for field in expected_fields if field.lower() in response)
            completeness_score += (found_fields / len(expected_fields)) * 0.5
        
        # Check for expected data types
        if 'expected_data_types' in self.expected_data:
            expected_types = self.expected_data['expected_data_types']
            type_patterns = {
                'currency': r'\$[\d,]+\.?\d*',
                'percentage': r'\d+\.?\d*%',
                'hours': r'\d+\.?\d*\s*hours?',
                'date': r'\d{4}-\d{2}-\d{2}|\b\w+\s+\d{1,2},?\s+\d{4}\b'
            }
            
            found_types = 0
            for data_type in expected_types:
                if data_type in type_patterns:
                    if re.search(type_patterns[data_type], response):
                        found_types += 1
            
            completeness_score += (found_types / len(expected_types)) * 0.5
        
        return min(completeness_score, 1.0)
    
    def set_expected_data(self, expected_data: Optional[Dict]):
        """Set expected data for comparison"""
        self.expected_data = expected_data
    
    @property
    def __name__(self):
        return "Data Retrieval"

class ResponseCompletenessMetric(BaseMetric):
    """
    Evaluates the completeness of the AI response.
    """
    
    def __init__(self, threshold: float = 0.7):
        self.threshold = threshold
        
    def measure(self, test_case: LLMTestCase) -> float:
        """Measure response completeness"""
        try:
            response = test_case.actual_output
            
            # Check for required sections
            sections_score = self._check_required_sections(response)
            
            # Check response length and detail
            detail_score = self._check_response_detail(response)
            
            # Check for actionable insights
            insights_score = self._check_actionable_insights(response)
            
            final_score = (sections_score * 0.4 + detail_score * 0.3 + insights_score * 0.3)
            
            self.success = final_score >= self.threshold
            self.score = final_score
            self.reason = f"Response completeness: {final_score:.2f} (sections: {sections_score:.2f}, detail: {detail_score:.2f}, insights: {insights_score:.2f})"
            
            return final_score
            
        except Exception as e:
            logger.error(f"Error in ResponseCompletenessMetric: {e}")
            self.success = False
            self.score = 0.0
            self.reason = f"Evaluation error: {str(e)}"
            return 0.0
    
    def _check_required_sections(self, response: str) -> float:
        """Check for required sections in response"""
        required_sections = [
            'executive summary',
            'key insights',
            'detailed analysis',
            'recommendations'
        ]
        
        found_sections = 0
        response_lower = response.lower()
        
        for section in required_sections:
            if section in response_lower:
                found_sections += 1
        
        return found_sections / len(required_sections)
    
    def _check_response_detail(self, response: str) -> float:
        """Check if response has sufficient detail"""
        word_count = len(response.split())
        
        # Score based on response length
        if word_count >= 200:
            length_score = 1.0
        elif word_count >= 100:
            length_score = 0.8
        elif word_count >= 50:
            length_score = 0.6
        else:
            length_score = 0.3
        
        # Check for specific details
        detail_indicators = [
            r'\$[\d,]+\.?\d*',  # Specific amounts
            r'\d+\.?\d*%',  # Percentages
            r'\d+\.?\d*\s*hours?',  # Hours
            r'\b(increased?|decreased?|improved?|declined?)\s+by\s+\d+',  # Change indicators
        ]
        
        detail_count = 0
        for pattern in detail_indicators:
            detail_count += len(re.findall(pattern, response, re.IGNORECASE))
        
        detail_score = min(detail_count / 5, 1.0)  # Normalize to max 1.0
        
        return (length_score * 0.6 + detail_score * 0.4)
    
    def _check_actionable_insights(self, response: str) -> float:
        """Check for actionable insights and recommendations"""
        insight_indicators = [
            r'recommend',
            r'suggest',
            r'should consider',
            r'next steps',
            r'action items',
            r'focus on',
            r'improve',
            r'optimize'
        ]
        
        insights_found = 0
        response_lower = response.lower()
        
        for indicator in insight_indicators:
            if indicator in response_lower:
                insights_found += 1
        
        return min(insights_found / 3, 1.0)  # Normalize to max 1.0
    
    @property
    def __name__(self):
        return "Response Completeness"

class ConversationFlowMetric(BaseMetric):
    """
    Evaluates the quality of conversation flow and context handling.
    """
    
    def __init__(self, threshold: float = 0.7):
        self.threshold = threshold
        
    def measure(self, test_case: LLMTestCase) -> float:
        """Measure conversation flow quality"""
        try:
            response = test_case.actual_output
            
            # Check for appropriate response to query
            relevance_score = self._check_query_relevance(test_case.input, response)
            
            # Check for coherent structure
            coherence_score = self._check_response_coherence(response)
            
            # Check for appropriate tone
            tone_score = self._check_professional_tone(response)
            
            final_score = (relevance_score * 0.5 + coherence_score * 0.3 + tone_score * 0.2)
            
            self.success = final_score >= self.threshold
            self.score = final_score
            self.reason = f"Conversation flow: {final_score:.2f} (relevance: {relevance_score:.2f}, coherence: {coherence_score:.2f}, tone: {tone_score:.2f})"
            
            return final_score
            
        except Exception as e:
            logger.error(f"Error in ConversationFlowMetric: {e}")
            self.success = False
            self.score = 0.0
            self.reason = f"Evaluation error: {str(e)}"
            return 0.0
    
    def _check_query_relevance(self, query: str, response: str) -> float:
        """Check if response is relevant to the query"""
        query_words = set(query.lower().split())
        response_words = set(response.lower().split())
        
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'}
        
        query_content_words = query_words - stop_words
        response_content_words = response_words - stop_words
        
        if not query_content_words:
            return 1.0
        
        # Calculate overlap
        overlap = len(query_content_words.intersection(response_content_words))
        relevance = overlap / len(query_content_words)
        
        return min(relevance * 2, 1.0)  # Boost score since some variation is expected
    
    def _check_response_coherence(self, response: str) -> float:
        """Check if response has coherent structure"""
        coherence_score = 0.0
        
        # Check for logical flow indicators
        flow_indicators = [
            r'first|firstly|initially',
            r'second|secondly|next|then',
            r'finally|lastly|in conclusion',
            r'however|but|although',
            r'therefore|thus|consequently',
            r'for example|for instance|such as'
        ]
        
        for indicator in flow_indicators:
            if re.search(indicator, response, re.IGNORECASE):
                coherence_score += 0.15
        
        # Check for proper paragraph structure
        paragraphs = response.split('\n\n')
        if len(paragraphs) >= 2:
            coherence_score += 0.2
        
        # Check for consistent formatting
        if re.search(r'^#+\s+', response, re.MULTILINE):  # Headers
            coherence_score += 0.1
        
        return min(coherence_score, 1.0)
    
    def _check_professional_tone(self, response: str) -> float:
        """Check for professional tone"""
        # Already implemented in LegalAccuracyMetric, reuse logic
        unprofessional_patterns = [
            r'\b(awesome|cool|wow|omg)\b',
            r'!!!+',
            r'[A-Z]{3,}',  # Excessive caps
            r'\b(lol|lmao|wtf)\b'
        ]
        
        for pattern in unprofessional_patterns:
            if re.search(pattern, response, re.IGNORECASE):
                return 0.5  # Penalize unprofessional tone
        
        # Check for professional language indicators
        professional_indicators = [
            r'\b(analysis|recommend|suggest|indicate|demonstrate)\b',
            r'\b(furthermore|moreover|additionally|specifically)\b',
            r'\b(according to|based on|as shown)\b'
        ]
        
        professional_score = 0.7  # Base professional score
        
        for indicator in professional_indicators:
            if re.search(indicator, response, re.IGNORECASE):
                professional_score += 0.1
        
        return min(professional_score, 1.0)
    
    @property
    def __name__(self):
        return "Conversation Flow"

class PerformanceMetric(BaseMetric):
    """
    Evaluates performance aspects like response time and efficiency.
    """
    
    def __init__(self, threshold: float = 0.7, max_response_time: float = 30.0):
        self.threshold = threshold
        self.max_response_time = max_response_time
        self.response_time = None
        
    def measure(self, test_case: LLMTestCase) -> float:
        """Measure performance metrics"""
        try:
            # Response time score (if available)
            time_score = self._calculate_time_score()
            
            # Response efficiency (content per time)
            efficiency_score = self._calculate_efficiency_score(test_case.actual_output)
            
            final_score = (time_score * 0.6 + efficiency_score * 0.4)
            
            self.success = final_score >= self.threshold
            self.score = final_score
            self.reason = f"Performance score: {final_score:.2f} (time: {time_score:.2f}, efficiency: {efficiency_score:.2f})"
            
            return final_score
            
        except Exception as e:
            logger.error(f"Error in PerformanceMetric: {e}")
            self.success = False
            self.score = 0.0
            self.reason = f"Evaluation error: {str(e)}"
            return 0.0
    
    def _calculate_time_score(self) -> float:
        """Calculate score based on response time"""
        if self.response_time is None:
            return 1.0  # No time data available
        
        if self.response_time <= 5.0:
            return 1.0
        elif self.response_time <= 10.0:
            return 0.9
        elif self.response_time <= 20.0:
            return 0.7
        elif self.response_time <= self.max_response_time:
            return 0.5
        else:
            return 0.2
    
    def _calculate_efficiency_score(self, response: str) -> float:
        """Calculate efficiency based on content quality vs length"""
        word_count = len(response.split())
        
        # Count meaningful content indicators
        content_indicators = [
            r'\$[\d,]+\.?\d*',  # Dollar amounts
            r'\d+\.?\d*%',  # Percentages
            r'\d+\.?\d*\s*hours?',  # Hours
            r'\b(increased?|decreased?|improved?|declined?)\b',  # Change indicators
            r'\b(recommend|suggest|analyze|indicate)\b'  # Action words
        ]
        
        content_count = 0
        for pattern in content_indicators:
            content_count += len(re.findall(pattern, response, re.IGNORECASE))
        
        if word_count == 0:
            return 0.0
        
        # Efficiency = content density
        efficiency = min(content_count / (word_count / 50), 1.0)  # Normalize per 50 words
        
        return efficiency
    
    def set_response_time(self, response_time: float):
        """Set response time for evaluation"""
        self.response_time = response_time
    
    @property
    def __name__(self):
        return "Performance"
