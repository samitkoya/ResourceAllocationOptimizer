"""
Explainability Engine — Generates human-readable explanations for
allocation decisions in English and Hindi.

Prototype mode:
  Uses template-based generation (no external API calls).

Production mode (AWS):
  Replace _generate_text() with Amazon Bedrock (Claude 3 Haiku).

AWS Implementation:
-------------------
• Service: Amazon Bedrock (Claude 3 Haiku model).
• This Lambda function calls Bedrock to generate explanations:

    import boto3, json
    bedrock = boto3.client('bedrock-runtime', region_name='us-east-1')

    response = bedrock.invoke_model(
        modelId='anthropic.claude-3-haiku-20240307-v1:0',
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1024,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }),
        contentType='application/json'
    )
    explanation_text = json.loads(response['body'].read())

• For Hindi translation, use Bhashini API (primary) or Amazon Translate:
    translate = boto3.client('translate')
    result = translate.translate_text(
        Text=english_text,
        SourceLanguageCode='en',
        TargetLanguageCode='hi'
    )

• For text-to-speech (audio explanations):
    polly = boto3.client('polly')
    response = polly.synthesize_speech(
        Text=hindi_text,
        OutputFormat='mp3',
        VoiceId='Aditi',          # Hindi voice
        LanguageCode='hi-IN'
    )
    # Save audio to S3

• Cost: ~₹0.25 per explanation (Claude 3 Haiku pricing).
• Explanations are stored in S3 and linked to the Solution record in RDS.
"""

import os
from decimal import Decimal
from typing import Dict, List

from dotenv import load_dotenv
load_dotenv()

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

from backend.models.schemas import (
    AllocationContext,
    Explanation,
    Panchayat,
    Solution,
)


