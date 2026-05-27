"""
LLM Service for Azure OpenAI Integration.
Provides intelligent analysis for compliance violations using GPT-4.
"""

import asyncio
import json
import os
from typing import Any, Dict, Optional

from openai import AsyncAzureOpenAI


class LLMService:
    """Azure OpenAI LLM Service for compliance analysis."""

    def __init__(self):
        """Initialize Azure OpenAI client."""
        self.endpoint = os.getenv(
            "AZURE_OPENAI_ENDPOINT", "https://assignment1jano.openai.azure.com/"
        )
        self.api_key = os.getenv("AZURE_OPENAI_API_KEY", "")
        self.deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-5.4")
        self.api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
        self.use_llm = os.getenv("USE_LLM_FOR_ANALYSIS", "true").lower() == "true"

        if self.use_llm and self.api_key:
            self.client = AsyncAzureOpenAI(
                api_key=self.api_key,
                api_version=self.api_version,
                azure_endpoint=self.endpoint,
            )
        else:
            self.client = None

    async def analyze_transaction(
        self, transaction_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Use LLM to analyze transaction for compliance violations.

        Args:
            transaction_data: Transaction details

        Returns:
            Analysis result with violations and confidence scores
        """
        if not self.client:
            return {"error": "LLM service not available"}

        prompt = f"""Analyze this financial transaction for regulatory violations (SEC, FINRA, OFAC):

Transaction Details:
- ID: {transaction_data.get('transaction_id')}
- From Account: {transaction_data.get('from_account')}
- To Account: {transaction_data.get('to_account')}
- Amount: ${transaction_data.get('amount'):,.0f}
- Type: {transaction_data.get('transaction_type')}
- Time: {transaction_data.get('timestamp')}

Identify:
1. Potential insider trading patterns
2. Wash sale indicators
3. Spoofing/layering patterns
4. Money laundering red flags
5. Sanctions violations (OFAC)

Return JSON with: violations (list of violations), risk_level (LOW/MEDIUM/HIGH/CRITICAL), confidence_score (0-1)"""

        try:
            response = await self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_completion_tokens=1000,
            )

            response_text = response.choices[0].message.content
            # Try to extract JSON from response
            try:
                # Find JSON in response
                start_idx = response_text.find("{")
                end_idx = response_text.rfind("}") + 1
                if start_idx >= 0 and end_idx > start_idx:
                    json_str = response_text[start_idx:end_idx]
                    return json.loads(json_str)
            except json.JSONDecodeError:
                pass

            # Fallback response
            return {
                "violations": [],
                "risk_level": "MEDIUM",
                "confidence_score": 0.6,
                "raw_analysis": response_text,
            }

        except Exception as e:
            return {"error": str(e), "violations": [], "risk_level": "MEDIUM"}

    async def analyze_communication(
        self, communication_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Use LLM to analyze communication for compliance violations.

        Args:
            communication_data: Communication details (email, chat, etc.)

        Returns:
            Analysis result with violations and confidence scores
        """
        if not self.client:
            return {"error": "LLM service not available"}

        prompt = f"""Analyze this communication for regulatory violations (FCA, FINRA):

Communication Details:
- ID: {communication_data.get('communication_id')}
- Channel: {communication_data.get('channel')}
- Sender: {communication_data.get('sender')}
- Recipients: {', '.join(communication_data.get('recipients', []))}
- Content: "{communication_data.get('content')}"
- External: {communication_data.get('is_external')}

Identify:
1. Insider information sharing
2. Market manipulation/abuse coordination
3. Unsuitable recommendations
4. Undisclosed conflicts of interest
5. Record retention violations
6. Regulatory non-compliance

Return JSON with: violations (list), risk_level (LOW/MEDIUM/HIGH/CRITICAL), confidence_score (0-1)"""

        try:
            response = await self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_completion_tokens=1000,
            )

            response_text = response.choices[0].message.content
            try:
                start_idx = response_text.find("{")
                end_idx = response_text.rfind("}") + 1
                if start_idx >= 0 and end_idx > start_idx:
                    json_str = response_text[start_idx:end_idx]
                    return json.loads(json_str)
            except json.JSONDecodeError:
                pass

            return {
                "violations": [],
                "risk_level": "MEDIUM",
                "confidence_score": 0.6,
                "raw_analysis": response_text,
            }

        except Exception as e:
            return {"error": str(e), "violations": [], "risk_level": "MEDIUM"}

    async def analyze_regulatory_update(
        self, update_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Use LLM to analyze regulatory update and extract requirements.

        Args:
            update_data: Regulatory update details

        Returns:
            Analysis with new requirements and compliance impact
        """
        if not self.client:
            return {"error": "LLM service not available"}

        prompt = f"""Analyze this regulatory update for compliance requirements:

Update Details:
- Framework: {update_data.get('framework')}
- Title: {update_data.get('title')}
- Description: {update_data.get('description')}
- Enforcement: {update_data.get('enforcement_action')}
- Affected Entities: {', '.join(update_data.get('affected_entities', []))}

Identify:
1. New compliance requirements
2. Implementation deadline
3. Penalties for non-compliance
4. Required system changes
5. Affected business processes

Return JSON with: new_requirements (list), impact_level (LOW/MEDIUM/HIGH), deadline, penalties"""

        try:
            response = await self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_completion_tokens=1000,
            )

            response_text = response.choices[0].message.content
            try:
                start_idx = response_text.find("{")
                end_idx = response_text.rfind("}") + 1
                if start_idx >= 0 and end_idx > start_idx:
                    json_str = response_text[start_idx:end_idx]
                    return json.loads(json_str)
            except json.JSONDecodeError:
                pass

            return {
                "new_requirements": [],
                "impact_level": "MEDIUM",
                "raw_analysis": response_text,
            }

        except Exception as e:
            return {"error": str(e), "new_requirements": []}

    async def generate_finding_narrative(self, finding_data: Dict[str, Any]) -> str:
        """
        Use LLM to generate human-readable narrative for a finding.

        Args:
            finding_data: Finding details

        Returns:
            Human-readable narrative
        """
        if not self.client:
            return "Unable to generate narrative: LLM service not available"

        prompt = f"""Create a concise compliance officer report for this finding:

Finding: {finding_data.get('title')}
Risk Level: {finding_data.get('risk_level')}
Framework: {finding_data.get('framework')}
Description: {finding_data.get('description')}

Create a professional 2-3 paragraph narrative that:
1. Explains the violation clearly
2. References relevant regulations
3. Recommends immediate actions
4. Suggests preventive measures

Keep it concise and actionable."""

        try:
            response = await self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.5,
                max_completion_tokens=1000,
            )

            return response.choices[0].message.content

        except Exception as e:
            return f"Error generating narrative: {str(e)}"

    async def assess_remediation(
        self, violation_type: str, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Use LLM to suggest remediation actions.

        Args:
            violation_type: Type of violation
            context: Context information

        Returns:
            Remediation suggestions with timeline and resources
        """
        if not self.client:
            return {"error": "LLM service not available"}

        prompt = f"""Suggest remediation actions for this compliance violation:

Violation Type: {violation_type}
Context: {json.dumps(context, indent=2)}

Provide:
1. Immediate actions (0-24 hours)
2. Short-term actions (1-30 days)
3. Long-term preventive measures
4. Required resources
5. Success metrics

Return JSON with: immediate_actions (list), short_term (list), long_term (list), resources_needed (list)"""

        try:
            response = await self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.4,
                max_completion_tokens=1000,
            )

            response_text = response.choices[0].message.content
            try:
                start_idx = response_text.find("{")
                end_idx = response_text.rfind("}") + 1
                if start_idx >= 0 and end_idx > start_idx:
                    json_str = response_text[start_idx:end_idx]
                    return json.loads(json_str)
            except json.JSONDecodeError:
                pass

            return {"remediation_narrative": response_text}

        except Exception as e:
            return {"error": str(e)}

    def is_available(self) -> bool:
        """Check if LLM service is available."""
        return self.client is not None and self.use_llm


# Singleton instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Get or create LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
