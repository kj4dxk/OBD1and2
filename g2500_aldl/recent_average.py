"""Finite exponential window: retain untouched cells, replace on a new visit."""
from collections import deque
import math

WINDOW_SECONDS=15.0
HALF_LIFE_SECONDS=3.0
VISIT_GAP_SECONDS=10.0


class RecentAverages:
    def __init__(self):self.windows={}

    def forget_metric(self,metric):
        self.windows={key:window for key,window in self.windows.items() if key[0][-1]!=metric}

    def add(self,key,cell,value,received):
        identity=(key,cell)
        window=self.windows.setdefault(identity,deque())
        if window and (received<window[-1][0] or received-window[-1][0]>VISIT_GAP_SECONDS):window.clear()
        window.append((received,value))
        while window and received-window[0][0]>WINDOW_SECONDS:window.popleft()
        weights=[2**(-(received-t)/HALF_LIFE_SECONDS) for t,_ in window]
        total=sum(weights);squared=sum(w*w for w in weights)
        mean=sum(w*x for w,(_,x) in zip(weights,window))/total
        m2=sum(w*(x-mean)**2 for w,(_,x) in zip(weights,window))
        # Remove dormant transient buffers without erasing their saved cells.
        self.windows={k:v for k,v in self.windows.items() if v and received-v[-1][0]<=VISIT_GAP_SECONDS}
        return dict(count=len(window),sum=sum(x for _,x in window),mean=mean,m2=m2,
                    weight_sum=total,weight_squared_sum=squared)


def weighted_value(metric,entry):
    if metric=='TPS_Variation':
        denominator=entry['weight_sum']-entry['weight_squared_sum']/entry['weight_sum']
        return math.sqrt(max(0,entry['m2'])/denominator) if entry['count']>=2 and denominator>0 else None
    return entry['mean']
