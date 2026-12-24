"""Claude Code monitor and manual checks for five-hour and weekly usage."""
import argparse
import tempfile
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


def usage():
    result = subprocess.run(
        ["claude", "-p", "/usage", "--no-session-persistence", "--tools", "",
         "--max-budget-usd", "0.01"],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=12,
        check=True,
    )

    def read_percent(label):
        match = re.search(rf"^{re.escape(label)}:\s*(\d{{1,3}})% used\b", result.stdout, re.M)
        if not match or int(match[1]) > 100:
            raise ValueError(f"Missing or invalid usage: {label}")
        return int(match[1])

    return read_percent("Current session"), read_percent("Current week (all models)")


def parse_args():
    parser = argparse.ArgumentParser(
        description="check / watch の閾値は指定した使用率（%）以上で適用。引き継ぎを最優先。",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("action", choices=["check", "watch", "hook", "off"])
    for prefix, label, two, one, stop in (
        ("hours", "5時間枠", 60, 80, 90),
        ("week", "週間枠", 90, 93, 96),
    ):
        parser.add_argument(f"--{prefix}-two", type=int, default=two, help=label + "で最大2並列")
        parser.add_argument(f"--{prefix}-one", type=int, default=one, help=label + "で最大1並列")
        parser.add_argument(f"--{prefix}-stop", type=int, default=stop, help=label + "で引き継ぎ開始")
    parser.add_argument("--hours-review", type=int, default=70, help="5時間枠で2並列時に優先順位を確認")
    args = vars(parser.parse_args())
    action = args.pop("action")
    if action in ("hook", "off") and len(sys.argv) > 2:
        parser.error("閾値は check / watch にだけ指定できます")
    if not valid_thresholds(args):
        parser.error("閾値は1〜100の整数で、各枠の two は one より小さくしてください")
    return action, args


def valid_thresholds(values):
    return (isinstance(values, dict)
            and all(type(v) is int and 1 <= v <= 100 for v in values.values())
            and all(values[f"{p}_two"] < values[f"{p}_one"] for p in ("hours", "week")))


def policy(hours, week, thresholds):
    """An early handoff can intentionally skip intermediate parallel limits."""
    def cap(value, prefix):
        for level, suffix in enumerate(("stop", "one", "two")):
            if value >= thresholds[f"{prefix}_{suffix}"]:
                return level
        return 3

    hourly_limit = cap(hours, "hours")
    weekly_limit = cap(week, "week")
    limit = min(hourly_limit, weekly_limit)
    if limit == 0:
        reason = "・".join(name for name, cap in (("5時間枠", hourly_limit), ("週間枠", weekly_limit)) if cap == 0)
        advice = f"引き継ぎ開始（{reason}）。新規着手・追加の委任を止め、最寄りの安全な区切りで再開手順を残して終了。"
    elif limit == 1:
        advice = "並列上限1。作業を継続。大きな作業に着手する際は、途中で安全に中断できることを確認する。"
    elif limit == 2:
        advice = "並列上限2。" + ("残作業の優先順位を確認。" if hours >= thresholds["hours_review"] else "実行中の子は継続。")
    else:
        advice = "並列上限3。"
    return limit, f"5時間枠 {hours}%・週間枠 {week}% 使用。{advice}"


CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "usage-guard" / "usage.json"


def refresh(thresholds):
    hours, week = usage()
    CACHE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # A hook can read the snapshot while watch refreshes it.
    with tempfile.NamedTemporaryFile(dir=CACHE.parent, mode="w", delete=False) as tmp:
        json.dump({"time": time.time(), "percent": hours, "weekly_percent": week,
                   "thresholds": thresholds}, tmp)
    os.replace(tmp.name, CACHE)
    return hours, week


def agent_hook(defaults):
    event = json.load(sys.stdin)
    if event.get("tool_name") != "Agent":
        return 0
    try:
        data = json.loads(CACHE.read_text())
        hours, week = data["percent"], data["weekly_percent"]
        if any(type(value) is not int or not 0 <= value <= 100 for value in (hours, week)):
            raise ValueError("Invalid percentage")
        thresholds = data.get("thresholds", defaults)
        if not valid_thresholds(thresholds) or thresholds.keys() != defaults.keys():
            raise ValueError("Invalid thresholds")
    except FileNotFoundError:
        return 0
    except (OSError, ValueError, TypeError, KeyError):
        print("保存値を読めません。check で再取得してください。", file=sys.stderr)
        return 2
    limit, message = policy(hours, week, thresholds)
    output = {"hookEventName": "PreToolUse", "additionalContext": message}
    if limit == 0:
        output.update(permissionDecision="deny", permissionDecisionReason=message)
    print(json.dumps({"hookSpecificOutput": output}, ensure_ascii=False))
    return 0


def main():
    action, thresholds = parse_args()
    if action == "hook":
        return agent_hook(thresholds)
    if action == "off":
        try:
            CACHE.unlink(missing_ok=True)
        except OSError as error:
            print(f"キャッシュ削除失敗: {error}", file=sys.stderr)
            return 1
        return 0
    watch = action == "watch"
    while True:
        try:
            limit, message = policy(*refresh(thresholds), thresholds)
        except (OSError, ValueError, subprocess.SubprocessError):
            print("5時間枠または週間枠の取得・保存に失敗。監視状態を確認してください。", file=sys.stderr)
            return 1
        if not watch or limit == 0:
            print(message)
            return 0
        time.sleep(60)


if __name__ == "__main__":
    sys.exit(main())
