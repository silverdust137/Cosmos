"""Member B: Newtonian motion, presets and motion visualization."""
import math
from OpenGL.GL import *
import bodies


def distance(a,b):
    return math.sqrt(sum((a[k]-b[k])**2 for k in 'xyz'))


def acceleration(items,G,enabled=True):
    values=[[0.,0.,0.] for b in items]
    if not enabled: return values
    for i,a in enumerate(items):
        for j in range(i+1,len(items)):
            b=items[j]
            dx,dy,dz=(b[k]-a[k] for k in 'xyz')
            factor=G/(dx*dx+dy*dy+dz*dz+4)**1.5
            for k,d in enumerate((dx,dy,dz)):
                values[i][k]+=factor*b['mass']*d
                values[j][k]-=factor*a['mass']*d
    return values


def integrate(items,dt,G,enabled=True):
    values=acceleration(items,G,enabled)
    for b,acc in zip(items,values):
        for k,a in zip('xyz',acc):
            b['a'+k]=a
            b['v'+k]+=a*dt
            b[k]+=b['v'+k]*dt


def updatePhysics(s,dt):
    integrate(s['bodies'],dt,s['G'],s['gravity'])
    for b in s['bodies']:
        b['spinAngle']=(b['spinAngle']+b['spinSpeed']*dt)%360
        b['diskAngle']=(b['diskAngle']+80*dt)%360


def sampleTrails(s,dt):
    s['trailClock']+=dt
    if s['trailClock']>=.08:
        s['trailClock']%=.08
        for b in s['bodies']:
            trail=s['trails'].setdefault(b['id'],[])
            trail.append((b['x'],b['y'],b['z']))
            del trail[:-260]
    s['predictionClock']+=dt
    if s['showPrediction'] and s['predictionClock']>=.4:
        s['predictionClock']=0
        predict(s)


def circularHelper(s):
    b=bodies.getSelectedBody(s)
    if not s['paused'] or not b:
        bodies.message(s,'Pause and select an orbiting body first.'); return
    c=bodies.getBody(s,s['targetId'])
    if not c or c is b:
        candidates=[x for x in s['bodies'] if x is not b]
        if not candidates: return
        c=max(candidates,key=lambda x:x['mass'])
    dx,dy,dz=(b[k]-c[k] for k in 'xyz'); r=distance(b,c)
    if r<=c['radius']+b['radius']:
        bodies.message(s,'Move the orbiting body outside the central body.'); return
    xy=math.hypot(dx,dy)
    tangent=(-dy/xy,dx/xy,0) if xy>.001 else (1,0,0)
    v=math.sqrt(s['G']*c['mass']/r)
    for k,t in zip('xyz',tangent): b['v'+k]=c['v'+k]+v*t
    bodies.message(s,'Circular orbit velocity set around '+c['kind'])


def solar(s):
    star=bodies.createBody(s,'Star',mass=3500,radius=18)
    s['sunId']=star['id']
    for i,r in enumerate((55,90,135,185)):
        a=i*1.5; v=math.sqrt(s['G']*star['mass']/r)
        bodies.createBody(s,'Gas planet' if i==2 else 'Rocky planet',r*math.cos(a),r*math.sin(a),0,
                          mass=3+i*2,radius=5+i,velocity=(-v*math.sin(a),v*math.cos(a),0))
    s['selected']=star['id']


