"""
Regulatory Update Tracker Agent
Monitors regulatory changes and enforcement actions.
Focuses on: SEC/FCA/FINRA/OFAC updates, new rules, enforcement trends.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from ..core.agent import BaseAgent
from ..core.audit_logger import AuditLogger
from ..core.message_bus import MessageBus
from ..utils.data_models import (
    AgentType,
    ComplianceFramework,
    RegulatoryUpdate,
    RiskLevel,
)
from ..utils.llm_service import get_llm_service


class RegulatoryTracker(BaseAgent):
    """
    Tracks regulatory updates and enforcement actions.
    
    Responsibilities:
    - Monitor regulatory announcements
    - Track enforcement actions and trends
    - Alert to new compliance requirements
    - Identify emerging risk patterns
    - Generate regulatory compliance updates
    """

    def __init__(
        self,
        message_bus: MessageBus,
        audit_logger: AuditLogger,
    ):
        """Initialize Regulatory Tracker agent."""
        super().__init__(
            agent_type=AgentType.REGULATORY_TRACKER,
            name="RegulatoryTracker",
            message_bus=message_bus,
            audit_logger=audit_logger,
        )
        self.llm_service = get_llm_service()
        self.regulatory_updates: Dict[str, RegulatoryUpdate] = {}
        self.enforcement_history: List[Dict[str, Any]] = []
        
        # Common enforcement agencies
        self.agencies = {
            "SEC": "U.S. Securities and Exchange Commission",
            "FCA": "Financial Conduct Authority (UK)",
            "FINRA": "Financial Industry Regulatory Authority",
            "OFAC": "Office of Foreign Assets Control",
        }

    async def process(self, regulatory_update: RegulatoryUpdate) -> None:
        """
        Process an incoming regulatory update.
        Main entry point for regulatory analysis.
        """
        if not self.is_running:
            return

        self.last_execution = datetime.utcnow()
        self.log_action(
            "process_update",
            regulatory_update.update_id,
            "regulatory_update",
        )

        # Analyze update
        findings = await self._analyze_update(regulatory_update)

        # Store for historical analysis
        self.regulatory_updates[regulatory_update.update_id] = regulatory_update

        # Track enforcement actions
        if regulatory_update.enforcement_action:
            self.enforcement_history.append({
                "update_id": regulatory_update.update_id,
                "timestamp": regulatory_update.timestamp,
                "framework": regulatory_update.framework.value,
                "affected_entities": regulatory_update.affected_entities,
            })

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

    async def _analyze_update(
        self, update: RegulatoryUpdate
    ) -> List[Dict[str, Any]]:
        """Analyze regulatory update using LLM only."""
        findings = []
        llm_findings = await self._analyze_with_llm(update)
        findings.extend(llm_findings)
        return findings

    async def _analyze_enforcement_action(
        self, update: RegulatoryUpdate
    ) -> Dict[str, Any]:
        """Analyze an enforcement action."""
        # Determine severity based on framework and description
        severity = RiskLevel.HIGH
        if "criminal" in update.description.lower():
            severity = RiskLevel.CRITICAL
        elif "settlement" in update.description.lower():
            severity = RiskLevel.HIGH
        elif "warning" in update.description.lower():
            severity = RiskLevel.MEDIUM

        return {
            "title": f"Enforcement Action: {update.title}",
            "description": update.description,
            "framework": update.framework,
            "risk_level": severity,
            "evidence": {
                "update_id": update.update_id,
                "framework": update.framework.value,
                "affected_entities": update.affected_entities,
            },
            "action": self._get_enforcement_remediation(update),
            "confidence": 0.95,
        }

    async def _identify_new_requirements(
        self, update: RegulatoryUpdate
    ) -> List[Dict[str, Any]]:
        """Identify new compliance requirements from update."""
        findings = []

        update_lower = update.description.lower()

        # SEC-specific requirements
        if update.framework == ComplianceFramework.SEC:
            if "form" in update_lower:
                findings.append({
                    "title": f"New SEC Filing Requirement: {update.title}",
                    "description": "Review new or modified SEC filing requirements",
                    "framework": ComplianceFramework.SEC,
                    "risk_level": RiskLevel.MEDIUM,
                    "evidence": {"update_id": update.update_id},
                    "action": "Update compliance calendar and filing procedures",
                    "confidence": 0.85,
                })

        # FCA-specific requirements
        elif update.framework == ComplianceFramework.FCA:
            if "conduct" in update_lower or "mifid" in update_lower:
                findings.append({
                    "title": f"New FCA Conduct Requirement: {update.title}",
                    "description": "Review FCA conduct of business requirements",
                    "framework": ComplianceFramework.FCA,
                    "risk_level": RiskLevel.HIGH,
                    "evidence": {"update_id": update.update_id},
                    "action": "Update FCA compliance procedures",
                    "confidence": 0.82,
                })

        # FINRA-specific requirements
        elif update.framework == ComplianceFramework.FINRA:
            if "rule" in update_lower:
                findings.append({
                    "title": f"New FINRA Rule: {update.title}",
                    "description": "Review new FINRA regulatory requirements",
                    "framework": ComplianceFramework.FINRA,
                    "risk_level": RiskLevel.HIGH,
                    "evidence": {"update_id": update.update_id},
                    "action": "Update FINRA compliance procedures and training",
                    "confidence": 0.88,
                })

        # OFAC-specific requirements
        elif update.framework == ComplianceFramework.OFAC:
            if "sanction" in update_lower or "list" in update_lower:
                findings.append({
                    "title": f"OFAC Update: {update.title}",
                    "description": "Review OFAC sanctions list updates",
                    "framework": ComplianceFramework.OFAC,
                    "risk_level": RiskLevel.CRITICAL,
                    "evidence": {"update_id": update.update_id},
                    "action": "Update sanctions screening immediately",
                    "confidence": 0.99,
                })

        return findings

    async def _analyze_enforcement_trends(
        self, update: RegulatoryUpdate
    ) -> Optional[Dict[str, Any]]:
        """Analyze trends in enforcement actions."""
        # Look for repeated patterns in recent enforcement
        recent_enforcements = [
            e
            for e in self.enforcement_history
            if (datetime.utcnow() - e["timestamp"]).days <= 90
        ]

        if len(recent_enforcements) >= 3:
            # Find common themes
            frameworks = [e["framework"] for e in recent_enforcements]
            if frameworks.count(max(set(frameworks), key=frameworks.count)) >= 3:
                dominant_framework = max(set(frameworks), key=frameworks.count)
                return {
                    "title": f"Enforcement Trend Detected: {dominant_framework}",
                    "description": f"{len(recent_enforcements)} enforcement actions in last 90 days",
                    "framework": ComplianceFramework[dominant_framework],
                    "risk_level": RiskLevel.HIGH,
                    "evidence": {
                        "recent_enforcements": len(recent_enforcements),
                        "framework": dominant_framework,
                        "period_days": 90,
                    },
                    "action": f"Conduct {dominant_framework} compliance audit",
                    "confidence": 0.80,
                }

        return None

    def _get_enforcement_remediation(self, update: RegulatoryUpdate) -> str:
        """Get remediation actions for enforcement."""
        actions = []

        description_lower = update.description.lower()

        if "criminal" in description_lower:
            actions.extend([
                "Escalate to CEO/Board",
                "Retain external legal counsel",
                "Begin remediation plan",
            ])
        elif "settlement" in description_lower:
            actions.extend([
                "Conduct similar conduct review",
                "Update compliance procedures",
                "Staff retraining required",
            ])
        elif "violation" in description_lower:
            actions.extend([
                "Conduct compliance review",
                "Document remediation",
                "Implement controls",
            ])

        if update.affected_entities:
            actions.append(
                f"Verify no similar conduct at {', '.join(update.affected_entities[:3])}"
            )

        return "; ".join(actions) if actions else "Review and update procedures"

    async def _analyze_with_llm(self, update: RegulatoryUpdate) -> List[Dict[str, Any]]:
        """Use LLM for intelligent regulatory analysis - ONLY LLM-BASED."""
        findings = []

        if not self.llm_service.is_available():
            self.log_action("llm_unavailable", update.update_id, "warning")
            return findings

        update_data = {
            "update_id": update.update_id,
            "framework": update.framework.value,
            "title": update.title,
            "description": update.description[:2000],
            "enforcement_action": update.enforcement_action,
            "timestamp": update.timestamp.isoformat(),
            "affected_entities": update.affected_entities,
        }

        try:
            llm_analysis = await self.llm_service.analyze_regulatory_update(update_data)

            if "error" not in llm_analysis:
                new_requirements = llm_analysis.get("new_requirements", [])
                impact_level_str = llm_analysis.get("impact_level", "MEDIUM")
                deadline = llm_analysis.get("deadline", "Unknown")

                impact_level_map = {
                    "LOW": RiskLevel.LOW,
                    "MEDIUM": RiskLevel.MEDIUM,
                    "HIGH": RiskLevel.HIGH,
                    "CRITICAL": RiskLevel.CRITICAL,
                }
                risk_level = impact_level_map.get(impact_level_str, RiskLevel.MEDIUM)

                for requirement in new_requirements:
                    findings.append({
                        "title": f"New Regulatory Requirement: {requirement.get('requirement', 'Unknown')}",
                        "description": requirement.get("description", ""),
                        "framework": update.framework,
                        "risk_level": risk_level,
                        "evidence": {
                            "update_id": update.update_id,
                            "llm_analysis": True,
                            "deadline": deadline,
                        },
                        "action": requirement.get("implementation_steps", "Review and implement requirement"),
                        "confidence": 0.8,
                    })
                    
                self.log_action(
                    "llm_analysis_complete",
                    update.update_id,
                    "info",
                    {"requirements_found": len(new_requirements), "impact_level": impact_level_str}
                )

        except Exception as e:
            self.log_action("llm_analysis_error", str(e), "error")

        return findings

    async def monitor_regulatory_sources(self) -> None:
        """
        Monitor regulatory sources for updates.
        In production, would connect to SEC EDGAR, FCA Portal, etc.
        """
        # This would be called periodically by the orchestrator
        self.log_action(
            "monitor_sources",
            details={"sources": list(self.agencies.values())},
        )

    async def generate_regulatory_report(self) -> Dict[str, Any]:
        """Generate regulatory compliance report."""
        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_updates_tracked": len(self.regulatory_updates),
            "enforcement_actions": len(self.enforcement_history),
            "by_framework": {},
            "active_enforcements": [],
        }

        # Count by framework
        for update in self.regulatory_updates.values():
            framework = update.framework.value
            if framework not in report["by_framework"]:
                report["by_framework"][framework] = 0
            report["by_framework"][framework] += 1

        # Get active enforcements
        recent_enforcements = [
            e
            for e in self.enforcement_history
            if (datetime.utcnow() - e["timestamp"]).days <= 365
        ]
        report["active_enforcements"] = recent_enforcements[:10]

        return report

    async def get_status(self) -> Dict[str, Any]:
        """Get agent status."""
        status = await super().get_status()
        status.update({
            "updates_tracked": len(self.regulatory_updates),
            "enforcement_actions": len(self.enforcement_history),
            "frameworks_monitored": list(self.agencies.keys()),
        })
        return status

    async def on_finding_received(self, finding_data: Dict[str, Any]) -> None:
        """Process findings from other agents."""
        # Correlate findings with known enforcement patterns
        self.log_action(
            "received_finding",
            finding_data.get("finding_id", ""),
            "finding",
            {
                "agent": finding_data.get("agent_type", "unknown"),
                "framework": finding_data.get("framework", "unknown"),
            },
        )
