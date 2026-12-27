import json,re,collections,sys
sys.stdout.reconfigure(encoding="utf-8")
tag=sys.argv[1]; full=len(sys.argv)>2
R=[json.loads(l) for l in open(f'answers-{tag}.jsonl',encoding='utf-8')]
st=collections.defaultdict(lambda:[0,0]); L=0
for r in R:
    w=re.findall(r"[\w']+",r['a'].lower()); u=len(set(w))/max(1,len(w))
    r['loop']=u<0.35 or (r['finish']=='length' and u<0.5); L+=r['loop']
    st[r['cat']][0]+=1; st[r['cat']][1]+=r['loop']
print(tag,'loop:',L,'/150 | kirill:',sum(bool(re.search('[а-яА-Я]',r['a'])) for r in R),'| xitoy:',sum(bool(re.search('[\u4e00-\u9fff]',r['a'])) for r in R),'| uzildi:',sum(r['finish']=='length' for r in R), '| tok/s:', round(sum(r['tok'] for r in R)/sum(r['sec'] for r in R)))
print(' '.join(f"{k}:{v[1]}" for k,v in st.items()))
if full:
    for r in R:
        if not r['loop']: print(f"#{r['id']} {r['q'][:60]}\n -> {' '.join(r['a'].split())[:int(sys.argv[2])]}")
