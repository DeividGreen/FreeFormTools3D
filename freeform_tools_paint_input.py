"""One gesture owner for Qt and Coin; recover motion/release via a short timer.

A consumed press may prevent the native viewport from acquiring its implicit
mouse grab. Motion may also arrive through a different QWidget or QWindow.
Never cancel an owned gesture just because its event receiver changes.
"""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
from PySide import QtCore, QtGui
from freeform_tools_commands import QtWidgets, report
import FreeCAD as App
import sys


def is_viewport(watched):
    while watched is not None:
        try:
            name=str(watched.metaObject().className()).split('::')[-1]
            if name in ('View3DInventorViewer','View3DInventor','GraphicsView3D'):
                return True
            watched=watched.parent()
        except (AttributeError, RuntimeError):
            break
    return False


def physical_left():
    # Windows: the actual button state is independent of Qt event delivery.
    # Respect the OS primary-button setting. Other platforms use Qt's state.
    if sys.platform == 'win32':
        try:
            import ctypes
            user32=ctypes.windll.user32
            button=2 if user32.GetSystemMetrics(23) else 1
            return bool(user32.GetAsyncKeyState(button) & 0x8000)
        except Exception:
            pass
    return bool(QtWidgets.QApplication.mouseButtons() & QtCore.Qt.LeftButton)


