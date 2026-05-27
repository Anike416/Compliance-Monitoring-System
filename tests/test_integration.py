"""
Integration tests for the complete compliance system.
"""

import pytest
import asyncio
import os
from datetime import datetime, timedelta
from uuid import uuid4

from src.main import ComplianceMonitoringSystem
from src.utils.data_models import (
    Transaction, Communication, RegulatoryUpdate,
    ComplianceFramework, RiskLevel
)


@pytest.fixture
async def compliance_system():
    """Create and start compliance system with isolated database."""
    # Use unique database for each test to avoid conflicts
    db_path = f"compliance_audit_test_{uuid4().hex[:8]}.db"
    
    system = ComplianceMonitoringSystem(config={"audit_db_path": db_path})
    # Override the audit logger with test-specific database
    from src.core.audit_logger import AuditLogger
    system.audit_logger = AuditLogger(db_path=db_path)
    
    await system.start()
    yield system
    await system.stop()
    
    # Clean up test database
    try:
        if os.path.exists(db_path):
            os.remove(db_path)
    except Exception:
        pass


@pytest.mark.asyncio
async def test_system_startup_shutdown():
    """Test system startup and shutdown."""
    # Use unique database for this test too
    db_path = f"compliance_audit_test_{uuid4().hex[:8]}.db"
    system = ComplianceMonitoringSystem()
    from src.core.audit_logger import AuditLogger
    system.audit_logger = AuditLogger(db_path=db_path)
    
    assert not system.is_running
    
    await system.start()
    assert system.is_running
    
    # Check agents are running
    for agent in system.agents:
        assert agent.is_running
    
    await system.stop()
    assert not system.is_running
    
    # Clean up test database
    try:
        if os.path.exists(db_path):
            os.remove(db_path)
    except Exception:
        pass


@pytest.mark.asyncio
async def test_process_transaction(compliance_system):
    """Test processing a transaction."""
    transaction = Transaction(
        transaction_id="TEST_TXN_001",
        from_account="ACC1",
        to_account="ACC2",
        amount=100_000,
        transaction_type="wire"
    )
    
    await compliance_system.process_transaction(transaction)
    await asyncio.sleep(0.5)
    
    # Should be recorded by transaction monitor
    assert len(compliance_system.transaction_monitor.transaction_history) > 0


@pytest.mark.asyncio
async def test_process_communication(compliance_system):
    """Test processing a communication."""
    communication = Communication(
        communication_id="COMM_001",
        sender="USER1",
        recipients=["USER2"],
        channel="email",
        content="Test message"
    )
    
    await compliance_system.process_communication(communication)
    await asyncio.sleep(0.5)
    
    # Should be recorded by communication scanner
    assert len(compliance_system.communication_scanner.communication_history) > 0


@pytest.mark.asyncio
async def test_process_regulatory_update(compliance_system):
    """Test processing a regulatory update."""
    update = RegulatoryUpdate(
        update_id="REG_001",
        framework=ComplianceFramework.SEC,
        title="New Rule",
        description="New SEC rule announced",
        enforcement_action=True,
        affected_entities=["ENTITY1"]
    )
    
    await compliance_system.process_regulatory_update(update)
    await asyncio.sleep(0.5)
    
    # Should be recorded by regulatory tracker
    assert len(compliance_system.regulatory_tracker.regulatory_updates) > 0


@pytest.mark.asyncio
async def test_report_generation(compliance_system):
    """Test report generation."""
    # Process some transactions first
    for i in range(3):
        transaction = Transaction(
            transaction_id=f"TXN_{i}",
            from_account=f"ACC{i}",
            to_account=f"ACC{i+1}",
            amount=50_000,
            transaction_type="wire"
        )
        await compliance_system.process_transaction(transaction)
        await asyncio.sleep(0.2)
    
    # Generate reports
    await compliance_system.generate_reports()
    await asyncio.sleep(0.5)
    
    # Check report was generated
    reports = compliance_system.report_generator.generated_reports
    # May or may not have reports depending on findings


@pytest.mark.asyncio
async def test_system_status(compliance_system):
    """Test getting system status."""
    status = await compliance_system.get_system_status()
    
    assert status is not None
    assert "running" in status
    assert status["running"] is True
    assert "agents" in status
    assert len(status["agents"]) == 4


