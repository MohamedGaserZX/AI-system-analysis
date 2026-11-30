import json
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from openai import OpenAI
from analyze import build_analytics_context

load_dotenv()
client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)


MODEL_ID = "meta-llama/llama-3.3-70b-instruct"

def generate_weekly_narrative(context_data: dict) -> str:
    """Generates a concise, fact-grounded executive narrative from pre-computed metrics."""
    system_instruction = """
You are a Senior Business Intelligence Analyst at NileCart.
Write a clear, well-structured 4-bullet executive report explaining Week 8 performance vs. Week 7.
Each bullet point must have a bold headline followed by 2-3 clear sentences explaining the exact metrics, regional/category drivers, and business impact.

STRICT RULES:
1. Use ONLY the exact numbers provided in the JSON context. Never calculate or invent new numbers.
2. Connect the 'what' (KPI change) with the 'why' (regional, category, return reason, or marketing driver).
3. Highlight both negative risks and positive growth opportunities clearly.
4. Use plain, easy-to-read business language.
"""

    prompt = f"Analyze this verified weekly analytics payload:\n{json.dumps(context_data, indent=2)}"

    try:
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": json.dumps(context_data, indent=2)},
            ],
            temperature=0.3,
            max_tokens=4000,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"API Error: {str(e)}"


def explain_chart_data(chart_title: str, chart_df_records: list, extra_context: dict = None) -> str:
    """Generates an on-demand explanation for a specific dashboard chart."""
    system_instruction = """
    You are an embedded AI Dashboard Assistant.
    Explain the provided chart data in 3 concise bullet points:
    - Key Trend / Standout Bar
    - Root Cause Driver (using extra_context if relevant)
    - Immediate Takeaway
    Use ONLY the numbers provided. Do not hallucinate metrics.
    """

    payload = {
        "chart_title": chart_title,
        "chart_data": chart_df_records,
        "supporting_context": extra_context or {},
    }

    try:
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": json.dumps(payload, indent=2)},
            ],
            temperature=0.3,
            max_tokens=4000,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"API Error: {str(e)}"


if __name__ == "__main__":
    context = build_analytics_context()
    print("=== GENERATED AI NARRATIVE ===\n")
    print(generate_weekly_narrative(context))