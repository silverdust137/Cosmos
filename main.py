"""Shared entry point: one scene, one GLUT loop, coordinated callbacks."""
import math
import time
from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import bodies
import physics
import events

windowWidth=1200
windowHeight=800
# Logical UI coordinates stay fixed; a smaller physical viewport fits more displays.
canvasWidth=1100
canvasHeight=680
mouseScaleX=windowWidth/canvasWidth
mouseScaleY=-windowHeight/canvasHeight
mouseOffsetX=0.
mouseOffsetY=float(windowHeight)
calibrationClicks=None
calibrationTargets=[(100,250),(850,550)]
sceneCamera=None
sceneBodies=[]
state=bodies.newState()
quadric=None
lastTime=0.
activePanel='Create'
dragStart=None
cameraTransition=None
bodyTransition=None
hitAreas=[]
sidebarWidth=268
bottomHeight=174
topHeight=58



def step(dt):
    state['time']+=dt
    physics.updatePhysics(state,dt)
    events.resolveEvents(state,dt)
    events.updateParticles(state,dt)
    physics.updateSlingshot(state)
    physics.sampleTrails(state,dt)


def stopCameraTransition():
    global cameraTransition
    cameraTransition=None


def startCameraTransition(angleDelta,elevationDelta):
    global cameraTransition
    startAngle=state['cameraAngle']
    startElevation=state['cameraElevation']
    endElevation=max(-85,min(85,startElevation+elevationDelta))
    duration=min(.40,max(.16,.14+max(abs(angleDelta),abs(endElevation-startElevation))*.002))
    cameraTransition=[startAngle,startElevation,angleDelta,endElevation-startElevation,0.,duration]


def updateCameraTransition(dt):
    global cameraTransition
    if cameraTransition is None: return
    startAngle,startElevation,angleDelta,elevationDelta,elapsed,duration=cameraTransition
    elapsed=min(duration,elapsed+max(0.,dt))
    t=elapsed/duration
    eased=t*t*(3-2*t)
    state['cameraAngle']=(startAngle+angleDelta*eased)%360
    state['cameraElevation']=startElevation+elevationDelta*eased
    if elapsed>=duration: cameraTransition=None
    else: cameraTransition[4]=elapsed


def orbitCamera(key):
    # Continue from the visible angle if another camera action interrupts.
    offsets={GLUT_KEY_LEFT:(-5,0),GLUT_KEY_RIGHT:(5,0),GLUT_KEY_UP:(0,4),GLUT_KEY_DOWN:(0,-4)}
    if key in offsets: startCameraTransition(*offsets[key])


def idle():
    global lastTime
    now=time.monotonic()
    dt=max(0,min(.05,now-lastTime)); lastTime=now
    updateCameraTransition(dt)  # Real time, independent of simulation speed/pause.
    updateBodyTransition(dt)
    if not state['paused'] and dt>0:
        dt*=state['speed']
        count=max(1,math.ceil(dt/.01))
        for i in range(count): step(dt/count)
    glutPostRedisplay()


def refreshScene():
    events.updateEnvironment(state)
    for b,a in zip(state['bodies'],physics.acceleration(state['bodies'],state['G'],state['gravity'])):
        b['ax'],b['ay'],b['az']=a
    if state['showPrediction']: physics.predict(state)
    glutPostRedisplay()


def loadExperiment(k):
    if physics.loadPreset(state,k) or events.loadPreset(state,k):
        stopCameraTransition()
        stopBodyTransition()
        state['menu']=False; state['help']=False
        refreshScene()


def keyboardListener(key,x,y):
    try: k=key.decode('ascii').lower()
    except (UnicodeError,AttributeError): return
    if k=='c':
        startCalibration(); return
    if k=='\x1b':
        cancelCalibration()
        setPanel('Create'); return
    # Position/velocity editing now uses arrows and clickable Z controls.
    if k in ('w','s','a','d','q','e'): return
    performAction(k)


