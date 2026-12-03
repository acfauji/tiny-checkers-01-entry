# English draughts engine for make.fun tiny-checkers-01.
# Board: 32 dark squares as bits, a1 index 0, rank-major (4 squares a rank).
# Search: iterative-deepening alpha-beta over a fixed node budget, so every
# move is reproducible (no wall clock is ever read); TT, killers, history,
# PVS, late-move reductions and a forced-capture extension; a small exact
# endgame duel for king-and-men races. Eval: material, advance, centre,
# back row, bridge squares and tempo, phase-weighted king value and a
# cohesion/crowning-lane term, scaled as pieces come off.
from functools import cache
NAMES = {4*r+(r+1)//2+i:chr(97+2*i+(r&1))+str(r+1) for r in range(8) for i in range(4)}
BITS = [1<<i for i in NAMES]
ALL = sum(BITS)
CROWN = (15<<32,15)
DIR = (4,5,-4,-5)
Q = [{1<<(i+d):(1<<i,1<<(i+d),0,(i,i+d),36*i+i+d) for i in NAMES if i+d in NAMES} for d in DIR]
J = [tuple((1<<(i+d),1<<(i+2*d),i+2*d,d>0) for d in DIR if i+d in NAMES and i+2*d in NAMES) for i in range(36)]
F = [{1<<i:(1<<(i-2*d),1<<(i-d),(i-2*d,i)) for i in NAMES if i-d in NAMES and i-2*d in NAMES} for d in DIR]

def frompos(pos):
    text,s,q = pos.split()
    p=o=k=0
    for b,c in zip(BITS,text):
        if c.lower()==s:
            p |= b
        elif c!='.':
            o |= b
        if c.isupper():
            k |= b
    return p,o,k,int(s=='w'),int(q)

def tostr(m):
    return ''.join(NAMES[i] for i in m[3])

def jump_masks(u,d,o,e):
    return (u<<4&o)<<4&e, (u<<5&o)<<5&e, (d>>4&o)>>4&e, (d>>5&o)>>5&e

def extend(f,t,a,o,e,k,s,path,out):
    if not (not k and t&CROWN[s]):
        found=False
        for m,b,i,up in J[path[-1]]:
            if o&m and e&b and (k or up!=s):
                extend(f,b,a|m,o^m,e|m,k,s,path+(i,),out)
                found=True
        if found:
            return
    out.append((f,t,a,path,0))

def captures(j,o,e,k,s):
    out=[]
    for n,lookup in zip(j,F):
        while n:
            t=n&-n
            n^=t
            f,a,path=lookup[t]
            extend(f,t,a,o^a,e|f|a,k&f,s,path,out)
    return out

def quiet_masks(u,d,e):
    return u<<4&e,u<<5&e,d>>4&e,d>>5&e

Q0,Q1,Q2,Q3=Q

def steps(l,r,x,y):
    out=[]
    while l:
        b=l&-l
        l^=b
        out.append(Q0[b])
    while r:
        b=r&-r
        r^=b
        out.append(Q1[b])
    while x:
        b=x&-x
        x^=b
        out.append(Q2[b])
    while y:
        b=y&-y
        y^=b
        out.append(Q3[b])
    return out

def gen(p,o,k,s):
    u,d=(k&p,p) if s else (p,k&p)
    e=ALL^(p|o)
    j=jump_masks(u,d,o,e)
    return captures(j,o,e,k,s) if any(j) else steps(*quiet_masks(u,d,e))


def mask(fn):
    return sum(1<<i for i,n in NAMES.items() if fn(ord(n[0])-97,int(n[1])-1))

R1,R2,R4 = [mask(lambda x,y:y&b) for b in (1,2,4)]
MID = mask(lambda x,y:1<x<6 and 1<y<6)
EDGE = mask(lambda x,y:x in (0,7) or y in (0,7))
BRIDGE = (10,5<<32)

def evaluate(p,o,k,s,q,space):
    u,v=p&k,o&k
    m,n=p^u,o^v
    a,b=p.bit_count(),o.bit_count()
    c,d=u.bit_count(),v.bit_count()
    phase=24-a-b
    value=100*(a-b)+(58+phase)*(c-d)
    value+=value*phase//48
    value+=8*((m&MID).bit_count()-(n&MID).bit_count())
    value+=13*((u&MID).bit_count()-(v&MID).bit_count())-5*((u&EDGE).bit_count()-(v&EDGE).bit_count())
    z=m|n
    adv=(z&R1).bit_count()+2*(z&R2).bit_count()+4*(z&R4).bit_count()
    value+=(phase//4-1)*(7*(a-c)-adv if s else adv-7*(b-d))
    value+=(a+b)//2*((m&BRIDGE[s]).bit_count()*bool(n)-(n&BRIDGE[1-s]).bit_count()*bool(m))
    f,g=(o,p) if s else (p,o)
    f,g=f<<4|f<<5,g>>4|g>>5
    z,y=(n,m) if s else (m,n)
    links=(f&z).bit_count()-(g&y).bit_count()
    e=ALL^(p|o)
    z,y=CROWN[0]&e,CROWN[1]&e
    race=((z>>4|z>>5)&(n if s else m)).bit_count()-((y<<4|y<<5)&(m if s else n)).bit_count()
    value+=(5*links+16*race)*(1-2*s)
    value+=2*space-4
    if q>24:
        value=value*(41-q)//17
    return value


@cache
def duel(p,o,n):
    if not n:
        return 0
    e=ALL^(p|o)
    if any(jump_masks(p,p,o,e)):
        return n
    v=-n
    for b in quiet_masks(p,p,e):
        if b:
            v=max(v,-duel(o,b,n-1))
            if v>=max(0,n-2):
                break
    return v

class Exhausted(Exception):
    pass

def solve(p,o,k,s,q,ply,budget,tt=None):
    moves=gen(p,o,k,s)
    if q>=40 or ply>=400 and moves:
        return None,0,0,0
    if not moves:
        return None,ply-10000,0,0
    if k==p|o and k.bit_count()==2 and o:
        n=min(40-q,400-ply)
        v,_,m=max((n if m[2] else -duel(o,m[1],n-1),bool(m[1]&MID),m) for m in moves)
        return m,v+(9999-ply-n)*((v>0)-(v<0)),0,n
    if tt is None:
        tt={}
    elif len(tt)>130000:
        tt.clear()
    near=ply>=350
    hist=[0]*2592
    killers=[None]*64
    nodes=0

    def ab(p,o,k,s,q,d,a,b,t):
        nonlocal nodes
        if nodes==budget:
            raise Exhausted
        nodes+=1
        if q>=40:
            return 0
        if not p:
            return t-10000
        if s:
            u=p&k; v=p
        else:
            u=p; v=p&k
        e=ALL^(p|o)
        a1=u<<4; a2=u<<5; a3=v>>4; a4=v>>5
        j0=(a1&o)<<4&e
        j1=(a2&o)<<5&e
        j2=(a3&o)>>4&e
        j3=(a4&o)>>5&e
        if not (j0|j1|j2|j3):
            l=a1&e; r=a2&e; x=a3&e; y=a4&e
            mz=l|r|x|y
            if not mz:
                return t-10000
            if t>=400:
                return 0
            if not d:
                return evaluate(p,o,k,s,q,mz.bit_count())
            cap=0
        else:
            cap=1
            if t>=400:
                return 0
        key=(p,o,k,s,q,t) if near else (p,o,k,s,q,0)
        old=tt.get(key)
        if old and old[0]>=d:
            sd,v0,flag,_=old
            val=v0-t if v0>8000 else v0+t if v0<-8000 else v0
            if not flag or flag==1 and val>=b or flag==-1 and val<=a:
                return val
        mm=captures((j0,j1,j2,j3),o,e,k,s) if cap else steps(l,r,x,y)
        first=old[3] if old else None
        at=t-ply
        killer=killers[at]
        crown=CROWN[s]
        ih=1296*s
        if len(mm)>1:
            if cap:
                mm.sort(key=lambda m:500*(m==first)+16*m[2].bit_count()+4*(m[2]&k).bit_count()+6*(m[1]&crown and not m[0]&k),reverse=True)
            else:
                fh=first[4] if first else -1
                kh=killer[4] if killer else -1
                mm.sort(key=lambda m:20000 if m[4]==fh else 10000 if m[4]==kh else hist[ih+m[4]]+300*(m[1]&crown and not m[0]&k),reverse=True)
        aa=a
        best=-11000
        dd=max(0,d-1)
        for i,m in enumerate(mm):
            f,g,c,_,h=m
            kp=(k&~(f|c))|(g if f&k or g&crown else 0)
            pp=(p^f)|g
            oo=o^c
            qq=0 if c else q+1
            nxt=1-s
            if not i:
                score=-ab(oo,pp,kp,nxt,qq,dd,-b,-a,t+1)
            else:
                reduction=(1+(d>=7 and i>=6)) if d>=3 and i>=3 and not cap and m!=killer and not g&crown else 0
                score=-ab(oo,pp,kp,nxt,qq,dd-reduction,-a-1,-a,t+1)
                if reduction and score>a:
                    score=-ab(oo,pp,kp,nxt,qq,dd,-a-1,-a,t+1)
                if a<score<b and b>a+1:
                    score=-ab(oo,pp,kp,nxt,qq,dd,-b,-a,t+1)
            if score>best:
                best,bm=score,m
            if score>a:
                a=score
                if score>=b:
                    if not cap and d:
                        killers[at]=m
                        h+=ih
                        hist[h]=min(8000,hist[h]+d*d)
                    break
        flag=1 if best>=b else -1 if best<=aa else 0
        if not old or d>=old[0] or t==ply:
            tt[key]=d,best+t if best>8000 else best-t if best<-8000 else best,flag,bm
        return best

    best=moves[0]
    value=depth=0
    root=p,o,k,s,q,ply if near else 0
    try:
        for d in range(1,24):
            a,b=(value-21,value+21) if d>3 else (-11000,11000)
            v=ab(p,o,k,s,q,d,a,b,ply)
            if v<=a or v>=b:
                v=ab(p,o,k,s,q,d,-11000,11000,ply)
            value=v
            best=tt[root][3]
            depth=d
            if abs(value)>8000:
                break
    except Exhausted:
        pass
    return best,value,nodes,depth

def choose(position,ply=0,budget=29000):
    args=frompos(position)
    m=gen(*args[:4])
    if len(m)<2:
        return tostr(m[0]) if m else ''
    return tostr(solve(*args,ply,budget)[0])

def main():
    import json,os
    from http.client import HTTPConnection
    from urllib.parse import urlsplit

    url=urlsplit(os.environ['MAKEFUN_ENV_URL'])
    http=HTTPConnection(url.netloc,timeout=180)
    def post(path,body):
        http.request('POST',url.path.rstrip('/')+path,json.dumps(body),{'Content-Type':'application/json'})
        return json.loads(http.getresponse().read())

    bank=22000000
    while True:
        g=post('/game',{})
        if g['status']=='done':
            return
        tt={}
        credit=bank//(g['games']+1-g['game']) if 'games' in g else bank
        while g['status']=='your_move':
            legal=g['legal_moves']
            m=legal[0]
            if len(legal)>1 and bank:
                p,o,k,s,q=frompos(g['position'])
                count=(p|o).bit_count()
                budget=min(bank,45000 if 8<count<20 else 33500 if count>=20 else 13400,5000+max(0,credit)//22)
                best,_,n,_=solve(p,o,k,s,q,g['plies'],budget,tt)
                bank-=n
                credit-=n
                if best:
                    pick=tostr(best)
                    if pick in legal:
                        m=pick
            g=post('/move',{'game':g['game'],'move':m})

if __name__=='__main__':
    main()
