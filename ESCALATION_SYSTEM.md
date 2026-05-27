# Escalation System Overview

## How Escalation is Used in This Compliance Monitoring Project

Escalation is a **human-in-the-loop mechanism** that identifies critical compliance findings requiring human review and decision-making. It bridges automated agent analysis with human expertise.

---

## 1. Core Components

### **EscalationStatus Enum** (data_models.py)
```
PENDING       → Initial state, waiting for assignment
UNDER_REVIEW  → Assigned to reviewer, being examined
APPROVED      → Reviewer approved the escalation/action
REJECTED      → Reviewer rejected the escalation
RESOLVED      → Final decision made, case closed
```

### **EscalationRequest Dataclass** (data_models.py)
Holds escalation information:
- `escalation_id`: Unique ID
- `finding_id`: Which compliance finding triggered it
- `agent_type`: Which agent detected it (TRANSACTION_MONITOR, COMMUNICATION_SCANNER, etc.)
- `risk_level`: Severity (LOW, MEDIUM, HIGH, CRITICAL)
- `reason`: Why it's being escalated
- `status`: Current workflow state
- `assigned_to`: Human reviewer assigned to it
- `decision`: Reviewer's decision (approve/reject/escalate_further)
- `reviewer_notes`: Human notes on the decision
- `decision_timestamp`: When decision was made

---

## 2. Escalation Workflow Architecture

### **EscalationWorkflow Class** (src/escalation/escalation_workflow.py)

**Manages the complete escalation lifecycle:**

#### **Step 1: Automatic Rule Evaluation**
Three default escalation rules that automatically identify findings needing escalation:

```python
1. CRITICAL_RISK RULE
   → Escalate if risk_level == CRITICAL
   → Rationale: Immediate action required

2. HIGH_RISK_REGULATORY RULE
   → Escalate if risk_level == HIGH AND framework in [SEC, FCA, FINRA, OFAC]
   → Rationale: Regulatory frameworks demand strict oversight

3. OFAC_VIOLATION RULE
   → Escalate if framework == OFAC
   → Rationale: Sanctions violations are critical
```

#### **Step 2: Create Escalation Request**
```
Agent detects violation
    ↓
Evaluates against escalation rules
    ↓
If matches any rule → create_escalation()
    ↓
EscalationRequest created with PENDING status
```

#### **Step 3: Assignment (Auto-routing by Risk)** 
From `src/main.py::process_escalations()`:
```
CRITICAL findings → Assigned to Chief Compliance Officer (CCO)
HIGH findings     → Assigned to Compliance Officer
```

#### **Step 4: Review Process**
Human reviewer receives the escalation:
- Reviews the finding details
- Examines evidence
- Makes decision: approve/reject/escalate_further

#### **Step 5: Decision Logging**
Decision is recorded with:
- `decision`: final verdict
- `reviewer_notes`: reasoning
- `decision_timestamp`: when made
- `status`: changed to APPROVED/REJECTED/RESOLVED

---

## 3. Integration Points

### **3a: Report Generator** (src/agents/report_generator.py)

Automatically flags findings for escalation in daily reports:

```python
# Count escalations from findings
escalations_required = len([
    f for f in findings 
    if f.risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH]
])

# Include in ComplianceReport
report.escalations_required = escalations_required
report.status_summary = {
    "executive_summary": "<LLM-generated narrative>",
    "overall_risk_level": "...",
    "escalations_needed": escalations_required
}
```

**Result:** Reports show how many findings require human review.

### **3b: Conflict Resolver** (src/core/conflict_resolver.py)

When two agents disagree on a finding, one resolution strategy is:

```
ResolutionStrategy.ESCALATION
  ↓
Send disagreement to human for final decision
  ↓
Create escalation request
  ↓
Status: PENDING until human reviews
```

Example: 
- Agent A says transaction is insider trading (HIGH risk)
- Agent B says transaction is normal sale (MEDIUM risk)
- Consensus cannot be reached
- → Escalate to human for expert judgment

### **3c: System Orchestrator** (src/main.py)

Main system loops through escalation workflow:

