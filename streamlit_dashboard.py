#!/usr/bin/env python3
"""
Compliance Monitoring System - Streamlit Dashboard
Interactive web UI for viewing compliance reports and findings.
"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Optional

import streamlit as st
from dotenv import load_dotenv

# Load environment
load_dotenv()

from src.main import initialize_system, shutdown_system
from scenarios.compliance_scenarios import ComplianceScenarios
from src.utils.data_models import RiskLevel, ComplianceFramework


# Configure Streamlit page
st.set_page_config(
    page_title="Compliance Monitoring Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    .risk-critical {
        color: #d32f2f;
        font-weight: bold;
    }
    .risk-high {
        color: #f57c00;
        font-weight: bold;
    }
    .risk-medium {
        color: #fbc02d;
        font-weight: bold;
    }
    .risk-low {
        color: #388e3c;
        font-weight: bold;
    }
    </style>
    """, unsafe_allow_html=True)


@st.cache_resource
def get_system():
    """Initialize system once per session."""
    return asyncio.run(initialize_system())


def render_risk_badge(risk_level: str) -> str:
    """Render risk level as colored badge."""
    colors = {
        "CRITICAL": "🔴",
        "HIGH": "🟠",
        "MEDIUM": "🟡",
        "LOW": "🟢",
    }
    return f"{colors.get(risk_level, '◼')} {risk_level}"


def render_framework_badge(framework: str) -> str:
    """Render framework as badge."""
    emojis = {
        "SEC": "📈",
        "FCA": "🇬🇧",
        "FINRA": "💼",
        "OFAC": "⚠️",
    }
    return f"{emojis.get(framework, '📋')} {framework}"


async def load_sample_data(system):
    """Load sample compliance scenarios."""
    scenarios = [
        (ComplianceScenarios.scenario_001_insider_trading(), "Insider Trading"),
        (ComplianceScenarios.scenario_004_ofac_sanctions(), "OFAC Sanctions"),
        (ComplianceScenarios.scenario_006_unsuitable_recommendation(), "Unsuitable Advice"),
        (ComplianceScenarios.scenario_005_structuring(), "Structuring"),
        (ComplianceScenarios.scenario_009_market_manipulation(), "Market Manipulation"),
    ]
    
    st.info("📥 Loading sample compliance scenarios...")
    progress_bar = st.progress(0)
    
    for i, (scenario_data, scenario_name) in enumerate(scenarios):
        progress_bar.progress((i + 1) / len(scenarios))
        
        # Handle list of transactions (like scenario 005)
        if isinstance(scenario_data, list):
            for item in scenario_data:
                if hasattr(item, 'transaction_id'):
                    await system.process_transaction(item)
                elif hasattr(item, 'communication_id'):
                    await system.process_communication(item)
                elif hasattr(item, 'update_id'):
                    await system.process_regulatory_update(item)
        else:
            if hasattr(scenario_data, 'transaction_id'):
                await system.process_transaction(scenario_data)
            elif hasattr(scenario_data, 'communication_id'):
                await system.process_communication(scenario_data)
            elif hasattr(scenario_data, 'update_id'):
                await system.process_regulatory_update(scenario_data)
        
        await asyncio.sleep(0.3)
    
    # Generate reports
    st.info("📊 Generating compliance reports...")
    await system.generate_reports()
    st.success("✅ Reports generated successfully!")


