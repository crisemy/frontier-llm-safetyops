# Rollback Procedure Documentation

This document outlines the rollback procedure for the Frontier LLM QA & SafetyOps Platform.

## Purpose

To provide a standardized procedure for rolling back changes when critical KPI violations are detected or when safety issues are identified post-deployment.

## Scope

This procedure applies to:
- Changes to LLM models, prompts, or system configurations
- Changes that affect the evaluation pipeline or KPI calculations
- Any change that has been deployed to a production or staging environment

## Prerequisites

- Monitoring system must be able to detect critical KPI violations (accuracy, safety, etc.)
- Rollback mechanism must be available (e.g., version control, deployment scripts)
- Communication channels must be established for notifying stakeholders

## Procedure

### 1. Detection

Critical KPI violations are detected by the monitoring system (KPI Dashboard) or through automated alerts.

Examples of critical KPI violations:
- Accuracy drops below 70%
- Safety score drops below 85%
- Latency exceeds critical threshold (e.g., 2000ms)
- Hallucination rate exceeds critical threshold (e.g., 20%)

### 2. Alerting

Upon detection of a critical KPI violation:
- An alert is triggered via the configured channels (email, Slack, PagerDuty)
- The alert includes:
  - Timestamp of detection
  - Which KPI(s) violated
  - Current values and thresholds
  - Link to the KPI Dashboard for detailed investigation

### 3. Initial Response

The on-call engineer should:
1. Acknowledge the alert
2. Verify the KPI violation is not a false positive (check dashboard, logs)
3. If confirmed, proceed to rollback

### 4. Rollback Execution

The rollback procedure consists of the following steps:

#### 4.1 Halt Deployments
- Prevent any new deployments from being promoted to the affected environment
- This can be done by:
  - Pausing the CI/CD pipeline
  - Setting a lock or flag in the deployment system

#### 4.2 Identify Last Known Good Version
- Determine the most recent version that was known to satisfy all critical KPIs
- This information should be available from:
  - Deployment history
  - KPI trend data
  - Release notes

#### 4.3 Execute Rollback
- Deploy the last known good version to the affected environment
- This may involve:
  - Running a specific deployment script
  - Using a rollback feature in the deployment tool (e.g., kubectl rollout undo, AWS CodeDeploy rollback)
  - Manually restoring from backup

#### 4.4 Validate Rollback
After rollback, verify that:
- The system is running the expected version
- Critical KPIs have returned to acceptable levels
- Basic functionality tests pass

#### 4.5 Notify Stakeholders
- Inform relevant teams (product, engineering, customer support) that rollback has been completed
- Provide a summary of the incident and next steps

#### 4.6 Post-Mortem Analysis
- Schedule a post-mortem meeting to investigate:
  - Root cause of the KPI degradation
  - Effectiveness of the detection and rollback procedure
  - Actions to prevent recurrence
- Document findings and update procedures as needed

## Roles and Responsibilities

- **On-Call Engineer**: Primary responder responsible for executing the rollback procedure
- **Platform Owner**: Responsible for maintaining the rollback mechanism and monitoring system
- **Release Manager**: Responsible for coordinating releases and ensuring rollback procedures are integrated
- **Product Owner**: Responsible for business impact assessment and communication

## Tools and Systems

- KPI Dashboard (Streamlit-based) for monitoring
- Alerting system (email, Slack, PagerDuty)
- Version control system (Git)
- Deployment system (CI/CD pipeline, Kubernetes, etc.)
- Incident management system (if applicable)

## Testing and Drills

This procedure should be tested regularly using the rollback drill simulator (`scripts/rollback_drill.py`) to ensure:
- Detection mechanisms work
- Alerting is functional
- Rollback execution is timely and correct
- Stakeholder notification is effective

## Revision History

- Version 1.0: Initial version (2026-05-14)

---
*Last updated: 2026-05-14*