"""
System configuration for the compliance monitoring system.
"""

import os
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class AgentConfig:
    """Configuration for individual agents."""
    enabled: bool = True
    check_interval_seconds: int = 60
    batch_size: int = 100
    max_retries: int = 3


@dataclass
class SystemConfig:
    """System-wide configuration."""
    # Agent configurations
    transaction_monitor_enabled: bool = True
    communication_scanner_enabled: bool = True
    regulatory_tracker_enabled: bool = True
    report_generator_enabled: bool = True

    # Message bus configuration
    message_queue_max_size: int = 10000
    message_retention_days: int = 30

    # Escalation configuration
    auto_escalate_critical: bool = True
    escalation_timeout_hours: int = 24
    high_risk_threshold: float = 0.75

    # Audit configuration
    audit_db_path: str = "compliance_audit.db"
    audit_retention_days: int = 2555  # 7 years
    enable_export: bool = True

    # Conflict resolution
    default_resolution_strategy: str = "voting"
    consensus_required: bool = False

    # Thresholds
    large_transaction_threshold: float = 1_000_000
    rapid_trade_threshold: int = 5  # per hour
    wash_sale_threshold: float = 0.95

    # Notification
    enable_notifications: bool = True
    notification_channels: list = None  # email, slack, etc.

    # Compliance rules
    frameworks_monitored: list = None

    def __post_init__(self):
        """Initialize defaults."""
        if self.notification_channels is None:
            self.notification_channels = ["email", "slack"]
        if self.frameworks_monitored is None:
            self.frameworks_monitored = ["SEC", "FCA", "FINRA", "OFAC"]


def load_config() -> SystemConfig:
    """Load configuration from environment or defaults."""
    config = SystemConfig(
        transaction_monitor_enabled=os.getenv("TRANSACTION_MONITOR_ENABLED", "true").lower() == "true",
        communication_scanner_enabled=os.getenv("COMMUNICATION_SCANNER_ENABLED", "true").lower() == "true",
        regulatory_tracker_enabled=os.getenv("REGULATORY_TRACKER_ENABLED", "true").lower() == "true",
        report_generator_enabled=os.getenv("REPORT_GENERATOR_ENABLED", "true").lower() == "true",
        large_transaction_threshold=float(
            os.getenv("LARGE_TRANSACTION_THRESHOLD", "1000000")
        ),
        audit_db_path=os.getenv("AUDIT_DB_PATH", "compliance_audit.db"),
    )
    return config


# Default configuration instance
DEFAULT_CONFIG = load_config()
