"""Library 29 · Blender 5.3. Run blender -b --factory-startup -P studio/library.py"""
import bpy
from mathutils import Matrix, Vector
from math import sin, cos, pi, radians, sqrt
from pathlib import Path
import os, random

D=Path(__file__).resolve().parent
draft=bool(os.getenv("DRAFT"))
random.seed(29)
pick=random.choice
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.name="29  ·  Café à janela"
s.render.engine="CYCLES"
s.cycles.samples=5 if draft else 48
s.cycles.use_denoising=True
s.cycles.max_bounces=5
s.cycles.sample_clamp_indirect=6
s.render.resolution_x=s.render.resolution_y=880 if draft else 1800
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-.21
s.render.film_transparent=False
s.unit_settings.system='METRIC'

def rgb(c):
    return tuple((v/255)**2.2 for v in bytes.fromhex(c))
def material(c):
    if isinstance(c,tuple):
        c,power=c
    else:power=0
    name=('Luz ' if power else '')+c+(' '+str(power) if power else '')
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*rgb(c),1)
    n=m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value=m.diffuse_color
    if power and (power>=1 or power==.85):
        n.inputs['Base Color'].default_value=(*[v*.08 for v in rgb(c)],1)
        n.inputs['Specular IOR Level'].default_value=0
    n.inputs['Roughness'].default_value=.65
    n.inputs['Specular IOR Level'].default_value=.02 if power else .27
    n.inputs['Emission Color'].default_value=m.diffuse_color
    n.inputs['Emission Strength'].default_value=power
    return m

# Layout coordinates in decimetres. Local +Y points out of a shelf.
U=.1
basis=Matrix.Diagonal((U,-U,U,1))
T=Matrix.Identity(4)
def place(x=0,y=0,z=0,angle=0):
    global T
    T=Matrix.Translation((x,y,z))@Matrix.Rotation(-radians(angle),4,'Z')
def point(x,y,z):return basis@T@Vector((x,y,z))
def group(label):
    global coll
    coll=bpy.data.collections.get(label)
    if not coll:
        coll=bpy.data.collections.new(label)
        s.collection.children.link(coll)
chunks={}
def part(name):
    global batch
    key=(coll.name,name)
    if key not in chunks:chunks[key]=([],[],[],{},point(0,0,0))
    batch=chunks[key]
def box(x,y,z,w,d,h,col,rot=None):
    verts,faces,colors,slots,origin=batch
    r=Matrix.Identity(3) if rot is None else Matrix.Rotation(radians(rot[1]),3,rot[0])
    center=Vector((x,y,z))
    base=len(verts)
    for k in (-1,1):
        for i,j in ((-1,-1),(1,-1),(1,1),(-1,1)):
            verts.append(basis@T@(center+r@Vector((i*w/2,j*d/2,k*h/2)))-origin)
    idx=slots.setdefault(col,len(slots))
    for f in ((0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)):
        faces.append(tuple(base+i for i in f))
        colors.append(idx)
def block(x,y,z,w,d,h,col):
    box(x+w/2,y+d/2,z+h/2,w,d,h,col)
def cube(x,y,z,size,col):box(x,y,z,size,size,size,col)
def beam(x1,z1,x2,z2,y,d,w,col):
    from math import atan2,degrees,hypot
    box((x1+x2)/2,y,(z1+z2)/2,hypot(x2-x1,z2-z1),d,w,col,('Y',-degrees(atan2(z2-z1,x2-x1))))
def lamp(name,xyz,watts,c,size,target=None):
    l=bpy.data.lights.new(name,'AREA' if target else 'POINT')
    l.energy=watts*(.18 if watts>300 else .26);l.color=rgb(c)
    ob=bpy.data.objects.new(name,l)
    lighting.objects.link(ob)
    ob.location=point(*xyz)
    if target:
        ob.rotation_euler=(point(*target)-ob.location).to_track_quat('-Z','Y').to_euler()
        l.shape='DISK';l.size=size*U
    else:l.shadow_soft_size=size*U
    return ob
