# Architecture

## Overview
The project is a Python proof-of-concept for agent-assisted vulnerability scanning. `main.py` orchestrates the workflow, `agent.py` provides a shared OpenAI-backed agent abstraction, specialized agents live under `Agents/`, and `safety.py` provides the Phase 2 safety policy layer.

The system is designed for authorized lab or local targets only. It should not be used to scan public or third-party systems without explicit written authorization.

## Component Responsibilities
| Component | Responsibility |
|---|---|
| `main.py` | Loads configuration, validates target, initializes logs, creates agents, controls strategy/review/execution/report loop |
| `agent.py` | Base `Agent` class, OpenAI client wrapper, chat history, console output, log append behavior |
| `Ammar` | Generates scan strategy and possible input when command output suggests input is needed |
| `Hassan` | Reviews strategies, command output, and final reports |
| `Kofahi` | Handles execution errors and suggests fix commands |
| `Rakan` | Monitors command output and determines whether input is needed |
| `Salah` | Applies command safety policy, dry-run, human approval, timeout, and command execution |
| `Sajed` | Generates final Markdown findings report from `findings.json` |
| `safety.py` | Validates targets, evaluates command safety, parses config helpers, logs command safety events |
| `Logs/` | Stores timestamped JSON logs |
| `findings.json` | Stores intermediate runtime findings |
| `findings_report.md` | Stores generated final report |

## High-Level Architecture
```mermaid
flowchart TD
    U[Security Analyst] --> M[main.py]
    M --> C[Environment Configuration]
    C --> V[safety.py Target Validation]
    V -->|Allowed| A[Ammar]
    V -->|Rejected| Stop[Stop with Configuration Error]
    A --> H[Hassan]
    H -->|Needs revision| A
    H -->|Approved| S[Salah]
    S --> P[safety.py Command Policy]
    P -->|Rejected| L[Logs]
    P -->|Dry Run| L
    P -->|Approved| E[Command Execution]
    E --> R[Rakan]
    E --> K[Kofahi]
    E --> L
    E --> H2[Hassan Output Review]
    H2 -->|More scanning| A
    H2 -->|Satisfactory| F[findings.json]
    F --> J[Sajed]
    J --> HR[Hassan Report Review]
    HR --> O[findings_report.md]
```

## Data Flow
1. The user sets environment variables.
2. `main.py` loads API key, target, scan description, dry-run flag, human approval flag, and timeout.
3. `safety.py` validates the target.
4. `main.py` creates a timestamped JSON log under `Logs/`.
5. Ammar generates a JSON strategy.
6. Hassan approves or rejects the strategy.
7. Salah evaluates every generated command through `safety.py`.
8. Commands are rejected, dry-run logged, manually approved, executed, or timed out.
9. Output and safety events are appended to the log.
10. Hassan decides whether more scanning is needed.
11. `findings.json` is written.
12. Sajed generates a Markdown report.
13. Hassan reviews the report.
14. `findings_report.md` is saved.

## Sequence Diagram
```mermaid
sequenceDiagram
    participant U as Security Analyst
    participant M as main.py
    participant V as safety.py
    participant A as Ammar
    participant H as Hassan
    participant S as Salah
    participant R as Rakan
    participant K as Kofahi
    participant J as Sajed
    participant L as Logs and Files

    U->>M: Set env vars and run
    M->>V: Validate TARGET_IP
    V-->>M: Accepted or rejected
    M->>L: Create log JSON
    M->>A: Generate strategy
    A-->>M: Strategy JSON
    M->>H: Review strategy
    H-->>M: Approved or feedback
    M->>S: Execute approved commands
    S->>V: Evaluate each command
    V-->>S: Allowed or rejected
    S->>L: Log command safety status
    alt Command executes
        S->>R: Monitor output if needed
        S->>K: Request fix on execution error
        S->>L: Log command output/status
    end
    M->>H: Review output
    H-->>M: Satisfactory or more scanning
    M->>L: Write findings.json
    M->>J: Generate report
    J-->>M: Markdown report
    M->>H: Review report
    M->>L: Save findings_report.md
```

## Safety Gate Flow
```mermaid
flowchart TD
    C[Generated Command] --> A{Allowed executable?}
    A -->|No| R[Reject and log]
    A -->|Yes| B{Dangerous pattern?}
    B -->|Yes| R
    B -->|No| T{Public target reference?}
    T -->|Yes| R
    T -->|No| D{DRY_RUN=true?}
    D -->|Yes| DR[Log dry-run only]
    D -->|No| H{HUMAN_APPROVAL=true?}
    H -->|No| E[Execute with timeout]
    H -->|Yes| Y{User approves y?}
    Y -->|No/default| R
    Y -->|Yes| E
    E --> O{Timeout?}
    O -->|Yes| TO[Terminate and log timeout]
    O -->|No| L[Log output]
```

## Safety Integration
`main.py` imports `validate_target`, `parse_bool`, and `parse_positive_int` from `safety.py`. Target validation happens before agent startup, so a rejected target stops the program before strategy generation.

`Agents/salah.py` imports `evaluate_command_safety` and `log_command_event` from `safety.py`. Every generated command passes through the command policy before dry-run, human approval, execution, or timeout handling. Kofahi-generated fix commands pass through the same policy.

The safety layer is minimal and demo-focused. It is not a full sandbox, exploit-prevention system, or formal authorization framework.
