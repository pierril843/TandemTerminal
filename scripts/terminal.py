"""Per-chat Local / Ubuntu terminal. One writer, atomic snapshots, no daemon."""
import base64, ctypes, datetime, ipaddress, json, os, re, subprocess, sys, time, uuid
from pathlib import Path
import msvcrt

sys.stdout.reconfigure(encoding='utf-8',errors='replace')
clock=ctypes.windll.kernel32.GetSystemTimePreciseAsFileTime
def now():
    ticks=ctypes.c_ulonglong()
    clock(ctypes.byref(ticks))
    return (ticks.value-116444736000000000)//10000
def clean(line):
    line=re.sub(r'\x1b\[[0-9;?]*[A-Za-z]','',line)
    if re.search(r'(?i)(?:authorization\s*:|\b(?:password|passwd|access[_-]?token|refresh[_-]?token|api[_-]?key|client_secret|bearer|secret|token)\b\s*[:= ]|-----\w+ .*PRIVATE KEY|://[^\s/]+:[^\s/]+@|[?&](?:code|token|state)=|\b(?:sk-|github_pat_|ghp_)[\w-]{12,})',line):
        return '[sensitive line omitted]'
    return line
assets = Path(__file__).resolve().parents[1] / 'assets'
theme_file = Path(os.environ['LOCALAPPDATA']) / 'Codex' / 'SYSLOG' / 'theme.txt'

def theme_ids():
    return [row[0] for row in json.loads((assets / 'themes.json').read_text(encoding='utf-8'))]