```python
class ComplianceMonitoringSystem:
    def __init__(self):
        self.escalation_workflow = EscalationWorkflow(self.audit_logger)
        
    def _setup_escalation_approvers(self):
        """Register who approves what"""
        self.escalation_workflow.register_approver("high", "compliance_officer")
        self.escalation_workflow.register_approver("critical", "chief_compliance_officer")
        self.escalation_workflow.register_approver("ofac", "ofac_officer")
    
    async def process_escalations(self):
        """Main escalation processor loop"""
        pending = await self.escalation_workflow.get_pending_escalations()
        
        for escalation in pending:
            # Auto-assign by risk level
            if escalation["risk_level"] == "CRITICAL":
                await self.escalation_workflow.assign_escalation(
                    escalation["escalation_id"],
                    "chief_compliance_officer"
                )
            else:
                await self.escalation_workflow.assign_escalation(
                    escalation["escalation_id"],
                    "compliance_officer"
                )
```

---

## 4. Complete Escalation Flow Diagram

```
COMPLIANCE MONITORING SYSTEM
│
├─ AGENTS DETECT VIOLATIONS
│  ├─ TransactionMonitor finds insider trading (HIGH risk) → Creates Finding
│  ├─ CommunicationScanner finds market abuse (CRITICAL risk) → Creates Finding
│  └─ RegulatoryTracker finds OFAC update → Creates Finding
│
├─ FINDINGS PUBLISHED TO MESSAGE BUS
│  └─ Reports aggregated by ReportGenerator
│
├─ REPORT GENERATOR EVALUATES ESCALATION
│  ├─ Counts: HIGH + CRITICAL findings
│  ├─ Creates: escalations_required counter
│  └─ Publishes: ComplianceReport with escalation count
│
├─ ESCALATION WORKFLOW EVALUATION
│  ├─ For each finding:
│  │  ├─ Check: Is risk_level == CRITICAL?
│  │  ├─ Check: Is risk_level == HIGH + regulatory framework?
│  │  ├─ Check: Is framework == OFAC?
│  │  └─ If any match → create_escalation()
│  │
│  ├─ AUTO-ASSIGNMENT
│  │  ├─ CRITICAL → CCO
│  │  ├─ HIGH → Compliance Officer
│  │  └─ OFAC → OFAC Officer
│  │
│  └─ Status: PENDING → UNDER_REVIEW
│
├─ HUMAN REVIEWER ACTIONS
│  ├─ Access escalation (escalation_id, finding details, evidence)
│  ├─ Review finding
│  ├─ Make decision:
│  │  ├─ APPROVE (take recommended action)
│  │  ├─ REJECT (override finding)
│  │  └─ ESCALATE_FURTHER (send to higher authority)
│  ├─ Add notes
│  └─ Submit decision
│
├─ DECISION RECORDED
│  ├─ Update: decision field
│  ├─ Update: decision_timestamp
│  ├─ Update: reviewer_notes
│  ├─ Update: status → APPROVED/REJECTED/RESOLVED
│  └─ Log: All to audit_logger
│
└─ AUDIT TRAIL
   └─ All escalation events logged to SQLite:
      ├─ escalation_created
      ├─ escalation_assigned
      ├─ escalation_approved
      ├─ escalation_rejected
      └─ escalation_resolved
```

---

## 5. Key Methods in EscalationWorkflow

```python
# 1. RULE EVALUATION
async def evaluate_escalation(finding) -> (should_escalate, matched_rules)
    # Returns: (True/False, [rule_ids_that_matched])

# 2. CREATE ESCALATION REQUEST
async def create_escalation(finding_id, agent_type, risk_level, reason, data) 
    → Returns: escalation_id
    
# 3. ASSIGN TO REVIEWER
async def assign_escalation(escalation_id, assigned_to)
    → Changes status: PENDING → UNDER_REVIEW

# 4. MAKE DECISION
async def approve_escalation(escalation_id, approver_id, decision, notes)
    → Records approval with notes and timestamp
    
# 5. REJECT ESCALATION
async def reject_escalation(escalation_id, reviewer_id, reason)
    → Records rejection with reason

# 6. GET PENDING ESCALATIONS
async def get_pending_escalations() → List[escalations]
    → Returns all escalations awaiting assignment/review

# 7. TRACK STATUS
async def get_escalation_status(escalation_id) → Dict with full details
    → Returns: status, assigned_to, decision, notes, timestamps

# 8. GET STATISTICS
async def get_escalation_statistics() 
    → Returns: {
        "total_escalations": 47,
        "by_status": {"pending": 3, "under_review": 5, "approved": 39},
        "by_risk_level": {"CRITICAL": 8, "HIGH": 39},
        "pending_count": 3
    }

# 9. REGISTER APPROVERS
def register_approver(level, approver_id)
    → Sets who handles each approval level
```

