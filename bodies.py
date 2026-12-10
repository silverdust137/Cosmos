"""Member A: celestial bodies, scene editor, camera and drawing."""
import math
import random
from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *

# mass, radius, RGB, resistance, axial spin speed, ring, tilt
presets = {
    'Star': (1800, 19, (1,.75,.16), 9, 22, False, 8),
    'Rocky planet': (12, 7, (.23,.52,.9), 12, 55, False, 18),
    'Gas planet': (65, 12, (.82,.56,.31), 5, 70, True, 24),
    'Moon': (1, 3.5, (.65,.68,.72), 1.8, 30, False, 5),
    'Asteroid': (.3, 2.5, (.5,.39,.29), 1.2, 85, False, 40),
    'Black hole': (2600, 12, (.025,.025,.035), 100, 0, False, 12),
    'Comet': (.2, 2.5, (.65,.85,.98), .5, 28, False, 15),
    'Neutron star': (700, 5, (.7,.85,1), 20, 150, False, 0),
}


def captureRadius(mass):
    return max(3, min(55, 3 + mass * .004))


def newState():
    rng = random.Random(423)
    stars = [(rng.uniform(-1300,1300), rng.uniform(-1300,1300),
              rng.uniform(-1000,1000), rng.uniform(.25,.85)) for _ in range(650)]
    return {'bodies': [], 'nextId': 1, 'selected': None, 'trails': {},
            'particles': [], 'packets': [], 'flashes': [], 'log': [],
            'counts': {'collision':0,'merger':0,'impact':0,'disruption':0,'capture':0,'supernova':0},
            'paused': True, 'speed': 1, 'gravity': True, 'G': 80., 'time': 0.,
            'trailClock': 0., 'showTrails': True, 'showVelocity': False,
            'showAcceleration': False, 'showForce': False, 'showPrediction': False,
            'prediction': [], 'predictionClock': 0., 'showGrid': True,
            'cameraAngle': -55., 'cameraElevation': 32., 'cameraDistance': 390., 'follow': False,
            'starfield': stars, 'editor': 0, 'menu': False, 'help': True,
            'beltRadius': 150., 'experiment': 'Sandbox', 'trial': None,
            'reports': {}, 'sunId': None, 'eclipse': '', 'eclipseMarker': None, 'targetId': None,
            'slingshot': None, 'notice': '', 'noticeUntil': 0.}


def message(s, text):
    s['log'].append(f"{s['time']:.2f}: {text}")
    del s['log'][:-8]
    print(text)


def getBody(s, bodyId):
    for b in s['bodies']:
        if b['id'] == bodyId:
            return b
    return None


def getSelectedBody(s):
    return getBody(s, s['selected'])


def createBody(s, kind, x=0, y=0, z=0, mass=None, radius=None, velocity=(0,0,0), select=True):
    if len(s['bodies']) >= 40:
        message(s, 'Body limit reached (40).')
        return None
    m,r,color,resistance,spin,ring,tilt = presets[kind]
    m = max(.05, min(100000., m if mass is None else mass))
    r = max(.5, min(70., r if radius is None else radius))
    if kind == 'Black hole':
        r = captureRadius(m)
    b = {'id':s['nextId'], 'kind':kind, 'x':float(x),'y':float(y),'z':float(z),
         'vx':float(velocity[0]),'vy':float(velocity[1]),'vz':float(velocity[2]),
         'ax':0.,'ay':0.,'az':0.,'mass':m,'radius':r,'color':color,
         'resistance':resistance,'spinAngle':0.,'spinSpeed':spin,'tilt':tilt,'hasRing':ring,
         'captureRadius':captureRadius(m) if kind=='Black hole' else 0.,
         'stretch':1., 'stretchDir':(1,0,0), 'heat':0., 'status':'Active', 'diskAngle':0., 'diskEnergy':0.}
    s['nextId'] += 1
    s['bodies'].append(b)
    s['trails'][b['id']] = []
    if select:
        s['selected'] = b['id']
    return b


