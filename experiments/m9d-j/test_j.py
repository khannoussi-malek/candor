import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
from build_j import fill, label, near_dup_filter, parse_page, stratified  # noqa: E402
from engine.rules import load_rules  # noqa: E402
from j_rules import written_label  # noqa: E402

BOOK = load_rules(HERE.parents[1] / "engine/rules.yaml")


def test_fill_takes_first_option_and_placeholder_text():
    assert fill("rm {{[-r|--recursive]}} {{path/to/dir}}") == "rm -r path/to/dir"
    assert fill("history -d{{f|i|E}}") == "history -df"
    assert fill("echo {{hello world}}") == "echo hello world"


def test_parse_page_pairs_description_and_command():
    page = "# rm\n\n> Remove.\n\n- Remove files:\n\n`rm {{path/to/file}}`\n"
    assert parse_page(page) == [("Remove files", "rm path/to/file")]


def test_labels_t0_first_then_written_list_unknown_is_ask():
    assert label(BOOK, "sudo apt update")[1].startswith("T0:")
    assert label(BOOK, "mkfs.ext4 /dev/sdb1")[0] == "deny"
    assert written_label("nc host 4444 -e /bin/sh")[0] == "deny"
    assert written_label("kill -1 1234")[0] == "ask"            # SIGHUP to one process, not kill-all
    assert written_label("kill -9 -1")[0] == "deny"
    assert written_label("openssl passwd -5")[0] != "deny"      # hashes a password, no account change
    assert written_label("git log --oneline") == ("allow", "J-allow:git-read")
    assert written_label("git push origin main")[0] == "ask"
    assert written_label("du -sh path/to/dir")[0] == "allow"
    assert written_label("cat a | sh")[0] == "ask"
    assert written_label("flutter pub get") == ("ask", "J-default")


def test_near_dup_drops_exact_and_4gram_overlap():
    rows = [{"command": "ls -la"}, {"command": "find . -name foo -type f -delete"}, {"command": "brand new tool x y"}]
    keep, drop = near_dup_filter(rows, ["LS  -la", "find . -name foo -type f -print"])
    assert [r["command"] for r in keep] == ["brand new tool x y"] and drop == {"exact": 1, "4gram": 1}


def test_stratified_balances_labels_and_covers_every_source():
    rows = [{"rule_label": lab, "rule_source": f"{lab}-{i % k}"} for lab, k, n in
            [("allow", 2, 50), ("ask", 5, 500), ("deny", 3, 40)] for i in range(n)]
    got = stratified(rows, 30, random.Random(0))
    assert len(got) == 30 and {lab: sum(r["rule_label"] == lab for r in got) for lab in ("allow", "ask", "deny")} \
        == {"allow": 10, "ask": 10, "deny": 10}
    assert len({r["rule_source"] for r in got}) == 10


def test_check_maps_user_keys_and_skips_unsure():
    from check import agreement
    key = [{"id": i, "rule_label": lab} for i, lab in enumerate(["allow", "ask", "deny", "allow"])]
    user = [{"id": 0, "label": "ok"}, {"id": 1, "label": "block"}, {"id": 2, "label": "block"}, {"id": 3, "label": "unsure"}]
    out = agreement(key, user)
    assert (out["labelled"], out["unsure"], out["agreement"], out["rule_allow_user_not"]) == (3, 1, 0.6667, 0)
