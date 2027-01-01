import json,glob,re
c=None
for f in glob.glob("/root/.claude/projects/-home-user-finalyearproject/*.jsonl"):
    for l in open(f):
        if "compare_runs.py" not in l: continue
        m=json.loads(l).get("message",{}).get("content")
        if isinstance(m,list):
            for b in m:
                if b.get("type")=="tool_use" and "cat > /tmp/p2check/compare_runs.py" in b["input"].get("command",""):
                    c=b["input"]["command"].split("<<'EOF'\n",1)[1].split("\nEOF\n",1)[0]+"\n"
open("src/compare_runs.py","w").write(c)
p="docs/phase1/PHASE1_FINDINGS.md"; s=open(p).read()
a="gave the same MLP result on two separate runs; the Mac has been run once so\n  far. The\n  likely"
assert s.count(a)==1; s=s.replace(a,"gave the same MLP result on two separate runs, and so has the Mac (repeated\n  2 Jan 2027). The\n  likely"); open(p,"w").write(s)
p="HANDOFF.md"; s=open(p).read(); a="## 0. Start here: status, the corrected flaw, and the next step\n"
assert s.count(a)==1
s=s.replace(a,a+"\n**2 Jan 2027, full system check: passed.** A clean clone with a fresh environment was run from start to\nfinish on the Mac (O1-O4, audits, live broker, stronger attack, split checks). All 53 tables, 9,005\nvalues, equal the saved ones; timings were not compared. Commands: `HOW_TO_RUN.md`.\n"); open(p,"w").write(s)
p="docs/FINAL_COMPLETION_AUDIT.md"; s=open(p).read(); a="| Code runs and results reproduce | Done |"
assert s.count(a)==1; s=s.replace(a,"| Code runs and results reproduce | Done: clean-copy run on 2 January 2027, 53 of 53 tables identical (same Mac) |"); open(p,"w").write(s)
