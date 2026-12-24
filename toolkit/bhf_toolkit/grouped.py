"""Exact common-shift sensitivity under a *record-slot* budget.

Within each known group of incumbents a single nonnegative integer shift d
is applied to every incumbent in the group. Its charge is group size*d.
This is a restriction, not an empirically estimated dependency model.
"""
from collections import defaultdict
import numpy as np
from . import inputs

def grouped_curve(cost,weights,groups,B):
    c,w=inputs(cost,weights,B)
    if len(groups)!=len(c) or any(g is None or g=='' for g in groups):
        raise ValueError('Every incumbent needs a nonempty group identifier')
    buckets=defaultdict(list)
    for ci,wi,g in zip(c,w,groups): buckets[g].append((int(ci),int(wi)))
    a=np.zeros(B+1,dtype=w.dtype)
    for items in buckets.values():
        # One group choice only; never update from the current group's new row.
        options=defaultdict(int)
        for ci,wi in items: options[ci]+=wi
        prev=a; a=prev.copy(); gain=0
        for ci,wi in sorted(options.items()):
            gain+=wi; k=len(items)*ci
            if k>B: break
            a[k:]=np.maximum(a[k:],prev[:-k]+gain)
    return a
