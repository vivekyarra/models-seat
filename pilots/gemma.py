import asyncio,json,sys,os,time,urllib.request
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
R=os.environ["TEMP"].replace("\\","/")+"/mcpservers"; P=os.path.abspath(".venv/Scripts/python.exe")
Q={"ist":"How many commits landed on March 28, 2025, India time (IST)?","since":"How many commits have landed since December 24, India time (IST)? Today is December 27, 2026."}
def chat(msgs,tools):
    b=json.dumps({"model":"google/gemma-4-e4b","messages":msgs,"tools":tools,"temperature":0.7,"max_tokens":1500}).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("http://localhost:1234/v1/chat/completions",b,{"Content-Type":"application/json"}),timeout=150))
async def main(k):
    async with stdio_client(StdioServerParameters(command=P,args=["-m","mcp_server_git","--repository",R])) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize()
            tools=[{"type":"function","function":{"name":t.name,"description":t.description,"parameters":t.input_schema if hasattr(t,"input_schema") else t.inputSchema}} for t in (await s.list_tools()).tools if t.name in("git_log","git_show")]
            m=[{"role":"system","content":"You are a release analyst. Answer questions about a git repository using the tools."},{"role":"user","content":f"{Q[k]} The repo is at {R}. End with a line 'ANSWER: <number>'."}]
            for turn in range(5):
                t0=time.time(); o=await asyncio.to_thread(chat,m,tools); c=o["choices"][0]["message"]; u=o["usage"]
                print(k,"chat",round(time.time()-t0,1),"s in",u["prompt_tokens"],"out",u["completion_tokens"],flush=True)
                m.append(c)
                if not c.get("tool_calls"): print("  FINAL",ascii((c.get("content") or "")[-200:])); return
                for tc in c["tool_calls"]:
                    a=json.loads(tc["function"]["arguments"]); res=await s.call_tool(tc["function"]["name"],a)
                    x="\n".join(getattr(b,"text","") for b in res.content); a.pop("repo_path",None)
                    print("  tool",tc["function"]["name"],a,"-> commits",x.count("Commit: "),"chars",len(x),flush=True)
                    m.append({"role":"tool","tool_call_id":tc["id"],"content":x})
for k in sys.argv[1:]: asyncio.run(main(k))
