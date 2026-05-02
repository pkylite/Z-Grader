def _round_to_half(self, value: float) -> float:
    """Round a score to the nearest 0.5 increment."""
    return round(value * 2) / 2

    # In _build_task_score, replace the line:
    #   cs.final_points = max(0, min(cs.max_points, cs.awarded_points + cs.pass2_adjustment))
    # With:
    raw_points = cs.awarded_points + cs.pass2_adjustment
    cs.final_points = self._round_to_half(max(0, min(cs.max_points, raw_points)))

    # And for total:
    ts.awarded_points = self._round_to_half(min(total_awarded, task["max_points"]))
