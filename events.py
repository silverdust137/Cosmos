"""Member C: astronomical events, particles, comparison trials and HUD."""
import math
import random
from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import bodies
import physics


def speed(b):
    return math.sqrt(sum(b['v'+k]**2 for k in 'xyz'))


def burst(s,b,count=80,velocity=20,color=None):
    color=color or b['color']
    for i in range(min(count,max(0,650-len(s['particles'])))):
        angle=random.uniform(0,2*math.pi); z=random.uniform(-1,1); xy=math.sqrt(1-z*z)
        v=random.uniform(.35,1)*velocity
        life=random.uniform(.8,2.8)
        s['particles'].append({'x':b['x'],'y':b['y'],'z':b['z'],
            'vx':b['vx']+v*xy*math.cos(angle),'vy':b['vy']+v*xy*math.sin(angle),'vz':b['vz']+v*z,
            'life':life,'initial':life,'color':color})


def flash(s,b,color=(1,.7,.2)):
    if len(s['flashes'])<20:
        s['flashes'].append({'pos':tuple(b[k] for k in 'xyz'),'radius':b['radius'],'life':.6,'color':color})


def record(s,b,outcome):
    trial=s['trial']
    if trial and trial['bodyId']==b['id'] and not trial['outcome']:
        trial['outcome']=outcome
        trial['peak']=max(trial['peak'],speed(b))
        saveReport(s)


def saveReport(s):
    t=s['trial']
    if not t: return
    s['reports'][t['label']]={'closest':t['closest'],'peak':t['peak'],'outcome':t['outcome'] or 'In progress'}


def addMass(hole,mass,velocity):
    total=hole['mass']+mass
    for k,v in zip('xyz',velocity):
        hole['v'+k]=(hole['mass']*hole['v'+k]+mass*v)/total
    hole['mass']=total
    hole['captureRadius']=hole['radius']=bodies.captureRadius(total)
    hole['diskEnergy']=min(1,hole['diskEnergy']+.4)


def capture(s,hole,b):
    addMass(hole,b['mass'],[b['v'+k] for k in 'xyz'])
    record(s,b,'Captured')
    burst(s,b,35,12,(1,.5,.1))
    s['counts']['capture']+=1
    bodies.message(s,f"{b['kind']} captured by black hole #{hole['id']}")
    bodies.removeBody(s,b)


def merge(s,a,b,impact=False):
    if b['mass']>a['mass']: a,b=b,a
    total=a['mass']+b['mass']
    for k in 'xyz':
        a[k]=(a[k]*a['mass']+b[k]*b['mass'])/total
        a['v'+k]=(a['v'+k]*a['mass']+b['v'+k]*b['mass'])/total
    a['mass']=total
    if a['kind']=='Black hole':
        a['radius']=a['captureRadius']=bodies.captureRadius(total)
        a['diskEnergy']=1
        # Reassign pending debris belonging to the merged hole.
        for p in s['packets']:
            if p['target']==b['id']: p['target']=a['id']
        if s['trial'] and s['trial']['holeId']==b['id']: s['trial']['holeId']=a['id']
    else:
        a['radius']=(a['radius']**3+b['radius']**3)**(1/3)
    record(s,b,'High-speed impact' if impact else 'Merged')
    record(s,a,'High-speed impact' if impact else 'Merged')
    s['counts']['impact' if impact else 'merger']+=1
    if impact: burst(s,b,110,42,(1,.62,.25))
    flash(s,a)
    bodies.message(s,('High-speed impact: ' if impact else 'Merger: ')+a['kind']+' + '+b['kind'])
    if s['sunId']==b['id']: s['sunId']=a['id'] if a['kind']=='Star' else None
    bodies.removeBody(s,b)


def disrupt(s,hole,b):
    # Visual debris is massless. A separate mass packet is transferred once
    # after a short illustrative accretion delay; not a fluid simulation.
    if len(s['packets'])>=40:
        return
    s['packets'].append({'target':hole['id'],'mass':b['mass'],
                         'velocity':tuple(b['v'+k] for k in 'xyz'),'delay':1.1})
    burst(s,b,100,22,(1,.58,.17)); hole['diskEnergy']=1
    s['counts']['disruption']+=1
    record(s,b,'Tidally disrupted')
    bodies.message(s,b['kind']+' tidally disrupted; debris accreting')
    bodies.removeBody(s,b)


