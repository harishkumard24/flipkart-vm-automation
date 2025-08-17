import subprocess
import sys

def run_remote_command(host, username, command, cwd=None):
    """
    Executes a shell command on the remote server via SSH.

    Args:
        host (str): The IP address or hostname of the remote server.
        username (str): The username for SSH connection.
        command (str): The shell command to execute on the remote server.
        cwd (str, optional): The current working directory to 'cd' into
                             before executing the command on the remote server.

    Returns:
        str: The standard output from the remote command.

    Raises:
        RuntimeError: If the remote command fails (returns a non-zero exit code).
    """
    full_command = f"ssh {username}@{host} \"{f'cd {cwd} && ' if cwd else ''}{command}\""
    print(f"\n[INFO] Executing remote command: '{command}' on {host} (CWD: {cwd if cwd else 'default'})")

    process = subprocess.run(full_command, shell=True, capture_output=True, text=True)

    if process.returncode != 0:
        print(f"[ERROR] Remote command failed on {host}.")
        print(f"[ERROR] STDOUT:\n{process.stdout.strip()}")
        print(f"[ERROR] STDERR:\n{process.stderr.strip()}")
        raise RuntimeError(f"Remote command failed with exit code {process.returncode}")

    if process.stdout.strip():
        print(f"[SUCCESS] STDOUT:\n{process.stdout.strip()}")
    else:
        print("[SUCCESS] Command executed with no stdout.")

    return process.stdout.strip()

def automate_cleanup(
    ssh_host,
    ssh_username,
    base_data_dir="/data/1",
    target_subdir="Harish"
):
    """
    Automates the navigation and cleanup steps on the remote server.

    Args:
        ssh_host (str): The IP address or hostname of the remote server.
        ssh_username (str): The username for SSH connection.
        base_data_dir (str): The base directory /data/1.
        target_subdir (str): The subdirectory Harish.
    """
    full_remote_path = f"{base_data_dir}/{target_subdir}"

    print(f"\n--- Starting Remote Cleanup Automation on {ssh_host} ---")
    print(f"Target directory for cleanup: {full_remote_path}")

    try:
        # cd /data/1
        print("\n[STEP 1] Navigating to /data/1 and listing contents...")
        run_remote_command(ssh_host, ssh_username, "ls", cwd=base_data_dir)

        # cd Harish
        # The run_remote_command handles changing to the full path for subsequent commands.
        print(f"\n[STEP 2] Navigating to {full_remote_path} and listing contents...")
        run_remote_command(ssh_host, ssh_username, "ls", cwd=full_remote_path)

        # Cleanup commands
        print("\n--- [STEP 3] Initiating cleanup of specified files and directories ---")
        cleanup_commands = [
            "rm -rf x*",
            "rm -rf *-error.csv",
            "rm -rf *-analytics.csv",
            "rm -rf *-errors",
            "rm -rf *temp",
            "rm -rf *-failed.csv",
            "rm -rf *-success.csv",
            "rm -rf *-update.csv",
            "rm -rf *-ssp.csv",
            "rm -rf *input.csv"
        ]

        for cmd in cleanup_commands:
            run_remote_command(ssh_host, ssh_username, cmd, cwd=full_remote_path)

        print("\n--- Cleanup Automation Finished Successfully! ---")

    except Exception as e:
        print(f"\n[CRITICAL ERROR] Automation script failed: {e}")
        sys.exit(1) # Exit with a non-zero status code to indicate failure

if __name__ == "__main__":
    # --- GLOBAL CONFIGURATION ---
    SSH_HOST = "10.50.66.141"
    SSH_USERNAME = "harishkumard.vc" # Your confirmed username

    print("Running Cleanup Automation...")
    automate_cleanup(
        ssh_host=SSH_HOST,
        ssh_username=SSH_USERNAME
    )
