"""
Compliance rules for SEC, FCA, FINRA, and OFAC.
Defines regulatory requirements and violation patterns.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional


@dataclass
class ComplianceRule:
    """A single compliance rule."""
    rule_id: str
    framework: str
    title: str
    description: str
    violation_pattern: str
    remediation: str
    severity: str  # "low", "medium", "high", "critical"


class SECRules:
    """SEC compliance rules."""

    RULES = [
        ComplianceRule(
            rule_id="sec_001",
            framework="SEC",
            title="Insider Trading Prohibition",
            description="Rule 10b5 - Trading on material non-public information",
            violation_pattern="Officer/director trades before public announcement",
            remediation="Immediate position liquidation and reporting",
            severity="critical",
        ),
        ComplianceRule(
            rule_id="sec_002",
            framework="SEC",
            title="Market Manipulation",
            description="Wash sales, spoofing, or layering",
            violation_pattern="Repeated buy/sell of same security for wash trades",
            remediation="Trade cancellation and compliance review",
            severity="critical",
        ),
        ComplianceRule(
            rule_id="sec_003",
            framework="SEC",
            title="Disclosure Violations",
            description="Incomplete or misleading financial disclosures",
            violation_pattern="Material information omitted from filings",
            remediation="Amended filing and auditor notification",
            severity="high",
        ),
        ComplianceRule(
            rule_id="sec_004",
            framework="SEC",
            title="Form 4 Violation",
            description="Late or inaccurate insider transaction reporting",
            violation_pattern="Officer/director transaction not filed within 2 business days",
            remediation="Immediate Form 4 amendment filing",
            severity="high",
        ),
        ComplianceRule(
            rule_id="sec_005",
            framework="SEC",
            title="Beneficial Ownership Threshold",
            description="5% ownership without Schedule 13D filing",
            violation_pattern="Passive investment crosses 5% threshold",
            remediation="Schedule 13D filing and position reporting",
            severity="high",
        ),
    ]

    @classmethod
    def get_rules(cls) -> List[ComplianceRule]:
        return cls.RULES


class FCARules:
    """FCA compliance rules."""

    RULES = [
        ComplianceRule(
            rule_id="fca_001",
            framework="FCA",
            title="Market Abuse",
            description="MIFID2 - Insider dealing and market manipulation",
            violation_pattern="Trading on price-sensitive information",
            remediation="Position closure and regulatory reporting",
            severity="critical",
        ),
        ComplianceRule(
            rule_id="fca_002",
            framework="FCA",
            title="Communication Records",
            description="COBS - Retention of client communications",
            violation_pattern="Email/chat communications not archived for 5 years",
            remediation="Document retention policy implementation",
            severity="high",
        ),
        ComplianceRule(
            rule_id="fca_003",
            framework="FCA",
            title="Client Money Handling",
            description="CASS - Client assets segregation",
            violation_pattern="Mixed client and firm money in same account",
            remediation="Segregated account setup and reconciliation",
            severity="critical",
        ),
        ComplianceRule(
            rule_id="fca_004",
            framework="FCA",
            title="Suitability Assessment",
            description="COBS - Suitability of investment recommendations",
            violation_pattern="Unsuitable product recommendation to retail client",
            remediation="Investment review and compensation assessment",
            severity="high",
        ),
        ComplianceRule(
            rule_id="fca_005",
            framework="FCA",
            title="Conflicts of Interest",
            description="COBS - Management of conflicts",
            violation_pattern="Undisclosed conflict affecting recommendation",
            remediation="Conflict disclosure and client notification",
            severity="high",
        ),
    ]

    @classmethod
    def get_rules(cls) -> List[ComplianceRule]:
        return cls.RULES


class FINRARules:
    """FINRA compliance rules."""

    RULES = [
        ComplianceRule(
            rule_id="finra_001",
            framework="FINRA",
            title="Unsuitable Recommendations",
            description="Rule 2111 - Suitability of recommendations",
            violation_pattern="High-risk product sold to risk-averse client",
            remediation="Suitability analysis and potential compensation",
            severity="high",
        ),
        ComplianceRule(
            rule_id="finra_002",
            framework="FINRA",
            title="Communication Standards",
            description="Rule 4512 - Communication with customers",
            violation_pattern="Misleading claims in marketing materials",
            remediation="Material revision and compliance review",
            severity="high",
        ),
        ComplianceRule(
            rule_id="finra_003",
            framework="FINRA",
            title="Supervision Failures",
            description="Rule 4530 - Supervision and compliance",
            violation_pattern="No documented review of registered rep activity",
            remediation="Supervision procedures implementation",
            severity="high",
        ),
        ComplianceRule(
            rule_id="finra_004",
            framework="FINRA",
            title="Excessive Trading",
            description="Rule 4513 - Churning",
            violation_pattern="High transaction frequency without client benefit",
            remediation="Account review and potential compensation",
            severity="high",
        ),
        ComplianceRule(
            rule_id="finra_005",
            framework="FINRA",
            title="Best Execution",
            description="Rule 5310 - Best execution obligation",
            violation_pattern="Execution at significantly worse price than available",
            remediation="Execution review and price improvement analysis",
            severity="medium",
        ),
    ]

    @classmethod
    def get_rules(cls) -> List[ComplianceRule]:
        return cls.RULES


class OFACRules:
    """OFAC compliance rules."""

    RULES = [
        ComplianceRule(
            rule_id="ofac_001",
            framework="OFAC",
            title="Sanctions Program Violations",
            description="Transaction with sanctioned individual/entity",
            violation_pattern="Transaction partner on SDNL or related lists",
            remediation="Immediate transaction blocking and reporting",
            severity="critical",
        ),
        ComplianceRule(
            rule_id="ofac_002",
            framework="OFAC",
            title="IEEPA Violation",
            description="International Emergency Economic Powers Act",
            violation_pattern="Provision of goods/services to sanctioned country",
            remediation="Transaction termination and OFAC reporting",
            severity="critical",
        ),
        ComplianceRule(
            rule_id="ofac_003",
            framework="OFAC",
            title="AML/KYC Failure",
            description="Know Your Customer - Customer Due Diligence",
            violation_pattern="Account opened without proper KYC documentation",
            remediation="Enhanced due diligence and account closure",
            severity="high",
        ),
        ComplianceRule(
            rule_id="ofac_004",
            framework="OFAC",
            title="Sanctions List Screening",
            description="Failure to screen transactions against OFAC lists",
            violation_pattern="Transaction processed without SDN list check",
            remediation="Screening system implementation and retraining",
            severity="critical",
        ),
        ComplianceRule(
            rule_id="ofac_005",
            framework="OFAC",
            title="Beneficial Ownership Verification",
            description="Failure to identify ultimate beneficial owners",
            violation_pattern="Shell company account without UBO verification",
            remediation="Enhanced KYC and ultimate ownership documentation",
            severity="high",
        ),
    ]

    @classmethod
    def get_rules(cls) -> List[ComplianceRule]:
        return cls.RULES


class ComplianceRuleEngine:
    """Centralized compliance rule engine."""

    def __init__(self):
        """Initialize rule engine."""
        self.rules: Dict[str, ComplianceRule] = {}
        self._load_all_rules()

    def _load_all_rules(self) -> None:
        """Load all rules from all frameworks."""
        for rule in SECRules.get_rules():
            self.rules[rule.rule_id] = rule
        for rule in FCARules.get_rules():
            self.rules[rule.rule_id] = rule
        for rule in FINRARules.get_rules():
            self.rules[rule.rule_id] = rule
        for rule in OFACRules.get_rules():
            self.rules[rule.rule_id] = rule

    def get_rule(self, rule_id: str) -> Optional[ComplianceRule]:
        """Get rule by ID."""
        return self.rules.get(rule_id)

    def get_rules_by_framework(self, framework: str) -> List[ComplianceRule]:
        """Get all rules for a framework."""
        return [r for r in self.rules.values() if r.framework == framework]

    def get_rules_by_severity(self, severity: str) -> List[ComplianceRule]:
        """Get rules by severity."""
        return [r for r in self.rules.values() if r.severity == severity]

    def check_violation_pattern(
        self,
        transaction_data: Dict[str, Any],
        framework: str,
    ) -> List[Dict[str, Any]]:
        """Check if transaction matches any violation patterns."""
        violations = []
        rules = self.get_rules_by_framework(framework)

        for rule in rules:
            # Simple pattern matching (can be enhanced with ML)
            if self._pattern_matches(rule, transaction_data):
                violations.append(
                    {
                        "rule_id": rule.rule_id,
                        "title": rule.title,
                        "description": rule.description,
                        "severity": rule.severity,
                        "remediation": rule.remediation,
                    }
                )

        return violations

    def _pattern_matches(
        self, rule: ComplianceRule, transaction_data: Dict[str, Any]
    ) -> bool:
        """Simple pattern matching logic."""
        # This is a placeholder - real system would use ML/advanced matching
        rule_id = rule.rule_id

        # SEC patterns
        if rule_id == "sec_001":
            # Check for officer/director trading before announcement
            is_officer = transaction_data.get("is_officer", False)
            has_insider_info = transaction_data.get("has_insider_info", False)
            return is_officer and has_insider_info

        # FCA patterns
        elif rule_id == "fca_001":
            # Check for trading on price-sensitive info
            has_material_info = transaction_data.get("has_material_info", False)
            return has_material_info

        # OFAC patterns
        elif rule_id == "ofac_001":
            # Check against sanctions list
            is_sanctioned = transaction_data.get("is_sanctioned", False)
            return is_sanctioned

        # Default: no match
        return False

    def get_all_rules(self) -> List[ComplianceRule]:
        """Get all rules."""
        return list(self.rules.values())
