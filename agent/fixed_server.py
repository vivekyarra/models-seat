"""mcp-server-git with a git_log that says what it did.

SEAT_FIX=notice  bare dates start at midnight, and a cut-off list says it was cut off
SEAT_FIX=full    also gives the total, the range it used, and the date it filtered on
"""
import os,re
from datetime import datetime
import mcp_server_git.server as srv
from mcp_server_git import main

FULL=os.environ.get("SEAT_FIX","full")=="full"
BARE=re.compile(r"^\d{4}-\d\d?-\d\d?$")

def git_log(repo,max_count=10,start_timestamp=None,end_timestamp=None):
    if max_count<1: raise ValueError(f"Invalid max_count: {max_count} - must be at least 1")
    kw={}
    for key,value,clock in(("since",start_timestamp,"00:00:00"),("until",end_timestamp,"23:59:59")):
        if not value: continue
        if value.startswith("-"): raise ValueError(f"Invalid timestamp: '{value}' - cannot start with '-'")
        # git would fill a missing time with the current time of day
        kw[key]=f"{value}T{clock}" if BARE.match(value) else value
    found=list(repo.iter_commits(**kw)); shown=found[:max_count]
    if not found: return []
    cut=len(shown)<len(found); head=[]
    if FULL:
        head.append(f"{len(found)} commits match. Showing "+(f"the newest {len(shown)}; raise max_count to see the rest." if cut else "all of them."))
        head+=[f"{k}: {v} (compared with the commit date)" for k,v in kw.items()]
    elif cut: head.append(f"Output cut off at max_count={max_count}. More commits match.")
    rows=[f"Commit: {c.hexsha}\nAuthor: {c.author}\n"+(f"Commit date: {c.committed_datetime}\nAuthor date: {c.authored_datetime}\n" if FULL else f"Date: {c.authored_datetime}\n")+f"Message: {c.message}\n" for c in shown]
    return (["\n".join(head)+"\n"] if head else [])+rows

srv.git_log=git_log
if __name__=="__main__": main()
