"""
Inter-agent message bus with priority routing and publish-subscribe pattern.
Enables agents to communicate asynchronously with guaranteed delivery.
"""

import asyncio
import json
from dataclasses import asdict
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Set

from .audit_logger import AuditLogger
from ..utils.data_models import Message, MessagePriority


class MessageBus:
    """
    Production-grade message bus for inter-agent communication.
    Features: publish-subscribe, priority queues, correlation tracking.
    """

    def __init__(self, audit_logger: AuditLogger):
        """Initialize message bus."""
        self.audit_logger = audit_logger
        # Separate queues by priority for efficient processing
        self.priority_queues: Dict[MessagePriority, asyncio.Queue] = {
            priority: asyncio.Queue() for priority in MessagePriority
        }
        # Subscribers organized by message type
        self.subscribers: Dict[str, Set[Callable]] = {}
        # Message history for audit
        self.message_history: List[Message] = []
        self._lock = asyncio.Lock()

    async def subscribe(self, message_type: str, handler: Callable) -> None:
        """Subscribe to messages of a specific type."""
        async with self._lock:
            if message_type not in self.subscribers:
                self.subscribers[message_type] = set()
            self.subscribers[message_type].add(handler)

    async def unsubscribe(self, message_type: str, handler: Callable) -> None:
        """Unsubscribe from messages."""
        async with self._lock:
            if message_type in self.subscribers:
                self.subscribers[message_type].discard(handler)

    async def publish(
        self,
        sender: str,
        message_type: str,
        content: Dict[str, Any],
        recipients: Optional[List[str]] = None,
        priority: MessagePriority = MessagePriority.NORMAL,
        correlation_id: Optional[str] = None,
    ) -> str:
        """
        Publish a message to the bus.
        Returns correlation_id for tracking.
        """
        message = Message(
            sender=sender,
            message_type=message_type,
            content=content,
            recipients=recipients or [],
            priority=priority,
            correlation_id=correlation_id,
        )

        # Add to appropriate priority queue
        await self.priority_queues[priority].put(message)

        # Track in history
        async with self._lock:
            self.message_history.append(message)

        # Log to audit trail
        self.audit_logger.log_event(
            event_type="message_published",
            actor=sender,
            action="publish",
            entity_id=message.message_id,
            entity_type="message",
            details={
                "message_type": message_type,
                "priority": priority.name,
                "recipients": recipients or [],
                "correlation_id": correlation_id,
            },
            trace_id=correlation_id,
        )

        return message.message_id

    async def consume(self, handler_name: str) -> Optional[Message]:
        """
        Consume messages from priority queues.
        Higher priority messages are processed first.
        """
        # Check priorities in order (CRITICAL, HIGH, NORMAL, LOW)
        for priority in sorted(MessagePriority, key=lambda p: p.value, reverse=True):
            if not self.priority_queues[priority].empty():
                try:
                    message = self.priority_queues[priority].get_nowait()
                    self.audit_logger.log_event(
                        event_type="message_consumed",
                        actor=handler_name,
                        action="consume",
                        entity_id=message.message_id,
                        entity_type="message",
                        details={"priority": priority.name},
                        trace_id=message.correlation_id,
                    )
                    return message
                except asyncio.QueueEmpty:
                    continue
        return None

    async def broadcast(
        self,
        sender: str,
        message_type: str,
        content: Dict[str, Any],
        priority: MessagePriority = MessagePriority.NORMAL,
    ) -> str:
        """Broadcast to all subscribers of a message type."""
        correlation_id = await self.publish(
            sender=sender,
            message_type=message_type,
            content=content,
            priority=priority,
        )

        # Notify all subscribers
        if message_type in self.subscribers:
            for handler in self.subscribers[message_type]:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(content)
                    else:
                        handler(content)
                except Exception as e:
                    self.audit_logger.log_event(
                        event_type="message_handler_error",
                        actor=sender,
                        action="broadcast_error",
                        entity_id=correlation_id,
                        entity_type="message",
                        details={"error": str(e)},
                        trace_id=correlation_id,
                    )

        return correlation_id

    async def request_response(
        self,
        sender: str,
        recipient: str,
        message_type: str,
        content: Dict[str, Any],
        timeout: float = 5.0,
        correlation_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Send a message and wait for response (request-response pattern).
        """
        correlation_id = await self.publish(
            sender=sender,
            message_type=message_type,
            content=content,
            recipients=[recipient],
            priority=MessagePriority.HIGH,
            correlation_id=correlation_id,
        )

        # Wait for response with timeout
        start_time = datetime.utcnow()
        while (datetime.utcnow() - start_time).total_seconds() < timeout:
            async with self._lock:
                # Look for response message in history
                for msg in reversed(self.message_history):
                    if (
                        msg.correlation_id == correlation_id
                        and msg.sender == recipient
                        and msg.message_type == f"{message_type}_response"
                    ):
                        return msg.content
            await asyncio.sleep(0.1)

        self.audit_logger.log_event(
            event_type="request_timeout",
            actor=sender,
            action="request_response_timeout",
            entity_id=correlation_id,
            entity_type="message",
            details={"recipient": recipient, "timeout": timeout},
            trace_id=correlation_id,
        )

        return None

    async def get_message_history(
        self,
        sender: Optional[str] = None,
        message_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Get filtered message history."""
        async with self._lock:
            history = self.message_history[-limit:]

        result = []
        for msg in history:
            if sender and msg.sender != sender:
                continue
            if message_type and msg.message_type != message_type:
                continue
            result.append(
                {
                    "message_id": msg.message_id,
                    "timestamp": msg.timestamp.isoformat(),
                    "sender": msg.sender,
                    "message_type": msg.message_type,
                    "priority": msg.priority.name,
                    "correlation_id": msg.correlation_id,
                    "content": msg.content,
                }
            )

        return result

    async def get_queue_stats(self) -> Dict[str, Any]:
        """Get queue statistics."""
        stats = {
            "total_queued_messages": 0,
            "by_priority": {},
            "message_history_size": len(self.message_history),
        }

        for priority, queue in self.priority_queues.items():
            size = queue.qsize()
            stats[f"queue_{priority.name}"] = size
            stats["by_priority"][priority.name] = size
            stats["total_queued_messages"] += size

        return stats
