import os
import sys
import subprocess
import shutil
import glob
import argparse
import time # Import time for potential minor delays if needed, or for debugging

# --- Configuration ---
# Assuming final_retail_seeding.py is in the same directory where this script runs
ORIGINAL_FINAL_RETAIL_SCRIPT_NAME = "final_retail_seeding.py"
TEMP_FINAL_RETAIL_SCRIPT_NAME = "final_retail_seeding_temp.py" # New temporary script name
WORKING_DIRECTORY = "/data/1/Harish"
SCREEN_SESSION_NAME = "harish_python_processing_session" # Name for screen if you use it manually

# --- Helper Function to Run Shell Commands ---
def run_command(command_parts, check_error=True, capture_output=False, shell=False):
    """
    Executes a shell command using subprocess, compatible with Python 3.5.x.
    Args:
        command_parts (list or str): List of command and its arguments, or a single string if shell=True.
        check_error (bool): If True, raise an exception if command returns non-zero exit code.
        capture_output (bool): If True, capture stdout/stderr instead of printing to console.
        shell (bool): If True, execute command through the shell (e.g., for pipes, wildcards).
    Returns:
        subprocess.CompletedProcess object.
    """
    print("Executing: {}".format(' '.join(command_parts) if isinstance(command_parts, list) else command_parts))
    
    # --- Python 3.5.x COMPATIBILITY ADJUSTMENTS for subprocess.run ---
    process_kwargs = {
        'check': check_error,
        'shell': shell,
        'universal_newlines': True # Use universal_newlines=True instead of text=True for Python < 3.7
    }

    if capture_output:
        process_kwargs['stdout'] = subprocess.PIPE
        process_kwargs['stderr'] = subprocess.PIPE
    else:
        # Default behavior: inherit parent's stdout/stderr
        process_kwargs['stdout'] = None
        process_kwargs['stderr'] = None

    try:
        result = subprocess.run(
            command_parts,
            **process_kwargs # Unpack the dictionary into keyword arguments
        )
        
        # Manually print captured output if capture_output was True
        if capture_output:
            if result.stdout:
                print("STDOUT:\n{}".format(result.stdout.strip()))
            if result.stderr:
                print("STDERR:\n{}".format(result.stderr.strip()))
        return result
    except subprocess.CalledProcessError as e:
        print("Error executing command: {}".format(e))
        # Access stdout/stderr from the CalledProcessError object directly
        if e.stdout:
            print("STDOUT: {}".format(e.stdout.strip()))
        if e.stderr:
            print("STDERR: {}".format(e.stderr.strip()))
        sys.exit(1)
    except FileNotFoundError:
        print("Error: Command not found. Make sure '{}' is in your PATH.".format(command_parts[0]))
        sys.exit(1)