def performAction(k):
    s=state
    # Explicit edits and simulation actions take precedence over a drag animation.
    if k in ('1','2','3','4','5','6','7','x','r',' ','n','w','s','a','d','q','e','o','b','u','y'):
        stopBodyTransition()
    kinds={'1':'Star','2':'Rocky planet','3':'Gas planet','4':'Moon','5':'Asteroid','6':'Black hole','7':'Comet'}
    if k in kinds:
        s['paused']=True; bodies.addAtFreePosition(s,kinds[k])
    elif k=='\t': bodies.cycleSelected(s)
    elif k=='x': bodies.deleteSelected(s)
    elif k=='r': stopCameraTransition(); bodies.resetScene(s); bodies.message(s,'Universe cleared.')
    elif k==' ': s['paused']=not s['paused']
    elif k=='n' and s['paused']: step(.01)
    elif k in ',.':
        speeds=[.5,1,2,4]; index=speeds.index(s['speed']); s['speed']=speeds[max(0,min(3,index+(1 if k=='.' else -1)))]
    elif k=='m': s['editor']=(s['editor']+1)%len(bodies.editorFields)
    elif k in 'wsadqe' and len(k)==1:
        bodies.editSelected(s,k)
        updateInitialTrial()
    elif k in ('+','='): s['cameraDistance']=max(45,s['cameraDistance']-25)
    elif k=='-': s['cameraDistance']=min(1100,s['cameraDistance']+25)
    elif k=='f':
        if bodies.getSelectedBody(s):
            s['follow']=not s['follow']
            bodies.message(s,'Camera follow ON' if s['follow'] else 'Camera follow OFF')
        else: bodies.message(s,'Select a body before using follow.')
    elif k=='g': s['gravity']=not s['gravity']
    elif k in '[]': s['G']=max(5,min(400,s['G']*(1.2 if k==']' else 1/1.2)))
    elif k=='i':
        b=bodies.getSelectedBody(s)
        if b: s['targetId']=b['id']; bodies.message(s,f"Orbit center set to {b['kind']} #{b['id']}")
    elif k=='o': physics.circularHelper(s)
    elif k=='b': bodies.generateBelt(s)
    elif k=='t': s['showTrails']=not s['showTrails']
    elif k=='v': s['showVelocity']=not s['showVelocity']
    elif k=='h': s['showAcceleration']=not s['showAcceleration']
    elif k=='j': s['showForce']=not s['showForce']
    elif k=='k': s['showPrediction']=not s['showPrediction']
    elif k=='l': s['showGrid']=not s['showGrid']
    elif k=='u': events.supernova(s)
    elif k=='y': physics.removeSun(s)
    elif k=='p': setPanel('Experiments')
    elif k=='?': setPanel('Help')
    refreshScene()


def setPanel(name):
    global activePanel
    activePanel=name
    if name=='Objects': syncBodyPage()
    glutPostRedisplay()


def setEditor(index):
    state['editor']=index
    glutPostRedisplay()


def selectBody(bodyId):
    if bodies.getBody(state,bodyId):
        state['selected']=bodyId
        syncBodyPage()
        state['prediction']=[]
        refreshScene()


def editProperty(mode,key):
    previous=state['editor']; state['editor']=mode
    performAction(key)
    state['editor']=previous


def specialKeyListener(key,x,y):
    # Arrows edit world X/Y (or velocity/scalar in the selected editor mode).
    keys={GLUT_KEY_LEFT:'s',GLUT_KEY_RIGHT:'w',GLUT_KEY_UP:'d',GLUT_KEY_DOWN:'a'}
    if key in keys:
        editProperty(0,keys[key])


def updateInitialTrial():
    t=state['trial']
    if t and state['time']==0:
        b=bodies.getBody(state,t['bodyId']); h=bodies.getBody(state,t['holeId'])
        if b and h:
            t['initialDistance']=t['closest']=physics.distance(b,h)
            t['peak']=events.speed(b); events.saveReport(state)


def startCalibration():
    global calibrationClicks,dragStart
    stopCameraTransition()
    stopBodyTransition()
    calibrationClicks=[]; dragStart=None
    glutPostRedisplay()


