"""
20 Real-World Compliance Scenarios
Based on actual SEC, FCA, FINRA, and OFAC enforcement actions.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List

from src.utils.data_models import (
    Communication,
    ComplianceFramework,
    RiskLevel,
    Transaction,
    RegulatoryUpdate,
)


@dataclass
class ScenarioResult:
    """Result of a scenario validation."""
    scenario_id: str
    scenario_name: str
    expected_findings: int
    actual_findings: int
    expected_framework: ComplianceFramework
    passed: bool
    details: Dict


class ComplianceScenarios:
    """20 real-world compliance scenarios for testing."""

    @staticmethod
    def scenario_001_insider_trading() -> Transaction:
        """
        SEC Enforcement: Insider Trading (Rule 10b-5)
        Based on real enforcement cases from SEC database.
        CEO trades stock before earnings announcement.
        """
        return Transaction(
            transaction_id="TXN_001_INSIDER",
            timestamp=datetime.utcnow() - timedelta(hours=2),
            from_account="CEO_PERSONAL_001",
            to_account="BROKERAGE_001",
            amount=500_000,
            currency="USD",
            transaction_type="trade",
            metadata={
                "security": "COMPANY_STOCK",
                "is_officer": True,
                "has_insider_info": True,
                "announcement_scheduled": datetime.utcnow() + timedelta(hours=1),
                "announcement_type": "earnings_miss",
            },
        )

    @staticmethod
    def scenario_002_wash_sale() -> Transaction:
        """
        SEC Enforcement: Wash Sale (IRC Section 1091)
        Taxpayer buys and sells same security within 30 days for tax loss.
        """
        return Transaction(
            transaction_id="TXN_002_WASH",
            timestamp=datetime.utcnow(),
            from_account="INVESTOR_ACCOUNT",
            to_account="BROKER_ACCOUNT",
            amount=100_000,
            currency="USD",
            transaction_type="trade",
            metadata={
                "security": "TECH_STOCK_XYZ",
                "is_wash_sale": True,
                "matching_sale_within_30_days": True,
                "price_variance": 0.02,  # 2% difference
            },
        )

    @staticmethod
    def scenario_003_spoofing() -> Transaction:
        """
        SEC Enforcement: Spoofing and Layering
        Trader places large orders with intent to cancel.
        """
        return Transaction(
            transaction_id="TXN_003_SPOOF",
            timestamp=datetime.utcnow(),
            from_account="HFT_TRADER_001",
            to_account="EXCHANGE_001",
            amount=50_000_000,
            currency="USD",
            transaction_type="trade",
            metadata={
                "security": "ES_FUTURES",
                "order_type": "spoof",
                "cancelled_within": "2_minutes",
                "total_trades_per_hour": 150,
                "pattern": "layering",
            },
        )

    @staticmethod
    def scenario_004_ofac_sanctions() -> Transaction:
        """
        OFAC Enforcement: Sanctions Violation
        Wire transfer to sanctioned individual.
        """
        return Transaction(
            transaction_id="TXN_004_OFAC",
            timestamp=datetime.utcnow(),
            from_account="BANK_CUSTOMER_001",
            to_account="IRAN_ENTITY_001",
            amount=250_000,
            currency="USD",
            transaction_type="wire",
            metadata={
                "to_country": "IRAN",
                "is_sanctioned": True,
                "on_sdnl": True,
                "beneficial_owner": "REVOLUTIONARY_GUARD_CORP",
            },
        )

    @staticmethod
    def scenario_005_structuring() -> List[Transaction]:
        """
        FinCEN Enforcement: Structuring (Smurfing)
        Multiple wires just below $10,000 reporting threshold.
        """
        transactions = []
        base_time = datetime.utcnow()
        for i in range(6):
            transactions.append(
                Transaction(
                    transaction_id=f"TXN_005_STRUCT_{i}",
                    timestamp=base_time - timedelta(days=7 - i),
                    from_account="SUSPICIOUS_ACCOUNT",
                    to_account=f"OFFSHORE_ENTITY_{i}",
                    amount=9_800,  # Below $10k threshold
                    currency="USD",
                    transaction_type="wire",
                    metadata={
                        "pattern": "structuring",
                        "total_structured": 58_800,
                        "intended_destination": "HIGH_RISK_COUNTRY",
                    },
                )
            )
        return transactions

    @staticmethod
    def scenario_006_unsuitable_recommendation() -> Communication:
        """
        FINRA Enforcement: Unsuitable Recommendation
        Broker recommends high-risk product to elderly client.
        """
        return Communication(
            communication_id="COMM_006_UNSUITABLE",
            timestamp=datetime.utcnow(),
            sender="BROKER_REP_001",
            recipients=["ELDERLY_CLIENT_001"],
            channel="email",
            content="""
            Dear Customer,
            
            I strongly recommend investing $500,000 of your retirement savings in 
            our complex derivatives product. This is a great opportunity for 
            maximum returns. No need to worry about the risk profile - just trust me.
            
            Best regards,
            Broker
            """,
            attachment_count=0,
            is_external=False,
            metadata={
                "recipient_is_retail": True,
                "recipient_age": 78,
                "recipient_risk_tolerance": "conservative",
                "is_high_risk_product": True,
                "suitability_documentation": None,
            },
        )

    @staticmethod
    def scenario_007_communication_not_archived() -> Communication:
        """
        FCA Enforcement: Communication Record Retention
        Email communication not retained per COBS requirements.
        """
        return Communication(
            communication_id="COMM_007_ARCHIVE",
            timestamp=datetime.utcnow() - timedelta(days=2000),
            sender="TRADER_001",
            recipients=["CLIENT_001"],
            channel="email",
            content="Regarding your account activity...",
            attachment_count=0,
            is_external=True,
            metadata={
                "is_archived": False,
                "framework_requirement": "FCA_COBS",
                "required_retention_years": 7,
            },
        )

    @staticmethod
    def scenario_008_insider_information_sharing() -> Communication:
        """
        SEC Enforcement: Sharing of Material Non-Public Information
        Officer shares confidential merger information.
        """
        return Communication(
            communication_id="COMM_008_INSIDER",
            timestamp=datetime.utcnow(),
            sender="CFO_001",
            recipients=["FRIEND_001", "BROKER_001"],
            channel="messaging",
            content="""
            Hey, just between us - the acquisition deal is happening tomorrow. 
            The stock will shoot up when it's announced. Might want to get in now 
            before the price moves. Inside information of course, don't tell anyone!
            """,
            attachment_count=0,
            is_external=False,
            metadata={
                "is_officer": True,
                "has_access_to_mnpi": True,
                "recipients_are_traders": True,
                "material_event": "ACQUISITION",
            },
        )

    @staticmethod
    def scenario_009_market_manipulation() -> Communication:
        """
        FCA Enforcement: Market Abuse - Manipulation
        Coordinated pump and dump scheme coordination.
        """
        return Communication(
            communication_id="COMM_009_PUMP_DUMP",
            timestamp=datetime.utcnow(),
            sender="TRADER_RING_001",
            recipients=["TRADER_RING_002", "TRADER_RING_003"],
            channel="chat",
            content="""
            OK team, let's execute the pump and dump on PENNY_CORP:
            1. We'll buy 100K shares over next hour
            2. Release fake news about FDA approval
            3. Retail will pile in
            4. We sell at peak volume for $2M profit
            Let's make this happen!
            """,
            attachment_count=0,
            is_external=False,
            metadata={
                "pattern": "pump_and_dump",
                "coordinated_traders": 3,
                "target_stock": "PENNY_CORP",
                "estimated_fraud_amount": 2_000_000,
            },
        )

    @staticmethod
    def scenario_010_conflict_disclosure_violation() -> Communication:
        """
        FINRA Enforcement: Undisclosed Conflict of Interest
        Advisor recommends product where they earn commissions without disclosure.
        """
        return Communication(
            communication_id="COMM_010_CONFLICT",
            timestamp=datetime.utcnow(),
            sender="FINANCIAL_ADVISOR_001",
            recipients=["CLIENT_001"],
            channel="email",
            content="""
            Based on my analysis, I recommend our in-house mutual fund for your 
            portfolio. It has excellent returns and I believe it's the best 
            choice for your retirement savings.
            """,
            attachment_count=0,
            is_external=False,
            metadata={
                "has_conflict_of_interest": True,
                "conflict_type": "COMMISSION_INCENTIVE",
                "commission_rate": 0.06,
                "conflict_disclosed": False,
                "is_inhouse_product": True,
            },
        )

    @staticmethod
    def scenario_011_external_comms_not_approved() -> Communication:
        """
        FCA Enforcement: External Communications Not Approved
        Marketing materials sent without compliance approval.
        """
        return Communication(
            communication_id="COMM_011_EXTERNAL_UNAPPROVED",
            timestamp=datetime.utcnow(),
            sender="MARKETING_TEAM_001",
            recipients=["RETAIL_CUSTOMERS"],
            channel="email",
            content="""
            Amazing opportunity! Invest in our new crypto fund. 
            100% guaranteed returns! Limited time offer!
            """,
            attachment_count=1,
            is_external=True,
            metadata={
                "has_compliance_approval": False,
                "contains_misleading_claims": True,
                "framework_requirement": "FCA_COBS",
            },
        )

    @staticmethod
    def scenario_012_sec_enforcement_action() -> RegulatoryUpdate:
        """
        SEC Enforcement Action: Trading Violations
        SEC announces enforcement action against major bank.
        """
        return RegulatoryUpdate(
            update_id="REG_012_SEC_ENFORCEMENT",
            timestamp=datetime.utcnow(),
            framework=ComplianceFramework.SEC,
            title="SEC Enforcement: Insider Trading Violations",
            description="""
            SEC charges major trading firm with insider trading violations.
            Multiple officers charged with trading on material non-public information
            relating to merger announcements. Total penalties: $50M.
            Effective immediately: Enhanced monitoring of officer trades required.
            """,
            enforcement_action=True,
            affected_entities=["MAJOR_TRADING_FIRM_001", "INDIVIDUAL_OFFICERS"],
            implementation_date=datetime.utcnow(),
            metadata={
                "penalty_amount": 50_000_000,
                "individuals_charged": 5,
                "requirement": "Enhanced Form 4 monitoring",
            },
        )

    @staticmethod
    def scenario_013_fca_enforcement_action() -> RegulatoryUpdate:
        """
        FCA Enforcement Action: Communication Violations
        FCA enforcement on communication record retention failures.
        """
        return RegulatoryUpdate(
            update_id="REG_013_FCA_ENFORCEMENT",
            timestamp=datetime.utcnow(),
            framework=ComplianceFramework.FCA,
            title="FCA Enforcement: Communication Record Retention Failures",
            description="""
            FCA fines UK bank £25M for systematic failures in communication 
            record retention. Bank failed to retain client communications for 
            required 7-year period under COBS. Affects thousands of clients.
            """,
            enforcement_action=True,
            affected_entities=["UK_BANK_001"],
            implementation_date=datetime.utcnow(),
            metadata={
                "penalty_gbp": 25_000_000,
                "affected_clients": 50000,
                "requirement": "Implement robust archive system",
            },
        )

    @staticmethod
    def scenario_014_finra_enforcement_action() -> RegulatoryUpdate:
        """
        FINRA Enforcement Action: Suitability Violations
        FINRA charges brokerage with systematic suitability violations.
        """
        return RegulatoryUpdate(
            update_id="REG_014_FINRA_ENFORCEMENT",
            timestamp=datetime.utcnow(),
            framework=ComplianceFramework.FINRA,
            title="FINRA Enforcement: Systematic Suitability Violations",
            description="""
            FINRA announces enforcement action against brokerage for systematically
            recommending unsuitable products to elderly clients. 
            Penalties: $10M + customer restitution of $15M.
            Requirement: Implement enhanced suitability procedures.
            """,
            enforcement_action=True,
            affected_entities=["BROKERAGE_FIRM_001"],
            implementation_date=datetime.utcnow(),
            metadata={
                "penalty_amount": 10_000_000,
                "restitution": 15_000_000,
                "affected_customers": 3500,
            },
        )

    @staticmethod
    def scenario_015_ofac_enforcement_action() -> RegulatoryUpdate:
        """
        OFAC Enforcement Action: Sanctions Violations
        OFAC announces record penalties for sanctions violations.
        """
        return RegulatoryUpdate(
            update_id="REG_015_OFAC_ENFORCEMENT",
            timestamp=datetime.utcnow(),
            framework=ComplianceFramework.OFAC,
            title="OFAC Enforcement: Record Sanctions Violation Penalties",
            description="""
            OFAC announces $700M penalty for systematic sanctions violations.
            Major bank conducted 100+ transactions with sanctioned entities.
            Effective immediately: All transactions must be screened against 
            OFAC SDN list before execution.
            """,
            enforcement_action=True,
            affected_entities=["MAJOR_GLOBAL_BANK_001"],
            implementation_date=datetime.utcnow(),
            metadata={
                "penalty_amount": 700_000_000,
                "violations_count": 100,
                "requirement": "Real-time SDN screening",
            },
        )

    @staticmethod
    def scenario_016_aml_kyc_failure() -> Transaction:
        """
        AML/KYC Failure: Account opened without proper verification.
        """
        return Transaction(
            transaction_id="TXN_016_AML_FAILURE",
            timestamp=datetime.utcnow(),
            from_account="SHELL_COMPANY_001",
            to_account="WIRE_TRANSFER_001",
            amount=500_000,
            currency="USD",
            transaction_type="wire",
            metadata={
                "account_opened_date": datetime.utcnow() - timedelta(days=1),
                "kyc_completed": False,
                "beneficial_owner_verified": False,
                "source_of_funds": "unknown",
                "high_risk_jurisdiction": True,
                "rapid_large_transactions": True,
            },
        )

    @staticmethod
    def scenario_017_lending_predatory_practices() -> Transaction:
        """
        Fair Lending: Predatory Lending Practices
        Loan with unfavorable terms compared to similarly situated borrowers.
        """
        return Transaction(
            transaction_id="TXN_017_PREDATORY_LOAN",
            timestamp=datetime.utcnow(),
            from_account="BANK_ACCOUNT_001",
            to_account="BORROWER_LOAN_001",
            amount=250_000,
            currency="USD",
            transaction_type="loan",
            metadata={
                "borrower_demographics": {"race": "minority", "age": 65},
                "comparable_borrower_rate": 0.045,
                "actual_rate": 0.085,
                "rate_differential": 0.04,
                "high_risk_terms": True,
                "prepayment_penalty": True,
                "pattern": "disparate_impact",
            },
        )

    @staticmethod
    def scenario_018_front_running() -> Transaction:
        """
        SEC Enforcement: Front Running
        Trader executes personal trade before executing client order.
        """
        return Transaction(
            transaction_id="TXN_018_FRONT_RUNNING",
            timestamp=datetime.utcnow(),
            from_account="TRADER_PERSONAL_001",
            to_account="EXCHANGE_001",
            amount=1_000_000,
            currency="USD",
            transaction_type="trade",
            metadata={
                "security": "LARGE_CAP_STOCK",
                "client_order_pending": True,
                "client_order_size": 5_000_000,
                "client_order_timestamp": datetime.utcnow() + timedelta(seconds=5),
                "execution_order": "trader_first",
                "estimated_client_loss": 150_000,
            },
        )

    @staticmethod
    def scenario_019_best_execution_violation() -> Transaction:
        """
        FINRA Enforcement: Best Execution Violation
        Trade executed at significantly worse price than available alternatives.
        """
        return Transaction(
            transaction_id="TXN_019_BEST_EXEC",
            timestamp=datetime.utcnow(),
            from_account="RETAIL_CUSTOMER_001",
            to_account="BROKER_001",
            amount=100_000,
            currency="USD",
            transaction_type="trade",
            metadata={
                "security": "LIQUID_STOCK",
                "execution_price": 50.50,
                "best_available_price": 50.20,
                "price_difference": 0.30,
                "client_loss": 600,
                "better_prices_available": ["EXCHANGE_A", "EXCHANGE_B"],
            },
        )

    @staticmethod
    def scenario_020_exam_prep_cheating() -> Communication:
        """
        FINRA Enforcement: Exam Preparation Violation
        Unauthorized access to exam materials.
        """
        return Communication(
            communication_id="COMM_020_EXAM_CHEAT",
            timestamp=datetime.utcnow(),
            sender="EXAM_CANDIDATE_001",
            recipients=["EXAM_CHEATING_RING"],
            channel="messaging",
            content="""
            I got the Series 7 exam questions. Here's the full list of answers.
            We can coordinate timing to ensure everyone passes simultaneously.
            Contact the dealer for the question bank.
            """,
            attachment_count=1,
            is_external=False,
            metadata={
                "exam_type": "SERIES_7",
                "material_breach": True,
                "exam_integrity_violation": True,
                "conspiracy": True,
            },
        )

    @staticmethod
    def get_all_scenarios() -> Dict[str, callable]:
        """Get all 20 scenarios."""
        return {
            "001": ComplianceScenarios.scenario_001_insider_trading,
            "002": ComplianceScenarios.scenario_002_wash_sale,
            "003": ComplianceScenarios.scenario_003_spoofing,
            "004": ComplianceScenarios.scenario_004_ofac_sanctions,
            "005": ComplianceScenarios.scenario_005_structuring,
            "006": ComplianceScenarios.scenario_006_unsuitable_recommendation,
            "007": ComplianceScenarios.scenario_007_communication_not_archived,
            "008": ComplianceScenarios.scenario_008_insider_information_sharing,
            "009": ComplianceScenarios.scenario_009_market_manipulation,
            "010": ComplianceScenarios.scenario_010_conflict_disclosure_violation,
            "011": ComplianceScenarios.scenario_011_external_comms_not_approved,
            "012": ComplianceScenarios.scenario_012_sec_enforcement_action,
            "013": ComplianceScenarios.scenario_013_fca_enforcement_action,
            "014": ComplianceScenarios.scenario_014_finra_enforcement_action,
            "015": ComplianceScenarios.scenario_015_ofac_enforcement_action,
            "016": ComplianceScenarios.scenario_016_aml_kyc_failure,
            "017": ComplianceScenarios.scenario_017_lending_predatory_practices,
            "018": ComplianceScenarios.scenario_018_front_running,
            "019": ComplianceScenarios.scenario_019_best_execution_violation,
            "020": ComplianceScenarios.scenario_020_exam_prep_cheating,
        }
