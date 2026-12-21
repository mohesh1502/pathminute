"""Estimate the critical path of a build from task timings. Never runs tasks."""
import argparse, json, html, stat
from pathlib import Path
from graphlib import TopologicalSorter, CycleError


import os
import hashlib
import base64


def regular(path):
    # Limit input before parsing and check the descriptor that is actually read.
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise ValueError("Expected a regular file")
        raw = source.read(2097153)
    if len(raw) > 2097152:
        raise ValueError("Input exceeds 2 MiB")
    return raw


def reject_constant(_):
    raise ValueError("Nonstandard JSON number")


def page(doc):
    text = report(doc)
    css = text.split('<style>', 1)[1].split('</style>', 1)[0]
    digest = base64.b64encode(hashlib.sha256(css.encode('utf-8')).digest()).decode('ascii')
    return text.replace("'unsafe-inline'", "'sha256-" + digest + "'", 1)

def unique(items):
    if len(dict(items)) != len(items):
        raise ValueError("Duplicate field")
    return dict(items)

def analyze(data):
    if not isinstance(data,dict) or not 1 <= len(data) <= 2000:
        raise ValueError("Expected 1 to 2000 tasks")
    parents={}
    for k,v in data.items():
        if not isinstance(k,str) or not k.strip() or len(k)>120 or not k.isprintable():
            raise ValueError("Invalid task name")
        if not isinstance(v,dict) or set(v)!={'ms','needs'} or type(v['ms']) is not int or not 0<=v['ms']<=86400000:
            raise ValueError("Use integer milliseconds from 0 to 86400000 and a needs array")
        deps=v['needs']
        if not isinstance(deps,list) or any(not isinstance(d,str) or d not in data for d in deps) or len(deps)!=len(set(deps)):
            raise ValueError("Unknown or repeated dependency")
        parents[k]=sorted(deps)
    try:
        order=list(TopologicalSorter({k:parents[k] for k in sorted(parents)}).static_order())
    except CycleError as e:
        raise ValueError("Dependency cycle") from e
    finish={}
    for k in order:
        finish[k]=data[k]['ms']+max((finish[d] for d in parents[k]),default=0)
    end=max(finish.values())
    latest=dict.fromkeys(order,end)
    for k in reversed(order):
        for d in parents[k]:
            latest[d]=min(latest[d],latest[k]-data[k]['ms'])
    return dict(elapsed_ms=end,work_ms=sum(t['ms'] for t in data.values()),
                tasks=[dict(name=k,start=finish[k]-data[k]['ms'],finish=finish[k],
                            slack=latest[k]-finish[k],needs=parents[k]) for k in order])

def report(doc):
    def card(t):
        title=html.escape(t['name'])
        deps=html.escape(', '.join(t['needs']) or 'None')
        slack=t['slack']
        status='Critical' if not slack else f'{slack:,} ms slack'
        return f'<details><summary><b>{status}</b> {title}</summary><p>Start {t["start"]:,} ms · Finish {t["finish"]:,} ms</p><p>Needs: {deps}</p></details>'
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Pathminute · build time</title>
<style>body{{margin:6% auto;width:88%;max-width:50rem;font:1rem/1.6 system-ui;background:#101931;color:#f7f4ea;overflow-wrap:anywhere}}h1{{font-size:clamp(2rem,6vw,4rem);line-height:1.1}}details{{border-top:1px solid #456;padding:1rem 0}}summary{{cursor:pointer}}b{{color:#69e3c0;margin-right:1rem}}summary:focus-visible{{outline:2px solid gold}}</style>
<main><b>PATHMINUTE / LOCAL BUILD</b><h1>{doc['elapsed_ms']:,} ms minimum</h1>
<p>{doc['work_ms']:,} ms serial work · unlimited parallel workers assumed</p>
<p>Expand a task to see timing and dependencies. Critical tasks have zero slack.</p>
{''.join(map(card,doc['tasks']))}</main></html>"""

def load(path):
    raw = regular(path)
    return json.loads(raw.decode('utf8'),object_pairs_hook=unique, parse_constant=reject_constant)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input')
    cli.add_argument('--html',action='store_true')
    args=cli.parse_args()
    try:
        doc=analyze(load(args.input))
        print(page(doc) if args.html else json.dumps(doc,indent=2))
    except (OSError,ValueError,RecursionError) as e:
        cli.error(str(e) if type(e) is ValueError else "Invalid or unreadable input")
