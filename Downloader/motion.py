from math import sin, cos, pi
from PyQt6.QtCore import Qt, QPointF, QRectF, QRect, QElapsedTimer
from PyQt6.QtGui import (QPainter, QColor, QPainterPath, QPen, QPolygonF,
                        QLinearGradient, QRadialGradient, QFont)
from PyQt6.QtWidgets import QProgressBar


def draw_waves(p, w, h, seconds, field):
    """Two drifting ridgelines. All coordinates are logical pixels."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setClipRect(0, 155, w, h)
    p.translate(0, 155)
    h = max(1, h - 155)
    t = seconds * .62
    color = QColor("#fff0a3" if field else "#63e2cf")
    if not field:
        glow = QRadialGradient(w*(.55+.26*sin(t*.57)),h*.64,w*.54)
        glow.setColorAt(0,QColor(24,142,159,52))
        glow.setColorAt(1,QColor(26,74,166,0))
        p.fillRect(QRectF(0,0,w,h),glow)
        fade=QLinearGradient(0,0,0,min(110,h*.3))
        fade.setColorAt(0,QColor("#10151f"))
        fade.setColorAt(1,QColor(16,21,31,0))
        p.fillRect(QRectF(0,0,w,h),fade)
    for i in range(32 if field else 23):
        k = i/(31 if field else 22)
        a = sin(t + 2.7*k)
        b = cos(t*.81 - k*2.6)
        c = sin(.56*t - 2*k)
        line = QPainterPath(QPointF(-2,h*(.43+.46*k+.13*a)))
        mid=.54+.055*sin(t*.55)
        slope=-.20+.22*cos(t+k*3)
        line.cubicTo(w*.22,h*(.17+.61*k+.21*b),
                     w*(mid-.19),h*(.56+.22*k+.16*c-slope),
                     w*mid,h*(.56+.22*k+.16*c))
        line.cubicTo(w*(mid+.19),h*(.56+.22*k+.16*c+slope),
                     w*.87,h*(.14+.68*k-.12*c),
                     w+2,h*(.34+.57*k+.17*a))
        ink = QColor(color)
        if not field:
            ink.setBlueF(.86+.14*k)
            ink.setGreenF(.88-.38*k)
        ink.setAlpha((60 if i%6==0 else 28) if field else int(22+23*(1-k)))
        p.setPen(QPen(ink,1.0))
        p.drawPath(line)
        if i in (6,18):
            f=(t*.072+i*.037)%1
            dot=line.pointAtPercent(f)
            ink.setAlpha(170)
            p.setPen(QPen(ink,3,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
            p.drawPoint(dot)
    p.restore()


from PyQt6.QtCore import QTimer, QAbstractAnimation
from PyQt6 import sip


class FrameClock(QTimer):
    """One 60 Hz timeline, skipping late frames instead of queuing repaints."""
    FPS = 60

    def __init__(self, window):
        super().__init__(window)
        self.setTimerType(Qt.TimerType.PreciseTimer)
        self.setSingleShot(True)
        self.epoch = QElapsedTimer()
        self.animations = {}
        self.timeout.connect(self.pulse)

    def start(self):
        if not self.isActive():
            self.next_frame = 0
            self.epoch.start()
            super().start(1)

    def pulse(self):
        ns = self.epoch.nsecsElapsed()
        frame = max(self.next_frame + 1, ns * self.FPS // 1000000000 + 1)
        self.next_frame = frame
        delay = (frame * 1000000000 // self.FPS - ns + 999999) // 1000000
        super().start(max(1, delay))
        self.advance()
        self.parent().tick()

    def play(self, anim):
        anim.start()
        if not self.parent().motion:
            anim.setCurrentTime(anim.duration())
            return
        anim.pause()
        self.animations[anim] = self.parent().clock.elapsed()

    def advance(self, finish=False):
        now = self.parent().clock.elapsed()
        for anim, started in tuple(self.animations.items()):
            if sip.isdeleted(anim) or anim.state() == QAbstractAnimation.State.Stopped:
                self.animations.pop(anim, None)
                continue
            ms = anim.duration() if finish else now-started
            if ms >= anim.duration():
                self.animations.pop(anim, None)
            anim.setCurrentTime(min(ms, anim.duration()))


def draw_crystal(p, t, size=1.0):
    """Perspective projection of a cut, inverted crystal rotating around Y."""
    p.save()
    p.scale(size,size)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    yaw = t * 2*pi/2.8
    tilt = .28 + .065*sin(yaw*2)
    def project(x,y,z):
        u=x*cos(yaw)+z*sin(yaw)
        v=z*cos(yaw)-x*sin(yaw)
        depth=v*cos(tilt)-y*sin(tilt)
        k=60/(60-depth)
        return QPointF(u*k,(y*cos(tilt)+v*sin(tilt))*k), depth
    def ring(radius,h,offset):
        return [project(radius*cos(i*pi/3+offset),h,radius*.65*sin(i*pi/3+offset)) for i in range(6)]
    table=ring(7.8,-6.1,.11)
    rim=ring(12,-3.6,0)
    waist=ring(6.4,1.4,.22)
    tip=project(0,9.3,0)
    faces=[]
    def facet(vertices, color):
        faces.append((sum(v[1] for v in vertices)/len(vertices),QPolygonF([v[0] for v in vertices]),color))
    facet(table,QColor("#f5f7f9"))
    for i in range(6):
        j=(i+1)%6
        normal=sin((i+.5)*pi/3-yaw)
        shine=max(0,cos((i+.5)*pi/3-yaw-1.04))**12
        l=int(48+max(0,normal)*72+120*shine)
        facet([table[i],table[j],rim[j],rim[i]],QColor(min(255,l+94),min(255,l+99),min(255,l+105)))
        facet([rim[i],rim[j],waist[i]],QColor(l,l+4,l+8))
        facet([rim[j],waist[j],waist[i]],QColor(l//2,l//2+5,l//2+12))
        facet([waist[i],waist[j],tip],QColor(l//3+12,l//3+16,l//3+22))
    for _,poly,color in sorted(faces,key=lambda f:f[0]):
        p.setBrush(color)
        p.setPen(QPen(color,.45))
        p.drawPolygon(poly)
    front=max(range(6),key=lambda i:rim[i][1])
    p.setPen(QPen(QColor(255,245,182,215),.85))
    p.drawLine(rim[front][0],waist[front][0])
    p.setPen(QPen(QColor(255,255,255,230),1))
    p.drawLine(rim[front][0],rim[(front+1)%6][0])
    p.restore()


class TransferBar(QProgressBar):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.setFixedHeight(28)
        self.from_value = self.goal = 0
        self.elapsed = QElapsedTimer()
        self.elapsed.start()
        self.valueChanged.connect(self.retarget)

    def fraction(self):
        if not getattr(self.window(),"motion",True):
            return self.goal
        u = min(1, self.elapsed.elapsed()/270)
        return self.goal + (self.from_value-self.goal)*(1-u)**3

    def retarget(self, value):
        self.from_value = self.fraction()
        self.goal = max(0,value)/100
        if self.goal < self.from_value or value in (0,100):
            self.from_value = self.goal
        self.elapsed.restart()
        self.update()

    def paintEvent(self, event):
        win = self.window()
        field = getattr(win,"field",False)
        t = win.seconds() if hasattr(win,"seconds") else 0
        active = self.owner.state in ("downloading","restarting")
        work = active and getattr(self.owner.download_worker,"processing",False)
        waiting = self.owner.state == "stalled"
        value = max(0, self.value())
        accent = QColor("#ffe12c" if field else "#69e4c3")
        if self.owner.state=="failed":
            accent=QColor("#ff949d")
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        face=QFont("Segoe UI")
        face.setPixelSize(12)
        face.setBold(True)
        p.setFont(face)
        w=self.width()
        y=self.height()//2
        p.setPen(accent if active or value==100 else QColor("#b9c4d0"))
        p.drawText(QRect(0,0,42,self.height()),Qt.AlignmentFlag.AlignVCenter,f"{value}%")
        x=46
        end=w-(149 if active or waiting else 6)
        length=max(1,end-x)
        fill=self.fraction()*length
        if field:
            p.setPen(QPen(QColor("#e6e6e6"),1.5))
            for loc,d in ((x-4,1),(end+4,-1)):
                p.drawLine(loc,y-6,loc,y+6)
                for dy in (-6,6):
                    p.drawLine(loc,y+dy,loc+d*3,y+dy)
            p.save()
            p.setClipRect(QRectF(x,y-2,length,4))
            p.fillRect(QRectF(x,y-2,length,4),QColor("#383a3a"))
            p.setPen(QPen(QColor("#737575"),2))
            offset=int(t*22)%7 if active else 0
            for j in range(x-10+offset,end+4,7):
                p.drawLine(j,y+3,j+5,y-3)
            p.restore()
            p.fillRect(QRectF(x,y-2,fill,4),QColor("#f8f9f4"))
            if fill>1:
                p.fillRect(QRectF(x+fill-2,y-4,3,8),accent)
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#0b1421"))
            p.drawRoundedRect(QRectF(x,y-4,length,8),4,4)
            if fill>0:
                grad=QLinearGradient(x,0,x+fill,0)
                grad.setColorAt(0,QColor("#27999e"))
                grad.setColorAt(1,accent)
                p.setBrush(grad)
                p.drawRoundedRect(QRectF(x,y-4,fill,8),4,4)
        if active and fill>2:
            beam=x+(fill+94)*((t*.63)%1)-47
            light=QLinearGradient(beam-47,0,beam+47,0)
            for n,alpha in [(0,0),(.5,175),(1,0)]:
                light.setColorAt(n,QColor(255,255,255,alpha))
            p.fillRect(QRectF(x,y-2,fill,4),light)
        if active or waiting:
            text = "ОЖИДАНИЕ" if waiting else ("ОБРАБОТКА" if work else ("NOW LOADING" if field else "Загрузка"))
            p.setPen(QColor("#eff3fa"))
            p.drawText(QRect(end+12,0,108,self.height()),Qt.AlignmentFlag.AlignCenter,text)
            p.translate(w-15,y)
            if waiting:
                p.setPen(QPen(accent,3))
                for j in (-3,3):
                    p.drawLine(j,-5,j,5)
            elif field:
                draw_crystal(p,t)
            else:
                p.setPen(Qt.PenStyle.NoPen)
                for j in range(3):
                    p.setBrush(accent)
                    p.drawEllipse(QPointF(j*7-7,3*sin(6*t-j*1.2)),2.15,2.15)
        p.end()
