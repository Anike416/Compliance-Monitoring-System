"""
Base agent framework for compliance monitoring system.
All specialized agents inherit from this base class.
"""

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

from .audit_logger import AuditLogger
from .message_bus import MessageBus
from ..utils.data_models import (
    AgentType,
    ComplianceFramework,
    Finding,
    Message,
    MessagePriority,
    RiskLevel,
)


class BaseAgent(ABC):
    """
    Abstract base class for compliance monitoring agents.
    Provides framework for communication, audit logging, and lifecycle management.
    """

    def __init__(
        self,
        agent_type: AgentType,
        name: str,
        message_bus: MessageBus,
        audit_logger: AuditLogger,
    ):
        """Initialize agent."""
        self.agent_type = agent_type
        self.name = name
        self.message_bus = message_bus
        self.audit_logger = audit_logger
        self.is_running = False
        self.last_execution = None

    async def start(self) -> None:
        """Start the agent."""
        self.is_running = True
        self.audit_logger.log_event(
            event_type="agent_started",
            actor=self.name,
            action="start",
            entity_type="agent",
            details={"agent_type": self.agent_type.value},
        )

    async def stop(self) -> None:
        """Stop the agent."""
        self.is_running = False
        self.audit_logger.log_event(
            event_type="agent_stopped",
            actor=self.name,
            action="stop",
            entity_type="agent",
            details={"agent_type": self.agent_type.value},
        )

    @abstractmethod
    async def process(self, data: Any) -> None:
        """
        Main processing logic for the agent.
        Must be implemented by subclasses.
        """
        pass

    async def publish_finding(
        self,
        title: str,
        description: str,
        risk_level: RiskLevel,
        framework: ComplianceFramework,
        evidence: Dict[str, Any],
        recommended_action: str = "",
        confidence_score: float = 0.0,
    ) -> str:
        """Publish a finding to other agents."""
        finding = Finding(
            agent_type=self.agent_type,
            risk_level=risk_level,
            framework=framework,
            title=title,
            description=description,
            evidence=evidence,
            recommended_action=recommended_action,
            confidence_score=confidence_score,
        )

        trace_id = await self.message_bus.broadcast(
            sender=self.name,
            message_type="finding",
            content={
                "finding_id": finding.finding_id,
                "risk_level": risk_level.name,
                "framework": framework.name,
                "title": title,
                "description": description,
                "evidence": evidence,
                "recommended_action": recommended_action,
                "confidence_score": confidence_score,
            },
            priority=MessagePriority.HIGH if risk_level.value >= 3 else MessagePriority.NORMAL,
        )

        self.audit_logger.log_event(
            event_type="finding_published",
            actor=self.name,
            action="publish_finding",
            entity_id=finding.finding_id,
            entity_type="finding",
            details={
                "risk_level": risk_level.name,
                "framework": framework.name,
                "title": title,
            },
            trace_id=trace_id,
        )

        return finding.finding_id

    async def request_information(
        self,
        target_agent: str,
        query_type: str,
        query_params: Dict[str, Any],
        timeout: float = 5.0,
    ) -> Optional[Dict[str, Any]]:
        """Request information from another agent."""
        response = await self.message_bus.request_response(
            sender=self.name,
            recipient=target_agent,
            message_type="query",
            content={"query_type": query_type, "params": query_params},
            timeout=timeout,
        )

        self.audit_logger.log_event(
            event_type="information_requested",
            actor=self.name,
            action="request_information",
            entity_type="query",
            details={"target": target_agent, "query_type": query_type},
        )

        return response

    async def subscribe_to_findings(self, handler_func) -> None:
        """Subscribe to findings from other agents."""
        await self.message_bus.subscribe("finding", handler_func)
        self.audit_logger.log_event(
            event_type="subscription_created",
            actor=self.name,
            action="subscribe",
            details={"message_type": "finding"},
        )

    async def get_status(self) -> Dict[str, Any]:
        """Get agent status."""
        return {
            "name": self.name,
            "type": self.agent_type.value,
            "running": self.is_running,
            "last_execution": self.last_execution.isoformat()
            if self.last_execution
            else None,
        }

    async def health_check(self) -> bool:
        """Health check for the agent."""
        return self.is_running

    async def handle_message(self, message: Message) -> None:
        """Handle incoming message from message bus."""
        self.audit_logger.log_event(
            event_type="message_received",
            actor=self.name,
            action="receive",
            entity_id=message.message_id,
            entity_type="message",
            details={"message_type": message.message_type},
            trace_id=message.correlation_id,
        )

        if message.message_type == "finding":
            await self.on_finding_received(message.content)
        elif message.message_type == "query":
            await self.on_query_received(message.content)
        elif message.message_type == "update":
            await self.on_update_received(message.content)

    async def on_finding_received(self, finding_data: Dict[str, Any]) -> None:
        """Handle received finding (override in subclass if needed)."""
        pass

    async def on_query_received(self, query_data: Dict[str, Any]) -> None:
        """Handle received query (override in subclass if needed)."""
        pass

    async def on_update_received(self, update_data: Dict[str, Any]) -> None:
        """Handle received update (override in subclass if needed)."""
        pass

    def log_action(
        self,
        action: str,
        entity_id: str = "",
        entity_type: str = "",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Log an action for audit trail."""
        self.audit_logger.log_event(
            event_type="agent_action",
            actor=self.name,
            action=action,
            entity_id=entity_id,
            entity_type=entity_type,
            details=details or {},
        )
