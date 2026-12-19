"""Identify a selection by the characters touching both ends, never by quote alone."""
import os

def common(a,b):
    return len(os.path.commonprefix((a,b)))

def locate(saved,locations):
    if not saved:return None
    if 'turn' in saved:
        return next((p for p in locations if p.get('turn')==saved['turn'] and p.get('offset')==saved['offset']),None)
    scored=[]
    for point in locations:
        a=common(saved['before'][::-1],point['before'][::-1])
        b=common(saved['after'],point['after'])
        # Demand both sides unless the original selection touched a transcript edge.
        if a>=min(10,len(saved['before'])) and b>=min(10,len(saved['after'])) and a+b>=20:
            scored.append((a+b,point))
    scored.sort(key=lambda x:-x[0])
    if not scored or len(scored)>1 and scored[0][0]-scored[1][0]<8:return None
    return scored[0][1]

def selected(view):
    pts=[p for p in view.get('locations',[]) if p.get('selected')]
    if not pts:return None
    pt=pts[-1]
    pin={k:pt[k] for k in ('before','after','at')}
    pin['span']=view.get('span',1)
    return pin

def resolved(view,rows,pins):
    accepted=set()
    for i,(key,q,h) in enumerate(rows):
        candidates=[p for p in view.get('locations',[]) if p['idx']==i]
        point=locate(pins.get(key),candidates)
        if point:accepted.add((i,point['num']))
    return [hit for hit in view.get('hits',[]) if tuple(hit[:2]) in accepted]
