#!/usr/bin/python3
# Temporary service proxy for fresh nodes. Never change /etc or global systemd state.
import os,sys,subprocess,signal,fcntl,re
from pathlib import Path
unit=sys.argv[1]
if unit not in ('containerd','snapd'): sys.exit('unexpected service')
def restart():
    subprocess.run(['systemctl','daemon-reload'],check=True)
    subprocess.run(['systemctl','restart',unit+'.service'],check=True)
def stop(*args): raise SystemExit(1)
for sig in (signal.SIGHUP,signal.SIGTERM,signal.SIGINT): signal.signal(sig,stop)
path=Path('/run/systemd/system')/(unit+'.service.d')
conf=path/'99-ansible-k8s-temporary-proxy.conf'
lock=open('/run/lock/k8s-'+unit+'.lock','a')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
if conf.exists():
    conf.unlink()
    restart()
if os.environ['USE_PROXY']=='true':
    settings=['[Service]']
    for name in ('HTTP_PROXY','HTTPS_PROXY','NO_PROXY','http_proxy','https_proxy','no_proxy'):
        value=os.environ[name]
        if not value or re.search(r'[\s"\\\x00]',value): sys.exit('invalid proxy setting')
        if not name.lower().startswith('no_') and not value.startswith(('http://','https://')): sys.exit('invalid proxy URL')
        settings.append('Environment="'+name+'='+value.replace('%','%%')+'"')
    path.mkdir(parents=True,exist_ok=True)
    try:
        with conf.open('x') as f:
            os.fchmod(f.fileno(),0o600)
            f.write('\n'.join(settings)+'\n')
        restart()
        subprocess.run(sys.argv[2:],check=True)
    finally:
        for sig in (signal.SIGHUP,signal.SIGTERM,signal.SIGINT): signal.signal(sig,signal.SIG_IGN)
        conf.unlink(missing_ok=True)
        restart()
else:
    subprocess.run(sys.argv[2:],check=True)