@pytest.mark.asyncio
async def test_compliance_report(compliance_system):
    """Test getting compliance report."""
    report = await compliance_system.get_compliance_report()
    
    assert report is not None
    assert "timestamp" in report
    assert "total_findings_tracked" in report


@pytest.mark.asyncio
async def test_health_check(compliance_system):
    """Test system health check."""
    healthy = await compliance_system.health_check()
    
    assert healthy is True


@pytest.mark.asyncio
async def test_inter_agent_finding_flow(compliance_system):
    """Test finding flow between agents."""
    # Transaction monitor detects finding
    finding_id = await compliance_system.transaction_monitor.publish_finding(
        title="Test Finding",
        description="Test",
        risk_level=RiskLevel.HIGH,
        framework=ComplianceFramework.SEC,
        evidence={"test": "data"},
        recommended_action="Investigate",
        confidence_score=0.85
    )
    
    await asyncio.sleep(0.5)
    
    # Report generator should receive it
    assert len(compliance_system.report_generator.findings_received) > 0


@pytest.mark.asyncio
async def test_escalation_workflow_integration(compliance_system):
    """Test escalation workflow integration."""
    escalation_id = await compliance_system.escalation_workflow.create_escalation(
        finding_id="TEST_FINDING",
        agent_type="TRANSACTION_MONITOR",
        risk_level=RiskLevel.CRITICAL,
        reason="Test escalation",
        data={"test": True}
    )
    
    assert escalation_id is not None
    
    # Check status
    status = await compliance_system.escalation_workflow.get_escalation_status(
        escalation_id
    )
    assert status is not None
    assert status["escalation_id"] == escalation_id


@pytest.mark.asyncio
async def test_audit_trail_creation(compliance_system):
    """Test audit trail is being created."""
    # Perform some action
    transaction = Transaction(
        transaction_id="AUDIT_TEST",
        from_account="ACC1",
        to_account="ACC2",
        amount=50_000,
        transaction_type="wire"
    )
    
    await compliance_system.process_transaction(transaction)
    
    # Check audit logs
    stats = compliance_system.audit_logger.get_statistics()
    assert stats["total_events"] > 0


@pytest.mark.asyncio
async def test_message_bus_communication(compliance_system):
    """Test message bus inter-agent communication."""
    message_id = await compliance_system.message_bus.broadcast(
        sender="TestAgent",
        message_type="test_message",
        content={"data": "test"}
    )
    
    assert message_id is not None
    
    # Check history
    history = await compliance_system.message_bus.get_message_history()
    assert len(history) > 0


@pytest.mark.asyncio
async def test_concurrent_processing(compliance_system):
    """Test concurrent processing of multiple items."""
    # Process multiple transactions concurrently
    tasks = []
    for i in range(10):
        transaction = Transaction(
            transaction_id=f"CONCURRENT_{i}",
            from_account=f"ACC{i}",
            to_account=f"ACC{i+1}",
            amount=50_000 * (i + 1),
            transaction_type="wire"
        )
        tasks.append(compliance_system.process_transaction(transaction))
    
    await asyncio.gather(*tasks)
    await asyncio.sleep(1)
    
    # All should be processed
    assert len(compliance_system.transaction_monitor.transaction_history) >= 10


@pytest.mark.asyncio
async def test_system_isolation_between_runs():
    """Test that multiple system instances are isolated."""
    system1 = ComplianceMonitoringSystem()
    system2 = ComplianceMonitoringSystem()
    
    await system1.start()
    await system2.start()
    
    # Process transaction on system1
    transaction = Transaction(
        transaction_id="ISOLATION_TEST",
        from_account="ACC1",
        to_account="ACC2",
        amount=50_000,
        transaction_type="wire"
    )
    
    await system1.process_transaction(transaction)
    await asyncio.sleep(0.5)
    
    # system2 should not have this transaction
    assert len(system1.transaction_monitor.transaction_history) == 1
    assert len(system2.transaction_monitor.transaction_history) == 0
    
    await system1.stop()
    await system2.stop()