---

## 6. Usage Examples

### **Example 1: CRITICAL Transaction Violation**
```
Scenario: CEO sells $500k stock before earnings (insider trading)

Step 1: TransactionMonitor LLM detects violation
        Finding: {
            agent_type: TRANSACTION_MONITOR,
            risk_level: CRITICAL,
            framework: SEC,
            title: "Insider Trading Violation",
            evidence: {transaction_id, timestamp, metadata},
            confidence_score: 0.95
        }

Step 2: ReportGenerator publishes finding
        ComplianceReport shows: escalations_required = 1

Step 3: EscalationWorkflow evaluates
        Rule: critical_risk matches? YES
        → create_escalation()

Step 4: Auto-assign
        Risk = CRITICAL → Assign to "chief_compliance_officer"
        Status: UNDER_REVIEW

Step 5: CCO reviews
        - Checks: transaction details, metadata indicating officer status
        - Checks: timing vs earnings announcement
        - Decision: "APPROVE - Initiate SAR filing"
        - Notes: "Clear insider trading violation, requires immediate reporting"

Step 6: Logged to audit
        "escalation_approved" event saved to compliance_audit.db
```

### **Example 2: Conflict Resolution Escalation**
```
Scenario: TransactionMonitor vs CommunicationScanner disagree

TransactionMonitor Analysis:
  - Finding: Unusual wire pattern (MEDIUM risk)
  
CommunicationScanner Analysis:
  - Finding: Email discussing "special project" setup (HIGH risk)

ConflictResolver runs:
  Agents: [transaction_monitor, communication_scanner]
  Positions disagree on severity
  
  Strategy: ESCALATION
  → Create EscalationRequest for human judgment
  → "Agents disagree on transaction pattern severity"
  → Status: PENDING, awaiting human to decide

Compliance Officer reviews both findings:
  - TransactionMonitor evidence
  - CommunicationScanner evidence
  - Decides: HIGH risk is correct (email + pattern = money laundering risk)
```

---

## 7. Escalation in Streamlit Dashboard

From `streamlit_dashboard.py`:
```python
st.metric("Escalations", report.escalations_required, delta=None)
```

The dashboard displays:
- Total escalations needed
- Escalation statistics
- Human reviewer assignments
- Decision tracking

---

## 8. Environment Configuration

From `.env.example`:
```
# Escalation Settings
AUTO_ESCALATE_CRITICAL=true          # Auto-escalate all CRITICAL findings
ESCALATION_TIMEOUT_HOURS=24          # How long before auto-escalation reminder
```

---

## 9. Audit Logging for Escalations

All escalation events are logged to `compliance_audit.db` with:
- Event type (escalation_created, escalation_assigned, escalation_approved, etc.)
- Actor (system, human reviewer ID, agent name)
- Entity ID (escalation_id)
- Details (risk_level, reason, decision)
- Timestamp

This provides **7-year audit trail** for regulatory compliance.

---

## 10. Key Takeaways

✅ **Automatic Evaluation**: Rules automatically identify which findings need escalation
✅ **Smart Routing**: CRITICAL → CCO, HIGH → Officer, OFAC → OFAC Specialist  
✅ **Human Loop**: Ensures critical decisions get human expert review
✅ **Decision Tracking**: All human decisions recorded with notes and timestamps
✅ **Integration**: Works with Report Generator, Conflict Resolver, and Message Bus
✅ **Audit Trail**: Complete history for regulatory audits
✅ **Status Workflow**: PENDING → UNDER_REVIEW → APPROVED/REJECTED → RESOLVED

**Purpose**: Bridges automated compliance analysis with human judgment, ensuring critical violations get expert review while maintaining full audit trail.
