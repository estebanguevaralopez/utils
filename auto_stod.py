#!/usr/intel/bin/python3.11.1

import subprocess
import argparse
import logging
import math
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def run_stodstatus_command(path):
    """Query STOD status for a given path."""
    command = f"stodstatus areas --fields Path,SizeGB,UsageGB,CreatedTimeFull,Duration,ExpirationTimeFull,Owner,Status --for csv \"path=='{path}'\""
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        logging.error(f"Error running command '{command}': {e}")
        return ""

def parse_status_output(output):
    """Parse stodstatus output to extract status information."""
    lines = output.split('\n')
    if len(lines) < 2:
        return None  # Return None if only header is present
    headers = lines[0].split(',')
    values = lines[1].split(',')
    data = dict(zip(headers, values))
    return {
        "Path": data.get("Path", ""),
        "Status": data.get("Status", ""),
        "ExpirationTimeFull": data.get("ExpirationTimeFull", ""),
        "Duration": data.get("Duration", "")
    }

def extend_stod(path, duration_days):
    """Extend the expiration of an active STOD area."""
    command = f"stod extend --path {path} --duration {duration_days}d"
    try:
        subprocess.run(command, shell=True, check=True)
        logging.info(f"Successfully extended disk for {duration_days} days")
        return True
    except subprocess.CalledProcessError as e:
        logging.error(f"Failed to extend disk: {e}")
        return False

def reactivate_stod(path, duration_days):
    """Reactivate an expired STOD area."""
    command = f"stod activate-area --path {path} --duration {duration_days}d"
    try:
        subprocess.run(command, shell=True, check=True)
        logging.info(f"Successfully reactivated disk for {duration_days} days")
        return True
    except subprocess.CalledProcessError as e:
        logging.error(f"Failed to reactivate disk: {e}")
        return False

def get_days_until_expiration(expiration_time_str):
    """Return the number of days until expiration as a float."""
    try:
        expiration_time = datetime.strptime(expiration_time_str, "%m/%d/%Y %H:%M:%S")
        time_until_expiration = expiration_time - datetime.now()
        return time_until_expiration.total_seconds() / 86400
    except Exception as e:
        logging.error(f"Error parsing expiration time '{expiration_time_str}': {e}")
        return None

def auto_manage(path):
    """Automatically extend or reactivate a disk based on its current status.
    
    - If disk is Active and within 10 days of expiring: extends by (60 - days left)
    - If disk is Expired: reactivates for 60 days
    - Otherwise: no action taken
    """
    # Query and parse disk status
    output = run_stodstatus_command(path)
    status_info = parse_status_output(output)
    
    if not status_info:
        logging.error(f"Cannot auto-manage {path} - status check failed")
        return False
    
    # Log current status
    logging.info(f"Current Status: {status_info['Status']}")
    logging.info(f"Duration: {status_info['Duration']}")
    logging.info(f"Expiration: {status_info['ExpirationTimeFull']}")
    
    status = status_info["Status"]
    expiration_time = status_info["ExpirationTimeFull"]
    
    if status == "Active":
        if not expiration_time:
            logging.warning("Active disk has no expiration time - no action taken")
            return False

        days_left = get_days_until_expiration(expiration_time)
        if days_left is None:
            logging.error("Cannot determine days until expiration - no action taken")
            return False

        logging.info(f"Days until expiration: {days_left:.2f}")

        # If expiration is within 10 days, extend enough to bring total remaining time to ~60 days.
        if days_left <= 10:
            extension_days = max(1, math.ceil(60 - days_left))
            logging.info(
                f"Disk is within 10 days of expiring - extending for {extension_days} days"
            )
            return extend_stod(path, extension_days)
        else:
            logging.info(f"Disk is not close to expiring - no action needed")
            return True
    elif status == "Expired":
        logging.info(f"Disk is Expired - reactivating for 60 days")
        return reactivate_stod(path, 60)
    else:
        logging.warning(f"Disk has status '{status}' - no action taken")
        return False

def main():
    parser = argparse.ArgumentParser(
        description="""STOD Disk Lifecycle Manager
        
Automatically manages STOD disk lifecycle:
    - Extends Active disks by (60 - days left) if within 10 days of expiring
  - Reactivates Expired disks for 60 days
  - Displays disk status information""",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  %(prog)s /nfs/site/disks/mydisk
        """
    )
    
    parser.add_argument("path", help="The STOD path to manage")
    
    args = parser.parse_args()
    
    logging.info(f"=== STOD Lifecycle Management - {datetime.now()} ===")
    
    # Auto-manage the disk
    if auto_manage(args.path):
        logging.info("=== Operation completed successfully ===")
        return 0
    else:
        logging.error("=== Operation completed with errors ===")
        return 1

if __name__ == "__main__":
    exit(main())
