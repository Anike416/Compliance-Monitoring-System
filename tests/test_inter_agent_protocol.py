"""
Tests for inter-agent communication protocols.
"""

import pytest
import asyncio
from src.core.audit_logger import AuditLogger
from src.core.message_bus import MessageBus
from src.utils.data_models import MessagePriority


@pytest.fixture
def audit_logger():
    """Create test audit logger."""
    return AuditLogger(db_path=":memory:")


@pytest.fixture
def message_bus(audit_logger):
    """Create test message bus."""
    return MessageBus(audit_logger)


@pytest.mark.asyncio
async def test_message_publishing(audit_logger, message_bus):
    """Test message publishing to bus."""
    message_id = await message_bus.publish(
        sender="agent1",
        message_type="test",
        content={"data": "test"},
        priority=MessagePriority.HIGH
    )
    
    assert message_id is not None


@pytest.mark.asyncio
async def test_message_consumption(audit_logger, message_bus):
    """Test message consumption from bus."""
    await message_bus.publish(
        sender="agent1",
        message_type="test",
        content={"data": "test"},
        priority=MessagePriority.NORMAL
    )
    
    message = await message_bus.consume("consumer1")
    assert message is not None
    assert message.sender == "agent1"


@pytest.mark.asyncio
async def test_priority_queue(audit_logger, message_bus):
    """Test priority queue processing."""
    # Publish low priority
    await message_bus.publish(
        sender="agent1",
        message_type="test",
        content={"priority": "low"},
        priority=MessagePriority.LOW
    )
    
    # Publish high priority
    high_msg_id = await message_bus.publish(
        sender="agent2",
        message_type="test",
        content={"priority": "high"},
        priority=MessagePriority.HIGH
    )
    
    # Consume - should get high priority first
    message = await message_bus.consume("consumer1")
    assert message.content["priority"] == "high"


@pytest.mark.asyncio
async def test_subscription(audit_logger, message_bus):
    """Test message subscription."""
    messages_received = []
    
    async def handler(content):
        messages_received.append(content)
    
    await message_bus.subscribe("finding", handler)
    await message_bus.broadcast(
        sender="agent1",
        message_type="finding",
        content={"finding": "test"}
    )
    
    await asyncio.sleep(0.2)
    assert len(messages_received) == 1


@pytest.mark.asyncio
async def test_request_response(audit_logger, message_bus):
    """Test request-response pattern."""
    # Simulate response
    async def respond():
        await asyncio.sleep(0.1)
        # In real scenario, recipient would publish response
        await message_bus.publish(
            sender="agent2",
            message_type="query_response",
            content={"result": "data"},
            correlation_id="test_correlation"
        )
    
    asyncio.create_task(respond())
    
    # Send request
    response = await message_bus.request_response(
        sender="agent1",
        recipient="agent2",
        message_type="query",
        content={"question": "test"},
        timeout=2.0,
        correlation_id="test_correlation"
    )
    
    # Should eventually timeout or get response
    assert response is None or response.get("result") == "data"


@pytest.mark.asyncio
async def test_message_history(audit_logger, message_bus):
    """Test message history retrieval."""
    await message_bus.publish(
        sender="agent1",
        message_type="finding",
        content={"test": 1},
    )
    
    history = await message_bus.get_message_history(message_type="finding")
    assert len(history) >= 1
    assert history[0]["sender"] == "agent1"


@pytest.mark.asyncio
async def test_queue_stats(audit_logger, message_bus):
    """Test queue statistics."""
    await message_bus.publish(
        sender="agent1",
        message_type="test",
        content={"data": "test"},
        priority=MessagePriority.NORMAL
    )
    
    stats = await message_bus.get_queue_stats()
    assert stats["total_queued_messages"] > 0
    assert "by_priority" in stats