group('08   Luz e câmera')
lighting=coll
dark='45202a';bark='643023';wood='8f4227';oak='b6592f';edge='cf733a';gilt='f6ae32';brass='bf681b'
linen='ffe3ab';plaster='eab574';iron='302131';coal='231726';red='9d1c32';wine='5d1129'
honey=('ff9c1b',5);sun=('ffe479',8)
moss=['71872c','86a32b','485b21','627320','92a933']
autumn=['eb4b15','bc2017','ff8319','c12718','f15a15']
stones=['94706a','a07c72','b28c7b','956c60','b08774','bb927e']
group('01   Estrutura')
part('Piso • borda')
block(.03,.03,-1.53,39.94,39.94,.94,bark)
for i in range(40):
    for j in range(40):
        if i==39 or j==39:
            box(i+.5,j+.5,-.86,.997,.997,1.38,pick([wood,oak,'984823']))
part('Piso • tábuas')
for j in range(40):
    x=0
    while x<40:
        w=min(40-x,random.randint(3,8) if x==0 else random.randint(6,11))
        block(x+.005,j+.005,-.6,w-.01,.99,.6,pick(['ab5632','b96237','bb6136','a8512a','b45a31']))
        x+=w
place()
part('Parede • janela')
block(0,0,0,40,1,8,plaster)
block(0,0,8,6,1,19,plaster)
block(22,0,8,18,1,19,plaster)
block(6,0,25,16,1,2,plaster)
part('Parede • lareira')
block(0,1,0,1,39,27,plaster)
for a in (0,90):
    place(0,0,0,a)
    # For the left wall local X runs toward the back corner.
    if a:place(0,40,0,90)
    part('Trave • '+str(a))
    for i in range(20):
        box(1+i*2,.85,27+(.02 if a else 0),1.998,1.7,1.8,pick([wood,'a14923','934021','9e4322']))
    for k in ([.8,6,22.3,39.1] if not a else [.9,20.8,38.8]):
        box(k,.99,13.08,1.42,1.65,26.10,bark)
        box(k,1.04,25.5,1.75,1.79,1.08,wood)
    box(20,1.43,1,40,.8,2,wood)
    beam(1,20,7,26,1.22,1.15,1.2,bark)
    beam(39,20,33,26,1.22,1.15,1.2,bark)
place()
part('Vitral • luz de outono')
# A recessed autumn mosaic, individual glass panes and a raised wooden lattice.
for i in range(32):
    for j in range(35):
        dist=j+.3*i+random.uniform(-4,4)
        c=pick(['ff7801','ffbc01','ff9201','ffb605'] if dist<26 else ['ff8c01','ff9a01','ffd43e'])
        box(6.25+i*.5,.05,8.25+j*.5,.503,.32,.502,(c,1.96))
part('Vitral • bordo')
for x,z,r in [(7,17,3),(10,16,2),(10,19,2),(13,15,3),(17,13,3),(20,16,2),(19,19,2),(21,10,3),(7,11,3),(11,10,2)]:
    for i in range(36):
        u=x+pick(range(-r*2,r*2+1))*.5
        v=z+pick(range(-r*2,r*2+1))*.5
        if 6.2<u<21.8 and (u-x)**2+(v-z)**2<=r*r:
            box(u,.34+random.random()*.17,v,.61,.21,.61,(pick(autumn),.85))
for x,z,u,v in [(21,8,18,16),(18,16,20,19),(18,15,13,16),(7,18,13,15),(8,9,10,13)]:
    beam(x,z,u,v,.58,.2,.25,wood)
part('Vitral • treliça')
for sign in [-1,1]:
    for k in range(-6,7):
        pts=[(i,sign*i+k*4) for i in range(17) if 0<=sign*i+k*4<=16]
        if len(pts)>1:
            (a,b),(c,d)=pts[0],pts[-1]
            beam(a+6,b+8.5,c+6,d+8.5,1.03,.17,.13,bark)
for x in [6,10,14,18,22]:
    box(x,1.43,16.5,.4 if x!=14 else .65,.5,17.5,bark)
for z in [8.3,16.5,24.9]:
    box(14,1.45,z,16.8,.62,.53,bark)
box(14,1.6,8.05,17.4,2,.7,wood)
for x,u in [(6,11),(22,17)]:
    beam(x,21,u,25.1,1.8,.7,.89,bark)
lamp('Luz do vitral',(14,2.35,15.8),15,'ffab42',10,(17,18,8))

