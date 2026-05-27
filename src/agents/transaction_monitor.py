"""
Transaction Monitor Agent - LLM-Based Analysis
Analyzes trading transactions using Azure OpenAI GPT-4 for compliance violations.
Focuses on: Insider trading, market manipulation, wire fraud detection via LLM.
"""

from datetime import datetime
from typing import Any, Dict, List

from ..core.agent import BaseAgent
from ..core.audit_logger import AuditLogger
from ..core.message_bus import MessageBus
from ..utils.data_models import (
    AgentType,
    ComplianceFramework,
    RiskLevel,
    Transaction,
)
from ..utils.llm_service import get_llm_service


class TransactionMonitor(BaseAgent):
    """
    Monitors financial transactions using LLM-based analysis.
    
    Responsibilities:
    - Use LLM to detect insider trading patterns
    - Use LLM to identify market manipulation
    - Use LLM to screen for fraud/AML violations
    - Generate intelligent transaction alerts
    
    Note: All analysis is powered by Azure OpenAI GPT-4
    """

    def __init__(
        self,
        message_bus: MessageBus,
        audit_logger: AuditLogger,
    ):
        """Initialize Transaction Monitor agent."""
        super().__init__(
            agent_type=AgentType.TRANSACTION_MONITOR,
            name="TransactionMonitor",
            message_bus=message_bus,
            audit_logger=audit_logger,
        )
        self.llm_service = get_llm_service()
        self.transaction_history: Dict[str, Transaction] = {}

    async def process(self, transaction: Transaction) -> None:
        """
        Process an incoming transaction.
        Main entry point for transaction analysis.
        """
        if not self.is_running:
            return

        self.last_execution = datetime.utcnow()
        self.log_action("process_transaction", transaction.transaction_id, "transaction")

        # Analyze transaction
        findings = await self._analyze_transaction(transaction)

        # Store for historical analysis
        self.transaction_history[transaction.transaction_id] = transaction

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

    async def _analyze_transaction(self, transaction: Transaction) -> List[Dict[str, Any]]:
        """Analyze a single transaction using LLM."""
        findings = []

        # LLM-based analysis (required)
        llm_findings = await self._analyze_with_llm(transaction)
        findings.extend(llm_findings)

        return findings

    async def _analyze_with_llm(self, transaction: Transaction) -> List[Dict[str, Any]]:
        """Use LLM for intelligent transaction analysis - ONLY LLM-BASED."""
        findings = []

        if not self.llm_service.is_available():
            self.log_action("llm_unavailable", transaction.transaction_id, "warning")
            return findings

        transaction_data = {
            "transaction_id": transaction.transaction_id,
            "from_account": transaction.from_account,
            "to_account": transaction.to_account,
            "amount": transaction.amount,
            "currency": transaction.currency,
            "transaction_type": transaction.transaction_type,
            "timestamp": transaction.timestamp.isoformat(),
            "metadata": transaction.metadata,
        }

        try:
            llm_analysis = await self.llm_service.analyze_transaction(transaction_data)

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
                        "title": violation.get("type", "Transaction Violation"),
                        "description": violation.get("description", ""),
                        "framework": ComplianceFramework.SEC,
                        "risk_level": risk_level,
                        "evidence": {
                            "transaction_id": transaction.transaction_id,
                            "llm_analysis": True,
                        },
                        "action": violation.get("recommendation", "Review transaction"),
                        "confidence": confidence_score,
                    })
                    
                self.log_action(
                    "llm_analysis_complete",
                    transaction.transaction_id,
                    "info",
                    {"violations_found": len(violations), "risk_level": risk_level_str}
                )

        except Exception as e:
            self.log_action("llm_analysis_error", str(e), "error")

        return findings

    async def on_finding_received(self, finding_data: Dict[str, Any]) -> None:
        """Process findings from other agents."""
        # Correlate with own findings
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
            "transactions_monitored": len(self.transaction_history),
        })
        return status
