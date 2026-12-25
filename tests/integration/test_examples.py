"""The examples shown in the documentation run."""

import subprocess
import sys
from pathlib import Path

from conftest import app_path


def test_fill_form() -> None:
    """The scripted client fills in the form and exits cleanly."""
    script = Path(__file__).parents[2] / "examples" / "fill_form.py"
    result = subprocess.run(
        [sys.executable, str(script), str(app_path("wpf"))], capture_output=True, text=True, timeout=90, check=False
    )
    assert result.returncode == 0, result.stderr
    assert "value is now 'hello'" in result.stdout and "now checked" in result.stdout