# Bookcases have individually editable spines, bands and page blocks.
books=['9c2434','b43932','922435','632040','263862','304663','275148','45582c','b47423','ac4c1d','683858','35404c']
def shelf(label,w,rows):
    h=rows[-1]+.5
    part(label+' • marcenaria')
    if label=='Leste':
        box(w/2,1.68,(h+15.42)/2,w,.45,h-15.42,dark)
        box(w/2,1.13,7.65,w,.24,15.3,wood)
    else:box(w/2,1.68,h/2,w,.45,h,dark)
    for x in [.48,w-.48]:
        if label=='Leste':
            box(x,2.96,(h+15.42)/2,.94,3.18,h+.2-15.42,bark)
            continue
        box(x,2.96,h/2,.94,3.18,h+.2,bark)
        box(x,4.52,h/2,.71,.29,h,wood)
    for z in rows:
        box(w/2,3.04,z,w,3.36,.64,wood)
        box(w/2,4.73,z,w+.12,.23,.56,oak)
    for idx,z in enumerate(rows[:-1]):
        part(label+' • livros '+str(idx+1))
        x=1.09
        while x<w-1.5:
            if label=='Norte' and idx==2 and x>w-6:break
            size=min(pick([.73,.91,1.03,1.17,1.26]),w-1-x)
            ht=random.uniform(.67,.94)*(rows[idx+1]-z-.68)
            y=random.uniform(4.16,4.51);base=z+.35
            color=pick(books)
            box(x+size/2,y-1.05,base+ht/2,size-.028,2.1,ht,color)
            box(x+size/2,y-1.07,base+ht+.01,size*.74,1.8,.04,'d4ad76')
            for f in pick([(.12,.78),(.10,.25,.68),(.2,.85),(.16,.45,.84)]):
                box(x+size/2,y+.018,base+ht*f,size*.91,.056,.123,pick(['c68c42',brass,'ffcd69']))
            x+=size
place(0,18.7,0,90)
shelf('Norte',16.9,[.7,5.65,10.6,15.55,20.5])
part('Ametista')
for x,h in [(12.1,1.05),(12.8,1.86),(13.6,2.58),(14.32,1.47),(14.9,1.92)]:
    box(x,3.77,11+h/2,.73,.95,h,('8c2dfc',.23))
    box(x,3.82,11.2+h,.48,.65,.45,('cb55ff',.51))
place(22,0,0)
shelf('Leste',17.6,[15.55,20.5])
def ivy(label,x,y,z,palette,n):
    part(label)
    for i in range(n):
        k=x+random.uniform(-1.25,1.25)
        h=z-random.uniform(-.4,1.5)
        cube(k,y+random.uniform(-.7,.7),h,.9,pick(palette))
    for i in range(7):
        cube(x+.52*sin(i*1.6),y+.88,z-i*.7,.87,pick(palette))
ivy('Hera da estante',13.5,4.46,21.4,moss,15)
place(0,18.7,0,90)
ivy('Hera norte',9.9,4.43,21.4,moss,18)
group('02   Lareira')
place(0,29.15,0,90)
part('Chaminé')
for j in range(11):
    for i in range(3):
        box((i-1)*2.42,3.77,14.4+j*1.51,2.41,4.71,1.477,pick(stones))
for i in range(4):
    for j in range(3):
        if i in (0,3) or j!=1:
            box(-3+i*2,1.7+j*2,30.53,1.985,1.98,1.4,pick(stones))
box(0,3.7,29.94,4,2,.14,coal)
part('Cantaria')
box(0,2,6,16,1,12,'421e20')
for i in range(8):
    for j in range(3):
        box(i*2.3-8.05,j*2.4+2.75,.65,2.285,2.39,1.3,pick(stones))
for sign in [-1,1]:
    for j in range(6):
        for k in range(2):
            box(sign*6.94,3.26+k*2.98,2.18+1.75*j,3.92,2.91,1.696,pick(stones))
    for i in range(3):
        box(sign*(4.61-i*.74),4.72,8.52+i*.78,1.48,5.89,1.7,pick(stones))
for i in range(5):
    box((i-2)*2,4.69,11.14,1.985,5.99,2.23,pick(stones))
for k in range(11):
    a=pi*(k+.5)/11
    box(5.65*cos(a),7.84+.014*k,6.49+4.16*sin(a),1.74,.64,1.66,pick(stones),('Y',90-180*a/pi))
box(0,5,12.7,18.55,7.45,1.06,wood)
box(0,5.1,13.26,18.95,7.66,.43,oak)
part('Grelha e lenha')
for i in range(5):
    box(-3+i*1.57,5.82,1.78,1.28,3.52,.99,'522320')
box(0,7.66,2.84,10.3,.46,.47,iron)
for i in range(7):
    box(-4.52+i*1.5,7.66,2.51,.34,.39,2.42,iron)
    cube(-4.52+i*1.5,7.66,3.78,.47,'623123')
