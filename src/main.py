"""
Main system orchestrator for the multi-agent compliance monitoring system.
Coordinates agent lifecycle, inter-agent communication, and system operations.
"""

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

from src.agents.communication_scanner import CommunicationScanner
from src.agents.regulatory_tracker import RegulatoryTracker
from src.agents.report_generator import ReportGenerator
from src.agents.transaction_monitor import TransactionMonitor
from src.core.audit_logger import AuditLogger
from src.core.conflict_resolver import ConflictResolver, ResolutionStrategy
from src.core.message_bus import MessageBus
from src.escalation.escalation_workflow import EscalationWorkflow
from src.utils.data_models import (
    AgentType,
    ComplianceFramework,
    Communication,
    RegulatoryUpdate,
    RiskLevel,
    Transaction,
)


class ComplianceMonitoringSystem:
    """
    Production-grade multi-agent compliance monitoring system.
    Orchestrates four specialized agents with inter-agent protocols,
    conflict resolution, human-in-the-loop escalation, and audit logging.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the compliance monitoring system."""
        self.config = config or {}
        self.start_time = datetime.utcnow()

        # Core components
        self.audit_logger = AuditLogger(db_path="compliance_audit.db")
        self.message_bus = MessageBus(self.audit_logger)
        self.conflict_resolver = ConflictResolver(self.audit_logger)
        self.escalation_workflow = EscalationWorkflow(self.audit_logger)

        # Specialized agents
        self.transaction_monitor = TransactionMonitor(
            self.message_bus, self.audit_logger
        )
        self.communication_scanner = CommunicationScanner(
            self.message_bus, self.audit_logger
        )
        self.regulatory_tracker = RegulatoryTracker(self.message_bus, self.audit_logger)
        self.report_generator = ReportGenerator(self.message_bus, self.audit_logger)

        self.agents = [
            self.transaction_monitor,
            self.communication_scanner,
            self.regulatory_tracker,
            self.report_generator,
        ]

        self.is_running = False

    async def start(self) -> None:
        """Start the compliance monitoring system."""
        self.is_running = True
        self.audit_logger.log_event(
            event_type="system_started",
            actor="ComplianceMonitoringSystem",
            action="start",
            entity_type="system",
        )

        # Start all agents
        for agent in self.agents:
            await agent.start()

        # Setup inter-agent subscriptions
        await self._setup_inter_agent_communication()

        # Register approvers for escalation workflow
        self._setup_escalation_approvers()

    async def stop(self) -> None:
        """Stop the compliance monitoring system."""
        self.is_running = False

        # Stop all agents
        for agent in self.agents:
            await agent.stop()

        self.audit_logger.log_event(
            event_type="system_stopped",
            actor="ComplianceMonitoringSystem",
            action="stop",
            entity_type="system",
        )

        # Close audit logger connections last
        self.audit_logger.close()

    async def _setup_inter_agent_communication(self) -> None:
        """Setup subscriptions for inter-agent communication."""
        # All agents subscribe to findings
        for agent in self.agents:
            await agent.subscribe_to_findings(agent.on_finding_received)

    def _setup_escalation_approvers(self) -> None:
        """Register approvers for escalation levels."""
        self.escalation_workflow.register_approver("high", "compliance_officer")
        self.escalation_workflow.register_approver("critical", "chief_compliance_officer")
        self.escalation_workflow.register_approver("ofac", "ofac_officer")

    async def process_transaction(self, transaction: Transaction) -> None:
        """
        Process an incoming transaction through the system.
        Entry point for transaction data.
        """
        if not self.is_running:
            return

        self.audit_logger.log_event(
            event_type="transaction_received",
            actor="ComplianceMonitoringSystem",
            action="receive_transaction",
            entity_id=transaction.transaction_id,
            entity_type="transaction",
        )

        await self.transaction_monitor.process(transaction)

    async def process_communication(self, communication: Communication) -> None:
        """
        Process an incoming communication through the system.
        Entry point for communication data.
        """
        if not self.is_running:
            return

        self.audit_logger.log_event(
            event_type="communication_received",
            actor="ComplianceMonitoringSystem",
            action="receive_communication",
            entity_id=communication.communication_id,
            entity_type="communication",
        )

        await self.communication_scanner.process(communication)

    async def process_regulatory_update(
        self, regulatory_update: RegulatoryUpdate
    ) -> None:
        """
        Process a regulatory update through the system.
        Entry point for regulatory data.
        """
        if not self.is_running:
            return

        self.audit_logger.log_event(
            event_type="regulatory_update_received",
            actor="ComplianceMonitoringSystem",
            action="receive_update",
            entity_id=regulatory_update.update_id,
            entity_type="regulatory_update",
        )

        await self.regulatory_tracker.process(regulatory_update)

    async def generate_reports(self) -> None:
        """Generate compliance reports."""
        if not self.is_running:
            return

        await self.report_generator.process()

    async def detect_and_resolve_conflicts(self) -> None:
        """
        Detect conflicts between agents and resolve them.
        Called periodically by system.
        """
        # In production, this would analyze agent findings and detect
        # conflicting recommendations
        # For now, just log the check
        self.audit_logger.log_event(
            event_type="conflict_detection",
            actor="ComplianceMonitoringSystem",
            action="check_conflicts",
        )

    async def process_escalations(self) -> None:
        """
        Process pending escalations.
        Reviews escalations and determines actions.
        """
        pending = await self.escalation_workflow.get_pending_escalations()

        for escalation in pending:
            # Auto-assign based on risk level
            if escalation.get("risk_level") == RiskLevel.CRITICAL.name:
                await self.escalation_workflow.assign_escalation(
                    escalation["escalation_id"],
                    "chief_compliance_officer",
                )
            else:
                await self.escalation_workflow.assign_escalation(
                    escalation["escalation_id"],
                    "compliance_officer",
                )

    async def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        status = {
            "timestamp": datetime.utcnow().isoformat(),
            "running": self.is_running,
            "uptime_seconds": (datetime.utcnow() - self.start_time).total_seconds(),
            "agents": {},
            "message_bus": {},
            "audit_system": {},
            "escalations": {},
        }

        # Get agent statuses
        for agent in self.agents:
            agent_status = await agent.get_status()
            status["agents"][agent.name] = agent_status

        # Get message bus stats
        queue_stats = await self.message_bus.get_queue_stats()
        status["message_bus"] = queue_stats

        # Get audit system stats
        audit_stats = self.audit_logger.get_statistics()
        status["audit_system"] = audit_stats

        # Get escalation stats
        escalation_stats = await self.escalation_workflow.get_escalation_statistics()
        status["escalations"] = escalation_stats

        # Get conflict resolver stats
        conflict_stats = await self.conflict_resolver.get_resolution_statistics()
        status["conflicts"] = conflict_stats

        return status

    async def get_compliance_report(self) -> Optional[Dict[str, Any]]:
        """Get current compliance status report."""
        dashboard = await self.report_generator.generate_compliance_dashboard()
        return dashboard

    async def health_check(self) -> bool:
        """Check system health."""
        # Check if all agents are running
        for agent in self.agents:
            if not await agent.health_check():
                return False

        # Check message bus
        queue_stats = await self.message_bus.get_queue_stats()
        if queue_stats.get("total_queued_messages", 0) > 10000:
            return False  # Queue backlog too large

        return True

    def log_system_event(
        self,
        event_type: str,
        action: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Log a system-level event."""
        self.audit_logger.log_event(
            event_type=event_type,
            actor="ComplianceMonitoringSystem",
            action=action,
            entity_type="system",
            details=details or {},
        )


# System initialization and management
async def initialize_system() -> ComplianceMonitoringSystem:
    """Initialize the compliance monitoring system."""
    system = ComplianceMonitoringSystem()
    await system.start()
    return system


async def shutdown_system(system: ComplianceMonitoringSystem) -> None:
    """Shutdown the compliance monitoring system."""
    await system.stop()
