"""Publish run results without local paths: runs/results.jsonl -> results/agent_runs.json"""
import json,re
out=[]
for l in open("runs/results.jsonl",encoding="utf-8"):
    r=json.loads(l); r["text"]=re.sub(r"[A-Z]:[^\s'\"`]*mcpservers","REPO",r["text"]); out.append(r)
json.dump(out,open("results/agent_runs.json","w",encoding="utf-8",newline="\n"),indent=1,ensure_ascii=False); print(len(out))