part('Fogo')
for j,h in enumerate([2,4,3,5,7,4,3,4,2]):
    for k in range(h):
        t=(k+.5)/h
        col=('ff5900',1.55) if t>.73 else ('ff9700',4.25) if t>.4 else ('ffec11',8)
        box((j-4)*.97,5.5+.14*sin(j)+.06*cos(k*2),2.61+k*.86,.968,1.57,.855,col)
for i in range(9):
    cube(random.uniform(-4,4),5.2,random.uniform(6,9.4),.24,honey)
lamp('Brasas',(0,6.69,4.51),28,'ff5201',1.8)
lamp('Reflexo do fogo',(0,9.4,4.4),37,'ff8700',2.1)
part('Estandarte • carvalho')
box(0,6.55,23.53,7.9,.43,.43,brass)
for x in [-3.92,3.92]:cube(x,6.56,23.53,.69,gilt)
for i in range(19):
    x=(i-9)*.345
    bot=14.99+abs(x)*.54
    box(x,6.54,(23.52+bot)/2,.346,.27,23.52-bot,red)
    box(x,6.72,bot+.18,.346,.09,.28,gilt)
for x in [-3.05,3.05]:box(x,6.72,20.03,.19,.08,6.94,gilt)
tree=['.......#.......','....#..#..#....','..#..#.#.#..#..','...#..###..#...','.####..#..####.','....#..#..#....','#....#.#.#....#','.###..###..###.','....#..#..#....','.....#####.....','.......#.......','.......#.......','......###......','....##.#.##....']
for j,row in enumerate(tree):
    for i,v in enumerate(row):
        if v=='#':box((i-7)*.291,6.77,22.16-j*.31,.304,.1,.32,'ffca58')
part('Velas')
for x,h in [(-6.79,1.72),(-5.51,2.65)]:
    box(x,7.43,13.5+h*.5,1.15,1.13,h,linen)
    box(x,7.43,13.87+h,.37,.37,.72,sun)
    lamp('Vela',(x,7.1,14+h),2.2,'ffb52e',.49)
box(5.92,5,14.94,2.31,.64,2.99,brass)
box(5.92,5.35,14.94,1.81,.13,2.51,'f29425')
part('Folhas • outono')
def leaf(x,y,z,r,color,axis='Z'):
    for i,j in [(0,0),(0,1),(1,0),(-1,0),(0,-1)]:
        p={'Z':(x+i*r,y+j*r,z),'X':(x,y+i*r,z+j*r),'Y':(x+i*r,y,z+j*r)}[axis]
        box(*p,r if axis!='X' else .26,r if axis!='Y' else .26,r if axis!='Z' else .19,color)
for i in range(17):
    z=13.85-i*.7
    cube(-8.66+sin(i*.8)*.29,7.75,z,.74,bark)
    if i%2==0: leaf(-8.66+.41*sin(i),8.27+i*.009,z,.78,pick(autumn),'Y')
for i in range(8):
    cube(-8.93,8.14-.71*i,13.80,.69,'973a17')
    if i%2==0:leaf(-9.52+i*.036,8.2-.71*i,14.25,.61,pick(autumn),'X')
place()
for i in range(17):
    leaf(1.81+i*.028,25.1-i*1.37,24.2+i*.26+sin(i*1.6)*.56,.79,pick(autumn),'X')
for x in [3,6,19,28]:leaf(x,1.32,28.01,.71,pick(autumn))
for i in range(15):
    cube(2.4,33.1,25.92-i*.81,.87,bark)
    leaf(2.6+sin(i*1.7)*.74,33.55+i*.027,25.7-i*.85,.68,pick(autumn),'Y')
for i in range(7):
    cube(2.64,33.4+i*.73,14.09,.78,bark)
    leaf(2.97+i*.08,33.4+i*.73,14.17,.56,pick(autumn),'X')
place()
part('Lanterna')
box(5.12,7.2,25.31,.31,.31,1.91,iron)
box(5.12,4.13,26.1,.45,6.84,.45,bark)
box(5.12,7.2,22.7,1.87,1.87,2.58,('ffb411',5.8))
for k in [-1,1]:
    box(5.12,7.2,22.7+k*1.49,2.66,2.66,.41,bark)
    box(5.12,7.2,22.7+k*1.83,1.86,1.86,.29,brass)
    for j in [-1,1]:
        box(5.12+k,7.2+j,22.7,.27,.27,2.74,bark)
