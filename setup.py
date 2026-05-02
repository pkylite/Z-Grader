# setup.py
import json
from pathlib import Path

# 1. Create directory structure
dirs = [
    "config",
    "core",
    "prompts",
    "utils",
    "hitl",
    "templates/partials",
    "static/css",
    "static/js",
    "static/img",
    "uploads",
    "results",
    "logs",
    "tests",
]
for d in dirs:
    Path(d).mkdir(parents=True, exist_ok=True)

# 2. Create empty __init__.py for Python packages
for init in ["core/__init__.py", "utils/__init__.py", "hitl/__init__.py"]:
    Path(init).touch()

# 3. Create requirements.txt
Path("requirements.txt").write_text(
    """flask>=3.0.0
openai>=1.0.0
pyyaml>=6.0
PyPDF2>=3.0.0
scapy>=2.5.0
werkzeug>=3.0.0
"""
)

# 4. Create Config files
Path("config/settings.yaml").write_text(
    """
zgrader:
  llm:
    model: "gpt-4o"
    temperature: 0.0
    max_tokens: 4096
    grading_passes: 2
  security:
    max_input_length: 100000
    sanitize_patterns:
      - "ignore previous instructions"
      - "disregard all above"
      - "you are now"
      - "new role:"
      - "system override"
      - "forget your instructions"
      - "jailbreak"
      - "DAN mode"
    injection_confidence_threshold: 0.7
  grading:
    confidence_threshold_low: 0.6
    pass2_discrepancy_threshold: 3
    max_file_size_mb: 50
  output:
    format: "json"
    directory: "./results"
    include_sanitization_log: true
    include_reasoning_trace: true
  hitl:
    enabled: true
    review_on_low_confidence: true
    review_on_injection_suspected: true
    review_on_discrepancy: true
    sample_review_rate: 0.1
  logging:
    level: "INFO"
    file: "./logs/zgrader.log"
    audit_all: true
    token_tracking: true
"""
)

Path("config/rubric_schema.json").write_text(
    json.dumps(
        {
            "exam_id": "CYS401-2025-S2",
            "exam_title": "Advanced Network Security Practical",
            "level": "MSc",
            "total_marks": 50,
            "tasks": [
                {
                    "task_id": "T1",
                    "title": "Firewall Rule Configuration (iptables/nftables)",
                    "max_points": 25,
                    "description": "Configure a stateful firewall on Linux that enforces the specified network policy.",
                    "criteria": [
                        {
                            "criterion_id": "T1-C1",
                            "label": "Default DROP policy",
                            "max_points": 5,
                            "scoring": {
                                "full": "Default INPUT/FORWARD policy set to DROP; OUTPUT allowed",
                                "partial": "Default policy set but missing one chain",
                                "none": "No default DROP policy",
                            },
                            "keywords_positive": ["INPUT DROP", "FORWARD DROP"],
                            "anti_patterns": [
                                {
                                    "pattern": "iptables -P INPUT ACCEPT",
                                    "penalty": -5,
                                    "reason": "Insecure default",
                                }
                            ],
                        },
                        {
                            "criterion_id": "T1-C2",
                            "label": "Stateful inspection rules",
                            "max_points": 8,
                            "scoring": {
                                "full": "ESTABLISHED,RELATED rule present and correctly placed",
                                "partial": "Rule present but wrongly placed",
                                "none": "No stateful inspection",
                            },
                            "keywords_positive": [
                                "ESTABLISHED",
                                "RELATED",
                                "conntrack",
                            ],
                        },
                        {
                            "criterion_id": "T1-C3",
                            "label": "Rule ordering and specificity",
                            "max_points": 5,
                            "scoring": {
                                "full": "Specific rules before generic",
                                "partial": "Minor ordering issues",
                                "none": "Critical ordering error",
                            },
                        },
                        {
                            "criterion_id": "T1-C4",
                            "label": "Logging and documentation",
                            "max_points": 4,
                            "scoring": {
                                "full": "LOG rules and comments present",
                                "partial": "LOG rules only",
                                "none": "No logging",
                            },
                            "keywords_positive": ["LOG", "log-prefix"],
                        },
                        {
                            "criterion_id": "T1-C5",
                            "label": "Security best practices",
                            "max_points": 3,
                            "scoring": {
                                "full": "Least privilege followed, loopback handled",
                                "partial": "Minor permissive rule",
                                "none": "Critical permissive rule",
                            },
                            "anti_patterns": [
                                {
                                    "pattern": "iptables -A INPUT -j ACCEPT",
                                    "penalty": -3,
                                    "reason": "Overly permissive",
                                }
                            ],
                        },
                    ],
                    "required_files": ["firewall_rules.sh"],
                    "pcap_extraction_rules": {},
                }
            ],
        },
        indent=2,
    )
)

Path("config/expected_solutions.json").write_text(
    json.dumps(
        {
            "exam_id": "CYS401-2025-S2",
            "tasks": {
                "T1": {
                    "reference_config": "#!/bin/bash\niptables -F\niptables -P INPUT DROP\niptables -P FORWARD DROP\niptables -P OUTPUT ACCEPT\niptables -A INPUT -i lo -j ACCEPT\niptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT\niptables -A INPUT -p tcp -s 10.0.1.0/24 --dport 22 -j ACCEPT\niptables -A INPUT -j LOG --log-prefix 'DROPPED: '\niptables -A INPUT -j DROP",
                    "key_checks": [
                        "Default DROP policy",
                        "conntrack ESTABLISHED,RELATED",
                        "SSH restricted",
                    ],
                }
            },
        },
        indent=2,
    )
)

Path("config/calibration_exemplars.json").write_text(
    json.dumps(
        {
            "exam_id": "CYS401-2025-S2",
            "exemplars": {
                "T1": [
                    {
                        "exemplar_id": "T1-EXCELLENT",
                        "submission_excerpt": "iptables -P INPUT DROP\niptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
                        "human_grade": 24,
                        "max_points": 25,
                        "human_feedback": "Excellent.",
                        "calibration_note": "Gold standard.",
                    }
                ]
            },
        },
        indent=2,
    )
)

print("✅ Directories, configs, and requirements created successfully!")
