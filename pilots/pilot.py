import subprocess,json,os,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
R=os.environ["TEMP"].replace("\\","/")+"/mcpservers"; P=os.path.abspath(".venv/Scripts/python.exe").replace("\\","/")
cfg=json.dumps({"mcpServers":{"git":{"command":P,"args":["-m","mcp_server_git","--repository",R]}}})
D=tempfile.mkdtemp(); open(D+"/mcp.json","w").write(cfg)
Q={"day":"How many commits landed on March 28, 2025?","since":"How many commits have there been since December 24?","range":"List how many commits we made between 2025-03-28 and 2025-03-29.","standup":"Did anything get merged on 2025-03-28? Give me the number of commits."}
def run(a):
    m,k,i=a
    try: o=subprocess.run(["claude.cmd","-p",f"{Q[k]} The repo is at {R}. End with a line 'ANSWER: <number>'.","--model",m,"--mcp-config",D+"/mcp.json","--strict-mcp-config","--setting-sources","","--tools","","--allowedTools","mcp__git__git_log,mcp__git__git_show","--system-prompt","You are a release analyst. Answer questions about a git repository using the tools.","--output-format","stream-json","--verbose","--no-session-persistence"],capture_output=True,text=True,encoding="utf-8",cwd=D,timeout=55).stdout
    except subprocess.TimeoutExpired: return a,"TIMEOUT",""
    open(f"runs/pilot/{m}.{k}.{i}.jsonl","w",encoding="utf-8").write(o)
    c=[];r=""
    for l in o.splitlines():
        try:e=json.loads(l)
        except: continue
        if e.get("type")=="assistant": c+=[(x["input"].get("start_timestamp"),x["input"].get("end_timestamp"),x["input"].get("max_count")) for x in e["message"]["content"] if x["type"]=="tool_use" and "log" in x["name"]]
        if e.get("type")=="result": r=e.get("result","")[-40:].replace("\n"," ")
    return a,c,r
jobs=[(m,k,i) for m in ("haiku","sonnet") for k in Q for i in (1,2)]
with ThreadPoolExecutor(8) as p:
    for a,c,r in p.map(run,jobs): print(a,c,"|",ascii(r))