lamp('Lanterna',(6.27,8.45,22.7),17,'ffae35',1.4)
lamp('Lanterna • parede',(3,4.32,22.7),22,'ffb742',1.2)
group('03   Tapete e abóboras')
part('Tapete • bordado')
box(26.7,26.7,.095,23.8,23.8,.18,wine)
for i in range(68):
    for j in range(68):
        k=min(i,j,67-i,67-j)
        if k==2 or k==6 or (k in [4,5] and (i+j)%4==0):c='ed8b36'
        elif k in (0,3,7):c='751531'
        else:c=pick(['90192c','931a2c','99192f','9c1c2e'])
        box(14.975+i*.35,14.975+j*.35,.2,.349,.349,.065,c)
part('Folhas no piso')
for x,y in [(21,17),(25,34),(28,34),(35,30),(32,37),(35,23),(15,24),(14,34),(37,12),(32,14),(26,20),(27,22),(23,28),(19,27)]:
    leaf(x,y,.33 if min(x,y)>=15 else .1,.66,pick(autumn))
def pumpkin(x,y,r,light=False):
    place(x,y,0)
    part('Abóbora '+str(x))
    c='ffb825' if light else 'f86a0c'
    box(0,0,.94*r,1.63*r,1.63*r,1.61*r,c)
    box(0,0,1.76*r,1.24*r,1.24*r,.34*r,c)
    for k in [-1,1]:
        for j in [-1,0,1]:
            a=.88 if j==0 else .75
            box(k*r*a,j*.54*r,r,.49*r,.51*r,(1.63-.2*abs(j))*r,c)
            box(j*.54*r,k*r*a,r,.51*r,.49*r,(1.65-.21*abs(j))*r,c)
    box(0,0,2.02*r,.38*r,.38*r,.67*r,'576021')
for vals in [(8.7,37.4,2.08),(11.8,36.9,1.28,True),(38.62,9.68,1.15),(38.12,12.7,1.57)]:pumpkin(*vals)
group('04   Café • Uses')
place(16.68,5.1,0)
part('Bancada')
box(0,0,3.87,14.1,6.4,7.46,wood)
box(0,0,.41,14.45,6.55,.82,bark)
for i in range(5):box(0,(i-2)*1.469,7.84,15,1.45,.85,pick([oak,'af5227','ae502a']))
for i in range(10):
    box((i-4.5)*1.32,3.34,3.91,1.29,.33,6.25,pick([wood,'98421e','994721']))
for k in [-1,1]:
    box(k*3.29,3.58,6.91,6.53,.21,.47,bark)
    box(k*3.29,3.58,1.01,6.53,.21,.49,bark)
    cube(k*.63,3.98,4.12,.69,brass)
part('Pano')
box(4.2,3.79,5.89,2.05,.23,4.79,linen)
box(4.2,2.45,8.304,2.05,2.91,.097,linen)
for z in [3.97,4.73]:box(4.2,3.92,z,2.06,.09,.31,red)
part('Cafeteira')
box(1.1,.02,8.61,6.05,4.39,.63,brass)
box(1.1,0,8.98,6.11,4.53,.35,gilt)
box(1.1,.96,9.22,4.94,2.02,.18,iron)
for i in range(6): box(i*.79-.89,1,9.32,.23,1.48,.09,brass)
box(1.1,-1.12,11.15,5.66,2.06,4.35,'db8211')
box(1.1,-.01,13.01,6.33,4.67,2.28,'ed9109')
box(1.1,0,14.48,5.37,3.61,.7,'ffbf29')
box(1.1,0,15.04,3.51,2.43,.49,gilt)
cube(1.1,0,15.59,.83,brass)
for i in [-.23,2.44]:
    box(i,2.47,13.07,1.55,.47,1.53,bark)
    box(i,2.82,13.07,.82,.28,.81,('ffed38',3.6))
    box(i,.98,11.54,1.18,1.06,.73,iron)
    box(i,.98,10.93,.52,.59,.6,'a47855')
box(-.23,2.29,11.54,.58,2.81,.57,iron)
box(4.68,0,11.67,.4,.48,2.82,brass)
box(4.26,0,12.97,1.09,.51,.43,brass)
part('Vapor')
for i,(x,w) in enumerate([(0,.57),(-.5,.69),(-1.1,.78),(-.86,.88),(-.14,.85),(.27,.59)]):
    cube(x+.46,1.01,15.99+i*.85,w*1.08,('fff1ca',1.65))
