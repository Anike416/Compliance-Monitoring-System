"""
Unit tests for individual agents.
"""

import pytest
import asyncio
from datetime import datetime

from src.core.audit_logger import AuditLogger
from src.core.message_bus import MessageBus
from src.agents.transaction_monitor import TransactionMonitor
from src.agents.communication_scanner import CommunicationScanner
from src.agents.regulatory_tracker import RegulatoryTracker
from src.agents.report_generator import ReportGenerator
from src.utils.data_models import (
    Transaction, Communication, RegulatoryUpdate, 
    ComplianceFramework, RiskLevel
)


@pytest.fixture
def audit_logger():
    """Create test audit logger."""
    return AuditLogger(db_path=":memory:")


@pytest.fixture
def message_bus(audit_logger):
    """Create test message bus."""
    return MessageBus(audit_logger)


@pytest.mark.asyncio
async def test_transaction_monitor_startup(audit_logger, message_bus):
    """Test transaction monitor startup."""
    monitor = TransactionMonitor(message_bus, audit_logger)
    await monitor.start()
    assert monitor.is_running
    await monitor.stop()
    assert not monitor.is_running


@pytest.mark.asyncio
async def test_transaction_monitor_large_transaction(audit_logger, message_bus):
    """Test detection of large transactions."""
    monitor = TransactionMonitor(message_bus, audit_logger)
    await monitor.start()
    
    transaction = Transaction(
        transaction_id="TEST_LARGE",
        from_account="ACC1",
        to_account="ACC2",
        amount=2_000_000,
        transaction_type="wire"
    )
    
    await monitor.process(transaction)
    await asyncio.sleep(0.5)
    
    assert len(monitor.transaction_history) == 1
    await monitor.stop()


@pytest.mark.asyncio
async def test_communication_scanner_startup(audit_logger, message_bus):
    """Test communication scanner startup."""
    scanner = CommunicationScanner(message_bus, audit_logger)
    await scanner.start()
    assert scanner.is_running
    await scanner.stop()
    assert not scanner.is_running


@pytest.mark.asyncio
async def test_regulatory_tracker_startup(audit_logger, message_bus):
    """Test regulatory tracker startup."""
    tracker = RegulatoryTracker(message_bus, audit_logger)
    await tracker.start()
    assert tracker.is_running
    await tracker.stop()
    assert not tracker.is_running


@pytest.mark.asyncio
async def test_report_generator_startup(audit_logger, message_bus):
    """Test report generator startup."""
    generator = ReportGenerator(message_bus, audit_logger)
    await generator.start()
    assert generator.is_running
    await generator.stop()
    assert not generator.is_running


@pytest.mark.asyncio
async def test_agent_status(audit_logger, message_bus):
    """Test agent status reporting."""
    monitor = TransactionMonitor(message_bus, audit_logger)
    await monitor.start()
    
    status = await monitor.get_status()
    assert status["running"] == True
    assert status["type"] == "transaction_monitor"
    
    await monitor.stop()


@pytest.mark.asyncio
async def test_message_publishing(audit_logger, message_bus):
    """Test agent message publishing."""
    monitor = TransactionMonitor(message_bus, audit_logger)
    await monitor.start()
    
    finding_id = await monitor.publish_finding(
        title="Test Finding",
        description="Test Description",
        risk_level=RiskLevel.HIGH,
        framework=ComplianceFramework.SEC,
        evidence={"test": "data"},
        recommended_action="Investigate",
        confidence_score=0.85
    )
    
    assert finding_id is not None
    await monitor.stop()
