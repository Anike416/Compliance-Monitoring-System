"""
Integration tests for the multi-agent compliance system.
Validates all 20 real-world compliance scenarios.
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

# Add parent directory to path to import scenarios module
sys.path.insert(0, str(Path(__file__).parent.parent))

from scenarios.compliance_scenarios import ComplianceScenarios
from src.main import ComplianceMonitoringSystem, initialize_system, shutdown_system
from src.utils.data_models import (
    Communication,
    ComplianceFramework,
    RegulatoryUpdate,
    RiskLevel,
    Transaction,
)


class ComplianceSystemTester:
    """Test harness for compliance monitoring system."""

    def __init__(self):
        """Initialize tester."""
        self.system: ComplianceMonitoringSystem = None
        self.test_results: List[Dict] = []

    async def setup(self) -> None:
        """Setup test system."""
        self.system = await initialize_system()

    async def teardown(self) -> None:
        """Teardown test system."""
        if self.system:
            await shutdown_system(self.system)

    async def run_all_scenarios(self) -> Dict:
        """Run all 20 compliance scenarios."""
        await self.setup()

        scenarios = ComplianceScenarios.get_all_scenarios()
        results = {
            "total_scenarios": len(scenarios),
            "passed": 0,
            "failed": 0,
            "details": [],
        }

        for scenario_id, scenario_func in scenarios.items():
            print(f"\nRunning Scenario {scenario_id}...")
            result = await self._run_scenario(scenario_id, scenario_func)
            results["details"].append(result)

            if result["passed"]:
                results["passed"] += 1
            else:
                results["failed"] += 1

        # Print summary
        await self._print_summary(results)

        await self.teardown()
        return results

    async def _run_scenario(self, scenario_id: str, scenario_func) -> Dict:
        """Run a single scenario."""
        try:
            scenario_data = scenario_func()

            # Process based on type
            if isinstance(scenario_data, Transaction):
                if isinstance(scenario_data, list):
                    # Multiple transactions (structuring scenario)
                    for txn in scenario_data:
                        await self.system.process_transaction(txn)
                else:
                    await self.system.process_transaction(scenario_data)
                    await asyncio.sleep(0.5)  # Allow processing time

            elif isinstance(scenario_data, Communication):
                await self.system.process_communication(scenario_data)
                await asyncio.sleep(0.5)

            elif isinstance(scenario_data, RegulatoryUpdate):
                await self.system.process_regulatory_update(scenario_data)
                await asyncio.sleep(0.5)

            elif isinstance(scenario_data, list):
                # Multiple transactions
                for item in scenario_data:
                    if isinstance(item, Transaction):
                        await self.system.process_transaction(item)
                    await asyncio.sleep(0.3)

            # Generate reports to trigger finding aggregation
            await self.system.generate_reports()
            await asyncio.sleep(0.5)

            # Check for findings
            findings_count = len(self.system.report_generator.findings_received)

            return {
                "scenario_id": scenario_id,
                "scenario_name": scenario_func.__doc__ or "Scenario",
                "passed": findings_count > 0,
                "findings_generated": findings_count,
                "timestamp": datetime.utcnow().isoformat(),
                "error": None,
            }

        except Exception as e:
            return {
                "scenario_id": scenario_id,
                "scenario_name": scenario_func.__doc__ or "Scenario",
                "passed": False,
                "findings_generated": 0,
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e),
            }

    async def _print_summary(self, results: Dict) -> None:
        """Print test summary."""
        print("\n" + "=" * 80)
        print("COMPLIANCE SYSTEM TEST SUMMARY")
        print("=" * 80)
        print(
            f"\nTotal Scenarios: {results['total_scenarios']}"
        )
        print(f"Passed: {results['passed']}")
        print(f"Failed: {results['failed']}")
        print(f"Success Rate: {results['passed']/results['total_scenarios']*100:.1f}%")

        print("\n" + "-" * 80)
        print("DETAILED RESULTS")
        print("-" * 80)

        for detail in results["details"]:
            status = "✓ PASS" if detail["passed"] else "✗ FAIL"
            print(
                f"\n{status} | Scenario {detail['scenario_id']}: {detail['scenario_name']}"
            )
            print(f"     Findings: {detail['findings_generated']}")
            if detail["error"]:
                print(f"     Error: {detail['error']}")

    async def test_inter_agent_communication(self) -> bool:
        """Test inter-agent communication protocol."""
        await self.setup()

        # Publish a test message
        message_id = await self.system.message_bus.broadcast(
            sender="test_agent",
            message_type="test_finding",
            content={"test": True},
        )

        # Verify message in history
        history = await self.system.message_bus.get_message_history(
            message_type="test_finding"
        )

        result = len(history) > 0

        await self.teardown()
        return result

    async def test_conflict_resolution(self) -> bool:
        """Test conflict resolution mechanism."""
        await self.setup()

        # Create a test conflict
        from src.utils.data_models import Conflict

        conflict = Conflict(
            agents_involved=["Agent1", "Agent2"],
            subject="Risk Assessment",
            positions={
                "Agent1": {
                    "recommended_action": "APPROVE",
                    "risk_level": "LOW",
                    "confidence_score": 0.8,
                },
                "Agent2": {
                    "recommended_action": "REJECT",
                    "risk_level": "HIGH",
                    "confidence_score": 0.7,
                },
            },
        )

        # Resolve conflict
        result = await self.system.conflict_resolver.resolve(conflict)

        resolved = result is not None and result.final_decision is not None

        await self.teardown()
        return resolved

    async def test_escalation_workflow(self) -> bool:
        """Test human-in-the-loop escalation."""
        await self.setup()

        # Create an escalation
        escalation_id = await self.system.escalation_workflow.create_escalation(
            finding_id="test_finding_001",
            agent_type="TRANSACTION_MONITOR",
            risk_level=RiskLevel.HIGH,
            reason="Test escalation",
            data={"test": True},
        )

        # Check status
        status = await self.system.escalation_workflow.get_escalation_status(
            escalation_id
        )

        result = status is not None and status["escalation_id"] == escalation_id

        await self.teardown()
        return result

    async def test_audit_logging(self) -> bool:
        """Test audit-grade observability."""
        await self.setup()

        # Create some audit events
        self.system.audit_logger.log_event(
            event_type="test_event",
            actor="test_actor",
            action="test_action",
        )

        # Retrieve statistics
        stats = self.system.audit_logger.get_statistics()

        result = stats is not None and stats.get("total_events", 0) > 0

        await self.teardown()
        return result

    async def test_system_health(self) -> bool:
        """Test system health check."""
        await self.setup()

        health = await self.system.health_check()

        await self.teardown()
        return health

    async def run_all_integration_tests(self) -> Dict:
        """Run all integration tests."""
        tests = {
            "inter_agent_communication": self.test_inter_agent_communication,
            "conflict_resolution": self.test_conflict_resolution,
            "escalation_workflow": self.test_escalation_workflow,
            "audit_logging": self.test_audit_logging,
            "system_health": self.test_system_health,
        }

        results = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_tests": len(tests),
            "passed": 0,
            "failed": 0,
            "details": {},
        }

        for test_name, test_func in tests.items():
            print(f"Running integration test: {test_name}...")
            try:
                passed = await test_func()
                results["details"][test_name] = {
                    "passed": passed,
                    "error": None,
                }
                if passed:
                    results["passed"] += 1
                else:
                    results["failed"] += 1
            except Exception as e:
                results["details"][test_name] = {
                    "passed": False,
                    "error": str(e),
                }
                results["failed"] += 1

        return results


async def main():
    """Main test execution."""
    print("Starting Compliance Monitoring System Tests...\n")

    tester = ComplianceSystemTester()

    # Run scenario tests
    print("=" * 80)
    print("RUNNING COMPLIANCE SCENARIOS")
    print("=" * 80)
    scenario_results = await tester.run_all_scenarios()

    # Run integration tests
    print("\n" + "=" * 80)
    print("RUNNING INTEGRATION TESTS")
    print("=" * 80)
    integration_results = await tester.run_all_integration_tests()

    # Print integration test summary
    print("\n" + "=" * 80)
    print("INTEGRATION TEST SUMMARY")
    print("=" * 80)
    print(f"Total Tests: {integration_results['total_tests']}")
    print(f"Passed: {integration_results['passed']}")
    print(f"Failed: {integration_results['failed']}")

    for test_name, result in integration_results["details"].items():
        status = "✓" if result["passed"] else "✗"
        print(f"{status} {test_name}")
        if result["error"]:
            print(f"  Error: {result['error']}")

    # Overall result
    total_passed = scenario_results["passed"] + integration_results["passed"]
    total_tests = (
        scenario_results["total_scenarios"] + integration_results["total_tests"]
    )

    print("\n" + "=" * 80)
    print("OVERALL RESULTS")
    print("=" * 80)
    print(f"Total Tests Run: {total_tests}")
    print(f"Total Passed: {total_passed}")
    print(f"Total Failed: {scenario_results['failed'] + integration_results['failed']}")
    print(f"Success Rate: {total_passed/total_tests*100:.1f}%")

    return {
        "scenarios": scenario_results,
        "integration": integration_results,
        "overall_passed": total_passed,
        "overall_total": total_tests,
    }


if __name__ == "__main__":
    results = asyncio.run(main())
