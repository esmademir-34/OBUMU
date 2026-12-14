import re,json,glob,collections
s=open('../neon/01_Neon_Menu_Aktarimi.sql',encoding='utf-8').read()
cat={}
for n,c in re.findall(r"^\s+\('((?:[^']|'')*)', '((?:[^']|'')*)'\),?$",s,re.M): cat[n.replace("''","'")]=c.replace("''","'")
names={int(i):n for i,n in re.findall(r"^\s+\((\d+), '([^']*)'\),?$",s,re.M)}
R=collections.defaultdict(list)
for rid,p in re.findall(r"^\s+\((\d+), '((?:[^']|'')*)', '",s,re.M):
    p=p.replace("''","'"); R[int(rid)].append((p,cat.get(p,'?')))
for f in glob.glob('menuler/r*.json'):
    j=json.load(open(f)); names[j['id']]=j['name']
    R[j['id']]=[(i[0],i[1]) for i in j['items']]
for rid in sorted(R):
    cc=collections.Counter(c for _,c in R[rid])
    print(f"## {rid} {names.get(rid)} ({len(R[rid])})")
    print("  ",dict(cc.most_common()))
    print("  ",", ".join(p for p,c in R[rid] if c not in('İçecek','Sıcak İçecek','Soğuk İçecek'))[:600])
