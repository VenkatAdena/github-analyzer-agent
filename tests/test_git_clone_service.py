"""Unit tests for git clone service module."""

import os
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from src.git_clone_service import (
    construct_clone_url,
    validate_target_directory,
    clone_repository,
)


class TestConstructCloneUrl:
    """Tests for construct_clone_url function."""

    def test_construct_clone_url_with_token(self):
        """Test URL construction with GitHub token."""
        with patch.dict(os.environ, {"GITHUB_PERSONAL_ACCESS_TOKEN": "test_token_123"}):
            url = construct_clone_url("owner", "repo")
            assert url == "https://test_token_123@github.com/owner/repo.git"

    def test_construct_clone_url_without_token(self):
        """Test URL construction without GitHub token."""
        with patch.dict(os.environ, {}, clear=False):
            # Remove token if it exists
            os.environ.pop("GITHUB_PERSONAL_ACCESS_TOKEN", None)
            url = construct_clone_url("owner", "repo")
            assert url == "https://github.com/owner/repo.git"

    def test_construct_clone_url_special_chars(self):
        """Test URL construction with special characters in owner/repo."""
        with patch.dict(os.environ, {"GITHUB_PERSONAL_ACCESS_TOKEN": "token"}):
            url = construct_clone_url("my-org", "my-repo-name")
            assert url == "https://token@github.com/my-org/my-repo-name.git"


class TestValidateTargetDirectory:
    """Tests for validate_target_directory function."""

    def test_validate_existing_writable_directory(self):
        """Test validation of existing writable directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            is_valid, error = validate_target_directory(tmpdir)
            assert is_valid is True
            assert error == ""

    def test_validate_nonexistent_directory_writable_parent(self):
        """Test validation of non-existent directory with writable parent."""
        with tempfile.TemporaryDirectory() as tmpdir:
            new_dir = os.path.join(tmpdir, "new_repo")
            is_valid, error = validate_target_directory(new_dir)
            assert is_valid is True
            assert error == ""

    def test_validate_nonexistent_parent(self):
        """Test validation fails when parent doesn't exist."""
        nonexistent = "/nonexistent/path/that/does/not/exist/repo"
        is_valid, error = validate_target_directory(nonexistent)
        assert is_valid is False
        assert "Parent directory does not exist" in error

    def test_validate_file_not_directory(self):
        """Test validation fails when path is a file."""
        with tempfile.NamedTemporaryFile() as tmpfile:
            is_valid, error = validate_target_directory(tmpfile.name)
            assert is_valid is False
            assert "not a directory" in error

    def test_validate_no_write_permission(self):
        """Test validation fails when no write permission."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Make directory read-only
            os.chmod(tmpdir, 0o444)
            try:
                is_valid, error = validate_target_directory(tmpdir)
                assert is_valid is False
                assert "No write permission" in error
            finally:
                # Restore permissions for cleanup
                os.chmod(tmpdir, 0o755)

    def test_validate_expanduser(self):
        """Test that tilde is expanded."""
        with patch("pathlib.Path.expanduser") as mock_expand:
            mock_expand.return_value = Path("/home/user")
            with patch("pathlib.Path.resolve") as mock_resolve:
                mock_resolve.return_value = Path("/home/user")
                with patch("pathlib.Path.exists", return_value=True):
                    with patch("pathlib.Path.is_dir", return_value=True):
                        with patch("os.access", return_value=True):
                            is_valid, error = validate_target_directory("~/mydir")
                            assert is_valid is True


class TestCloneRepository:
    """Tests for clone_repository function."""

    def test_clone_repository_success(self):
        """Test successful clone operation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0, stderr="", stdout="")
                success, message = clone_repository("owner", "repo", tmpdir)
                assert success is True
                assert "cloned successfully" in message

    def test_clone_repository_git_not_found(self):
        """Test clone fails when git is not installed."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("subprocess.run", side_effect=FileNotFoundError()):
                success, message = clone_repository("owner", "repo", tmpdir)
                assert success is False
                assert "Git is not installed" in message

    def test_clone_repository_timeout(self):
        """Test clone fails on timeout."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("subprocess.run", side_effect=TimeoutError()):
                success, message = clone_repository("owner", "repo", tmpdir)
                assert success is False
                assert "timed out" in message

    def test_clone_repository_git_error(self):
        """Test clone fails with git error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(
                    returncode=1,
                    stderr="fatal: repository not found",
                    stdout=""
                )
                success, message = clone_repository("owner", "repo", tmpdir)
                assert success is False
                assert "Git clone failed" in message

    def test_clone_repository_invalid_target(self):
        """Test clone fails with invalid target directory."""
        success, message = clone_repository("owner", "repo", "/nonexistent/path/that/does/not/exist")
        assert success is False
        assert "Parent directory does not exist" in message

    def test_clone_repository_into_empty_dir(self):
        """Test clone into empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0, stderr="", stdout="")
                success, message = clone_repository("owner", "repo", tmpdir)
                assert success is True
                # Verify git clone was called with correct arguments
                call_args = mock_run.call_args
                assert "git" in call_args[0][0]
                assert "clone" in call_args[0][0]

    def test_clone_repository_into_nonempty_dir(self):
        """Test clone into non-empty directory creates subdirectory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a file in the directory
            Path(tmpdir, "existing.txt").touch()
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0, stderr="", stdout="")
                success, message = clone_repository("owner", "repo", tmpdir)
                assert success is True
                # Verify git clone was called with repo subdirectory
                call_args = mock_run.call_args
                assert "repo" in str(call_args[0][0][-1])

    def test_clone_repository_uses_token(self):
        """Test that clone uses token from environment."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch.dict(os.environ, {"GITHUB_PERSONAL_ACCESS_TOKEN": "test_token"}):
                with patch("subprocess.run") as mock_run:
                    mock_run.return_value = MagicMock(returncode=0, stderr="", stdout="")
                    clone_repository("owner", "repo", tmpdir)
                    # Verify token is in the URL
                    call_args = mock_run.call_args
                    url = call_args[0][0][2]  # Third argument is the URL
                    assert "test_token" in url
