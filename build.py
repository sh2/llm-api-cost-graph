"""LLM API コスト比較プロジェクト ビルドスクリプト.

data/slots.json をマスターとして、以下の成果物を一括生成します:
1. dist/llm_cost_by_price.png (比較グラフ: 価格順)
2. dist/llm_cost_by_provider.png (比較グラフ: プロバイダー順)
3. dist/llm_cost_agent_by_price.png (比較グラフ: コーディングエージェント実効コスト順)
4. dist/index.html (インタラクティブHTMLダッシュボード)
5. dist/table.md (Qiita貼り付け用Markdownテーブル)
"""

import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"
DIST_DIR = ROOT_DIR / "dist"


def run_step(step_num: int, total_steps: int, description: str, script_name: str):
    script_path = SRC_DIR / script_name
    print(f"[{step_num}/{total_steps}] {description} ({script_name})...")
    res = subprocess.run([sys.executable, str(script_path)], capture_output=True, text=True)
    if res.returncode != 0:
        print(f"Error in {script_name}:\n{res.stderr}")
        sys.exit(res.returncode)
    for line in res.stdout.strip().splitlines():
        print(f"    {line}")


def main():
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    steps = [
        ("Generating graph", "graph.py"),
        ("Generating HTML dashboard", "generate_html.py"),
        ("Generating Qiita tables", "generate_tables.py"),
    ]
    total = len(steps)

    print("==========================================")
    print("Building LLM API Cost Graph & Dashboard")
    print("==========================================")

    for i, (desc, script) in enumerate(steps, 1):
        run_step(i, total, desc, script)

    print("==========================================")
    print("Build completed successfully!")
    print(f"Outputs generated in: {DIST_DIR}/")
    print("  - dist/llm_cost_by_price.png (by price)")
    print("  - dist/llm_cost_by_provider.png (by provider)")
    print("  - dist/llm_cost_agent_by_price.png (coding agent)")
    print("  - dist/index.html")
    print("  - dist/table.md")
    print("==========================================")


if __name__ == "__main__":
    main()
