"""Create a separate synthetic Git repository for the assignment demo."""

import argparse
import subprocess
import tempfile
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a synthetic Git repository with a committed feature branch.")
    parser.add_argument("destination", help="A new folder that does not already exist")
    destination = Path(parser.parse_args().destination).expanduser().resolve()
    try:
        destination.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error("The destination already exists. Choose a new folder; nothing was overwritten.")

    tests = destination / "tests"
    tests.mkdir()
    (destination / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    calculator = destination / "calculator.py"
    calculator.write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    (tests / "test_calculator.py").write_text(
        "import unittest\nfrom calculator import add\n\n"
        "class CalculatorTest(unittest.TestCase):\n"
        "    def test_add(self):\n"
        "        self.assertEqual(add(2, 3), 5)\n",
        encoding="utf-8",
    )
    try:
        with tempfile.TemporaryDirectory(prefix="change-impact-git-template-") as template:
            subprocess.run(
                ["git", "-c", f"init.templateDir={template}", "init", "-q", "-b", "main", str(destination)],
                check=True, timeout=20,
            )
        subprocess.run(["git", "-C", str(destination), "add", ".gitignore", "calculator.py", "tests"], check=True, timeout=20)
        commit_command = [
                "git", "-C", str(destination), "-c", "user.name=Demo",
                "-c", "user.email=demo@example.invalid", "-c", f"core.hooksPath={destination / 'no-hooks'}",
                "commit", "-q",
        ]
        trailer = "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
        subprocess.run([*commit_command, "-m", "Synthetic baseline", "-m", trailer], check=True, timeout=20)
        subprocess.run(
            ["git", "-C", str(destination), "switch", "-qc", "feature/changeimpact-demo"], check=True, timeout=20
        )
        calculator.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(destination), "add", "calculator.py"], check=True, timeout=20)
        subprocess.run([*commit_command, "-m", "Synthetic feature", "-m", trailer], check=True, timeout=20)
    except (OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Could not initialize the demo repository: {error}\nCreated files remain at {destination}.\n")
    print(f"Demo repository created: {destination}")
    print("Use base main and feature feature/changeimpact-demo; approve the unittest suite when prompted.")


if __name__ == "__main__":
    main()
