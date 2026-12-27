"""Compare lib/gitlog.mjs with the real mcp-server-git, byte for byte."""
import asyncio,json,os,random,subprocess,sys
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
repo=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 60
random.seed(7)
def day(): return f"202{random.choice([4,5,6])}-{random.randint(1,12):02}-{random.randint(1,28):02}"
def stamp():
    d=day(); t=f"{random.randint(0,23):02}:{random.randint(0,59):02}:{random.randint(0,59):02}"
    return random.choice([d,d,f"{d}T{t}",f"{d}T{t}Z",f"{d}T{t}+05:30",f"{d} {t}",f"{d}T{t}-07:00","Jan 15 2025","3 days ago","2 weeks ago","yesterday"])
base=1798370000
cases=[{"max_count":10},{"max_count":5000,"start_timestamp":"2025-03-28","end_timestamp":"2025-03-28"},{"max_count":5000,"start_timestamp":"2025-03-28","end_timestamp":"2025-03-29"}]
while len(cases)<N:
    a={"max_count":random.choice([1,10,50,500])}
    if random.random()<.85:a["start_timestamp"]=stamp()
    if random.random()<.6:a["end_timestamp"]=stamp()
    cases.append(a)
async def real(now,cs):
    env={**os.environ,"GIT_TEST_DATE_NOW":str(now),"TZ":"Asia/Kolkata" if os.name!="nt" else os.environ.get("TZ","IST-5:30")}
    async with stdio_client(StdioServerParameters(command=sys.executable,args=["-m","mcp_server_git","--repository",repo],env=env)) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize(); out=[]
            for a in cs: out.append("\n".join(b.text for b in (await s.call_tool("git_log",{"repo_path":repo,**a})).content))
            return out
js="""import {readFileSync} from 'fs';import {select,format} from './lib/gitlog.mjs';
const {commits}=JSON.parse(readFileSync('data/commits.json','utf8'));const q=JSON.parse(readFileSync(0,'utf8'));
console.log(JSON.stringify(q.cs.map(a=>{const r=select(commits,a,q.now);return r&&format(r)})))"""
bad=n=0
for i,h in enumerate((1,9,17,23)):
    now=base-base%86400-19800+h*3600+1234; cs=cases[i::4]
    a=asyncio.run(real(now,cs)); b=json.loads(subprocess.run(["node","--input-type=module","-e",js],input=json.dumps({"now":now,"cs":cs}),capture_output=True,text=True,encoding="utf-8",check=True).stdout)
    for c,x,y in zip(cs,a,b):
        n+=1
        if x!=y:
            bad+=1
            if bad<6: print("DIFF",h,c,x.count("Commit: "),(y or "").count("Commit: "),ascii(x[:60]),ascii((y or "null")[:60]))
print(f"{n-bad}/{n} identical"); sys.exit(bool(bad))
