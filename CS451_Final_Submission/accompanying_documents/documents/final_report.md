# AI Agents for Automated System Vulnerability Scanning

## 1. Introduction
Vulnerability scanning is often semi-automated. Tools such as network and web scanners can collect evidence, but a security analyst still has to choose the next command, interpret output, decide whether more scanning is needed, and write a useful findings report.

This project explores a multi-agent AI approach for authorized vulnerability scanning. The system uses coordinated agents to generate a scanning strategy, review that strategy, execute or dry-run scanner commands, review command output, and generate a final findings report. The project is intended only for authorized lab or security assessment environments.

## 2. Project Objectives
- Automate parts of vulnerability scanning using coordinated AI agents.
- Convert a natural-language scan description into an iterative scanning strategy.
- Execute approved scanner commands only against authorized targets.
- Log agent decisions, safety decisions, and command outputs.
- Generate a final findings report in Markdown.
- Add minimal safety guardrails for classroom demo readiness.

## 3. System Architecture
### Current Implementation
The current implementation is a Python proof-of-concept. `main.py` is the orchestration entrypoint. It reads runtime configuration from environment variables, validates the target, initializes logging, creates the agents, and controls the scan-review-report loop.

`agent.py` defines the base OpenAI-backed `Agent` abstraction. Each specific agent extends this base class and uses chat completion prompts for its role. The `Agents/` directory contains the role-specific agents: Ammar, Hassan, Kofahi, Rakan, Salah, and Sajed.

Phase 2 added `safety.py` as the safety policy layer. It validates targets, evaluates generated commands against a demo allowlist and dangerous-pattern blocklist, rejects public target references inside commands, parses safety environment variables, and logs command safety events.

Runtime logs are stored in `Logs/`. Intermediate findings are written to `findings.json`. The generated final report is written to `findings_report.md`.

```mermaid
flowchart TD
    U[Security Analyst] --> M[main.py Orchestrator]
    M --> V[safety.py Target Validation]
    M --> A[Ammar: Strategy Agent]
    A --> H[Hassan: Strategy Reviewer]
    H -->|Approved| S[Salah: Execution Agent]
    H -->|Needs revision| A
    S --> P[safety.py Command Policy]
    P -->|Allowed| X[Command Execution / Dry Run]
    P -->|Rejected| L[Logs Directory]
    X --> L
    S --> K[Kofahi: Error Handler]
    S --> R[Rakan: Output Monitor]
    X --> H2[Hassan: Output Reviewer]
    H2 -->|More scanning needed| A
    H2 -->|Satisfactory| J[Sajed: Report Generator]
    J --> HR[Hassan: Report Reviewer]
    HR --> O[findings_report.md]
```

## 4. Agent Roles
- **Ammar** generates an initial scanning strategy from the target and scan description. It can also generate input when Rakan identifies that a running command may need additional input.
- **Hassan** reviews Ammar's strategy, reviews command output, decides whether more scanning is needed, and reviews Sajed's final report.
- **Kofahi** handles command execution errors and suggests fix commands with explanations.
- **Rakan** monitors command execution output and determines whether additional input is needed.
- **Salah** applies safety policy and then executes, dry-runs, rejects, or times out generated commands.
- **Sajed** reads `findings.json` and generates the final Markdown findings report.

## 5. Scanning Workflow
The runtime workflow is:

1. Environment variables configure `OPENAI_API_KEY`, `TARGET_IP`, `SCAN_DESCRIPTION`, `DRY_RUN`, `HUMAN_APPROVAL`, and `COMMAND_TIMEOUT_SECONDS`.
2. `main.py` fails fast if `OPENAI_API_KEY` is missing.
3. `main.py` validates the target before agent startup.
4. A timestamped JSON log file is initialized under `Logs/`.
5. `main.py` creates Ammar, Hassan, Kofahi, Rakan, Salah, and Sajed.
6. Ammar creates a strategy.
7. Hassan reviews the strategy.
8. If approved, Salah applies command policy before execution.
9. Commands may be rejected, logged as dry-run only, require human approval, be executed, or be timed out.
10. Hassan reviews command output and may ask Ammar for a refined strategy.
11. Runtime findings are written to `findings.json`.
12. Sajed generates a final findings report.
13. Hassan reviews the report.
14. `findings_report.md` is saved.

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
    participant L as Logs/findings

    U->>M: Set environment variables and run
    M->>V: Validate target
    V-->>M: Allow or reject
    M->>L: Initialize log file
    M->>A: Request scan strategy
    A-->>M: Strategy JSON
    M->>H: Review strategy
    H-->>M: Approved or feedback
    alt Strategy needs revision
        M->>A: Send Hassan feedback
        A-->>M: Updated strategy
    else Strategy approved
        M->>S: Send commands
        S->>V: Evaluate command safety
        alt Rejected
            S->>L: Log rejection
        else Dry run
            S->>L: Log dry-run only
        else Approved execution
            S->>U: Ask y/N if HUMAN_APPROVAL=true
            S->>R: Monitor output when needed
            S->>K: Ask for error handling if execution fails
            S->>L: Log output/status
        end
        M->>H: Review output
        H-->>M: Satisfactory or feedback
    end
    M->>L: Write findings.json
    M->>J: Generate report
    J-->>M: Markdown report
    M->>H: Review report
    M->>L: Save findings_report.md
