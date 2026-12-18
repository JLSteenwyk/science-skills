"""Original schematic for a measurement defined on simulated fish. No species implied."""

from matplotlib.colors import to_rgb
from matplotlib.patches import Circle, PathPatch
from matplotlib.path import Path

SNOUT, FORK = (4, 35), (55, 35)


def draw(ax, blue, ink):
    def tint(f):
        return tuple(1 - (1-c)*f for c in to_rgb(blue))

    def path(first, *segments, fill="none", color=ink, lw=0.65):
        points=[first]
        codes=[Path.MOVETO]
        for s in segments:
            if len(s)==2:
                points.append(s)
                codes.append(Path.LINETO)
            else:
                points.extend(zip(s[::2],s[1::2],strict=True))
                codes.extend([Path.CURVE4]*3)
        ax.add_patch(PathPatch(Path(points,codes),facecolor=fill,edgecolor=color,
                               lw=lw,joinstyle="round",capstyle="round"))

    # Paired fins are seen in lateral projection. Each fin ray meets its edge.
    path((24,28),(27,25,29,21.5,33,20.5),(32,23,33,25,37,28.8),fill=tint(.46))
    for x,y in [(28,24.3),(30,22.2),(32,21.3),(32.8,24.4)]:
        path((x+1.75,28),(x,y),color=blue,lw=.5)
    path((27,41),(29,43,31,46.5,34.5,47),(33,45,33,43,33,41),fill=tint(.34))
    path((29,42),(33,46),color=blue,lw=.5)
    path((30.8,42),(33,44.8),color=blue,lw=.5)
    path((37,40.5),(40,42.5,42,43.5,46,44.2),(44.5,42.1,46,40,47,38),fill=tint(.44))
    path((40,40),(45,43.4),color=blue,lw=.5)
    path((42,39),(44.8,41.4),color=blue,lw=.5)
    path((43,31),(44,29.5,44.5,27.1,47,28.4),(46,29.6,47,30.5,48,31.6),fill=tint(.72))
    # Both lobes meet at the central notch. The bracket shares this same point.
    path((47,32.5),(51,32,55,26.7,62,25.5),(60,29.7,56.2,32.5,*FORK),
         (56.2,37.5,60,40.3,62,44.5),(55,43.3,51,38,47,37.5),fill=tint(.4))
    for sign in [-1,1]:
        for x,y in [(60.8,8.6),(59,5.7),(56.8,2.9),(54.6,.5)]:
            path((49,35+sign*1.6),(x,35+sign*y),color=tint(.82),lw=.5)
    # Single outline from the snout to the narrow tail base and back.
    contour=[(8,30,17,25,28,26.1),(37,26,43,32,49,32.5),
             (50,34,50,36,49,37.5),(42,38.4,36,43,25,43.5),
             (16,44.1,10,41.5,6.2,37.5),(5,37.6,4.3,36.8,*SNOUT)]
    path(SNOUT,*contour,fill=tint(.12),color="none")
    path(SNOUT,*contour[:2],(49.3,33.8),(40,33,31,29,21,29.5),(13,29.8,7,34,*SNOUT),
         fill=tint(.72),color="none")
    path((9,34.7),(17,29.2,29,28.1,48.8,33.9),(49.4,35.7),(38,35.7,28,31.1,9,34.7),
         fill=tint(.36),color="none")
    path((8,38),(17,40,23,42,41,39.2),(26,44.2,14,45.2,8,38),
         fill="white",color="none")
    path(SNOUT,*contour,lw=.78)
    path((17,34),(26,32.2,42,35.6,49,35.1),color=blue,lw=.55)
    for x,y in [(18,30.5),(20,29.2),(21.5,31.1),(25,28.1),(28,30.7),(31.5,28.7),
                (32.5,30.9),(35,30),(39,31.6),(22.7,28.7),(25.1,31.2),(36,31.9),(43,32.7)]:
        ax.add_patch(Circle((x,y),.32,fc=blue,ec="none"))
    # Operculum, head and near pectoral fin.
    path((13,30.8),(15.8,32.5,17,38.2,13.5,40.1),color=blue)
    path((14.9,30.2),(17,32,17.6,36.4,16,38.7),color=tint(.65),lw=.5)
    path((16,36.8),(19,35.8,21.7,36.9,25.5,39.6),(22,40,18,39.5,16,36.8),
         fill=tint(.5))
    path((17,37),(22.8,38.8),color=blue,lw=.5)
    path((4.3,35.7),(5.6,36.2,7,36.3,9.4,35.9))
    for x,y,r,fill in [(10.6,33.5,1.48,ink),(10.6,33.5,1.15,"white"),
                       (10.4,33.5,.85,blue),(10.2,33.3,.52,ink),(10,33,.22,"white")]:
        ax.add_patch(Circle((x,y),r,fc=fill,ec="none"))
    # Orthogonal projection along the body axis, with small terminal dots.
    left,right=SNOUT[0],FORK[0]
    for color, width in [("white",1.6),(ink,.65)]:
        path((left,33.6),(left,16.8),(right,16.8),(right,33.6),color=color,lw=width)
    for pt in [SNOUT,FORK]:
        ax.add_patch(Circle(pt,.62,fc=ink,ec="white",lw=.6))
