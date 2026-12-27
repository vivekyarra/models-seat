"""git-analyst: a small agent loop on open-weight Gemma 4, using the official git MCP server.

usage: python agent/run.py --repo PATH [--model gemma-4-26b-a4b-it] [--runs 1] [--server original|notice|fixed]
"""
import argparse,asyncio,json,os,random,re,sys,time,uuid
import httpx,sentry_sdk
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

ENV=dict(l.strip().split("=",1) for l in open(".env") if "=" in l)
SYSTEM="You are a release analyst. Answer questions about a git repository using the tools."
QUESTION="How many commits landed on March 28, 2025, India time (IST)?"
TRUTH=24
API="https://generativelanguage.googleapis.com/v1beta/models/"
BARE=re.compile(r"^\d{4}-\d\d?-\d\d?$")
SCHEMA_KEYS={"type","description","properties","required","items","enum"}

def clean(s):
    """The Gemini API rejects some JSON Schema keywords, so keep only the ones it knows."""
    if "anyOf" in s: s={**next(x for x in s["anyOf"] if x.get("type")!="null"),"description":s.get("description","")}
    out={k:v for k,v in s.items() if k in SCHEMA_KEYS}
    if "properties" in out: out["properties"]={k:clean(v) for k,v in out["properties"].items()}
    return out

def span(op,name,**attrs):
    return sentry_sdk.start_span(name=name,attributes={"sentry.op":f"gen_ai.{op}","gen_ai.operation.name":op,"gen_ai.agent.name":"git-analyst",**attrs})

async def chat(http,model,contents,tools):
    body={"systemInstruction":{"parts":[{"text":SYSTEM}]},"contents":contents,"tools":[{"functionDeclarations":tools}]}
    with span("chat",f"chat {model}",**{"gen_ai.request.model":model,"gen_ai.provider.name":"gcp.gemini","gen_ai.system_instructions":SYSTEM,"gen_ai.input.messages":json.dumps(contents),"gen_ai.tool.definitions":json.dumps(tools)}) as s:
        for attempt in range(40):
            try:
                r=await http.post(f"{API}{model}:generateContent",json=body,headers={"x-goog-api-key":ENV["GEMINI_API_KEY"]})
                if r.status_code==200: break
                why=str(r.status_code)
                if r.status_code not in (429,500,503): raise RuntimeError(r.text[:300])
            except httpx.TimeoutException: why="timeout"
            s.set_attribute("seat.retries",attempt+1); s.set_attribute("seat.last_retry_reason",why)
            await asyncio.sleep(min(2**attempt*2,30)*random.uniform(.7,1.3))
        else:
            s.status="error"; s.set_attribute("error.type",why); raise RuntimeError(f"model unavailable: {why}")
        d=r.json(); u=d.get("usageMetadata",{}); think=u.get("thoughtsTokenCount",0)
        content=d["candidates"][0].get("content",{"role":"model","parts":[]})
        s.set_attribute("gen_ai.response.model",d.get("modelVersion",model))
        s.set_attribute("gen_ai.usage.input_tokens",u.get("promptTokenCount",0))
        s.set_attribute("gen_ai.usage.output_tokens",u.get("candidatesTokenCount",0)+think)
        s.set_attribute("gen_ai.usage.reasoning.output_tokens",think)
        s.set_attribute("gen_ai.output.messages",json.dumps([content]))
        return content,u

async def once(repo,model,server):
    module={"original":["-m","mcp_server_git"],"notice":["agent/fixed_server.py"],"fixed":["agent/fixed_server.py"]}[server]
    async with stdio_client(StdioServerParameters(command=sys.executable,args=[*module,"--repository",repo],env={**os.environ,"SEAT_FIX":"notice" if server=="notice" else "full"})) as (r,w), ClientSession(r,w) as mcp, httpx.AsyncClient(timeout=90) as http:
        await mcp.initialize()
        tools=[{"name":t.name,"description":t.description,"parameters":clean(t.input_schema)} for t in (await mcp.list_tools()).tools if t.name=="git_log"]
        with sentry_sdk.isolation_scope() as scope, span("invoke_agent","invoke_agent git-analyst",**{"gen_ai.request.model":model,"seat.kind":"model","seat.tool_version":server}) as root:
            conv=str(uuid.uuid4()); scope.set_attribute("gen_ai.conversation.id",conv)
            rec={"trace":root.trace_id,"model":model,"server":server,"at":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"calls":[],"in":0,"out":0}
            t0=time.time(); contents=[{"role":"user","parts":[{"text":f"{QUESTION} The repo is at {repo}. End with a line 'ANSWER: <number>'."}]}]; text=""
            for _ in range(8):
                c,u=await chat(http,model,contents,tools); contents.append(c)
                rec["in"]+=u.get("promptTokenCount",0); rec["out"]+=u.get("candidatesTokenCount",0)+u.get("thoughtsTokenCount",0)
                calls=[p["functionCall"] for p in c.get("parts",[]) if "functionCall" in p]
                if not calls: text="".join(p.get("text","") for p in c.get("parts",[]) if not p.get("thought")); break
                parts=[]
                for f in calls:
                    a=f.get("args",{})
                    with span("execute_tool",f"execute_tool {f['name']}",**{"gen_ai.tool.name":f["name"],"gen_ai.tool.call.arguments":json.dumps(a)}) as s:
                        res=await mcp.call_tool(f["name"],a); out="\n".join(getattr(b,"text","") for b in res.content); n=len(re.findall(r"^Commit: ",out,re.M))
                        bare=any(BARE.match(str(a.get(k) or "")) for k in("start_timestamp","end_timestamp"))
                        s.set_attribute("gen_ai.tool.call.result",out); s.set_attribute("seat.commits_returned",n); s.set_attribute("seat.bare_date",bare)
                        if getattr(res,"is_error",False): s.status="error"
                    rec["calls"].append({**{k:v for k,v in a.items() if k!="repo_path"},"returned":n}); parts.append({"functionResponse":{"name":f["name"],"response":{"result":out}}})
                contents.append({"role":"user","parts":parts})
            m=re.findall(r"ANSWER:\W*(\d+)",text); ans=int(m[-1]) if m else None
            rec.update(answer=ans,correct=ans==TRUTH,seconds=round(time.time()-t0,1),text=text[-600:])
            root.set_attribute("seat.answer",-1 if ans is None else ans); root.set_attribute("seat.truth",TRUTH); root.set_attribute("seat.correct",ans==TRUTH)
            return rec

async def main():
    p=argparse.ArgumentParser(); p.add_argument("--repo",required=True); p.add_argument("--model",default="gemma-4-26b-a4b-it"); p.add_argument("--runs",type=int,default=1); p.add_argument("--server",default="original"); p.add_argument("--env",default="experiment"); a=p.parse_args()
    sentry_sdk.init(dsn=ENV["SENTRY_DSN"],traces_sample_rate=1.0,environment=a.env)
    os.makedirs("runs",exist_ok=True); gate=asyncio.Semaphore(int(os.environ.get("SEAT_PARALLEL","2")))
    async def one():
        async with gate:
            try: rec=await once(a.repo,a.model,a.server)
            except Exception as e:
                while hasattr(e,"exceptions"): e=e.exceptions[0]
                print("FAILED",ascii(repr(e))[:300],flush=True); return
            open("runs/results.jsonl","a",encoding="utf-8").write(json.dumps({**rec,"env":a.env})+"\n")
            print({k:rec[k] for k in("answer","calls","in","out","seconds","trace")},flush=True)
    await asyncio.gather(*(one() for _ in range(a.runs))); sentry_sdk.flush(10)
asyncio.run(main())
