import json
import time
from agent import Agent
import shlex
import subprocess
from safety import evaluate_command_safety, log_command_event

try:
    import pexpect
except ImportError:
    pexpect = None

PEXPECT_EXCEPTION = pexpect.exceptions.ExceptionPexpect if pexpect else Exception

class Salah(Agent):
    def __init__(self, api_key, dry_run=False, human_approval=False, command_timeout_seconds=30):
        super().__init__("Salah", api_key)
        self.dry_run = dry_run
        self.human_approval = human_approval
        self.command_timeout_seconds = command_timeout_seconds

    def _approve_command(self, command):
        if not self.human_approval:
            return True
        response = input(f"Approve command for execution? y/N\n{command}\n> ")
        return response.strip().lower() == "y"

    def _prepare_command(self, command, log_file_path=None):
        allowed, reason = evaluate_command_safety(command)
        if not allowed:
            print(f"Rejected command: {command}\nReason: {reason}")
            log_command_event(log_file_path, command, "rejected", reason=reason, approved=False)
            return False, f"Rejected command: {command}\nReason: {reason}\n"

        if self.dry_run:
            print(f"DRY_RUN: would execute command: {command}")
            log_command_event(log_file_path, command, "dry-run only", reason=reason, approved=None)
            return False, f"DRY_RUN: would execute command: {command}\n"

        approved = self._approve_command(command)
        if not approved:
            reason = "Human approval denied or not provided."
            print(f"Rejected command: {command}\nReason: {reason}")
            log_command_event(log_file_path, command, "rejected", reason=reason, approved=False)
            return False, f"Rejected command: {command}\nReason: {reason}\n"

        log_command_event(log_file_path, command, "approved", reason=reason, approved=True)
        return True, ""

    def _terminate_child(self, child):
        if child.isalive():
            child.terminate(force=True)

    def execute_commands(self, commands, target_ip, scan_description, kofahi, ammar, rakan, log_file_path=None):
        output = ""
        executed_commands = []
        pending_commands = commands.copy()
        command_index = 0
        
        while command_index < len(commands):
            command = commands[command_index]
            should_execute, policy_output = self._prepare_command(command, log_file_path)
            output += policy_output
            if not should_execute:
                command_index += 1
                continue

            try:
                if pexpect is None:
                    dependency_message = "pexpect is required for command execution. Install dependencies on the Linux demo environment."
                    print(dependency_message)
                    output += dependency_message + "\n"
                    log_command_event(log_file_path, command, "rejected", reason=dependency_message, approved=True)
                    command_index += 1
                    continue

                output += f"Executing command: {command}\n"
                log_command_event(log_file_path, command, "executed", reason="Command execution started.", approved=True)
                child = pexpect.spawn(command, timeout=self.command_timeout_seconds, encoding='utf-8')
                print(output)
                executed_commands.append(command)
                pending_commands = commands[command_index+1:]
                
                command_output = ""
                monitor_interval = min(10, self.command_timeout_seconds)
                start_time = time.time()
                while True:
                    try:
                        child.expect('\r\n')
                        output_line = child.before
                        command_output += output_line + "\n"

                        if time.time() - start_time >= monitor_interval:
                            rakan_response = rakan.monitor_output(target_ip, scan_description, command_output, executed_commands, pending_commands, log_file_path)
                            if rakan_response["input_needed"]:
                                ammar_response = ammar.generate_input(target_ip, scan_description, command_output, pending_commands, log_file_path)
                                input_command = ammar_response["input"]

                                if input_command:
                                    input_allowed, input_reason = evaluate_command_safety(input_command)
                                    if input_allowed:
                                        command_index += 1
                                        print(f"Input: {input_command}")
                                        child.sendline(input_command)
                                    else:
                                        output += f"Rejected generated input command: {input_command}\nReason: {input_reason}\n"
                                        log_command_event(log_file_path, input_command, "rejected", reason=input_reason, approved=False)
                                        command_index += 1
                                        break
                                else:
                                    command_index += 1
                                    break
                            start_time = time.time()
                            command_output = ""
                            
                    except pexpect.TIMEOUT:
                        output_line = child.before
                        print(output_line)
                        command_output += output_line + "\n"
                        timeout_message = f"Command timed out after {self.command_timeout_seconds} seconds: {command}\n"
                        print(timeout_message)
                        output += command_output + timeout_message
                        log_command_event(log_file_path, command, "timed out", reason=timeout_message.strip(), approved=True)
                        self._terminate_child(child)
                        command_index += 1
                        break
                        
                    except pexpect.EOF:
                        output_line = child.before
                        print(output_line)
                        command_output += output_line + "\n"
                        output += command_output
                        command_index += 1
                        break
                    
            except PEXPECT_EXCEPTION as e:
                error_message = f"Error executing command: {command}\nError message: {str(e)}\n\n"
                context = f"Target IP: {target_ip}\nScan Description: {scan_description}\nCommand Output:\n{output}"
                kofahi_response = kofahi.handle_error(error_message, context, log_file_path)
                self.add_to_chat_history("Kofahi", "user", f"Error Message:\n{error_message}\n\nContext:\n{context}")
                self.add_to_chat_history("Kofahi", "assistant", json.dumps(kofahi_response))
                print("Error encountered. Kofahi's response:")
                print(json.dumps(kofahi_response, indent=2))
                if "fix" in kofahi_response:
                    fix_commands = kofahi_response["fix"]
                    print("Executing fix commands:")
                    for fix_command in fix_commands:
                        should_execute_fix, fix_policy_output = self._prepare_command(fix_command, log_file_path)
                        output += fix_policy_output
                        if not should_execute_fix:
                            continue
                        print(f"Executing command: {fix_command}")
                        try:
                            log_command_event(log_file_path, fix_command, "executed", reason="Fix command execution started.", approved=True)
                            fix_output = subprocess.check_output(
                                shlex.split(fix_command),
                                shell=False,
                                universal_newlines=True,
                                timeout=self.command_timeout_seconds
                            )
                            print(f"Command output: {fix_output}")
                        except subprocess.TimeoutExpired:
                            timeout_message = f"Fix command timed out after {self.command_timeout_seconds} seconds: {fix_command}"
                            print(timeout_message)
                            log_command_event(log_file_path, fix_command, "timed out", reason=timeout_message, approved=True)
                        except subprocess.CalledProcessError as e:
                            print(f"Error executing fix command: {fix_command}")
                            print(f"Error message: {e.output}")
                output += error_message
                command_index += 1
                
        return output
