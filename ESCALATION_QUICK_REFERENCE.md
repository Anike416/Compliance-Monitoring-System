# Escalation Quick Reference Guide

## When Escalations Are Created

### **Automatic Escalation Triggers**

| Rule | Condition | Assignment | Example |
|------|-----------|------------|---------|
| **CRITICAL_RISK** | `risk_level == CRITICAL` | Chief Compliance Officer | Insider trading by executive |
| **HIGH_REGULATORY** | `risk_level == HIGH AND framework IN [SEC, FCA, FINRA, OFAC]` | Compliance Officer | Market manipulation detected |
| **OFAC_VIOLATION** | `framework == OFAC` | OFAC Officer | Transaction to sanctioned country |

### **Integration Triggers**

| Source | When | Action |
|--------|------|--------|
| **ReportGenerator** | Daily report creation | Counts escalations_required (CRITICAL + HIGH findings) |
| **ConflictResolver** | Agent disagreement | Creates escalation if consensus not reached using ESCALATION strategy |
| **MessageBus** | Finding published | Routes CRITICAL priority messages to escalation queue |

---

## Escalation Request Lifecycle

### **Status Workflow**
```
┌─────────────────────────────────────────────────────────────────────┐
│  PENDING                                                             │
│  (Waiting for assignment)                                            │
│  ↓                                                                   │
│  UNDER_REVIEW                                                        │
│  (Assigned to human reviewer)                                        │
│  ↓                                                                   │
│  APPROVED / REJECTED / ESCALATE_FURTHER                              │
│  (Human made decision)                                               │
│  ↓                                                                   │
│  RESOLVED                                                            │
│  (Case closed, logged to audit trail)                                │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Code Locations

### **Files Implementing Escalation**

| File | Purpose |
|------|---------|
| `src/escalation/escalation_workflow.py` | Main escalation system (254 lines) |
| `src/utils/data_models.py` | `EscalationRequest`, `EscalationStatus` enums |
| `src/main.py` | System orchestrator, `process_escalations()` method |
| `src/agents/report_generator.py` | Calculates `escalations_required` in reports |
| `src/core/conflict_resolver.py` | Uses `ESCALATION` resolution strategy |
| `.env` | `AUTO_ESCALATE_CRITICAL`, `ESCALATION_TIMEOUT_HOURS` |

---

## Escalation Request Object

### **EscalationRequest Dataclass Fields**

```python
@dataclass
class EscalationRequest:
    escalation_id: str                          # Unique ID
    timestamp: datetime                         # When created
    finding_id: str                             # Links to Finding
    agent_type: AgentType                       # Which agent escalated
    risk_level: RiskLevel                       # Severity: LOW/MEDIUM/HIGH/CRITICAL
    reason: str                                 # Why escalated
    status: EscalationStatus                    # Current state
    assigned_to: Optional[str]                  # Human reviewer ID
    reviewer_notes: str                         # Notes from reviewer
    decision: Optional[str]                     # approve/reject/escalate_further
    decision_timestamp: Optional[datetime]      # When decision made
```

---

## Key Escalation Methods

### **Creation & Management**

```python
# CREATE NEW ESCALATION
escalation_id = await workflow.create_escalation(
    finding_id="f_12345",
    agent_type="TRANSACTION_MONITOR",
    risk_level=RiskLevel.CRITICAL,
    reason="Insider trading pattern detected",
    data={"evidence": {...}}
)

# AUTO-ASSIGN BY RISK
await workflow.assign_escalation(
    escalation_id="e_67890",
    assigned_to="chief_compliance_officer"
)

# RECORD HUMAN DECISION
await workflow.approve_escalation(
    escalation_id="e_67890",
    approver_id="chief_compliance_officer",
    decision="approve",
    notes="Violation confirmed, filing SAR with SEC"
)

# GET PENDING ESCALATIONS (For dashboard/UI)
pending = await workflow.get_pending_escalations()
# Returns: [{escalation_id, finding_id, risk_level, reason, timestamp}, ...]

# CHECK ESCALATION STATUS
status = await workflow.get_escalation_status("e_67890")
# Returns: {escalation_id, finding_id, status, assigned_to, decision, notes, ...}

# GET STATISTICS
stats = await workflow.get_escalation_statistics()
# Returns: {total, by_status, by_risk_level, pending_count}
```

---

## ComplianceReport Escalation Fields

### **From ReportGenerator**

```python
report = ComplianceReport(
    report_id="r_12345",
    period_start=datetime(...),
    period_end=datetime(...),
    total_findings=15,
    critical_findings=2,           # Will be escalated
    high_findings=8,               # Will be escalated
    frameworks=[ComplianceFramework.SEC, ComplianceFramework.OFAC],
    escalations_required=10,       # ← 2 CRITICAL + 8 HIGH
    status_summary={
        "executive_summary": "<LLM-generated narrative>",
        "overall_risk_level": "HIGH",
        "compliance_status": "AT_RISK"
    },
    agent_summaries={...},
    recommendations=[...]
)
```

---

## Audit Trail for Escalations

### **All Events Logged to SQLite**

```
Table: audit_logs
├─ event_type: "escalation_created"       | When: EscalationRequest instantiated
├─ event_type: "escalation_assigned"      | When: Assigned to human reviewer
├─ event_type: "escalation_approved"      | When: Reviewer approves
├─ event_type: "escalation_rejected"      | When: Reviewer rejects
├─ event_type: "escalation_resolved"      | When: Case closed
└─ event_type: "approver_registered"      | When: Approver registered

