"""
Core data models for the compliance monitoring system.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4


class RiskLevel(Enum):
    """Risk classification levels."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class ComplianceFramework(Enum):
    """Regulatory frameworks."""
    SEC = "SEC"
    FCA = "FCA"
    FINRA = "FINRA"
    OFAC = "OFAC"


class MessagePriority(Enum):
    """Message priority levels."""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


class AgentType(Enum):
    """Agent types in the system."""
    TRANSACTION_MONITOR = "transaction_monitor"
    COMMUNICATION_SCANNER = "communication_scanner"
    REGULATORY_TRACKER = "regulatory_tracker"
    REPORT_GENERATOR = "report_generator"


class EscalationStatus(Enum):
    """Escalation workflow status."""
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    RESOLVED = "resolved"


@dataclass
class ComplianceEvent:
    """Base compliance event."""
    event_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    framework: ComplianceFramework = ComplianceFramework.SEC
    risk_level: RiskLevel = RiskLevel.MEDIUM
    description: str = ""
    data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Transaction:
    """Financial transaction for monitoring."""
    transaction_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    from_account: str = ""
    to_account: str = ""
    amount: float = 0.0
    currency: str = "USD"
    transaction_type: str = ""  # "wire", "trade", "loan", etc.
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Communication:
    """Communication record for scanning."""
    communication_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    sender: str = ""
    recipients: List[str] = field(default_factory=list)
    channel: str = ""  # "email", "phone", "chat", "messaging"
    content: str = ""
    attachment_count: int = 0
    is_external: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RegulatoryUpdate:
    """Regulatory update or enforcement action."""
    update_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    framework: ComplianceFramework = ComplianceFramework.SEC
    title: str = ""
    description: str = ""
    enforcement_action: bool = False
    affected_entities: List[str] = field(default_factory=list)
    implementation_date: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Finding:
    """Agent finding/alert."""
    finding_id: str = field(default_factory=lambda: str(uuid4()))
    agent_type: AgentType = AgentType.TRANSACTION_MONITOR
    timestamp: datetime = field(default_factory=datetime.utcnow)
    risk_level: RiskLevel = RiskLevel.MEDIUM
    framework: ComplianceFramework = ComplianceFramework.SEC
    title: str = ""
    description: str = ""
    evidence: Dict[str, Any] = field(default_factory=dict)
    recommended_action: str = ""
    confidence_score: float = 0.0


@dataclass
class Message:
    """Inter-agent message."""
    message_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    sender: str = ""
    recipients: List[str] = field(default_factory=list)
    message_type: str = ""  # "finding", "query", "update", "status"
    priority: MessagePriority = MessagePriority.NORMAL
    content: Dict[str, Any] = field(default_factory=dict)
    correlation_id: Optional[str] = None  # Links related messages


@dataclass
class Conflict:
    """Inter-agent conflict for resolution."""
    conflict_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    agents_involved: List[str] = field(default_factory=list)
    subject: str = ""
    positions: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    severity: RiskLevel = RiskLevel.MEDIUM


@dataclass
class EscalationRequest:
    """Request for human review/escalation."""
    escalation_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    finding_id: str = ""
    agent_type: AgentType = AgentType.TRANSACTION_MONITOR
    risk_level: RiskLevel = RiskLevel.HIGH
    reason: str = ""
    status: EscalationStatus = EscalationStatus.PENDING
    assigned_to: Optional[str] = None
    reviewer_notes: str = ""
    decision: Optional[str] = None
    decision_timestamp: Optional[datetime] = None


@dataclass
class AuditLog:
    """Audit trail entry."""
    log_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    event_type: str = ""  # "finding", "escalation", "resolution", "report"
    actor: str = ""  # agent name or user ID
    action: str = ""
    entity_id: str = ""
    entity_type: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    trace_id: str = ""  # For correlation


@dataclass
class ComplianceReport:
    """Generated compliance report."""
    report_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    period_start: datetime = field(default_factory=datetime.utcnow)
    period_end: datetime = field(default_factory=datetime.utcnow)
    total_findings: int = 0
    critical_findings: int = 0
    high_findings: int = 0
    frameworks: List[ComplianceFramework] = field(default_factory=list)
    escalations_required: int = 0
    status_summary: Dict[str, Any] = field(default_factory=dict)
    agent_summaries: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)
