# Maze Blitz 64 r9 — Lean Windowed Bidirectional Bitboard BFS
import os
TR=bytes.maketrans(b'#\n.SE',b'00111');TB=bytes.maketrans(b'#\n.SE',b'\x01\x01\x00\x00\x00')
def _tn(op,s,e,w):
 up=op>>w;dn=op<<w;lf=op<<1;rt=op>>1
 return ((op&(up|dn))&(op&(lf|rt))|(1<<s)|(1<<e)).bit_count()
def bib(op,s,e,w,ln,man):
 S=[]
 for p in (s,e):
  r=p//w;base=(r-16)*w if r>=16 else 0;top=ln-base
  if top>40*w:top=40*w
  af=(op>>base)&((1<<top)-1);f=1<<(p-base);af^=f
  lo=op&((1<<base)-1) if base else 0
  hi=op&~((1<<(base+top))-1) if base+top<ln else 0
  S.append([f,af,base,top,lo,hi,0,0])
 A,B=S;ca=1;cb=1;sw=0
 while True:
  if ca<=cb:st,ot=A,B
  else:st,ot=B,A
  f,af,base,top,lo,hi,d,fp1=st
  mn=(f&-f).bit_length()-1;mx=f.bit_length()-1
  if mn>32*w:
   sh=(mn//w-16)*w;m=(1<<sh)-1;lo|=(af&m)<<base;af>>=sh;f>>=sh;fp1>>=sh;base+=sh;top-=sh;mn-=sh;mx-=sh
  elif mn<16*w and base:
   sh=16*w
   if sh>base:sh=base
   af=((lo>>(base-sh))&((1<<sh)-1))|(af<<sh);lo&=(1<<(base-sh))-1;f<<=sh;fp1<<=sh;base-=sh;top+=sh;mn+=sh;mx+=sh
  if mx+17*w>=top and base+top<ln:
   g=ln-base-top
   if g>16*w:g=16*w
   af|=((hi>>(base+top))&((1<<g)-1))<<top;hi&=~(((1<<g)-1)<<(base+top));top+=g
  elif mx+25*w<top:
   nt=(mx//w+17)*w;hi|=(af>>nt)<<(base+nt);af&=(1<<nt)-1;top=nt
  od=ot[6];chk=man-od-2
  if d+14>=chk:
   sh=ot[2]-base
   if sh>=0:g0=ot[0]<<sh;g1=ot[7]<<sh
   else:g0=ot[0]>>-sh;g1=ot[7]>>-sh
  else:g0=g1=0
  for _ in range(8):
   a=(f<<1|f>>1|f<<w|f>>w)&af
   f2=(a<<1|a>>1|a<<w|a>>w)&af;af^=a|f2
   if d>=chk:
    if a&g0 or f2&g1:return d+od+1
    if f2&g0:return d+od+2
   fp1=a;f=f2;d+=2
   if not f:return -1
  st[0]=f;st[1]=af;st[2]=base;st[3]=top;st[4]=lo;st[5]=hi;st[6]=d;st[7]=fp1
  c=f.bit_count()
  if st is A:ca=c
  else:cb=c
  if not sw and A[6]+B[6]>=64:
   sw=1
   if ca<=12 and cb<=12:
    opc=op.bit_count()
    va=opc-A[1].bit_count()-A[4].bit_count()-A[5].bit_count()
    vb=opc-B[1].bit_count()-B[4].bit_count()-B[5].bit_count()
    tn=_tn(op,s,e,w)
    if (va+vb<=120 or (w>=90 and va+vb<=900)) and tn*3<opc:return -tn-2
_PS='''def portal(op,s,e,w,P):
 nb=(op.bit_length()+7)//8;pb=P.to_bytes(nb,'little');offs=[]
 for bi,bv in enumerate(pb):
  while bv:l=bv&-bv;bv^=l;offs.append(bi*8+l.bit_length()-1)
 n=len(offs);si=offs.index(s);ei=offs.index(e);adj=[[] for _ in range(n)]
 opb=op.to_bytes(nb,'little');hm={}
 for i in range(n-1):
  o1=offs[i];o2=offs[i+1]
  if o1//w==o2//w:
   dd=o2-o1;m=hm.get(dd)
   if m is None:m=(1<<(dd+1))-1;hm[dd]=m
   if int.from_bytes(opb[o1>>3:(o2>>3)+1],'little')>>(o1&7)&m==m:adj[i].append((i+1,dd));adj[i+1].append((i,dd))
 Rb=[];vm=op&(op>>w);Rb.append(vm.to_bytes(nb,'little'))
 for k in range(1,7):vm&=vm>>((1<<(k-1))*w);Rb.append(vm.to_bytes(nb,'little'))
 cols={}
 for i,o in enumerate(offs):cols.setdefault(o%w,[]).append(i)
 for ixs in cols.values():
  for a,b in zip(ixs,ixs[1:]):
   o1=offs[a];o2=offs[b];rows=(o2-o1)//w;cur=o1;k=0;ln2=rows;ok=True
   while ln2:
    if ln2&1:
     if not (Rb[k][cur>>3]>>(cur&7))&1:ok=False;break
     cur+=(1<<k)*w
    ln2>>=1;k+=1
   if ok:adj[a].append((b,rows));adj[b].append((a,rows))
 dist=[1<<30]*n;dist[si]=0;bk=[0]*128;bk[0]=1<<si;slots=1;d=0
 while slots:
  s0=d&127;m=slots>>s0
  d+=(m&-m).bit_length()-1 if m else 128-s0+(slots&-slots).bit_length()-1
  sl=d&127;slots^=1<<sl;b=bk[sl];bk[sl]=0
  while b:
   l=b&-b;b^=l;i=l.bit_length()-1
   if dist[i]!=d:continue
   if i==ei:return d
   for j,wg in adj[i]:
    nd=d+wg
    if nd<dist[j]:dist[j]=nd;bk[nd&127]|=1<<j;slots|=1<<(nd&127)
 return -1
'''
_P=None
def portal(op,s,e,w):
 global _P
 if _P is None:
  ns={};exec(_PS,ns);_P=ns['portal']
 up=op>>w;dn=op<<w;lf=op<<1;rt=op>>1
 return _P(op,s,e,w,(op&(up|dn))&(op&(lf|rt))|(1<<s)|(1<<e))
def listbfs(blk,s,e,w):
 vis=bytearray(b'\x01'*w+blk.translate(TB)+b'\x01'*w);s+=w;e+=w;vis[s]=1;fr=[s];nxt=[];d=0
 while fr:
  d+=1;ap=nxt.append
  for x in fr:
   y=x-1
   if not vis[y]:
    if y==e:return d
    vis[y]=1;ap(y)
   y=x+1
   if not vis[y]:
    if y==e:return d
    vis[y]=1;ap(y)
   y=x-w
   if not vis[y]:
    if y==e:return d
    vis[y]=1;ap(y)
   y=x+w
   if not vis[y]:
    if y==e:return d
    vis[y]=1;ap(y)
  fr,nxt=nxt,fr;nxt.clear()
 return -1
def solve(data):
 out=[];ap=out.append;find=data.find;nl=find(b'\n');t=int(data[:nl]);pos=nl+1
 for _ in range(t):
  sp=find(b' ',pos);nl=find(b'\n',sp);r=int(data[pos:sp]);c=int(data[sp+1:nl]);pos=nl+1
  w=c+1;ln=r*w;blk=data[pos:pos+ln];pos+=ln;s0=blk.find(b'S');e0=blk.find(b'E');dd=s0-e0
  if abs(dd)==1 or abs(dd)==w:ap('1');continue
  if ln<=600:ap(str(listbfs(blk,s0,e0,w)));continue
  op=int(blk.translate(TR),2);s=ln-1-s0;e=ln-1-e0
  rs,cs=divmod(s0,w);re,ce=divmod(e0,w);man=abs(rs-re)+abs(cs-ce)
  ans=bib(op,s,e,w,ln,man)
  if ans<=-2:
   tn=-ans-2
   if tn<=400 and tn*8<op.bit_count():ans=portal(op,s,e,w)
   else:ans=listbfs(blk,s0,e0,w)
  ap(str(ans))
 return ('\n'.join(out)+'\n').encode()
def run():
 idir=os.environ.get('MAKEFUN_INPUT_DIR','/input');odir=os.environ.get('MAKEFUN_OUTPUT_DIR','/output')
 try:names=os.listdir(idir)
 except OSError:names=[]
 if names:
  nm=names[0]
  with open(os.path.join(idir,nm),'rb') as fh:data=fh.read()
  res=solve(data);os.makedirs(odir,exist_ok=True)
  with open(os.path.join(odir,nm.rsplit('.',1)[0]+'.out'),'wb') as oh:oh.write(res)
 else:
  data=os.read(0,1<<21)
  if data:os.write(1,solve(data))
if __name__=='__main__':run();os._exit(0)