def updateTrial(s):
    t=s['trial']
    if not t or t['outcome']: return
    b=bodies.getBody(s,t['bodyId']); h=bodies.getBody(s,t['holeId'])
    if not b or not h:
        t['outcome']='Experiment body removed'; saveReport(s); return
    d=physics.distance(b,h)
    t['closest']=min(t['closest'],d); t['peak']=max(t['peak'],speed(b))
    radial=sum((b[k]-h[k])*(b['v'+k]-h['v'+k]) for k in 'xyz')
    if s['time']>1 and d>t['initialDistance']*1.12 and radial>0:
        t['outcome']='Survived flyby / departed'
        bodies.message(s,t['label']+': survived flyby')
    elif s['time']>=15:
        t['outcome']='Survived 15 simulation units (not proof of stable orbit)'
        bodies.message(s,t['label']+': survived observation interval')
    saveReport(s)


def resolveEvents(s,dt):
    updateTrial(s)
    # Black-hole mergers first, then capture, then tidal disruption.
    holes=[b for b in s['bodies'] if b['kind']=='Black hole']
    for i,a in enumerate(holes):
        if a not in s['bodies']: continue
        for b in holes[i+1:]:
            if b in s['bodies'] and physics.distance(a,b)<=a['captureRadius']+b['captureRadius']:
                merge(s,a,b)
                if a not in s['bodies']: break
    holes=[b for b in s['bodies'] if b['kind']=='Black hole']
    for b in s['bodies'][:]:
        if b['kind']=='Black hole': continue
        b['stretch']=1.; b['status']='Active'
        if holes:
            h=min(holes,key=lambda x:physics.distance(x,b))
            d=physics.distance(h,b)
            if d<=h['captureRadius']:
                capture(s,h,b); continue
            if s['gravity']:
                tidal=2*s['G']*h['mass']*b['radius']/max(d,2)**3
                ratio=tidal/b['resistance']
                b['stretch']=1+min(1.8,ratio*.65)
                b['stretchDir']=tuple(h[k]-b[k] for k in 'xyz')
                if ratio>.2: b['status']='Tidal stretching'
                if ratio>=1:
                    disrupt(s,h,b); continue
    items=s['bodies'][:]
    for i,a in enumerate(items):
        if a not in s['bodies'] or a['kind']=='Black hole': continue
        for b in items[i+1:]:
            if b not in s['bodies'] or b['kind']=='Black hole': continue
            if physics.distance(a,b)<=a['radius']+b['radius']:
                rel=math.sqrt(sum((a['v'+k]-b['v'+k])**2 for k in 'xyz'))
                s['counts']['collision']+=1; merge(s,a,b,rel>42)
                if a not in s['bodies']: break
    updateEnvironment(s)
    updateTrial(s)


def updateEnvironment(s):
    stars=[b for b in s['bodies'] if b['kind']=='Star']
    for b in s['bodies']:
        if b['kind'] in ('Rocky planet','Gas planet','Moon','Asteroid','Comet') and stars:
            b['heat']=max(0,min(.9,max(star['mass']/(max(1,physics.distance(star,b))**2)*.7 for star in stars)))
        else: b['heat']=0
    # Center-to-center projected alignment, not realistic umbra/penumbra.
    s['eclipse']=''; s['eclipseMarker']=None
    for star in stars:
        for planet in s['bodies']:
            if planet['kind'] not in ('Rocky planet','Gas planet'): continue
            ray=[planet[k]-star[k] for k in 'xyz']; length2=sum(v*v for v in ray)
            if length2<.01: continue
            for moon in s['bodies']:
                if moon['kind']!='Moon': continue
                rel=[moon[k]-star[k] for k in 'xyz']
                t=sum(a*b for a,b in zip(rel,ray))/length2
                if 0<t<1 and math.sqrt(sum((a-t*b)**2 for a,b in zip(rel,ray)))<moon['radius']+planet['radius']*.35:
                    s['eclipse']=f"Eclipse alignment: planet #{planet['id']}, moon #{moon['id']}"
                    s['eclipseMarker']=(tuple(moon[k] for k in 'xyz'),tuple(planet[k] for k in 'xyz'))
                    return


def updateParticles(s,dt):
    for p in s['particles'][:]:
        p['life']-=dt
        if p['life']<=0: s['particles'].remove(p); continue
        for k in 'xyz': p[k]+=p['v'+k]*dt
    for p in s['packets'][:]:
        p['delay']-=dt
        if p['delay']<=0:
            h=bodies.getBody(s,p['target'])
            if h and h['kind']=='Black hole':
                addMass(h,p['mass'],p['velocity'])
                bodies.message(s,f"Debris accreted: +{p['mass']:.1f} mass")
            else: bodies.message(s,'Debris dispersed (target removed)')
            s['packets'].remove(p)
    for f in s['flashes'][:]:
        f['life']-=dt
        if f['life']<=0: s['flashes'].remove(f)
    for b in s['bodies']:
        b['diskEnergy']=max(0,b['diskEnergy']-dt*.13)


