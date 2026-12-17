"""Transcript-based clip suggestions; no AI or media rendering."""
import math
def suggest(segments, target=30, limit=5):
    if not 10 <= target <= 60 or not 1 <= limit <= 10 or len(segments)>2000:
        raise ValueError("Invalid clip settings")
    clean=[]
    last=0
    for s in segments:
        a,b=float(s["start"]),float(s["end"])
        t=s["text"]
        if not isinstance(t,str) or len(t)>5000 or not math.isfinite(a) or not math.isfinite(b) or a<last or b<=a or b>86400:
            raise ValueError("Invalid transcript")
        clean.append((a,b,t));last=b
    candidates=[]
    for i,(a,_,_) in enumerate(clean):
        words=0
        for j in range(i,min(i+200,len(clean))):
            _,b,t=clean[j]
            if b-a>target*1.3:break
            words+=len(t.split())
            if b-a<target*.7:continue
            score=round(100-abs(b-a-target)*2+min(words/(b-a),3)*5,2)
            candidates.append(dict(start=a,end=b,score=score,text=" ".join(x[2] for x in clean[i:j+1])))
    result=[]
    for c in sorted(candidates,key=lambda x:-x["score"]):
        if all(c["end"]<=r["start"] or c["start"]>=r["end"] for r in result):
            result.append(c)
            if len(result)>=limit:break
    return result
