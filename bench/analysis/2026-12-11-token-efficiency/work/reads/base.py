import sqlite3, sys, json, re, collections
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
PR={'opus':dict(o=20e-6,w=5e-6,r=0.2e-6,i=4e-6),'sonnet':dict(o=10e-6,w=2.5e-6,r=0.1e-6,i=2e-6)}
CPT=2.4  # chars per token in results (measured 2.3-2.8)
def db():
    c=sqlite3.connect(DB,uri=True); return c
try: sys.stdout.reconfigure(encoding='utf-8',errors='replace')
except Exception: pass
def runs(c,where="r.source!='automationbench' and r.exp not like '%direct'"):
    return c.execute(f"select id,model,arm,source,task,rep,status,cost,turns from runs r where {where}").fetchall()
def nturns(c):
    return dict(c.execute("select run,count(*) from turns group by run").fetchall())
def tokcost(model,chars,turn,N):
    """cost of chars of result produced at turn `turn` in run of N turns: written once, read N-turn-2 times"""
    p=PR[model]; t=chars/CPT
    later=max(N-turn-2,0)
    return t*p['w'], t*p['r']*later
