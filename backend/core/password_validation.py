"""
Password validation utilities for Nyxo Backend

Provides comprehensive password validation for both regular passwords and temporary passwords.
"""

import re
import secrets
from typing import Dict, List, Tuple


class PasswordValidator:
    """Password validation utility with configurable requirements"""
    
    def __init__(self):
        # Regular password requirements
        self.min_length = 12
        self.require_uppercase = True
        self.require_lowercase = True
        self.require_digits = True
        self.require_special_chars = True
        self.max_length = 128
        self.common_passwords_file = None  # Can be set to a file path for common password checking
        
        # Temporary password requirements (slightly less strict but still secure)
        self.temp_min_length = 10
        self.temp_require_uppercase = True
        self.temp_require_lowercase = True
        self.temp_require_digits = True
        self.temp_require_special_chars = False  # Not required for temp passwords
        self.temp_max_length = 128
        
        # Common weak passwords to avoid
        self.common_passwords = {
            'password', '123456', '123456789', 'qwerty', 'abc123', 'password123',
            'admin', 'letmein', 'welcome', 'monkey', 'dragon', 'master', 'user',
            'login', 'passw0rd', 'admin123', 'root', 'toor', 'test', 'guest'
        }
    
    def validate_password(self, password: str, is_temporary: bool = False) -> Tuple[bool, List[str]]:
        """
        Validate a password against security requirements
        
        Args:
            password: The password to validate
            is_temporary: Whether this is a temporary password (less strict requirements)
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        if is_temporary:
            min_length = self.temp_min_length
            require_uppercase = self.temp_require_uppercase
            require_lowercase = self.temp_require_lowercase
            require_digits = self.temp_require_digits
            require_special_chars = self.temp_require_special_chars
            max_length = self.temp_max_length
        else:
            min_length = self.min_length
            require_uppercase = self.require_uppercase
            require_lowercase = self.require_lowercase
            require_digits = self.require_digits
            require_special_chars = self.require_special_chars
            max_length = self.max_length
        
        # Check length
        if len(password) < min_length:
            errors.append(f"Password must be at least {min_length} characters long")
        
        if len(password) > max_length:
            errors.append(f"Password must be no more than {max_length} characters long")
        
        # Check character requirements
        if require_uppercase and not re.search(r'[A-Z]', password):
            errors.append("Password must contain at least one uppercase letter")
        
        if require_lowercase and not re.search(r'[a-z]', password):
            errors.append("Password must contain at least one lowercase letter")
        
        if require_digits and not re.search(r'\d', password):
            errors.append("Password must contain at least one digit")
        
        if require_special_chars and not re.search(r'[!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>\/?]', password):
            errors.append("Password must contain at least one special character (!@#$%^&*()_+-=[]{}|;:,.<>?)")
        
        # Check for common weak passwords
        if password.lower() in self.common_passwords:
            errors.append("Password is too common and easily guessable")
        
        # Check for sequential characters (only if they're a significant portion of the password)
        if self._has_sequential_chars(password):
            errors.append("Password contains too many sequential characters (e.g., 123, abc)")
        
        # Check for repeated characters
        if self._has_repeated_chars(password):
            errors.append("Password contains too many repeated characters")
        
        # Check for keyboard patterns
        if self._has_keyboard_patterns(password):
            errors.append("Password contains common keyboard patterns")
        
        return len(errors) == 0, errors
    
    def _has_sequential_chars(self, password: str) -> bool:
        """Check for sequential characters like 123, abc, etc."""
        if len(password) < 4:
            return False
        
        # Count sequential characters
        sequential_count = 0
        
        for i in range(len(password) - 2):
            # Check numeric sequences
            if password[i:i+3].isdigit():
                if int(password[i+1]) == int(password[i]) + 1 and int(password[i+2]) == int(password[i]) + 2:
                    sequential_count += 3
                elif int(password[i+1]) == int(password[i]) - 1 and int(password[i+2]) == int(password[i]) - 2:
                    sequential_count += 3
            
            # Check alphabetic sequences
            elif password[i:i+3].isalpha():
                if ord(password[i+1].lower()) == ord(password[i].lower()) + 1 and ord(password[i+2].lower()) == ord(password[i].lower()) + 2:
                    sequential_count += 3
                elif ord(password[i+1].lower()) == ord(password[i].lower()) - 1 and ord(password[i+2].lower()) == ord(password[i].lower()) - 2:
                    sequential_count += 3
        
        # Only flag if sequential characters make up more than 30% of the password
        return sequential_count > len(password) * 0.3
    
    def _has_repeated_chars(self, password: str) -> bool:
        """Check for too many repeated characters"""
        if len(password) < 4:
            return False
        
        for i in range(len(password) - 3):
            if password[i] == password[i+1] == password[i+2] == password[i+3]:
                return True
        
        return False
    
    def _has_keyboard_patterns(self, password: str) -> bool:
        """Check for common keyboard patterns"""
        keyboard_patterns = [
            'qwerty', 'asdfgh', 'zxcvbn', '123456', '654321',
            'qazwsx', 'edcrfv', 'tgbyhn', 'ujmikl', 'poiuyt',
            'lkjhgf', 'mnbvcx', 'zxcvbn', 'qwertyuiop', 'asdfghjkl',
            'zxcvbnm', '1234567890'
        ]
        
        password_lower = password.lower()
        for pattern in keyboard_patterns:
            if pattern in password_lower:
                return True
        
        return False
    
    def generate_strong_temp_password(self) -> str:
        """
        Generate a strong temporary password that meets temporary password requirements
        
        Returns:
            A secure temporary password
        """
        # Define character sets
        uppercase = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        lowercase = 'abcdefghijklmnopqrstuvwxyz'
        digits = '0123456789'
        
        # Ensure at least one character from each required set
        password = [
            secrets.choice(uppercase),
            secrets.choice(lowercase),
            secrets.choice(digits)
        ]
        
        # Fill the rest with random characters
        all_chars = uppercase + lowercase + digits
        remaining_length = self.temp_min_length - len(password)
        
        for _ in range(remaining_length):
            password.append(secrets.choice(all_chars))
        
        # Shuffle the password
        password_list = list(''.join(password))
        secrets.SystemRandom().shuffle(password_list)
        
        return ''.join(password_list)
    
    def get_password_requirements(self, is_temporary: bool = False) -> Dict[str, any]:
        """
        Get password requirements for display to users
        
        Args:
            is_temporary: Whether to return temporary password requirements
            
        Returns:
            Dictionary with password requirements
        """
        if is_temporary:
            return {
                'min_length': self.temp_min_length,
                'max_length': self.temp_max_length,
                'require_uppercase': self.temp_require_uppercase,
                'require_lowercase': self.temp_require_lowercase,
                'require_digits': self.temp_require_digits,
                'require_special_chars': self.temp_require_special_chars,
                'description': 'Temporary password requirements'
            }
        else:
            return {
                'min_length': self.min_length,
                'max_length': self.max_length,
                'require_uppercase': self.require_uppercase,
                'require_lowercase': self.require_lowercase,
                'require_digits': self.require_digits,
                'require_special_chars': self.require_special_chars,
                'description': 'Regular password requirements'
            }


# Global instance for use throughout the application
password_validator = PasswordValidator() 