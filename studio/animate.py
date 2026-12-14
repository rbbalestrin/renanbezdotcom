"""A 12 fps performance for the editable Blender edition."""
from pathlib import Path
from math import sin, cos, pi, atan2
from mathutils import Vector
import bpy, os
D=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(D/'library-live.blend'))
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.frame_start,scene.frame_end,scene.render.fps=1,144,12
objects=scene.objects
def pivot(name, parts, origin=None):
    items=[objects[x] for x in parts]
    bpy.context.view_layer.update()
    p=bpy.data.objects.new(name,None)
    p.empty_display_size=.08
    scene.collection.objects.link(p)
    if origin:
        x,y,z=origin
        p.location=x,-z,y
    else:
        first=items[0]
        p.location=first.matrix_world@(sum((Vector(c) for c in first.bound_box),Vector())/8)
    bpy.context.view_layer.update()
    for ob in items:
        world=ob.matrix_world.copy()
        ob.parent=p
        ob.matrix_world=world
    bpy.context.view_layer.update()
    return p
pivots={}
def rig(name, *args):
    pivots[name]=pivot(name,*args)
rig('Blink',['DogEyes'])
rig('Ear.L',['DogEarL'],(1.8,.44,3.56))
rig('Ear.R',['DogEarR'],(2.16,.44,3.35))
rig('Shih Tzu',['DogHead','Blink','Ear.L','Ear.R'],(1.94,.21,3.41))
rig('Breath',['DogBody'],(2.1,.025,3.23))
rig('Wag',['DogTail'],(2.32,.18,2.97))
rig('Look',['Eyes'])
rig('Reading',['Leitor • rosto','Leitor • cabelo','Óculos e bigode','Look'],(3.31,1.06,.78))
rig('Story',['Livro • capa e páginas','Hand'])
rig('Spin',['Robô • chave'])
rig('Swing',['Lanterna.001','Lanterna'],(.512,2.46,.72))
for part in ['Fogo','FlameA','FlameB','Vapor','Wicks','ReelA','ReelB','Envelope','Flap']:
    rig('Motion.'+part,[part])
# Follow the actual slanted spine in the local frame of the book.
# Integrating fixed-length strips keeps the free edge from stretching.
from math import radians
from mathutils import Matrix
spine=Matrix.Rotation(radians(14),3,'Z')
center=Vector((3.305,-.737,.002))+spine@Vector((0,-.571,.942))
axes=spine@Matrix.Rotation(radians(34),3,'X')
# Stop the moving sheet just inside the thumbs on the outer margins.
strip_width=.26/12
def sheet_vertices(u):
    pts=[]
    for j in range(5):
        v=j/4
        lag=.10*(v-.6)*sin(pi*u)
        f=u+lag
        ease=f*f*(3-2*f)
        x,y=0,.034
        for i in range(13):
            if i:
                angle=radians(24)+ease*radians(132)+.74*sin(pi*f)*((i-.5)/12-.5)
                x+=strip_width*cos(angle)
                y+=strip_width*sin(angle)
            pts.append(center+axes@Vector((x,y,(v-.5)*.35)))
    return pts
mesh=bpy.data.meshes.new('Folha')
mesh.from_pydata(sheet_vertices(0),[],[(k,k+1,k+14,k+13) for k in range(52) if k%13<12])
sheet=bpy.data.objects.new('Folha',mesh)
scene.collection.objects.link(sheet)
sheet.parent=pivots['Story']
sheet.location=-sheet.parent.location
mesh.materials.append(bpy.data.materials['fff0cf'])
sheet.modifiers.new('Papel','SOLIDIFY').thickness=.004
sheet.shape_key_add(name='Repouso')
for i in range(1,21):
    key=sheet.shape_key_add(name='Virada %02d'%i)
    for pt,co in zip(key.data,sheet_vertices(i/20)):pt.co=co
    for df,value in [(-1,0),(0,1),(1,0)]:
        key.value=value
        key.keyframe_insert('value',frame=13+i+df)
for frame,hidden in [(1,True),(13,False),(33,True)]:
    sheet.hide_render=hidden
    sheet.hide_viewport=hidden
    sheet.keyframe_insert('hide_render',frame=frame)
    sheet.keyframe_insert('hide_viewport',frame=frame)