def cancelCalibration():
    global calibrationClicks
    calibrationClicks=None


def mousePoint(x,y):
    # Convert GLUT top-left coordinates to the exact logical HUD coordinates.
    return x*mouseScaleX+mouseOffsetX,y*mouseScaleY+mouseOffsetY


def calibrateClick(x,y):
    global calibrationClicks,mouseScaleX,mouseScaleY,mouseOffsetX,mouseOffsetY
    calibrationClicks.append((x,y))
    if len(calibrationClicks)==2:
        (x1,y1),(x2,y2)=calibrationClicks
        (u1,v1),(u2,v2)=calibrationTargets
        if x2-x1>50 and y1-y2>50:
            mouseScaleX=(u2-u1)/(x2-x1); mouseScaleY=(v2-v1)/(y2-y1)
            mouseOffsetX=u1-x1*mouseScaleX; mouseOffsetY=v1-y1*mouseScaleY
            bodies.message(state,'Mouse alignment calibrated.')
            calibrationClicks=None
        else:
            calibrationClicks=[]
    glutPostRedisplay()


def inUniverse(x,y):
    return sidebarWidth<=x<windowWidth and bottomHeight<=y<windowHeight-topHeight


def cameraFrame():
    # Same basis and perspective as bodies.setupCamera, using elementary trig.
    b=bodies.getSelectedBody(state) if state['follow'] else None
    target=tuple(b[k] for k in 'xyz') if b else (0.,0.,0.)
    a=math.radians(state['cameraAngle']); e=math.radians(state['cameraElevation'])
    outward=(math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e))
    right=(-math.sin(a),math.cos(a),0.)
    up=(-math.sin(e)*math.cos(a),-math.sin(e)*math.sin(a),math.cos(e))
    eye=tuple(target[i]+state['cameraDistance']*outward[i] for i in range(3))
    w=windowWidth-sidebarWidth; h=windowHeight-topHeight-bottomHeight
    left=round(sidebarWidth*canvasWidth/windowWidth)
    bottom=round(bottomHeight*canvasHeight/windowHeight)
    top=round((windowHeight-topHeight)*canvasHeight/windowHeight)
    aspect=(canvasWidth-left)/(top-bottom)
    fy=h/(2*math.tan(math.radians(55)/2)); fx=w/(2*aspect*math.tan(math.radians(55)/2))
    return eye,outward,right,up,fx,fy


def projectBody(b,frame):
    eye,outward,right,up,fx,fy=frame
    delta=tuple(b[k]-eye[i] for i,k in enumerate('xyz'))
    depth=-sum(delta[i]*outward[i] for i in range(3))
    if not .5<depth<4000: return None
    x=(sidebarWidth+windowWidth)/2+fx*sum(delta[i]*right[i] for i in range(3))/depth
    y=(bottomHeight+windowHeight-topHeight)/2+fy*sum(delta[i]*up[i] for i in range(3))/depth
    radius=b['radius']*max(1.,b['stretch'],1.5 if b['hasRing'] or b['kind']=='Asteroid' else 1.)
    return (b['id'],x,y,depth,max(9.,fx*radius/depth),max(9.,fy*radius/depth))


def pickBody(x,y):
    # Approximate projected silhouettes; later drawn objects win overlaps.
    for bid,bx,by,depth,rx,ry in reversed(sceneBodies):
        if ((x-bx)/rx)**2+((y-by)/ry)**2<=1 and bodies.getBody(state,bid):
            return bid,depth
    return None


def stopBodyTransition():
    global bodyTransition
    bodyTransition=None


def moveBody(bid,depth,dx,dy,frame):
    # Compute the same destination as the original drag, but animate toward it.
    global bodyTransition
    b=bodies.getBody(state,bid)
    if not b: return
    if not state['paused']:
        bodies.message(state,'Pause before dragging a body.'); return
    eye,outward,right,up,fx,fy=frame
    start=tuple(b[k] for k in 'xyz')
    end=tuple(max(-600,min(600,start[i]+depth*(dx*right[i]/fx+dy*up[i]/fy))) for i in range(3))
    if start==end: return
    duration=min(.40,max(.16,.14+math.hypot(dx,dy)*.001))
    bodyTransition=[b,start,end,0.,duration]
    state['trails'][bid]=[]; state['prediction']=[]
    glutPostRedisplay()


