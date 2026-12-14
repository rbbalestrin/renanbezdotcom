"""Check the animated Blender source before publishing its preview."""
import bpy
from mathutils.bvhtree import BVHTree

scene=bpy.context.scene
objects=scene.objects
for name in ['V60 • chaleira','V60 • jarra','V60 • coador','Leitor • camisa aberta','Livro • capa e páginas']:
    assert name in objects, name
assert 'Cafeteira' not in objects
assert not any(o.name.startswith('Leste • livros') for o in objects)

def matrix(name):
    return objects[name].matrix_world.copy()

def relative(parent,child):
    return matrix(parent).inverted() @ matrix(child)

def unchanged(a,b):
    return max(abs(v) for row in (a-b) for v in row)<1e-5

def surface(name):
    obj=objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=obj.data
    return BVHTree.FromPolygons([obj.matrix_world @ v.co for v in mesh.vertices],
                                [face.vertices[:] for face in mesh.polygons])

def check_grip(frame):
    hands=surface('Hand')
    # The local X axis separates the two hands, including the bevel faces.
    faces=objects['Hand'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons
    for name in ('Arm','Livro • capa e páginas'):
        sides={faces[i].center.x>0 for i,_ in hands.overlap(surface(name))}
        assert sides=={False,True}, (frame, name, 'lost contact')
    assert not hands.overlap(armrests), (frame, 'hand intersects armrest')
    if not objects['Folha'].hide_render:
        assert not hands.overlap(surface('Folha')), (frame, 'hand intersects turning page')

scene.frame_set(scene.frame_start)
armrests=surface("Poltrona • almofadas")
fixed={name:matrix(name) for name in ('Robô • Work','Feet','Arm','V60 • coador','V60 • jarra')}
hair=relative('Leitor • rosto','Leitor • cabelo')
glasses=relative('Leitor • rosto','Óculos e bigode')
grip=relative('Livro • capa e páginas','Hand')
key,head=matrix('Robô • chave'),matrix('Leitor • rosto')
turned=looked_up=False
for f in range(scene.frame_start,scene.frame_end+1):
    scene.frame_set(f)
    check_grip(f)
    for name,rest in fixed.items():
        assert unchanged(matrix(name),rest),(f,name)
    assert unchanged(relative('Leitor • rosto','Leitor • cabelo'),hair),f
    assert unchanged(relative('Leitor • rosto','Óculos e bigode'),glasses),f
    assert unchanged(relative('Livro • capa e páginas','Hand'),grip),f
    turned |= not unchanged(matrix('Robô • chave'),key)
    looked_up |= not unchanged(matrix('Leitor • rosto'),head)
assert turned and looked_up
print('Animation validated across',scene.frame_end-scene.frame_start+1,'frames')
