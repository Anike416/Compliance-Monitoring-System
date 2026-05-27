"""
Report Generator Agent
Aggregates findings from all agents and generates compliance reports.
Focuses on: Report generation, finding aggregation, compliance summaries.
Uses LLM for narrative generation and intelligent recommendations.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from ..core.agent import BaseAgent
from ..core.audit_logger import AuditLogger
from ..core.message_bus import MessageBus
from ..utils.data_models import (
    AgentType,
    ComplianceFramework,
    ComplianceReport,
    Finding,
    RiskLevel,
)
from ..utils.llm_service import LLMService


class ReportGenerator(BaseAgent):
    """
    Generates compliance reports from findings.
    
    Responsibilities:
    - Aggregate findings from all agents
    - Generate daily/weekly/monthly compliance reports
    - Summarize risk trends
    - Track compliance metrics
    - Generate escalation summaries
    """

    def __init__(
        self,
        message_bus: MessageBus,
        audit_logger: AuditLogger,
    ):
        """Initialize Report Generator agent."""
        super().__init__(
            agent_type=AgentType.REPORT_GENERATOR,
            name="ReportGenerator",
            message_bus=message_bus,
            audit_logger=audit_logger,
        )
        self.findings_received: Dict[str, Finding] = {}
        self.generated_reports: Dict[str, ComplianceReport] = {}
        self.llm_service = LLMService()
        
    async def process(self, data: Any = None) -> None:
        """
        Process report generation request.
        Called periodically by orchestrator.
        """
        if not self.is_running:
            return

        self.last_execution = datetime.utcnow()

        # Generate daily report
        daily_report = await self.generate_daily_report()
        if daily_report:
            self.generated_reports[daily_report.report_id] = daily_report
            self.log_action(
                "generate_report",
                daily_report.report_id,
                "report",
                {"type": "daily", "findings": daily_report.total_findings},
            )

    async def on_finding_received(self, finding_data: Dict[str, Any]) -> None:
        """Receive and aggregate findings from other agents."""
        finding = Finding(
            finding_id=finding_data.get("finding_id"),
            agent_type=AgentType[finding_data.get("agent_type", "TRANSACTION_MONITOR")],
            risk_level=RiskLevel[finding_data.get("risk_level", "MEDIUM")],
            framework=ComplianceFramework[finding_data.get("framework", "SEC")],
            title=finding_data.get("title", ""),
            description=finding_data.get("description", ""),
            evidence=finding_data.get("evidence", {}),
            recommended_action=finding_data.get("recommended_action", ""),
            confidence_score=finding_data.get("confidence_score", 0.0),
        )

        self.findings_received[finding.finding_id] = finding
        self.log_action(
            "finding_aggregated",
            finding.finding_id,
            "finding",
            {
                "agent": finding.agent_type.value,
                "risk_level": finding.risk_level.name,
            },
        )

    async def generate_daily_report(
        self, period_end: Optional[datetime] = None
    ) -> Optional[ComplianceReport]:
        """Generate daily compliance report."""
        if period_end is None:
            period_end = datetime.utcnow()
        period_start = period_end - timedelta(days=1)

        # Get findings from today
        today_findings = [
            f
            for f in self.findings_received.values()
            if period_start <= f.timestamp <= period_end
        ]

        if not today_findings:
            return None

        report = ComplianceReport(
            period_start=period_start,
            period_end=period_end,
        )

        # Aggregate findings
        report.total_findings = len(today_findings)
        report.critical_findings = len(
            [f for f in today_findings if f.risk_level == RiskLevel.CRITICAL]
        )
        report.high_findings = len(
            [f for f in today_findings if f.risk_level == RiskLevel.HIGH]
        )

        # Get frameworks covered
        frameworks_set = set(f.framework for f in today_findings)
        report.frameworks = list(frameworks_set)

        # Count escalations required
        escalations_required = len(
            [
                f
                for f in today_findings
                if f.risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH]
            ]
        )
        report.escalations_required = escalations_required

        # Generate per-agent summaries
        report.agent_summaries = await self._generate_agent_summaries(today_findings)

        # Generate LLM-powered recommendations
        report.recommendations = await self._generate_recommendations(today_findings)

        # Generate LLM-powered executive summary
        executive_summary = await self._generate_executive_summary(today_findings, period_start, period_end)
        report.status_summary = {
            "executive_summary": executive_summary,
            **await self._generate_status_summary(today_findings)
        }

        self.audit_logger.log_event(
            event_type="report_generated",
            actor=self.name,
            action="generate_report",
            entity_id=report.report_id,
            entity_type="report",
            details={
                "period_start": period_start.isoformat(),
                "period_end": period_end.isoformat(),
                "total_findings": report.total_findings,
            },
        )

        return report

    async def _generate_agent_summaries(
        self, findings: List[Finding]
    ) -> Dict[str, Dict[str, Any]]:
        """Generate per-agent summaries."""
        summaries = {}

        # Group findings by agent
        by_agent = {}
        for finding in findings:
            agent_name = finding.agent_type.value
            if agent_name not in by_agent:
                by_agent[agent_name] = []
            by_agent[agent_name].append(finding)

        # Generate summary for each agent
        for agent_name, agent_findings in by_agent.items():
            risk_distribution = {
                "critical": len(
                    [f for f in agent_findings if f.risk_level == RiskLevel.CRITICAL]
                ),
                "high": len(
                    [f for f in agent_findings if f.risk_level == RiskLevel.HIGH]
                ),
                "medium": len(
                    [f for f in agent_findings if f.risk_level == RiskLevel.MEDIUM]
                ),
                "low": len(
                    [f for f in agent_findings if f.risk_level == RiskLevel.LOW]
                ),
            }

            top_frameworks = {}
            for finding in agent_findings:
                fw = finding.framework.value
                top_frameworks[fw] = top_frameworks.get(fw, 0) + 1

            summaries[agent_name] = {
                "total_findings": len(agent_findings),
                "risk_distribution": risk_distribution,
                "top_frameworks": top_frameworks,
                "avg_confidence": (
                    sum(f.confidence_score for f in agent_findings) / len(agent_findings)
                    if agent_findings
                    else 0.0
                ),
            }

        return summaries

    async def _generate_recommendations(
        self, findings: List[Finding]
    ) -> List[str]:
        """Generate intelligent recommendations using LLM."""
        if not findings or not self.llm_service.is_available():
            return ["Review all findings and implement appropriate controls"]
        
        # Prepare findings summary for LLM
        findings_summary = {
            "total": len(findings),
            "critical": len([f for f in findings if f.risk_level == RiskLevel.CRITICAL]),
            "high": len([f for f in findings if f.risk_level == RiskLevel.HIGH]),
            "frameworks": list(set(f.framework.value for f in findings)),
            "top_violations": [
                {
                    "type": f.title,
                    "framework": f.framework.value,
                    "risk_level": f.risk_level.name,
                    "evidence": f.evidence,
                }
                for f in sorted(findings, key=lambda x: x.risk_level.value, reverse=True)[:5]
            ],
        }
        
        # Call LLM to generate recommendations
        llm_response = await self.llm_service.analyze_regulatory_update({
            "update_id": "report_recs",
            "framework": ComplianceFramework.SEC,
            "title": "Generate Compliance Recommendations",
            "description": f"Based on these findings: {findings_summary}, generate actionable compliance recommendations",
            "enforcement_action": False,
            "affected_entities": [],
        })
        
        if llm_response and "new_requirements" in llm_response:
            return llm_response["new_requirements"][:10]
        
        # Fallback recommendations by framework
        recommendations = []
        frameworks = set(f.framework for f in findings)
        
        for framework in frameworks:
            if framework == ComplianceFramework.SEC:
                recommendations.append("Implement enhanced insider trading monitoring and surveillance")
                recommendations.append("Review and strengthen market abuse detection controls")
            elif framework == ComplianceFramework.FCA:
                recommendations.append("Conduct comprehensive communication compliance audit")
                recommendations.append("Enhance external communication approval workflows")
            elif framework == ComplianceFramework.FINRA:
                recommendations.append("Update suitability assessment procedures")
                recommendations.append("Implement enhanced supervision and review protocols")
            elif framework == ComplianceFramework.OFAC:
                recommendations.append("Update sanctions screening database immediately")
                recommendations.append("Enhance customer due diligence procedures")
        
        return recommendations[:10]

    async def _generate_executive_summary(
        self, findings: List[Finding], period_start: datetime, period_end: datetime
    ) -> str:
        """Generate LLM-powered executive summary."""
        if not findings or not self.llm_service.is_available():
            return f"Compliance report for period {period_start.date()} to {period_end.date()} shows {len(findings)} findings requiring review."
        
        # Create findings narrative for LLM
        findings_narrative = {
            "period": f"{period_start.date()} to {period_end.date()}",
            "total_findings": len(findings),
            "risk_breakdown": {
                "critical": len([f for f in findings if f.risk_level == RiskLevel.CRITICAL]),
                "high": len([f for f in findings if f.risk_level == RiskLevel.HIGH]),
                "medium": len([f for f in findings if f.risk_level == RiskLevel.MEDIUM]),
                "low": len([f for f in findings if f.risk_level == RiskLevel.LOW]),
            },
            "frameworks": list(set(f.framework.value for f in findings)),
            "key_findings": [
                f"{f.title} ({f.framework.value}, {f.risk_level.name})"
                for f in sorted(findings, key=lambda x: x.risk_level.value, reverse=True)[:3]
            ],
        }
        
        # Generate narrative
        summary = await self.llm_service.generate_finding_narrative({
            "finding_id": "executive_summary",
            "title": f"Compliance Executive Summary",
            "context": f"Generate a professional 2-3 paragraph executive summary for these compliance findings: {findings_narrative}",
            "frameworks": list(set(f.framework.value for f in findings)),
            "violations": [f.title for f in findings],
        })
        
        return summary if summary else "Compliance review period analysis shows multiple findings requiring escalation and remediation."

    async def _generate_status_summary(
        self, findings: List[Finding]
    ) -> Dict[str, Any]:
        """Generate overall status summary."""
        max_risk = max(f.risk_level.value for f in findings) if findings else 1
        risk_level_map = {1: "LOW", 2: "MEDIUM", 3: "HIGH", 4: "CRITICAL"}

        return {
            "overall_risk_level": risk_level_map.get(max_risk, "UNKNOWN"),
            "critical_findings": len(
                [f for f in findings if f.risk_level == RiskLevel.CRITICAL]
            ),
            "high_findings": len(
                [f for f in findings if f.risk_level == RiskLevel.HIGH]
            ),
            "compliance_status": "AT_RISK" if max_risk >= 3 else "COMPLIANT",
            "action_required": max_risk >= 3,
        }

    async def generate_weekly_report(
        self, period_end: Optional[datetime] = None
    ) -> Optional[ComplianceReport]:
        """Generate weekly compliance report."""
        if period_end is None:
            period_end = datetime.utcnow()
        period_start = period_end - timedelta(days=7)

        findings = [
            f
            for f in self.findings_received.values()
            if period_start <= f.timestamp <= period_end
        ]

        if not findings:
            return None

        report = ComplianceReport(
            period_start=period_start,
            period_end=period_end,
        )
        report.total_findings = len(findings)
        report.critical_findings = len(
            [f for f in findings if f.risk_level == RiskLevel.CRITICAL]
        )
        report.high_findings = len(
            [f for f in findings if f.risk_level == RiskLevel.HIGH]
        )
        report.frameworks = list(set(f.framework for f in findings))
        report.agent_summaries = await self._generate_agent_summaries(findings)
        report.recommendations = await self._generate_recommendations(findings)

        return report

    async def generate_compliance_dashboard(self) -> Dict[str, Any]:
        """Generate compliance dashboard data."""
        dashboard = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_findings_tracked": len(self.findings_received),
            "total_reports_generated": len(self.generated_reports),
        }

        # Current state metrics
        recent_findings = [
            f
            for f in self.findings_received.values()
            if (datetime.utcnow() - f.timestamp).days <= 7
        ]

        dashboard["recent_findings"] = {
            "count": len(recent_findings),
            "critical": len([f for f in recent_findings if f.risk_level == RiskLevel.CRITICAL]),
            "high": len([f for f in recent_findings if f.risk_level == RiskLevel.HIGH]),
        }

        # Trending frameworks
        framework_counts = {}
        for finding in recent_findings:
            fw = finding.framework.value
            framework_counts[fw] = framework_counts.get(fw, 0) + 1

        dashboard["trending_frameworks"] = framework_counts

        return dashboard

    async def get_status(self) -> Dict[str, Any]:
        """Get agent status."""
        status = await super().get_status()
        status.update({
            "findings_aggregated": len(self.findings_received),
            "reports_generated": len(self.generated_reports),
        })
        return status

    async def export_report_as_json(
        self, report_id: str, output_file: str
    ) -> bool:
        """Export report as JSON file."""
        if report_id not in self.generated_reports:
            return False

        report = self.generated_reports[report_id]
        import json

        with open(output_file, "w") as f:
            json.dump(
                {
                    "report_id": report.report_id,
                    "timestamp": report.timestamp.isoformat(),
                    "period_start": report.period_start.isoformat(),
                    "period_end": report.period_end.isoformat(),
                    "total_findings": report.total_findings,
                    "critical_findings": report.critical_findings,
                    "high_findings": report.high_findings,
                    "frameworks": [f.value for f in report.frameworks],
                    "escalations_required": report.escalations_required,
                    "agent_summaries": report.agent_summaries,
                    "recommendations": report.recommendations,
                },
                f,
                indent=2,
            )

        self.audit_logger.log_event(
            event_type="report_exported",
            actor=self.name,
            action="export_report",
            entity_id=report_id,
            entity_type="report",
            details={"output_file": output_file},
        )

        return True
