"""
Human-in-the-loop escalation system for compliance findings.
Manages escalation workflows, approvals, and decision tracking.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from ..core.audit_logger import AuditLogger
from ..utils.data_models import EscalationRequest, EscalationStatus, RiskLevel


class EscalationRule:
    """Defines when findings should be escalated."""

    def __init__(self, rule_id: str, condition_func, description: str = ""):
        """Initialize escalation rule."""
        self.rule_id = rule_id
        self.condition_func = condition_func
        self.description = description

    async def should_escalate(self, finding: Dict[str, Any]) -> bool:
        """Check if finding meets escalation criteria."""
        return self.condition_func(finding)


class EscalationWorkflow:
    """Manages human-in-the-loop escalation workflows."""

    def __init__(self, audit_logger: AuditLogger):
        """Initialize escalation workflow manager."""
        self.audit_logger = audit_logger
        self.escalations: Dict[str, EscalationRequest] = {}
        self.escalation_rules: List[EscalationRule] = []
        self.approvers: Dict[str, str] = {}  # escalation_level -> approver_id
        self._setup_default_rules()

    def _setup_default_rules(self) -> None:
        """Setup default escalation rules."""
        # Rule 1: Critical risk level always escalates
        self.escalation_rules.append(
            EscalationRule(
                rule_id="critical_risk",
                condition_func=lambda f: f.get("risk_level") == RiskLevel.CRITICAL.name,
                description="Escalate all CRITICAL risk findings",
            )
        )

        # Rule 2: High risk with regulatory framework
        self.escalation_rules.append(
            EscalationRule(
                rule_id="high_risk_regulatory",
                condition_func=lambda f: (
                    f.get("risk_level") == RiskLevel.HIGH.name
                    and f.get("framework") in ["SEC", "FCA", "FINRA", "OFAC"]
                ),
                description="Escalate HIGH risk findings for major frameworks",
            )
        )

        # Rule 3: OFAC violations
        self.escalation_rules.append(
            EscalationRule(
                rule_id="ofac_violation",
                condition_func=lambda f: f.get("framework") == "OFAC",
                description="Escalate all OFAC findings",
            )
        )

    async def evaluate_escalation(
        self, finding: Dict[str, Any]
    ) -> tuple[bool, List[str]]:
        """
        Evaluate if a finding should be escalated.
        Returns (should_escalate, matched_rules).
        """
        matched_rules = []
        for rule in self.escalation_rules:
            if await rule.should_escalate(finding):
                matched_rules.append(rule.rule_id)

        return len(matched_rules) > 0, matched_rules

    async def create_escalation(
        self,
        finding_id: str,
        agent_type: str,
        risk_level: RiskLevel,
        reason: str,
        data: Dict[str, Any],
    ) -> str:
        """Create an escalation request."""
        escalation = EscalationRequest(
            finding_id=finding_id,
            agent_type=agent_type,
            risk_level=risk_level,
            reason=reason,
        )

        self.escalations[escalation.escalation_id] = escalation

        self.audit_logger.log_event(
            event_type="escalation_created",
            actor="EscalationWorkflow",
            action="create_escalation",
            entity_id=escalation.escalation_id,
            entity_type="escalation",
            details={
                "finding_id": finding_id,
                "risk_level": risk_level.name,
                "reason": reason,
            },
        )

        return escalation.escalation_id

    async def assign_escalation(
        self, escalation_id: str, assigned_to: str
    ) -> bool:
        """Assign escalation to a reviewer."""
        if escalation_id not in self.escalations:
            return False

        escalation = self.escalations[escalation_id]
        escalation.assigned_to = assigned_to
        escalation.status = EscalationStatus.UNDER_REVIEW

        self.audit_logger.log_event(
            event_type="escalation_assigned",
            actor="EscalationWorkflow",
            action="assign",
            entity_id=escalation_id,
            entity_type="escalation",
            details={"assigned_to": assigned_to},
        )

        return True

    async def approve_escalation(
        self, escalation_id: str, approver_id: str, decision: str, notes: str = ""
    ) -> bool:
        """Approve or reject an escalation."""
        if escalation_id not in self.escalations:
            return False

        escalation = self.escalations[escalation_id]
        escalation.decision = decision  # "approve", "reject", "escalate_further"
        escalation.decision_timestamp = datetime.utcnow()
        escalation.reviewer_notes = notes
        escalation.status = EscalationStatus.APPROVED

        self.audit_logger.log_event(
            event_type="escalation_approved",
            actor=approver_id,
            action="approve",
            entity_id=escalation_id,
            entity_type="escalation",
            details={
                "decision": decision,
                "notes": notes,
            },
        )

        return True

    async def reject_escalation(
        self, escalation_id: str, reviewer_id: str, reason: str
    ) -> bool:
        """Reject an escalation."""
        if escalation_id not in self.escalations:
            return False

        escalation = self.escalations[escalation_id]
        escalation.decision = "rejected"
        escalation.decision_timestamp = datetime.utcnow()
        escalation.reviewer_notes = reason
        escalation.status = EscalationStatus.REJECTED

        self.audit_logger.log_event(
            event_type="escalation_rejected",
            actor=reviewer_id,
            action="reject",
            entity_id=escalation_id,
            entity_type="escalation",
            details={"reason": reason},
        )

        return True

    async def get_pending_escalations(self) -> List[Dict[str, Any]]:
        """Get all pending escalations."""
        pending = []
        for escalation in self.escalations.values():
            if escalation.status == EscalationStatus.PENDING:
                pending.append(
                    {
                        "escalation_id": escalation.escalation_id,
                        "finding_id": escalation.finding_id,
                        "risk_level": escalation.risk_level.name,
                        "reason": escalation.reason,
                        "timestamp": escalation.timestamp.isoformat(),
                    }
                )
        return pending

    async def get_escalation_status(self, escalation_id: str) -> Optional[Dict[str, Any]]:
        """Get status of an escalation."""
        if escalation_id not in self.escalations:
            return None

        esc = self.escalations[escalation_id]
        return {
            "escalation_id": esc.escalation_id,
            "finding_id": esc.finding_id,
            "status": esc.status.value,
            "assigned_to": esc.assigned_to,
            "decision": esc.decision,
            "reviewer_notes": esc.reviewer_notes,
            "created_at": esc.timestamp.isoformat(),
            "decided_at": esc.decision_timestamp.isoformat()
            if esc.decision_timestamp
            else None,
        }

    async def get_escalation_statistics(self) -> Dict[str, Any]:
        """Get escalation statistics."""
        stats = {
            "total_escalations": len(self.escalations),
            "by_status": {},
            "by_risk_level": {},
            "pending_count": 0,
        }

        for escalation in self.escalations.values():
            # By status
            status = escalation.status.value
            if status not in stats["by_status"]:
                stats["by_status"][status] = 0
            stats["by_status"][status] += 1

            # By risk level
            risk = escalation.risk_level.name
            if risk not in stats["by_risk_level"]:
                stats["by_risk_level"][risk] = 0
            stats["by_risk_level"][risk] += 1

            # Count pending
            if escalation.status == EscalationStatus.PENDING:
                stats["pending_count"] += 1

        return stats

    def register_approver(self, level: str, approver_id: str) -> None:
        """Register an approver for a level."""
        self.approvers[level] = approver_id
        self.audit_logger.log_event(
            event_type="approver_registered",
            actor="EscalationWorkflow",
            action="register_approver",
            details={"level": level, "approver_id": approver_id},
        )

    async def get_approver(self, level: str) -> Optional[str]:
        """Get assigned approver for a level."""
        return self.approvers.get(level)
