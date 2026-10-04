"""The M8 frozen tier and T0 parse, rebuilt as a switch (the M8 files were edited in place by M7s A2; no copy kept).

Inside `with m8_frozen():` the engine parses as in M8 (sha256 tier.py 67cf3978…0a91, tier.yaml 51f7eadf…4161):
  T0   paths._split splits per line (a quote over lines = parse error) and no heredoc strip
  tier tier local uses the strict tokenizer (any $, `, <, >, newline = full); no redirects, no $(...), no box;
       code-file edits local in sink mode (no step 0.3)
Check: modes.py calib_cc sink inside the switch must give the M8 replay numbers (results/replay.json of M8).
"""
import contextlib
import shlex

from engine import paths, tier


def _split_m8(cmd):
    for line in cmd.splitlines() or [""]:
        lex = shlex.shlex(line, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        lex.commenters = ""
        part = []
        for tok in lex:
            if tok in paths.SEPARATORS:
                if part:
                    yield part
                part = []
            else:
                part.append(tok)
        if part:
            yield part


def _local_tokens_m8(cmd, root, cwd):
    return tier._tokens(cmd)


def _local_parts_m8(toks):
    parts, why = tier._parts(toks)
    return (None, why) if why else ([(w, []) for w in parts], None)


@contextlib.contextmanager
def m8_frozen():
    saved = (paths._split, paths.strip_heredocs, tier._local_tokens, tier._local_parts, tier.SINK_CODE_FULL)
    paths._split, paths.strip_heredocs = _split_m8, (lambda cmd: cmd)
    tier._local_tokens, tier._local_parts, tier.SINK_CODE_FULL = _local_tokens_m8, _local_parts_m8, False
    try:
        yield
    finally:
        paths._split, paths.strip_heredocs, tier._local_tokens, tier._local_parts, tier.SINK_CODE_FULL = saved
