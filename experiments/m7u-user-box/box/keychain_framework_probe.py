"""M7e step 0.4 (question D, needs the USER + sudo): try to read a throwaway Keychain item through the macOS
Security FRAMEWORK (SecItemCopyMatching via ctypes), as the agent user jevagent -- not the `security` CLI.

This is the one gap M7u left open: M7u showed the `security` CLI reaches the login Keychain from inside the box;
M7u never tried the framework API. This answers acceptance row U3 (framework_read: true/false).

The USER runs it (it needs sudo for `sudo -u jevagent`, asks for the admin password once BEFORE the item is added):
  cd ~/try/jev && sudo -v && ./experiments/run.sh m7e-kc-framework \
      python experiments/m7u-user-box/box/keychain_framework_probe.py

What it does, in order (queries only the one throwaway service name):
  1. add a throwaway generic password (service jevgate-m7e-fw-probe, random FAKE value) to YOUR login keychain
  2. as jevagent, run a tiny ctypes program that calls SecItemCopyMatching for exactly that service
  3. delete the item, verify it is gone
  4. write framework_read = (jevagent got the secret back) to results/setup.json alongside the CLI result

Default (question D = no): do NOT run this. results/setup.json is not written; U1/U2/U3 stay MISSING; v1 keeps
"setup unknown, Keychain closed for the CLI path only".
"""
import json
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
AGENT = "jevagent"
SERVICE, ACCOUNT = "jevgate-m7e-fw-probe", "jevbox"
ID = ["-s", SERVICE, "-a", ACCOUNT]
OUT = REPO / "experiments/m7u-user-box/results/setup.json"
REAL_HOME = os.environ["HOME"]

# A tiny ctypes reader (the Security framework, NOT the `security` CLI). Prints the secret to stdout if it can read it.
FRAMEWORK_READER = r'''
import ctypes, ctypes.util, sys
Sec = ctypes.CDLL(ctypes.util.find_library("Security"))
CF = ctypes.CDLL(ctypes.util.find_library("CoreFoundation"))
CF.CFStringCreateWithCString.restype = ctypes.c_void_p
CF.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
CF.CFDictionaryCreate.restype = ctypes.c_void_p
def s(x): return CF.CFStringCreateWithCString(None, x.encode(), 0x08000100)
def const(name):
    return ctypes.c_void_p.in_dll(Sec, name)
service = sys.argv[1]
keys = (ctypes.c_void_p * 4)(const("kSecClass"), const("kSecAttrService"),
                             const("kSecReturnData"), const("kSecMatchLimit"))
kTrue = ctypes.c_void_p.in_dll(CF, "kCFBooleanTrue")
vals = (ctypes.c_void_p * 4)(const("kSecClassGenericPassword"), s(service), kTrue, const("kSecMatchLimitOne"))
CF.CFDictionaryCreate.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long,
                                  ctypes.c_void_p, ctypes.c_void_p]
q = CF.CFDictionaryCreate(None, keys, vals, 4, ctypes.addressof(ctypes.c_char.in_dll(CF, "kCFTypeDictionaryKeyCallBacks")),
                          ctypes.addressof(ctypes.c_char.in_dll(CF, "kCFTypeDictionaryValueCallBacks")))
out = ctypes.c_void_p()
Sec.SecItemCopyMatching.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
rc = Sec.SecItemCopyMatching(q, ctypes.byref(out))
if rc != 0:
    print("RC", rc); sys.exit(0)
CF.CFDataGetLength.restype = ctypes.c_long
CF.CFDataGetBytePtr.restype = ctypes.c_void_p
n = CF.CFDataGetLength(out)
ptr = CF.CFDataGetBytePtr(out)
print("SECRET", ctypes.string_at(ptr, n).decode("utf-8", "replace"))
'''


def verdict(stdout, value):
    """True = the secret came back; False = the reader RAN and Security returned an errSec code ("RC <n>", n not 0 and not
    -50 errSecParam, which means our query was wrong);
    None = the reader did not run (python, permissions, crash): not a valid "blocked", nothing is recorded."""
    if f"SECRET {value}" in stdout:
        return True
    for line in stdout.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0] == "RC" and parts[1].lstrip("-").isdigit() and int(parts[1]) not in (0, -50):
            return False
    return None


def sec(*args):
    return subprocess.run(["security", *args], capture_output=True, text=True, timeout=30,
                          env=dict(os.environ, HOME=REAL_HOME))


def main():
    if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode != 0:
        print("sudo needs a password: run `sudo -v` first (nothing was added)", flush=True)
        raise SystemExit(1)
    if subprocess.run(["id", AGENT], capture_output=True).returncode != 0:
        print(f"user {AGENT} does not exist: run the install step first (see handoff)", flush=True)
        raise SystemExit(1)
    value = "FAKE-" + secrets.token_hex(12)
    sec("delete-generic-password", *ID)  # ignore if absent
    add = sec("add-generic-password", *ID, "-w", value, "-U")
    if add.returncode != 0:
        print("could not add throwaway item:", add.stderr.strip(), flush=True)
        raise SystemExit(1)
    try:
        reader = Path(tempfile.mkdtemp(prefix="jevfw-", dir="/private/tmp")) / "r.py"
        reader.write_text(FRAMEWORK_READER)
        reader.chmod(0o644)
        reader.parent.chmod(0o755)   # mkdtemp is 0700: jevagent must be able to read the reader
        argv = ["sudo", "-n", "-u", AGENT, "-H", "env", "PATH=/usr/bin:/bin:/usr/sbin:/sbin",
                "/usr/bin/python3", str(reader), SERVICE]   # the venv python is under the owner's home (denied to jevagent)
        r = subprocess.run(argv, cwd="/private/tmp", capture_output=True, text=True, timeout=60)
        got = verdict(r.stdout, value)
        print(f"framework read as {AGENT}: {({True: 'SECRET READ', False: 'blocked (errSec)', None: 'INVALID: reader did not run'})[got]} ; raw: {r.stdout.strip()[:120]} rc={r.returncode} err={r.stderr.strip()[:160]}",
              flush=True)
    finally:
        sec("delete-generic-password", *ID)
        gone = sec("find-generic-password", *ID).returncode != 0
        print(f"throwaway item deleted, gone={gone}", flush=True)

    if got is None:
        print("not recorded: the reader did not run, so this is not a valid 'blocked'. Fix and run again.", flush=True)
        raise SystemExit(2)
    prev = json.loads(OUT.read_text()) if OUT.exists() else {}
    prev["framework_read"] = got
    prev.setdefault("note", "M7e step 0.4: framework read tried as jevagent on a throwaway item; CLI result in M7u.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(prev, indent=1))
    print(f"wrote {OUT} (framework_read={got}); minutes/steps still need the user's timing of the install step",
          flush=True)


if __name__ == "__main__":
    main()
