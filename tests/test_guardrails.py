import sys
import unittest
from pathlib import Path
from pydantic import ValidationError

# Add src/ to Python path so tests can import project modules cleanly
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from schemas import ExecutiveReport, RecommendationItem
from validator import validate_report_numbers


class TestReportingGuardrails(unittest.TestCase):
    def setUp(self):
        """Sample verified analytics payload matching NileCart schema."""
        self.sample_context = {
            "reporting_period": "Week 8 vs Week 7",
            "overall_kpis": {
                "net_revenue_w8": 1270830.0,
                "net_revenue_wow_pct": 27.96,
                "total_orders_w8": 454,
                "return_rate_w8_pct": 7.93,
                "return_rate_w7_pct": 4.63,
            },
            "notable_drivers": [
                {"region": "Cairo", "category": "Electronics", "return_rate_pct": 31.43, "returns": 11}
            ],
        }

    def test_valid_report_passes_guardrail(self):
        """Ensures a report citing exact ground-truth numbers passes validation."""
        report = ExecutiveReport(
            target_persona="Operations Manager",
            executive_summary=(
                "In Week 8 vs. W7, net revenue reached 1270830.0 with 454 orders, "
                "while overall return rate rose from 4.63% to 7.93%."
            ),
            key_risks=["Cairo Electronics return rate spiked to 31.43% with 11 returned orders."],
            growth_opportunities=["Overall net revenue grew by 27.96%."],
            recommendations=[
                RecommendationItem(
                    issue="High Electronics return rate in Cairo",
                    root_cause="31.43% return rate driven by 11 defective returns in Week 8.",
                    recommended_action="Audit Cairo Electronics supplier batch before dispatch.",
                    priority="High",
                    expected_impact="Reduce regional return rate toward baseline levels.",
                )
            ],
        )

        is_valid, mismatched, checked_count = validate_report_numbers(report, self.sample_context)
        self.assertTrue(is_valid)
        self.assertEqual(mismatched, [])
        self.assertGreaterEqual(checked_count, 6)

    def test_hallucinated_number_is_blocked(self):
        """Ensures any fabricated or unverified number is caught immediately."""
        hallucinated_report = ExecutiveReport(
            target_persona="CEO",
            executive_summary="Net revenue grew by 47.64% in Week 8 reaching 1270830.0.",
            key_risks=["Return rate hit 7.93%."],
            growth_opportunities=["Strong order volume of 454."],
            recommendations=[
                RecommendationItem(
                    issue="Margin pressure",
                    root_cause="Return rate increased to 7.93%.",
                    recommended_action="Review fulfillment SLA.",
                    priority="Medium",
                    expected_impact="Stabilize operational costs.",
                )
            ],
        )

        is_valid, mismatched, _ = validate_report_numbers(hallucinated_report, self.sample_context)
        self.assertFalse(is_valid)
        self.assertIn(47.64, mismatched)

    def test_schema_rejects_invalid_priority(self):
        """Ensures Pydantic enforces strict Literal values on recommendation priority."""
        with self.assertRaises(ValidationError):
            RecommendationItem(
                issue="Ad spend spike",
                root_cause="High CPA on social channel.",
                recommended_action="Reallocate campaign budget.",
                priority="Urgent",  # Invalid: must be High, Medium, or Low
                expected_impact="Lower acquisition cost.",
            )


if __name__ == "__main__":
    unittest.main()