"""
Conflict resolution system for inter-agent disagreements.
Implements multiple resolution algorithms: voting, escalation, consensus.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from .audit_logger import AuditLogger
from ..utils.data_models import Conflict, RiskLevel


class ResolutionStrategy(Enum):
    """Conflict resolution strategies."""
    VOTING = "voting"  # Majority vote
    ESCALATION = "escalation"  # Escalate to human
    CONSENSUS = "consensus"  # All agents must agree
    WEIGHTED_VOTING = "weighted_voting"  # Weight by confidence scores
    RISK_BASED = "risk_based"  # Choose highest risk assessment


@dataclass
class ResolutionResult:
    """Result of conflict resolution."""
    strategy_used: ResolutionStrategy
    final_decision: Dict[str, Any]
    reasoning: str
    confidence: float
    timestamp: datetime


class ConflictResolver:
    """
    Resolves conflicts between agents when they disagree on findings.
    Implements production-grade resolution algorithms.
    """

    def __init__(self, audit_logger: AuditLogger):
        """Initialize conflict resolver."""
        self.audit_logger = audit_logger
        self.resolution_history: List[Dict[str, Any]] = []

    async def resolve(
        self,
        conflict: Conflict,
        strategy: ResolutionStrategy = ResolutionStrategy.VOTING,
        escalation_threshold: float = 0.5,
    ) -> ResolutionResult:
        """Resolve a conflict using specified strategy."""
        if strategy == ResolutionStrategy.VOTING:
            result = await self._resolve_by_voting(conflict)
        elif strategy == ResolutionStrategy.CONSENSUS:
            result = await self._resolve_by_consensus(conflict, escalation_threshold)
        elif strategy == ResolutionStrategy.WEIGHTED_VOTING:
            result = await self._resolve_by_weighted_voting(conflict)
        elif strategy == ResolutionStrategy.RISK_BASED:
            result = await self._resolve_by_risk_level(conflict)
        else:
            result = await self._resolve_by_escalation(conflict)

        # Log resolution
        self.audit_logger.log_event(
            event_type="conflict_resolved",
            actor="ConflictResolver",
            action="resolve",
            entity_id=conflict.conflict_id,
            entity_type="conflict",
            details={
                "strategy": strategy.value,
                "agents": conflict.agents_involved,
                "decision": result.final_decision,
            },
        )

        self.resolution_history.append(
            {
                "conflict_id": conflict.conflict_id,
                "strategy": strategy.value,
                "result": result,
                "timestamp": datetime.utcnow(),
            }
        )

        return result

    async def _resolve_by_voting(self, conflict: Conflict) -> ResolutionResult:
        """Majority voting resolution."""
        # Count votes for each position
        votes: Dict[str, int] = {}
        for agent, position in conflict.positions.items():
            action = position.get("recommended_action", "")
            votes[action] = votes.get(action, 0) + 1

        # Get majority vote
        if not votes:
            return ResolutionResult(
                strategy_used=ResolutionStrategy.VOTING,
                final_decision={"action": "escalate"},
                reasoning="No votes cast",
                confidence=0.0,
                timestamp=datetime.utcnow(),
            )

        majority_action = max(votes, key=votes.get)
        confidence = votes[majority_action] / len(conflict.agents_involved)

        return ResolutionResult(
            strategy_used=ResolutionStrategy.VOTING,
            final_decision={"action": majority_action, "votes": votes},
            reasoning=f"Majority vote: {votes[majority_action]}/{len(conflict.agents_involved)} agents",
            confidence=confidence,
            timestamp=datetime.utcnow(),
        )

    async def _resolve_by_consensus(
        self, conflict: Conflict, escalation_threshold: float
    ) -> ResolutionResult:
        """Consensus-based resolution (all must agree or escalate)."""
        if not conflict.positions:
            return ResolutionResult(
                strategy_used=ResolutionStrategy.CONSENSUS,
                final_decision={"action": "escalate"},
                reasoning="No positions to compare",
                confidence=0.0,
                timestamp=datetime.utcnow(),
            )

        # Check if all agents recommend the same action
        actions = [pos.get("recommended_action") for pos in conflict.positions.values()]
        if len(set(actions)) == 1:
            return ResolutionResult(
                strategy_used=ResolutionStrategy.CONSENSUS,
                final_decision={"action": actions[0]},
                reasoning="All agents agreed",
                confidence=1.0,
                timestamp=datetime.utcnow(),
            )

        # No consensus, escalate
        return ResolutionResult(
            strategy_used=ResolutionStrategy.CONSENSUS,
            final_decision={"action": "escalate"},
            reasoning="No consensus reached among agents",
            confidence=escalation_threshold,
            timestamp=datetime.utcnow(),
        )

    async def _resolve_by_weighted_voting(self, conflict: Conflict) -> ResolutionResult:
        """Weighted voting based on confidence scores."""
        weighted_votes: Dict[str, float] = {}
        total_confidence = 0.0

        for agent, position in conflict.positions.items():
            action = position.get("recommended_action", "")
            confidence = position.get("confidence_score", 0.5)
            weighted_votes[action] = weighted_votes.get(action, 0) + confidence
            total_confidence += confidence

        if not weighted_votes:
            return ResolutionResult(
                strategy_used=ResolutionStrategy.WEIGHTED_VOTING,
                final_decision={"action": "escalate"},
                reasoning="No votes cast",
                confidence=0.0,
                timestamp=datetime.utcnow(),
            )

        best_action = max(weighted_votes, key=weighted_votes.get)
        confidence = weighted_votes[best_action] / total_confidence

        return ResolutionResult(
            strategy_used=ResolutionStrategy.WEIGHTED_VOTING,
            final_decision={"action": best_action, "weighted_votes": weighted_votes},
            reasoning=f"Weighted vote: {best_action} with confidence {confidence:.2f}",
            confidence=confidence,
            timestamp=datetime.utcnow(),
        )

    async def _resolve_by_risk_level(self, conflict: Conflict) -> ResolutionResult:
        """Risk-based resolution (choose highest risk assessment)."""
        highest_risk_action = None
        highest_risk_level = RiskLevel.LOW

        for agent, position in conflict.positions.items():
            risk_level_str = position.get("risk_level", "LOW")
            try:
                risk_level = RiskLevel[risk_level_str]
                if risk_level.value > highest_risk_level.value:
                    highest_risk_level = risk_level
                    highest_risk_action = position.get("recommended_action")
            except KeyError:
                pass

        if highest_risk_action is None:
            return ResolutionResult(
                strategy_used=ResolutionStrategy.RISK_BASED,
                final_decision={"action": "escalate"},
                reasoning="Could not determine risk level",
                confidence=0.0,
                timestamp=datetime.utcnow(),
            )

        return ResolutionResult(
            strategy_used=ResolutionStrategy.RISK_BASED,
            final_decision={"action": highest_risk_action, "risk_level": highest_risk_level.name},
            reasoning=f"Taking highest risk assessment: {highest_risk_level.name}",
            confidence=0.9,
            timestamp=datetime.utcnow(),
        )

    async def _resolve_by_escalation(self, conflict: Conflict) -> ResolutionResult:
        """Escalate to human for review."""
        summary = "\n".join(
            [
                f"{agent}: {pos.get('recommended_action')} "
                f"(confidence: {pos.get('confidence_score', 0.5)})"
                for agent, pos in conflict.positions.items()
            ]
        )

        return ResolutionResult(
            strategy_used=ResolutionStrategy.ESCALATION,
            final_decision={"action": "escalate", "summary": summary},
            reasoning="Escalating to human review",
            confidence=0.0,
            timestamp=datetime.utcnow(),
        )

    async def detect_conflict(
        self,
        agent1: str,
        position1: Dict[str, Any],
        agent2: str,
        position2: Dict[str, Any],
    ) -> bool:
        """Detect if two positions represent a conflict."""
        action1 = position1.get("recommended_action", "")
        action2 = position2.get("recommended_action", "")

        # Conflict if actions differ significantly
        if action1 != action2:
            return True

        # Also check risk level disagreement
        risk1 = position1.get("risk_level", "MEDIUM")
        risk2 = position2.get("risk_level", "MEDIUM")

        # More than 1 level difference is a conflict
        risk_diff = abs(RiskLevel[risk1].value - RiskLevel[risk2].value)
        return risk_diff > 1

    async def get_resolution_statistics(self) -> Dict[str, Any]:
        """Get statistics on conflicts and resolutions."""
        stats = {
            "total_conflicts_resolved": len(self.resolution_history),
            "by_strategy": {},
        }

        for resolution in self.resolution_history:
            strategy = resolution["strategy"]
            if strategy not in stats["by_strategy"]:
                stats["by_strategy"][strategy] = 0
            stats["by_strategy"][strategy] += 1

        return stats
