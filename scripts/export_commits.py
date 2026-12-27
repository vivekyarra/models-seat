"""Export the pinned repo's history, in the order the MCP server walks it."""
import git,json,sys
r=git.Repo(sys.argv[1])
out=[[c.hexsha,str(c.author),str(c.authored_datetime),c.committed_date,c.message] for c in r.iter_commits()]
json.dump({"head":r.head.commit.hexsha,"commits":out},open("data/commits.json","w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
print(len(out),r.head.commit.hexsha)
