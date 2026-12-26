"""Compare lab-only snapshots. This does not certify GUI approval or remote input."""
import argparse, json
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('before',type=Path)
parser.add_argument('after',type=Path)
args=parser.parse_args()
before=json.loads(args.before.read_text(encoding='utf-8-sig'))
after=json.loads(args.after.read_text(encoding='utf-8-sig'))
assert before['hostName']==after['hostName']
assert before['hostName'] in {'MERTEGE-LAB','MERTEGE-OP'}, 'Disposable lab only'
assert before['realUserProfileImported'] is False and after['realUserProfileImported'] is False
b={f['path']:f['sha256'] for f in before['stockFiles']}
a={f['path']:f['sha256'] for f in after['stockFiles']}
changed=sorted(p for p in b if p in a and b[p]!=a[p])
missing=sorted(set(b)-set(a))
added=sorted(set(a)-set(b))
def stock_processes(snapshot):
    return {p['ProcessId']:p for p in snapshot['processes'] if (p.get('ExecutablePath') or '').lower().startswith('c:\\program files\\rustdesk\\')}
bp,ap=stock_processes(before),stock_processes(after)
def services(snapshot):
    return {s['Name']:(s['State'],s['StartMode'],s['PathName'],s['ProcessId']) for s in snapshot['services'] if s['Name'].lower()=='rustdesk'}
bs,as_=services(before),services(after)
report={'hostName':before['hostName'],'beforeAt':before['at'],'afterAt':after['at'],
        'allExistingStockFilesByteIdentical':not changed and not missing,
        'changedStockFiles':changed,'missingStockFiles':missing,'addedStockFiles':added,
        'stockProcessIdsPreserved':not(set(bp)-set(ap)),
        'lostStockProcessIds':sorted(set(bp)-set(ap)),
        'stockServiceIdentityStatePreserved':bool(bs) and bs==as_,
        'beforeEstablishedStockConnections':len(before['stockConnections']),
        'afterEstablishedStockConnections':len(after['stockConnections']),
        'guiSessionContinuityRequiresSeparateObservation':True,
        'approvalImageInputExitAcceptedByThisScript':False}
print(json.dumps(report,indent=2))
raise SystemExit(0 if report['allExistingStockFilesByteIdentical'] and report['stockProcessIdsPreserved'] and report['stockServiceIdentityStatePreserved'] else 1)
