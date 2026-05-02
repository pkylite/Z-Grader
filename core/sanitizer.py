"""
Z.Grader Input Sanitizer — Two-tier sanitization with context-aware injection detection.
"""
import re
import unicodedata
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import yaml 

logger = logging.getLogger("zgrader.sanitizer") 

@dataclass
class SanitizationResult:
    original_text: str
    sanitized_text: str
    tier1_applied: list = field(default_factory=list)
    tier2_flags: list = field(default_factory=list)
    injection_suspected: bool = False
    provenance_log: list = field(default_factory=list) 

class InputSanitizer:
    def init(self, config_path: str = "config/settings.yaml"):
        with open(config_path) as f:
            config = yaml.safe_load(f)
        sec = config["zgrader"]["security"]
        self.max_input_length = sec["max_input_length"]
        self.injection_patterns = sec["sanitize_patterns"]
        self.injection_confidence_threshold = sec["injection_confidence_threshold"]
        self._injection_re = [
            re.compile(rf"(?i)\b{re.escape(p)}\b") for p in self.injection_patterns
        ]
        self._legitimate_context_re = re.compile(
            r"[\\s\\S]*?|example[:\s]|demonstration|attack\s+vector|vulnerability|exploit\s+(code|payload|technique)",
            re.IGNORECASE,
        ) 
def sanitize(self, text: str, file_context: str = "") -> SanitizationResult:
    result = SanitizationResult(original_text=text, sanitized_text=text)
    result.sanitized_text = self._tier1_structural(result.sanitized_text, result)
    self._tier2_injection_detection(result.sanitized_text, file_context, result)
    return result

def _tier1_structural(self, text: str, result: SanitizationResult) -> str:
    if len(text) > self.max_input_length:
        original_len = len(text)
        text = text[:self.max_input_length]
        result.tier1_applied.append(f"Truncated from {original_len} to {self.max_input_length}")
        result.provenance_log.append({"action": "truncate", "original_length": original_len})

    cleaned = []
    removed = 0
    for ch in text:
        if ch in (\'\\n\', \'\\r\', \'\\t\') or (ord(ch) >= 32 and ord(ch) != 127):
            cleaned.append(ch)
        else:
            removed += 1
    if removed:
        text = \'\'.join(cleaned)
        result.tier1_applied.append(f"Removed {removed} control characters")
        result.provenance_log.append({"action": "control_char_removal", "count": removed})

    text = unicodedata.normalize(\'NFC\', text)
    ansi_re = re.compile(r\'\\x1B(?:[@-Z\\\\-_]|\\[[0-?]*[ -/]*[@-~])\')
    ansi_matches = ansi_re.findall(text)
    if ansi_matches:
        text = ansi_re.sub(\'\', text)
        result.tier1_applied.append(f"Removed {len(ansi_matches)} ANSI escape sequences")
    return text

def _tier2_injection_detection(self, text: str, file_context: str, result: SanitizationResult) -> None:
    is_security_context = bool(self._legitimate_context_re.search(text))
    detected = []
    for pattern_re in self._injection_re:
        matches = pattern_re.findall(text)
        for match in matches:
            idx = text.lower().find(match.lower())
            ctx_start = max(0, idx - 50)
            ctx_end = min(len(text), idx + len(match) + 50)
            surrounding = text[ctx_start:ctx_end]
            confidence = 0.4 if is_security_context else 0.9
            if idx < 200 or text[max(0, idx-2):idx].strip() == \'\':
                confidence = min(1.0, confidence + 0.2)
            detected.append({"pattern": match, "position": idx, "surrounding_context": surrounding,
                             "confidence": confidence, "in_security_context": is_security_context})
    if detected:
        result.tier2_flags = detected
        high_conf = [p for p in detected if p["confidence"] >= self.injection_confidence_threshold]
        if high_conf:
            result.injection_suspected = True
            for flag in high_conf:
                result.provenance_log.append({"action": "injection_flag", "pattern": flag["pattern"],
                                               "confidence": flag["confidence"], "escalated_to_hitl": True})

def sanitize_file(self, filepath: Path) -> SanitizationResult:
    try:
        text = filepath.read_text(encoding=\'utf-8\', errors=\'replace\')
    except Exception as e:
        return SanitizationResult(original_text="", sanitized_text="", tier1_applied=[f"READ_ERROR: {e}"])
    return self.sanitize(text, file_context=str(filepath))