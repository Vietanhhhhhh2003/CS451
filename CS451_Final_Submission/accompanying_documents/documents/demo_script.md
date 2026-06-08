# Demo Script

## Demo Objective
Show that the project can use multiple AI agents to plan, review, dry-run or execute approved commands, log activity, and generate a findings report for an authorized lab target.

## Demo Environment
- Recommended: Kali Linux or another Linux VM.
- Current local workspace appears Windows-based, so PowerShell setup commands are included.
- `pexpect` is required for non-dry-run command execution and is Linux-oriented. On native Windows, use PowerShell for static checks and dry-run preparation, or use WSL/Linux/Kali for live command execution.
- Demo target must be local, lab, or explicitly authorized.
- Recommended targets: `127.0.0.1`, DVWA in Docker, OWASP Juice Shop in Docker, Metasploitable private VM, or a private lab VM.

## Safety Assumptions
- Do not scan public targets.
- Keep `DRY_RUN=true` for the primary classroom demo path.
- Keep `HUMAN_APPROVAL=true` if execution is enabled.
- Only use commands allowed by `safety.py`: `ping`, `nmap`, `curl`, `nikto`, and `whatweb`.
- Do not run exploit payloads, reverse shells, credential theft tools, or destructive shell commands.

## Setup Commands
PowerShell:

```powershell
python -m pip install openai colorama
$env:OPENAI_API_KEY="your_api_key_here"
$env:TARGET_IP="127.0.0.1"
$env:SCAN_DESCRIPTION="Authorized local vulnerability scan"
$env:DRY_RUN="true"
$env:HUMAN_APPROVAL="true"
$env:COMMAND_TIMEOUT_SECONDS="30"
python main.py
```

Linux/macOS:

```bash
python3 -m pip install -r requirements.txt
export OPENAI_API_KEY="your_api_key_here"
export TARGET_IP="127.0.0.1"
export SCAN_DESCRIPTION="Authorized local vulnerability scan"
export DRY_RUN="true"
export HUMAN_APPROVAL="true"
export COMMAND_TIMEOUT_SECONDS="30"
python3 main.py
```

## Environment Variable Setup
| Variable | Demo Value | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | `your_api_key_here` | Required API key; do not commit real value |
| `TARGET_IP` | `127.0.0.1` | Safe local target |
| `SCAN_DESCRIPTION` | `Authorized local vulnerability scan` | Natural-language scan goal |
| `DRY_RUN` | `true` | Print/log commands without execution |
| `HUMAN_APPROVAL` | `true` | Require y/N if execution is enabled |
| `COMMAND_TIMEOUT_SECONDS` | `30` | Bound command runtime |

## Dry-Run Demo Path
1. Open `.env.example` and explain the safe defaults.
2. Set environment variables with `TARGET_IP=127.0.0.1`, `DRY_RUN=true`, and `HUMAN_APPROVAL=true`.
3. Run `python main.py`.
4. Show that the target is accepted.
5. Show Ammar generating a strategy.
6. Show Hassan reviewing the strategy.
7. Show Salah logging generated commands as dry-run only.
8. Open the latest `Logs/log-*.json`.
9. Point out `event_type: command_safety` entries and statuses such as `dry-run only` or `rejected`.
10. If a full run completes, show `findings.json` and `findings_report.md`.

## Optional Approved Execution Path
Use only in an isolated Linux/Kali lab.

1. Confirm the target is local or private lab only.
2. Set `DRY_RUN=false` and keep `HUMAN_APPROVAL=true`.
3. Run `python3 main.py`.
4. When prompted, approve only safe commands such as `ping 127.0.0.1` or an `nmap` service/version scan against the lab target.
5. Press Enter or type anything other than `y` to reject commands that are unclear or unnecessary.
6. Show command safety log entries after execution.

## Expected Outputs
- Missing `OPENAI_API_KEY` produces a configuration error.
- Out-of-scope public targets are rejected.
- Allowed local targets such as `127.0.0.1` are accepted.
- `DRY_RUN=true` prints `DRY_RUN: would execute command: ...`.
- Dangerous commands are rejected with a reason.
- Logs are written under `Logs/`.
- Runtime findings are written to `findings.json`.
- Final report is saved as `findings_report.md` after the report loop completes.

## What To Say During Demo
- "This is a proof-of-concept for authorized lab scanning, not an unrestricted attack tool."
- "The target validation gate runs before any agent starts planning."
- "The execution agent, Salah, cannot run a command until the command policy allows it."
- "Dry-run mode is the default safe demo path because it shows agent behavior without touching the target."
- "Human approval is still required because LLM-generated commands are not fully trustworthy."
- "The remaining major limitation is lack of sandbox isolation."

## Backup Plan If Live Demo Fails
- Show a pre-generated `Logs/` JSON file from a safe local or lab run.
- Show a pre-generated `findings_report.md`.
- Show screenshots of target validation, dry-run output, and rejected command output.
- Explain that LLM/API availability, local scanner availability, and OS differences can affect a live run.

## What Not To Do During Demo
- Do not scan public targets.
- Do not use third-party systems.
- Do not approve destructive commands.
- Do not run reverse shells or exploit payloads.
- Do not show or paste real API keys.
- Do not claim the system has sandboxing or full vulnerability validation.

## Submission Checklist
- [ ] Source compiles: `python -m py_compile main.py safety.py Agents/salah.py`
- [ ] `.env` is configured locally and not committed.
- [ ] API key is not committed or shown during presentation.
- [ ] `DRY_RUN=true` path is tested.
- [ ] Target validation is tested.
- [ ] Command policy is tested.
- [ ] Report is reviewed for source-grounded claims.
- [ ] Slides are rehearsed under 20 minutes.
- [ ] All members reviewed Q&A.
- [ ] Demo backup is prepared.
