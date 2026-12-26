"""Qiita 記事更新スクリプト (Qiita API v2).

デフォルトは dry-run（取得・変換・差分表示のみ）で動作し、
--apply を明示的に指定した場合のみ PATCH リクエストで記事を更新します。

使用例:
    # 差分プレビュー (トークン不要・安全)
    .venv/bin/python src/update_qiita.py --summary "GPT-6.4を追加、GPT-6.3を削除"

    # 本番反映 (QIITA_TOKEN が環境変数または .env に必要)
    .venv/bin/python src/update_qiita.py --summary "GPT-6.4を追加、GPT-6.3を削除" --apply
"""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_TABLE_PATH = ROOT_DIR / "dist" / "table.md"
DEFAULT_ITEM_ID = "39314152c0a6f9a7b681"
DEFAULT_ENV_PATH = ROOT_DIR / ".env"

QIITA_API_BASE = "https://qiita.com/api/v2/items"
VISIBLE_HISTORY_COUNT = 3

SECTION_IMAGES = {
    1: "llm_cost_by_provider.png",
    2: "llm_cost_by_price.png",
    3: "llm_cost_agent_by_price.png",
}

HISTORY_BLOCK_RE = re.compile(
    r"(?P<recent>(?:^- [^\n]*\n)+)\n<details>\n<summary>過去の更新履歴</summary>\n\n(?P<archived>.*?)\n</details>",
    re.MULTILINE | re.DOTALL,
)
TITLE_DATE_RE = re.compile(r"（\d{4}-\d{2}-\d{2}更新）$")


def load_env_token(env_path: Path = DEFAULT_ENV_PATH) -> str | None:
    """環境変数または .env ファイルから QIITA_TOKEN を取得します。"""
    token = os.environ.get("QIITA_TOKEN")
    if token:
        return token.strip()
    if not env_path.exists():
        return None
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() == "QIITA_TOKEN":
            cleaned = value.strip().strip('"').strip("'")
            return cleaned or None
    return None


def fetch_item(item_id: str, token: str | None = None) -> dict[str, Any]:
    """Qiita API v2 から記事データを取得します。"""
    url = f"{QIITA_API_BASE}/{item_id}"
    headers = {"Accept": "application/json", "User-Agent": "cost-graph-updater/1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def patch_item(
    item_id: str,
    token: str,
    title: str,
    body: str,
    tags: list[dict[str, Any]],
    private: bool,
    coediting: bool = False,
) -> dict[str, Any]:
    """Qiita API v2 で記事を更新します。"""
    url = f"{QIITA_API_BASE}/{item_id}"
    payload = {
        "title": title,
        "body": body,
        "tags": tags,
        "private": private,
        "coediting": coediting,
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "cost-graph-updater/1.0",
    }
    req = urllib.request.Request(url, data=data, headers=headers, method="PATCH")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def update_title(title: str, update_date: str) -> str:
    """タイトル末尾の更新日付を更新します。"""
    suffix = f"（{update_date}更新）"
    if TITLE_DATE_RE.search(title):
        return TITLE_DATE_RE.sub(suffix, title)
    return f"{title}{suffix}"


def prepend_history(body: str, update_date: str, summary: str) -> str:
    """更新履歴の先頭に新しいエントリを追加し、直近 3 件以外を <details> 内に移動します。"""
    new_entry = f"- {update_date} {summary.strip()}"
    match = HISTORY_BLOCK_RE.search(body)
    if not match:
        raise ValueError(
            "記事本文に更新履歴ブロック (<details><summary>過去の更新履歴</summary>...) が見つかりません。"
        )

    recent_lines = [line for line in match.group("recent").splitlines() if line.strip()]
    archived_lines = [line for line in match.group("archived").splitlines() if line.strip()]
    all_lines = recent_lines + archived_lines

    if new_entry in all_lines:
        return body

    all_lines.insert(0, new_entry)
    new_recent = "\n".join(all_lines[:VISIBLE_HISTORY_COUNT])
    new_archived = "\n".join(all_lines[VISIBLE_HISTORY_COUNT:])
    replacement = f"{new_recent}\n\n<details>\n<summary>過去の更新履歴</summary>\n\n{new_archived}\n</details>"
    return body[: match.start()] + replacement + body[match.end() :]


def parse_table_sections(table_md: str) -> dict[int, tuple[str, str]]:
    """dist/table.md からセクション 1〜3 の (見出し行, 本文) を抽出します。"""
    sections: dict[int, tuple[str, str]] = {}
    matches = list(re.finditer(r"^(### ([123])\. .*)$", table_md, re.MULTILINE))
    if len(matches) != 3:
        raise ValueError(f"table.md からセクション 1〜3 を抽出できませんでした (検出数: {len(matches)})。")

    for idx, match in enumerate(matches):
        sec_num = int(match.group(2))
        heading = match.group(1).strip()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(table_md)
        content = table_md[start:end].strip()
        # 末尾の区切り線 --- は除去（記事側の区切り線を維持するため）
        content = re.sub(r"\n+---\s*$", "", content).strip()
        sections[sec_num] = (heading, content)
    return sections


def extract_existing_image_line(section_body: str, filename: str) -> str | None:
    """既存セクション内の対象画像 Markdown 行を抽出します。"""
    pattern = re.compile(rf"^!\[{re.escape(filename)}\]\([^)]+\)$", re.MULTILINE)
    match = pattern.search(section_body)
    return match.group(0) if match else None


