"""プロジェクト全体の Lint & Format & Type チェック実行スクリプト (Python & Markdown)."""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
VENV_BIN = ROOT_DIR / ".venv" / "bin"
RUFF_BIN = VENV_BIN / "ruff" if (VENV_BIN / "ruff").exists() else Path("ruff")


def run_cmd(cmd: list[str], title: str) -> bool:
    print(f"\n--- {title} ---")
    print(f"Running: {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=ROOT_DIR)
    if res.returncode == 0:
        print(f"✓ {title} passed.")
        return True
    else:
        print(f"✗ {title} failed (exit code: {res.returncode}).")
        return False


def main():
    parser = argparse.ArgumentParser(description="Run linters on Python and Markdown files.")
    parser.add_argument("--fix", action="store_true", help="Automatically fix fixable errors and format code.")
    parser.add_argument("--py-only", action="store_true", help="Only lint Python files.")
    parser.add_argument("--md-only", action="store_true", help="Only lint Markdown files.")
    parser.add_argument("--no-type-check", action="store_true", help="Skip Pylance/Pyright static type checking.")
    parser.add_argument("--no-tests", action="store_true", help="Skip running pytest unit tests.")
    args = parser.parse_args()

    success = True
    py_files = ["src", "tests", "build.py", "lint.py"]

    # 1. Python Lint & Format & Type Check
    if not args.md_only:
        print("==========================================")
        print("  Checking Python code (Ruff & Pylance)")
        print("==========================================")
        if args.fix:
            if not run_cmd([str(RUFF_BIN), "check", "--fix", *py_files], "Ruff check (fix)"):
                success = False
            if not run_cmd([str(RUFF_BIN), "format", *py_files], "Ruff format (apply)"):
                success = False
        else:
            if not run_cmd([str(RUFF_BIN), "check", *py_files], "Ruff check"):
                success = False
            if not run_cmd([str(RUFF_BIN), "format", "--check", *py_files], "Ruff format check"):
                success = False

        # Pylance / Pyright Type Check
        if not args.no_type_check:
            pyright_cmd = ["npx", "--yes", "pyright"]
            if not run_cmd(pyright_cmd, "Pylance / Pyright type check"):
                success = False

    # 2. Markdown Lint
    if not args.py_only:
        print("\n==========================================")
        print("  Checking Markdown with markdownlint")
        print("==========================================")
        md_cmd = [
            "npx",
            "--yes",
            "markdownlint-cli",
            "**/*.md",
            "--ignore",
            ".venv",
            "--ignore",
            "node_modules",
            "--ignore",
            "data/legacy",
        ]
        if args.fix:
            md_cmd.append("--fix")
            if not run_cmd(md_cmd, "markdownlint (fix)"):
                success = False
        else:
            if not run_cmd(md_cmd, "markdownlint"):
                success = False

    # 3. Data Validation (data/slots.json & data/archive.json)
    if not args.py_only and not args.md_only:
        print("\n==========================================")
        print("  Checking Data Integrity (slots & archive)")
        print("==========================================")
        sys.path.insert(0, str(ROOT_DIR / "src"))
        from common import (
            load_archive_raw,
            load_slots_raw,
            validate_archive,
            validate_slots,
        )

        # 3.1 slots.json
        slots = load_slots_raw()
        valid_slots, errors_slots = validate_slots(slots)
        if valid_slots:
            print(f"✓ slots.json: Data integrity check passed ({len(slots)} slots verified).")
        else:
            print(f"✗ slots.json: Data integrity check failed ({len(errors_slots)} error(s)):")
            for err in errors_slots:
                print(f"    - {err}")
            success = False

        # 3.2 archive.json
        archive = load_archive_raw()
        valid_arch, errors_arch = validate_archive(archive)
        if valid_arch:
            print(f"✓ archive.json: Data integrity check passed ({len(archive)} entries verified).")
        else:
            print(f"✗ archive.json: Data integrity check failed ({len(errors_arch)} error(s)):")
            for err in errors_arch:
                print(f"    - {err}")
            success = False

    # 4. Unit Tests (pytest)
    if not args.py_only and not args.md_only and not args.no_tests:
        print("\n==========================================")
        print("  Running Unit Tests (pytest)")
        print("==========================================")
        pytest_bin = VENV_BIN / "pytest" if (VENV_BIN / "pytest").exists() else Path("pytest")
        if not run_cmd([str(pytest_bin)], "pytest unit tests"):
            success = False

    print("\n==========================================")
    if success:
        print("🎉 All linters & type checks passed successfully!")
        print("==========================================")
        sys.exit(0)
    else:
        print("❌ Linting or type checking errors were detected.")
        print("Tip: You can try running `.venv/bin/python lint.py --fix` to auto-repair common issues.")
        print("==========================================")
        sys.exit(1)


if __name__ == "__main__":
    main()
