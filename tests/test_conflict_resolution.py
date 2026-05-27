"""
Tests for conflict resolution algorithms.
"""

import pytest
from src.core.audit_logger import AuditLogger
from src.core.conflict_resolver import ConflictResolver, ResolutionStrategy
from src.utils.data_models import Conflict, RiskLevel


@pytest.fixture
def audit_logger():
    """Create test audit logger."""
    return AuditLogger(db_path=":memory:")


@pytest.fixture
def conflict_resolver(audit_logger):
    """Create test conflict resolver."""
    return ConflictResolver(audit_logger)


@pytest.mark.asyncio
async def test_voting_resolution(audit_logger, conflict_resolver):
    """Test voting-based conflict resolution."""
    conflict = Conflict(
        agents_involved=["Agent1", "Agent2", "Agent3"],
        subject="Risk Assessment",
        positions={
            "Agent1": {"recommended_action": "APPROVE", "confidence_score": 0.8},
            "Agent2": {"recommended_action": "APPROVE", "confidence_score": 0.7},
            "Agent3": {"recommended_action": "REJECT", "confidence_score": 0.6},
        },
    )
    
    result = await conflict_resolver.resolve(
        conflict, strategy=ResolutionStrategy.VOTING
    )
    
    assert result is not None
    assert result.final_decision["action"] == "APPROVE"
    assert result.confidence > 0.5


@pytest.mark.asyncio
async def test_consensus_resolution_agreement(audit_logger, conflict_resolver):
    """Test consensus resolution with all agents agreeing."""
    conflict = Conflict(
        agents_involved=["Agent1", "Agent2"],
        subject="Risk Assessment",
        positions={
            "Agent1": {"recommended_action": "BLOCK", "risk_level": "HIGH"},
            "Agent2": {"recommended_action": "BLOCK", "risk_level": "HIGH"},
        },
    )
    
    result = await conflict_resolver.resolve(
        conflict, strategy=ResolutionStrategy.CONSENSUS
    )
    
    assert result.final_decision["action"] == "BLOCK"
    assert result.confidence == 1.0


@pytest.mark.asyncio
async def test_consensus_resolution_disagreement(audit_logger, conflict_resolver):
    """Test consensus resolution with disagreement."""
    conflict = Conflict(
        agents_involved=["Agent1", "Agent2"],
        subject="Risk Assessment",
        positions={
            "Agent1": {"recommended_action": "APPROVE"},
            "Agent2": {"recommended_action": "REJECT"},
        },
    )
    
    result = await conflict_resolver.resolve(
        conflict, strategy=ResolutionStrategy.CONSENSUS
    )
    
    # Should escalate when no consensus
    assert result.final_decision["action"] == "escalate"


@pytest.mark.asyncio
async def test_weighted_voting(audit_logger, conflict_resolver):
    """Test weighted voting based on confidence scores."""
    conflict = Conflict(
        agents_involved=["Agent1", "Agent2"],
        subject="Risk Assessment",
        positions={
            "Agent1": {"recommended_action": "APPROVE", "confidence_score": 0.95},
            "Agent2": {"recommended_action": "REJECT", "confidence_score": 0.3},
        },
    )
    
    result = await conflict_resolver.resolve(
        conflict, strategy=ResolutionStrategy.WEIGHTED_VOTING
    )
    
    assert result.final_decision["action"] == "APPROVE"
    assert result.confidence > 0.7


@pytest.mark.asyncio
async def test_risk_based_resolution(audit_logger, conflict_resolver):
    """Test risk-based resolution (choose highest risk)."""
    conflict = Conflict(
        agents_involved=["Agent1", "Agent2"],
        subject="Risk Assessment",
        positions={
            "Agent1": {"recommended_action": "APPROVE", "risk_level": "LOW"},
            "Agent2": {"recommended_action": "BLOCK", "risk_level": "CRITICAL"},
        },
    )
    
    result = await conflict_resolver.resolve(
        conflict, strategy=ResolutionStrategy.RISK_BASED
    )
    
    assert result.final_decision["action"] == "BLOCK"
    assert result.final_decision["risk_level"] == "CRITICAL"


@pytest.mark.asyncio
async def test_conflict_detection(audit_logger, conflict_resolver):
    """Test conflict detection between positions."""
    # Should detect conflict
    position1 = {"recommended_action": "APPROVE", "risk_level": "LOW"}
    position2 = {"recommended_action": "BLOCK", "risk_level": "CRITICAL"}
    
    is_conflict = await conflict_resolver.detect_conflict(
        "Agent1", position1, "Agent2", position2
    )
    
    assert is_conflict is True


@pytest.mark.asyncio
async def test_no_conflict_same_action(audit_logger, conflict_resolver):
    """Test that same actions don't trigger conflict."""
    position1 = {"recommended_action": "APPROVE", "risk_level": "MEDIUM"}
    position2 = {"recommended_action": "APPROVE", "risk_level": "MEDIUM"}
    
    is_conflict = await conflict_resolver.detect_conflict(
        "Agent1", position1, "Agent2", position2
    )
    
    assert is_conflict is False


@pytest.mark.asyncio
async def test_resolution_statistics(audit_logger, conflict_resolver):
    """Test resolution statistics tracking."""
    conflict = Conflict(
        agents_involved=["Agent1", "Agent2"],
        subject="Test",
        positions={
            "Agent1": {"recommended_action": "APPROVE"},
            "Agent2": {"recommended_action": "APPROVE"},
        },
    )
    
    await conflict_resolver.resolve(conflict, strategy=ResolutionStrategy.VOTING)
    
    stats = await conflict_resolver.get_resolution_statistics()
    assert stats["total_conflicts_resolved"] == 1
    assert "by_strategy" in stats


@pytest.mark.asyncio
async def test_escalation_resolution(audit_logger, conflict_resolver):
    """Test escalation resolution strategy."""
    conflict = Conflict(
        agents_involved=["Agent1", "Agent2"],
        subject="Test",
        positions={
            "Agent1": {"recommended_action": "APPROVE", "confidence_score": 0.5},
            "Agent2": {"recommended_action": "REJECT", "confidence_score": 0.5},
        },
    )
    
    result = await conflict_resolver.resolve(
        conflict, strategy=ResolutionStrategy.ESCALATION
    )
    
    assert result.final_decision["action"] == "escalate"
    assert result.strategy_used == ResolutionStrategy.ESCALATION
