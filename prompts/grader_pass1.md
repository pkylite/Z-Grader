# GRADING TASK: {task_id} — {task_title}

## Task Description
{task_description}

## Maximum Points: {max_points}

## Scoring Criteria
{criteria}

## Expected Solution Reference
```
{expected_solution}
```

### Key Checks
{key_checks}

### Grader Notes
{grader_notes}

## Calibration Exemplars (Pre-graded by Human Experts)
{exemplars}

---

## STUDENT SUBMISSION
{submission}

---

## INSTRUCTIONS

Grade this submission step-by-step:

1. **For each criterion**, examine the student's submission for evidence.
2. **Apply the scoring rubric**: Determine whether the submission meets the "full," "partial," or "none" standard.
3. **Check anti-patterns**: If any anti-patterns are present, apply the specified penalty.
4. **Score in 0.5 increments**: All awarded_points must be multiples of 0.5.
5. **Assess your confidence**: How certain are you about this score?
   - 0.9-1.0: Very confident (clear evidence, unambiguous)
   - 0.7-0.89: Confident (evidence present but some interpretation needed)
   - 0.5-0.69: Moderate (could reasonably be argued either way)
   - Below 0.5: Low confidence (insufficient information, ambiguous submission)
6. **Provide reasoning**: Cite specific lines, commands, or code from the submission.

## OUTPUT (JSON only, no other text)

```json
{{
  "task_id": "{task_id}",
  "criteria": [
    {{
      "criterion_id": "string",
      "awarded_points": number,
      "reasoning": "string — cite specific evidence from the submission",
      "confidence": number,
      "anti_patterns_detected": ["string"]
    }}
  ],
  "task_level_feedback": "string — 2-3 sentence summary for the student",
  "overall_task_confidence": number
}}
```