def loadPreset(s,key):
    names={'1':'Solar system','2':'Circular orbit','3':'Elliptical orbit','4':'Escape trajectory','5':'Binary stars','6':'Planet and moon','7':'Three-body problem','8':'Gravitational slingshot','9':'Sun disappearance','0':'Eclipse alignment'}
    if key not in names: return False
    bodies.resetScene(s,True); s['experiment']=names[key]
    if key in ('1','9'): solar(s)
    elif key in ('2','3','4'):
        c=bodies.createBody(s,'Star',mass=2400)
        v=math.sqrt(s['G']*c['mass']/100)*{'2':1,'3':.72,'4':1.52}[key]
        bodies.createBody(s,'Rocky planet',100,0,0,mass=4,velocity=(0,v,0))
        s['targetId']=c['id']
    elif key=='5':
        m=1800; r=60; v=math.sqrt(s['G']*m/(4*r))
        bodies.createBody(s,'Star',-r,0,0,mass=m,velocity=(0,-v,0))
        bodies.createBody(s,'Star',r,0,0,mass=m,velocity=(0,v,0))
    elif key=='6':
        c=bodies.createBody(s,'Star',mass=4500,radius=18)
        r=135; v=math.sqrt(s['G']*c['mass']/r); m=250; mr=17
        p=bodies.createBody(s,'Rocky planet',r,0,0,mass=m,radius=8,velocity=(0,v,0))
        bodies.createBody(s,'Moon',r+mr,0,0,mass=.3,radius=2,velocity=(0,v+math.sqrt(s['G']*m/mr),0))
        s['selected']=p['id']
    elif key=='7':
        for i,(x,y,vx,vy) in enumerate([(-85,-20,10,-22),(65,-35,12,19),(10,90,-22,3)]):
            bodies.createBody(s,'Star',x,y,0,mass=850,radius=11,velocity=(vx,vy,0))
    elif key=='8':
        c=bodies.createBody(s,'Gas planet',0,0,0,mass=1800,radius=12,velocity=(-20,0,0))
        p=bodies.createBody(s,'Comet',-145,45,0,mass=.2,velocity=(56,0,0))
        s['slingshot']={'probe':p['id'],'target':c['id'],'entry':None,'exit':None,'near':False,'initial':56.}
    else:
        bodies.createBody(s,'Star',-95,0,0,mass=2200,radius=17)
        bodies.createBody(s,'Rocky planet',75,0,0,radius=10)
        bodies.createBody(s,'Moon',15,0,0,radius=5)
    bodies.message(s,'Loaded '+s['experiment']+' (paused)')
    return True


def removeSun(s):
    b=bodies.getBody(s,s['sunId'])
    if b:
        bodies.removeBody(s,b); s['sunId']=None
        bodies.message(s,'Sun removed; remaining bodies retain their velocities.')
    else: bodies.message(s,'Load a solar-system preset first.')


def updateSlingshot(s):
    t=s['slingshot']
    if not t: return
    p=bodies.getBody(s,t['probe']); c=bodies.getBody(s,t['target'])
    if not p or not c or t['exit'] is not None: return
    d=distance(p,c); speed=math.sqrt(sum(p['v'+k]**2 for k in 'xyz'))
    if not t['near'] and d<110:
        t['near']=True; t['entry']=speed
        bodies.message(s,f'Flyby entry speed: {speed:.2f}')
    if t['near'] and d>110:
        t['exit']=speed
        bodies.message(s,f'Flyby exit {speed:.2f}; change {speed-t["entry"]:+.2f}')


def predict(s):
    # Short gravity-only forecast; copied dictionaries, no event resolution.
    b=bodies.getSelectedBody(s)
    if not b: s['prediction']=[]; return
    copies=[x.copy() for x in s['bodies']]
    chosen=next(x for x in copies if x['id']==b['id'])
    points=[]
    for i in range(100):
        integrate(copies,.025,s['G'],s['gravity'])
        if i%2==0: points.append(tuple(chosen[k] for k in 'xyz'))
    s['prediction']=points


def drawMotion(s):
    if s['showTrails']:
        glPointSize(2)
        glBegin(GL_POINTS)
        for b in s['bodies']:
            if b['kind']=='Black hole': color=(.7,.4,.17)
            else: color=tuple(max(.12,c*.7) for c in b['color'])
            glColor3f(*color)
            for p in s['trails'].get(b['id'],[]): glVertex3f(*p)
        glEnd()
    if s['showPrediction']:
        glPointSize(3); glColor3f(.8,.45,1)
        glBegin(GL_POINTS)
        for p in s['prediction']: glVertex3f(*p)
        glEnd()
    for b in s['bodies']:
        for enabled,keys,scale,color in [(s['showVelocity'],'v',.55,(.25,1,.5)),(s['showAcceleration'],'a',.45,(1,.35,.2)),(s['showForce'],'a',.025,(.95,.82,.2))]:
            if not enabled: continue
            vec=[b[keys+k]*(b['mass'] if color==(.95,.82,.2) else 1) for k in 'xyz']
            length=math.sqrt(sum(v*v for v in vec))
            if length<.001: continue
            size=min(75,max(3,length*scale)); unit=[v/length for v in vec]
            start=[b[k]+unit[i]*b['radius'] for i,k in enumerate('xyz')]
            end=[start[i]+unit[i]*size for i in range(3)]
            glColor3f(*color); glBegin(GL_LINES); glVertex3f(*start); glVertex3f(*end); glEnd()
            glPointSize(4); glBegin(GL_POINTS); glVertex3f(*end); glEnd()
