#!/usr/bin/python3
import json,sys,subprocess,os,time
from pathlib import Path
def run(*a):
    return subprocess.check_output(a,text=True,timeout=20).strip()
def kubectl(*args):
    return run('kubectl','--kubeconfig=/etc/kubernetes/admin.conf','--request-timeout=8s',*args)
def check():
    for path in ('/livez','/readyz'):
        if kubectl('get','--raw='+path)!='ok': raise ValueError(path)
    version=json.loads(kubectl('get','--raw=/version'))['gitVersion']
    if not version.startswith('v1.36.'): raise ValueError(version)
    nodes=json.loads(kubectl('get','nodes','-o','json'))['items']
    if not nodes: raise ValueError('no nodes registered')
    names={n['metadata']['name'] for n in nodes}
    masters={n['metadata']['name'] for n in nodes if 'node-role.kubernetes.io/control-plane' in n['metadata']['labels']}
    if not masters: raise ValueError('no control plane registered')
    for key,actual in [('EXPECTED_NODES',names),('EXPECTED_MASTERS',masters)]:
        missing=set(os.getenv(key,'').split())-actual
        if missing: raise ValueError('missing '+key+': '+str(sorted(missing)))
    pods=json.loads(kubectl('-n','kube-system','get','pods','-o','json'))['items']
    ready={p['metadata']['name'] for p in pods if p['status'].get('phase')=='Running' and any(c['type']=='Ready' and c['status']=='True' for c in p['status'].get('conditions',[]))}
    for m in masters:
        for component in ('kube-apiserver','kube-controller-manager','kube-scheduler'):
            if component+'-'+m not in ready: raise ValueError(component+' not ready on '+m)
    for n in nodes:
        name=n['metadata']['name']
        cond={c['type']:c for c in n['status'].get('conditions',[])}
        c=cond.get('Ready',{})
        for k in ('MemoryPressure','DiskPressure','PIDPressure'):
            if cond.get(k,{}).get('status')=='True': raise ValueError(name+' '+k)
        if c.get('status')=='True': print(name,'Ready'); continue
        msg=c.get('message','').lower()
        if c.get('status')!='False' or not ('networkpluginnotready' in msg or 'cni plugin not initialized' in msg) or any(t in msg for t in ('runtime is down','runtime not ready','pleg','container runtime is not','runtime status check','failed to create',';')):
            raise ValueError(name+' '+str(c))
        print(name,'WARN: waiting for CNI:',msg)
    print(version,'API livez/readyz OK; control-plane pods ready:',sorted(masters))
    print('CoreDNS and pod networking excluded until CNI installation')
for attempt in range(31):
    try:
        check()
        break
    except (ValueError,KeyError,subprocess.SubprocessError) as err:
        if attempt==30: sys.exit('FAIL: '+str(err))
        time.sleep(4)
