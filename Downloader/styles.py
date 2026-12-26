from theme import *

STYLE = f"""
QWidget {{background:{BACKGROUND}; color:{TEXT}; font: 14px "Segoe UI";}}
QLabel {{background:transparent;}}
QLabel#windowTitle {{font-size:24px; font-weight:700;}}
QLabel#heading {{font-size:19px; font-weight:600;}}
QLabel#logo {{background:{ACCENT}; color:#112733; border-radius:12px; font-size:26px; font-weight:bold;}}
QLabel#count {{color:{ACCENT}; background:#1B3939; padding:2px 9px; border-radius:10px; font-weight:bold;}}
QLabel#empty {{background:#141C29; border:1px dashed #35475E; border-radius:18px; color:{TEXT_SECONDARY}; font-size:18px;}}
QLineEdit {{background:{CARD}; border:1px solid #36465B; border-radius:11px; padding:10px 15px; selection-background-color:#345974;}}
QLineEdit:focus {{border-color:{ACCENT};}}
QPushButton {{background:#27354A; border:none; border-radius:10px; padding:9px 16px; font-weight:600;}}
QPushButton:hover {{background:#354962;}}
QPushButton:pressed {{background:#223044;}}
QPushButton#primary {{background:{ACCENT}; color:#0C2925; padding:6px 14px;}}
QPushButton#primary:hover {{background:#96F3D9;}}
QPushButton#primary:pressed {{background:#4CC4A9;}}
QPushButton#menuButton {{padding:0;}}
QPushButton:disabled, QPushButton#primary:disabled {{background:#243144; color:#90A2BB;}}
QWidget#downloadCard {{background:{CARD}; border:1px solid {CARD_BORDER}; border-radius:16px;}}
QWidget#downloadCard:hover {{background:{CARD_HOVER}; border-color:#435775;}}
QLabel#title {{font-size:16px; font-weight:600;}}
QLabel#author, QLabel#duration, QLabel#separator, QLabel#status {{color:{TEXT_SECONDARY}; font-size:13px;}}
QLabel#thumbnail {{background:#111927; border-radius:10px;}}
QProgressBar {{background:{PROGRESS_BACKGROUND}; border:0; border-radius:7px; text-align:center; font-size:12px; font-weight:600; min-height:16px;}}
QProgressBar::chunk {{background:#216F68; border-radius:7px;}}
QScrollBar:vertical {{background:transparent; width:9px;}}
QScrollBar::handle:vertical {{background:#35445B; border-radius:4px; min-height:32px;}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{height:0;}}
QFrame#popupMenu {{background:#202B3D; border:1px solid #40516A; border-radius:14px;}}
QPushButton#popupItem {{text-align:left; background:transparent; color:#E3EAF5; font-family:"Segoe UI"; font-size:14px; font-weight:500; padding:0 6px 0 42px; border-radius:8px;}}
QPushButton#popupItem[tone="accent"] {{color:{ACCENT};}}
QPushButton#popupItem[tone="danger"] {{color:#FFA2AA;}}
QPushButton#popupItem:hover {{background:#31425A;}}
QPushButton#popupItem[tone="danger"]:hover {{background:#493141;}}
QFrame#popupSeparator {{background:#3B485C; min-height:1px; max-height:1px; border:none; margin:0 8px;}}
"""


def appearance(field):
    base = STYLE + """
    QScrollArea, QWidget#listViewport, QWidget#listBody, QWidget#cardShell {background:transparent;}
    QPushButton#design {padding:9px 12px;}
    """
    if not field:
        return base
    import re
    colors = {
        "#10151F":"#141618", "#192230":"#232528", "#1C2838":"#292b2d",
        "#2E394C":"#464747", "#69E4C3":"#ffe12c", "#1B3939":"#38351d",
        "#27354A":"#313336", "#354962":"#424446", "#223044":"#292b2c",
        "#0C2925":"#131414", "#96F3D9":"#fff07a", "#4CC4A9":"#ebca00",
        "#216F68":"#85700a", "#202B3D":"#242628", "#40516A":"#56574f",
        "#31425A":"#393b3c", "#AABAD0":"#bfc1c1", "#36465B":"#555651",
        "#243144":"#303234", "#90A2BB":"#a5a6a2", "#435775":"#898254",
        "#0E1520":"#111213", "#111927":"#18191a", "#345974":"#74650e"
    }
    for old,new in colors.items():
        base=base.replace(old,new)
    return re.sub(r"border-radius:[0-9]+px", "border-radius:3px", base) + """
    QPushButton#design {color:#ffe12c; border-bottom:2px solid #ffe12c;}
    QLabel#heading {border-left:4px solid #ffe12c; padding-left:9px;}
    QLabel#windowTitle {letter-spacing:1px; font-size:22px;}
    QProgressBar::chunk {background:#84710b; border-bottom:3px solid #ffe12c;}
    """
