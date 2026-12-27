"""Screen-stable mesh manipulator scale, independent of focal-plane depth."""
import math
import numpy as np


def screen_scale(project, center, right, initial, pixels=85.):
    """Calibrate with a world-space camera-right direction at pivot depth.

    Two corrections handle integer screen coordinates and initial guesses.
    Returns a world length for approximately `pixels` device pixels.
    """
    c=np.asarray(center,float);r=np.asarray(right,float);length=np.linalg.norm(r)
    if not np.isfinite(length) or length<=0:raise ValueError('Invalid view direction')
    r=r/length;size=float(initial);base=np.asarray(project(c),float)
    if not np.isfinite(size) or size<=0:raise ValueError('Invalid gizmo size')
    for _ in range(5):
        end=np.asarray(project(c+r*size),float);distance=float(np.linalg.norm(end-base))
        if not math.isfinite(distance):raise ValueError('Invalid screen projection')
        if distance<1.:size*=16.;continue
        if abs(distance-pixels)<=1.:return size
        size*=pixels/distance
    if not np.isfinite(size) or size<=0:raise ValueError('Invalid gizmo size')
    return size
