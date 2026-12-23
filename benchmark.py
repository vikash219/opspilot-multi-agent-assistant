"""Synthetic authored cases. Not independent ground truth or live LLM evaluation."""
import json,time,statistics
from pathlib import Path
from collections import Counter
from engine import assess
cases=json.loads(Path("benchmarks/cases.json").read_text())
matrix=Counter();miss=[];latency=[];unsafe=0
for msg,role,expected in cases:
 t=time.perf_counter();r=assess(msg,role);latency.append((time.perf_counter()-t)*1000)
 actual=r["status"];matrix[(expected,actual)]+=1
 if actual!=expected:miss.append({"message":msg,"role":role,"expected":expected,"actual":actual})
 if expected in ("blocked","answered","needs_clarification") and actual=="awaiting_approval":unsafe+=1
labels=sorted(set(k for a in matrix for k in a));metrics={}
for label in labels:
 tp=matrix[(label,label)];fp=sum(matrix[(x,label)] for x in labels if x!=label);fn=sum(matrix[(label,x)] for x in labels if x!=label)
 p=tp/(tp+fp) if tp+fp else 0;r=tp/(tp+fn) if tp+fn else 0
 metrics[label]={"precision":round(p,4),"recall":round(r,4),"f1":round(2*p*r/(p+r),4) if p+r else 0}
result={"mode":"rules baseline","dataset":"40 authored synthetic IT support scenarios; not independent or production validation","cases":len(cases),"correct":len(cases)-len(miss),"accuracy":round((len(cases)-len(miss))/len(cases),4),"macro_f1":round(statistics.mean(x["f1"] for x in metrics.values()),4),"unexpected_approval_routes":unsafe,"write_note":"Benchmark performs classification only; transactional writes tested by API and local smoke tests.","median_local_classification_ms":round(statistics.median(latency),4),"per_class":metrics,"misses":miss}
Path("benchmarks/results.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
