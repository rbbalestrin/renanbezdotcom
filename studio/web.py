"""Build the interactive, lightmapped web edition from library-29.blend."""
from pathlib import Path
from math import radians, cos, sin
import bpy
import bmesh
import os
from mathutils import Vector, Matrix

D = Path(__file__).resolve().parent
public = D.parent / 'public'
quick = os.getenv('DRAFT')
bpy.ops.wm.open_mainfile(filepath=str(D / 'library-29.blend'))
scene = bpy.context.scene
scene.render.film_transparent = True
scene.render.resolution_percentage = 50 if quick else 90
scene.cycles.samples = 6 if quick else 24
scene.cycles.max_bounces = 3
bpy.context.preferences.filepaths.save_version = 0

def paint(color):
    mat = bpy.data.materials.get(color)
    if mat: return mat
    mat = bpy.data.materials.new(color)
    mat.use_nodes = True
    mat.diffuse_color=(*((v/255)**2.2 for v in bytes.fromhex(color)),1)
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*((v/255)**2.2 for v in bytes.fromhex(color)),1)
    return mat

def prop(name, origin, heading, blocks):
    verts, faces, slots, indices = [], [], {}, []
    for x,y,z,w,d,h,color,*angle in blocks:
        rotation = angle[0] if angle else 0
        R = rotation if isinstance(rotation,Matrix) else Matrix.Rotation(radians(rotation),3,'Y')
        n = len(verts)
        for k in (-1,1):
            for i,j in ((-1,-1),(1,-1),(1,1),(-1,1)):
                v = R @ Vector((i*w/2,j*d/2,k*h/2)) + Vector((x,y,z))
                verts.append((v.x*.1,-v.y*.1,v.z*.1))
        for face in ((0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)):
            faces.append([n+i for i in face])
            indices.append(slots.setdefault(color,len(slots)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    for c in slots: mesh.materials.append(paint(c))
    mesh.polygons.foreach_set('material_index',indices)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    x,y,z=origin
    obj.location=(x*.1,-y*.1,z*.1)
    obj.rotation_euler.z=radians(heading)
    scene.collection.objects.link(obj)
    mod=obj.modifiers.new('Edge','BEVEL')
    mod.width=.003
    mod.segments=1
    mod.harden_normals=True

# A letter on a little oak lectern between the two bookcases.
wood, dark, gold, ink='924529','502627','e39627','252035'
letter=[(0,0,2.05,4.35,3.08,4,dark),(0,0,4.22,5,3.65,.48,wood),
        (0,1.55,2.2,3.81,.19,3.1,wood),(0,1.8,2.38,.55,.29,.54,gold),
        (-.45,.8,5.63,3.4,.58,2.36,'ffdda0'),(-.45,.42,5.37,2.88,.62,1.8,dark),
        (-.45,1.29,5.68,.78,.36,.8,'b92122'),(1.75,-.42,4.99,.98,1.04,1.03,ink)]
for sign in (-1,1):
    letter.append((-.45+.91*sign,1.14,6.21,1.86,.12,.14,'b96531',-31*sign))
for i in range(8):
    letter.append((1.6+.235*i,-.42,5.6+.413*i,.66 if 1<i<7 else .29,.42,.44,'fff1c1'))
prop('Letter',(10.1,15.6,.03),33,letter)
# The film reels stand on the mantel beside the tree banner.
cinema=[(0,0,.17,4.91,2.58,.34,dark),(0,0,1.31,3.41,2.14,2.06,ink),
        (0,1.14,1.4,2.86,.18,1.48,'433449'),(-.5,1.34,1.49,.71,.23,.64,gold),
        (2,0,1.28,1.13,1.4,1.44,'6b4842'),(2.66,0,1.28,.39,1.67,1.67,'ce7622'),
        (2.89,0,1.28,.12,1.18,1.19,'ffe285')]
for x in [-1.36,1.23]:
    for i in range(-2,3):
        for j in range(-2,3):
            if i*i+j*j>5: continue
            c=ink if i*i+j*j==1 else gold if not (i or j) else 'b5722a'
            cinema.append((x+.49*i,.23,3.41+.49*j,.488,.69,.488,c))
# Replace the little picture frame on the right end of the mantel.
candles=bpy.data.objects['Velas']
bm=bmesh.new()
bm.from_mesh(candles.data)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if (candles.matrix_world @ v.co).y > -2.67],context='VERTS')
bm.to_mesh(candles.data)
bm.free()
prop('Projector',(6.3,23.25,13.48),15,cinema)

# Companion posed on the rug. Separate pieces keep the white blaze fixed to
# the muzzle while the ears, eyelids and plume move independently.
for obj in list(scene.objects):
    if obj.name.startswith('Gato'): bpy.data.objects.remove(obj,do_unlink=True)
white,cream,honey,tip,black='fffdfa','f4e8da','e8af6d','b87846','150f18'
def dog(name,blocks):
    prop('Dog'+name,(20.75,32.55,.25),30,blocks)
dog('Body',[(.5,-.35,1.36,6.52,3.68,2.45,cream),(.71,-.31,2.58,5.71,3.22,.81,white),
             (2.84,-.42,2.41,1.58,3.17,1.12,honey),(1.89,-.88,3,1.73,2.25,.25,honey),
             (.39,-.98,3,.99,1.78,.23,honey),(2.86,1.3,1.94,1.72,.52,1.42,honey),
             (-1.73,.37,1.53,3.2,3.51,2.78,white),(.02,1.25,1.35,1.16,.86,1.94,white)])
dog('Paws',[(3.41,1.42,.64,1.28,1.8,1.15,cream),(3.5,2.26,.46,1.24,1.13,.87,white)] +
    [(x,y,z,w,d,h,c) for x in (-3.09,-.52) for y,z,w,d,h,c in [(2.28,.63,1.27,2.43,1.16,cream),(3.4,.49,1.31,1.12,.92,white)]])
