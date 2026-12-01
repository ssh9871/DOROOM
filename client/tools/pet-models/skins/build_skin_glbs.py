"""[DOROOM 저장소용] 스킨 작업자가 만든 원본 제작 코드. 경로만 저장소 구조에 맞춤 (기본 모델: ../generate.py, 원본 4종: public/assets/pet).
실제 스킨 빌드는 build_v2.py 를 실행한다. 이 파일은 도우미 함수(띠·리본·보석·강아지/고양이/판다/구미호 처리)를 제공한다.
Actual geometry/material skin authoring over the supplied DOROOM assets.
All coordinates use original metres, Y up, +Z forward. No image billboards.
"""
import sys, json, struct, math, io, copy, importlib.util, colorsys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'python_libs'))
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[2]   # client/
DEST=REPO/'public'/'assets'/'pet'/'skins'
DEST.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('petgen',ROOT.parent/'generate.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);g.OUT=DEST
TAU=math.tau
GOLD='DAB255'; IVORY='F1E8D6'; DARK='292630'
def rgb(h): return np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
def linear(c): return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def drop(p,*names): p.parts=[a for a in p.parts if not any(a['name'].startswith(n) for n in names)]
def recolor(p,mapping):
 for a in p.parts:a['color']=mapping.get(a['color'],a['color'])
def named(p,prefix,color):
 for a in p.parts:
  if a['name'].startswith(prefix):a['color']=color
def poly(p,name,points,color):
 # Solid thin planar decorative patch; double winding for robust exports.
 n=g.norm(g.cross(g.sub(points[1],points[0]),g.sub(points[2],points[0])))
 ids=[]
 for i in range(1,len(points)-1):ids.extend([0,i,i+1,i+1,i,0])
 p.mesh(name,(points,[n]*len(points),ids),color=color)
def ellipse(p,name,center,radii,color,r=.012,start=0,end=TAU,plane='xy',steps=40):
 pts=[]
 for t in np.linspace(start,end,steps):
  v=(radii[0]*math.cos(t),radii[1]*math.sin(t),0)
  if plane=='xz':v=(v[0],0,v[1])
  pts.append(tuple(center[i]+v[i] for i in range(3)))
 p.path(name,pts,[r]*steps,color)
def outline(w,d,y,r=.13,zcenter=0,steps=8):
 pts=[]
 for cx,cz,start in [(w/2-r,d/2-r,0),(-w/2+r,d/2-r,90),(-w/2+r,-d/2+r,180),(w/2-r,-d/2+r,270)]:
  for a in np.linspace(start,start+90,steps):
   # clockwise viewed from top, starts front-right.
   t=math.radians(a);pts.append((cx+r*math.cos(t),y,cz+r*math.sin(t)+zcenter))
 return pts
def band(p,name,y,height,color,w=1.145,d=.985,r=.10,zc=0):
 # A real rounded rectangular shell fitted to cube, never a camera-facing strip.
 lo=outline(w,d,y-height/2,r,zc);hi=outline(w,d,y+height/2,r,zc)
 verts=lo+hi;idx=[];N=len(lo)
 normals=[]
 for x,yy,z in verts:
  normals.append(g.norm((x/(w/2),0,(z-zc)/(d/2))))
 for i in range(N):j=(i+1)%N;idx.extend([i,j,j+N,i,j+N,i+N])
 p.mesh(name,g.orient(verts,normals,idx),color=color)
def ribbon(p,name,pts,width,color):
 # Convex cloth strap, thin rounded box along each path segment.
 for j,(a,b) in enumerate(zip(pts,pts[1:])):
  mid=tuple((a[k]+b[k])/2 for k in range(3));v=np.array(b)-a;L=np.linalg.norm(v)
  axis=np.cross([0,1,0],v);angle=math.acos(np.clip(v[1]/L,-1,1))
  p.box(f'{name}_{j}',mid,(width,float(L)+.012,.027),color,r=.012,rot=g.quat(axis,angle) if np.linalg.norm(axis)>.0001 else None)
def triangle_collar(p,y,z=.51,color=IVORY):
 for s in (-1,1):poly(p,'collar_'+str(s),[(0,y,z+.005),(s*.21,y+.01,z),(s*.115,y-.105,z+.022)],color)
def jewel(p,pos,color='B72E54',size=.055):
 x,y,z=pos;poly(p,'jewel_setting',[(x,y+size*1.5,z),(x+size,y,z),(x,y-size*1.5,z),(x-size,y,z)],GOLD)
 poly(p,'jewel',[(x,y+size*1.2,z+.006),(x+size*.72,y,z+.006),(x,y-size*1.2,z+.006),(x-size*.72,y,z+.006)],color)
def bell(p,pos,size=.075):
 x,y,z=pos;p.ell('bell',pos,(size,size,size),GOLD)
 ellipse(p,'bell_rim',(x,y,z),(size*.97,size*.97),GOLD,.008,plane='xz')
 p.path('bell_slot',[(x,y-size*.48,z+size*.88),(x,y-size*.88,z+size*.48)],[.008,.008],DARK)
 ellipse(p,'bell_hanger',(x,y+size*.95,z),(.025,.035),GOLD,.011)
def cone(p,name,y,radius,height,color,zc=0,seg=48):
 points=[(0,y+height,zc)]+[(radius*math.cos(TAU*i/seg),y,zc+radius*math.sin(TAU*i/seg)) for i in range(seg)]
 normals=[(0,1,0)]+[g.norm((math.cos(TAU*i/seg),radius/height,math.sin(TAU*i/seg))) for i in range(seg)]
 ind=[]
 for i in range(seg):ind.extend([0,1+i,1+(i+1)%seg])
 p.mesh(name,g.orient(points,normals,ind),color=color)
def safari(p,y=1.4,r=.67):
 p.ell('hat_brim',(0,y,0),(r,.045,r*.84),'E1C69C')
 p.ell('hat_dome',(0,y+.09,-.02),(.45,.21,.37),'E8D2B0')
 ellipse(p,'hat_band',(0,y+.08,-.02),(.45,.365),'8E6F52',.025,plane='xz')
def crown(p,y=1.43):
 band(p,'crown_band',y,.09,GOLD,w=.44,d=.37,r=.08)
 for x,hh in [(-.16,.17),(0,.24),(.16,.17)]:
  poly(p,'crown_point',[(x-.09,y+.015,.19),(x,y+hh,.19),(x+.09,y+.015,.19)],GOLD)
  p.ell('crown_bead',(x,y+hh,.19),(.023,.023,.023),GOLD)
 jewel(p,(0,y+.055,.198),'8D36A7',.035)
def snowflake(p,center):
 x,y,z=center
 for i in range(6):
  t=TAU*i/6;end=(x+.13*math.cos(t),y+.13*math.sin(t),z)
  p.path('snowflake',[(x,y,z),end],[.014,.014],'A9D5ED')
  for s in (-1,1):
   b=(x+.085*math.cos(t),y+.085*math.sin(t),z)
   c=(b[0]+.045*math.cos(t+s*.8),b[1]+.045*math.sin(t+s*.8),z)
   p.path('snowflake_branch',[b,c],[.01,.008],'A9D5ED')
 p.ell('snowflake_pearl',(x,y,z+.01),(.028,.028,.02),IVORY)
def gemcone(p,name,base,tip,radius,color):p.path(name,[base,tip],[radius,.002],color)
def fur_ruff(p,y=.43,w=1.17,d=1.02):
 band(p,'ermine_continuous_wrap',y,.12,IVORY,w+.015,d+.015,r=.14)
 for i,(x,yy,z) in enumerate(outline(w,d,y,.14,steps=4)):
  p.ell('ermine_fur',(x,yy,z),(.095,.07,.07),IVORY)
  if i%3==0:p.ell('ermine_spot',(x,yy,z+.064 if z>0 else z-.064),(.018,.03,.009),'322936')
def scarf(p,y=.52,color='C92D3B',w=1.16,d=1.0):
 band(p,'scarf_wrap',y,.10,color,w,d)
 z=d/2+.035;p.ell('scarf_front_knot',(0,y,z),(.065,.07,.045),color)
 for s in (-1,1):poly(p,'scarf_front_tail',[(s*.025,y-.035,z),(s*.13,y-.2,z+.02),(s*.025,y-.19,z+.035),(-s*.025,y-.07,z+.025)],color)
def eye_iris(p,color='80B8DF'):
 # Move existing pupil slightly forward to make room for an iris disk.
 for a in list(p.parts):
  if a['name'].startswith('pupil'):
   x,y,z=a['pos'];p.ell('iris',(x,y,z-.007),(.103,.125,.024),color)
   a['scale']=(.071,.091,.028);a['pos']=(x,y,z+.012)
   p.ell('eye_glint',(x-.02,y+.034,z+.04),(.017,.02,.009),'FFFFFF')

def change_generated():
 pets={p.id:p for p in g.pet_models()}
 p=pets['lion'];recolor(p,{'E3B13F':'F2EEE5','E8B13F':'F5F0E9','C85F35':'B9BECF','AE7148':'B9BECF','EAD0A6':'EDE2CF'});eye_iris(p,'CDA45E')
 p=pets['elephant'];recolor(p,{'B2ACD7':'94929C','A49BCB':'96909B'});
 p.box('saddlecloth',(0,1.394,-.19),(1.135,.026,.53),'A92740',.012)
 for s in (-1,1):
  p.box('saddle_side',(s*.571,1.25,-.19),(.025,.28,.53),'A92740',.012)
  p.box('saddle_gold_border',(s*.588,1.105,-.19),(.018,.025,.56),GOLD,.008)
  for z in (-.38,-.19,0):p.path('tassel',[(s*.59,1.09,z),(s*.59,1.015,z)],[.015,.025],GOLD)
  ellipse(p,'anklet',(s*.32,.17,.29),(.17,.18),GOLD,.025,plane='xz')
 poly(p,'forehead_cloth',[(-.15,1.31,.488),(.15,1.31,.488),(.12,1.12,.501),(0,1.06,.505),(-.12,1.12,.501)],'B52D43');jewel(p,(0,1.20,.517),'37B8BB',.04)
 p=pets['monkey'];recolor(p,{'C47648':'CE8A4C','DCB493':'F2CAAA','E4BC9C':'F0C7A5'});band(p,'gold_headband',1.23,.047,GOLD,1.15,1.0)
 for s in (-1,1):
  pts=[]
  for t in np.linspace(0,TAU*1.15,32):
   r=.075*(1-t/(TAU*1.4));pts.append((s*(.07+r*math.cos(t)),1.27+r*math.sin(t),.512))
  p.path('headband_spiral',pts,[.019]*len(pts),GOLD)
 scarf(p,.48)
 p=pets['crab'];recolor(p,{'E95A35':'D84636','D9452B':'BE302E'});band(p,'shirt',.415,.30,'79B7D4',1.15,.99);triangle_collar(p,.57);band(p,'black_belt',.39,.07,'24232A',1.17,1.01)
 # Correct centered front buckle, flush to +Z face, not screen-centered.
 ellipse(p,'buckle',(0,.39,.523),(.082,.055),GOLD,.018)
 p.path('buckle_prong',[(-.065,.39,.546),(.015,.39,.546)],[.008,.008],GOLD)
 p=pets['penguin'];recolor(p,{'49455F':'252A33','DBD7EB':'F3EEE2','EC9236':'EAA13C'})
 for s in (-1,1):p.ell('emperor_ear_patch',(s*.378,1.07,.49),(.085,.19,.023),'EFB239')
 p.box('gold_throat',(0,.79,.514),(.60,.12,.012),'F1D785',.05)
 p=pets['chick'];recolor(p,{'F8C232':'ED851E','EC8B31':'EBC354','ED8A2D':'F0D578'});drop(p,'crest')
 for j,(x,h,zz) in enumerate([(-.17,.32,.02),(0,.49,0),(.17,.34,-.015)]):
  p.path('flame_crest',[(x*.4,1.35,zz),(x,1.49,zz),(x+.05,1.38+h,zz-.02)],[.09,.11,.002],'F2CB35')
 for x in np.linspace(-.39,.39,7):p.path('yellow_ruff',[(float(x),.59,.495),(float(x)*1.1,.47-abs(float(x))*.07,.52)],[.065,.002],'F3C72B')
 p=pets['bee'];recolor(p,{'F9C532':'EDBB37','363044':'513047','DBD5F5':'DED1EE'});crown(p,1.43);fur_ruff(p,.40)
 ellipse(p,'necklace',(0,.42,.557),(.25,.065),GOLD,.012,start=math.pi,end=TAU);jewel(p,(0,.33,.585),'B62540',.043)
 p=pets['tiger'];recolor(p,{'E9A13B':'F4F1EA','F0CE9E':'E7BFC2','49424D':'34333D','F0E2CE':'F1ECE4','ECE2D5':'F4F0E8'});named(p,'nose','C7858D');eye_iris(p)
 p=pets['giraffe'];safari(p);p.box('satchel',(.63,.56,-.16),(.18,.30,.30),'8B8E63',.045);p.box('satchel_flap',(.735,.61,-.16),(.025,.17,.29),'95956C',.02)
 p.ell('satchel_clasp',(.756,.55,-.16),(.015,.028,.027),GOLD)
 ribbon(p,'crossbody_front',[(-.5,1.20,.51),(-.30,.99,.515),(.36,.40,.515),(.56,.43,.42)],.065,'8D6951')
 p.path('strap_side',[(.58,.43,.42),(.66,.57,-.16),(.58,.97,-.48)],[.035]*3,'8D6951')
 p=pets['parrot'];recolor(p,{'E45936':'286AC3','E9983C':'DBB63A','6A64D8':'2BACA0'});named(p,'wing','39A66B')
 p.ell('yellow_chest',(0,.53,.497),(.30,.13,.025),'E7C952')
 for x in (-.05,.05):p.path('forehead_feather',[(x,1.18,.49),(x+.04,1.31,.49)],[.035,.005],'9DCB48')
 p=pets['boar'];recolor(p,{'B86843':'B74332','C47A55':'DC6938','694735':'602B2D','94502F':'792729','EFE1BD':'EFD18B'});drop(p,'bristle_ridge')
 for z,h in [(.25,.24),(.02,.36),(-.21,.4),(-.39,.32)]:
  p.path('fire_bristle',[(0,1.33,z),(0,1.49,z-.03),(0,1.34+h,z-.13)],[.12,.10,.003],'E77D24')
 p=pets['pig'];recolor(p,{'D984B5':'E49DB2','E39AC3':'E99BAF'});
 # Olive head wrap, ears remain outside.
 p.box('head_wrap',(0,1.355,-.05),(1.08,.12,.88),'56603B',.055)
 p.ell('head_wrap_knot',(.55,1.34,-.33),(.08,.07,.08),'56603B')
 for s in (-1,1):p.ell('head_wrap_tail',(.60+s*.025,1.29,-.41-s*.06),(.05,.13,.035),'56603B',g.quat((0,0,1),s*.5))
 for s in (-1,1):
  p.box('sunglasses_rim',(s*.235,.95,.625),(.43,.28,.075),'22212A',.045)
  p.box('sunglasses_lens',(s*.235,.95,.667),(.36,.21,.015),'34333D',.03)
 p.box('glasses_bridge',(0,.97,.64),(.12,.04,.04),'22212A',.01)
 for s in (-1,1):p.path('glasses_temple',[(s*.44,.98,.62),(s*.575,.99,.3),(s*.57,.99,-.1)],[.025]*3,'22212A')
 band(p,'vest_wrap',.49,.37,'62653B',1.15,.99)
 # Exposed front center cutout is reconstructed as fitted pink panel.
 p.box('pink_open_front',(0,.49,.508),(.39,.39,.025),'E49DB2',.04)
 band(p,'waist_sash',.32,.055,'69503F',1.17,1.01)
 p=pets['cow'];drop(p,'spot','horn');recolor(p,{'E8E5F1':'7343A2','DCAABB':'392E46','E9B0BA':'AC79C0','D7A0AE':'A87EBA','8D5667':'59345F'})
 for s in (-1,1):p.path('sweeping_horn',[(s*.30,1.30,0),(s*.53,1.40,.02),(s*.75,1.53,.01),(s*.77,1.72,-.015)],[.12,.12,.07,.003],IVORY)
 for j,z in enumerate([.30,.12,-.06,-.24,-.40]):gemcone(p,'cyan_crystal',(0,1.32,z),(.025,1.68-j*.035,z-.06),.105,'3DC4E4' if j%2 else '369FD7')
 for s in (-1,1):
  bandpos=(s*.32,.15,.29);p.box('front_cuff',bandpos,(.32,.12,.35),'42414D',.03)
  for yy in (.09,.21):ellipse(p,'cuff_gold',(s*.32,yy,.29),(.18,.19),GOLD,.012,plane='xz')
  p.ell('rivet',(s*.32,.15,.48),(.025,.025,.012),GOLD)
 # Each ring tip lies exactly inside the original nostril aperture, at +/- .095, y .7.
 pts=[(.095*math.cos(t),.70+.10*math.sin(t),.611) for t in np.linspace(math.pi,TAU,36)]
 p.path('nostril_attached_gold_ring',pts,[.018]*len(pts),GOLD)
 for j,x in enumerate(np.linspace(-.21,.21,7)):
  p.path('chin_beard',[(float(x),.59,.52),(float(x)*.8,.43- .03*(1-abs(float(x))/.22),.54)],[.06,.003],'392C55')
 p=pets['rabbit'];recolor(p,{'C97A57':'F0F1F2','EFA27F':'EBC5CD','EDC9BB':'F5F1EB','F7E8DF':'F3F2EF'});eye_iris(p);snowflake(p,(.39,1.45,.14))
 p=pets['polarbear'];recolor(p,{'DCD5F3':'303039','C8BEEA':'71686B','EFEAFB':'B8A99D'})
 pts=[]
 for t in np.linspace(-1,1,40):pts.append((float(t)*.40,.37+.18*t*t,.492))
 p.path('ivory_crescent',pts,[.012+.045*(1-float(t)**2) for t in np.linspace(-1,1,40)],'F2EADB')
 p=pets['deer'];recolor(p,{'C38B66':'A76C47','81563C':'694735'});named(p,'nose','D62C32');band(p,'green_collar',.43,.075,'315949');bell(p,(0,.32,.55),.085)
 p=pets['koala'];recolor(p,{'8E88AA':'A6A2AB','BCB4D1':'E3DAD6','B9B1CF':'E7DBD3'})
 # True lids sit in front of eyes but above pupils; keep relaxed gaze.
 for s in (-1,1):p.ell('sleepy_eyelid',(s*.235,1.055,.565),(.17,.10,.07),'A6A2AB')
 p.path('nightcap',[(0,1.37,-.02),(0,1.62,-.02),(.24,1.68,-.05),(.49,1.52,-.05)],[.42,.31,.18,.025],'33415C')
 band(p,'hat_brim',1.40,.07,IVORY,1.0,.79,r=.2)
 p.ell('hat_pompom',(.49,1.50,-.05),(.09,.09,.09),IVORY)
 band(p,'pajamas',.40,.32,'33415C');triangle_collar(p,.56)
 for yy in (.46,.37):p.ell('pajama_button',(0,yy,.51),(.018,.018,.012),IVORY)
 for yy in (.25,.555):band(p,'pajama_piping',yy,.015,IVORY,1.155,.995)
 for x,y in [(-.16,1.56),(.07,1.59),(.2,1.64)]:poly(p,'hat_star',star_points(x,y,.30,.027,5),GOLD)
 p=pets['beaver'];recolor(p,{'B77550':'DF99B2','C59975':'F1C7D0','81543E':'B06C87'});named(p,'nose','65304E')
 p.ell('ivory_belly',(0,.42,.494),(.27,.15,.018),'F3E7DE')
 for x,hh in [(-.02,.18),(.04,.12)]:p.path('hair_wisp',[(x,1.35,0),(x+.035,1.35+hh,0),(x+.12,1.36+hh,0)],[.02,.015,.001],'AD5B4D')
 p=pets['fish'];drop(p,'white_band','black_band');recolor(p,{'F39534':'2767CB','3B3542':'262B40'});named(p,'side_fin','EFD039');named(p,'tail','EFD039')
 # Blue tang palette loop is a real surface patch on both flanks.
 for s in (-1,1):
  p.ell('tang_ink_patch',(s*.517,.82,-.09),(.014,.30,.24),'242C43')
  p.ell('tang_blue_window',(s*.535,.88,-.13),(.009,.15,.13),'2767CB')
 p.box('tang_dorsal_mark',(0,1.187,-.10),(.83,.015,.30),'242C43',.006)
 p=pets['caterpillar'];drop(p,'antenna');recolor(p,{'259E7B':'EEC62E','F6C941':'E8902B'})
 p.path('single_antenna',[(0,1.36,.2),(.015,1.63,.2),(.15,1.74,.18)],[.038,.024,.016],'EBC42C');p.ell('antenna_bead',(.15,1.74,.18),(.055,.055,.055),'DB8F2D')
 for s in (-1,1):p.ell('cheek_blush',(s*.38,.76,.488),(.055,.035,.012),'E3A13B')
 return pets

def star_points(x,y,z,r,n):
 return [(x+(r if i%2==0 else r*.45)*math.sin(math.pi*i/n),y+(r if i%2==0 else r*.45)*math.cos(math.pi*i/n),z) for i in range(n*2)]

# GLB editor preserves original animations and node hierarchy for four palette assets.
def read_glb(path):
 b=path.read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),bytearray(b[28+n:])