def supernova(s):
    b=bodies.getSelectedBody(s)
    if not b or b['kind']!='Star' or b['mass']<500:
        bodies.message(s,'Select a star with mass >= 500.'); return
    burst(s,b,220,85,(1,.72,.3)); flash(s,b,(1,.95,.75))
    kind='Black hole' if b['mass']>=2500 else 'Neutron star'
    position=tuple(b[k] for k in 'xyz'); velocity=tuple(b['v'+k] for k in 'xyz')
    mass=b['mass']*.35
    bodies.removeBody(s,b)
    new=bodies.createBody(s,kind,*position,mass=mass,velocity=velocity)
    s['counts']['supernova']+=1
    bodies.message(s,'Supernova! Remnant: '+kind+' (illustrative threshold)')
    if s['sunId']==b['id']: s['sunId']=None


def loadPreset(s,key):
    names={'a':'Star comparison','b':'Planet comparison','c':'Black hole survival','d':'Low-speed collision','e':'High-speed collision','f':'Black hole merger','g':'Supernova demonstration','h':'Direct black hole capture'}
    if key not in names: return False
    bodies.resetScene(s,True); s['experiment']=names[key]
    if key in 'abc':
        h=bodies.createBody(s,'Black hole',mass=2600)
        kind='Star' if key=='a' else 'Rocky planet'
        # Same start position, velocity and test mass in comparison trials.
        b=bodies.createBody(s,kind,-115,0,0,mass=12,velocity=(20,43 if key!='c' else 48,0))
        s['targetId']=h['id']
        s['trial']={'bodyId':b['id'],'holeId':h['id'],'label':names[key],'closest':115.,'peak':speed(b),'initialDistance':115.,'outcome':None}
        saveReport(s)
    elif key in 'de':
        v=10 if key=='d' else 48
        bodies.createBody(s,'Rocky planet',-40,0,0,velocity=(v,0,0))
        bodies.createBody(s,'Gas planet',40,0,0,velocity=(-v,0,0))
    elif key=='f':
        bodies.createBody(s,'Black hole',-65,0,0,mass=1800,velocity=(16,0,0))
        bodies.createBody(s,'Black hole',65,0,0,mass=1800,velocity=(-16,0,0))
    elif key=='h':
        h=bodies.createBody(s,'Black hole',mass=2600)
        bodies.createBody(s,'Asteroid',h['captureRadius']-.2,0,0,mass=5)
    else:
        bodies.createBody(s,'Star',mass=3500)
    updateEnvironment(s)
    bodies.message(s,'Loaded '+s['experiment']+' (paused)')
    return True


def drawEffects(s):
    if s['eclipseMarker']:
        a,b=s['eclipseMarker']; glColor3f(.95,.75,.25)
        glBegin(GL_LINES); glVertex3f(*a); glVertex3f(*b); glEnd()
        glPointSize(6); glBegin(GL_POINTS); glVertex3f(*b); glEnd()
    for b in s['bodies']:
        if b['kind']!='Black hole': continue
        glPushMatrix(); glTranslatef(b['x'],b['y'],b['z'])
        bodies.drawRing(b['captureRadius']+2,(.8,.42,.16),1,100)
        glRotatef(90,1,0,0); bodies.drawRing(b['captureRadius']+2,(.55,.25,.08),1,100); glPopMatrix()
        glPushMatrix(); glTranslatef(b['x'],b['y'],b['z']); glRotatef(b['tilt'],1,0,0); glRotatef(b['diskAngle'],0,0,1)
        glPointSize(2.5); glBegin(GL_POINTS)
        for i in range(180):
            a=i*2.399; r=b['captureRadius']+5+(i%37)*.45
            c=.45+(i%9)*.06
            glColor3f(min(1,c+b['diskEnergy']*.3),c*.55,c*.13)
            glVertex3f(r*math.cos(a),r*math.sin(a),math.sin(i*4)*1.6)
        glEnd(); glPopMatrix()
    glPointSize(3); glBegin(GL_POINTS)
    for p in s['particles']:
        fade=max(.12,p['life']/p['initial']); glColor3f(*[c*fade for c in p['color']]); glVertex3f(p['x'],p['y'],p['z'])
    glEnd()
    for f in s['flashes']:
        glPushMatrix(); glTranslatef(*f['pos']); bodies.drawRing(f['radius']+(.6-f['life'])*50,f['color'],2,80); glPopMatrix()


def drawText(x,y,text,color=(.85,.9,.98),font=GLUT_BITMAP_HELVETICA_12):
    glColor3f(*color); glRasterPos2f(x,y)
    for ch in str(text): glutBitmapCharacter(font,ord(ch) if ord(ch)<128 else 63)


def panel(x,y,w,h):
    glColor3f(.035,.055,.09); glBegin(GL_QUADS)
    for a,b in [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]: glVertex3f(a,b,0)
    glEnd()


