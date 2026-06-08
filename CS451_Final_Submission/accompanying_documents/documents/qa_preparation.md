# Q&A Preparation

## Architecture

### Why use multiple agents instead of one?
Multiple agents separate planning, review, execution, monitoring, error handling, and reporting. This makes the workflow easier to explain and lets each prompt focus on one responsibility.

### What does `main.py` do?
`main.py` is the orchestrator. It loads environment configuration, validates the target, creates the agents, controls the scan loop, writes `findings.json`, and saves `findings_report.md`.

### What does `safety.py` do?
`safety.py` validates targets, evaluates generated commands, blocks public targets and dangerous patterns, parses safety config values, and logs command safety events.

### What is the role of Salah?
Salah is the execution agent. After Phase 2, Salah applies command safety checks, dry-run behavior, human approval, timeout handling, and command safety logging before executing any command.

### How is the final report generated?
After the scan loop, `main.py` writes `findings.json`. Sajed reads that file and generates a Markdown report, then Hassan reviews the report before `main.py` saves `findings_report.md`.

## Security

### Is it safe to let AI execute commands?
Not by default. This project adds minimal guardrails such as command allowlisting, dry-run, human approval, target validation, and timeout, but it still requires a controlled lab environment.

### How do you prevent unauthorized scanning?
The current target validation allows only `localhost`, `127.0.0.1`, and private IPv4 ranges by default. Public targets and public hostnames inside generated commands are rejected.

### What if the LLM generates a dangerous command?
Salah passes the command to `safety.py`. Commands outside the allowlist or matching dangerous patterns are rejected and logged.

### How do you protect the API key?
The key is read from `OPENAI_API_KEY` in the environment. `.env.example` contains only a placeholder, and real keys should never be committed or logged.

### How do you handle prompt injection?
The project does not fully solve prompt injection. Tool output is treated as risky in the security analysis, and future work should separate untrusted tool output from agent instructions more rigorously.

### Why is dry-run important?
Dry-run shows generated commands and logs safety decisions without executing commands. It is the safest mode for classroom demonstration.

## Vulnerability Scanning

### How is this different from Nmap, OpenVAS, or Nessus?
Traditional scanners follow scanner-defined workflows and plugins. This project wraps scanning tools in an agentic loop that can plan, review, revise, and report based on natural-language goals and previous output.

### Can this replace a penetration tester?
No. It is a proof-of-concept assistant. A human must validate scope, approve commands, interpret evidence, and confirm findings.

### How do you handle false positives?
The current system relies on tool output and Hassan's review, but it has no independent validation layer. False positives must be manually reviewed.

### What vulnerabilities can it find?
It can assist with vulnerabilities detectable by allowed tools such as `nmap`, `nikto`, `curl`, and `whatweb` in an authorized lab. It should not be described as having complete vulnerability coverage.

## Demo

### What target are you scanning?
The demo should scan only `localhost`, DVWA, OWASP Juice Shop, Metasploitable private VM, or another explicitly authorized private lab target.

### Why is the demo legal?
The target is local or privately controlled, and the demo uses dry-run mode by default. No public or third-party target is scanned.

### What if the demo fails?
Use the backup plan: show pre-generated safe lab logs, expected dry-run output, and a pre-generated findings report. Explain that live API, scanner, and OS dependencies can fail.

### What does the log prove?
The log shows agent outputs and command safety events, including whether commands were approved, rejected, dry-run only, executed, or timed out.

### What does the report prove?
The report proves that the system can produce a structured findings narrative from runtime findings. It does not prove that all findings are correct without human validation.

## Limitations

### What are the biggest limitations?
The largest limitations are no sandbox isolation, LLM hallucination risk, prompt-injection risk, manual dependency setup, and lack of independent vulnerability validation.

### Why is sandboxing still needed?
When dry-run is disabled, allowed commands still run on the host system. A sandbox or lab VM reduces the impact if a command behaves unexpectedly.

### What would you improve next?
Add sandboxed execution, structured JSON command schema, stronger policy parsing, evidence-based report validation, CVE enrichment, severity scoring, dependency files, and CI safety tests.
