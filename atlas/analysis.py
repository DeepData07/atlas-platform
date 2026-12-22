import math
import re
import statistics
from collections import Counter

def detect(values):
    if not isinstance(values,list) or not 6 <= len(values) <= 4096:
        raise ValueError("expected 6–4096 samples")
    if any(type(v) not in (float,int) or not math.isfinite(v) or abs(v)>1e12 for v in values):
        raise ValueError("invalid sample")
    baseline = values[:-1]
    center = statistics.median(baseline)
    mad = statistics.median(abs(v-center) for v in baseline)
    scale = max(1.4826*mad, 0.01*max(abs(center),1))
    score = abs(values[-1]-center)/scale
    return {"anomaly":score>4,"score":round(score,3),"baseline":center}

def tokens(text):
    return re.findall(r"[a-z0-9]+",text.lower())

def retrieve(query, rows):
    q = set(tokens(query))
    if not q:
        return []
    docs = [Counter(tokens(r["service"]+" "+r["summary"])) for r in rows]
    result = []
    for row, doc in zip(rows, docs):
        score = sum(math.log(1+(len(docs)-sum(t in d for d in docs)+.5)/(sum(t in d for d in docs)+.5))*doc[t]/(doc[t]+1.2) for t in q if t in doc)
        if score:
            result.append({**row,"score":round(score,5)})
    return sorted(result,key=lambda r:(-r["score"],r["id"]))[:5]