def drawHud(s,width,height):
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity(); gluOrtho2D(0,width,0,height)
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    panel(0,height-95,width,95)
    drawText(14,height-23,'COSMOS | '+s['experiment'],(.55,.8,1),GLUT_BITMAP_HELVETICA_18)
    drawText(14,height-44,f"{'PAUSED' if s['paused'] else 'RUNNING'}  |  Time {s['time']:.2f}  |  {s['speed']}x  |  Gravity {'ON' if s['gravity'] else 'OFF'}  G={s['G']:.1f}  |  Bodies {len(s['bodies'])}/40")
    drawText(14,height-63,'SPACE pause | P experiments | TAB select | M cycles editor | ? help | R reset')
    drawText(14,height-80,'Trails T | Velocity V | Acceleration H | Force J | Prediction K (approx. gravity only)')
    panel(0,0,width,190)
    b=bodies.getSelectedBody(s)
    drawText(14,170,'SELECTED BODY',(.55,.8,1))
    if b:
        drawText(14,151,f"{b['kind']} #{b['id']}  |  {b['status']}")
        drawText(14,134,f"Mass {b['mass']:.2f}  Radius {b['radius']:.2f}  Resistance {b['resistance']:.2f}")
        drawText(14,117,'Position: '+', '.join(f"{b[k]:.1f}" for k in 'xyz'))
        drawText(14,100,'Velocity: '+', '.join(f"{b['v'+k]:.1f}" for k in 'xyz')+f"  Speed {speed(b):.1f}")
        if b['kind']=='Black hole': drawText(14,83,f"Capture radius {b['captureRadius']:.2f}")
        else: drawText(14,83,f"Heat indicator {b['heat']:.2f}  Stretch {b['stretch']:.2f}")
    else: drawText(14,151,'No body selected. Press 1-7 to create.')
    drawText(14,64,'Editor: '+bodies.editorFields[s['editor']]+' | W/S A/D Q/E')
    drawText(14,47,f"Belt radius {s['beltRadius']:.0f} | B generate belt | I set orbit center | O circular orbit")
    drawText(14,29,s['eclipse'] or 'Eclipse: no alignment',(.9,.75,.3))
    drawText(14,12,'Illustrative scaled Newtonian model; not general relativity.',(.6,.67,.76))
    right=width//2+10
    drawText(right,170,'EVENTS / EXPERIMENT RESULTS',(.55,.8,1))
    drawText(right,151,' '.join(f"{k[:3]}:{v}" for k,v in s['counts'].items()))
    for i,line in enumerate(s['log'][-3:]): drawText(right,133-16*i,line[:82])
    for i,(label,r) in enumerate(list(s['reports'].items())[-3:]):
        drawText(right,80-i*16,f"{label}: dmin {r['closest']:.1f} peak {r['peak']:.1f} | {r['outcome']}"[:100],(.9,.75,.3))
    t=s['slingshot']
    if t:
        entry='--' if t['entry'] is None else f"{t['entry']:.1f}"
        exitSpeed='--' if t['exit'] is None else f"{t['exit']:.1f}"
        drawText(right,14,f'Flyby speed: entry {entry} / exit {exitSpeed}')
    if s['menu'] or s['help']:
        x=width-390; y=height-420
        panel(x,y,380,315)
        if s['menu']:
            lines=['EXPERIMENT PRESETS (press key; P closes)', '1 Solar system     2 Circular orbit', '3 Elliptical orbit  4 Escape trajectory', '5 Binary stars     6 Planet + moon', '7 Three-body        8 Slingshot', '9 Sun disappearance (Y removes Sun)', '0 Eclipse alignment', 'A Star trial       B Planet trial', 'C Survival trial   D Slow collision', 'E Fast collision   F Black hole merger', 'G Supernova (U triggers)  H Capture', 'Trials begin paused. SPACE to start.']
        else:
            lines=['CONTROLS (? hides this panel)', '1 Star  2 Rocky planet  3 Gas planet', '4 Moon  5 Asteroid  6 Black hole  7 Comet', 'TAB select | X delete | R clear universe', 'M cycle editor | W/S X  A/D Y  Q/E Z', 'Arrows orbit/elevate | +/- zoom | F follow', 'SPACE pause | N step | ,/. speed', 'G gravity | [/] gravity strength', 'I orbit center | O circular orbit | B belt', 'T trails | V velocity | H acceleration', 'J force | K forecast | L grid', 'U supernova | Y remove Sun | P presets', 'Right click: follow view']
        for i,line in enumerate(lines): drawText(x+12,y+290-i*22,line,(.55,.8,1) if i==0 else (.85,.9,.98))
    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)