class PaintInput(QtCore.QObject):
    def __init__(self,panel,app):
        super().__init__();self.panel=panel;self.app=app;self.right=False
        self.owner=None;self.grab=None;self.wheel_remainder=0;self.suppress_left_up=False
        self.timer=QtCore.QTimer(self);self.timer.setInterval(25)
        self.timer.timeout.connect(self.poll)
        app.installEventFilter(self)

    def live(self):
        p=self.panel
        return p is not None and not p.closed and App.ActiveDocument==p.doc

    def position(self):
        # FreeCAD maps the global cursor to its own viewport coordinates,
        # including the device pixel ratio and the Inventor Y convention.
        return tuple(self.panel.view.getCursorPos())

    def over_viewport(self,watched=None):
        # Prefer the actual cursor target: under mouse capture the receiver
        # can remain the viewport even when the cursor is above a task panel.
        try:
            widget=self.app.widgetAt(QtGui.QCursor.pos())
            if widget is not None:return is_viewport(widget)
        except (AttributeError,RuntimeError,TypeError):
            pass
        if watched is not None:
            if is_viewport(watched):return True
            try:
                # Native window delivery can precede the QWidget event.
                if not str(watched.metaObject().className()).endswith('Window'):return False
            except (AttributeError,RuntimeError):return False
        try:
            x,y=self.position();w,h=self.panel.view.getSize()
            return 0<=x<w and 0<=y<h
        except Exception:return False

    def try_grab(self,watched):
        # A QWidget grab is optional; polling also works when unavailable.
        try:
            widget=self.app.widgetAt(QtGui.QCursor.pos())
            if widget is None:widget=watched
            if widget is not None and is_viewport(widget) and isinstance(widget,QtWidgets.QWidget):
                current=QtWidgets.QWidget.mouseGrabber()
                if current is None:
                    widget.grabMouse()
                    if QtWidgets.QWidget.mouseGrabber()==widget:self.grab=widget
        except (AttributeError,RuntimeError,TypeError):pass

    def release_capture(self):
        self.timer.stop();self.owner=None
        widget,self.grab=self.grab,None
        if widget is not None:
            try:
                if QtWidgets.QWidget.mouseGrabber()==widget:widget.releaseMouse()
            except (AttributeError,RuntimeError,TypeError):pass

    def cancel(self):
        if self.owner is not None:self.suppress_left_up=True
        self.release_capture()
        if self.panel is not None:self.panel.cancel_drag()

    def fail(self,exc):
        self.cancel();report(exc)
        if self.panel is not None:self.panel.status.setText(_fftr(str(exc)))

    def start(self,p,source,watched=None):
        if self.owner is not None:
            # Native and Coin routes may report the same physical press.
            # Preserve the first anchor rather than restarting a rectangle.
            return
        self.suppress_left_up=False;self.owner=source
        try:
            self.panel.begin_gesture(p)
            self.try_grab(watched)
            self.timer.start()
        except Exception as exc:self.fail(exc)

    def move(self,p):
        if self.panel.drag is not None and self.panel.drag[1]==p:return
        if self.panel.drag is None and self.panel.hover==p:return
        self.panel.move_pointer(p)

    def finish(self,p=None):
        # Release ownership before applying hits: redraw/selection may cause
        # nested Qt events, which must not commit the same gesture twice.
        if self.owner is not None:self.suppress_left_up=True
        self.release_capture()
        if self.panel.drag is not None:
            self.panel.end_gesture(self.panel.drag[1] if p is None else p)

    def poll(self):
        if self.owner is None:return
        try:
            if not self.live() or self.panel.drag is None:self.cancel();return
            if not physical_left():
                # Lost release: commit only up to the last observed held
                # position. Never paint the cursor's post-release travel.
                self.finish();return
            if self.over_viewport():self.move(self.position())
        except Exception as exc:self.fail(exc)

    def resize_brush(self,event):
        delta=event.angleDelta().y()
        if not delta:
            # Pixel-only high resolution devices: one 30px scroll per step.
            try:delta=event.pixelDelta().y()*4
            except AttributeError:delta=0
        self.wheel_remainder+=delta
        steps=int(self.wheel_remainder/120)
        if steps:
            self.wheel_remainder-=120*steps
            r=self.panel.radius
            r.setValue(max(r.minimum(),min(r.maximum(),r.value()+2*steps)))
        self.panel.hover=self.position();self.panel.redraw_cursor()

    def detach(self):
        self.release_capture();self.panel=None;self.right=False
        if self.app is not None:self.app.removeEventFilter(self);self.app=None

    def eventFilter(self,watched,event):
        p=self.panel
        if p is None or p.closed:return False
        kind=event.type();E=QtCore.QEvent;left=QtCore.Qt.LeftButton;right=QtCore.Qt.RightButton
        if kind==E.ApplicationDeactivate:
            self.cancel();self.right=False;return False
        if not self.live():
            if self.owner is not None:self.cancel()
            return False
        if kind not in (E.MouseButtonPress,E.MouseButtonDblClick,E.MouseButtonRelease,E.MouseMove,E.Wheel):return False
        # Only initiate on a recognized viewport receiver (or Coin). Once
        # captured, use actual cursor location rather than receiver identity.
        inside=is_viewport(watched)
        try:
            if kind==E.Wheel:
                if not inside:
                    try:native_window=str(watched.metaObject().className()).endswith('Window')
                    except (AttributeError,RuntimeError):native_window=False
                    if not ((self.owner or native_window) and self.over_viewport(watched)):return False
                if p.method.currentIndex()==0:
                    if event.modifiers() & QtCore.Qt.ControlModifier:
                        # Navigation is allowed only between gestures; it
                        # invalidates screen projections during a drag.
                        return self.owner is not None
                    self.resize_brush(event);return True
                return self.owner is not None
            if kind==E.MouseMove:
                if self.owner is not None:
                    if p.drag is None:self.release_capture();return False
                    if not (event.buttons() & left) and not physical_left():
                        self.finish();return False
                    if self.over_viewport(watched):self.move(self.position())
                    # Even a QWindow or unrelated receiver must not deliver
                    # this drag to native navigation/selection.
                    return True
                if inside:self.move(self.position())
                elif p.hover is not None and not self.over_viewport(watched):
                    p.hover=None;p.redraw_cursor()
                return False
            button=event.button()
            if button==right:
                if (inside or self.owner is not None) and kind in (E.MouseButtonPress,E.MouseButtonDblClick):
                    self.cancel();p.restore_native_selection();self.right=True;return True
                if kind==E.MouseButtonRelease and self.right:
                    self.right=False;return True
                return False
            if button!=left:return False
            if kind in (E.MouseButtonPress,E.MouseButtonDblClick):
                if self.owner is not None:return True
                self.suppress_left_up=False
                if not inside:return False
                self.start(self.position(),'qt',watched);return True
            if kind==E.MouseButtonRelease and (self.owner is not None or p.drag is not None):
                self.finish(self.position() if self.over_viewport(watched) else None);self.suppress_left_up=False;return True
            if kind==E.MouseButtonRelease and self.suppress_left_up:
                self.suppress_left_up=False;return True
        except Exception as exc:
            owned=self.owner is not None;self.fail(exc);return inside or owned
        return False

    def coin_button(self,down,pos):
        if not self.live():return
        if down:self.start(pos,'coin')
        elif self.owner is not None or self.panel.drag is not None:
            self.finish(pos);self.suppress_left_up=False

    def coin_motion(self,pos):
        if not self.live():return False
        if self.owner is not None:
            # The Qt path/timer owns the physical lifetime; Coin motion is
            # supplemental and must not cancel because of a stale Qt flag.
            if self.panel.drag is None:self.release_capture();return False
            if not physical_left():self.finish();return True
            self.move(pos);return True
        self.move(pos);return False


def install(panel):
    app=QtWidgets.QApplication.instance()
    if app is not None:panel._paint_input=PaintInput(panel,app)


def uninstall(panel):
    guard=getattr(panel,'_paint_input',None)
    if guard is not None:guard.detach();panel._paint_input=None