def save_glb(path,d,b):
 d['buffers']=[{'byteLength':len(b)}];raw=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode();raw+=b' '*((-len(raw))%4);b+=b'\0'*((-len(b))%4)
 path.write_bytes(struct.pack('<III',0x46546C67,2,28+len(raw)+len(b))+struct.pack('<II',len(raw),0x4E4F534A)+raw+struct.pack('<II',len(b),0x004E4942)+b)
def acc(d,b,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[a['componentType']]
 return np.ndarray((a['count'],k),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',np.dtype(dt).itemsize*k),np.dtype(dt).itemsize)).copy()
def put(d,b,array,typ='VEC3',target=34962):
 array=np.ascontiguousarray(array);b.extend(b'\0'*((-len(b))%4));off=len(b);b.extend(array.tobytes());d['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':array.nbytes,'target':target});component={'float32':5126,'uint32':5125}[str(array.dtype)]
 a={'bufferView':len(d['bufferViews'])-1,'componentType':component,'count':len(array),'type':typ}
 if typ=='VEC3':a.update(min=array.min(0).tolist(),max=array.max(0).tolist())
 d['accessors'].append(a);return len(d['accessors'])-1
def merge_accessories(d,b,p,body_idx=2):
 if not p.parts:return
 oldid=p.id;p.id='_accessory_temp';p.export();ad,ab=read_glb(DEST/'pet-_accessory_temp.glb');(DEST/'pet-_accessory_temp.glb').unlink();p.id=oldid
 offsets={k:len(d.setdefault(k,[])) for k in ['bufferViews','accessors','materials','meshes','nodes']}
 b.extend(b'\0'*((-len(b))%4));bin_offset=len(b);b.extend(ab)
 for v in ad['bufferViews']:v['byteOffset']=v.get('byteOffset',0)+bin_offset
 for a in ad['accessors']:a['bufferView']+=offsets['bufferViews']
 for mesh in ad['meshes']:
  for prim in mesh['primitives']:
   prim['indices']+=offsets['accessors'];prim['material']+=offsets['materials'];prim['attributes']={k:v+offsets['accessors'] for k,v in prim['attributes'].items()}
 for node in ad['nodes']:
  if 'mesh' in node:node['mesh']+=offsets['meshes']
  if 'children'in node:node['children']=[x+offsets['nodes'] for x in node['children']]
 # Accessory group is attached under animated body; cancel default local translation.
 ar=ad['nodes'][-1];ar['translation']=[-x for x in d['nodes'][body_idx].get('translation',[0,0,0])]
 for k in offsets:d[k].extend(ad[k])
 d['nodes'][body_idx].setdefault('children',[]).append(len(d['nodes'])-1)

def surface_color_box(p,name,center,size,color_fn,r=.07,steps=36):
 geo=g.boxmesh(size,r,steps)
 p.mesh(name,geo,center,color='FFFFFF')
 # Color is attached after merging through a side table keyed by mesh node name.
 p.parts[-1]['vertex_color_fn']=color_fn

def paint_appended(d,b,functions):
 for node in d['nodes']:
  if node.get('name') not in functions or 'mesh' not in node:continue
  for prim in d['meshes'][node['mesh']]['primitives']:
   pos=acc(d,b,prim['attributes']['POSITION']);world=pos+np.array(node.get('translation',[0,0,0]));cols=np.array([linear(rgb(v) if isinstance(v,str) else np.asarray(v)) for q in world for v in [functions[node['name']](q)]],dtype='f4');prim['attributes']['COLOR_0']=put(d,b,cols)

def palette_skin(species):
 d,b=read_glb(REPO/'public'/'assets'/'pet'/f'pet-{species}.glb');oldanim=copy.deepcopy(d.get('animations',[]))
 image=d['images'][0];v=d['bufferViews'][image['bufferView']];im=np.array(Image.open(io.BytesIO(b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB'))/255
 processed=set()
 for node in d['nodes'][:]:
  if 'mesh' not in node:continue
  mi=node['mesh']
  if mi in processed:continue
  processed.add(mi)
  for prim in d['meshes'][mi]['primitives']:
   attrs=prim['attributes'];pos=acc(d,b,attrs['POSITION']);uv=acc(d,b,attrs['TEXCOORD_0']);raw=im[np.clip((uv[:,1]*im.shape[0]).astype(int),0,im.shape[0]-1),np.clip((uv[:,0]*im.shape[1]).astype(int),0,im.shape[1]-1)]
   # Original palettes use continuous shaded columns. Classify actual sampled pigment.
   colors=[]
   for q,c in zip(pos,raw):
    x,y,z=q;h,s,val=colorsys.rgb_to_hsv(*c);name=node.get('name','');out=c
    if species=='dog':
     if s>.25 and h<.13:
      out=rgb('282932')
      if name.startswith('leg') and y<-.12:out=rgb('D5A569') if y>-.24 else rgb('EFE4CE')
      if name=='body' and z>.52 and y<.65:out=rgb('E7D9BF')
     elif s>.2 and .8<h:out=rgb('DE8BA7')
    elif species=='cat':
     if .48<h<.80 and .07<s<.22 and .42<val<.88:out=rgb('B5A69B') if (name=='tail' or y>.90 or (abs(x)>.32 and z>.40 and y>.50)) else rgb('ECE5D8')
     if s>.45 and .07<h<.20:out=rgb('83AFCE')
    elif species=='panda':
     if val>.7 and s<.25:out=rgb('F0E9DA')
     if .5<h<.75 and s>.3:out=rgb('E5D8BF')
    elif species=='gumiho':
     if name.startswith('tail'):
      t=np.clip((y-.28)/.70,0,1)*.70;out=rgb('302D3A')*(1-t)+rgb('87738E')*t
     elif val>.3 and s<.25:
      # Pale angular fox mask is on face; body and brow remain charcoal.
      out=rgb('C8C3CF') if name=='body' and z>.50 and .40<y<.81 else rgb('302D39')
     elif .03<h<.2 and s>.4:out=rgb('B5A0C4') if .64<y<.84 and z>.50 and val>.6 else rgb('6C6273')
     elif s>.25 and (h>.83 or h<.03):out=rgb('57415D')
     elif val<.3:out=rgb('211F29')
    colors.append(linear(np.clip(out,0,1)))
   attrs['COLOR_0']=put(d,b,np.array(colors,dtype=np.float32),'VEC3')
   # Remove pre-baked diadem/bands from geometry for panda, and dog floppy ears.
   idx=acc(d,b,prim['indices']).ravel().reshape(-1,3);cent=pos[idx].mean(1)
   keep=np.ones(len(idx),bool)
   if species=='panda' and node['name']=='body':
    # Original gray head circlet and blue belt are spatially isolated surfaces.
    samp=raw[idx].mean(1);hs=np.array([colorsys.rgb_to_hsv(*c) for c in samp]);keep &= ~((hs[:,0]>.5)&(hs[:,0]<.76)&(hs[:,1]>.3))
   if species=='dog' and node['name']=='body':
    samp=raw[idx].mean(1)
    keep &= ~((cent[:,1]>.9)&(np.abs(cent[:,0])>.15)&(cent[:,2]>.20))
    keep &= ~(cent[:,1]>1.25)
   if not keep.all():prim['indices']=put(d,b,idx[keep].ravel().astype(np.uint32),'SCALAR',34963)
 # Use vertex pigment and preserve UV/animation payloads (textures are no longer sampled).
 for mat in d['materials']:
  pbr=mat.setdefault('pbrMetallicRoughness',{});pbr.pop('baseColorTexture',None);pbr['baseColorFactor']=[1,1,1,1];pbr['roughnessFactor']=.82;pbr['metallicFactor']=0
 extra=g.Pet(species,'skin accessories','282932')
 if species=='dog':
  # Upright Shiba ears replace floppy ear triangles; tan brows, cheeks and cream bib.
  def shiba(q):
   x,y,z=q
   if z>.60 and y<.83:
    t=np.clip((y-(.62-abs(x)*.05))/.055+.5,0,1)
    return rgb('EEE3CF')*(1-t)+rgb('D5A569')*t
   return '282932'
  surface_color_box(extra,'shiba_fitted_coat',(0,.815,0),(1.265,1.265,1.265),shiba,r=.075)
  for s in (-1,1):
   poly(extra,'shiba_ear',[(s*.20,1.38,.06),(s*.51,1.38,.06),(s*.43,1.77,.06)],'282932')
   poly(extra,'shiba_inner',[(s*.28,1.42,.075),(s*.46,1.42,.075),(s*.41,1.65,.075)],'D6A166')
   extra.ell('tan_eyebrow',(s*.24,1.18,.640),(.07,.035,.015),'D6A166')
  extra.path('curled_shiba_tail',[(0,.63,-.57),(0,1.1,-.8),(.17,1.32,-.79),(.32,1.25,-.7),(.24,1.12,-.69)],[.065]*5,'282932')
 elif species=='cat':
  # Symmetric white blaze, laid over existing face plane without obscuring eyes.
  def ragdoll(q):
   x,y,z=q
   if z>.60:
    white_width=max(0,(1.30-y)*.72)
    t=np.clip((abs(x)-white_width)/.06+.5,0,1)*np.clip((y-.74)/.05+.5,0,1)
    return rgb('EFE8DD')*(1-t)+rgb('B5A69B')*t
   t=np.clip((y-1.20)/.08+.5,0,1)
   return rgb('EFE8DD')*(1-t)+rgb('B5A69B')*t
  surface_color_box(extra,'ragdoll_fitted_coat',(0,.815,0),(1.263,1.263,1.263),ragdoll,r=.065)
  for s in (-1,1):
   a=(s*.22,1.42,.17);bb=(s*.52,1.42,.17);c=(s*.42,1.77,.15)
   poly(extra,'ragdoll_ear_front',[a,bb,c],'B5A69B')
   poly(extra,'ragdoll_ear_back',[(a[0],a[1],a[2]-.1),(c[0],c[1],c[2]-.1),(bb[0],bb[1],bb[2]-.1)],'B5A69B')
   poly(extra,'ragdoll_ear_inner',[(s*.29,1.45,.185),(s*.46,1.45,.185),(s*.41,1.67,.17)],'DCAEB9')
 elif species=='panda':
  cone(extra,'woven_conical_hat',1.37,.94,.39,'D9BA80',zc=-.02)
  for t in np.linspace(0,TAU,13)[:-1]:extra.path('hat_rib',[(.02*math.cos(t),1.755,-.02+.02*math.sin(t)),(.94*math.cos(t),1.374,-.02+.94*math.sin(t))],[.009,.012],'B8945E')
  band(extra,'cream_tunic',.53,.56,'E6D8BB',1.37,1.24)
  ribbon(extra,'wrap_lapel',[(-.66,.80,.633),(.48,.37,.633)],.045,'BDA47C')
  band(extra,'red_sash',.41,.10,'BD3541',1.39,1.26)
  extra.ell('sash_knot',(-.39,.41,.652),(.06,.065,.045),'BD3541')
  for s in (-1,1):poly(extra,'sash_tail',[(-.39,.39,.66),(-.39+s*.1,.18,.66),(-.39+s*.02,.20,.68)],'BD3541')
 elif species=='gumiho':
  # Retain original actual nine-tail animation nodes; pale mask boosts original angular cheeks.
  # Use original cheek geometry rather than floating cheek plates.
  pass
 functions={a['name']:a['vertex_color_fn'] for a in extra.parts if 'vertex_color_fn' in a}
 merge_accessories(d,b,extra)
 paint_appended(d,b,functions)
 assert d.get('animations',[])==oldanim
 d.setdefault('extras',{}).update(skinApplied=True,skinSpecies=species,sourceAnimationsPreserved=True,skinBuild='DOROOM skin geometry v1')
 save_glb(DEST/f'pet-{species}.glb',d,b)

def metadata(path):
 d,b=read_glb(path)
 for m in d['materials']:
  if m.get('name')=='color_'+GOLD:m['pbrMetallicRoughness'].update(metallicFactor=.65,roughnessFactor=.32)
 d.setdefault('extras',{}).update(skinApplied=True,skinBuild='DOROOM skin geometry v1',units='metres',front='+Z',up='+Y')
 save_glb(path,d,b)

def penguin_alternate():
 p=next(p for p in g.pet_models() if p.id=='penguin');p.id='penguin-aviator-option2'
 recolor(p,{'49455F':'2D62B6','DBD7EB':'F0EEE6','EC9236':'E8A33C'})
 p.ell('yellow_flight_helmet',(0,1.385,-.04),(.59,.26,.51),'E7BE35')
 for s in (-1,1):
  p.box('helmet_earflap',(s*.565,1.20,.12),(.07,.32,.28),'E7BE35',.034)
  ellipse(p,'orange_goggle_rim',(s*.20,.96,.626),(.195,.207),'D9812E',.025)
  p.path('goggle_strap',[(s*.38,.98,.59),(s*.58,.98,.26),(s*.58,.98,-.26)],[.027]*3,'D9812E')
 p.box('goggle_bridge',(0,.98,.646),(.09,.035,.035),'D9812E',.01)
 p.export();path=DEST/f'pet-{p.id}.glb';metadata(path)
 alt=DEST/'alternative';alt.mkdir(exist_ok=True);path.replace(alt/path.name)

if __name__=='__main__':
 pets=change_generated()
 for p in pets.values():p.export();metadata(DEST/f'pet-{p.id}.glb');print(p.id,len(p.parts),'parts',flush=True)
 for s in ['dog','cat','panda','gumiho']:palette_skin(s);print(s,'palette + geometry; animations retained',flush=True)
 penguin_alternate()
 print('COMPLETE',len(list(DEST.glob('*.glb'))))
