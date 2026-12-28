"""TandemTerminal: explicit, single-writer sessions with an offline HTML viewer."""

import base64
from contextlib import contextmanager
import datetime
import ipaddress
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import uuid

SCRIPTS = Path(__file__).resolve().parent
ASSETS = SCRIPTS.parent / "assets"
PREFIX = "window.receiveVM("
PAGE, SNAPSHOT = "TandemTerminal.html", "TandemTerminal.js"
OLD_PAGE, OLD_SNAPSHOT = "Ubuntu VM Live.html", "Ubuntu VM log.js"
HELP = """TandemTerminal | Python 3.10+
  terminal.py doctor                         Check local dependencies offline
  terminal.py start NEW_FOLDER [title]       Print the HTML path
  terminal.py section FOLDER heading         Add a heading
  terminal.py local FOLDER command           Run one local shell command
  terminal.py guest FOLDER command           Run Bash via TANDEM_SSH_HOST
  terminal.py finish FOLDER [message]        Finalize a session
  terminal.py theme get|list|ID              Read, list or save themes
  terminal.py workflows                     View workflows on this computer
  terminal.py add FOLDER                    List a trusted existing session
Pass each command as one quoted argument. See docs/SETUP.md for configuration.
Only run trusted commands. Keep secrets and private output out of session logs."""

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SENSITIVE = re.compile(
    r"""authorization\s*:|\b(?:password|passwd|access[_-]?token|refresh[_-]?token|api[_-]?key|"""
    r"""client[_-]?secret|bearer|secret|token)\b['"]?\s*[:= ]|-----\w+ .*PRIVATE KEY|"""
    r"""://[^\s/]+:[^\s/]+@|[?&](?:code|token|state)=|\b(?:sk-|github_pat_|ghp_)[\w-]{12,}""",
    re.I,
)
ERROR = re.compile(r"^\s*(E:|fatal|traceback)|\b(error|failed|timeout|timed out|permission denied|not found|refused)\b", re.I)
WARNING = re.compile(r"^\s*W:|\bwarn(ing)?\b", re.I)


def sanitize(lines):
    """Use independent block state for command text and subprocess output."""
    private = False
    for line in lines:
        line = ANSI.sub("", line)
        if "-----BEGIN " in line and "PRIVATE KEY" in line:
            private = True
            yield "[private block omitted]"
        if private:
            if "-----END " in line and "PRIVATE KEY" in line:
                private = False
            continue
        yield "[sensitive line omitted]" if SENSITIVE.search(line) else line


def settings():
    path = SCRIPTS / "terminal.local.json"
    options = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    if not isinstance(options, dict) or any(not isinstance(v, str) for v in options.values()):
        raise ValueError("terminal.local.json must be an object with string values")
    return options


