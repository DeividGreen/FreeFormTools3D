"""Temporary screen-facing, unpickable vertex numbering for edit sessions.

Label rendering is optional: a binding error must never interrupt a gizmo redraw.
"""
from pivy import coin

_last_warning = None


def _warn(exc):
    global _last_warning
    detail = '%s: %s' % (type(exc).__name__, exc)
    if detail == _last_warning:
        return
    _last_warning = detail
    try:
        import FreeCAD as App
        App.Console.PrintWarning('FreeForm Tools 3D — numeración de vértices: '+detail+'\n')
    except Exception:
        pass


def _text_node(label):
    # Draft's view providers use a one-string assignment (SoMFString.setValue),
    # rather than the set1Value overload taking an SbString reference.
    # Older Pivy bindings may require bytes or the list overload instead.
    last = None
    for method in ('single', 'assignment', 'bytes', 'list'):
        text = coin.SoText2()
        try:
            if method == 'single':
                text.string.setValue(label)
            elif method == 'assignment':
                text.string = label
            elif method == 'bytes':
                text.string.setValue(label.encode('ascii'))
            else:
                text.string.setValues([label.encode('ascii')])
            return text
        except Exception as exc:
            last = exc
    raise last


def _group():
    # SoAnnotation draws on top of the scene without manipulating the
    # SoDepthBuffer.write field, whose Python binding varies across builds.
    try:
        return coin.SoAnnotation()
    except Exception:
        group = coin.SoSeparator()
        # Optional fallback, kept local to the label subtree. If unsupported,
        # foreground labels still render normally with depth testing enabled.
        try:
            depth = coin.SoDepthBuffer()
            depth.test.setValue(False)
            depth.write.setValue(False)
            group.addChild(depth)
        except Exception:
            pass
        return group


def draw_labels(parent, points, selected=()):
    """Append a complete label subtree, or leave the parent unchanged on error."""
    global _last_warning
    try:
        selected = set(selected)
        group = _group()
        pick = coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); group.addChild(pick)
        light = coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); group.addChild(light)
        style = coin.SoDrawStyle(); style.style.setValue(coin.SoDrawStyle.FILLED); group.addChild(style)
        font = coin.SoFont(); font.size.setValue(15.); group.addChild(font)
        for i, p in enumerate(points):
            sep = coin.SoSeparator()
            tr = coin.SoTranslation(); tr.translation.setValue(float(p.x), float(p.y), float(p.z)); sep.addChild(tr)
            col = coin.SoBaseColor(); col.rgb.setValue(*((1., .8, .2) if i in selected else (.3, 1., 1.))); sep.addChild(col)
            sep.addChild(_text_node('  '+str(i+1)))
            group.addChild(sep)
        parent.addChild(group)
        _last_warning = None
        return True
    except Exception as exc:
        _warn(exc)
        return False