def saved_theme():
    try:
        theme = theme_file.read_text(encoding='utf-8').strip()
        if theme in theme_ids():
            return {'id': theme, 'at': theme_file.stat().st_mtime_ns // 1000000}
    except (OSError, UnicodeError):
        pass
    return None

def set_theme(theme):
    if theme == 'get':
        print((saved_theme() or {'id':'matrix'})['id'])
        return
    if theme not in theme_ids():
        raise SystemExit('Choose a theme ID: ' + ', '.join(theme_ids()))
    theme_file.parent.mkdir(parents=True,exist_ok=True)
    tmp = theme_file.with_suffix('.' + uuid.uuid4().hex + '.tmp')
    try:
        tmp.write_text(theme + '\n',encoding='utf-8')
        os.replace(tmp, theme_file)
    finally:
        tmp.unlink(missing_ok=True)
    print('Default for new SYSLOG sessions: ' + theme)

def terminal_page():
    """Bundle trusted local theme resources once, before starting the session."""
    def include(match):
        kind, name = match.groups()
        if kind == 'FILE':
            return render(name)
        if kind == 'FONT':
            resource, mime = assets / 'fonts' / (name + '.woff2'), 'font/woff2'
        elif name.endswith('.png'):
            resource, mime = assets / 'images' / name, 'image/png'
        else:
            resource, mime = assets / 'images' / (name + '.webp'), 'image/webp'
        return 'data:' + mime + ';base64,' + base64.b64encode(resource.read_bytes()).decode('ascii')
    def render(name):
        template = (assets / name).read_text(encoding='utf-8')
        return re.sub(r'@@(FILE|IMAGE|FONT):([a-z0-9-]+(?:\.[a-z]+)?)@@', include, template)
    return render('terminal.html').replace('@@PREFERENCE@@',json.dumps(saved_theme()))

if len(sys.argv)<3: raise SystemExit('Usage: terminal.ps1 start|local|guest|section|finish folder [text] or theme id')
if sys.argv[1]=='theme':
    set_theme(sys.argv[2].lower())
    raise SystemExit(0)
op=sys.argv[1];folder=Path(sys.argv[2]).resolve();msg=sys.argv[3] if len(sys.argv)>3 else ''
if op not in ('start','guest','local','section','finish'):raise SystemExit('Unknown log operation')
if op in ('local','guest','section') and not msg.strip():raise SystemExit('Supply a command or heading')
html=folder/'Ubuntu VM Live.html';js=folder/'Ubuntu VM log.js'
if op=='start':
    page=terminal_page()
    folder.mkdir(parents=True,exist_ok=False)
    html.write_text(page,encoding='utf-8')
if not html.is_file():raise SystemExit('Start a new session first')
lock=(folder/'.writing').open('a+b')
try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
except OSError:raise SystemExit('A command is active in this log. Serialize commands.')
prefix='window.receiveVM('
if op=='start':
    data=dict(entries=[],guest='bash',done=False)
else:
    raw=js.read_text(encoding='utf-8')
    if not raw.startswith(prefix) or not raw.endswith(');\n'):raise SystemExit('Unexpected terminal data format')
    data=json.loads(raw[len(prefix):-3])
    if data['done']:raise SystemExit('Saved session. Use a new folder.')
    for row in data['entries']:row[5]='early'
source='vm' if op=='guest' else 'win'
last_flush=0
def flush():
    global last_flush
    data.update(now=now(),key=uuid.uuid4().hex)
    temp=folder/'.log-update.tmp'
    text=json.dumps(data,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
    temp.write_bytes((prefix+text+');\n').encode('utf-8'))
    for n in range(12):
        try:os.replace(temp,js);break
        except PermissionError:
            if n==11:raise
            time.sleep(.05)
    last_flush=time.monotonic()
def record(kind,s,print_line=False):
    ms=now()
    dt=datetime.datetime.fromtimestamp(ms//1000).astimezone()
    stamp=dt.strftime('%H:%M:%S')+'.%03d'%(ms%1000)
    detail=dt.strftime('%Y-%m-%d ')+stamp+' '+dt.strftime('%z')
    safe=clean(s)
    if not kind:
        if re.search(r'(?i)^\s*(E:|fatal|traceback)|\b(error|failed|timeout|timed out|permission denied|not found|refused)\b',safe):kind='err'
        elif re.search(r'(?i)^\s*W:|\bwarn(ing)?\b',safe):kind='warn'
    data['entries'].append([stamp,detail,source,kind,safe,'live'])
    data['changed']=ms
    if print_line:print(safe,flush=True)
    if time.monotonic()-last_flush>.65:flush()
def execute():
    if op=='start':
        record('mark',msg or 'Session started');print(html);return 0
    if op=='section':record('mark',msg);return 0
    if op=='finish':
        data['done']=True;record('mark',msg or 'Session saved');print(html);return 0
    for line in msg.splitlines():record('cmd',line)
    flush()
    if op=='guest':
        alias=os.getenv('TANDEM_SSH_HOST','')
        if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*',alias):raise SystemExit('Set TANDEM_SSH_HOST to a trusted SSH alias')
        args=['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=10','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=3',alias,'bash -s']
        # The SSH server address is the third field of SSH_CONNECTION.
        payload=("printf '__VM_ADDRESS__%s\\n' \"$SSH_CONNECTION\"\n"+msg.replace('\r','')+'\n').encode()
    else:
        body="[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)\n"+msg+"\nif(!$?){if($LASTEXITCODE){exit $LASTEXITCODE};exit 1}\n"
        args=['pwsh.exe','-NoProfile','-NonInteractive','-Command',body]
        payload=None
    p=subprocess.Popen(args,stdin=subprocess.PIPE if payload else subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if payload:
        import threading
        def write():
            try:
                with p.stdin:p.stdin.write(payload)
            except BrokenPipeError:pass
        threading.Thread(target=write,daemon=True).start()
    private=False;identify=op=='guest'
    for raw in p.stdout:
        line=raw.decode('utf-8','replace').rstrip('\r\n')
        if identify and line.startswith('__VM_ADDRESS__'):
            identify=False
            parts=line[len('__VM_ADDRESS__'):].split()
            if len(parts)==4:
                try:data['guest']='bash@'+str(ipaddress.ip_address(parts[2]))
                except ValueError:pass
            flush();continue
        if re.search(r'-----BEGIN .*PRIVATE KEY',line):private=True
        if private:
            if '-----END ' in line and 'PRIVATE KEY' in line:
                private=False;record('warn','[private block omitted]',True)
            continue
        record('',line,True)
    rc=p.wait()
    if rc:record('err','Exit status '+str(rc),True)
    return rc
try:
    try:code=execute()
    except Exception as exc:
        record('err',type(exc).__name__+' while running the terminal helper',True);raise
finally:
    try:flush()
    finally:
        lock.close()
        try:(folder/'.writing').unlink()
        except OSError:pass
sys.exit(code)