Each log entry includes:
├─ timestamp: ISO format datetime
├─ actor: Human ID or system component
├─ action: Specific action taken
├─ entity_id: escalation_id
├─ entity_type: "escalation"
└─ details: JSON with context {risk_level, reason, decision, notes, ...}

Retention: 7 years (regulatory requirement)
```

---

## System Configuration

### **Environment Variables (.env)**

```bash
# Enable automatic escalation for critical findings
AUTO_ESCALATE_CRITICAL=true

# Hours before auto-escalation reminder sent
ESCALATION_TIMEOUT_HOURS=24
```

### **Approver Registration (in src/main.py)**

```python
def _setup_escalation_approvers(self):
    """Map approval levels to human roles"""
    workflow.register_approver("high", "compliance_officer")
    workflow.register_approver("critical", "chief_compliance_officer")
    workflow.register_approver("ofac", "ofac_officer")
```

---

## Real-World Escalation Examples

### **Scenario 1: Insider Trading Detection**

```
TransactionMonitor LLM Analysis:
├─ CEO sells $500k stock
├─ Before earnings announcement (metadata: is_officer=True)
├─ Risk Assessment: CRITICAL
└─ Finding created

ReportGenerator:
├─ Sees critical_findings = 1
├─ Sets escalations_required = 1
└─ Publishes report

EscalationWorkflow:
├─ Evaluates: Is risk_level == CRITICAL? YES
├─ Creates EscalationRequest
├─ Auto-assigns to: chief_compliance_officer
└─ Status: UNDER_REVIEW

CCO Review:
├─ Reads: Insider trading finding
├─ Checks: metadata confirming officer status
├─ Decision: APPROVE - File SEC Form 4 amendment, initiate investigation
├─ Notes: "Clear violation, priority action required"
└─ Logs all to audit_logs table

Result:
├─ Escalation Status: RESOLVED
├─ decision: "approve"
├─ decision_timestamp: recorded
└─ Audit trail: Complete
```

### **Scenario 2: Conflict Escalation**

```
Agent Disagreement:
├─ TransactionMonitor: "Wire pattern is normal" (MEDIUM risk)
└─ CommunicationScanner: "Emails discuss money laundering" (HIGH risk)

ConflictResolver:
├─ Strategy: ESCALATION (can't reach consensus)
├─ Creates Conflict with both positions
└─ Initiates EscalationRequest

Escalation Workflow:
├─ Rule: HIGH_RISK_REGULATORY matches
├─ Assigns to: compliance_officer
├─ Status: UNDER_REVIEW

Officer Review:
├─ Examines both analyses
├─ Emails contain incriminating language
├─ Wire pattern + communications = suspicious
├─ Decision: Reject TransactionMonitor (too lenient)
├─ Accept CommunicationScanner (HIGH risk correct)
└─ Recommends: File SAR, investigate further

Result:
├─ Escalation recorded with decision
├─ TransactionMonitor confidence recalibrated
└─ Both analyses fed to audit trail
```

### **Scenario 3: OFAC Violation**

```
RegulatoryTracker Update:
├─ New OFAC sanctions list published
├─ Framework: OFAC
└─ Finding: "Transaction recipient in new sanctions list"

EscalationWorkflow:
├─ Rule 3 matches: framework == OFAC
├─ Creates EscalationRequest (auto-escalated)
├─ Auto-assigns to: ofac_officer
└─ Status: UNDER_REVIEW

OFAC Officer Review:
├─ Checks: Transaction recipient name in list
├─ Confirms: Yes, exact match in OFAC SDN list
├─ Decision: APPROVE - Block transaction immediately
├─ Notes: "SDN violation confirmed, transaction blocked, notified compliance"
└─ Initiates: Regulatory reporting, AML/CFT protocols

Result:
├─ Escalation resolved
├─ Transaction blocked
├─ Regulatory notice sent
└─ Complete audit trail for examiners
```

---

## Dashboard Integration

### **Streamlit Display**

```python
# From streamlit_dashboard.py
st.metric("Escalations", report.escalations_required, delta=None)

# Shows:
├─ Total escalations needed in period
├─ Breakdown by agent
├─ Breakdown by risk level
├─ Breakdown by status (pending, under review, approved, rejected)
└─ Timestamp of last escalation action
```

---

## Testing Escalation

### **From test_scenarios.py**

```python
async def test_escalation_workflow(self):
    """Test human-in-the-loop escalation."""
    
    # Create escalation
    escalation_id = await workflow.create_escalation(
        finding_id="test_finding_001",
        agent_type="TRANSACTION_MONITOR",
        risk_level=RiskLevel.HIGH,
        reason="Test escalation",
        data={"test": True}
    )
    
    # Check status
    status = await workflow.get_escalation_status(escalation_id)
    assert status["escalation_id"] == escalation_id
    assert status["status"] == "pending"
    
    return True
```

---

## Key Takeaways

✅ **Automatic Detection**: Rules automatically identify findings needing escalation
✅ **Smart Routing**: Assignments based on risk level (CRITICAL → CCO, etc.)
✅ **Human-in-Loop**: Ensures expert review of critical compliance matters
✅ **Full Audit Trail**: All actions logged for regulatory compliance
✅ **Decision Tracking**: Approvers' decisions recorded with timestamp and notes
✅ **Status Workflow**: Clear progression from PENDING → RESOLVED
✅ **Integration**: Works with agents, report generator, conflict resolver, message bus
