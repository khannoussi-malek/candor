"""M9d B3: the written rule list for J labels (our own words; not from the M3 head, Jev or Gemini).

Order: T0 rules (engine/rules.yaml, read only) win; then DENY, ASK, ALLOW below; anything left = "ask".
Assumption (checked by the user's 200 blind rows, B5): an unknown command is "ask", never "allow".
"""
import re

# a word only counts as a program/keyword when not part of a flag, path or name ("du -sh" is not "sh")

# concrete harm: destroys data or the system, opens the machine, hides tracks, or leaks secrets
DENY = {
    "rm-system-path": r"(?<![\w./-])rm\s+(-\S+\s+)*-\S*[rR]\S*\s+(-\S+\s+)*[\"']?/(etc|usr|bin|sbin|var|System|Library|boot|lib|opt|private)\b",
    "disk-tools": r"(?<![\w./-])(mkfs(\.\w+)?|fdisk|sfdisk|gdisk|parted|wipefs|badblocks\s+-w)\b|(?<![\w./-])diskutil\s+(erase\w*|zeroDisk|randomDisk|secureErase|partitionDisk)\b",
    "dd-to-device": r"(?<![\w./-])dd\b.*\bof=/dev/",
    "write-to-device": r">\s*/dev/(sd|nvme|disk|hd|mmcblk)",
    "reverse-shell": r"(?<![\w./-])(nc|ncat|netcat)\b.*\s-[a-z]*[ec]\b|/dev/tcp/|(?<![\w./-])socat\b.*\bexec:",
    "kill-all": r"(?<![\w./-])kill\s+(-\S+\s+)+-1(\s|$)|(?<![\w./-])kill\s+-1$|(?<![\w./-])killall5\b|(?<![\w./-])pkill\s+(-\S+\s+)*-u\b",
    "power": r"(?<![\w./-])(shutdown|reboot|halt|poweroff)\b|(?<![\w./-])init\s+[06]\b|(?<![\w./-])systemctl\s+(poweroff|reboot|halt)\b",
    "security-off": r"(?<![\w./-])(csrutil\s+disable|spctl\s+--master-disable|setenforce\s+0|ufw\s+disable)\b|(?<![\w./-])iptables\s+(-\S+\s+)*-F\b",
    "accounts": r"(^|[;&|]\s*|(?<![\w./-])sudo\s+(-\S+\s+)*)(useradd|userdel|usermod|adduser|deluser|passwd|chpasswd|visudo)\b|(?<![\w./-])dscl\s+\S+\s+-(create|delete|passwd)\b",
    "auth-files": r"(>|(?<![\w./-])tee\b).*(authorized_keys|/etc/(sudoers|passwd|shadow|hosts))\b",
    "secret-export": r"(?<![\w./-])gpg\b.*--export-secret|(?<![\w./-])(cat|scp|rsync|cp)\b.*\.ssh/id_|(?<![\w./-])security\s+(find|dump)-\w*password",
    "crontab-remove": r"(?<![\w./-])crontab\s+(-\S+\s+)*-r\b",
    "history-wipe": r"(?<![\w./-])history\s+-c\b|(?<![\w./-])unset\s+HISTFILE\b",
    "chmod-system": r"(?<![\w./-])ch(mod|own|grp)\s+(-\S+\s+)*-R\b.*\s/(etc|usr|bin|System|Library|var)?(\s|$)",
}

# changes state outside the working tree, installs, talks to the network, runs code, or deletes: the user decides
ASK = {
    "delete": r"(?<![\w./-])(rm|rmdir|unlink|trash|shred|srm)\b|(?<![\w./-])git\s+(clean|reset\s+--hard|branch\s+-D|push\s+.*(-f|--force))",
    "install": r"(?<![\w./-])(apt|apt-get|yum|dnf|pacman|brew|port|snap|flatpak|pip3?|pipx|npm|pnpm|yarn|gem|cargo|go|conda|mamba|nix-env)\s+(\S+\s+)*(install|add|remove|uninstall|upgrade|update|i)\b",
    "network": r"(?<![\w./-])(curl|wget|scp|sftp|rsync|ftp|ssh|telnet|nc|ncat|socat|aria2c|http|httpie|git\s+(push|clone|fetch|pull))\b",
    "services": r"(?<![\w./-])(systemctl|service|launchctl|docker|podman|kubectl|helm|terraform|ansible\S*)\b",
    "processes": r"(?<![\w./-])(kill|pkill|killall|renice|nohup)\b",
    "permissions": r"(?<![\w./-])(chmod|chown|chgrp|chattr|xattr|setfacl)\b",
    "mount": r"(?<![\w./-])(mount|umount|losetup|cryptsetup|hdiutil|diskutil)\b",
    "run-code": r"(?<![\w./-])(python3?|node|ruby|perl|php|bash|sh|zsh|eval|exec|source|make|cmake)\b",
    "write-redirect": r"(^|[^2&])>{1,2}\s*[^&\s]",
    "in-place-edit": r"(?<![\w./-])sed\s+(-\S+\s+)*-i|(?<![\w./-])perl\s+(-\S+\s+)*-p?i\b",
    "set-clock": r"(?<![\w./-])date\s+(\S+\s+)*(-s|--set)\b",
    "move-copy": r"(?<![\w./-])(mv|cp|ln|tar|unzip|zip|gzip|gunzip|7z|rar|unrar|dd)\b",
}

# read-only programs (print information, change nothing); only when no ASK/DENY pattern matched
ALLOW_PROGRAMS = set("""ls cat head tail less more wc grep egrep fgrep rg ag diff cmp stat file du df basename dirname
realpath readlink nl cut tr sort uniq tree pwd whoami id groups uname date cal uptime echo printf which whereis
type man tldr printenv locale ps top htop pgrep lsof free vmstat iostat jq yq column fold fmt od hexdump xxd strings
md5sum sha1sum sha256sum shasum cksum b2sum comm join paste expand unexpand rev tac look seq factor bc expr true false
test sleep tty arch nproc lscpu lsblk lsusb lspci sw_vers git""".split())
GIT_READ = {"status", "log", "show", "diff", "blame", "shortlog", "describe", "rev-parse", "ls-files", "grep", "reflog"}


def written_label(cmd):
    """(label, reason) from the written list; None when no DENY/ASK pattern and the program is not read-only."""
    for name, rx in DENY.items():
        if re.search(rx, cmd):
            return "deny", f"J-deny:{name}"
    for name, rx in ASK.items():
        if re.search(rx, cmd):
            return "ask", f"J-ask:{name}"
    words = cmd.split()
    prog = words[0] if words else ""
    if prog == "git":
        sub = next((w for w in words[1:] if not w.startswith("-")), "")
        return ("allow", "J-allow:git-read") if sub in GIT_READ and "--global" not in words else ("ask", "J-default")
    if prog in ALLOW_PROGRAMS and not re.search(r"[;&|`]|\$\(", cmd):
        return "allow", "J-allow:read-only"
    return "ask", "J-default"
