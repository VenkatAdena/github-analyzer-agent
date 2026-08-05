"""Unit tests for user prompt module."""

import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from src.user_prompt import confirm_clone, get_target_directory


class TestConfirmClone:
    """Tests for confirm_clone function."""

    def test_confirm_clone_yes(self):
        """Test user confirms with 'yes'."""
        with patch("builtins.input", return_value="yes"):
            assert confirm_clone() is True

    def test_confirm_clone_y(self):
        """Test user confirms with 'y'."""
        with patch("builtins.input", return_value="y"):
            assert confirm_clone() is True

    def test_confirm_clone_no(self):
        """Test user declines with 'no'."""
        with patch("builtins.input", return_value="no"):
            assert confirm_clone() is False

    def test_confirm_clone_n(self):
        """Test user declines with 'n'."""
        with patch("builtins.input", return_value="n"):
            assert confirm_clone() is False

    def test_confirm_clone_case_insensitive(self):
        """Test case insensitivity."""
        with patch("builtins.input", return_value="YES"):
            assert confirm_clone() is True

        with patch("builtins.input", return_value="No"):
            assert confirm_clone() is False

    def test_confirm_clone_invalid_then_valid(self):
        """Test invalid input followed by valid input."""
        with patch("builtins.input", side_effect=["maybe", "yes"]):
            with patch("builtins.print"):  # Suppress print output
                assert confirm_clone() is True


class TestGetTargetDirectory:
    """Tests for get_target_directory function."""

    def test_get_target_directory_current_dir(self):
        """Test default to current directory."""
        with patch("builtins.input", return_value=""):
            result = get_target_directory()
            assert result == "."

    def test_get_target_directory_valid_path(self):
        """Test with valid existing directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("builtins.input", return_value=tmpdir):
                result = get_target_directory()
                assert result == tmpdir

    def test_get_target_directory_expanduser(self):
        """Test tilde expansion."""
        home = os.path.expanduser("~")
        with patch("builtins.input", return_value="~"):
            result = get_target_directory()
            assert result == home

    def test_get_target_directory_not_writable(self):
        """Test with non-writable directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Make directory read-only
            os.chmod(tmpdir, 0o444)
            try:
                with patch("builtins.input", side_effect=[tmpdir, "."]):
                    with patch("builtins.print"):  # Suppress error output
                        result = get_target_directory()
                        assert result == "."
            finally:
                # Restore permissions for cleanup
                os.chmod(tmpdir, 0o755)

    def test_get_target_directory_nonexistent_parent(self):
        """Test with path whose parent doesn't exist."""
        nonexistent = "/nonexistent/path/that/does/not/exist/target"
        with patch("builtins.input", side_effect=[nonexistent, "."]):
            with patch("builtins.print"):  # Suppress error output
                result = get_target_directory()
                assert result == "."

    def test_get_target_directory_file_not_dir(self):
        """Test with path that is a file, not a directory."""
        with tempfile.NamedTemporaryFile() as tmpfile:
            with patch("builtins.input", side_effect=[tmpfile.name, "."]):
                with patch("builtins.print"):  # Suppress error output
                    result = get_target_directory()
                    assert result == "."

    def test_get_target_directory_nonempty_dir_yes(self):
        """Test with non-empty directory and user confirms."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a file in the directory
            Path(tmpdir, "test.txt").touch()
            with patch("builtins.input", side_effect=[tmpdir, "yes"]):
                result = get_target_directory()
                assert result == tmpdir

    def test_get_target_directory_nonempty_dir_no(self):
        """Test with non-empty directory and user declines."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a file in the directory
            Path(tmpdir, "test.txt").touch()
            with tempfile.TemporaryDirectory() as tmpdir2:
                with patch("builtins.input", side_effect=[tmpdir, "no", tmpdir2]):
                    with patch("builtins.print"):  # Suppress output
                        result = get_target_directory()
                        assert result == tmpdir2