part('Xícara')
box(-4.33,1.34,8.41,2.62,2.43,.22,linen)
box(-4.33,1.34,9.19,1.55,1.49,1.41,linen)
box(-4.33,1.34,9.91,1.22,1.18,.04,'50221b')
for z in [8.95,9.62]:box(-3.33,1.34,z,.69,.22,.2,linen)
box(-3.02,1.34,9.3,.21,.22,.83,linen)
group('05   Poltrona')
place(33.05,7.37,.02,14)
olive='6b7828';sage='889337';shade='465127'
part('Poltrona • base')
for i in [-1,1]:
    for j in [-1,1]:
        box(i*3.91,j*3.37,.72,1.06,1.11,1.41,bark)
box(0,0,2.32,9.59,8.76,2.37,shade)
box(0,-3.35,8.81,9.5,2.66,12.11,olive)
box(0,-3.36,15.19,8.03,2.64,.8,olive)
box(0,-2.5,9.49,7.52,1.93,9.68,'768433')
part('Poltrona • almofadas')
for j in range(3):
    box((j-1)*2.31,.74,4.4,2.3,7.78,1.83,'849336')
for k in [-1,1]:
    box(4.23*k,.16,4.79,2.14,8.73,4.99,olive)
    box(4.31*k,.51,7.73,2.57,8.77,1.65,'78862a')
    box(4.31*k,.51,8.87,1.78,8.4,.65,sage)
    box(4.31*k,4.88,7.79,.82,.13,.78,shade)
    box(4.31*k,-2.98,11.2,1.82,3.76,6.5,olive)
    box(4.25*k,-2.99,14.6,1.54,3.19,.85,'7b8831')
part('Manta')
for i in range(6):
    for j in range(7):
        box(.1+i*.61,-4.77+j*.56,15.76+(.14 if (i+j)%2 else .05),.615,.57,.53,pick([linen,'ffeec5','f9d696']))
    box(.1+i*.61,-1.12,14.08,.61,.62,3.65+(i%2)*.33,linen)
    box(.1+i*.61,-4.94,12.87,.61,.62,5.74,linen)
group('06   Leitor • About')
skin='f2a564';skin2='ffbd7a';hair='28191d';brown='392122';pants='412832';boots='6a3525'
part('Leitor • botas')
for k in [-1,1]:
    x=k*1.44
    box(x,3.13,6.1,2.44,5.44,1.84,pants,('X',-5))
    box(x,6.52,3.79,2.23,2.21,5.12,pants,('X',28))
    box(x,7.3,2.28,2.21,2.17,2.92,boots,('X',28))
    box(x,6.73,3.29,2.36,2.4,.78,'884126',('X',28))
    box(x,8.24,1.1,2.35,3.29,1.26,boots)
    box(x,8.24,.47,2.37,3.35,.43,dark)
part('Leitor • camisa e cachecol')
box(0,.01,8.03,5.42,3.34,5.47,'953020')
box(0,.25,9.73,6.3,3.74,1.98,red)
box(0,.35,10.08,5.6,3.98,1.03,'bd2534')
box(-1.46,2.03,8.82,1.5,.67,2.77,'98182f')
for k in [-1,1]:
    box(k*3.05,.73,8.36,1.56,1.92,2.78,linen,('X',24))
    box(k*3.07,2.85,7.81,1.56,3.37,1.41,linen,('X',-3))
    box(k*3.05,4.27,7.7,1.52,1.52,1.19,skin2)
part('Leitor • rosto')
box(0,.33,12.46,5.32,4.61,4.68,skin)
for k in [-1,1]:
    box(2.73*k,1.28,12.18,.85,1.12,1.34,skin)
    box(1.31*k,2.7,12.55,.54,.23,.91,'190f16')
    box(1.31*k,2.7,13.35,.91,.23,.21,hair)
    box(2.38*k,2.63,11.7,.54,.26,1.51,brown)
box(0,2.74,10.79,5.28,.67,1.19,brown)
box(0,2.93,11.44,2.31,.59,.54,hair)
box(0,2.8,11.94,.63,.45,.5,skin2)
box(0,3.09,10.92,.97,.09,.16,skin)
for k in [-1,1]:
    box(k*2.54,1.19,10.88,.43,2.96,1.25,brown)