def config_dir():
    if os.getenv("TANDEM_CONFIG_DIR"):
        return Path(os.environ["TANDEM_CONFIG_DIR"]).expanduser()
    if os.name == "nt":
        return Path(os.getenv("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "TandemTerminal"
    return Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config") / "tandemterminal"


def theme_ids():
    return [row[0] for row in json.loads((ASSETS / "themes.json").read_text(encoding="utf-8"))]


def saved_theme():
    path = config_dir() / "theme.txt"
    if os.name == "nt" and not os.getenv("TANDEM_CONFIG_DIR") and not path.exists():
        # Existing Windows users retain their preference without modifying the old file.
        path = path.parents[1] / "Codex" / "SYSLOG" / "theme.txt"
    try:
        theme = path.read_text(encoding="utf-8").strip()
        if theme in theme_ids():
            return {"id": theme, "at": path.stat().st_mtime_ns // 1_000_000}
    except (OSError, UnicodeError):
        pass
    return None


def atomic_write(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, suffix=".tmp") as fh:
        tmp = Path(fh.name)
        try:
            fh.write(content.encode("utf-8"))
        except BaseException:
            fh.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        for attempt in range(12):
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if attempt == 11:
                    raise
                time.sleep(0.05)
    finally:
        tmp.unlink(missing_ok=True)


def theme_action(theme):
    if theme == "get":
        print((saved_theme() or {"id": "gnome"})["id"])
    elif theme == "list":
        print("\n".join(theme_ids()))
    elif theme in theme_ids():
        directory = config_dir()
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        atomic_write(directory / "theme.txt", theme + "\n")
        print("Default for new TandemTerminal sessions: " + theme)
    else:
        raise ValueError("Choose a theme ID: " + ", ".join(theme_ids()))


def terminal_page(*, workflows=False):
    def include(match):
        kind, name = match.groups()
        if kind == "FILE":
            if name.startswith("workflows.") and not workflows:
                return ""
            return render(name)
        if kind == "FONT":
            resource, mime = ASSETS / "fonts" / (name + ".woff2"), "font/woff2"
        elif name.endswith(".png"):
            resource, mime = ASSETS / "images" / name, "image/png"
        else:
            resource, mime = ASSETS / "images" / (name + ".webp"), "image/webp"
        return "data:" + mime + ";base64," + base64.b64encode(resource.read_bytes()).decode("ascii")

    def render(name):
        template = (ASSETS / name).read_text(encoding="utf-8")
        return re.sub(r"@@(FILE|IMAGE|FONT):([a-z0-9-]+(?:\.[a-z]+)?)@@", include, template)

    page = render("terminal.html").replace("@@PREFERENCE@@", json.dumps(saved_theme()))
    if workflows:
        page = page.replace("connect-src 'none'", "connect-src 'self'", 1)
    return page


def executable(name):
    # Use explicit PATH entries. Older Windows Python versions can otherwise
    # prefer a same-named executable in the project being inspected.
    filename = name + ".exe" if os.name == "nt" else name
    for directory in os.get_exec_path():
        directory = directory.strip('"') if os.name == "nt" else directory
        if not os.path.isabs(directory):
            continue
        candidate = Path(directory) / filename
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def local_shell():
    requested = os.environ.get("TANDEM_SHELL") or settings().get("shell")
    choices = [requested] if requested else (["pwsh", "powershell"] if os.name == "nt" else ["sh"])
    for name in choices:
        if name not in ("pwsh", "powershell", "bash", "sh"):
            raise ValueError("TANDEM_SHELL must be pwsh, powershell, bash or sh")
        path = executable(name)
        if path:
            return name, path
    raise ValueError("Local shell unavailable. Install " + " or ".join(choices) + " or set TANDEM_SHELL.")


def ssh_host():
    host = os.environ.get("TANDEM_SSH_HOST", settings().get("ssh_host", ""))
    if host and not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", host):
        raise ValueError("Invalid SSH host alias. Use a single name from your SSH config.")
    return host


def doctor():
    print(f"TandemTerminal · Python {sys.version.split()[0]} · {sys.platform}")
    shell, _ = local_shell()
    print("Local shell:", shell)
    page = terminal_page()
    if SNAPSHOT not in page or "@@FILE:" in page:
        raise ValueError("The viewer assets are incomplete")
    print("Offline viewer ready · themes:", len(theme_ids()))
    if not ssh_host():
        print("SSH optional · no host configured")
    elif not executable("ssh"):
        raise ValueError("An SSH host is configured but OpenSSH is missing")
    else:
        print("SSH configured · connection not tested")


def command_for(op, command):
    if op == "guest":
        host = ssh_host()
        if not host:
            raise ValueError("Set TANDEM_SSH_HOST to a trusted SSH host alias before using guest.")
        ssh = executable("ssh")
        if not ssh:
            raise ValueError("Install OpenSSH to use guest")
        args = [ssh, "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
                "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=15",
                "-o", "ServerAliveCountMax=3", host, "bash -s"]
        script = "printf '__VM_ADDRESS__%s\\n' \"$SSH_CONNECTION\"\n" + command.replace("\r", "") + "\n"
        return args, script.encode("utf-8")
    shell, path = local_shell()
    if shell in ("pwsh", "powershell"):
        body = ("[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)\n" + command
                + "\nif(!$?){if($LASTEXITCODE){exit $LASTEXITCODE};exit 1}\n")
        return [path, "-NoProfile", "-NonInteractive", "-Command", body], None
    return [path, "-c", command], None


@contextmanager
def writer_lock(folder):
    # Keep one stable lock inode across invocations. An OS lock is released after a crash.
    with (folder / ".writing").open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("Another command is active in this log. Serialize commands.") from exc
        yield


def now():
    return time.time_ns() // 1_000_000


def read_session(snapshot):
    raw = snapshot.read_text(encoding="utf-8")
    if not raw.startswith(PREFIX) or not raw.endswith(");\n"):
        raise ValueError("Unexpected terminal data format")
    data = json.loads(raw[len(PREFIX):-3])
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list) or not isinstance(data.get("done"), bool):
        raise ValueError("Invalid session snapshot")
    for row in data["entries"]:
        if not isinstance(row, list) or len(row) != 6 or not all(isinstance(v, str) for v in row):
            raise ValueError("Invalid session entry")
    return data


def read_workflow(folder):
    # Only read a recognized data file. A saved page and its scripts never run.
    if folder.resolve(strict=True) != folder:
        raise ValueError("The workflow folder has moved")
    html, snapshot = folder / PAGE, folder / SNAPSHOT
    if not html.exists():
        html, snapshot = folder / OLD_PAGE, folder / OLD_SNAPSHOT
    if not html.is_file() or not snapshot.is_file() or snapshot.is_symlink():
        raise ValueError("Expected a local session folder with its original log")
    data = read_session(snapshot)
    # Older offline snapshots can lack a polling key and timestamp.
    info = snapshot.stat()
    data.setdefault("changed", info.st_mtime_ns // 1_000_000)
    data.setdefault("now", data["changed"])
    data.setdefault("key", f"{info.st_mtime_ns}-{info.st_size}")
    if (type(data["changed"]) is not int or not 0 <= data["changed"] < 8_640_000_000_000_000
            or not isinstance(data["key"], str) or not data["key"]):
        raise ValueError("Invalid workflow snapshot")
    return data


def load_session(snapshot):
    data = read_session(snapshot)
    if data["done"]:
        raise ValueError("Saved session. Use a new folder.")
    for row in data["entries"]:
        row[5] = "early"
    return data


class Session:
    def __init__(self, snapshot, data):
        self.path = snapshot
        self.data = data
        self.last_flush = 0

    def flush(self):
        self.data.update(now=now(), key=uuid.uuid4().hex)
        text = json.dumps(self.data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
        atomic_write(self.path, PREFIX + text + ");\n")
        self.last_flush = time.monotonic()

    def record(self, source, kind, safe):
        ms = now()
        dt = datetime.datetime.fromtimestamp(ms // 1000).astimezone()
        stamp = dt.strftime("%H:%M:%S") + ".%03d" % (ms % 1000)
        detail = dt.strftime("%Y-%m-%d ") + stamp + " " + dt.strftime("%z")
        if not kind:
            if ERROR.search(safe):
                kind = "err"
            elif WARNING.search(safe):
                kind = "warn"
        self.data["entries"].append([stamp, detail, source, kind, safe, "live"])
        self.data["changed"] = ms
        if time.monotonic() - self.last_flush > 0.65:
            self.flush()

    def output(self, stream, guest):
        identify = guest
        for raw in stream:
            line = raw.decode("utf-8", "replace").rstrip("\r\n")
            if identify and line.startswith("__VM_ADDRESS__"):
                identify = False
                fields = line[len("__VM_ADDRESS__"):].split()
                if len(fields) == 4:
                    try:
                        self.data["guest"] = "bash@" + str(ipaddress.ip_address(fields[2]))
                    except ValueError:
                        pass
                self.flush()
                continue
            yield line

    def run(self, op, command):
        args, payload = command_for(op, command)
        source = "vm" if op == "guest" else "win"  # Preserve the v6 viewer's source IDs.
        for line in sanitize(command.splitlines()):
            self.record(source, "cmd", line)
        self.flush()
        with subprocess.Popen(args, stdin=subprocess.PIPE if payload else subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
            if payload:
                # Drain output concurrently so a long stdin script cannot block on a full pipe.
                def send():
                    try:
                        with proc.stdin:
                            proc.stdin.write(payload)
                    except BrokenPipeError:
                        pass
                threading.Thread(target=send, daemon=True).start()
            for line in sanitize(self.output(proc.stdout, op == "guest")):
                self.record(source, "", line)
                print(line, flush=True)
            code = proc.wait()
        if code:
            status = "Exit status " + str(code)
            self.record(source, "err", status)
            print(status, flush=True)
        return code


def session_action(op, folder, text):
    html, snapshot = folder / PAGE, folder / SNAPSHOT
    if op == "start":
        page = terminal_page()
        if folder.exists():
            raise ValueError("Session folder already exists. Pick a new folder.")
        folder.mkdir(mode=0o700, parents=True)
    else:
        if not html.is_file() and (folder / OLD_PAGE).is_file():
            html, snapshot = folder / OLD_PAGE, folder / OLD_SNAPSHOT
        if not html.is_file() or not snapshot.is_file():
            raise ValueError("Start a new session first. Keep the HTML and JS files together.")
    with writer_lock(folder):
        if op == "start":
            data = dict(entries=[], guest="Remote", done=False)
            atomic_write(html, page)
        else:
            data = load_session(snapshot)
        session = Session(snapshot, data)
        try:
            if op in ("guest", "local"):
                return session.run(op, text)
            if op == "finish":
                data["done"] = True
            message = text or ("Session started" if op == "start" else "Session saved")
            for line in sanitize(message.splitlines()):
                session.record("win", "mark", line)
        finally:
            if session.data["entries"] and session.data["entries"][-1][5] == "live":
                session.flush()
                if os.getenv("TANDEM_HISTORY", "").lower() != "off":
                    try:
                        import workflow_store
                        record = workflow_store.register if op == "start" else workflow_store.update
                        record(config_dir(), folder, data)
                    except (ImportError, OSError, ValueError):
                        # A private history failure must never change the command's exit code.
                        print("Workflow history unavailable. The session was saved locally.", file=sys.stderr)
    if op in ("start", "finish"):
        print(html)
    return 0


def main(argv):
    if not argv or argv in (["-h"], ["--help"], ["help"]):
        print(HELP)
        return 0
    if argv == ["doctor"]:
        doctor()
        return 0
    if len(argv) == 2 and argv[0] == "theme":
        theme_action(argv[1].lower())
        return 0
    if argv == ["workflows"]:
        import workflow_view
        workflow_view.serve(config_dir(), terminal_page(workflows=True), read_workflow)
        return 0
    if len(argv) == 2 and argv[0] == "add":
        import workflow_store
        folder = Path(argv[1]).expanduser().resolve(strict=True)
        workflow_store.register(config_dir(), folder, read_workflow(folder))
        print("Session added to local workflow history.")
        return 0
    if len(argv) not in (2, 3) or argv[0] not in ("start", "finish", "section", "local", "guest"):
        raise ValueError(HELP)
    op, path = argv[:2]
    text = argv[2] if len(argv) == 3 else ""
    if op in ("section", "local", "guest") and not text.strip():
        raise ValueError("Supply a command or heading")
    return session_action(op, Path(path).expanduser().resolve(), text)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError) as exc:
        print(f"TandemTerminal: {exc}", file=sys.stderr)
        sys.exit(1)