def updateBodyTransition(dt):
    global bodyTransition
    if bodyTransition is None: return
    b,start,end,elapsed,duration=bodyTransition
    # Check identity as well as ID: a new preset can reuse old IDs.
    if not state['paused'] or bodies.getBody(state,b['id']) is not b:
        stopBodyTransition(); return
    elapsed=min(duration,elapsed+max(0.,dt))
    t=elapsed/duration
    eased=t*t*(3-2*t)
    for i,k in enumerate('xyz'):
        b[k]=end[i] if elapsed>=duration else start[i]+(end[i]-start[i])*eased
    state['prediction']=[]
    updateInitialTrial(); refreshScene()
    if elapsed>=duration: stopBodyTransition()
    else: bodyTransition[3]=elapsed


def mouseListener(button,action,x,y):
    global dragStart
    if calibrationClicks is not None:
        if button==GLUT_LEFT_BUTTON and action==GLUT_DOWN: calibrateClick(x,y)
        return
    x,y=mousePoint(x,y)
    if button==GLUT_LEFT_BUTTON:
        if action==GLUT_DOWN:
            dragStart=None
            for left,bottom,width,height,callback in reversed(hitAreas):
                if left<=x<left+width and bottom<=y<bottom+height:
                    callback(); return
            if inUniverse(x,y):
                stopCameraTransition()
                stopBodyTransition()
                dragStart=(x,y,pickBody(x,y),sceneCamera)
        elif action==GLUT_UP:
            start=dragStart; dragStart=None
            if start is None or not inUniverse(x,y): return
            oldX,oldY,picked,frame=start
            dx,dy=x-oldX,y-oldY
            if picked:
                bid,depth=picked
                selectBody(bid)
                if abs(dx)+abs(dy)>=3 and frame: moveBody(bid,depth,dx,dy,frame)
            elif abs(dx)+abs(dy)>=3:
                startCameraTransition(-dx*.35,-dy*.35)
                glutPostRedisplay()
    elif button==GLUT_RIGHT_BUTTON and action==GLUT_DOWN and inUniverse(x,y):
        performAction('f')


def rectangle(x,y,w,h,color):
    glColor3f(*color); glBegin(GL_QUADS)
    for px,py in ((x,y),(x+w,y),(x+w,y+h),(x,y+h)):
        glVertex3f(px,py,0)
    glEnd()


def button(x,y,w,h,label,callback,active=False):
    rectangle(x,y,w,h,(.15,.32,.43) if active else (.10,.16,.24))
    events.drawText(x+8,y+(h-12)/2+2,label)
    hitAreas.append((x,y,w,h,callback))


def actionButton(x,y,w,h,label,key,active=False):
    button(x,y,w,h,label,lambda:performAction(key),active)


def disk(x,y,rx,ry,color):
    glColor3f(*color); glBegin(GL_TRIANGLES)
    for i in range(32):
        a=2*math.pi*i/32; b=2*math.pi*(i+1)/32
        glVertex3f(x,y,0)
        glVertex3f(x+rx*math.cos(a),y+ry*math.sin(a),0)
        glVertex3f(x+rx*math.cos(b),y+ry*math.sin(b),0)
    glEnd()


