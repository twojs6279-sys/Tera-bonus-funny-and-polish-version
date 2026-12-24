"""Animacja Win32. Zwraca polecenia rysowania jednej klatki na podstawie czasu."""
import ctypes as c
from ctypes import wintypes as w
import math
import random

SECONDS = 4.0
DARK = (6, 8, 24)
BLUE = (0, 117, 209)
PALETTE = ((33, 225, 255), (255, 54, 121), (180, 110, 255),
           (255, 208, 54), (39, 255, 182), (255, 120, 63))


def smooth(x):
    x = max(0., min(1., x))
    return x*x*(3-2*x)


def mix(a, b, amount):
    return tuple(round(v+(u-v)*amount) for v,u in zip(a,b))


def geometry(sides, x, y, r, angle):
    # 0 oznacza okrąg, 10 to pięcioramienna gwiazda.
    if not sides:
        return (round(x-r), round(y-r), round(x+r), round(y+r))
    vertices = []
    for k in range(sides):
        dist = r*.48 if sides == 10 and k%2 else r
        a = angle + k*math.tau/sides
        vertices.append((round(x + dist*math.cos(a)), round(y + dist*math.sin(a))))
    return vertices + vertices[:1]


def particles():
    rng = random.Random(971)
    return [(math.tau*(i+rng.random())/36, rng.random(), rng.uniform(.72,1.31),
             rng.uniform(-2.6,2.6), (0,3,4,6,10)[i%5], PALETTE[i%len(PALETTE)])
            for i in range(36)]


OBJECTS = particles()


def frame(t, width, height):
    # Współrzędne zależą od czasu, dzięki czemu wolniejszy komputer nie wydłuża pokazu.
    p = max(0.,min(1.,t/SECONDS))
    cx, cy = width/2, height/2
    unit = min(width,height)/900
    diagonal = math.hypot(cx,cy)
    closing = smooth((p-.72)/.25)
    opening = smooth(p/.13)
    bg = mix(DARK,BLUE,smooth((p-.86)/.14))
    lines = []
    def add(shape,color,thickness):
        lines.append((shape,color,max(1,round(unit*thickness))))

    for angle,offset,speed,spin,sides,color in OBJECTS:
        # Dwa ślady za figurą, a potem jej jasny kontur.
        for lag,light in ((.026,.16),(.013,.39),(0,1.)):
            u = p-lag
            if u < 0:
                continue
            phase = (offset + speed*(u*1.1 + u*u*.62)) % 1
            glow = opening*smooth(phase/.14)*smooth((1-phase)/.18)*(1-closing)
            if glow < .025:
                continue
            a = angle + u*1.27 + closing*1.65 + phase*.28
            distance = (55*unit + diagonal*.97*phase**1.65)*opening*(1-closing)
            x, y = cx+math.cos(a)*distance, cy+math.sin(a)*distance
            r = (12 + 86*phase**1.75)*unit*opening*(1-closing)
            if r < 1 or x+r<0 or x-r>width or y+r<0 or y-r>height:
                continue
            coords = geometry(sides,x,y,r,angle+spin*u*4)
            add(coords,mix(bg,color,light*glow),2+phase*3)
    for i, shape in enumerate((6,4,3,0)):
        radius = (100-21*i)*unit*opening*(1-closing)*(1+.09*math.sin(13*p+i))
        if radius>1:
            add(geometry(shape,cx,cy,radius,(-1)**i*(4+i)*p),
                mix(bg,PALETTE[i],opening*(1-closing)),3)
    wipe = round((diagonal+3)*smooth((p-.865)/.135))
    return bg,lines,wipe


class Animation:
    def __init__(self,api,gdi):
        H,I,D,P = w.HANDLE,w.INT,w.DWORD,c.c_void_p
        self.pen = api(gdi,'CreatePen',H,I,I,D)
        self.select = api(gdi,'SelectObject',H,H,H)
        self.stock = api(gdi,'GetStockObject',H,I)
        self.delete = api(gdi,'DeleteObject',I,H)
        self.oval = api(gdi,'Ellipse',I,H,I,I,I,I)
        self.path = api(gdi,'Polyline',I,H,P,I)
        self.brush = api(gdi,'CreateSolidBrush',H,D)

    def draw(self,dc,t,width,height,box,label):
        bg,lines,wipe = frame(t,width,height)
        box(dc,0,0,width,height,w.RGB(*bg))
        previous = self.select(dc,self.stock(5))  # NULL_BRUSH
        try:
            for coords,color,thickness in lines:
                stroke = self.pen(0,thickness,w.RGB(*color))
                if not stroke:
                    continue
                old = self.select(dc,stroke)
                try:
                    if isinstance(coords,tuple):
                        self.oval(dc,*coords)
                    else:
                        pts = (w.POINT*len(coords))(*(w.POINT(x,y) for x,y in coords))
                        self.path(dc,pts,len(coords))
                finally:
                    self.select(dc,old)
                    self.delete(stroke)
            if wipe:
                cx,cy = width//2,height//2
                fill = self.brush(w.RGB(*BLUE))
                if fill:
                    self.select(dc,fill)
                    old = self.select(dc,self.stock(8))  # NULL_PEN
                    try:
                        self.oval(dc,cx-wipe,cy-wipe,cx+wipe+1,cy+wipe+1)
                    finally:
                        self.select(dc,old)
                        self.select(dc,self.stock(5))
                        self.delete(fill)
        finally:
            self.select(dc,previous)
        size = max(14,round(min(width,height)*.021))
        if t < SECONDS*.93:
            label(dc,"Nie ma dildosa na wyjscie chuj",(0,height-size*4,width,height-size),
                  size,w.RGB(241,246,255),500,center=True)
