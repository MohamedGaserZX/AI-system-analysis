from typing import List, Literal
from pydantic import BaseModel, Field


class RecommendationItem(BaseModel):
    issue: str = Field(description="The specific anomaly, risk, or opportunity detected.")
    root_cause: str = Field(description="The underlying driver backed by exact metrics.")
    recommended_action: str = Field(description="Concrete, actionable next step for the team.")
    priority: Literal["High", "Medium", "Low"] = Field(description="Urgency level.")
    expected_impact: str = Field(description="Expected business outcome if executed.")


class ExecutiveReport(BaseModel):
    target_persona: str = Field(description="The stakeholder role this report is tailored for.")
    executive_summary: str = Field(description="3-4 sentence high-level synthesis of Week 8 performance.")
    key_risks: List[str] = Field(description="Top operational or financial risks identified.")
    growth_opportunities: List[str] = Field(description="Top positive drivers worth scaling.")
    recommendations: List[RecommendationItem] = Field(
        description=" prioritized, prescriptive business recommendations."
    )


PERSONA_GUIDELINES = {
    "CEO": (
        "Focus on company-wide financial health, net revenue trajectory, major strategic risks, "
        "and high-ROI growth opportunities. Keep language concise, board-ready, and strategic."
    ),
    "Operations Manager": (
        "Focus heavily on regional fulfillment bottlenecks, return rate spikes, defective item drivers, "
        "and inventory/logistics actions. Provide diagnostic, operational depth."
    ),
    "Marketing Lead": (
        "Focus on ad spend efficiency, Cost Per Acquisition (CPA) anomalies across channels, "
        "conversion drops, and immediate budget reallocation across campaigns."
    ),
}