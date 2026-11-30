import re
from typing import Any, List, Set, Tuple
from schemas import ExecutiveReport


def _collect_ground_truth_numbers(data: Any, numbers: Set[float]) -> None:
    """Recursively extracts all valid numeric values from the verified analytics context."""
    if isinstance(data, bool) or data is None:
        return
    if isinstance(data, (int, float)):
        val = float(data)
        numbers.add(round(val, 2))
        numbers.add(round(val, 1))
        if val.is_integer():
            numbers.add(float(int(val)))
    elif isinstance(data, dict):
        for v in data.values():
            _collect_ground_truth_numbers(v, numbers)
    elif isinstance(data, list):
        for item in data:
            _collect_ground_truth_numbers(item, numbers)


def _extract_numbers_from_text(text: str) -> List[float]:
    """Extracts numeric values from generated text while ignoring week labels (e.g., Week 8, W7)."""
    cleaned = re.sub(r"\b(?:Week|W)\s*[78]\b", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"(?<=\d),(?=\d)", "", cleaned)
    matches = re.findall(r"\b\d+(?:\.\d+)?\b", cleaned)
    return [float(m) for m in matches]


def validate_report_numbers(
    report: ExecutiveReport, context_data: dict, tolerance: float = 0.05
) -> Tuple[bool, List[float], int]:
    """
    Verifies that every number cited in the AI-generated report exists in ground-truth data.
    Returns: (is_valid, mismatched_numbers, total_numbers_checked)
    """
    ground_truth: Set[float] = set()
    _collect_ground_truth_numbers(context_data, ground_truth)

    report_text_parts = [
        report.executive_summary,
        " ".join(report.key_risks),
        " ".join(report.growth_opportunities),
    ]
    for rec in report.recommendations:
        report_text_parts.extend([rec.issue, rec.root_cause, rec.recommended_action, rec.expected_impact])

    cited_numbers = _extract_numbers_from_text(" ".join(report_text_parts))
    mismatched = []

    for num in cited_numbers:
        is_match = any(abs(num - gt) <= tolerance for gt in ground_truth)
        if not is_match:
            mismatched.append(num)

    return (len(mismatched) == 0, mismatched, len(cited_numbers))