def addAtFreePosition(s, kind):
    # Deterministic search avoids spawning directly inside another body.
    for i in range(80):
        a = i * 2.4
        r = 48 + 14 * (i//6)
        x,y = r*math.cos(a),r*math.sin(a)
        if all(math.sqrt((x-b['x'])**2+(y-b['y'])**2+b['z']**2) > b['radius']+presets[kind][1]+5 for b in s['bodies']):
            b = createBody(s,kind,x,y,0)
            if b:
                message(s, f"Created {kind} #{b['id']}")
            return b
    message(s,'No free spawn position. Move or delete a body.')
    return None


def removeBody(s, b):
    if b not in s['bodies']:
        return
    s['bodies'].remove(b)
    s['trails'].pop(b['id'],None)
    if s['selected'] == b['id']:
        s['selected'] = s['bodies'][0]['id'] if s['bodies'] else None
        if s['selected'] is None:
            s['follow'] = False
    if s['targetId'] == b['id']:
        s['targetId'] = None
    s['prediction'] = []


def deleteSelected(s):
    b = getSelectedBody(s)
    if b:
        if s['trial'] and s['trial']['bodyId']==b['id']:
            s['trial']['outcome']='Deleted by user'
            t=s['trial']; s['reports'][t['label']]={'closest':t['closest'],'peak':t['peak'],'outcome':t['outcome']}
        message(s,f"Deleted {b['kind']} #{b['id']}")
        removeBody(s,b)


def resetScene(s, keepReports=False):
    reports = s['reports'].copy() if keepReports else {}
    stars = s['starfield']
    fresh = newState()
    fresh['starfield'] = stars
    fresh['reports'] = reports
    s.clear()
    s.update(fresh)


def cycleSelected(s):
    ids = [b['id'] for b in s['bodies']]
    if not ids:
        s['selected']=None
        return
    s['selected'] = ids[(ids.index(s['selected'])+1)%len(ids)] if s['selected'] in ids else ids[0]
    s['prediction'] = []


editorFields = ['Position XYZ','Velocity XYZ','Mass','Radius','Resistance','Belt radius']


def editSelected(s, key):
    if not s['paused']:
        message(s,'Pause before editing.')
        return
    b = getSelectedBody(s)
    mode = s['editor']
    directions = {'w':('x',1),'s':('x',-1),'d':('y',1),'a':('y',-1),'e':('z',1),'q':('z',-1)}
    axis,sign = directions[key]
    if mode == 5:
        s['beltRadius'] = max(50,min(300,s['beltRadius']+10*sign))
        return
    if not b:
        return
    if mode == 0:
        b[axis] = max(-600,min(600,b[axis]+5*sign))
        s['trails'][b['id']] = []
    elif mode == 1:
        field = 'v'+axis
        b[field] = max(-250,min(250,b[field]+2*sign))
    elif mode == 2:
        b['mass'] = max(.05,min(100000,b['mass']*(1.2 if sign>0 else 1/1.2)))
        if b['kind']=='Black hole':
            b['captureRadius']=b['radius']=captureRadius(b['mass'])
    elif mode == 3:
        if b['kind']=='Black hole':
            message(s,'Black hole radius follows mass; edit mass instead.')
        else:
            b['radius']=max(.5,min(70,b['radius']+sign))
    elif mode == 4:
        b['resistance']=max(.05,min(100,b['resistance']*(1.2 if sign>0 else 1/1.2)))
    s['prediction']=[]


def generateBelt(s):
    if not s['paused']:
        message(s,'Pause to generate an asteroid belt.')
        return
    center = next((b for b in s['bodies'] if b['kind']=='Star'),None)
    if center is None:
        center=createBody(s,'Star')
    if center is None:
        return
    for i in range(min(16,40-len(s['bodies']))):
        a=2*math.pi*i/16
        r=s['beltRadius']+random.uniform(-7,7)
        v=math.sqrt(s['G']*center['mass']/r)
        createBody(s,'Asteroid',center['x']+r*math.cos(a),center['y']+r*math.sin(a),center['z']+random.uniform(-5,5),
                   velocity=(center['vx']-v*math.sin(a),center['vy']+v*math.cos(a),center['vz']),select=False)
    message(s,'Asteroid belt generated.')


def setupCamera(s, width, height):
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(55,width/height,.5,4000)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    b=getSelectedBody(s) if s['follow'] else None
    target=(b['x'],b['y'],b['z']) if b else (0,0,0)
    angle=math.radians(s['cameraAngle']); elevation=math.radians(s['cameraElevation'])
    r=s['cameraDistance']
    eye=(target[0]+r*math.cos(elevation)*math.cos(angle),target[1]+r*math.cos(elevation)*math.sin(angle),target[2]+r*math.sin(elevation))
    gluLookAt(*eye,*target,0,0,1)


def changeCamera(s, key):
    if key==GLUT_KEY_LEFT: s['cameraAngle']-=5
    elif key==GLUT_KEY_RIGHT: s['cameraAngle']+=5
    elif key==GLUT_KEY_UP: s['cameraElevation']=min(85,s['cameraElevation']+4)
    elif key==GLUT_KEY_DOWN: s['cameraElevation']=max(-85,s['cameraElevation']-4)


def drawStarfield(s):
    glPointSize(1.5)
    glBegin(GL_POINTS)
    for x,y,z,c in s['starfield']:
        glColor3f(c,c,min(1,c+.12)); glVertex3f(x,y,z)
    glEnd()


def drawGrid(s):
    if not s['showGrid']: return
    glColor3f(.11,.15,.22)
    glBegin(GL_LINES)
    for p in range(-200,201,25):
        glVertex3f(p,-200,0); glVertex3f(p,200,0)
        glVertex3f(-200,p,0); glVertex3f(200,p,0)
    for color,end in [((.65,.2,.2),(210,0,0)),((.2,.65,.3),(0,210,0)),((.3,.45,.9),(0,0,120))]:
        glColor3f(*color); glVertex3f(0,0,0); glVertex3f(*end)
    glEnd()


def drawRing(radius, color, thickness=3, points=120):
    glPointSize(2)
    glBegin(GL_POINTS)
    for j in range(thickness):
        r=radius+j*1.4
        glColor3f(*[min(1,c*(1-j*.10)) for c in color])
        for i in range(points):
            a=2*math.pi*i/points
            glVertex3f(r*math.cos(a),r*math.sin(a),0)
    glEnd()


def drawCometTail(s,b):
    stars=[x for x in s['bodies'] if x['kind']=='Star']
    if stars:
        nearest=min(stars,key=lambda x:(b['x']-x['x'])**2+(b['y']-x['y'])**2+(b['z']-x['z'])**2)
        dx,dy,dz=[b[k]-nearest[k] for k in 'xyz']
    else:
        dx,dy,dz=-b['vx'],-b['vy'],-b['vz']
    length=math.sqrt(dx*dx+dy*dy+dz*dz)
    if length<.001: dx,dy,dz,length=1,0,0,1
    glPointSize(2)
    glBegin(GL_POINTS)
    for i in range(90):
        t=i/89
        c=1-t*.85
        glColor3f(.35*c,.65*c,c)
        a=i*2.4
        glVertex3f(b['x']+dx/length*t*36+math.sin(a)*t*4,
                   b['y']+dy/length*t*36+math.cos(a)*t*4,
                   b['z']+dz/length*t*36+math.sin(a*2)*t*3)
    glEnd()


def drawBody(s,b,quadric):
    if b['kind']=='Comet': drawCometTail(s,b)
    glPushMatrix()
    glTranslatef(b['x'],b['y'],b['z'])
    r=b['radius']; kind=b['kind']
    if b['id']==s['selected']:
        drawRing(r+4,(.25,1,.65),1,90)
        glPushMatrix(); glRotatef(90,1,0,0); drawRing(r+4,(.25,1,.65),1,90); glPopMatrix()
    if b['hasRing']:
        glPushMatrix(); glRotatef(b['tilt'],1,0,0); drawRing(r*1.5,(.83,.7,.48),5); glPopMatrix()
    glPushMatrix()
    if b['stretch']>1.001:
        dx,dy,dz=b['stretchDir']; az=math.degrees(math.atan2(dy,dx)); el=math.degrees(math.atan2(dz,math.hypot(dx,dy)))
        glRotatef(az,0,0,1); glRotatef(-el,0,1,0)
        glScalef(b['stretch'],1/math.sqrt(b['stretch']),1/math.sqrt(b['stretch']))
    glRotatef(b['tilt'],1,0,0); glRotatef(b['spinAngle'],0,0,1)
    color=b['color']; heat=b['heat']
    color=tuple(color[i]*(1-heat)+(.98,.24,.07)[i]*heat for i in range(3))
    glColor3f(*color)
    if kind=='Asteroid':
        glScalef(1.3,.8,.65); gluSphere(quadric,r,9,7)
        glTranslatef(r*.55,r*.3,0); glutSolidCube(r*.85)
    else:
        gluSphere(quadric,r,22,16)
        if kind=='Black hole':
            drawRing(r+1,(1,.55,.15),2)
        else:
            # Surface marker points rotate with the local body.
            glPointSize(3)
            glBegin(GL_POINTS)
            glColor3f(*tuple(min(1,c*.5+.25) for c in color))
            for i in range(22):
                a=i*.21; z=r*.35*math.sin(i*.7)
                rr=math.sqrt(max(0,(r+.3)**2-z*z))
                glVertex3f(rr*math.cos(a),rr*math.sin(a),z)
            glEnd()
    glPopMatrix()
    glPopMatrix()


def drawBodies(s,quadric):
    for b in s['bodies']:
        drawBody(s,b,quadric)
