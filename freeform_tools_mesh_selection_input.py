"""Cooperate with FreeCAD's native mouse navigation in the direct mesh editor.

The native viewer (including its navigation cube) gets the original press
and release. Only a left press delivered by Coin can arm an editor gesture.
Qt observes the end of that gesture, including missed Coin releases; it
never takes over native navigation or modifies the user's navigation style.
"""
import math
from PySide import QtCore
from freeform_tools_cage_input import BoxInput
from freeform_tools_paint_input import physical_left, is_viewport
from freeform_tools_commands import report

class MeshSelectionInput(BoxInput):
    def __init__(self,panel):
        self.pending=None
        self.navigation=False
        super().__init__(panel)

    def release(self):
        self.pending=None
        super().release()

    def arm_area(self,pos,ctrl):
        if self.navigation or self.owned:return
        # Defer the real stroke until movement/release: a left-first chord
        # must not paint or change selection before its second button arrives.
        self.pending=('area',tuple(pos),bool(ctrl))
        self.last=tuple(pos);self.owned=True;self.timer.start()

    def arm_click(self,pos,ctrl):
        if self.navigation:return
        self.pending=('click',tuple(pos),bool(ctrl))
        self.last=tuple(pos);self.timer.start()

    def arm_drag(self):
        self.timer.start()

    def move(self,pos):
        pos=tuple(pos)
        if self.pending is not None:
            kind,anchor,ctrl=self.pending
            if kind=='click':
                if math.dist(pos,anchor)>5:self.release()
                return
            if pos==anchor:return
            self.pending=None
            self.panel.begin_box(anchor,ctrl)
        if self.owned and self.panel.box_start is not None:super().move(pos)

    def finish(self,pos=None):
        p=self.panel
        if p is None:return
        pending=self.pending;owned=self.owned
        last=self.last if pos is None else tuple(pos)
        self.release()
        if self.navigation:return
        if p.drag is not None:
            p.finish_pointer_drag()
        elif pending is not None and pending[0]=='click':
            if pos is not None and math.dist(last,pending[1])<=5:
                p.click_element(last,pending[2])
        elif owned and last is not None:
            if pending is not None:p.begin_box(pending[1],pending[2])
            if p.box_start is not None:p.finish_box(last)

    def interrupt(self):
        p=self.panel;self.release()
        if p is None:return
        # A navigation chord takes priority over an unfinished selection or
        # smoothing stroke. A transform already applied stays in the preview.
        if p.box_start is not None or getattr(p,'brush_stroke',None) is not None:
            p.cancel_area()
        if p.drag is not None:p.finish_pointer_drag()

    def poll(self):
        try:
            p=self.panel
            if p is None or p.closed:self.release();return
            if self.navigation:self.interrupt();return
            if self.owned and not p.area_active():self.interrupt();return
            if not (self.pending is not None or self.owned or p.drag is not None):
                self.release();return
            if not physical_left():
                # Lost release: do not manufacture a click at the cursor's
                # later position, but finish an existing area/handle gesture.
                if self.pending is not None and not self.owned:self.release()
                else:self.finish()
                return
            if self.inside():self.move(self.position())
        except Exception as exc:self.interrupt();report(exc)

    def eventFilter(self,watched,event):
        p=self.panel
        if p is None or p.closed:return False
        E=QtCore.QEvent;Q=QtCore.Qt;k=event.type()
        try:
            if k==E.ApplicationDeactivate:
                self.interrupt();self.navigation=False;return False
            if k not in (E.MouseButtonPress,E.MouseButtonDblClick,E.MouseButtonRelease,E.MouseMove):return False
            active=self.owned or self.pending is not None or p.drag is not None
            inside=is_viewport(watched)
            if not inside and not (active or self.navigation):
                try:
                    if str(watched.metaObject().className()).endswith('Window'):
                        inside=self.inside(watched)
                except (AttributeError,RuntimeError):pass
            if not (active or self.navigation or inside):return False
            buttons=event.buttons()
            if buttons & (Q.RightButton|Q.MiddleButton):
                if not self.navigation:self.navigation=True;self.interrupt()
                return False
            if self.navigation:
                # Keep the entire button chord native, even if the second
                # button is released before the left one.
                if not buttons:self.navigation=False
                return False
            if k==E.MouseButtonRelease and event.button()==Q.LeftButton and active:
                self.finish(self.position() if self.inside(watched) else None)
            elif k==E.MouseMove and active:
                if not (buttons&Q.LeftButton):
                    self.finish()
                elif self.inside(watched):
                    self.move(self.position())
        except Exception as exc:self.interrupt();report(exc)
        return False
