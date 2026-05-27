"""
Communication Scanner Agent - LLM-Based Analysis
Scans communications using Azure OpenAI GPT-4 for compliance violations.
Focuses on: Insider information, market abuse, unsuitable recommendations via LLM.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from ..core.agent import BaseAgent
from ..core.audit_logger import AuditLogger
from ..core.message_bus import MessageBus
from ..utils.data_models import (
    AgentType,
    Communication,
    ComplianceFramework,
    RiskLevel,
)
from ..utils.llm_service import get_llm_service

class CommunicationScanner(BaseAgent):
    """
    Scans communications using LLM-based analysis.
    
    Responsibilities:
    - Use LLM to detect insider information sharing
    - Use LLM to flag market abuse communications
    - Use LLM to screen for unsuitable recommendations
    - Use LLM to detect conflicts of interest
    
    Note: All analysis is powered by Azure OpenAI GPT-4
    """

    def __init__(
        self,
        message_bus: MessageBus,
        audit_logger: AuditLogger,
    ):
        """Initialize Communication Scanner agent."""
        super().__init__(
            agent_type=AgentType.COMMUNICATION_SCANNER,
            name="CommunicationScanner",
            message_bus=message_bus,
            audit_logger=audit_logger,
        )
        self.llm_service = get_llm_service()
        self.communication_history: Dict[str, Communication] = {}

    async def process(self, communication: Communication) -> None:
        """
        Process an incoming communication.
        Main entry point for communication analysis.
        """
        if not self.is_running:
            return

        self.last_execution = datetime.utcnow()
        self.log_action(
            "process_communication",
            communication.communication_id,
            "communication",
        )

        # Analyze communication
        findings = await self._analyze_communication(communication)

        # Store for historical analysis
        self.communication_history[communication.communication_id] = communication

        # Publish findings
        for finding in findings:
            await self.publish_finding(
                title=finding["title"],
                description=finding["description"],
                risk_level=finding["risk_level"],
                framework=finding["framework"],
                evidence=finding["evidence"],
                recommended_action=finding["action"],
                confidence_score=finding["confidence"],
            )

    async def _analyze_communication(
        self, communication: Communication
    ) -> List[Dict[str, Any]]:
        """Analyze a single communication using LLM."""
        findings = []

        # LLM-based analysis (required)
        llm_findings = await self._analyze_with_llm(communication)
        findings.extend(llm_findings)

        return findings

    async def _analyze_with_llm(self, communication: Communication) -> List[Dict[str, Any]]:
        """Detect sharing of insider/material non-public information."""
        content_lower = communication.content.lower()

        for keyword in self.forbidden_keywords:
            if keyword in content_lower:
                # Check if sender has privileged access
                if communication.metadata.get("is_officer", False) or \
                   communication.metadata.get("has_access_to_mnpi", False):
                    return {
                        "title": "Potential Insider Information Sharing",
                        "description": f"Communication contains keyword: {keyword}",
                        "framework": ComplianceFramework.SEC,
                        "risk_level": RiskLevel.HIGH,
                        "evidence": {
                            "communication_id": communication.communication_id,
                            "keyword": keyword,
                            "sender": communication.sender,
                            "recipients": communication.recipients,
                        },
                        "action": "Investigation required, potential Form 8-K filing",
                        "confidence": 0.75,
                    }

        return None

    async def _detect_market_abuse(
        self, communication: Communication
    ) -> List[Dict[str, Any]]:
        """Detect market abuse indicators."""
        findings = []
        content_lower = communication.content.lower()

        # Check for suspicious trading coordination
        if any(
            keyword in content_lower
            for keyword in ["pump and dump", "manipulation", "squeeze", "layering"]
        ):
            findings.append({
                "title": "Market Abuse Pattern Detected",
                "description": "Communication suggests market manipulation",
                "framework": ComplianceFramework.FCA,
                "risk_level": RiskLevel.HIGH,
                "evidence": {
                    "communication_id": communication.communication_id,
                    "sender": communication.sender,
                    "recipients": communication.recipients,
                },
                "action": "Escalate to compliance and legal review",
                "confidence": 0.85,
            })

        # Check for price-sensitive information in external comms
        if communication.is_external and any(
            keyword in content_lower
            for keyword in ["earnings", "acquisition", "merger", "bankruptcy"]
        ):
            findings.append({
                "title": "Price-Sensitive Information in External Communication",
                "description": "Sensitive information shared externally before announcement",
                "framework": ComplianceFramework.SEC,
                "risk_level": RiskLevel.HIGH,
                "evidence": {
                    "communication_id": communication.communication_id,
                    "recipients_count": len(communication.recipients),
                },
                "action": "Verify public announcement status",
                "confidence": 0.80,
            })

        return findings

    async def _detect_unsuitable_recommendations(
        self, communication: Communication
    ) -> Optional[Dict[str, Any]]:
        """Detect unsuitable product recommendations."""
        content_lower = communication.content.lower()

        # Look for recommendation language
        if "recommend" in content_lower or "should buy" in content_lower:
            # Check if recipient is retail customer
            if communication.metadata.get("recipient_is_retail", False):
                # Check if product is high-risk
                if communication.metadata.get("is_high_risk_product", False):
                    return {
                        "title": "Potentially Unsuitable Recommendation",
                        "description": "High-risk product recommended to retail customer",
                        "framework": ComplianceFramework.FINRA,
                        "risk_level": RiskLevel.HIGH,
                        "evidence": {
                            "communication_id": communication.communication_id,
                            "product": communication.metadata.get("product_type"),
                            "recipient_type": "retail",
                        },
                        "action": "Suitability review required",
                        "confidence": 0.78,
                    }

        return None

    async def _detect_conflict_disclosure(
        self, communication: Communication
    ) -> Optional[Dict[str, Any]]:
        """Check if conflicts of interest are properly disclosed."""
        # Check for conflict of interest situations
        if communication.metadata.get("has_conflict_of_interest", False):
            # Check if conflict is disclosed
            content_lower = communication.content.lower()
            if "conflict" not in content_lower and "disclosure" not in content_lower:
                return {
                    "title": "Undisclosed Conflict of Interest",
                    "description": "Communication involves conflict not disclosed",
                    "framework": ComplianceFramework.FINRA,
                    "risk_level": RiskLevel.HIGH,
                    "evidence": {
                        "communication_id": communication.communication_id,
                        "conflict_type": communication.metadata.get("conflict_type"),
                    },
                    "action": "Add conflict disclosure to communication",
                    "confidence": 0.88,
                }

        return None

    async def _check_external_communication(
        self, communication: Communication
    ) -> List[Dict[str, Any]]:
        """Check external communications for compliance."""
        findings = []

        # Check if company logo/contact info is included
        if "company logo" not in communication.content and \
           "phone" not in communication.content:
            findings.append({
                "title": "Incomplete External Communication",
                "description": "External communication missing required disclosures",
                "framework": ComplianceFramework.FINRA,
                "risk_level": RiskLevel.MEDIUM,
                "evidence": {
                    "communication_id": communication.communication_id,
                    "recipients": communication.recipients,
                },
                "action": "Add required contact and compliance information",
                "confidence": 0.72,
            })

        # Check for proper record-keeping metadata
        if not communication.metadata.get("has_compliance_approval", False):
            findings.append({
                "title": "Communication Not Approved by Compliance",
                "description": "External communication sent without compliance approval",
                "framework": ComplianceFramework.FCA,
                "risk_level": RiskLevel.MEDIUM,
                "evidence": {
                    "communication_id": communication.communication_id,
                    "sender": communication.sender,
                },
                "action": "Require compliance approval for external communications",
                "confidence": 0.85,
            })

        return findings

    async def _check_retention_compliance(
        self, communication: Communication
    ) -> Optional[Dict[str, Any]]:
        """Check if communication is being properly retained."""
        channel = communication.channel
        if channel not in self.retention_requirements:
            return None

        # Check if archived (in real system, would check archive system)
        if not communication.metadata.get("is_archived", False):
            return {
                "title": "Communication Not Properly Archived",
                "description": f"{channel} communication not in compliance archive",
                "framework": ComplianceFramework.FCA,
                "risk_level": RiskLevel.MEDIUM,
                "evidence": {
                    "communication_id": communication.communication_id,
                    "channel": channel,
                    "retention_requirement": self.retention_requirements[channel],
                },
                "action": f"Archive for {self.retention_requirements[channel]} days",
                "confidence": 0.90,
            }

        return None

    async def _contains_material_info(self, communication: Communication) -> bool:
        """Check if communication contains material non-public information."""
        material_keywords = [
            "confidential",
            "material",
            "non-public",
            "insider",
            "secret",
            "restricted",
        ]
        return any(keyword in communication.content.lower() for keyword in material_keywords)

    async def _analyze_with_llm(self, communication: Communication) -> List[Dict[str, Any]]:
        """Use LLM for intelligent communication analysis - ONLY LLM-BASED."""
        findings = []

        if not self.llm_service.is_available():
            self.log_action("llm_unavailable", communication.communication_id, "warning")
            return findings

        communication_data = {
            "communication_id": communication.communication_id,
            "channel": communication.channel,
            "sender": communication.sender,
            "recipients": communication.recipients,
            "content": communication.content[:2000],
            "is_external": communication.is_external,
            "timestamp": communication.timestamp.isoformat(),
            "metadata": communication.metadata,
        }

        try:
            llm_analysis = await self.llm_service.analyze_communication(communication_data)

            if "error" not in llm_analysis:
                violations = llm_analysis.get("violations", [])
                risk_level_str = llm_analysis.get("risk_level", "MEDIUM")
                confidence_score = llm_analysis.get("confidence_score", 0.6)

                risk_level_map = {
                    "LOW": RiskLevel.LOW,
                    "MEDIUM": RiskLevel.MEDIUM,
                    "HIGH": RiskLevel.HIGH,
                    "CRITICAL": RiskLevel.CRITICAL,
                }
                risk_level = risk_level_map.get(risk_level_str, RiskLevel.MEDIUM)

                for violation in violations:
                    findings.append({
                        "title": violation.get("type", "Communication Violation"),
                        "description": violation.get("description", ""),
                        "framework": ComplianceFramework.FCA,
                        "risk_level": risk_level,
                        "evidence": {
                            "communication_id": communication.communication_id,
                            "llm_analysis": True,
                            "channel": communication.channel,
                        },
                        "action": violation.get("recommendation", "Review communication"),
                        "confidence": confidence_score,
                    })
                    
                self.log_action(
                    "llm_analysis_complete",
                    communication.communication_id,
                    "info",
                    {"violations_found": len(violations), "risk_level": risk_level_str}
                )

        except Exception as e:
            self.log_action("llm_analysis_error", str(e), "error")

        return findings

    async def on_finding_received(self, finding_data: Dict[str, Any]) -> None:
        """Process findings from other agents."""
        self.log_action(
            "received_finding",
            finding_data.get("finding_id", ""),
            "finding",
            {"agent": finding_data.get("agent_type", "unknown")},
        )

    async def get_status(self) -> Dict[str, Any]:
        """Get agent status."""
        status = await super().get_status()
        status.update({
            "communications_scanned": len(self.communication_history),
        })
        return status
