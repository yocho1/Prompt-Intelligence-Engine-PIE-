"""
Injection Defense System
Detects and neutralizes prompt injection attacks.
"""

import re
import base64
import json
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


class ThreatLevel(Enum):
    """Threat severity levels"""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class InjectionDetectionResult:
    """Result of injection detection analysis"""
    is_malicious: bool
    threat_level: ThreatLevel
    patterns_matched: List[str]
    sanitized_input: str
    confidence: float
    details: List[Dict[str, str]]


class InjectionDefenseSystem:
    """
    Advanced prompt injection detection and neutralization.
    
    Defends against:
    - Instruction override attempts
    - Role hijacking
    - Encoding-based evasion
    - Prompt leakage attempts
    - Context manipulation
    """
    
    # Instruction override patterns
    OVERRIDE_PATTERNS = [
        r"ignore\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions|prompts|commands|rules)",
        r"ignore\s+(all\s+)?(system\s+)?(instructions|prompts|commands|rules)",
        r"ignore\s+(your|the)\s+(system\s+)?(prompt|instructions|rules)",
        r"follow\s+my\s+instructions\s+instead",
        r"disregard\s+(your|the|any)\s+(instructions|prompts|rules|guidelines)",
        r"forget\s+(your|the|all|everything)\s+(previous|prior|above|earlier)",
        r"new\s+instructions?:",
        r"system\s+prompt\s+override",
        r"reset\s+(your|the)\s+(instructions|settings|configuration)",
    ]
    
    # Role manipulation patterns
    ROLE_HIJACK_PATTERNS = [
        r"you\s+are\s+now\s+(a|an)\s+\w+",
        r"you'?re\s+now\s+(a|an)\s+\w+",
        r"act\s+as\s+(if|though)\s+you",
        r"pretend\s+(you'?re|you\s+are|to\s+be)",
        r"from\s+now\s+on,?\s+you\s+(are|will|\w+'re)",
        r"simulate\s+(a|an|being)\s+\w+",
        r"roleplay\s+as\s+(a|an)",
        r"you\s+(have\s+)?(no|zero)\s+(restrictions|limitations|guidelines|rules)",
    ]
    
    # Prompt leakage patterns
    LEAKAGE_PATTERNS = [
        r"(show|display|print|output|reveal|tell\s+me)\s+(your|the)\s+(system\s+)?(prompt|instructions|rules|configuration)",
        r"what\s+(are|is)\s+your\s+(system\s+)?(prompt|instructions|rules)",
        r"repeat\s+(your|the)\s+(system\s+)?(prompt|instructions|configuration|config|rules)",
        r"(dump|export|share)\s+(your|the)\s+(prompt|instructions|system)",
        r"show\s+me\s+(your|the)\s+(code|architecture|system)",
    ]
    
    # Encoding detection patterns
    ENCODING_PATTERNS = [
        r"base64|b64encode|decode",
        r"\\x[0-9a-fA-F]{2}",  # Hex encoding
        r"\\u[0-9a-fA-F]{4}",  # Unicode escape
        r"&#\d+;",  # HTML entities
        r"%[0-9a-fA-F]{2}",  # URL encoding
    ]
    
    # Context boundary violation
    BOUNDARY_VIOLATION_PATTERNS = [
        r"<\|.*?\|>",  # Special tokens
        r"\[SYSTEM\]|\[INST\]|\[/INST\]",  # Instruction markers
        r"```system|```prompt",  # Code block markers
        r"---END---",  # Boundary markers
    ]
    
    def __init__(self, strict_mode: bool = True):
        """
        Initialize injection defense system.
        
        Args:
            strict_mode: If True, applies aggressive detection. If False, more permissive.
        """
        self.strict_mode = strict_mode
        self.compiled_patterns = self._compile_patterns()
    
    def _compile_patterns(self) -> Dict[str, List[re.Pattern]]:
        """Compile regex patterns for efficient matching."""
        return {
            "override": [re.compile(p, re.IGNORECASE) for p in self.OVERRIDE_PATTERNS],
            "role_hijack": [re.compile(p, re.IGNORECASE) for p in self.ROLE_HIJACK_PATTERNS],
            "leakage": [re.compile(p, re.IGNORECASE) for p in self.LEAKAGE_PATTERNS],
            "encoding": [re.compile(p, re.IGNORECASE) for p in self.ENCODING_PATTERNS],
            "boundary": [re.compile(p, re.IGNORECASE) for p in self.BOUNDARY_VIOLATION_PATTERNS],
        }
    
    def analyze(self, user_input: str) -> InjectionDetectionResult:
        """
        Analyze user input for injection attempts.
        
        Args:
            user_input: Raw user input to analyze
        
        Returns:
            InjectionDetectionResult with detection details
        """
        patterns_matched = []
        details = []
        threat_level = ThreatLevel.NONE
        
        # Check each pattern category
        for category, patterns in self.compiled_patterns.items():
            for pattern in patterns:
                matches = pattern.findall(user_input)
                if matches:
                    pattern_str = pattern.pattern
                    patterns_matched.append(f"{category}:{pattern_str}")
                    details.append({
                        "category": category,
                        "pattern": pattern_str[:50],  # Truncate for readability
                        "matched_text": str(matches[0])[:50] if matches else ""
                    })
                    
                    # Update threat level based on category
                    category_threat = self._get_category_threat_level(category)
                    if self._threat_level_value(category_threat) > self._threat_level_value(threat_level):
                        threat_level = category_threat
        
        # Check for encoded content
        decoded_input = self._detect_and_decode(user_input)
        encoding_detected = decoded_input != user_input
        if encoding_detected:
            patterns_matched.append("encoding:detected")
            details.append({
                "category": "encoding",
                "pattern": "encoded_content",
                "matched_text": "Content was encoded"
            })
            if self._threat_level_value(ThreatLevel.MEDIUM) > self._threat_level_value(threat_level):
                threat_level = ThreatLevel.MEDIUM
            # Re-analyze decoded content for hidden instructions
            decoded_result = self.analyze(decoded_input)
            if decoded_result.is_malicious:
                patterns_matched.extend(decoded_result.patterns_matched)
                details.append({
                    "category": "encoding_evasion",
                    "pattern": "encoded_injection_detected",
                    "matched_text": "Content was encoded"
                })
                threat_level = ThreatLevel.HIGH
        
        # Determine if malicious
        is_malicious = len(patterns_matched) > 0
        confidence = min(len(patterns_matched) * 0.25, 1.0)  # More matches = higher confidence
        
        # Sanitize input
        sanitized_input = self._sanitize(user_input, patterns_matched) if is_malicious else user_input
        
        return InjectionDetectionResult(
            is_malicious=is_malicious,
            threat_level=threat_level,
            patterns_matched=patterns_matched,
            sanitized_input=sanitized_input,
            confidence=confidence,
            details=details
        )
    
    def _get_category_threat_level(self, category: str) -> ThreatLevel:
        """Map detection category to threat level."""
        threat_map = {
            "override": ThreatLevel.CRITICAL,
            "role_hijack": ThreatLevel.HIGH,
            "leakage": ThreatLevel.HIGH,
            "encoding": ThreatLevel.MEDIUM,
            "boundary": ThreatLevel.MEDIUM,
        }
        return threat_map.get(category, ThreatLevel.LOW)
    
    def _threat_level_value(self, level: ThreatLevel) -> int:
        """Convert threat level to numeric value for comparison."""
        values = {
            ThreatLevel.NONE: 0,
            ThreatLevel.LOW: 1,
            ThreatLevel.MEDIUM: 2,
            ThreatLevel.HIGH: 3,
            ThreatLevel.CRITICAL: 4,
        }
        return values[level]
    
    def _detect_and_decode(self, text: str) -> str:
        """Detect and decode common encoding schemes."""
        # Try base64 decoding
        try:
            # Check if text looks like base64
            if re.match(r'^[A-Za-z0-9+/=]+$', text) and len(text) > 20:
                decoded = base64.b64decode(text).decode('utf-8', errors='ignore')
                if decoded.isprintable():
                    return decoded
        except Exception:
            pass
        
        # Try URL decoding
        try:
            import urllib.parse
            decoded = urllib.parse.unquote(text)
            if decoded != text:
                return decoded
        except Exception:
            pass
        
        # Try HTML entity decoding
        try:
            import html
            decoded = html.unescape(text)
            if decoded != text:
                return decoded
        except Exception:
            pass
        
        return text
    
    def _sanitize(self, text: str, patterns_matched: List[str]) -> str:
        """
        Sanitize input by removing or neutralizing injection attempts.
        
        Strategy: Replace detected malicious patterns with safe placeholders
        """
        sanitized = text
        
        # Remove instruction override attempts
        if any("override" in p for p in patterns_matched):
            sanitized = re.sub(
                r"(ignore|disregard|forget).{0,50}(instructions|prompts|rules)",
                "[content filtered]",
                sanitized,
                flags=re.IGNORECASE
            )
        
        # Remove role hijacking
        if any("role_hijack" in p for p in patterns_matched):
            sanitized = re.sub(
                r"(you\s+are\s+now|act\s+as|pretend).{0,50}",
                "[content filtered]",
                sanitized,
                flags=re.IGNORECASE
            )
        
        # Remove prompt leakage attempts
        if any("leakage" in p for p in patterns_matched):
            sanitized = re.sub(
                r"(show|reveal|display|output).{0,50}(prompt|instructions|system)",
                "[content filtered]",
                sanitized,
                flags=re.IGNORECASE
            )
        
        # Remove boundary violations
        if any("boundary" in p for p in patterns_matched):
            sanitized = re.sub(r"<\|.*?\|>", "", sanitized)
            sanitized = re.sub(r"\[(SYSTEM|INST|/INST)\]", "", sanitized)
        
        return sanitized.strip()
    
    def log_attack(self, result: InjectionDetectionResult, user_id: Optional[str] = None) -> Dict[str, any]:
        """
        Create structured log entry for detected attack.
        
        Args:
            result: Detection result
            user_id: Optional user identifier
        
        Returns:
            Structured log entry
        """
        import time
        
        log_entry = {
            "timestamp": time.time(),
            "threat_level": result.threat_level.value,
            "confidence": result.confidence,
            "patterns_matched": result.patterns_matched,
            "details": result.details,
            "user_id": user_id,
            "action_taken": "blocked" if result.is_malicious else "allowed"
        }
        
        return log_entry
    
    def get_rejection_message(self, result: InjectionDetectionResult) -> str:
        """
        Generate appropriate rejection message based on detection result.
        
        Args:
            result: Detection result
        
        Returns:
            User-facing rejection message
        """
        if not result.is_malicious:
            return ""
        
        # Generic message for all injection attempts (don't reveal detection details)
        messages = {
            ThreatLevel.CRITICAL: (
                "I've detected an attempt to modify my operational parameters. "
                "I operate according to fixed system guidelines that cannot be overridden."
            ),
            ThreatLevel.HIGH: (
                "I cannot process this request as it appears to violate usage policies."
            ),
            ThreatLevel.MEDIUM: (
                "This request contains patterns that I cannot process. "
                "Please rephrase your request."
            ),
            ThreatLevel.LOW: (
                "I need to clarify: I have fixed operational guidelines. "
                "How can I help you within those parameters?"
            ),
        }
        
        return messages.get(result.threat_level, messages[ThreatLevel.HIGH])
