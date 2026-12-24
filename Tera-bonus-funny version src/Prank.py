"""Żart w dwóch aktach. Paint i niebieskie okno bez ingerencji w system."""
import ctypes as c
from ctypes import wintypes as w
import math
import os
import struct
import subprocess
import tempfile
import time
import ksztalty

TITLE = "Jebanko.chuj"
QUESTION = "Run Didlo?"
IDYES, IDNO = 6, 7
PAINT_SECONDS = 10.0
BLUE_SECONDS = 240
LINES = ("Dildo przejmuje", "twój komputer!")


def progress(t):
    return min(100, max(0, int(100 * t / (BLUE_SECONDS-1.3))))


def show_in_paint(data):
    # Osobny nowy plik. Nie dotykamy wcześniejszych rysunków ani okien Paint.
    with tempfile.NamedTemporaryFile(prefix="TeraBonus-", suffix=".bmp", delete=False) as f:
        f.write(data)
    try:
        subprocess.Popen(["mspaint.exe", f.name])
    except OSError:
        try:
            os.unlink(f.name)
        except OSError:
            pass
        raise
    return f.name


def run():
    from ctypes import WINFUNCTYPE
    U, G, K = (c.WinDLL(name, use_last_error=True) for name in ("user32", "gdi32", "kernel32"))
    H, I, D, S, P = w.HANDLE, w.INT, w.DWORD, w.LPCWSTR, c.c_void_p
    L, W = c.c_ssize_t, c.c_size_t
    Proc = WINFUNCTYPE(L, H, w.UINT, W, L)

    class WindowClass(c.Structure):
        _fields_ = [('style',w.UINT), ('proc',Proc), ('clsExtra',I), ('wndExtra',I),
                    ('instance',H), ('icon',H), ('cursor',H), ('background',H),
                    ('menu',S), ('name',S)]

    class Paint(c.Structure):
        _fields_ = [('dc',H), ('erase',I), ('rect',w.RECT), ('restore',I),
                    ('incUpdate',I), ('reserved',w.BYTE*32)]

    def api(lib, name, result, *args):
        f = getattr(lib, name)
        f.restype, f.argtypes = result, args
        return f

    api(U,'SetProcessDPIAware',I)()
    message = api(U,'MessageBoxW',I,H,S,S,w.UINT)
    answer = message(None,QUESTION,TITLE,0x04 | 0x30 | 0x100)
    if answer not in (IDYES,IDNO):
        return
    # "Tak" i "Nie" prowadzą do tego samego pokazu.
    default = api(U,'DefWindowProcW',L,H,w.UINT,W,L)
    instance = api(K,'GetModuleHandleW',H,S)(None)
    load_cursor = api(U,'LoadCursorW',H,H,P)
    register = api(U,'RegisterClassW',w.ATOM,P)
    create = api(U,'CreateWindowExW',H,D,S,S,D,I,I,I,I,H,H,H,P)
    metric = api(U,'GetSystemMetrics',I,I)
    show = api(U,'ShowWindow',I,H,I)
    timer = api(U,'SetTimer',W,H,W,w.UINT,P)
    kill = api(U,'KillTimer',I,H,W)
    move = api(U,'SetWindowPos',I,H,H,I,I,I,I,w.UINT)
    destroy = api(U,'DestroyWindow',I,H)
    quit_loop = api(U,'PostQuitMessage',None,I)
    invalidate = api(U,'InvalidateRect',I,H,P,I)
    begin = api(U,'BeginPaint',H,H,P)
    end = api(U,'EndPaint',I,H,P)
    fill = api(U,'FillRect',I,H,P,H)
    draw = api(U,'DrawTextW',I,H,S,I,P,w.UINT)
    get = api(U,'GetMessageW',I,P,H,w.UINT,w.UINT)
    translate = api(U,'TranslateMessage',I,P)
    dispatch = api(U,'DispatchMessageW',L,P)
    make_dc = api(G,'CreateCompatibleDC',H,H)
    bitmap = api(G,'CreateCompatibleBitmap',H,H,I,I)
    blit = api(G,'BitBlt',I,H,I,I,I,I,H,I,I,D)
    delete_dc = api(G,'DeleteDC',I,H)
    delete = api(G,'DeleteObject',I,H)
    select = api(G,'SelectObject',H,H,H)
    font = api(G,'CreateFontW',H,I,I,I,I,I,D,D,D,D,D,D,D,D,S)
    brush = api(G,'CreateSolidBrush',H,D)
    text_color = api(G,'SetTextColor',D,H,D)
    background = api(G,'SetBkMode',I,H,I)
    rgb = w.RGB
    dib = api(G,'CreateDIBSection',H,H,P,w.UINT,P,H,D)
    flush = api(G,'GdiFlush',I)
    foreground = api(U,'SetForegroundWindow',I,H)
    width, height = metric(0), metric(1)
    # Zwykłe okno bez ramek na głównym ekranie. Alt+Tab pozostaje aktywne.
    style, ex = 0x80000000, 0
    brushes, fonts = {}, {}

    def box(dc,a,b,r,s,color):
        if color not in brushes:
            brushes[color] = brush(color)
        fill(dc,c.byref(w.RECT(a,b,r,s)),brushes[color])

    def label(dc,value,area,size,color,weight=400,face="Segoe UI",center=False):
        key = (size,weight,face)
        if key not in fonts:
            fonts[key] = font(-size,0,0,0,weight,0,0,0,1,0,0,4,0,face)
        old = select(dc,fonts[key])
        try:
            background(dc,1)
            text_color(dc,color)
            draw(dc,value,-1,c.byref(w.RECT(*area)),0x824 | int(center))
        finally:
            select(dc,old)

    def paint_card():
        # Windows GDI rysuje w pamięci na białym płótnie BMP (24 bity, bez alfy).
        a,b = 640,300
        count = a*b*3
        header = struct.pack("<IiiHHIIiiII",40,a,b,1,24,0,count,3780,3780,0,0)
        info = c.create_string_buffer(header + bytes(4))
        dc = make_dc(None)
        if not dc:
            raise OSError("Brak kontekstu chuj")
        pixels = P()
        surface = dib(dc,info,0,c.byref(pixels),None,0)
        if not surface or not pixels.value:
            if surface:
                delete(surface)
            delete_dc(dc)
            raise OSError("Brak jebania")
        old = select(dc,surface)
        try:
            box(dc,0,0,a,b,rgb(255,255,255))
            for n,line in enumerate(LINES):
                top = 43+84*n
                label(dc,line,(0,top,a,top+87),64,rgb(213,23,36),700,"Comic Sans MS",True)
            for i in range(456):
                v = 229 + round(2*math.sin(i/30) - i/72)
                box(dc,92+i,v,93+i,v+5,rgb(213,23,36))
            flush()
            return struct.pack("<2sIHHI",b"BM",54+count,0,0,54)+header+c.string_at(pixels,count)
        finally:
            select(dc,old)
            delete(surface)
            delete_dc(dc)

    animation = ksztalty.Animation(api,G)

    def render(dc,t):
        if t < ksztalty.SECONDS:
            animation.draw(dc,t,width,height,box,label)
            return
        t -= ksztalty.SECONDS
        white = rgb(255,255,255)
        box(dc,0,0,width,height,rgb(0,117,209))
        ratio = min(width/1280,height/720)
        left = round((width-960*ratio)/2)
        top = round((height-580*ratio)/2)
        def line(value,dy,size,weight=350):
            y1 = top+round(dy*ratio)
            label(dc,value,(left,y1,width-8,y1+round(size*1.52*ratio)),
                  max(1,round(size*ratio)),white,weight)
        pct = progress(t)
        line(":)" if pct==100 else ":(",0,115,300)
        if pct < 100:
            line("Na komputerze wystąpił gejclub.",186,36)
            line("Trwa zbieranie informacji o modelu dildo.",242,32)
        else:
            line("To tylko chuj!",186,36,600)
            line("Komputer działa pojebanie.",242,32)
        line(f"Zdildosowano {pct}%",333,31)
        line("Kod jebania    DILDO_TAKEOVER",423,21,400)
        seconds = max(0, math.ceil(BLUE_SECONDS-t))
        line(f"To nie symulacja rozrywa ci odbyt   •   ChujSos   •   {seconds} s",518,19,400)

    @Proc
    def callback(hwnd,msg,wp,lp):
        nonlocal start
        if msg == 0x14:  # WM_ERASEBKGND
            return 1
        if msg == 0x0F and start is not None:  # WM_PAINT
            ps = Paint()
            target = begin(hwnd,c.byref(ps))
            dc = make_dc(target)
            bmp = bitmap(target,width,height)
            old = select(dc,bmp)
            try:
                render(dc,time.monotonic()-start)
                blit(target,0,0,width,height,dc,0,0,0x00CC0020)
            finally:
                select(dc,old)
                delete(bmp)
                delete_dc(dc)
                end(hwnd,c.byref(ps))
            return 0
        if msg == 0x113:  # WM_TIMER
            if start is None:
                if time.monotonic() < reveal:
                    return 0
                start = time.monotonic()
                show(hwnd,5)
                move(hwnd,-1,0,0,0,0,0x43)  # na wierzch
                move(hwnd,-2,0,0,0,0,0x43)  # zdejmij "zawsze na wierzchu"
                foreground(hwnd)
            if time.monotonic()-start >= ksztalty.SECONDS+BLUE_SECONDS:
                destroy(hwnd)
                return 0
            invalidate(hwnd,None,False)
            return 0
        if msg == 0x10:  # WM_CLOSE: ignoruj Alt+F4
            return 0
        if msg == 2:
            kill(hwnd,1)
            quit_loop(0)
            return 0
        return default(hwnd,msg,wp,lp)

    name = "TeraBonusTwojstaryWindow"
    cls = WindowClass(0,callback,0,0,instance,None,load_cursor(None,32512),None,None,name)
    start = None
    reveal = 0.0
    bmp_path = None
    try:
        if not register(c.byref(cls)):
            raise c.WinError(c.get_last_error())
        hwnd = create(ex,name,TITLE,style,0,0,width,height,None,None,instance,None)
        if not hwnd:
            raise c.WinError(c.get_last_error())
        try:
            bmp_path = show_in_paint(paint_card())
            reveal = time.monotonic()+PAINT_SECONDS
        except OSError:
            # Komputer bez Paint. Pozwól zamknąć pokaz przed drugą częścią.
            if message(None," ".join(LINES),TITLE,0x41) != 1:
                destroy(hwnd)
                return
            reveal = time.monotonic()
        if not timer(hwnd,1,25,None):
            destroy(hwnd)
            raise OSError("Nie udało się uruchomić Chuja sorrka memorka")
        msg = c.create_string_buffer(c.sizeof(w.MSG) + 8)
        while get(c.byref(msg),None,0,0)>0:
            translate(c.byref(msg))
            dispatch(c.byref(msg))
    finally:
        for obj in [*fonts.values(),*brushes.values()]:
            delete(obj)
        if bmp_path:
            try:
                os.unlink(bmp_path)
            except OSError:
                pass


if __name__ == "__main__":
    try:
        run()
    except Exception as error:
        c.windll.user32.MessageBoxW(None,"To nie dildo Nie udało się kupic 300metrowego dildosa.\n"+str(error),TITLE,0x40)