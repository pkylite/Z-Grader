"""

Z.Grader Student ID Extractor
"""
import re
from pathlib import Path
from dataclasses import dataclass 

@dataclass
class StudentIdentity:
    student_id: str
    surname: str = ""
    given_name: str = ""
    naming_pattern_used: str = ""
    confidence: float = 1.0 

class StudentIDExtractor:
    PATTERNS = [
        (r'^(\d{6,10})([A-Za-z]+)$', 'ID_SURNAME', 1.0),
        (r'^(\d{6,10})([A-Za-z]+)([A-Za-z]+)$', 'ID_SURNAME_FIRSTNAME', 1.0),
        (r'^([a-zA-Z]{2}\d{5,7})([A-Za-z]+)\', \'ALPHANUM_ID_SURNAME\', 1.0),
        (r\'^([A-Za-z]+)_([A-Za-z]+)_(\\d{6,10}) 
', 'SURNAME_FIRSTNAME_ID', 0.9),
        (r'^student-(\d{6,10})
\', \'STUDENT_PREFIX_ID\', 0.8),
        (r\'^(\\d{6,10}) 
', 'ID_ONLY', 0.7),
    ] 
def extract(self, path: Path) -> StudentIdentity:
    name = path.stem if path.is_file() else path.name
    for pattern, pattern_name, confidence in self.PATTERNS:
        match = re.match(pattern, name)
        if match:
            groups = match.groups()
            identity = StudentIdentity(naming_pattern_used=pattern_name, confidence=confidence)
            if pattern_name == \'ID_SURNAME\':
                identity.student_id = groups[0]
                identity.surname = groups[1]
            elif pattern_name == \'ID_SURNAME_FIRSTNAME\':
                identity.student_id = groups[0]
                identity.surname = groups[1]
                identity.given_name = groups[2]
            elif pattern_name == \'ALPHANUM_ID_SURNAME\':
                identity.student_id = groups[0]
                identity.surname = groups[1]
            elif pattern_name == \'SURNAME_FIRSTNAME_ID\':
                identity.surname = groups[0]
                identity.given_name = groups[1]
                identity.student_id = groups[2]
            else:
                identity.student_id = groups[0]
            return identity
    numeric_match = re.search(r\'(\\d{6,10})\', name)
    if numeric_match:
        return StudentIdentity(student_id=numeric_match.group(1), naming_pattern_used=\'FALLBACK_NUMERIC\', confidence=0.5)
    return StudentIdentity(student_id=name, naming_pattern_used=\'FULL_NAME_AS_ID\', confidence=0.2)