# --- Main Automation Function ---
def run_automation(main_data_file, lines_per_split):
    print("---------------------------------------------------")
    print("Starting Python automation workflow for: {}".format(main_data_file))
    print("Lines per split chunk: {} lines".format(lines_per_split))
    print("---------------------------------------------------")

    # Change to the working directory
    try:
        os.chdir(WORKING_DIRECTORY)
        print("Changed working directory to: {}".format(os.getcwd()))
    except FileNotFoundError:
        print("Error: Working directory '{}' not found.".format(WORKING_DIRECTORY))
        sys.exit(1)
    except Exception as e:
        print("Error changing directory: {}".format(e))
        sys.exit(1)

    # 1. Initial Cleanup of Previous Run Artifacts
    print("\n1. Cleaning up previous run artifacts...")
    cleanup_patterns = [
        "x*",           # Removes split files from previous runs
        "*-error.csv",
        "*-analytics.csv",
        "*-errors",
        "*temp",        # Removes temporary directories/files from previous runs
        "*-failed.csv",
        "*-success.csv",
        "*-update.csv",
        "*-ssp.csv",
        "*input.csv",   # Removes input file lists and consolidated input files from previous runs
        TEMP_FINAL_RETAIL_SCRIPT_NAME # Clean up the temp patched script too
    ]
    for pattern in cleanup_patterns:
        for item in glob.glob(pattern):
            try:
                if os.path.isfile(item) or os.path.islink(item):
                    os.remove(item)
                    print("  Removed file: {}".format(item))
                elif os.path.isdir(item):
                    shutil.rmtree(item)
                    print("  Removed directory: {}".format(item))
            except OSError as e:
                print("  Error removing {}: {}".format(item, e))
    print("Cleanup complete.")

    # 2. Prepare the Data for Processing
    print("\n2. Preparing data for processing...")
    # Check if original final_retail_seeding.py exists
    if not os.path.exists(ORIGINAL_FINAL_RETAIL_SCRIPT_NAME):
        print("Error: Original processing script '{}' not found in '{}'.".format(ORIGINAL_FINAL_RETAIL_SCRIPT_NAME, WORKING_DIRECTORY))
        sys.exit(1)

    # Create a temporary, patched version of final_retail_seeding.py
    print("Creating a temporary patched version of '{}'...".format(ORIGINAL_FINAL_RETAIL_SCRIPT_NAME))
    try:
        with open(ORIGINAL_FINAL_RETAIL_SCRIPT_NAME, 'r', encoding='utf-8') as f_in:
            script_content = f_in.read()

        # Perform the replacement for Python 3 compatibility
        # Replace 'from urllib import quote' with 'from urllib.parse import quote'
        modified_script_content = script_content.replace(
            "from urllib import quote",
            "from urllib.parse import quote"
        )
        
        # Add a comment to indicate it's a patched version
        modified_script_content = "# This is a temporary, patched version generated by retail_script.py\n" + modified_script_content

        with open(TEMP_FINAL_RETAIL_SCRIPT_NAME, 'w', encoding='utf-8') as f_out:
            f_out.write(modified_script_content)
        print("Temporary patched script created as '{}'.".format(TEMP_FINAL_RETAIL_SCRIPT_NAME))
    except Exception as e:
        print("Error creating temporary patched script: {}".format(e))
        sys.exit(1)

    # Count lines in the main dataset
    run_command(['wc', '-l', main_data_file])

    # Create 'temp' directory
    os.makedirs('temp', exist_ok=True)
    print("Created 'temp' directory.")

    # Split the main data file
    run_command(['split', '-l', str(lines_per_split), main_data_file])
    print("Split '{}' into chunks of {} lines.".format(main_data_file, lines_per_split))

    # Create 'input' file with list of split filenames
    split_files = sorted(glob.glob("x*"))
    if not split_files:
        print("Error: No split files (x*) found after splitting '{}'. Check input file or split command.".format(main_data_file))
        sys.exit(1)

    with open('input', 'w', encoding='utf-8') as f:
        for sf in split_files:
            f.write(sf + '\n')
    print("Created 'input' file with list of split filenames.")

    # Display content of 'xaa' and 'input' file
    if 'xaa' in split_files:
        print("\nShowing content of 'xaa' (first split file):")
        with open('xaa', 'r', encoding='utf-8') as f:
            content = f.read()
            # Remove BOM character if present, to avoid print errors
            if content.startswith('\ufeff'):
                content = content[1:]
            print(content)
    else:
        print("Warning: 'xaa' not found. Cannot display its content.")

    print("Content of 'input' file (list of files to process):")
    with open('input', 'r', encoding='utf-8') as f:
        print(f.read())
    print("Data preparation complete.")

    # 3. Running the Data Processing Script (Parallel Execution)
    print("\n3. Starting data processing...")
    print("Launching 'python3 {}' for each chunk in parallel.".format(TEMP_FINAL_RETAIL_SCRIPT_NAME))
    print("Output from parallel processes will interleave. Waiting for all to finish...")
    print("---------------------------------------------------")

    running_processes = []
    with open('input', 'r', encoding='utf-8') as f:
        for line in f:
            input_file = line.strip()
            if input_file: # Ensure line is not empty
                print("Launching: {}".format(input_file))
                # Use subprocess.Popen to run in parallel
                # stdout=None, stderr=None means output streams directly to the console
                proc = subprocess.Popen(
                    ['python3', TEMP_FINAL_RETAIL_SCRIPT_NAME, input_file],
                    stdout=None,
                    stderr=None,
                    universal_newlines=True # Ensure correct text handling for older Pythons
                )
                running_processes.append(proc)
    
    # Wait for all launched processes to complete
    for i, proc in enumerate(running_processes):
        proc.wait() # This will block until the current process finishes
        if proc.returncode != 0:
            print("WARNING: A parallel processing script (PID {}) finished with non-zero exit code {}.".format(proc.pid, proc.returncode))
            print("         Check output above for errors from that specific process.")
        else:
            print("INFO: A parallel processing script (PID {}) completed successfully.".format(proc.pid))
    
    print("---------------------------------------------------")
    print("All parallel processing scripts finished.")
    print("Proceeding to consolidate results.")

    # 4. Consolidating Results
    print("\n4. Consolidating Results...")
    consolidation_map = {
        "*success.csv": "successinput.csv",
        "*errors":      "errorinput.csv",
        "*failed.csv":  "failedinput.csv"
    }

    for pattern, output_file in consolidation_map.items():
        # Combine files using Python's file operations
        combined_content = []
        source_files = glob.glob(pattern)
        if not source_files:
            print("  Warning: No files matching '{}' found for consolidation. '{}' will be empty or not created.".format(pattern, output_file))
            open(output_file, 'w', encoding='utf-8').close() # Create empty file if no sources
            continue

        for sf in sorted(source_files): # Sort for consistent order
            try:
                with open(sf, 'r', encoding='utf-8') as f_in:
                    combined_content.append(f_in.read())
            except Exception as e:
                print("  Error reading {} for consolidation: {}".format(sf, e))

        with open(output_file, 'w', encoding='utf-8') as f_out:
            f_out.write("".join(combined_content))
        print("  Consolidated files matching '{}' into '{}'.".format(pattern, output_file))

    # Display content of successinput.csv for verification
    if os.path.exists('successinput.csv'):
        print("\nShowing content of 'successinput.csv':")
        with open('successinput.csv', 'r', encoding='utf-8') as f:
            print(f.read())

    print("Consolidation complete.")

    # --- Clean up the temporary patched script ---
    try:
        if os.path.exists(TEMP_FINAL_RETAIL_SCRIPT_NAME):
            os.remove(TEMP_FINAL_RETAIL_SCRIPT_NAME)
            print("\nRemoved temporary patched script: {}".format(TEMP_FINAL_RETAIL_SCRIPT_NAME))
    except OSError as e:
        print("Error removing temporary patched script {}: {}".format(TEMP_FINAL_RETAIL_SCRIPT_NAME, e))


    print("\n---------------------------------------------------")
    print("Automated processing workflow finished successfully!")
    print("All generated intermediate and consolidated files remain on the VM in {}".format(WORKING_DIRECTORY))
    print("Remember to manually extract your consolidated files (errorinput.csv, successinput.csv, failedinput.csv) via SCP from your local machine.")
    print("---------------------------------------------------")

# --- Command Line Argument Parsing ---
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Automate data processing workflow on a VM.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "main_data_filename",
        help="The name of the main large CSV data file (e.g., Transactional_120Days_15Jul_remain.csv)"
    )
    parser.add_argument(
        "split_lines_number",
        type=int,
        help="The number of lines for each split file (e.g., 6)"
    )

    args = parser.parse_args()
    run_automation(args.main_data_filename, args.split_lines_number)
