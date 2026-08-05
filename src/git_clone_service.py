"""Git clone service for repository cloning operations."""

import os
import subprocess
from pathlib import Path
from typing import Tuple


def construct_clone_url(owner: str, repo: str) -> str:
    """
    Construct the git clone URL for a GitHub repository.
    
    Uses GITHUB_PERSONAL_ACCESS_TOKEN if available for authentication.
    
    Args:
        owner: Repository owner
        repo: Repository name
        
    Returns:
        str: Git clone URL (HTTPS with token if available)
    """
    token = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN")
    
    if token:
        # Use authenticated HTTPS URL with token
        return f"https://{token}@github.com/{owner}/{repo}.git"
    else:
        # Use public HTTPS URL
        return f"https://github.com/{owner}/{repo}.git"


def validate_target_directory(target_dir: str) -> Tuple[bool, str]:
    """
    Validate that the target directory is suitable for cloning.
    
    Args:
        target_dir: Target directory path
        
    Returns:
        Tuple[bool, str]: (is_valid, error_message)
    """
    try:
        target_path = Path(target_dir).expanduser().resolve()
        
        # Check if parent directory exists and is writable
        if not target_path.exists():
            parent = target_path.parent
            if not parent.exists():
                return False, f"Parent directory does not exist: {parent}"
            if not os.access(parent, os.W_OK):
                return False, f"No write permission for parent directory: {parent}"
        else:
            # If target exists, it must be a directory
            if not target_path.is_dir():
                return False, f"Target path exists but is not a directory: {target_dir}"
            # Check write permission
            if not os.access(target_path, os.W_OK):
                return False, f"No write permission for directory: {target_dir}"
        
        return True, ""
    except Exception as e:
        return False, f"Error validating directory: {e}"


def clone_repository(owner: str, repo: str, target_dir: str) -> Tuple[bool, str]:
    """
    Clone a GitHub repository to the target directory.
    
    Args:
        owner: Repository owner
        repo: Repository name
        target_dir: Target directory path
        
    Returns:
        Tuple[bool, str]: (success, message)
    """
    # Validate target directory
    is_valid, error_msg = validate_target_directory(target_dir)
    if not is_valid:
        return False, error_msg
    
    # Construct clone URL
    clone_url = construct_clone_url(owner, repo)
    
    # Determine clone destination
    target_path = Path(target_dir).expanduser().resolve()
    if target_path.exists() and list(target_path.iterdir()):
        # If target directory is not empty, clone into a subdirectory
        clone_dest = target_path / repo
    else:
        # If target is empty or doesn't exist, clone directly into it
        clone_dest = target_path
    
    try:
        # Execute git clone
        result = subprocess.run(
            ["git", "clone", clone_url, str(clone_dest)],
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
        )
        
        if result.returncode == 0:
            return True, f"Repository cloned successfully to: {clone_dest}"
        else:
            error_output = result.stderr or result.stdout
            return False, f"Git clone failed: {error_output}"
    except FileNotFoundError:
        return False, "Git is not installed or not in PATH"
    except subprocess.TimeoutExpired:
        return False, "Clone operation timed out (exceeded 5 minutes)"
    except Exception as e:
        return False, f"Clone operation failed: {e}"