def preview(kind,x,y):
    # Flat miniature icons avoid clipping 3D models in the orthographic HUD.
    color=bodies.presets[kind][2]
    radius={'Star':14,'Rocky planet':10,'Gas planet':12,'Moon':7,'Asteroid':8,'Black hole':10,'Comet':6}[kind]
    if kind=='Comet':
        glColor3f(.42,.72,.94); glBegin(GL_TRIANGLES)
        glVertex3f(x-23,y-10,0); glVertex3f(x,y-5,0); glVertex3f(x,y+5,0); glEnd()
    if kind=='Black hole':
        disk(x,y,15,7,(.90,.39,.12)); disk(x,y,11,11,(.87,.61,.26))
    if kind=='Asteroid':
        disk(x-4,y+2,8,6,color); disk(x+4,y-3,6,6,color)
    disk(x,y,radius,radius*.8 if kind=='Asteroid' else radius,color)
    if kind=='Gas planet':
        glPointSize(1.5); glColor3f(.9,.73,.44); glBegin(GL_POINTS)
        for i in range(80):
            a=2*math.pi*i/80
            glVertex3f(x+19*math.cos(a),y+5*math.sin(a)+4*math.cos(a),0)
        glEnd()
    elif kind not in ('Black hole','Comet','Asteroid'):
        disk(x-3,y+4,radius*.26,radius*.19,tuple(min(1,c+.24) for c in color))


experimentNames=[('1','Solar system'),('2','Circular orbit'),('3','Elliptical orbit'),('4','Escape trajectory'),('5','Binary stars'),('6','Planet and moon'),('7','Three-body problem'),('8','Gravitational slingshot'),('9','Sun disappearance'),('0','Eclipse alignment'),('a','Star comparison'),('b','Planet comparison'),('c','Black hole survival'),('d','Low-speed collision'),('e','High-speed collision'),('f','Black hole merger'),('g','Supernova'),('h','Direct capture')]
bodyPage=0


