"""Frozen-reference transforms shared by numerical fields and cage gizmos."""
from freeform_tools_math import transform_nodes

class CageTransform:
    def __init__(self,points,ids,mode):
        self.points=tuple(tuple(p) for p in points);self.ids=tuple(ids);self.mode=int(mode)
        self.values=(1.,)*3 if self.mode==2 else (0.,)*3

    def preview(self,values):
        values=tuple(values)
        result=transform_nodes(self.points,self.ids,**{('delta','angles','factors')[self.mode]:values})
        self.values=values
        return result