part('Leitor • cabelo')
box(0,-1.39,12.82,5.78,2.22,4.41,hair)
box(0,.2,14.88,5.95,5.35,1.84,hair)
for i in range(-3,4):
    for j in range(-3,4):
        r=i*i+j*j
        if r>15:continue
        ht=16.53-.066*r+random.uniform(-.51,.65)
        bottom=14.22 if abs(i)<3 else 12.62
        if j==3:bottom=pick([13.57,14.03,14.32,14.52])-.29
        box(i*.91,.19+j*.88,(bottom+ht)/2,.975,1.03,ht-bottom,pick([hair,brown,'321d22','432226']))
part('Livro • capa e páginas')
for k in [-1,1]:
    ang=Matrix.Rotation(radians(-34),3,'X')@Matrix.Rotation(radians(-k*24),3,'Z')
    for y,w,h,d,c in [(0,3.16,3.6,.62,linen),(.355,3.31,3.81,.19,red),(.48,2.73,3.31,.09,'7a1329')]:
        ctr=Vector((0,5.71,8.42))+ang@Vector((k*w*.5,y,0))
        save=T.copy()
        T=T@Matrix.Translation(ctr)@ang.to_4x4()
        box(0,0,0,w,d,h,c)
        T=save
    box(3.06*k,4.97,7.84,.82,1.41,.84,skin2)
box(0,5.98,8.22,.4,.69,3.9,'be2632',('X',-34))
group('07   Companheiros')
place(31.64,22.06,.24,18)
part('Robô • Work')
for k in [-1,1]:
    box(.87*k,.33,.38,1.11,1.57,.73,'857169')
    box(.87*k,0,.9,.73,.82,.61,iron)
box(0,0,1.33,2.19,1.47,.84,brass)
box(0,0,2.63,3.47,2.45,2.52,'fc9d0a')
box(0,1.25,2.63,3.01,.26,2.01,'542517')
for k in [-1,1]:
    box(.76*k,1.42,2.66,.62,.18,.77,('ffcd10',5))
box(0,0,4.46,.38,.42,1.35,brass)
cube(0,0,5.13,.81,gilt)
box(2.29,0,2.63,1.15,.61,.59,iron)
part('Robô • chave')
for z in [1.98,3.24]:
    for k in [-1,1]:
        box(3.18+k*.54,0,z,.36,.47,.98,gilt)
        box(3.18,0,z+k*.55,1.03,.47,.34,gilt)
lamp('Olhos do robô',(0,1.82,2.61),.39,'ffbc28',.58)
place(20.29,33.53,.23,34)
part('Gato • corpo')
fur='ec791f';orange='bc4d18';vanilla='fff0be'
box(.49,-.44,1.21,5.61,3.62,2.22,fur)
box(.36,-.43,2.33,4.2,2.89,.63,'f89726')
for i in range(4):
    box(i*1.02-1.13,-1.07,2.67,.41,1.68,.16,orange)
box(3.47,-.29,1.1,1.07,2.85,1.72,fur)
box(3.3,1.37,.74,1.18,1.11,1.12,fur)
box(2.28,2.03,.62,2.02,1.02,1.08,'ffb352')
box(.74,2.06,.54,1.31,1.05,.93,vanilla)
part('Gato • focinho')
box(-1.62,1.12,1.39,3.43,2.61,2.34,'ff9c32')
box(-1.62,2.48,.91,3.19,.21,.87,vanilla)
for k in [-1,1]:
    x=-1.62+k*1.13
    cube(x,1.71,2.78,.9,fur)
    box(x,2.18,2.84,.54,.12,.49,'ed9272')
    box(-1.62+k*.91,2.53,1.62,.65,.17,.21,coal)
    box(-1.62+k*1.23,2.53,1.79,.15,.16,.19,dark)
    box(-1.62+k*.89,2.48,.33,1.06,1.04,.56,vanilla)
box(-1.62,2.69,1.19,.44,.22,.28,'9c4734')
for i in range(3):
    box(-2.31+i*.68,2.42,2.4,.31,.15,.48,orange)

# Build one mesh per editable assembly. Each voxel remains a linked island in Edit Mode.
for (section,name),(verts,faces,colors,slots,pivot) in chunks.items():
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    for c in slots:mesh.materials.append(material(c))
    mesh.polygons.foreach_set('material_index',colors)
    mesh.update()
    ob=bpy.data.objects.new(name,mesh)
    bpy.data.collections[section].objects.link(ob)
    ob.location=pivot
    bevel=ob.modifiers.new('Arestas • luz','BEVEL')
    bevel.width=.0054 if len(verts)<2000 else .0024
    bevel.segments=1
    bevel.limit_method='NONE'
    bevel.use_clamp_overlap=False
    bevel.harden_normals=True

