from math import sin
from PyQt6.QtCore import Qt, QRectF, QRect, QPointF, QElapsedTimer
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QFont, QPolygonF, QLinearGradient
from PyQt6.QtWidgets import QWidget


def backdrop(p, rect, field, photo=None):
    w, h = rect.width(), rect.height()
    p.fillRect(rect, QColor("#141618" if field else "#10151f"))
    if photo and not photo.isNull():
        scale = max(w/photo.width(), h/photo.height())
        if scale:
            crop = QRectF(0, 0, w/scale, h/scale)
            crop.moveCenter(QRectF(photo.rect()).center())
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.drawPixmap(QRectF(rect), photo, crop)
            p.fillRect(rect, QColor(6, 10, 16, 125))
            return
    if not field:
        return
    p.setPen(QColor(215,220,225,10))
    for x in range(0,w,44):
        p.drawLine(x,0,x,h)
    for y in range(0,h,44):
        p.drawLine(0,y,w,y)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
def emblem(p,x,y,size,field,phase=None):
    p.save()
    p.translate(x,y)
    p.scale(size/100,size/100)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    accent = QColor("#ffe12c" if field else "#69e4c3")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(accent)
    if field:
        p.drawPolygon(QPolygonF([QPointF(a,b) for a,b in
            [(-50,-50),(30,-50),(50,-30),(50,50),(-30,50),(-50,30)]]))
    else:
        p.drawRoundedRect(QRectF(-50,-50,100,100),24,24)
    p.setPen(QPen(QColor("#10161e"),8,Qt.PenStyle.SolidLine,
                  Qt.PenCapStyle.FlatCap if field else Qt.PenCapStyle.RoundCap))
    for line in [(0,-29,0,12),(-19,-3,0,16),(0,16,19,-3),(-22,30,22,30)]:
        p.drawLine(*line)
    if phase is not None:
        p.setPen(QPen(QColor(255,255,255,36),3))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(-70,-70,140,140))
        p.setPen(QPen(accent,4))
        p.drawArc(QRectF(-70,-70,140,140),int(-phase*16),100*16)
    p.restore()


class Artwork(QWidget):
    def __init__(self,parent,mode):
        super().__init__(parent)
        self.mode = mode
        self.clock = QElapsedTimer()
        self.clock.start()
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, mode=="card")

    def checking(self,active):
        self.mode = "check" if active else "empty"
        self.update()

    def mousePressEvent(self,event):
        if self.mode=="splash":
            self.hide()
        else:
            super().mousePressEvent(event)

    def paintEvent(self,event):
        p=QPainter(self)
        field=getattr(self.window(),"field",False)
        w,h=self.width(),self.height()
        accent=QColor("#ffe12c" if field else "#69e4c3")
        phase=self.clock.elapsed()*.28 if getattr(self.window(),"motion",True) else 0
        def label(y,text,size,color,bold=False):
            font=QFont("Segoe UI")
            font.setPixelSize(size)
            font.setBold(bold)
            p.setFont(font)
            p.setPen(QColor(color))
            p.drawText(QRect(0,int(y)-22,w,44),Qt.AlignmentFlag.AlignCenter,text)
        if self.mode=="logo":
            emblem(p,w/2,h/2,36,field)
        elif self.mode=="splash":
            backdrop(p,self.rect(),field)
            emblem(p,w/2,h/2-42,112,field)
            label(h/2+65,"Video Downloader",30,"#f7f8fa",True)
            p.fillRect(w//2-100,h//2+106,200,3,QColor("#353940"))
            p.fillRect(w//2-100,h//2+106,min(200,self.clock.elapsed()//5),3,accent)
        elif self.mode=="card":
            p.fillRect(self.rect(),QColor("#202225" if field else "#192230"))
            emblem(p,w/2,h/2-16,42,field,phase)
            label(h/2+32,"Проверяем ссылку…",14,"#f4f5f8")
        else:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QColor("#53554e" if field else "#34445c"))
            p.setBrush(QColor(14,17,22,78) if field or getattr(self.window(),"photo",None) else QColor(20,28,41,92))
            r=2 if field else 18
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1,1,-1,-1),r,r)
            if field:
                p.setPen(QPen(accent,2))
                for x,y,dx,dy in [(2,2,1,1),(w-2,h-2,-1,-1),(w-2,2,-1,1),(2,h-2,1,-1)]:
                    p.drawLine(x,y,x+dx*16,y)
                    p.drawLine(x,y,x,y+dy*16)
            checking=self.mode=="check"
            emblem(p,w/2,h/2-36,56,field,phase if checking else None)
            label(h/2+30,"Проверяем ссылку…" if checking else "Добавьте первое видео",21,"#f7f8fa",True)
            label(h/2+62,"Получаем название и доступные форматы" if checking else "Вставьте ссылку и нажмите «Добавить»",14,"#c6cdd8")
        p.end()


class LoadingOverlay(Artwork):
    def __init__(self,parent):
        super().__init__(parent,"card")
