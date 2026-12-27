import re,sys
s=open("pilot.py").read()
s=re.sub(r"^Q=.*$",'Q={"ist":"How many commits landed on March 28, 2025, India time (IST)?","since":"How many commits have landed since December 24, India time (IST)? Today is December 27, 2026."}',s,flags=re.M)
s=re.sub(r"^jobs=.*$",'jobs=[("haiku",k,i) for k in Q for i in (11,12,13,14)]+[("sonnet",k,i) for k in Q for i in (11,12)]',s,flags=re.M).replace("ThreadPoolExecutor(8)","ThreadPoolExecutor(6)")
exec(compile(s,"p","exec"))
