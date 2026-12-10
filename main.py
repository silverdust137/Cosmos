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
state=bodies.newState()
quadric=None
lastTime=0.


def step(dt):
    state['time']+=dt
    physics.updatePhysics(state,dt)
    events.resolveEvents(state,dt)
    events.updateParticles(state,dt)
    physics.updateSlingshot(state)
    physics.sampleTrails(state,dt)


def idle():
    global lastTime
    now=time.monotonic()
    dt=max(0,min(.05,now-lastTime)); lastTime=now
    if not state['paused'] and dt>0:
        dt*=state['speed']
        count=max(1,math.ceil(dt/.01))
        for i in range(count): step(dt/count)
    glutPostRedisplay()


def keyboardListener(key,x,y):
    try: k=key.decode('ascii').lower()
    except (UnicodeError,AttributeError): return
    s=state
    if s['menu']:
        if k in ('p','\x1b'): s['menu']=False
        elif physics.loadPreset(s,k) or events.loadPreset(s,k):
            s['menu']=False; s['help']=False
            events.updateEnvironment(s)
            for b,a in zip(s['bodies'],physics.acceleration(s['bodies'],s['G'],s['gravity'])):
                b['ax'],b['ay'],b['az']=a
        glutPostRedisplay()
        return
    kinds={'1':'Star','2':'Rocky planet','3':'Gas planet','4':'Moon','5':'Asteroid','6':'Black hole','7':'Comet'}
    if k in kinds:
        s['paused']=True; bodies.addAtFreePosition(s,kinds[k])
    elif k=='\t': bodies.cycleSelected(s)
    elif k=='x': bodies.deleteSelected(s)
    elif k=='r': bodies.resetScene(s); bodies.message(s,'Universe cleared.')
    elif k==' ': s['paused']=not s['paused']
    elif k=='n' and s['paused']: step(.01)
    elif k in ',.':
        speeds=[.5,1,2,4]; index=speeds.index(s['speed']); s['speed']=speeds[max(0,min(3,index+(1 if k=='.' else -1)))]
    elif k=='m': s['editor']=(s['editor']+1)%len(bodies.editorFields)
    elif k in 'wsadqe' and len(k)==1:
        bodies.editSelected(s,k)
        t=s['trial']
        if t and s['time']==0:
            b=bodies.getBody(s,t['bodyId']); h=bodies.getBody(s,t['holeId'])
            if b and h:
                t['initialDistance']=t['closest']=physics.distance(b,h); t['peak']=events.speed(b); events.saveReport(s)
    elif k in ('+','='): s['cameraDistance']=max(45,s['cameraDistance']-25)
    elif k=='-': s['cameraDistance']=min(1100,s['cameraDistance']+25)
    elif k=='f' and bodies.getSelectedBody(s): s['follow']=not s['follow']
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
    elif k=='p': s['menu']=True; s['help']=False
    elif k=='?': s['help']=not s['help']
    events.updateEnvironment(s)
    for b,a in zip(s['bodies'],physics.acceleration(s['bodies'],s['G'],s['gravity'])):
        b['ax'],b['ay'],b['az']=a
    if s['showPrediction']: physics.predict(s)
    glutPostRedisplay()


def specialKeyListener(key,x,y):
    bodies.changeCamera(state,key); glutPostRedisplay()


def mouseListener(button,action,x,y):
    if button==GLUT_RIGHT_BUTTON and action==GLUT_DOWN and bodies.getSelectedBody(state):
        state['follow']=not state['follow']; glutPostRedisplay()


def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glViewport(0,0,windowWidth,windowHeight)
    bodies.setupCamera(state,windowWidth,windowHeight)
    bodies.drawStarfield(state)
    bodies.drawGrid(state)
    physics.drawMotion(state)
    bodies.drawBodies(state,quadric)
    events.drawEffects(state)
    events.drawHud(state,windowWidth,windowHeight)
    glutSwapBuffers()


def main():
    global quadric,lastTime
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(windowWidth,windowHeight)
    glutInitWindowPosition(30,30)
    glutCreateWindow(b'Cosmos - Interactive 3D Universe')
    quadric=gluNewQuadric()
    physics.loadPreset(state,'1')
    lastTime=time.monotonic()
    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)
    glutMainLoop()


if __name__=='__main__':
    main()
