#!/usr/bin/env python3
"""Saved grayscale armory playtest prefab and a scene containing a single instance.

--write creates new assets. --check is read-only. --overwrite explicitly replaces only
this generator's new assets; no existing course, scene or shared material is edited.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import build_courses as kit
from stable_prefab_ids import stabilize

ROOT=kit.ROOT
PREFAB='Assets/Prefabs/Obstacles/LowerPalaceArmoryTrial.prefab'
SCENE='Assets/Scenes/LowerPalaceArmoryTrial.unity'
PLAN=json.loads((ROOT/'Docs/PawnRush/Armory/LOWER_PALACE_ARMORY_LAYOUT.json').read_text())
SCRIPT_PATHS={
 'ArmoryCourseContext':'Assets/Scripts/Gameplay/ImportedObstacles/ArmoryCourseContext.cs',
 'ArmoryCrateClearance':'Assets/Scripts/Gameplay/ImportedObstacles/ArmoryCrateClearance.cs',
 'ArmoryCourseTrial':'Assets/Scripts/RagdollLab/ArmoryCourseTrial.cs',
 'ArmorySpearFloor':'Assets/Scripts/Gameplay/ImportedObstacles/ArmorySpearFloor.cs',
 'ArmoryDullahan':'Assets/Scripts/Gameplay/ImportedObstacles/ArmoryDullahan.cs',
 'ArmoryCarryShield':'Assets/Scripts/Gameplay/ImportedObstacles/ArmoryCarryShield.cs',
 'ArmoryCrossbowGallery':'Assets/Scripts/Gameplay/ImportedObstacles/ArmoryCrossbowGallery.cs',
 'ArmoryWatcherGallery':'Assets/Scripts/Gameplay/ImportedObstacles/ArmoryWatcherGallery.cs'}
for name,path in SCRIPT_PATHS.items():kit.SCRIPT[name]=kit.guid(path)
MATERIALS={name:kit.material(name,(v,v,v)) for name,v in [('ArmoryTrialGray',.53),('ArmoryTrialDarkGray',.22),('ArmoryTrialLightGray',.78)]}
kit.MAT.update(MATERIALS)


def clean(s):return '\n'.join(line.rstrip() for line in s.splitlines())+'\n'
def refs(name,items):return '  '+name+':\n'+''.join('  - '+kit.ref(n)+'\n' for n in items)
def blocks(s):return {int(m[1]):part for part in re.split(r'(?=^--- !u!)',s,flags=re.M) if (m:=re.match(r'--- !u!\d+ &(\d+)',part))}

class Builder:
    def __init__(self):
        self.d=kit.Doc(7000000)
        self.root=self.d.go('Lower Palace Armory Trial - gray blockout')
        self.c=kit.Course.__new__(kit.Course);self.c.d=self.d
        self.context=self.d.script(self.root,'ArmoryCourseContext')
        self.d.script(self.root,'ObstacleContext')
        self.arch=self.group('Architecture - neutral gray only')
        self.path=self.group('Walkable shelves and fixed ramps')
        self.markers=self.group('Course anchors - spawn and recovery')
        self.hazards=self.group('Four obstacle groups - edit serialized settings')
    def group(self,name,parent=None,pos=(0,0,0),rot=(0,0,0,1)):
        return self.d.go(name,pos,rot,parent=parent or self.root)
    def box(self,parent,name,pos,size,mat='ArmoryTrialGray',solid=True,rot=(0,0,0,1),shape='Cube',unclimb=False):
        obj=self.c.cube(parent,name,pos,size,mat,solid,rot,shape)
        if solid and unclimb:self.d.script(obj,'NoClimbSurface')
        return obj
    def renderer(self,obj):return obj['comps'][2]
    def deck(self,name,x0,x1,z0,z1,h):
        return self.box(self.path,name,((x0+x1)/2,h-.4,(z0+z1)/2),(x1-x0,.8,z1-z0))
    def ramp(self,name,x0,x1,z,h0,h1):
        angle=math.atan2(h1-h0,x1-x0);thickness=.5
        return self.box(self.path,name,((x0+x1)/2+thickness*.5*math.sin(angle),(h0+h1)/2-thickness*.5*math.cos(angle),z),
            (math.hypot(x1-x0,h1-h0),thickness,12),rot=(0,0,math.sin(angle/2),math.cos(angle/2)))
    def floors(self):
        # Each corner owns its 12m square. Straight strips stop at the square's boundary.
        corners=[(58,12,0),(58,60,0),(102,60,3),(102,96,3),(58,96,6),(58,136,6),(102,136,6),(102,160,6),(80,160,6)]
        for x,z,h in corners:self.deck('Corner '+str(x)+' '+str(z),x-6,x+6,z-6,z+6,h)
        self.deck('Starting apron',71,89,6,18,0)
        self.deck('Entry to first shelf',64,71,6,18,0)
        for x,a,b,h in ((58,18,54,0),(102,66,90,3),(58,102,130,6),(102,142,154,6),(80,166,176,6)):
            self.deck('Shelf '+str(x)+' '+str(a),x-6,x+6,a,b,h)
        self.deck('Lower ramp approach',64,70,54,66,0)
        self.ramp('Fixed ramp 0m to 3m',70,88,60,0,3)
        self.deck('Lower ramp exit',88,96,54,66,3)
        self.deck('Upper ramp approach',90,96,90,102,3)
        self.ramp('Fixed ramp 3m to 6m',72,90,96,6,3)
        self.deck('Upper ramp exit',64,72,90,102,6)
        self.deck('Fixed armory cross hall',64,96,130,142,6)
        self.deck('Shield alcove floor',46,52,99,109,6)
        for side in (-1,1):
            x=80+side*8
            self.deck(f'Freight bay floor {side}',x-2,x+2,161.5,171.5,6)
        self.deck('Final safe connector',86,96,154,166,6)
        for i,z in enumerate((176.25,176.75,177.25,177.75)):
            self.deck('Exit shallow step '+str(i+1),74,86,z-.25,z+.25,6-(i+1)*.25)
        self.deck('Next stage entry strip',74,86,178,182,5)
        heights=(0,0,3,6,6,6);self.checkpoints=[]
        for entry,h in zip(PLAN['checkpoints'],heights):
            x,z=entry['xz']
            if entry['id']=='E': z=175  # Save completion beyond the freight shutter.
            point=self.group('Checkpoint '+entry['id'],self.markers,(x,h,z),kit.yaw(-90) if entry['id']=='S' else (0,0,0,1))
            self.checkpoints.append(point)
            # Extend the shelf sideways rather than stacking a second coplanar floor.
            if entry['id'] not in ('S','E'):
                if entry['id']!='C3':  # The shield alcove supplies this shoulder.
                    self.deck('Checkpoint '+entry['id']+' west shoulder',x-9,x-6,z-3,z+3,h)
                self.deck('Checkpoint '+entry['id']+' east shoulder',x+6,x+9,z-3,z+3,h)
            self.box(point,'Checkpoint floor line',(0,.015,0),(12,.03,.25),'ArmoryTrialLightGray',False)
        # Isolated dead-end waiting pockets never join into a parallel bypass.
        for i,(x0,x1,z0,z1,h) in enumerate(((46,52,20,24,0),(46,52,48,52,0),(108,114,79,83,3),(108,114,93,97,3),
            (47,52,112,117,6),(64,65.5,120,125,6),(92,96,138,142,6),(108,112,144,148,6))):
            self.deck('Isolated safe recess '+str(i+1),x0,x1,z0,z1,h)
        self.routes=[]
        for i,(x,z) in enumerate(PLAN['route_xz_m']):
            h=0 if i<=2 else 3 if i<=4 else 6
            if z==178:h=5
            self.routes.append(self.group('Route waypoint '+str(i),self.markers,(x,h,z)))
        self.entry=self.checkpoints[0];self.exit=self.group('Course exit',self.markers,(80,5,181))
    def stone_arch(self, parent, name, pos, radius, spring, depth, yaw=0):
        arch = self.group(name, parent, pos, kit.yaw(yaw))
        stone = 'ArmoryTrialLightGray'
        for side in (-1, 1):
            x = side * (radius + .8)
            self.box(arch, f'Pier {side}', (x, spring / 2, 0), (1.6, spring, depth), stone, False)
            self.box(arch, f'Pier base {side}', (x, .35, 0), (2, .7, depth + .5), stone, False)
            self.box(arch, f'Impost {side}', (x, spring, 0), (2.15, .6, depth + .5), stone, False)
        for i in range(13):
            a = math.pi * i / 12
            r = radius + .55
            tangential = r * math.pi / 12 + .08
            self.box(arch, f'Arch stone {i:02d}', (r * math.cos(a), spring + r * math.sin(a), 0),
                     (tangential, 1.45, depth), stone, False,
                     rot=(0, 0, math.sin((a-math.pi/2)/2), math.cos((a-math.pi/2)/2)))
        self.box(arch, 'Keystone', (0, spring + radius + .8, .25), (1.3, 1.7, depth + .55), stone, False)
        return arch

    def banner(self, parent, name, x, z, y, yaw=0):
        banner = self.group(name, parent, (x,y,z), kit.yaw(yaw))
        self.box(banner, 'Hanging cloth', (0,-2,0), (2.8,4.4,.16), 'ArmoryTrialDarkGray', False)
        self.box(banner, 'Suspension bar', (0,.2,0), (3.7,.19,.28), 'ArmoryTrialGray', False)
        self.box(banner, 'Crown base', (0,-2.36,-.13), (1.38,.23,.12), 'ArmoryTrialLightGray', False)
        for i,h in enumerate((.57,.93,.57)):
            self.box(banner, f'Crown point {i}', ((i-1)*.49,-2.23+h/2,-.13), (.39,h,.12),
                     'ArmoryTrialLightGray', False)

    def rack(self, parent, name, pos, contents, yaw=0):
        rack = self.group(name, parent, pos, kit.yaw(yaw))
        wood = 'ArmoryTrialDarkGray'
        self.box(rack, 'Plinth', (0,.32,0), (7.8,.64,2.35), wood, False)
        for side in (-1,1):
            self.box(rack, f'Upright {side}', (side*3.65,3,0), (.48,6,1.85), wood, False)
        for level in (2.25,4.5):
            self.box(rack, f'Crosspiece {level}', (0,level,.6), (7.6,.29,.37), wood, False)
        for i in range(5):
            x = (i-2)*1.35
            if contents == 'shields':
                self.box(rack, f'Round shield {i}', (x,2.1,-.4), (1.18,.25,1.18),
                         'ArmoryTrialGray', False, shape='Cylinder', rot=(.70710678,0,0,.70710678))
                self.box(rack, f'Shield boss {i}', (x,2.1,-.56), (.34,.23,.34),
                         'ArmoryTrialLightGray', False, shape='Sphere')
            else:
                self.box(rack, f'Weapon staff {i}', (x,2.9,-.4), (.14,4.4,.14), 'ArmoryTrialGray', False)
                self.box(rack, f'Spear head {i}', (x,5.2,-.4), (.46,.46,.17),
                         'ArmoryTrialLightGray', False, rot=(0,0,.38268343,.92387953))

    def crate(self, parent, name, pos, size):
        crate = self.group(name, parent, pos)
        w,h,d = size
        self.box(crate, 'Chest body', (0,h/2,0), size, 'ArmoryTrialGray', False)
        self.box(crate, 'Chest lid', (0,h+.13,0), (w+.16,.26,d+.16), 'ArmoryTrialDarkGray', False)
        for side in (-1,1):
            self.box(crate, f'Lid strap {side}', (side*w*.32,h+.29,0), (.16,.09,d+.24),
                     'ArmoryTrialLightGray', False)
        self.box(crate, 'Royal inspection plate', (0,h*.7,-d/2-.055), (.57,.39,.11),
                 'ArmoryTrialLightGray', False)
        return crate

    def architecture(self):
        self.box(self.arch, 'Distant storage floor', (80,-12,90), (160,1,180), 'ArmoryTrialDarkGray', False)
        self.box(self.arch, 'South wall', (80,6,0), (160,36,1), unclimb=True)
        for x in (37,123):
            self.box(self.arch, f'North doorway return {x}', (x,6,180), (74,36,1), unclimb=True)
        self.box(self.arch, 'North arch header', (80,18,180), (12,14,1), unclimb=True)

        shell = self.group('Stone hall and window bays', self.arch)
        for x, yaw in ((0,90),(160,-90)):
            self.box(shell, f'Side wall lower {x}', (x,-5,90), (1.3,14,180), unclimb=True)
            self.box(shell, f'Side wall upper {x}', (x,22,90), (1.3,4,180), unclimb=True)
            for z in range(10,180,20):
                self.box(shell, f'Stone pilaster {x} {z}', (x,7,z), (2.6,34,9), unclimb=True)
                self.stone_arch(shell, f'Tall window {x} {z}', (x,2,z+10), 3.9, 10.8, 1.25, yaw)
                self.box(shell, f'Window sill {x} {z}', (x,2,z+10), (2.1,.5,10.6),
                         'ArmoryTrialLightGray', False)
                self.box(shell, f'Window mullion {x} {z}', (x,8,z+10), (.45,11,.36),
                         'ArmoryTrialLightGray', False)
                self.box(shell, f'Window lintel infill {x} {z}', (x,18.5,z+10), (1.2,3,11),
                         'ArmoryTrialLightGray', False)
        for z in (16,45,74,103,132,162):
            self.box(shell, f'High timber tie {z}', (80,22,z), (157,1.25,1.35),
                     'ArmoryTrialDarkGray', False)

        storage = self.group('Central lower armoury stores', self.arch)
        for row,z in enumerate((32,47,70,85,108,132,147)):
            for j,x in enumerate((73,82,88)):
                self.rack(storage, f'Store rack {row} {j}', (x,-11.5,z),
                          'shields' if (row+j)%2 else 'spears', 90)
            self.crate(storage, f'Sealed inventory chest {row}', (78,-11.5,z+5), (2.8,1.6,2.2))
            if row in (0,3,6):
                self.crate(storage, f'Stacked inventory chest {row}', (78,-9.6,z+5), (2.4,1.35,2))
        for x,z,h in ((58,12,0),(58,60,0),(102,60,3),(102,96,3),(58,96,6),
                      (58,136,6),(102,136,6),(102,160,6),(80,160,6)):
            self.box(storage, f'Balcony support {x} {z}', (x,(h-12)/2,z), (3,h+12,3),
                     'ArmoryTrialDarkGray', False)

        intake = self.group('01 Art - delivery and inventory', self.arch)
        self.stone_arch(intake, 'Goods intake arch', (72,0,12), 6.3, 6, 1.9, 90)
        for i,z in enumerate((25,39,51)):
            self.crate(intake, f'Inspection chest {i}', (68,-1.1,z), (3.6,2.1,2.8))
        for i,z in enumerate((28,42)):
            self.rack(intake, f'Long weapon inspection stand {i}', (46,-1.25,z), 'spears', 90)

        repair = self.group('02 Art - heavy armour workshop', self.arch)
        for i,(x,z) in enumerate(((88,73),(114,84),(89,89))):
            self.box(repair, f'Armour workbench {i}', (x,4.2,z), (4.2,2.4,2.3), 'ArmoryTrialDarkGray', False)
            self.box(repair, f'Workbench metal top {i}', (x,5.48,z), (4.5,.2,2.6), 'ArmoryTrialLightGray', False)
        for i,x in enumerate((90,114)):
            self.box(repair, f'Overhead lifting track {i}', (x,16,82), (1,1,23), 'ArmoryTrialDarkGray', False)
            self.box(repair, f'Hoist block {i}', (x,14.6,80), (2.4,1.2,1.7), 'ArmoryTrialGray', False)
            self.box(repair, f'Hanging lift chain {i}', (x,12.4,80), (.25,3.2,.25), 'ArmoryTrialLightGray', False)

        trial = self.group('03 Art - proof range and shield stock', self.arch)
        for i,z in enumerate((112,118,124)):
            self.box(trial, f'Butt stand {i}', (69,6.5,z), (.63,1.4,1.05), 'ArmoryTrialDarkGray', False)
            self.box(trial, f'Proof target {i}', (68.6,8,z), (2.45,.31,2.45),
                     'ArmoryTrialLightGray', False, shape='Cylinder', rot=(0,0,.70710678,.70710678))
            self.box(trial, f'Target boss {i}', (68.39,8,z), (.67,.17,.67),
                     'ArmoryTrialDarkGray', False, shape='Cylinder', rot=(0,0,.70710678,.70710678))
        for z in (130.15,141.85):
            self.box(trial, f'Cross hall guard rail {z}', (80,6.8,z), (32,1.6,.3),
                     'ArmoryTrialDarkGray', True, unclimb=True)

        gallery = self.group('04 Art - royal guard display', self.arch)
        self.stone_arch(gallery, 'Guard issue arch', (102,6,153), 6.2, 6.3, 1.6)
        self.stone_arch(gallery, 'Procession exit arch', (80,6,174), 6.1, 6.2, 2.25)
        for x in (71,89):
            self.banner(gallery, f'Royal banner {x}', x,174,15)
        for x,z in ((113,156),(111,162),(67,163),(68,170)):
            self.rack(gallery, f'Guard shield rack {x} {z}', (x,4,z), 'shields', 90)

    def freight_exit(self):
        hall = self.group('05 Clear the armory freight', self.hazards, (80,6,166))
        stone, iron = 'ArmoryTrialLightGray', 'ArmoryTrialDarkGray'
        for side in (-1,1):
            self.box(hall, f'Freight side wall {side}', (side*10,3.4,.5),
                     (.65,6.8,11), stone, True, unclimb=True)
            # Close the side alcoves at the entrance and where the exit narrows again.
            for z in (-4.5,5.35):
                self.box(hall, f'Freight aisle return {side} {z}', (side*8,3.4,z),
                         (4.1,6.8,.5), stone, True, unclimb=True)
        self.box(hall, 'Freight passage ceiling', (0,6.8,.5), (20.6,.7,11), stone, True, unclimb=True)
        shutter = self.group('Freight exit shutter', hall, (0,0,5.1))
        self.box(shutter, 'Full width cargo shutter', (0,3.26,0),
                 (12.05,6.6,.62), iron, True, unclimb=True)
        for x in (-4,-2,0,2,4):
            self.box(shutter, f'Shutter rib {x}', (x,3.25,-.37), (.26,6.4,.12), stone, False)
        self.box(shutter, 'Bottom shutter beam', (0,.6,-.43), (12,.3,.2), stone, False)

        crates, bays = [], []
        for i,(x,z) in enumerate(((-2.4,-2),(2.4,-2),(-2.4,1.2),(2.4,1.2))):
            load = self.crate(hall, f'Movable armory crate {i+1}', (x,0,z), (3.15,1.85,2.4))
            crates.append(self.d.box(load,(3.28,2.16,2.52),(0,1.08,0)))
        for i,(x,z) in enumerate(((-7.8,-2.45),(7.8,-2.45),(-7.8,1.65),(7.8,1.65))):
            bay = self.group(f'Crate bay {i+1}', hall, (x,.18,z))
            bays.append(bay['tr'])
            self.box(bay, 'Receiving pallet', (0,-.096,0), (3.65,.18,3.12), iron, False)
            for edge in (-1,1):
                self.box(bay, f'Bay side marking {edge}', (edge*1.74,-.015,0), (.13,.03,3.13), stone, False)
                self.box(bay, f'Bay end marking {edge}', (0,-.015,edge*1.5), (3.46,.03,.13), stone, False)
            self.box(bay, 'Unload approach line', (-math.copysign(2.35,x),-.163,0),
                     (.72,.03,2.75), stone, False)
        self.clearance = self.d.script(hall, 'ArmoryCrateClearance',
            kit.fields(context=kit.ref(self.context), shutter=kit.ref(shutter['go']),
                       pickupReach=3, unloadReach=2, carrySpeedScale=.55)
            + refs('crates',crates) + refs('bays',bays))

    def spear_floor(self):
        group=self.group('01 Random spear floor',self.hazards,(58,0,24));zone=self.d.box(group,(12,3,24),(0,1.3,12),True)
        spears=[];tiles=[]
        for row in range(6):
            for col in range(4):
                x=-4.5+col*3;z=2+row*4
                tile=self.box(group,'Spear warning tile '+str(row)+' '+str(col),(x,.022,z),(2.85,.044,3.85),'ArmoryTrialDarkGray',False)
                tiles.append(self.renderer(tile))
                spear=self.group('Rising spear '+str(row)+' '+str(col),group,(x,-1.4,z));spears.append(spear['tr'])
                self.box(spear,'Spear shaft',(0,.7,0),(.13,1.4,.13),'ArmoryTrialLightGray',False)
                self.box(spear,'Spear point',(0,1.17,0),(.22,.3,.22),'ArmoryTrialLightGray',False,rot=(0,0,.38268343,.92387953))
        self.d.script(group,'ArmorySpearFloor',kit.fields(context=kit.ref(self.context),zone=kit.ref(zone),warningSeconds=2,raisedSeconds=1.1,restSeconds=1.5,spearHeight=1.4,stunSeconds=.6)+refs('spears',spears)+refs('warningTiles',tiles))
    def armour(self,parent,name,pos):
        g=self.group(name,parent,pos)
        self.box(g,'Armour stand',(0,.2,0),(3,.4,3),'ArmoryTrialDarkGray',True,unclimb=True)
        self.box(g,'Headless breastplate',(0,2.6,0),(3,3,1.3),'ArmoryTrialLightGray',True,unclimb=True)
        self.box(g,'Hollow neck ring',(0,4.3,0),(1,.2,1),'ArmoryTrialDarkGray',False,shape='Cylinder')
        for side in (-1,1):
            self.box(g,'Shoulder '+str(side),(side*2,3.5,0),(1.4,1.2,1.7),solid=True,unclimb=True)
            self.box(g,'Leg '+str(side),(side*.8,1,0),(.7,1.8,.8),solid=True,unclimb=True)
        return g
    def dullahan_armour(self,parent,pos,yaw):
        g=self.group('Dullahan armour - no head',parent,pos,kit.yaw(yaw))
        self.box(g,'Dullahan display plinth',(0,-.25,0),(5.8,.5,5.8),'ArmoryTrialDarkGray',True,unclimb=True)
        self.box(g,'Dullahan waist',(0,4.8,0),(3.2,1.1,1.8),'ArmoryTrialDarkGray',True,unclimb=True)
        self.box(g,'Dullahan breastplate',(0,6.7,0),(3.7,3,2),'ArmoryTrialLightGray',True,unclimb=True)
        self.box(g,'Dullahan chest crest',(0,6.9,1.1),(1.2,1.7,.3),'ArmoryTrialGray',False)
        self.box(g,'Dullahan back mantle',(0,6.1,-1.2),(4.2,4,.3),'ArmoryTrialDarkGray',False)
        # Four rim segments leave a real hollow neck opening instead of a helmet.
        for x,z,w,d in ((-.72,0,.28,1.6),(.72,0,.28,1.6),(0,-.72,1.2,.28),(0,.72,1.2,.28)):
            self.box(g,'Dullahan open neck rim '+str(x)+' '+str(z),(x,8.45,z),(w,.45,d),'ArmoryTrialLightGray',False)
        for side in (-1,1):
            self.box(g,'Dullahan pauldron '+str(side),(side*2.35,7.6,0),(1.8,1.5,2.4),'ArmoryTrialGray',True,unclimb=True)
            self.box(g,'Dullahan upper arm '+str(side),(side*2.3,6.3,.35),(1,1.9,1.1),'ArmoryTrialLightGray',False)
            self.box(g,'Dullahan elbow '+str(side),(side*2.25,5.35,.65),(1.2,.8,1.3),'ArmoryTrialDarkGray',False)
            self.box(g,'Dullahan forearm '+str(side),(side*2.2,4.55,1),(1.1,1.4,1.3),'ArmoryTrialLightGray',False)
            self.box(g,'Dullahan gauntlet '+str(side),(side*2.1,3.75,1.35),(1.3,.8,1.4),'ArmoryTrialGray',False)
            self.box(g,'Dullahan thigh plate '+str(side),(side*.95,3.65,0),(1.35,1.7,1.5),'ArmoryTrialLightGray',True,unclimb=True)
            self.box(g,'Dullahan knee guard '+str(side),(side*1.05,2.65,.45),(1.6,.9,1.8),'ArmoryTrialGray',False)
            self.box(g,'Dullahan shin plate '+str(side),(side*1.05,1.55,.05),(1.15,1.6,1.45),'ArmoryTrialLightGray',True,unclimb=True)
            self.box(g,'Dullahan armoured boot '+str(side),(side*1.05,.4,.55),(1.55,.8,2.6),'ArmoryTrialDarkGray',True,unclimb=True)
        return g
    def dullahans(self):
        for i,(z,x,axe) in enumerate(((74,91,False),(87,113,True))):
            group=self.group(('02b Axe' if axe else '02a Mace')+' Dullahan',self.hazards,(102,3,z))
            self.dullahan_armour(group,(x-102,0,0),-90 if axe else 90)
            pivot=self.group('Weapon pivot - animated',group,(x-102,1.2,0))
            self.box(pivot,'Weapon handle',(0,8,0),(.35,16,.35),'ArmoryTrialDarkGray',False)
            if axe:self.box(pivot,'Wide axe blade',(0,16,0),(3,3,.5),'ArmoryTrialLightGray',False)
            else:
                self.box(pivot,'Flanged mace head',(0,16,0),(2.6,2.6,2.6),'ArmoryTrialGray',False,shape='Sphere')
                self.box(pivot,'Mace flanges X',(0,16,0),(3,3,.35),'ArmoryTrialLightGray',False)
                self.box(pivot,'Mace flanges Z',(0,16,0),(.35,3,3),'ArmoryTrialLightGray',False)
            self.box(pivot,'Weapon guard',(0,2,0),(2.2,.3,.5),'ArmoryTrialLightGray',False)
            area=self.d.box(group,(12,3,12 if axe else 3),(0,1.5,0),True)
            warning_parts=[]
            if axe:
                visual=self.box(group,'Strike warning base',(0,.045,0),(.02,.025,.02),'ArmoryTrialDarkGray',False)
                for segment in range(12):
                    centre_x=-5.5+segment;distance=11-centre_x
                    half_z=min(distance*math.tan(math.radians(40)),math.sqrt(max(0,18*18-distance*distance)),6)
                    part=self.box(group,'Axe sector warning '+str(segment),(centre_x,.045,0),(.99,.025,half_z*2),'ArmoryTrialDarkGray',False)
                    warning_parts.append(self.renderer(part))
            else:
                visual=self.box(group,'Strike warning',(0,.045,0),(12,.025,3),'ArmoryTrialDarkGray',False)
                warning_parts.append(self.renderer(visual))
            self.d.script(group,'ArmoryDullahan',kit.fields(context=kit.ref(self.context),weaponPivot=kit.ref(pivot['tr']),strikeArea=kit.ref(area),warningVisual=kit.ref(self.renderer(visual)),axe=1 if axe else 0,phaseOffset=1.75 if axe else 0,windupSeconds=1.1,strikeSeconds=.25,holdSeconds=.55,recoverySeconds=.8,restSeconds=.8,pushSpeed=6,upwardSpeed=3,stunSeconds=.8,attackReach=18)+refs('warningParts',warning_parts))
    def crossbows(self):
        group = self.group('03 Carry shield crossbow gallery', self.hazards, (58,6,108))
        zone = self.d.box(group,(12,7.25,20),(0,3.375,10),True)
        allowed = self.d.box(group,(30,18,34),(-2,3,8),True)
        rack = self.group('Shield rack - west alcove', group, (-9.4,0,-4))
        self.box(rack,'Rack back',(-1.35,1.85,0),(.35,3.7,9.35),'ArmoryTrialDarkGray',True,unclimb=True)
        self.box(rack,'Lower shield ledge',(0,.42,0),(2.4,.20,9.2),'ArmoryTrialGray',True)
        self.box(rack,'Rack header',(-.49,3.1,0),(1.9,.35,9.2),'ArmoryTrialLightGray',False)
        for i,z in enumerate((-3.1,0,3.1)):
            self.box(rack,f'Shield hanging hook {i}',(-.65,2.43,z),(1.12,.21,.25),'ArmoryTrialLightGray',False)
            spawn = self.group(f'Shield supply spawn {i}', rack, (0,1.57,z), kit.yaw(90))
            shield = self.group(f'Carry shield {i}', rack, (0,1.57,z), kit.yaw(90))
            rb = self.d.rigidbody(shield,False,2)
            self.box(shield,'Shield plate',(0,0,0),(1.8,2.1,.2),'ArmoryTrialLightGray',True)
            self.box(shield,'Shield grip',(0,0,-.2),(.3,.7,.25),'ArmoryTrialDarkGray',False)
            self.d.script(shield,'ArmoryCarryShield',kit.fields(context=kit.ref(self.context),body=kit.ref(rb),
                spawnPoint=kit.ref(spawn['tr']),allowedArea=kit.ref(allowed),recoverySeconds=3,abandonedSeconds=12,lostBelowSpawn=8))
        for z in (-8.8,.85):
            self.box(group,f'Shield alcove end rail {z}',(-9,1,z),(5.4,2,.27),
                     'ArmoryTrialDarkGray',True,unclimb=True)

        emitters, projectiles, aim_lines = [], [], []
        for i,(x,z,yaw) in enumerate(((-8,4,90),(-8,10,90),(-8,16,90),
                                    (8,4,-90),(8,10,-90),(8,16,-90),(-4,21,180),(0,21,180),(4,21,180))):
            emitter = self.group(f'Crossbow emitter {i}',group,(x,3.5+i%3*.25,z),kit.yaw(yaw))
            emitters.append(emitter['tr'])
            self.box(emitter,'Crossbow stock',(0,0,-.84),(.46,.42,2.7),'ArmoryTrialDarkGray',False)
            self.box(emitter,'Bolt guide',(0,.21,-.46),(.19,.16,1.6),'ArmoryTrialLightGray',False)
            for side in (-1,1):
                self.box(emitter,f'Crossbow inner limb {side}',(side*.65,0,-.26),(1.45,.26,.26),
                         'ArmoryTrialDarkGray',False,kit.yaw(side*-17))
                self.box(emitter,f'Crossbow outer limb {side}',(side*1.43,0,-.49),(.49,.22,.23),
                         'ArmoryTrialDarkGray',False,kit.yaw(side*-44))
                self.box(emitter,f'Crossbow cord {side}',(side*.72,.11,-.72),(1.55,.05,.065),
                         'ArmoryTrialLightGray',False,kit.yaw(side*20))
            for j in range(12):
                angle = j * math.tau / 12
                self.box(emitter,f'Levitation ring {j}',(2.05*math.sin(angle),-.67,2.05*math.cos(angle)-.5),
                         (.81,.045,.12),'ArmoryTrialLightGray',False,kit.yaw(math.degrees(angle)))
            aim_lines.append(self.box(group,f'Aim warning line {i}',(0,-50,0),(.06,.06,1),
                             'ArmoryTrialLightGray',False)['tr'])
        for i in range(27):
            projectiles.append(self.box(group,f'Pooled arrow {i}',(0,-50,0),(.1,.1,1),
                               'ArmoryTrialDarkGray',False)['tr'])
        for x,z in ((-5.3,8),(5.3,14)):
            self.box(group,f'Fixed turning cover {x}',(x,1.4,z),(1.25,2.8,3),
                     'ArmoryTrialDarkGray',True,unclimb=True)
        self.d.script(group,'ArmoryCrossbowGallery',kit.fields(context=kit.ref(self.context),zone=kit.ref(zone),
            volleySeconds=2.8,telegraphSeconds=1,arrowSpeed=18,hitSpeed=5,stun=.6,hitCooldown=1,
            hoverDrift=2.6,hoverBob=.8,hoverPeriod=6,hoverSpeed=4)
            +refs('emitters',emitters)+refs('projectileVisuals',projectiles)+refs('aimLines',aim_lines))

    def watchers(self):
        group=self.group('04 Watching armour gallery',self.hazards,(102,6,138))
        zone=self.d.box(group,(12,4,12),(0,2,6),True);watchers=[];eyes=[];fans=[]
        for i,(x,z,yaw) in enumerate(((-10,2,90),(10,11,-90))):
            watcher=self.group('Watcher gaze pivot '+str(i),group,(x,0,z),kit.yaw(yaw));watchers.append(watcher['tr'])
            self.armour(watcher,'Watching armour', (0,0,0))
            self.box(watcher,'Watcher helmet',(0,4.8,0),(1.7,1.7,1.5),'ArmoryTrialLightGray',True,unclimb=True)
            eye=self.box(watcher,'Watcher eye slit',(0,4.8,.8),(1.3,.25,.1),'ArmoryTrialDarkGray',False);eyes.append(self.renderer(eye))
            fan=self.group('Clipped sight cone '+str(i),group);fans.append(fan['tr'])
            # Narrow slices approximate the horizontal cone, clipped to the gallery and its range.
            for segment in range(12):
                centre_x=-5.5+segment;distance=abs(centre_x-x)+.5
                half_z=min(distance*math.tan(math.radians(40)),math.sqrt(max(0,18*18-distance*distance)))
                lo=max(0,z-half_z);hi=min(12,z+half_z)
                if hi>lo:self.box(fan,'Sight cone slice '+str(segment),(centre_x,.035,(lo+hi)/2),(.99,.025,hi-lo),'ArmoryTrialLightGray',False)
        for x,z in ((-5,2),(4,8)):
            self.box(group,'Sight blocking display '+str(x),(x,1.75,z),(2,3.5,2),'ArmoryTrialDarkGray',True,unclimb=True)
        self.d.script(group,'ArmoryWatcherGallery',kit.fields(context=kit.ref(self.context),zone=kit.ref(zone),lookSeconds=2,lookAwaySeconds=3.8,turnSeconds=.8,warningSeconds=1.2,range=18,viewAngle=80,hitSpeed=5,stun=1,hitCooldown=2)+refs('watchers',watchers)+refs('eyes',eyes)+refs('sightFans',fans))
    def save(self):
        self.floors();self.architecture();self.spear_floor();self.dullahans();self.crossbows();self.watchers();self.freight_exit()
        course=self.d.script(self.root,'CourseModule',kit.fields(courseId='"2-3-TRIAL"',displayName='"아랫궁 왕실 무구실 · 단색 플레이 검증"',entry=kit.ref(self.entry['tr']),exit=kit.ref(self.exit['tr']),minigameSlot='{fileID: 0}',targetSeconds=269,laneWidth=12)+refs('checkpoints',[x['tr'] for x in self.checkpoints])+refs('route',[x['tr'] for x in self.routes])+'  placementBounds:\n    m_Center: {x: 80, y: 0, z: 90}\n    m_Extent: {x: 81, y: 30, z: 93}\n')
        self.d.script(self.root,'ArmoryCourseTrial',kit.fields(pawnPrefab='{fileID: 7684884123511159585, guid: fe69acb7e49fea745aa289c4d39f3e62, type: 3}',tuning='{fileID: 11400000, guid: f387368cafccca042ac935642cf094be, type: 2}',course=kit.ref(course),context=kit.ref(self.context),crateClearance=kit.ref(self.clearance)))
        text,ids=stabilize(clean(self.d.render(scene=False)));self.root_id=ids[self.root['tr']]
        return text

def scene(root_id):
    source=(ROOT/'Assets/Scenes/GiantChessCourse.unity').read_text();data=blocks(source)
    keep=set();roots=[]
    for k,b in data.items():
        if b.startswith(('--- !u!29 ','--- !u!104 ','--- !u!157 ','--- !u!196 ')):keep.add(k)
        if b.startswith('--- !u!1 ') and any('  m_Name: '+n+'\n' in b for n in ('Sun','Main Camera')):
            keep.add(k);components=list(map(int,re.findall(r'component: \{fileID: (\d+)',b)));keep.update(components)
            roots.extend(c for c in components if data[c].startswith('--- !u!4 '))
    kept=''.join(b for k,b in data.items() if k in keep)
    # Neutral scene lighting makes every blockout structure read as gray.
    for field in ('m_AmbientSkyColor','m_AmbientEquatorColor','m_AmbientGroundColor'):
        kept=re.sub(r'  '+field+r': .*', '  '+field+': {r: 0.55, g: 0.55, b: 0.55, a: 1}',kept)
    kept=re.sub(r'  m_AmbientMode: .*','  m_AmbientMode: 3',kept)
    kept=re.sub(r'  m_SkyboxMaterial: .*','  m_SkyboxMaterial: {fileID: 0}',kept)
    kept=re.sub(r'  m_BackGroundColor: .*','  m_BackGroundColor: {r: 0.3, g: 0.3, b: 0.3, a: 1}',kept)
    kept=re.sub(r'  m_ClearFlags: .*','  m_ClearFlags: 2',kept)

    prefab_guid=kit.guid(PREFAB)
    instance=f'''--- !u!1001 &960000
PrefabInstance:
  m_ObjectHideFlags: 0
  serializedVersion: 2
  m_Modification:
    serializedVersion: 3
    m_TransformParent: {{fileID: 0}}
    m_Modifications: []
    m_RemovedComponents: []
    m_RemovedGameObjects: []
    m_AddedGameObjects: []
    m_AddedComponents: []
  m_SourcePrefab: {{fileID: 100100000, guid: {prefab_guid}, type: 3}}
--- !u!4 &960001 stripped
Transform:
  m_CorrespondingSourceObject: {{fileID: {root_id}, guid: {prefab_guid}, type: 3}}
  m_PrefabInstance: {{fileID: 960000}}
  m_PrefabAsset: {{fileID: 0}}
--- !u!1660057539 &9223372036854775807
SceneRoots:
  m_ObjectHideFlags: 0
  m_Roots:
  - {{fileID: 960001}}
'''+''.join('  - '+kit.ref(t)+'\n' for t in roots)
    return clean(kit.HEAD+kept+instance)

def main():
    parser=argparse.ArgumentParser(description=__doc__);mode=parser.add_mutually_exclusive_group(required=True)
    for flag in ('write','check','overwrite'):mode.add_argument('--'+flag,action='store_true')
    args=parser.parse_args();builder=Builder();prefab=builder.save()
    outputs={PREFAB:prefab,SCENE:scene(builder.root_id)}
    for name in MATERIALS:
        path=f'{kit.BASE}/Materials/{name}.mat';outputs[path]=kit.outputs[path]
    if args.check:
        stale=[p for p,s in outputs.items() if not (ROOT/p).exists() or (ROOT/p).read_text()!=s]
        if stale:raise SystemExit('Armory output differs: '+', '.join(stale))
        print('Armory prefab, scene and three neutral materials match the generator.');return
    if args.write and any((ROOT/p).exists() for p in (PREFAB,SCENE)):
        raise SystemExit('Armory assets already exist; use --check or --overwrite intentionally.')
    for p,s in outputs.items():
        (ROOT/p).parent.mkdir(parents=True,exist_ok=True);(ROOT/p).write_text(s)
    subprocess.run([sys.executable,'Tools/Generators/mkmeta.py',*outputs],cwd=ROOT,check=True)
    print('Saved grayscale armory prefab and single-instance playtest scene.')
if __name__=='__main__':main()