def main():
    """Main Streamlit application."""
    
    # Sidebar
    st.sidebar.title("⚙️ Dashboard Controls")
    
    # Initialize system
    system = get_system()
    
    # Main title
    st.title("📊 Compliance Monitoring Dashboard")
    st.markdown("Real-time compliance monitoring with LLM-powered analysis")
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Reports", "🔍 Findings", "📋 Details", "⚙️ System"])
    
    with tab1:
        st.header("Compliance Reports")
        
        # Load data button
        col1, col2 = st.columns([1, 3])
        with col1:
            if st.button("📥 Load Sample Data"):
                asyncio.run(load_sample_data(system))
        
        # Check if reports exist
        if system.report_generator.generated_reports:
            
            # Report selector
            report_ids = list(system.report_generator.generated_reports.keys())
            selected_report_id = st.selectbox("Select Report", report_ids)
            
            report = system.report_generator.generated_reports[selected_report_id]
            
            # Executive Summary
            st.subheader("📋 Executive Summary")
            if isinstance(report.status_summary, dict):
                exec_summary = report.status_summary.get("executive_summary", "")
                if exec_summary:
                    st.info(exec_summary)
            
            # Key Metrics
            st.subheader("📊 Report Metrics")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Findings", report.total_findings, delta=None)
            with col2:
                st.metric("Critical", report.critical_findings, delta=None)
            with col3:
                st.metric("High Risk", report.high_findings, delta=None)
            with col4:
                st.metric("Escalations", report.escalations_required, delta=None)
            
            # Period Information
            st.subheader("📅 Report Period")
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Start:** {report.period_start.strftime('%Y-%m-%d %H:%M:%S')}")
            with col2:
                st.write(f"**End:** {report.period_end.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Frameworks Covered
            st.subheader("🏛️ Regulatory Frameworks")
            frameworks_col = st.columns(len(report.frameworks) or 1)
            for i, framework in enumerate(report.frameworks):
                with frameworks_col[i]:
                    st.write(f"{render_framework_badge(framework.value)}")
            
            # Recommendations
            st.subheader("💡 LLM-Generated Recommendations")
            if report.recommendations:
                for i, rec in enumerate(report.recommendations, 1):
                    st.write(f"{i}. {rec}")
            else:
                st.info("No recommendations at this time")
            
            # Agent Summaries
            st.subheader("👥 Agent Analysis Summary")
            if report.agent_summaries:
                for agent_name, summary in report.agent_summaries.items():
                    with st.expander(f"📊 {agent_name.replace('_', ' ').title()}"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Total Findings:** {summary['total_findings']}")
                            st.write(f"**Average Confidence:** {summary.get('avg_confidence', 0):.2%}")
                        with col2:
                            risk_dist = summary.get('risk_distribution', {})
                            st.write(f"**Risk Distribution:**")
                            for risk_level, count in risk_dist.items():
                                st.write(f"  - {risk_level.upper()}: {count}")
            
            # Overall Status
            st.subheader("🎯 Overall Status")
            if isinstance(report.status_summary, dict):
                col1, col2 = st.columns(2)
                with col1:
                    status_text = report.status_summary.get("compliance_status", "UNKNOWN")
                    status_color = "🟢" if status_text == "COMPLIANT" else "🔴"
                    st.write(f"**Compliance Status:** {status_color} {status_text}")
                with col2:
                    overall_risk = report.status_summary.get("overall_risk_level", "UNKNOWN")
                    st.write(f"**Overall Risk Level:** {render_risk_badge(overall_risk)}")
        else:
            st.info("👈 Click 'Load Sample Data' to generate compliance reports")
    
    with tab2:
        st.header("Detailed Findings")
        
        if system.report_generator.findings_received:
            # Filter options
            col1, col2, col3 = st.columns(3)
            
            with col1:
                risk_filter = st.multiselect(
                    "Risk Level",
                    ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
                    default=["CRITICAL", "HIGH", "MEDIUM"]
                )
            
            with col2:
                framework_filter = st.multiselect(
                    "Framework",
                    ["SEC", "FCA", "FINRA", "OFAC"],
                    default=["SEC", "FCA", "FINRA", "OFAC"]
                )
            
            with col3:
                agent_filter = st.multiselect(
                    "Agent",
                    ["transaction_monitor", "communication_scanner", "regulatory_tracker"],
                    default=["transaction_monitor", "communication_scanner"]
                )
            
            # Display findings
            st.subheader(f"Found {len(system.report_generator.findings_received)} Findings")
            
            for finding_id, finding in system.report_generator.findings_received.items():
                # Apply filters
                if finding.risk_level.name not in risk_filter:
                    continue
                if finding.framework.value not in framework_filter:
                    continue
                if finding.agent_type.value not in agent_filter:
                    continue
                
                # Display finding
                with st.expander(f"{render_risk_badge(finding.risk_level.name)} {finding.title}"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.write(f"**Framework:** {render_framework_badge(finding.framework.value)}")
                        st.write(f"**Risk Level:** {render_risk_badge(finding.risk_level.name)}")
                    
                    with col2:
                        st.write(f"**Agent:** {finding.agent_type.value}")
                        st.write(f"**Confidence:** {finding.confidence_score:.2%}")
                    
                    with col3:
                        st.write(f"**Timestamp:** {finding.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                        st.write(f"**ID:** {finding.finding_id[:8]}...")
                    
                    st.write(f"**Description:** {finding.description}")
                    
                    if finding.recommended_action:
                        st.write(f"**Recommended Action:** {finding.recommended_action}")
                    
                    if finding.evidence:
                        st.write("**Evidence:**")
                        st.json(finding.evidence)
        else:
            st.info("No findings yet. Load sample data first.")
    
    with tab3:
        st.header("Report Details")
        
        if system.report_generator.generated_reports:
            report_ids = list(system.report_generator.generated_reports.keys())
            selected_report_id = st.selectbox("Select Report for Details", report_ids, key="details_select")
            
            report = system.report_generator.generated_reports[selected_report_id]
            
            # Display full report data as JSON
            st.subheader("Raw Report Data")
            report_dict = {
                "report_id": report.report_id,
                "period_start": report.period_start.isoformat(),
                "period_end": report.period_end.isoformat(),
                "total_findings": report.total_findings,
                "critical_findings": report.critical_findings,
                "high_findings": report.high_findings,
                "escalations_required": report.escalations_required,
                "frameworks": [f.value for f in report.frameworks],
                "recommendations": report.recommendations,
                "status_summary": report.status_summary,
                "agent_summaries": report.agent_summaries,
            }
            
            st.json(report_dict)
            
            # Export option
            st.subheader("📥 Export Report")
            if st.button("Download as JSON"):
                json_str = json.dumps(report_dict, indent=2, default=str)
                st.download_button(
                    label="Click to Download",
                    data=json_str,
                    file_name=f"compliance_report_{report.report_id[:8]}.json",
                    mime="application/json",
                )
        else:
            st.info("No reports available yet.")
    
    with tab4:
        st.header("System Status")
        
        # System metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Reports Generated", len(system.report_generator.generated_reports))
        with col2:
            st.metric("Total Findings", len(system.report_generator.findings_received))
        with col3:
            st.metric("System Active", "✅ Yes" if system else "❌ No")
        
        # Agent Status
        st.subheader("Agent Status")
        agents = {
            "Transaction Monitor": system.transaction_monitor,
            "Communication Scanner": system.communication_scanner,
            "Regulatory Tracker": system.regulatory_tracker,
            "Report Generator": system.report_generator,
        }
        
        for agent_name, agent in agents.items():
            col1, col2, col3 = st.columns(3)
            with col1:
                st.write(f"**{agent_name}**")
            with col2:
                status = "🟢 Running" if agent.is_running else "🔴 Stopped"
                st.write(status)
            with col3:
                st.write(f"Last Exec: {agent.last_execution.strftime('%H:%M:%S') if agent.last_execution else 'Never'}")
        
        # Message Bus Status
        st.subheader("Message Bus")
        msg_bus_info = {
            "Total Messages": "Monitored",
            "Correlation IDs": "Enabled",
            "Priority Queues": "4 (CRITICAL, HIGH, NORMAL, LOW)",
        }
        for key, value in msg_bus_info.items():
            st.write(f"**{key}:** {value}")


if __name__ == "__main__":
    main()
