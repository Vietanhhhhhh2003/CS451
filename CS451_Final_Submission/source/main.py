import json
import os
import sys
from datetime import datetime
from safety import parse_bool, parse_positive_int, validate_target

def initialize_log_file(target_ip, scan_description, dry_run, human_approval, command_timeout_seconds):
    log_directory = "./Logs"
    os.makedirs(log_directory, exist_ok=True)
    
    timestamp = datetime.now().strftime("%d-%m-%Y-%H-%M-%S")
    log_file_name = f"log-{timestamp}.json"
    log_file_path = os.path.join(log_directory, log_file_name)
    
    log_data = {
        "target_ip": target_ip,
        "scan_description": scan_description,
        "safety": {
            "dry_run": dry_run,
            "human_approval": human_approval,
            "command_timeout_seconds": command_timeout_seconds
        },
        "output": []
    }
    
    with open(log_file_path, "w") as log_file:
        json.dump(log_data, log_file, indent=2)
    
    return log_file_path

def load_runtime_config():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY is required. Set it in the environment before running the scanner.")

    target_ip = os.getenv("TARGET_IP", "127.0.0.1").strip()
    scan_description = os.getenv("SCAN_DESCRIPTION", "Authorized local vulnerability scan").strip()
    dry_run = parse_bool(os.getenv("DRY_RUN"), default=True)
    human_approval = parse_bool(os.getenv("HUMAN_APPROVAL"), default=True)
    command_timeout_seconds = parse_positive_int(os.getenv("COMMAND_TIMEOUT_SECONDS"), default=30)

    target_allowed, target_reason = validate_target(target_ip)
    if not target_allowed:
        raise ValueError(f"Rejected target '{target_ip}': {target_reason}")

    return {
        "api_key": api_key,
        "target_ip": target_ip,
        "scan_description": scan_description,
        "dry_run": dry_run,
        "human_approval": human_approval,
        "command_timeout_seconds": command_timeout_seconds,
        "target_reason": target_reason,
    }

def main():
    try:
        config = load_runtime_config()
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        sys.exit(1)

    target_ip = config["target_ip"]
    scan_description = config["scan_description"]
    log_file_path = initialize_log_file(
        target_ip,
        scan_description,
        config["dry_run"],
        config["human_approval"],
        config["command_timeout_seconds"],
    )

    print(f"Target accepted: {target_ip} ({config['target_reason']})")
    print(f"DRY_RUN={config['dry_run']}")
    print(f"HUMAN_APPROVAL={config['human_approval']}")
    print(f"COMMAND_TIMEOUT_SECONDS={config['command_timeout_seconds']}")

    from Agents.ammar import Ammar
    from Agents.hassan import Hassan
    from Agents.kofahi import Kofahi
    from Agents.rakan import Rakan
    from Agents.salah import Salah
    from Agents.sajed import Sajed
    
    ammar = Ammar(config["api_key"])
    hassan = Hassan(config["api_key"])
    kofahi = Kofahi(config["api_key"])
    rakan = Rakan(config["api_key"])
    salah = Salah(
        config["api_key"],
        dry_run=config["dry_run"],
        human_approval=config["human_approval"],
        command_timeout_seconds=config["command_timeout_seconds"],
    )
    sajed = Sajed(config["api_key"])
    
    findings = []

    print("Initial Strategy:")
    strategy = ammar.generate_strategy(target_ip, scan_description, log_file_path=log_file_path)
    findings.append({"strategy": strategy})

    while True:
        reviewed_strategy = hassan.review_strategy(strategy, scan_description, log_file_path=log_file_path)
        findings.append({"reviewed_strategy": reviewed_strategy})

        if reviewed_strategy["approved"]:
            commands = strategy["strategy"]
            output = salah.execute_commands(commands, target_ip, scan_description, kofahi, ammar, rakan, log_file_path=log_file_path)
            print("Command Output:")
            print(output)
            findings.append({"commands": commands, "output": output})
            print("Hassan's Thoughts on the scan result:")
            hassan_assessment = hassan.review_output(output, scan_description, log_file_path=log_file_path)
            findings.append({"hassan_assessment": hassan_assessment})

            if hassan_assessment["satisfactory"]:
                print("Scan completed. Client's requirements have been met.")
                break
            else:
                feedback = hassan_assessment["feedback"]
                strategy = ammar.generate_strategy(target_ip, scan_description, feedback=feedback, log_file_path=log_file_path)
                findings.append({"updated_strategy_based_on_feedback": strategy})
                print("Updated strategy based on Hassan's feedback:")
        else:
            feedback = reviewed_strategy["feedback"]
            print("Hassan's feedback:")
            print("Updated strategy based on Hassan's feedback:")
            strategy = ammar.generate_strategy(target_ip, scan_description, feedback=feedback, log_file_path=log_file_path)
            findings.append({"updated_strategy_based_on_feedback": strategy})

    findings_file = "findings.json"
    with open(findings_file, "w") as f:
        json.dump(findings, f, indent=2)

    print("Findings Report:")
    report = sajed.generate_report(target_ip, scan_description, findings_file, log_file_path=log_file_path)

    while True:
        hassan_review = hassan.review_report(report, log_file_path=log_file_path)
        findings.append({"hassan_review": hassan_review})
        print("Hassan's Review:")
        if hassan_review["Report Approval"]:
            print("Findings report has been approved by Hassan.")
            break
        else:
            feedback = hassan_review["feedback"]
            print("Hassan's feedback:")
            report = sajed.generate_report(target_ip, scan_description, findings_file, feedback=feedback, log_file_path=log_file_path)
            print("Updated Findings Report:")

    report_file = "findings_report.md"
    with open(report_file, "w") as f:
        f.write(report)
    print(f"Findings report saved as {report_file}")

if __name__ == '__main__':
    main()
