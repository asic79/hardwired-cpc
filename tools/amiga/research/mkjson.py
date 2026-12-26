import sys,json; sys.path.insert(0,"cache/ref"); import gm
json.dump(dict(shapes=[list(s) for s in gm.SH],spring=[[6,3]]+[list(p) for p in gm.PAR[1:]],faces=[[list(v),t,list(e)] for v,t,e in gm.F],edges=[list(e) for e in gm.EDGES]),open("data/glenz/glenz.json","w"))