class ExplainabilityEngine:
    """
    Generates transparent, plain-language explanations for allocation
    decisions — so officials and citizens understand *why*.
    """

    def explain(
        self,
        solution: Solution,
        context: AllocationContext,
        agent_contributions: Dict[str, float],
        language: str = "en",
    ) -> Explanation:
        """
        Generate an explanation for a single solution.

        Parameters
        ----------
        solution : Solution
            The optimised allocation to explain.
        context : AllocationContext
            The original requests and panchayat data.
        agent_contributions : dict
            e.g. {"EquityAgent": 0.35, "UrgencyAgent": 0.40, ...}
        language : str
            "en" for English, "hi" for Hindi.
        """
        pmap = context.panchayat_map
        request_map = {r.panchayat_id: r for r in context.requests}
        budget = float(context.budget.available)
        total_alloc = sum(float(v) for v in solution.allocations.values())

        # Build per-panchayat summaries
        lines: List[str] = []
        for pid, amount in solution.allocations.items():
            p = pmap.get(pid)
            req = request_map.get(pid)
            name = p.name if p else pid
            amt = float(amount)
            pct = (amt / total_alloc * 100) if total_alloc > 0 else 0

            reason_parts = []
            if req:
                reason_parts.append(f"requested ₹{float(req.amount_requested):,.0f} for {req.purpose}")
                reason_parts.append(f"urgency: {req.urgency_level.value}")
            if p:
                if p.demographics.literacy_rate < 60:
                    reason_parts.append("low literacy area (high development potential)")
                if p.rural_classification:
                    reason_parts.append("rural community")
                sc_st_pct = (p.demographics.sc_population + p.demographics.st_population) / max(p.population, 1)
                if sc_st_pct > 0.3:
                    reason_parts.append("prioritized for SC/ST equity")

            reasons = "; ".join(reason_parts) if reason_parts else "standard allocation"
            lines.append(
                f"• {name}: ₹{amt:,.0f} ({pct:.1f}%) — {reasons}"
            )

        # Top-level summary
        summary = (
            f"Total budget: ₹{budget:,.0f}. "
            f"Total allocated: ₹{total_alloc:,.0f} "
            f"({total_alloc/budget*100:.1f}% utilisation).\n\n"
            f"Impact score: {solution.impact_score:.1f}/100 | "
            f"Equity score: {solution.equity_score:.1f}/100 | "
            f"Efficiency: {solution.efficiency_score:.1f}%\n\n"
            f"Allocation breakdown:\n" + "\n".join(lines)
        )

        # Agent contributions section
        contrib_text = "\n\nAgent influence on this decision:\n"
        for agent_name, pct in sorted(
            agent_contributions.items(), key=lambda x: -x[1]
        ):
            contrib_text += f"  {agent_name}: {pct*100:.0f}%\n"

        # Binding constraints
        constraint_text = "\n\nConstraints enforced:\n"
        for c in solution.constraints_satisfied:
            label = {
                "budget_limit": "Total allocation ≤ available budget",
                "non_negativity": "All allocations ≥ 0",
                "rural_minimum": "Rural areas receive ≥ 25% of funds",
                "utilization_cap": "No panchayat exceeds historical spending capacity",
            }.get(c, c)
            constraint_text += f"  ✓ {label}\n"

        full_text = summary + contrib_text + constraint_text

        # Use LLMs for better explanation
        api_key = os.environ.get("GEMINI_API_KEY")
        use_aws = os.environ.get("USE_AWS_BEDROCK", "false").lower() == "true"

        if use_aws:
            try:
                import boto3
                import json
                
                bedrock = boto3.client(
                    service_name='bedrock-runtime', 
                    region_name=os.environ.get("AWS_REGION", "us-east-1")
                )
                
                model_id = 'anthropic.claude-3-haiku-20240307-v1:0'
                
                prompt = (
                    f"You are the AI Resource Allocation Optimizer. You need to explain the following budget allocation "
                    f"in simple, transparent, and minimal terms. Write directly to the reader.\n\n"
                    f"Details:\n{full_text}\n\n"
                )
                if language == "hi":
                    prompt += "CRITICAL: The output MUST be entirely in HINDI. Do NOT write in English.\n"
                else:
                    prompt += "Please provide the explanation in a structured, minimal, and highly readable manner.\n"

                body = json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 1024,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ]
                })

                response = bedrock.invoke_model(
                    modelId=model_id,
                    body=body,
                    contentType='application/json'
                )
                
                response_body = json.loads(response.get('body').read())
                llm_text = response_body.get('content', [{}])[0].get('text', "")
                if llm_text:
                    full_text = llm_text
            except Exception as e:
                print(f"AWS Bedrock generation failed: {e}. Falling back to default.")
                if language == "hi":
                    full_text = self._translate_to_hindi(full_text)

        elif HAS_GENAI and api_key:
            client = genai.Client(api_key=api_key)
            prompt = (
                f"You are the AI Resource Allocation Optimizer. You need to explain the following budget allocation "
                f"in simple, transparent, and minimal terms. Write directly to the reader.\n\n"
                f"Details:\n{full_text}\n\n"
            )
            if language == "hi":
                prompt += "CRITICAL: The output MUST be entirely in HINDI. Do NOT write in English.\n"
            else:
                prompt += "Please provide the explanation in a structured, minimal, and highly readable manner.\n"
                
            try:
                response = client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=prompt,
                )
                if response.text:
                    full_text = response.text
            except Exception as e:
                print(f"Gemini API generation failed: {e}. Falling back to default.")
                if language == "hi":
                    full_text = self._translate_to_hindi(full_text)
        else:
            if language == "hi":
                full_text = self._translate_to_hindi(full_text)

        # Structured data for frontend visualization
        structured_data = {
            "budget_utilization": {
                "total_budget": budget,
                "allocated": total_alloc,
                "percentage": total_alloc / budget * 100 if budget > 0 else 0
            },
            "scores": {
                "impact": solution.impact_score,
                "equity": solution.equity_score,
                "efficiency": solution.efficiency_score,
            },
            "allocations_by_panchayat": [
                {
                    "panchayat_id": pid,
                    "name": pmap.get(pid).name if pmap.get(pid) else pid,
                    "amount": float(amt),
                    "percentage": float(amt) / total_alloc * 100 if total_alloc > 0 else 0
                }
                for pid, amt in solution.allocations.items()
            ],
            "agent_contributions": agent_contributions
        }

        return Explanation(
            solution_id=solution.solution_id,
            language=language,
            text=full_text,
            agent_contributions=agent_contributions,
            binding_constraints=solution.constraints_satisfied,
            structured_data=structured_data
        )

    def counterfactual(
        self,
        solution: Solution,
        change_description: str,
        context: AllocationContext,
    ) -> str:
        """
        Generate a counterfactual explanation:
        "If X were different, then Y would change."

        Prototype: returns a template string.
        Production: use Bedrock to generate nuanced counterfactuals.
        """
        total = sum(float(v) for v in solution.allocations.values())
        return (
            f"Counterfactual analysis: {change_description}\n"
            f"Current total allocation: ₹{total:,.0f}.\n"
            f"If the budget were 10% higher, approximately ₹{total*0.10:,.0f} "
            f"more could be distributed, primarily to high-impact areas.\n"
            f"If urgency weights were doubled, emergency-affected panchayats "
            f"would receive approximately 15-20% more funds."
        )

    # ── Translation (prototype) ─────────────────

    @staticmethod
    def _translate_to_hindi(text: str) -> str:
        """
        Prototype Hindi translation via keyword replacement.

        In production, replace with:
            translate = boto3.client('translate')
            result = translate.translate_text(
                Text=text, SourceLanguageCode='en', TargetLanguageCode='hi'
            )
            return result['TranslatedText']
        """
        replacements = {
            "Total budget": "कुल बजट",
            "Total allocated": "कुल आवंटन",
            "utilisation": "उपयोग",
            "Impact score": "प्रभाव स्कोर",
            "Equity score": "समानता स्कोर",
            "Efficiency": "दक्षता",
            "Allocation breakdown": "आवंटन विवरण",
            "Agent influence on this decision": "इस निर्णय पर एजेंट का प्रभाव",
            "Constraints enforced": "लागू बाधाएं",
            "rural community": "ग्रामीण समुदाय",
            "low literacy area": "कम साक्षरता क्षेत्र",
            "high development potential": "उच्च विकास संभावना",
            "prioritized for SC/ST equity": "अनुसूचित जाति/जनजाति समानता के लिए प्राथमिकता दी गई",
        }
        for en, hi in replacements.items():
            text = text.replace(en, hi)
        return text