def syncBodyPage():
    global bodyPage
    for i,b in enumerate(state['bodies']):
        if b['id']==state['selected']:
            bodyPage=i//10; return
    bodyPage=min(bodyPage,max(0,(len(state['bodies'])-1)//10))


def changeBodyPage(delta):
    global bodyPage
    bodyPage=max(0,min(max(0,(len(state['bodies'])-1)//10),bodyPage+delta))
    glutPostRedisplay()


def drawSidebar():
    x=10; w=sidebarWidth-20
    rectangle(0,bottomHeight,sidebarWidth,windowHeight-topHeight-bottomHeight,(.035,.055,.09))
    for i,name in enumerate(['Create','Objects','Edit','Experiments','View','Actions','Help']):
        col=i%3; row=i//3
        button(x+col*84,708-row*29,80,25,name,lambda name=name:setPanel(name),activePanel==name)
    events.drawText(x,634,activePanel.upper(),(.55,.8,1),GLUT_BITMAP_HELVETICA_18)
    if activePanel=='Create':
        for i,kind in enumerate(['Star','Rocky planet','Gas planet','Moon','Asteroid','Black hole','Comet']):
            y=590-i*48
            rectangle(x,y,w,42,(.10,.16,.24))
            preview(kind,x+31,y+21)
            events.drawText(x+65,y+16,kind)
            hitAreas.append((x,y,w,42,lambda k=str(i+1):performAction(k)))
        actionButton(x,206,w,30,'Generate asteroid belt','b')
    elif activePanel=='Objects':
        global bodyPage
        bodyPage=min(bodyPage,max(0,(len(state['bodies'])-1)//10))
        page=bodyPage
        for i,b in enumerate(state['bodies'][page*10:page*10+10]):
            button(x,596-i*34,w,30,f"{b['kind']} #{b['id']}",lambda bid=b['id']:selectBody(bid),b['id']==state['selected'])
        button(x,224,118,30,'Previous page',lambda:changeBodyPage(-1))
        button(x+124,224,124,30,'Next page',lambda:changeBodyPage(1))
        actionButton(x,186,w,30,'Delete selected','x')
    elif activePanel=='Edit':
        b=bodies.getSelectedBody(state)
        events.drawText(x,613,'Pause to edit; arrows move X/Y.')
        # Every property is directly adjustable, without selecting a mode first.
        for i,(label,mode,minus,plus,field) in enumerate([
            ('X',0,'s','w','x'),('Y',0,'a','d','y'),('Z',0,'q','e','z'),
            ('VX',1,'s','w','vx'),('VY',1,'a','d','vy'),('VZ',1,'q','e','vz'),
            ('Mass',2,'s','w','mass'),('Radius',3,'s','w','radius'),
            ('Resistance',4,'s','w','resistance'),('Belt radius',5,'s','w','beltRadius')]):
            y=580-i*32
            value=state[field] if mode==5 else (b[field] if b else None)
            events.drawText(x,y+9,label)
            events.drawText(x+79,y+9,'--' if value is None else f'{value:.2f}')
            locked=mode==3 and b and b['kind']=='Black hole'
            if locked: events.drawText(x+170,y+9,'Mass linked')
            else:
                button(x+167,y,35,27,'-',lambda m=mode,k=minus:editProperty(m,k))
                button(x+209,y,39,27,'+',lambda m=mode,k=plus:editProperty(m,k))
        actionButton(x,230,w,28,'Set selected as orbit center','i')
        actionButton(x,197,w,28,'Calculate circular velocity','o')
    elif activePanel=='Experiments':
        for i,(key,label) in enumerate(experimentNames):
            button(x,603-i*23,w,21,label,lambda key=key:loadExperiment(key),state['experiment']==label)
    elif activePanel=='View':
        for i,(label,key,field) in enumerate([('Trails','t','showTrails'),('Velocity','v','showVelocity'),('Acceleration','h','showAcceleration'),('Force','j','showForce'),('Prediction (approx.)','k','showPrediction'),('Reference grid','l','showGrid'),('Follow selected','f','follow')]):
            actionButton(x,596-i*36,w,32,label+(' ON' if state[field] else ' OFF'),key,state[field])
        actionButton(x,330,120,30,'Zoom in','+'); actionButton(x+126,330,120,30,'Zoom out','-')
        for i,(label,key) in enumerate([('Orbit left',GLUT_KEY_LEFT),('Orbit right',GLUT_KEY_RIGHT),('Elevate',GLUT_KEY_UP),('Lower',GLUT_KEY_DOWN)]):
            button(x+(i%2)*126,288-(i//2)*35,120,30,label,lambda key=key:orbitCamera(key))
    elif activePanel=='Actions':
        for i,(label,key) in enumerate([('Trigger supernova','u'),('Remove Sun','y'),('Delete selected','x'),('Generate asteroid belt','b'),('Set orbit center','i'),('Circular orbit velocity','o'),('Clear universe','r')]):
            actionButton(x,596-i*39,w,34,label,key)
    else:
        for i,line in enumerate(['Click a body to select it.','Pause; drag body; release to glide.','Drag empty space; release to ease orbit.','Right click: follow selected body.','Edit: +/- beside each property.','Arrows move world X/Y.','Experiments load paused.','View controls zoom and overlays.','All physics is illustrative.']):
            events.drawText(x,600-i*25,line)
        button(x,230,w,30,'Calibrate mouse (C)',startCalibration)


def drawInterface():
    hitAreas.clear()
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity(); gluOrtho2D(0,windowWidth,0,windowHeight)
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    rectangle(0,742,1200,58,(.045,.075,.12))
    events.drawText(12,779,'COSMOS | '+state['experiment'],(.55,.8,1),GLUT_BITMAP_HELVETICA_18)
    events.drawText(12,754,f"Time {state['time']:.2f} | Bodies {len(state['bodies'])}/40 | G {state['G']:.1f}")
    actionButton(480,752,88,36,'Play' if state['paused'] else 'Pause',' ',not state['paused'])
    actionButton(574,752,60,36,'Step','n')
    actionButton(640,752,42,36,'- ',',')
    events.drawText(690,766,f"{state['speed']}x")
    actionButton(730,752,42,36,'+ ','.')
    actionButton(778,752,112,36,'Gravity '+('ON' if state['gravity'] else 'OFF'),'g',state['gravity'])
    actionButton(896,752,62,36,'G -','['); actionButton(964,752,62,36,'G +',']')
    actionButton(1032,752,75,36,'Reset','r'); actionButton(1113,752,77,36,'Help','?')
    drawSidebar()
    rectangle(0,0,1200,bottomHeight,(.035,.055,.09))
    b=bodies.getSelectedBody(state)
    events.drawText(12,153,'SELECTED BODY',(.55,.8,1))
    if b:
        lines=[f"{b['kind']} #{b['id']} | {b['status']}",f"Mass {b['mass']:.2f} | Radius {b['radius']:.2f} | Resistance {b['resistance']:.2f}", 'Position: '+', '.join(f"{b[k]:.1f}" for k in 'xyz'),'Velocity: '+', '.join(f"{b['v'+k]:.1f}" for k in 'xyz')+f" | Speed {events.speed(b):.1f}",f"Capture radius {b['captureRadius']:.2f}" if b['kind']=='Black hole' else f"Heat {b['heat']:.2f} | Stretch {b['stretch']:.2f}"]
        for i,line in enumerate(lines): events.drawText(12,134-i*17,line)
    else: events.drawText(12,134,'No body selected. Open Create.')
    events.drawText(12,44,f"Camera: {'FOLLOW' if state['follow'] else 'OVERVIEW'} | Belt radius {state['beltRadius']:.0f}")
    events.drawText(12,27,state['eclipse'] or 'Eclipse: no alignment',(.9,.75,.3))
    events.drawText(12,10,'Click body; drag to move. C: calibrate mouse. Newtonian model.',(.6,.67,.76))
    events.drawText(590,153,'EVENTS / EXPERIMENT RESULTS',(.55,.8,1))
    events.drawText(590,135,' '.join(f"{k[:3]}:{v}" for k,v in state['counts'].items()))
    for i,line in enumerate(state['log'][-3:]): events.drawText(590,118-i*15,line[:88])
    for i,(label,r) in enumerate(list(state['reports'].items())[-3:]):
        events.drawText(590,70-i*15,f"{label}: dmin {r['closest']:.1f} peak {r['peak']:.1f} | {r['outcome']}"[:90],(.9,.75,.3))
    t=state['slingshot']
    if t:
        entry='--' if t['entry'] is None else f"{t['entry']:.1f}"
        exitSpeed='--' if t['exit'] is None else f"{t['exit']:.1f}"
        events.drawText(590,10,f'Flyby speed: entry {entry} / exit {exitSpeed}')
    if calibrationClicks is not None:
        rectangle(0,0,windowWidth,windowHeight,(.035,.055,.09))
        x,y=calibrationTargets[len(calibrationClicks)]
        events.drawText(25,690,'Mouse alignment: click the center of the cross. Esc cancels.')
        events.drawText(25,665,f'Target {len(calibrationClicks)+1} of 2')
        rectangle(x-18,y-2,36,4,(1,.8,.2)); rectangle(x-2,y-18,4,36,(1,.8,.2))
    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)


def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    global sceneCamera,sceneBodies
    left=round(sidebarWidth*canvasWidth/windowWidth)
    bottom=round(bottomHeight*canvasHeight/windowHeight)
    top=round((windowHeight-topHeight)*canvasHeight/windowHeight)
    glViewport(left,bottom,canvasWidth-left,top-bottom)
    bodies.setupCamera(state,canvasWidth-left,top-bottom)
    sceneCamera=cameraFrame()
    sceneBodies=[]
    for b in state['bodies']:
        projected=projectBody(b,sceneCamera)
        if projected is not None: sceneBodies.append(projected)
    bodies.drawStarfield(state)
    bodies.drawGrid(state)
    physics.drawMotion(state)
    bodies.drawBodies(state,quadric)
    events.drawEffects(state)
    glViewport(0,0,canvasWidth,canvasHeight)
    drawInterface()
    glutSwapBuffers()


def main():
    global quadric,lastTime
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(canvasWidth,canvasHeight)
    glutInitWindowPosition(30,30)
    glutCreateWindow(b'Cosmos - Interactive 3D Universe')
    quadric=gluNewQuadric()
    physics.loadPreset(state,'1')
    refreshScene()
    lastTime=time.monotonic()
    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)
    glutMainLoop()


if __name__=='__main__':
    main()
