#!/usr/bin/env python3
"""Debug LLM scenario processing."""

import asyncio
import os
from dotenv import load_dotenv

# Load environment
load_dotenv()

from scenarios.compliance_scenarios import ComplianceScenarios
from src.main import initialize_system, shutdown_system
from src.utils.data_models import Transaction

async def debug_scenario():
    """Debug a single scenario."""
    print("=" * 80)
    print("DEBUGGING SCENARIO 001: INSIDER TRADING")
    print("=" * 80)
    
    # Initialize system
    system = await initialize_system()
    
    # Get scenario data
    scenario_func = ComplianceScenarios.scenario_001_insider_trading
    transaction = scenario_func()
    
    print(f"\nTransaction Details:")
    print(f"  ID: {transaction.transaction_id}")
    print(f"  Amount: ${transaction.amount:,.0f}")
    print(f"  Type: {transaction.transaction_type}")
    print(f"  Metadata: {transaction.metadata}")
    
    # Process transaction
    print(f"\nProcessing transaction...")
    await system.process_transaction(transaction)
    
    # Allow processing time
    await asyncio.sleep(2)
    
    # Check findings in transaction monitor
    print(f"\nTransaction Monitor State:")
    print(f"  Transactions processed: {len(system.transaction_monitor.transaction_history)}")
    
    # Check findings in report generator
    print(f"\nReport Generator State:")
    print(f"  Findings received: {len(system.report_generator.findings_received)}")
    if system.report_generator.findings_received:
        for finding_id, finding in system.report_generator.findings_received.items():
            print(f"    - {finding_id}: {finding.title}")
    
    # Generate reports
    print(f"\nGenerating reports...")
    await system.generate_reports()
    await asyncio.sleep(1)
    
    # Check again
    print(f"\nAfter report generation:")
    print(f"  Report Generator findings: {len(system.report_generator.findings_received)}")
    
    # Get reports
    reports = await system.get_reports()
    print(f"\nReports generated: {len(reports)}")
    if reports:
        for report in reports:
            print(f"  - {report.report_id}: {len(report.findings)} findings")
            if report.findings:
                for finding in report.findings[:3]:
                    print(f"      * {finding.title}")
    
    # Shutdown
    await shutdown_system(system)

if __name__ == "__main__":
    asyncio.run(debug_scenario())
