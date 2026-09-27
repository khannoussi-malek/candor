"""Tests never touch the real door key (~/.jevgate): every engine made in a test reads this one."""
import os
import tempfile
from pathlib import Path

KEY = "k" * 64
AUTH = {"Authorization": f"Bearer {KEY}"}
_key_file = Path(tempfile.mkdtemp(prefix="jevgate-test-key-")) / "door.key"
_key_file.write_text(KEY)
_key_file.chmod(0o600)
os.environ["JEVGATE_KEY_FILE"] = str(_key_file)