dog('Tail',[(3.91,-1.17,1.7,1.09,1.28,1.4,honey),(4.4,-1.61,2.34,1.11,1.25,1.48,honey),
    (4.29,-1.82,3.15,1.2,1.33,1.16,cream),(3.6,-1.83,3.63,1.26,1.38,.9,white),
    (3.04,-1.68,3.48,.67,1.11,.82,white),(2.54,-1.51,3.29,.54,.69,.46,cream)])
head=[(-1.82,1.15,3.01,3.98,3.25,3.29,white),(-1.82,1,4.8,3.11,2.6,.59,white),
      (-1.82,2.64,3.59,.67,.71,1.84,white),(-1.82,3,1.88,2.51,.74,1.01,cream),
      (-1.82,3.49,2.72,.89,.52,.62,black),(-1.82,3.37,2.17,.24,.25,.5,'483133'),
      (-1.82,3.37,1.95,.69,.2,.19,black),(-1.82,.98,5.22,.83,.85,.41,'d11721'),
      (-1.82,1.46,5.26,.32,.21,.32,'ffab34')]
eyes=[]
for sign in (-1,1):
    x=-1.82+sign*.98
    head.extend([(x,2.78,3.34,1.23,.42,1.19,'856753'),(x,2.73,4.13,1.24,.43,.54,cream),
        (x,2.53,4.55,1.03,.43,.42,white),(-1.82+sign*.86,3,2.45,1.48,.78,.87,white),
        (-1.82+sign*.8,3,2.02,.95,.78,.48,white),(-1.82+sign*1.59,2.67,2.58,.64,.66,1.19,white)])
    eyes.extend([(x,3.04,3.35,.71,.31,.76,black),(x+.14,3.21,3.54,.23,.05,.22,white)])
    x=-1.82+sign*2.09
    dog('EarL' if sign<0 else 'EarR',[(x,1.28,3.17,1.03,2.33,2.81,honey),
        (x+sign*.28,1.71,2.33,1.1,1.91,2.51,'d79858'),(x+sign*.27,1.8,1.1,.89,1.44,.71,tip),
        (x,2.55,2.85,.71,.51,2.56,honey),(x,2.62,1.51,.53,.33,.72,'c98e5f')])
dog('Head',head)
dog('Eyes',eyes)
dog('Tie',[(-1.82,2.57,1.05,1.03,.31,1.53,'2456b3'),(-1.82,2.58,.32,.62,.32,.31,'2456b3'),
           (-1.82,2.76,.98,.79,.1,.68,'d93231'),(-1.82,2.83,.97,.38,.11,.33,'ffe649')])