place()
s.world=bpy.data.worlds.new('Céu azul')
s.world.use_nodes=True
s.world.color=rgb('2c3753')
nt=s.world.node_tree
bg=nt.nodes.get('Background')
bg.inputs[0].default_value=(*rgb('a5b5ea'),1)
bg.inputs[1].default_value=.39
back=nt.nodes.new('ShaderNodeBackground')
back.inputs[0].default_value=(*rgb('2c3753'),1)
mix=nt.nodes.new('ShaderNodeMixShader')
nt.links.new(nt.nodes.new('ShaderNodeLightPath').outputs[0],mix.inputs[0])
nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(back.outputs[0],mix.inputs[2])
nt.links.new(mix.outputs[0],nt.nodes.get('World Output').inputs[0])
lamp('Retrato',(38,25,19),59,'ffdebd',9,(34,10,10))
lamp('Contraluz do leitor',(26,6,17.2),13,'ffbe72',4.5,(34,10,12))
lamp('Luz no café',(20,17,19),13,'ffba58',5,(17,4,12))
lamp('Vidro colorido',(9,4,16),4,'ff9929',4,(13,1,16))
lamp('Ameias',(15,38,26),51,'ffc18e',12,(3,30,19))
lamp('Luz de leitura',(23,25,14),54,'ffbf79',8,(36,9,7))
lamp('Botões da máquina',(17,9,13.2),1.3,'ffab12',.7)
lamp('Sol',(21,26,51),712,'ffdbad',27,(18,16,1))
lamp('Luz suave',(56,35,24),490,'ffdfd1',24,(22,7,10))
lamp('Luz fria',(-8,40,38),975,'b3caff',22,(8,21,12))
lamp('Contorno',(32,-7,34),983,'ffb963',17,(28,11,8))
cam=bpy.data.cameras.new('Isométrica')
cam.type='ORTHO'
cam.ortho_scale=6.15
ob=bpy.data.objects.new('Câmera • 29',cam)
lighting.objects.link(ob)
s.camera=ob
focus=point(20,20,13.1)
offset=Vector((8,-8,7.62))
ob.location=focus+offset
ob.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
# Group each interactive assembly under a movable pivot.
def rig(name,loc,parts):
    parent=bpy.data.objects.new(name,None)
    parent.location=point(*loc)
    parent.empty_display_type='PLAIN_AXES'
    parent.empty_display_size=.16
    parts[0].users_collection[0].objects.link(parent)
    for item in parts:
        item.parent=parent
        item.location-=parent.location
    return parent
def meshes(n):
    return [o for o in s.objects if o.type=='MESH' and o.users_collection[0].name.startswith(n)]
chair=rig('Poltrona',(33.05,7.37,0),meshes('05'))
reader=rig('About',(33.05,7.37,5),meshes('06'))
rig('Canto de leitura',(33.05,7.37,0),[chair,reader])
rig('Uses',(16.68,5.1,0),meshes('04')+[s.objects['Botões da máquina']])
rig('Work',(31.64,22.06,.24),[o for o in meshes('07') if o.name.startswith('Robô')]+[s.objects['Olhos do robô']])
rig('Gato',(20.29,33.53,.23),[o for o in meshes('07') if o.name.startswith('Gato')])
# Keep each part's transform gizmo close to its actual geometry.
for obj in list(s.objects):
    if obj.type!='MESH':continue
    bounds=[Vector(p) for p in obj.bound_box]
    mid=sum(bounds,Vector((0,0,0)))/8
    obj.data.transform(Matrix.Translation(-mid))
    obj.location+=mid
bpy.context.view_layer.update()
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active
        v.region_3d.view_perspective='CAMERA'
        v.overlay.show_overlays=False
        v.shading.color_type='MATERIAL'
        v.shading.light='STUDIO'
        v.shading.show_cavity=True
        v.shading.background_type='WORLD'
        v.region_3d.view_camera_zoom=12
        v.shading.cavity_type='WORLD'
s.render.filepath='//library-29.png'
print('Voxels',sum(len(m.vertices)//8 for m in bpy.data.meshes),flush=True)
if not draft:
    bpy.ops.wm.save_as_mainfile(filepath=str(D/'library-29.blend'),compress=True,relative_remap=False)
else:s.render.filepath='/tmp/lib29-test.png'
bpy.ops.render.render(write_still=True)
