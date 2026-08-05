"""User interaction module for clone workflow."""

import os
from pathlib import Path


def confirm_clone() -> bool:
    """
    Prompt user for yes/no confirmation to clone the repository.
    
    Returns:
        bool: True if user confirms, False otherwise.
    """
    while True:
        response = input("\n[?] Would you like to clone this repository? (yes/no): ").strip().lower()
        if response in ("yes", "y"):
            return True
        elif response in ("no", "n"):
            return False
        else:
            print("[!] Please enter 'yes' or 'no'.")


def get_target_directory() -> str:
    """
    Prompt user for target directory path and validate it.
    
    Returns:
        str: Valid target directory path.
        
    Raises:
        ValueError: If directory path is invalid or not writable.
    """
    while True:
        target = input("\n[?] Enter target directory path (or press Enter for current directory): ").strip()
        
        # Default to current directory if empty
        if not target:
            target = "."
        
        # Expand user home directory
        target = os.path.expanduser(target)
        
        # Validate the path
        try:
            target_path = Path(target)
            
            # Check if path exists
            if target_path.exists():
                # If it exists, check if it's a directory
                if not target_path.is_dir():
                    print(f"[!] Error: '{target}' is not a directory.")
                    continue
                
                # Check if directory is writable
                if not os.access(target_path, os.W_OK):
                    print(f"[!] Error: No write permission for '{target}'.")
                    continue
                
                # Warn if directory is not empty
                if list(target_path.iterdir()):
                    response = input(f"[!] Directory '{target}' is not empty. Continue? (yes/no): ").strip().lower()
                    if response not in ("yes", "y"):
                        continue
            else:
                # If path doesn't exist, check if parent directory is writable
                parent = target_path.parent
                if not parent.exists():
                    print(f"[!] Error: Parent directory '{parent}' does not exist.")
                    continue
                
                if not os.access(parent, os.W_OK):
                    print(f"[!] Error: No write permission for parent directory '{parent}'.")
                    continue
            
            return target
        except Exception as e:
            print(f"[!] Error validating path: {e}")
            continue