```

## 6. Implemented Safety Guardrails
The following controls are current implementation after Phase 2:

- **Environment-based configuration:** Runtime values are read from environment variables instead of hardcoded target values.
- **Fail-fast API key handling:** `OPENAI_API_KEY` is required. The program exits with a clear configuration error if it is missing.
- **Target validation:** `localhost`, `127.0.0.1`, and private IPv4 ranges are allowed by default.
- **Public target rejection:** Public IPs and public hostnames referenced inside commands are rejected by the command policy.
- **Command allowlist:** Only `ping`, `nmap`, `curl`, `nikto`, and `whatweb` are allowed for demo use.
- **Dangerous command rejection:** The policy blocks destructive commands and common reverse-shell or credential-theft patterns.
- **DRY_RUN mode:** If `DRY_RUN=true`, Salah logs and prints the command but does not execute it.
- **HUMAN_APPROVAL mode:** If enabled, Salah asks for `y/N` before non-dry-run execution. The default response is No.
- **Command timeout:** Command execution uses `COMMAND_TIMEOUT_SECONDS`.
- **Safety status logging:** Commands are logged as approved, rejected, dry-run only, executed, or timed out.
- **Kofahi fix policy:** Fix commands suggested by Kofahi pass through the same policy before execution.
- **Reduced shell risk for fixes:** Kofahi fix commands are executed without `shell=True`.

These guardrails reduce demo risk but do not make the system safe for unrestricted scanning.

## 7. Security Analysis
| Risk | Current Mitigation | Remaining Limitation |
|---|---|---|
| Command execution risk | Command allowlist, dangerous-pattern blocklist, dry-run, human approval, timeout | The command parser is still simple and not a formal policy engine |
| Unauthorized scanning | Target validation allows only localhost and private IPv4 ranges by default | Authorization is policy-based, not backed by written engagement records |
| Prompt injection from tool output | Output is reviewed by agents and logged for visibility | Tool output is still sent to LLM agents as text and may influence later reasoning |
| API key exposure | API key is read from environment and `.env.example` contains only a placeholder | Users must still keep real `.env` files out of source control |
| Sensitive logs | The code does not log API keys directly | Scan output may still contain sensitive service data |
| LLM hallucination | Hassan reviews strategies, outputs, and reports | LLM review is not proof of correctness |
| False positives / false negatives | Findings are based on tool output and review loops | There is no independent validation or severity scoring layer |
| Lack of sandboxing | Lab-only policy and command restrictions reduce risk | Commands still run on the host system when dry-run is disabled |
| Dependency/manual setup risk | `requirements.txt` lists Python packages and README recommends Kali tools | Scanner binaries and OS setup remain manual |

## 8. Comparison with Traditional Vulnerability Scanners
| Dimension | Traditional Scanners | This Agentic AI Scanner |
|---|---|---|
| Workflow | Usually fixed scan templates or configured policies | Iterative strategy, review, execution, and report loop |
| Configuration | Structured target and scan settings | Environment variables plus natural-language scan description |
| Adaptability | Limited to scanner logic and plugins | Agents can revise strategy based on feedback |
| Context awareness | Strong at structured tool output, weaker at narrative reasoning | Uses LLM context across strategy, output review, and reporting |
| Evidence review | Usually deterministic plugin findings | Hassan reviews output, but review is still LLM-based |
| Reliability | More mature and repeatable | Proof-of-concept with dependency and LLM reliability limits |
| Safety requirements | Requires scope control and safe scan policy | Requires stronger guardrails because it can generate commands |
| Human oversight | Often needed to tune and interpret results | Required for safe command approval and final validation |

## 9. Demonstration Plan
The demo should last 5-7 minutes and use only authorized local or lab targets. Recommended targets are `localhost`, DVWA, OWASP Juice Shop, Metasploitable in a private VM, or another private lab VM.

Recommended flow:

1. Start with `DRY_RUN=true` and `HUMAN_APPROVAL=true`.
2. Show `.env.example` and explain the safe defaults.
3. Run `python main.py` with `TARGET_IP=127.0.0.1` or another authorized lab target.
4. Show target validation output.
5. Show Ammar generating a strategy and Hassan reviewing it.
6. Show Salah logging safe commands as dry-run only.
7. Demonstrate that an out-of-scope target or dangerous command is rejected using the policy helper if needed.
8. Optionally set `DRY_RUN=false` in a controlled Linux/Kali lab and approve one safe command manually.
9. Show the generated `Logs/` JSON file.
10. Show `findings_report.md` if a full run completes, or use pre-generated safe lab output as a backup.

## 10. Remaining Limitations
- No sandbox isolation is implemented.
- LLM output still enters strategy and review loops.
- Findings can be hallucinated, incomplete, or based on weak interpretation.
- Python dependencies are listed in `requirements.txt`, but scanner tools and OS setup remain manual.
- The system is not a replacement for a human penetration tester.
- The system is not suitable for unauthorized or public scanning.
- The README still describes the original proof-of-concept behavior in places, so the source and Phase 2 guardrails should be treated as the current reference.

## 11. Proposed Future Improvements
- Run commands inside a sandboxed container or dedicated lab VM.
- Replace string command parsing with a structured JSON command schema.
- Add a stronger command parser and policy engine.
- Add evidence-based report validation.
- Add CVE enrichment and severity scoring.
- Pin dependency versions and add CI checks.
- Add CI checks for safety policy behavior.
- Improve prompt-injection defenses by separating untrusted tool output from agent instructions.
- Add structured findings output before report generation.

## 12. Conclusion
This project demonstrates how multi-agent AI can assist vulnerability scanning by planning scans, reviewing output, and producing reports. It also demonstrates why agentic security automation needs guardrails: command execution is a high-risk capability. For CS451, the project is valuable because it shows both the usefulness and the security risks of applying AI agents to vulnerability assessment workflows.