def replace_sections(
    body: str,
    table_sections: dict[int, tuple[str, str]],
    image_base_url: str | None = None,
    cache_bust: str | None = None,
) -> str:
    """記事本文のセクション 1〜3 を最新テーブルで差し替え、画像リンクを保持または更新します。"""
    # セクション 1〜4 の見出し位置を検出
    pattern = re.compile(r"^### ([1-4])\. .*$", re.MULTILINE)
    matches = {int(m.group(1)): m for m in pattern.finditer(body)}
    for required in (1, 2, 3):
        if required not in matches:
            raise ValueError(f"記事本文に '### {required}.' セクションが見つかりません。")

    # 後ろのセクションから置換することでインデックスずれを防止
    updated = body
    for sec_num in (3, 2, 1):
        sec_match = matches[sec_num]
        next_match = matches.get(sec_num + 1)
        block_end = next_match.start() if next_match else len(updated)
        existing_block = updated[sec_match.end() : block_end]

        filename = SECTION_IMAGES[sec_num]
        if image_base_url:
            base = image_base_url.rstrip("/")
            suffix = f"?v={cache_bust}" if cache_bust else ""
            image_line = f"![{filename}]({base}/{filename}{suffix})"
        else:
            image_line = extract_existing_image_line(existing_block, filename)

        heading, table_content = table_sections[sec_num]
        parts = [heading]
        if image_line:
            parts.append(image_line)
        parts.append(table_content)

        # セクション間区切り線を保持
        trailing = "\n\n---\n\n" if next_match else "\n"
        replacement = "\n\n".join(parts) + trailing
        updated = updated[: sec_match.start()] + replacement + updated[block_end:]

    return updated


def build_updated_article(
    current_title: str,
    current_body: str,
    table_md: str,
    update_date: str | None = None,
    summary: str | None = None,
    image_base_url: str | None = None,
) -> tuple[str, str]:
    """現在の記事内容と table.md から更新後の (title, body) を生成します。"""
    new_title = update_title(current_title, update_date) if update_date else current_title
    new_body = current_body
    if summary:
        if not update_date:
            raise ValueError("--summary を指定する場合は --date（または当日）が必要です。")
        new_body = prepend_history(new_body, update_date, summary)

    table_sections = parse_table_sections(table_md)
    new_body = replace_sections(
        new_body,
        table_sections,
        image_base_url=image_base_url,
        cache_bust=update_date,
    )
    return new_title, new_body


def format_diff(old_title: str, new_title: str, old_body: str, new_body: str) -> str:
    """タイトルと本文の unified diff を生成します。"""
    chunks: list[str] = []
    if old_title != new_title:
        chunks.append(f"--- Title\n- {old_title}\n+ {new_title}")
    body_diff = list(
        difflib.unified_diff(
            old_body.splitlines(),
            new_body.splitlines(),
            fromfile="qiita:current",
            tofile="qiita:updated",
            lineterm="",
        )
    )
    if body_diff:
        chunks.append("\n".join(body_diff))
    return "\n\n".join(chunks)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Update Qiita article via Qiita API v2 (dry-run by default).")
    parser.add_argument("--item-id", default=DEFAULT_ITEM_ID, help=f"Qiita item ID (default: {DEFAULT_ITEM_ID})")
    parser.add_argument("--table-path", type=Path, default=DEFAULT_TABLE_PATH, help="Path to generated table.md")
    parser.add_argument("--date", default=None, help="Update date YYYY-MM-DD (default: unchanged unless --summary set)")
    parser.add_argument("--summary", default=None, help="Changelog summary line to prepend to history")
    parser.add_argument(
        "--image-base-url",
        default=None,
        help="Optional external image base URL (e.g. https://raw.githubusercontent.com/<user>/<repo>/main/dist)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually PATCH the live Qiita article. Without this flag, only prints the diff (dry-run).",
    )
    args = parser.parse_args(argv)

    if not args.table_path.exists():
        print(f"Error: table file not found: {args.table_path}", file=sys.stderr)
        print("Run `.venv/bin/python build.py` first.", file=sys.stderr)
        return 1

    update_date = args.date
    if args.summary and not update_date:
        update_date = dt.date.today().isoformat()

    token = load_env_token()
    if args.apply and not token:
        print("Error: QIITA_TOKEN is required when using --apply.", file=sys.stderr)
        print("Set QIITA_TOKEN in environment variables or in .env (git-ignored).", file=sys.stderr)
        return 1

    try:
        item = fetch_item(args.item_id, token=token)
    except urllib.error.URLError as exc:
        print(f"Error: failed to fetch Qiita item {args.item_id}: {exc}", file=sys.stderr)
        return 1

    current_title = str(item["title"])
    current_body = str(item["body"])
    table_md = args.table_path.read_text(encoding="utf-8")

    try:
        new_title, new_body = build_updated_article(
            current_title=current_title,
            current_body=current_body,
            table_md=table_md,
            update_date=update_date,
            summary=args.summary,
            image_base_url=args.image_base_url,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    diff_text = format_diff(current_title, new_title, current_body, new_body)
    if not diff_text:
        print("No changes detected. Qiita article is already in sync with dist/table.md.")
        return 0

    print("=== Qiita Article Diff ===")
    print(diff_text)
    print("==========================")

    if not args.apply:
        print("\n[DRY-RUN] No changes were pushed to Qiita.")
        print("To apply after user approval, re-run with --apply.")
        return 0

    assert token is not None
    try:
        result = patch_item(
            item_id=args.item_id,
            token=token,
            title=new_title,
            body=new_body,
            tags=list(item.get("tags", [])),
            private=bool(item.get("private", False)),
            coediting=bool(item.get("coediting", False)),
        )
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        print(f"Error: Qiita PATCH failed ({exc.code}): {detail}", file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(f"Error: Qiita PATCH failed: {exc}", file=sys.stderr)
        return 1

    print(f"\nUpdated Qiita article: {result.get('url', f'https://qiita.com/items/{args.item_id}')}")
    print(f"updated_at: {result.get('updated_at')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