origin={n:p.location.copy() for n,p in pivots.items()}
def move(n,x=0,y=0,z=0,yaw=0,pitch=0,tilt=0,height=1):
    p=pivots[n]
    p.location=origin[n]+Vector((x,-z,y))
    p.rotation_euler=(pitch,-tilt,yaw)
    p.scale=(1,1,height)
    for prop in ['location','rotation_euler','scale']:p.keyframe_insert(data_path=prop)
def pulse(t,a,b,edge=.35):
    u=max(0,min(1,(t-a)/edge,(b-t)/edge))
    return u*u*(3-2*u)
lights=[objects[n].data for n in ('Brasas','Reflexo do fogo')]
power=[l.energy for l in lights]
for frame in range(1,146):
    scene.frame_set(frame)
    t=((frame-1)%144)/12
    phase=t*pi/6
    awake=pulse(t,1.35,8.5,.67)
    blink=max(pulse(t,a,a+.23,.09) for a in [3.06,5.58,7.62])
    move('Shih Tzu',y=-.072+.093*awake+.006*sin(phase*4),pitch=.195-.34*awake,
         tilt=awake*(.053+.135*sin(phase*3)),yaw=.24*awake)
    move('Blink',height=.095+.905*awake*(1-blink))
    for n,d in [('Ear.L',1),('Ear.R',-1)]:
        move(n,tilt=d*(.035*sin(phase*6)+.26*pulse(t,2.4,2.86,.22)))
    move('Breath',height=1+.041*sin(phase*4))
    move('Wag',yaw=(.06+awake*.52)*sin(phase*17),pitch=.1*cos(phase*17))
    greet=pulse(t,3.4,6.8,.57)
    move('Reading',y=.009*sin(phase*3),pitch=.034*sin(phase*4)-.21*greet,yaw=.36*greet-.27*pulse(t,8.5,10.8,.8))
    move('Look',height=1-.93*max(pulse(t,a,a+.22,.1) for a in [1.4,4.9,7.2,10.3]))
    move('Story',y=.003*sin(phase*3)+.004*greet,pitch=.055*greet)
    move('Spin',pitch=phase*2)
    move('Swing',tilt=.088*sin(phase*3))
    for i,n in enumerate(['Fogo','FlameA','FlameB','Wicks']):
        amp=.093*sin(phase*19+2*i)+.046*cos(phase*33+3*i)
        move('Motion.'+n,y=amp*.19 if i<3 else 0,height=1+amp)
    for l,w in zip(lights,power):
        l.energy=w*(1+.14*sin(phase*19)+.09*cos(phase*33))
        l.keyframe_insert(data_path='energy')
    move('Motion.Vapor',x=.014*sin(phase*6),y=.021*cos(phase*6),height=1+.11*cos(phase*6))
    for name in ['ReelA','ReelB']: move('Motion.'+name,tilt=phase*3)
    for name in ['Envelope','Flap']: move('Motion.'+name,y=.113*pulse(t,8.1,10,.59))
scene.frame_set(32)
scene.render.filepath='//renders/library-'
scene.render.film_transparent=False
scene.render.resolution_percentage=60
bpy.ops.wm.save_as_mainfile(filepath=str(D/'library-animated.blend'),compress=True)
if os.getenv('MOVIE'):
    # Preview a slow pointer sweep. Keep the editable scene camera at rest.
    camera=scene.camera
    focus=Vector((2,-2,1.31))
    elevation=atan2(7.62,8*2**.5)
    for frame in range(1,98):
        phase=2*pi*(frame-1)/96
        yaw=pi/4+radians(4)*sin(phase)
        pitch=elevation+radians(3.6)*sin(phase*2)
        eye=Vector((sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)))
        camera.location=focus+eye*13.64
        camera.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
        camera.keyframe_insert('location',frame=frame)
        camera.keyframe_insert('rotation_euler',frame=frame)
    scene.render.resolution_percentage=36
    scene.cycles.samples=3
    scene.cycles.max_bounces=2
    scene.render.filepath='/tmp/renan-v4-film/frame-'
    scene.frame_end=96
    bpy.ops.render.render(animation=True)
