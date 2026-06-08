import ipaddress
import json
import os
import re
import shlex
from urllib.parse import urlparse


ALLOWED_COMMANDS = {"ping", "nmap", "curl", "nikto", "whatweb"}
ALLOWED_PRIVATE_NETWORKS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
)
DANGEROUS_COMMAND_PATTERNS = (
    r"\brm\b",
    r"\bshutdown\b",
    r"\breboot\b",
    r"\bdd\b",
    r"\bmkfs(?:\.[a-z0-9]+)?\b",
    r"\bchmod\s+-R\s+777\b",
    r"/dev/tcp/",
    r"\bnc\s+.*\s+-e\b",
    r"\bnetcat\s+.*\s+-e\b",
    r"\bbash\s+-i\b",
    r"\bpython(?:3)?\s+-c\s+.*socket",
    r"\bperl\s+-e\s+.*socket",
    r"\bwhoami\s*>\b",
    r"\bcat\s+/(?:etc/shadow|etc/passwd)\b",
    r"\b(?:hydra|john|hashcat|mimikatz|secretsdump|crackmapexec)\b",
    r"\bmsfconsole\b",
    r"\bmsfvenom\b",
    r"file://",
)
SHELL_CONTROL_PATTERN = re.compile(r"(;|&&|\|\||`|\$\(|\||>|<)")
IPV4_PATTERN = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


def parse_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def parse_positive_int(value, default):
    if value is None or str(value).strip() == "":
        return default
    try:
        parsed = int(str(value).strip())
    except ValueError as exc:
        raise ValueError(f"Expected a positive integer, got: {value}") from exc
    if parsed <= 0:
        raise ValueError(f"Expected a positive integer, got: {value}")
    return parsed


def validate_target(target):
    target = (target or "").strip()
    if not target:
        return False, "TARGET_IP is empty."

    if target.lower() == "localhost":
        return True, "localhost is allowed."

    try:
        ip = ipaddress.ip_address(target)
    except ValueError:
        return False, "Only localhost, 127.0.0.1, and private IPv4 lab targets are allowed."

    if ip.version != 4:
        return False, "Only IPv4 lab targets are allowed by default."
    if ip == ipaddress.ip_address("127.0.0.1"):
        return True, "127.0.0.1 is allowed."
    if any(ip in network for network in ALLOWED_PRIVATE_NETWORKS):
        return True, f"{target} is in an allowed private IPv4 range."

    return False, f"{target} is not an allowed local or private lab target."


def _extract_command_target_reference(token):
    token = token.strip().strip("'\"")
    if not token or token.startswith("-"):
        return None

    if "://" in token:
        parsed = urlparse(token)
        return parsed.hostname

    ipv4_match = IPV4_PATTERN.search(token)
    if ipv4_match:
        return ipv4_match.group(0)

    lowered = token.lower().rstrip("/")
    if lowered == "localhost":
        return "localhost"

    if "." in lowered and "/" not in lowered and "=" not in lowered:
        return lowered.split(":")[0]

    return None


def _find_disallowed_target_reference(parts):
    for token in parts[1:]:
        reference = _extract_command_target_reference(token)
        if not reference:
            continue
        allowed, reason = validate_target(reference)
        if not allowed:
            return reference, reason
    return None, None


def evaluate_command_safety(command):
    command = (command or "").strip()
    if not command:
        return False, "Command is empty."

    lowered = command.lower()
    for pattern in DANGEROUS_COMMAND_PATTERNS:
        if re.search(pattern, lowered):
            return False, f"Command matches blocked dangerous pattern: {pattern}"

    if SHELL_CONTROL_PATTERN.search(command):
        return False, "Shell control operators and redirection are blocked for demo safety."

    try:
        parts = shlex.split(command, posix=(os.name != "nt"))
    except ValueError as exc:
        return False, f"Command parsing failed: {exc}"

    if not parts:
        return False, "Command is empty after parsing."

    executable = os.path.basename(parts[0]).lower()
    if executable not in ALLOWED_COMMANDS:
        return False, f"Command '{executable}' is not in the demo allowlist."

    disallowed_reference, target_reason = _find_disallowed_target_reference(parts)
    if disallowed_reference:
        return False, f"Command references disallowed target '{disallowed_reference}': {target_reason}"

    return True, f"Command '{executable}' is allowed for demo use."


def log_command_event(log_file_path, command, status, reason=None, approved=None):
    if not log_file_path:
        return

    log_entry = {
        "agent_name": "Salah",
        "event_type": "command_safety",
        "command": command,
        "status": status,
        "approved": approved,
        "reason": reason,
    }

    with open(log_file_path, "r+") as log_file:
        log_data = json.load(log_file)
        log_data.setdefault("output", []).append(log_entry)
        log_file.seek(0)
        json.dump(log_data, log_file, indent=2)
        log_file.truncate()
