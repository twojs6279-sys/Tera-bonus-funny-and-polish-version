"""Żart w dwóch aktach. Paint i niebieskie okno bez ingerencji w system."""
import ctypes as c
from ctypes import wintypes as w
import math
import os
import struct
import subprocess
import tempfile
import time

TITLE = "Jebanko.chuj"
QUESTION = "Run Didlo?"
IDYES, IDNO = 6, 7
PAINT_SECONDS = 4.5
BLUE_SECONDS = 6.0
LINES = ("Dildo przejmuje", "twój komputer!")


def shake(t):
    dx = round(13 * math.sin(t * 52) * max(0, 1-t/.55)**2)
    return dx, round(255 * min(1, max(0, (1.95-t)/.55)))


def progress(t):
    return min(100, max(0, int(100 * t / (BLUE_SECONDS-1.3))))


def show_in_paint(data, system_dir):
    # Osobny nowy plik. Nie dotykamy wcześniejszych rysunków ani okien Paint.
    with tempfile.NamedTemporaryFile(prefix="TeraBonus-", suffix=".bmp", delete=False) as f:
        f.write(data)
    try:
        subprocess.Popen([os.path.join(system_dir, "mspaint.exe"), f.name])
    except OSError:
        try:
            os.unlink(f.name)
        except OSError:
            pass
        raise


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

    message = api(U,'MessageBoxW',I,H,S,S,w.UINT)
    answer = message(None,QUESTION,TITLE,0x04 | 0x30 | 0x100)
    if answer not in (IDYES,IDNO):
        return
    yes = answer == IDYES
    default = api(U,'DefWindowProcW',L,H,w.UINT,W,L)
    instance = api(K,'GetModuleHandleW',H,S)(None)
    load_cursor = api(U,'LoadCursorW',H,H,P)
    register = api(U,'RegisterClassW',w.ATOM,P)
    create = api(U,'CreateWindowExW',H,D,S,S,D,I,I,I,I,H,H,H,P)
    adjust = api(U,'AdjustWindowRectEx',I,P,D,I,D)
    metric = api(U,'GetSystemMetrics',I,I)
    show = api(U,'ShowWindow',I,H,I)
    timer = api(U,'SetTimer',W,H,W,w.UINT,P)
    kill = api(U,'KillTimer',I,H,W)
    move = api(U,'SetWindowPos',I,H,H,I,I,I,I,w.UINT)
    opacity = api(U,'SetLayeredWindowAttributes',I,H,D,w.BYTE,D)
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
    system_dir = api(K,'GetSystemDirectoryW',w.UINT,P,w.UINT)
    foreground = api(U,'SetForegroundWindow',I,H)
    sw, sh = metric(0), metric(1)
    width, height = (sw, sh) if yes else (416, 184)
    # Zwykłe okno bez ramek na głównym ekranie. Alt+Tab i Alt+F4 pozostają aktywne.
    style, ex = (0x80000000, 0) if yes else (0x00C80000, 0x00080000)
    rect = w.RECT(0,0,width,height)
    if not yes:
        adjust(c.byref(rect),style,False,ex)
    ww, wh = rect.right-rect.left, rect.bottom-rect.top
    x, y = (sw-ww)//2, (sh-wh)//2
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

    def render(dc,t):
        white = rgb(255,255,255)
        if not yes:
            box(dc,0,0,width,height,white)
            label(dc,"Anulowano",(0,23,width,59),25,rgb(198,46,57),600,center=True)
            label(dc,"Didlos ci rozjebal odbyt i zwalił konia.",(0,61,width,97),16,rgb(34,40,49),center=True)
            label(dc,"Do rozjebania!",(0,121,width,157),14,rgb(91,100,114),center=True)
            return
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
                foreground(hwnd)
            t = time.monotonic()-start
            if t >= (BLUE_SECONDS if yes else 1.95):
                destroy(hwnd)
                return 0
            if not yes:
                dx,alpha = shake(t)
                if t <= .65:
                    move(hwnd,None,x+dx,y,0,0,0x15)
                opacity(hwnd,0,alpha,2)
            invalidate(hwnd,None,False)
            return 0
        if msg in (0x10,0x202) or (msg == 0x100 and wp in (13,27,32)):
            destroy(hwnd)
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
    try:
        if not register(c.byref(cls)):
            raise c.WinError(c.get_last_error())
        hwnd = create(ex,name,TITLE,style,x,y,ww,wh,None,None,instance,None)
        if not hwnd:
            raise c.WinError(c.get_last_error())
        if yes:
            try:
                directory = c.create_unicode_buffer(32768)
                if not 0 < system_dir(directory,len(directory)) < len(directory):
                    raise OSError("Brak chujasosa systemowego")
                show_in_paint(paint_card(),directory.value)
                reveal = time.monotonic()+PAINT_SECONDS
            except OSError:
                # Komputer bez Paint. Pozwól zamknąć pokaz przed drugą częścią.
                if message(None," ".join(LINES),TITLE,0x41) != 1:
                    destroy(hwnd)
                    return
                reveal = time.monotonic()
        else:
            start = time.monotonic()
            if not opacity(hwnd,0,255,2):
                destroy(hwnd)
                return
            show(hwnd,5)
        if not timer(hwnd,1,60 if yes else 16,None):
            destroy(hwnd)
            raise OSError("Nie udało się uruchomić Chuja sorrka memorka")
        msg = c.create_string_buffer(c.sizeof(w.MSG) + 8)
        while get(c.byref(msg),None,0,0)>0:
            translate(c.byref(msg))
            dispatch(c.byref(msg))
    finally:
        for obj in [*fonts.values(),*brushes.values()]:
            delete(obj)


if __name__ == "__main__":
    try:
        run()
    except Exception as error:
        c.windll.user32.MessageBoxW(None,"To nie dildo Nie udało się kupic 300metrowego dildosa.\n"+str(error),TITLE,0x40)