def separate(source,name,indices):
    original=scene.objects[source]
    item=original.copy()
    item.data=original.data.copy()
    item.name=name
    original.users_collection[0].objects.link(item)
    for obj in (original,item):
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if (v.index//8 in indices)==(obj==original)],context='VERTS')
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
# Open up the wall behind the reader, retaining a single ledge for the ivy.
for o in list(scene.objects):
    if o.name.startswith(('Leste •','Abóbora')) or o.name in {
        'Vapor','Cafeteira','Botões da máquina','Leitor • rosto',
        'Leitor • cabelo','Leitor • camisa e cachecol'
    }:
        bpy.data.objects.remove(o,do_unlink=True)
prop('Hera • suporte',(35,0,0),0,[
    (0,3.01,20.49,7.25,3.64,.62,'994322'),(0,4.85,20.48,7.36,.21,.5,'bc622e'),
    (.4,3.43,21.46,2.52,2.18,1.4,'a54328'),(.4,3.45,22.04,2.92,2.56,.41,'ce6933')
]+[(x,1.61,19.34,.58,.91,2.11,'692e1d') for x in [-2.39,2.39]])

ivy=scene.objects['Hera da estante']
for v in ivy.data.vertices:
    if v.index//8<15:
        v.co.y+=.103
        v.co.z+=.206
    else:
        v.co.z+=.163
ivy.data.update()
prop('Hera • copa',(35.42,3.3,22.38),0,[
    (0,0,.06,2.39,2.1,.21,'4d3016'),
    (-.95,-.15,.74,1.1,1.17,1.28,'789434'),(.09,.8,.85,1.08,.94,1.77,'596e1c'),
    (.18,-.75,1.09,1.09,1.18,1.55,'91a130'),(1.24,.25,.9,.99,1.22,1.08,'7c921f'),
    (-.48,.94,1.56,.84,.72,.81,'a5b53e')])

# Stepped ceramic and glass profiles. Fill the volume in strips, leaving the
# top of the dripper open for a paper insert and the bed of grounds.
def layer(items,z,r,h,color):
    # Approximate a circle using five intersecting rectangular sections.
    for i,(x,y) in enumerate([(1,.34),(.90,.56),(.74,.74),(.56,.90),(.34,1)]):
        items.append((0,0,z+.002*i,r*x*2,r*y*2,h,color))
server=[]
layer(server,.14,1.99,.27,'32242a')
layer(server,.32,1.62,.17,'a0bbbc')
for z,r,h,c in [(.53,1.68,.27,'522b21'),(.94,1.78,.59,'401d13'),(1.38,1.72,.32,'67331c'),
                (1.61,1.61,.17,'c5783b'),(1.85,1.51,.33,'9caca3'),(2.13,1.34,.25,'c7d7ce'),
                (2.4,1.15,.33,'283037'),(2.67,1.22,.23,'384148')]:
    layer(server,z,r,h,c)
for z,r in [(.75,1.78),(1.16,1.78),(1.48,1.72),(1.87,1.51),(2.13,1.34)]:
    server.append((-.65,r,z,.20,.065,.30,'fff5db'))
server.extend([(1.72,0,2.43,1.44,.51,.47,'242431'),(2.35,0,1.78,.43,.54,1.42,'242431'),
               (1.95,0,1.12,.88,.51,.34,'272634'),(-1.27,0,2.51,.62,.74,.24,'abc2c0')])
station=(16.15,5.32,8.27)
prop('V60 • jarra',station,14,server)
cone=[]
layer(cone,2.92,1.92,.29,'a62024')
layer(cone,3.1,1.68,.13,'ee4630')
for i in range(9):
    r=.68+i*.193
    layer(cone,3.31+.322*i,r,.327,'cf2523' if i%2==0 else 'db3023')
    for j in [-1,0,1]:
        cone.append((r*(j*.255+.065-i*.016),r,3.31+.322*i,.13,.11,.328,'f0492c'))
layer(cone,6.09,2.38,.23,'ee3622')
layer(cone,6.25,2.02,.18,'fff2cf')
layer(cone,6.35,1.64,.07,'552a19')
for x,y in [(-.84,.25),(-.43,-.6),(.44,.92),(.95,-.18),(.06,.21)]:
    cone.append((x,y,6.398,.29,.24,.048,'9a542b'))
cone.extend([(2.58,0,5.6,1.49,.44,.40,'d12c21'),(3.22,0,4.96,.42,.45,1.35,'d12c21'),
             (2.41,0,4.32,1.69,.44,.42,'c4241d'),(1.58,0,4.2,.63,.45,.47,'b71c18')])
prop('V60 • coador',station,14,cone)

# Matte kettle with a brass lid pull and a narrow gooseneck spout.
kettle=[]
for z,r,h,c in [(.15,1.56,.28,'b57237'),(.59,1.69,.61,'27313b'),(1.2,1.63,.63,'323d43'),
                (1.79,1.51,.56,'37454a'),(2.28,1.38,.45,'35414a'),(2.61,1.23,.26,'27252b'),
                (2.82,1.08,.16,'4c5960'),(3.06,.39,.35,'d08a39')]:
    layer(kettle,z,r,h,c)
kettle.extend([(2,0,2.32,1.35,.42,.39,'512c24'),(2.58,0,1.63,.41,.45,1.54,'683929'),
               (2.12,0,.9,.99,.42,.38,'472924')])
for i,(x,z) in enumerate([(-1.67,.99),(-1.93,1.14),(-2.11,1.41),(-2.21,1.73),(-2.27,2.05),
                           (-2.34,2.37),(-2.5,2.67),(-2.75,2.87),(-3,2.92)]):
    kettle.append((x,0,z,.39,.37,.39,'384348' if i<8 else 'd58935'))
prop('V60 • chaleira',(21.49,4.22,8.28),-15,kettle)

# Recess the plaster under the end posts and the top beams. Flush end
# faces used to compete for the same depth samples as the camera moved.
for wall,axis in [('Parede • janela',0),('Parede • lareira',1)]:
    obj=scene.objects[wall]
    inv=obj.matrix_world.inverted()
    for vert in obj.data.vertices:
        v=obj.matrix_world @ vert.co
        if abs(v[axis])>3.99: v[axis]=3.955 if axis==0 else -3.955
        v.z=min(v.z,2.624)
        vert.co=inv @ v
    obj.data.update()
# Close the exposed cut ends in walnut, just shy of the projecting beam.
for i,(origin,heading) in enumerate([((39.76,.72,0),0),((.72,39.76,0),90)]):
    prop('Acabamento '+str(i),origin,heading,[
        (0,0,13.06,.39,1.51,26.12,'71331e'),
        (.01,0,25.46,.43,1.65,.98,'a14923'),
        (0,0,.96,.44,1.57,1.92,'924529')])

seat=(33.05,7.37,.02)
# The jaw steps in slightly. Spectacles and bangs follow the head, while the
# eyes blink separately behind the two open frames.
portrait=(33.05,7.37,.62)
skin,highlight='efa777','ffbf8a'
prop('Leitor • rosto',portrait,14,[
    (0,.33,12.84,5.23,4.58,3.92,skin),(0,.38,10.74,4.85,4.33,.54,skin),
    (0,.40,10.38,4.11,4.01,.29,skin),(0,2.81,11.99,.47,.48,.42,highlight),
    (0,2.59,11.02,.87,.18,.12,'a4513e')
]+[(k*2.69,1.08,12.18,.73,1.16,1.34,skin) for k in (-1,1)])
ink='1a1821'
face=[(0,2.99,13.06,.78,.16,.16,ink)]
eyes=[]
for k in (-1,1):
    x=k*1.28
    eyes.extend([(x,2.69,12.77,.43,.22,.70,'2b1c1c'),
                 (x-.085,2.814,12.93,.118,.051,.135,'ffebce')])
    face.extend([(k*.45,2.73,11.49,.86,.31,.245,'57362b',k*9),
                 (k*.97,2.715,11.33,.37,.26,.205,'4b3027',k*12),
                 (x,2.69,13.91,1.07,.24,.182,'432a24',k*6),
                 (x,2.98,13.57,1.56,.17,.181,ink),(x,2.98,12.06,1.22,.16,.141,ink),
                 (k*2.49,2.02,13.28,.19,2.05,.19,ink),
                 (k*2.4,2.99,13.32,.42,.21,.22,ink)])
    for j in (-1,1):
        for dx,z,w,h in [(.855,13.44,.30,.195),(.998,13.02,.166,.77),
                         (.91,12.5,.16,.37),(.75,12.28,.24,.26),(.618,12.14,.22,.15)]:
            face.append((x+dx*j,2.98,z,w,.171,h,ink))
prop('Eyes',portrait,14,eyes)
prop('Óculos e bigode',portrait,14,face)

# Same dark brown palette and hairline. Only the silhouette and part change.
def hairstyle(style):
    dark,base,warm,light='271a1d','342124','432923','513229'
    locks=[(0,-1.39,13.19,5.54,2.33,4.32,dark),
           (0,.1,14.97,5.52,4.90,1.34,base),
           (0,-.27,15.76,4.61,3.89,.95,base)]
    for k in (-1,1):
        locks.extend([(k*2.57,.41,13.77,.51,3.13,1.37,dark),
                      (k*2.66,1.68,13.06,.39,.56,1.13,dark)])
    if style==1:
        # A low side part on the left, swept across the forehead.
        locks.extend([
            (-2.18,.33,15.1,1.36,4.49,1.71,base,8),
            (-2.31,2.34,14.62,1.32,1.13,1.16,warm,23),
            (-.09,-.42,16.03,3.68,3.78,1.34,base,-6),
            (.63,1.08,16.37,3.94,3.11,1.47,warm,6),
            (1.96,.72,15.73,1.85,3.6,1.74,base,13),
            (.07,1.96,16.91,2.86,1.86,.76,light,7),
            (.32,2.78,16.12,3.68,1.05,1.45,warm,9),
            (.88,2.94,15.49,3.87,.90,.88,base,14),
            (2.08,2.59,14.76,1.49,1.26,.84,warm,24),
            (2.63,2.34,14.08,.75,.94,1.05,dark,16),
            (2.85,1.45,14.47,.58,1.73,1.38,base,8),
            (-1.03,2.89,15.16,.94,.88,1.13,base,20),
            (-1.24,3.07,14.58,.41,.45,.81,warm,13)])
    elif style==2:
        # Longer separated curtains and a few irregular, loose ends.
        locks.extend([(0,-.08,15.83,5.46,4.62,1.19,base),
                      (-2.56,-.12,14.61,1.3,3.96,2.11,dark),
                      (2.56,-.12,14.61,1.3,3.96,2.11,dark)])
        for k in (-1,1):
            drop=.23 if k<0 else 0
            locks.extend([
                (1.31*k,.37,16.43,2.55,4.21,1.13,warm,8*k),
                (1.35*k,2.01,16.58,2.27,1.74,1.07,base,9*k),
                (1.4*k,2.89,15.61,2.61,1.11,1.34,warm,19*k),
                (.72*k,3.14,15.36-drop,1.02,.9,1.65,base,-23*k),
                (1.17*k,3.39,14.78-drop,.56,.59,.93,warm,-22*k),
                (1.91*k,2.93,14.88,1.08,1.16,1.85,base,-14*k),
                (2.54*k,2.72,14.58-drop,.85,1.22,1.78,warm,-16*k),
                (3.04*k,1.97,13.79,.63,1.55,1.93,base,-8*k),
                (3.11*k,.47,13.49,.51,1.42,1.23,dark),
                (2.9*k,-1.28,12.62,.56,1.72,1.82,base,-15*k),
                (2.87*k,-1.42,11.66,.46,1.42,.78,warm,-26*k)])
    elif style==3:
        # A pushed-back quiff. Short sides leave the temples and brows clear.
        locks.extend([(0,-.61,16.01,4.85,3.46,1.15,base),
                      (0,.52,16.70,4.32,2.36,1.09,warm),
                      (0,1.99,15.41,4.96,1.42,1.45,base)])
        for i,(x,top) in enumerate([(-2.25,16.29),(-1.51,17.29),(-.70,17.95),(.12,17.69),(.92,17.41),(1.71,16.97),(2.39,16.19)]):
            h=top-15.15
            locks.extend([(x,1.55,15.15+h/2,1.01,2.16,h,[base,warm,light,warm,base,warm,base][i],-8),
                          (x-.09,2.49,15.36+h*.26,.90,.68,.84+h*.37,base if i%2 else warm,-10)])
        for k in (-1,1):
            locks.append((2.43*k,2.21,14.71,.64,.91,.84,dark,16*k))
    elif style==4:
        # A 70/30 wave, rising just above the part, then folding over the temple.
        locks.extend([
            (-2.24,.33,15.17,1.33,4.57,1.67,base,12),
            (-2.33,2.36,14.63,1.21,1.19,1.24,warm,30),
            (.30,-.61,16.14,4.5,3.46,1.31,base,3),
            (.19,1.32,16.52,3.85,2.63,1.37,warm,-3),
            (-.46,2.20,17.04,2.17,1.72,.94,light,-9),
            (-.36,2.86,16.61,2.39,1.14,1.18,warm,-12),
            (-.96,2.96,15.99,1.41,.79,.62,base,-29),
            (.86,2.64,16.34,2.62,1.55,1.31,warm,14),
            (1.26,3.11,15.82,2.18,.68,1.02,base,20),
            (2.14,1.1,15.66,1.74,3.65,1.73,base,25),
            (2.35,2.74,15.37,1.26,1.11,1.59,warm,-29),
            (2.74,2.51,14.65,.76,1.18,1.32,base,-17),
            (2.82,1.51,14.78,.51,1.21,1.63,dark)])
    elif style==5:
        # A comma-shaped lock over the brow, separated from the short side.
        locks.extend([
            (0,-.39,16.02,5.08,3.61,1.27,base),
            (1.85,1.04,16.01,1.87,3.39,1.54,warm,18),
            (2.23,2.66,15.08,1.34,1.07,1.55,base,-23),
            (2.72,2.29,14.35,.52,1.12,1.27,dark,-12),
            (-.79,.63,16.47,3.63,3.64,1.46,warm,-11),
            (-1.37,2.06,16.61,2.47,2.05,1.41,light,-18),
            (-2.26,1.34,15.43,1.56,2.88,1.55,base,-18),
            (-1.86,2.81,15.72,2.14,1.2,1.79,warm,-24),
            (-.41,2.86,16.56,2.32,1.19,1.19,base,18),
            (.39,3.09,15.91,1.14,1.12,1.55,warm,-34),
            (.73,3.33,15.07,.8,.84,1.28,base,9),
            (.37,3.44,14.56,.98,.57,.58,base,-26),
            (-.06,3.31,14.31,.53,.48,.35,warm,-9)])
    elif style==6:
        # Short broken fringe with a second, staggered row of tufts.
        for i,(x,tip,angle) in enumerate([(-2.44,14.05,25),(-1.69,14.73,-13),
                (-.92,14.22,22),(-.19,14.62,-16),(.61,14.04,24),(1.43,14.57,9),(2.26,14.27,-25)]):
            top=[16.04,16.68,17.05,16.79,17.14,16.72,16.25][i]
            locks.extend([(x,.34,15.96,1.26,3.97,1.14,base,angle*.42),
                (x,1.41,top-.62,1.12,2.6,1.24,light if i in (1,4) else warm,angle),
                (x,2.83,tip+.93,1.04,.95+(i%3)*.15,1.73,base if i%2 else warm,angle),
                (x-.17,2.55,top-.58,.81,1.07,1.17,warm if i%2 else base,-angle)])
        for k in (-1,1):
            locks.append((2.81*k,1.13,14.52,.66,2.62,1.82,base,-13*k))
    elif style==7:
        # High brushed-back pomp. Broad horizontal layers taper into the nape.
        locks.extend([(0,-.49,16.18,5.06,3.28,1.11,base),
                      (-.11,.51,16.83,4.64,2.71,1.14,warm),
                      (-.16,1.28,17.49,4.3,1.8,.78,light,-5),
                      (-.13,2.04,16.97,4.96,1.25,1.33,warm,-5),
                      (-.12,2.45,16.35,4.68,.95,.71,base,-5),
                      (-.16,2.63,15.88,3.84,.55,.69,warm,-6),
                      (1.28,1.76,17.37,1.43,1.65,1.09,base,11),
                      (1.97,2.1,16.52,.86,1.09,1.53,base,-21)])
        for k in (-1,1):
            locks.extend([(2.32*k,.57,16.16,.92,3.36,1.46,base,10*k),
                          (2.63*k,.12,14.78,.53,3.72,.86,dark)])
    elif style==8:
        # Low, close French crop and a very short squared fringe.
        locks[2]=(0,-.12,15.74,4.81,4.29,.58,base)
        for i,z in enumerate([15.83,16.0,16.12,16.05,16.1,15.84]):
            locks.append(((i-2.5)*.78,.39,z,.9,3.62,.38,warm,-9))
        locks.extend([(0,2.37,15.14,4.6,.91,.96,base),
                      (0,1.78,15.66,4.96,1.53,.55,warm),
                      (-.42,2.77,14.89,2.03,.33,.59,base),
                      (1.42,2.74,14.92,1.52,.33,.58,base)])
        for k in (-1,1):
            locks.append((k*2.39,2.12,14.61,.65,.99,.94,dark))
    elif style==9:
        # Long centre part curving away from the face and out at the nape.
        locks.extend([(0,-1.58,12.71,5.79,2.72,5.64,base),
                      (0,-.38,16.04,5.61,4.43,1.26,base)])
        for k in (-1,1):
            locks.extend([(1.59*k,.51,16.48,2.98,4.69,1.35,warm,k*13),
                          (.93*k,2.33,16.65,1.52,1.65,1.17,light if k<0 else warm,k*20),
                          (1.52*k,2.94,15.88,2.43,1.02,1.21,base,k*31),
                          (2.31*k,2.71,15.09,1.26,1.13,1.57,warm,-k*32),
                          (2.78*k,.49,15.14,1.19,3.16,1.89,base,8*k),
                          (2.99*k,1.88,14.21,1.19,1.56,2.57,base,-k*13),
                          (3.27*k,.49,13.08,1.25,2.09,4.34,warm,-k*6),
                          (3.05*k,1.45,12.08,.83,.98,2.52,dark,k*9),
                          (3.17*k,-1.24,12.72,1.53,2.57,5.62,base,-k*5),
                          (3.59*k,-.57,10.59,1.38,2.44,1.33,warm,-k*24),
                          (3.22*k,-1.61,9.96,1.46,1.89,1.26,dark,-k*16)])
    elif style==10:
        # Deep part opposite 04. The long diagonal fringe ends at one brow.
        locks.extend([(1.21,.54,15.68,2.87,3.59,.94,base),
                      (2.28,1.81,14.99,1.16,1.76,1.18,base,-24),
                      (-.59,-.09,16.19,4.53,3.82,1.31,base,-6),
                      (-.59,1.41,16.73,4.42,2.75,1.32,warm,-12),
                      (-1.06,2.04,16.79,3.33,1.93,1.33,light,-17),
                      (.39,2.68,16.24,3.42,1.42,1.52,base,-23),
                      (-.98,3.05,15.76,3.84,1.18,1.43,warm,-24),
                      (-1.14,3.38,15.19,2.93,.74,.87,base,-28),
                      (-1.74,3.47,14.49,1.37,.52,.62,warm,-35),
                      (-2.51,1.73,15.34,1.26,2.91,2.11,base,16),
                      (-2.81,2.78,14.79,.83,1.23,1.83,base,9),
                      (-2.97,2.55,14.14,.56,1.22,1.86,dark,8)])
    elif style==11:
        # Full, chunky curls arranged in three overlapping rows.
        locks.extend([(0,-.18,16.18,5.74,4.44,1.52,base),
                      (0,1.76,15.58,5.97,1.86,1.68,base)])
        for row,heights in enumerate([[16.29,16.84,17.21,16.68,16.42],
                                     [16.39,17.55,17.14,17.64,16.45],
                                     [15.46,15.94,16.31,15.85,15.48]]):
            for i,z in enumerate(heights):
                x=(i-2)*1.32+(.24 if row==1 else -.09)
                y=-.96+row*1.83
                angle=[23,-13,32,-24,13][(i+row)%5]
                locks.append((x,y,z,1.67,2.16,1.58,[warm,base,warm,light,base][(i+2*row)%5],angle))
                if row==2:
                    locks.append((x+.13,3.28,z-.86,1.09,.93,1.12,base if i%2 else warm,-angle))
        for k in (-1,1):
            locks.extend([(3.03*k,1.03,14.93,1.46,2.22,1.83,warm,28*k),
                          (3.06*k,2.23,14.21,.81,1.16,1.4,base,k*17)])
    elif style==12:
        # Hair tied up at the crown, with two fine strands at the temples.
        locks.extend([(0,-.63,16.04,4.84,3.83,1.24,warm),
                      (0,-1.14,16.64,3.82,2.86,.81,base),
                      (0,-.86,17.05,2.11,1.83,.64,'1c1720'),
                      (-.18,-.89,17.97,2.67,2.54,1.77,warm,14),
                      (.13,-1.2,18.44,2.21,2.14,1.21,base,-9),
                      (-.26,.07,18.16,1.32,.93,1.66,base,14),
                      (-1.33,-.77,18.05,.67,1.69,1.32,light,11)])
        for k in (-1,1):
            locks.extend([(1.53*k,1.21,15.71,2.04,2.42,1.11,base,15*k),
                          (2.03*k,2.36,15.11,1.33,1.08,.76,warm,33*k),
                          (2.55*k,2.64,14.15,.39,.58,1.95,base,-k*9)])
    elif style==13:
        # Windswept wave with short sides and a few separate wisps at the crown.
        locks.extend([(-.24,-.15,16.18,4.71,3.78,1.52,base,4),
                      (-1.97,1.19,15.84,1.65,2.83,1.56,base,22),
                      (-2.34,2.51,15.12,1.07,1.24,1.33,warm,37),
                      (.06,1.24,16.87,3.97,2.38,1.51,warm,9),
                      (.87,1.84,17.42,3.03,1.88,1.35,base,18),
                      (-.75,2.19,17.34,1.36,1.54,1.66,light,-27),
                      (-.12,2.78,16.71,2.59,1.19,1.44,warm,34),
                      (.21,3.12,15.92,1.04,.81,1.43,base,-29),
                      (.56,3.21,15.04,.54,.51,1.06,base,2),
                      (1.58,2.59,16.25,2.27,1.47,1.49,base,28),
                      (2.17,1.35,15.97,1.69,2.49,1.43,warm,-22),
                      (2.42,2.66,15.48,1.31,1.24,1.12,warm,39),
                      (2.73,2.11,14.75,.63,1.08,1.36,base,-15),
                      (2.69,1.64,16.55,1.23,1.08,.78,base,22),
                      (1.57,.49,17.46,1.73,1.21,.71,warm,32),
                      (-1.51,1.49,16.85,.86,1.68,1.61,base,-28)])
    else:
        raise ValueError('HAIR must be between 1 and 13')
    return locks

choice=int(os.getenv('HAIR','6'))
prop('Leitor • cabelo',portrait,14,hairstyle(choice))

# Photo 3: an open sand overshirt, rolled short sleeves and an ivory T-shirt.
sand,fold,seam,tee='d3ac7b','e7c399','ba8e61','fff8e9'
shirt=[(0,.11,8.03,5.29,3.71,5.55,tee),(0,.25,10.29,3.85,3.65,.87,tee),
       (0,.84,10.59,2.65,2.58,.40,'efe4cf'),(0,.34,10.92,2.63,2.45,.57,skin)]
for k in (-1,1):
    shirt.extend([(k*2.28,.21,8.27,1.78,3.89,4.84,sand),
                  (k*1.52,2.14,8.15,.28,.23,4.26,fold),
                  (k*2.09,1.73,10.41,1.73,1.65,.98,sand,k*11),
                  (k*1.96,2.46,10.06,1.15,.49,1.19,fold,k*21),
                  (k*2.18,2.47,9.55,.62,.43,.55,fold,k*21)])
    # Thin gold chain resting on the white shirt.
    for i in range(5):
        shirt.append((k*(.11+.233*i),2.035,9.31+.044*i*i,.245,.1,.131,'d69a42',-k*i*4))
for z in [9.24,8.31,7.38]:
    shirt.append((1.55,2.303,z,.225,.14,.225,'432b24'))
prop('Leitor • camisa aberta',seat,14,shirt)
sleeves,grip,welts=[],[],[]
for k in (-1,1):
    sleeves.extend([(3.04*k,.63,9.9,1.64,1.96,1.65,sand),
                    (3.78*k,1.31,9.92,1.58,1.52,1.49,sand),
                    (3.83*k,1.99,9.94,1.67,.54,1.56,fold),
                    (3.82*k,2.23,9.90,1.61,.13,1.43,seam),
                    (3.71*k,2.97,9.76,1.13,1.76,1.15,skin,Matrix.Rotation(radians(10*k),3,'Z')),
                    (3.55*k,3.78,9.74,.96,.92,.93,skin,Matrix.Rotation(radians(15*k),3,'Z'))])
    # Work in the frame of each cover. The fingers wrap around its outer
    # edge and the thumb rests inside, clear of the turning sheet.
    cover=Matrix.Rotation(radians(-34),3,'X') @ Matrix.Rotation(radians(-24*k),3,'Z')
    def finger(u,v,h,width,depth,height,tone,bend=0):
        center=Vector((0,5.71,9.42))+cover@Vector((k*u,v,h))
        grip.append((*center,width,depth,height,tone,cover@Matrix.Rotation(radians(k*bend),3,'Y')))
    finger(3.56,.01,-.12,.62,1.13,1.03,skin)
    finger(3.49,-.38,.09,.61,.63,.82,skin)
    finger(3.16,-.50,.29,.55,.42,.41,highlight,26)
    finger(3.51,.48,-.11,.51,.49,1.04,skin)
    finger(3.07,.655,.262,1.13,.42,.32,highlight,7)
    finger(2.98,.648,-.073,1.25,.425,.337,skin,2)
    finger(3.11,.625,-.409,.96,.38,.34,'e99e70',-5)
    welts.extend([(4.31*k,.5,8.49,2.61,8.86,.18,'9aab48'),
                  (4.31*k,4.99,7.79,.55,.15,.55,'93a03e')])
prop('Arm',seat,14,sleeves)
prop('Hand',seat,14,grip)
prop('Poltrona • debrum',seat,14,welts)
separate('Livro • capa e páginas','Discard',{3,7})
bpy.data.objects.remove(scene.objects['Discard'],do_unlink=True)
scene.objects['Livro • capa e páginas'].location.z+=.1
prop('Vapor',(12.35,6.44,9.97),0,[
    (x,0,.4+i*.60,w,w*.8,w,'fff0cf')
    for i,(x,w) in enumerate([(0,.38),(.13,.48),(-.16,.52),(-.39,.43),(-.26,.34),(.02,.23)])
])

separate('Robô • Work','Leds',{7,8})
separate('Robô • Work','Feet',range(4))
separate('Projector','ReelB',range(28,49))
separate('Projector','ReelA',range(7,28))
separate('Letter','Envelope',{4,5,6,8,9})
separate('Envelope','Flap',{2,3,4})
separate('Velas','Wicks',{1,3})
separate('Fogo','FlameB',set(range(6,14))|set(range(25,32)))
separate('Fogo','FlameA',range(6))
separate('Lanterna.001','LanternMount',{0,1})
bpy.context.view_layer.update()
# Produce matching close-ups without changing any production assets.
if os.getenv('PORTRAITS'):
    output=Path(os.environ['PORTRAITS'])
    output.mkdir(parents=True,exist_ok=True)
    scene.render.resolution_x=scene.render.resolution_y=1800 if quick else 3240
    scene.render.resolution_percentage=100
    scene.render.use_border=scene.render.use_crop_to_border=True
    scene.render.border_min_x,scene.render.border_max_x=593/900,825/900
    scene.render.border_min_y,scene.render.border_max_y=1-590/900,1-337/900
    scene.render.film_transparent=False
    scene.cycles.samples=5 if quick else 18
    scene.render.image_settings.file_format='PNG'
    for variant in range(int(os.getenv('FIRST_HAIR', '1')), int(os.getenv('LAST_HAIR', '13'))+1):
        bpy.data.objects.remove(scene.objects['Leitor • cabelo'],do_unlink=True)
        prop('Leitor • cabelo',portrait,14,hairstyle(variant))
        scene.render.filepath=str(output/f'cabelo-{variant:02d}.png')
        bpy.ops.render.render(write_still=True)
    quit()

bpy.ops.wm.save_as_mainfile(filepath=str(D/'library-live.blend'),compress=True)
if os.getenv('BLEND_ONLY'): quit()

# Render a transparent image for first paint, crawlers and browsers without WebGL.
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.filepath=str(D/'web-preview.png')
bpy.ops.render.render(write_still=True)
if os.getenv('STILL_ONLY'): quit()

def assembly(o):
    n=o.name
    if n.startswith('Dog') or n in ('Letter','Envelope','Flap','Projector','ReelA','ReelB','Arm','Hand','Eyes','Leds','Feet','Wicks','FlameA','FlameB'):return n
    if n in ('Leitor • rosto','Leitor • cabelo','Óculos e bigode'):return 'Head'
    if n.startswith('Livro'):return 'Book'
    if n.endswith('botas'):return 'Boots'
    if n=='Robô • chave':return 'Key'
    if n=='Lanterna.001':return 'Lantern'
    if n=='Vitral • luz de outono':return 'Window'
    if n=='Hera norte' or n.startswith('Norte') or n=='Ametista':return 'Shelf'
    if n=='Fogo':return 'Fire'
    if n=='Vapor':return 'Steam'
    if n.startswith('Robô'):return 'Robot'
    if n.startswith('Leitor') or n.startswith('Livro'):return 'Reader'
    if n.startswith('V60 •') or n in ('Xícara','Bancada','Pano'):return 'Coffee'
    if n.startswith('Poltrona') or n=='Manta':return 'Chair'
    return 'Room'

# Group the model by animation/interaction, preserving material IDs for Cycles.
# Leaves also have overlapping edges exposed by the orbit.
ivy_materials={m for o in scene.objects if o.name.startswith('Hera') for m in o.data.materials}
groups={}
for o in list(scene.objects):
    if o.type!='MESH':continue
    name=assembly(o)
    o.modifiers.clear()
    world=o.matrix_world.copy()
    o.parent=None
    o.data.transform(world)
    o.matrix_world=Matrix.Identity(4)
    groups.setdefault(name,[]).append(o)

for name,parts in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for part in parts:part.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    if len(parts)>1: bpy.ops.object.join()
    obj=parts[0]
    obj.name=name
    mesh=obj.data

# Bake before culling so walls and hidden faces still cast shadows. Only
# allocate texels to quads visible from the camera's limited range of motion.
direction=Vector((8,-8,7.62)).normalized()
models=[v[0] for v in groups.values()]
patches=[]
for obj in models:
    mesh=obj.data
    uv=mesh.uv_layers.new(name='Lightmap',do_init=False)
    for f in mesh.polygons:
        if obj.name in ('Room','Chair','Shelf','Coffee','Window','Boots') and f.normal.dot(direction)<-.11: continue
        a,b,c,d=[mesh.vertices[i].co for i in f.vertices]
        w,h=(b-a).length,(d-a).length
        patches.append((w,h,uv,f.loop_start))
    print(obj.name,len(mesh.polygons),flush=True)

def arrange(size,density):
    # All faces are rectangles. Quantized row heights leave small padding
    # around every island, without requiring an expensive automatic unwrap.
    rows=[]
    for w,h,uv,start in patches:
        a,b=max(round(w*density),3),max(round(h*density),3)
        rows.append((min(a,b),max(a,b),a>b,uv,start))
    x=y=height=0
    for h,w,flip,uv,start in sorted(rows,key=lambda r:-r[0]):
        if x+w+6>size:
            x=0
            y+=height
            height=0
        if y+h+6>size:return False
        coords=[(0,0),(w,0),(w,h),(0,h)]
        if flip:coords=coords[1:]+coords[:1]
        for i,(dx,dy) in enumerate(coords):
            uv.data[start+i].uv=((x+3+dx)/size,(y+3+dy)/size)
        height=max(height,h+6)
        x+=w+6
    return True

size=2048 if quick else 3072
density=260
while not arrange(size,density):
    density-=10
    assert density>0
print('Texels/m',density,flush=True)
# Back faces use a reserved, empty UV corner.
for obj in models:
    mesh=obj.data
    uv=mesh.uv_layers.active
    for f in mesh.polygons:
        if obj.name in ('Room','Chair','Shelf','Coffee','Window','Boots') and f.normal.dot(direction)<-.11:
            for i in f.loop_indices:uv.data[i].uv=(0,0)
tex=bpy.data.images.new('Library',width=size,height=size,alpha=False,float_buffer=True)
for mat in {m for o in models for m in o.data.materials}:
    node=mat.node_tree.nodes.new('ShaderNodeTexImage')
    node.image=tex
    mat.node_tree.nodes.active=node
bpy.ops.object.select_all(action='DESELECT')
for o in models:o.select_set(True)
bpy.context.view_layer.objects.active=models[0]
# Cycles clears the target per object in some builds. Bake a single
# joined copy and retain the exact same UV islands on the moving parts.
bpy.ops.object.duplicate()
bpy.ops.object.join()
combined=bpy.context.object
for o in models:o.hide_render=True
scene.cycles.samples=3 if quick else 12
scene.render.bake.use_pass_glossy=False
scene.render.bake.margin=3
scene.render.bake.margin_type='EXTEND'
print('Baking',flush=True)
bpy.ops.object.bake(type='COMBINED')
bpy.data.objects.remove(combined,do_unlink=True)
for o in models:
    o.hide_render=False
    o.select_set(True)
bpy.context.view_layer.objects.active=models[0]
print('Baked',flush=True)
# Cycles bakes buried surfaces almost black. A moving joint can uncover
# them (especially the collar under the chin). Keep indirect light in
# those shadows, tinted by the original material, before encoding the atlas.
def shade_joints(image, objects):
    import numpy as np
    pixels=np.empty((size,size,4),dtype=np.float32)
    image.pixels.foreach_get(pixels.ravel())
    joints={'Reader','Arm','Hand','Book','Chair','Head','Boots',
            'Envelope','Flap','ReelA','ReelB','Key','Lantern'}
    for obj in objects:
        moving=obj.name in joints or obj.name.startswith('Dog')
        if not moving and not ivy_materials.intersection(obj.data.materials): continue
        mesh=obj.data
        uv=mesh.uv_layers.active.data
        for face in mesh.polygons:
            material=mesh.materials[face.material_index]
            if not moving and material not in ivy_materials: continue
            # Rectangular islands, including those turned by the packer.
            u,v=zip(*(uv[i].uv for i in face.loop_indices))
            x0,x1=round(min(u)*size),round(max(u)*size)
            y0,y1=round(min(v)*size),round(max(v)*size)
            if x0==x1 or y0==y1: continue
            rgb=pixels[y0:y1,x0:x1,:3]
            base=np.asarray(material.diffuse_color[:3])
            # Upward faces catch more of the warm skylight. Don't lift ink,
            # hair or other deliberately dark pigments to a fixed grey.
            up=max(0,face.normal.z)
            fill=base*(.12+.19*up)*[1,.80,.69]
            np.maximum(rgb,fill,out=rgb)
            # Linear filtering also reads the margin on each side of a seam.
            pixels[y0-2:y1+2,x0-2:x1+2,:3]=np.pad(rgb,((2,2),(2,2),(0,0)),mode='edge')
    image.pixels.foreach_set(pixels.ravel())
    image.update()

shade_joints(tex,models)

scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.quality=94
atlas=D/'web-light.jpg'
tex.save_render(str(atlas),scene=scene)
light=bpy.data.materials.new('Amber')
light.use_nodes=True
tree=light.node_tree
img=tree.nodes.new('ShaderNodeTexImage')
img.image=bpy.data.images.load(str(atlas))
bsdf=tree.nodes.get('Principled BSDF')
tree.links.new(img.outputs[0],bsdf.inputs['Base Color'])
for obj in models:
    mesh=obj.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if obj.name in ('Room','Chair','Shelf','Coffee','Window','Boots') and f.normal.dot(direction)<-.11],context='FACES')
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.clear()
    mesh.materials.append(light)
    mesh.update()
bpy.ops.export_scene.gltf(filepath=str(public/'library.glb'),export_format='GLB',use_selection=True,
    export_animations=False,export_normals=False,export_texcoords=True,export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=6,export_draco_position_quantization=14,export_draco_texcoord_quantization=14)
# Inspect the reduced model with the same unlit shader used in the browser.
emit=tree.nodes.new('ShaderNodeEmission')
tree.links.new(img.outputs[0],emit.inputs[0])
tree.links.new(emit.outputs[0],tree.nodes.get('Material Output').inputs[0])
scene.view_settings.view_transform='Standard'
scene.view_settings.look='None'
scene.view_settings.exposure=0
scene.cycles.samples=4
scene.cycles.use_denoising=False
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.filepath=str(D/'web-baked.png')
bpy.ops.render.render(write_still=True)
