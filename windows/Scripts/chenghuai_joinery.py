"""Set out fitted, solid table members in millimetres. Z is up.

Generate closed blanks, cut joints in both members and keep the parameters
needed to orient each piece in its tree. The room supplies the actual end
dimensions. No texture coordinates, sampled pictures or colours enter the
construction. The local origin is a tabletop corner projected to the floor.
"""
import argparse
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
import struct
import time

import manifold3d as m
import numpy as np


M = m.Manifold
C = m.CrossSection


def section(points):
    p = np.asarray(points, dtype=float)
    if np.sum(p[:, 0]*np.roll(p[:, 1], -1)-p[:, 1]*np.roll(p[:, 0], -1)) < 0.:
        p = p[::-1]
    return C(np.ascontiguousarray(p))


def box(x0, x1, y0, y1, z0, z1):
    if x1 <= x0 or y1 <= y0 or z1 <= z0:
        raise ValueError("Empty box")
    return M.cube([x1-x0, y1-y0, z1-z0]).translate([x0, y0, z0])


def along_x(c, x0, x1):
    # The section is drawn in y,z.
    return c.extrude(x1-x0).transform([[0., 0., 1., x0],
                                     [1., 0., 0., 0.], [0., 1., 0., 0.]])


def along_y(c, y0, y1):
    # The section is drawn in x,z.
    return c.extrude(y1-y0).transform([[1., 0., 0., 0.],
                                     [0., 0., 1., y0], [0., 1., 0., 0.]])


def swap(v):
    return v.transform([[0., 1., 0., 0.], [1., 0., 0., 0.], [0., 0., 1., 0.]])


def across(v, axis, length):
    n = [0., 0., 0.]
    n[axis] = 1.
    t = np.multiply(n, length)
    return v.mirror(n).translate(t)


def arch(p, control1, control2, end, count=8):
    a = np.array(p[-1], float)
    b, c, d = (np.array(x, float) for x in (control1, control2, end))
    for i in range(1, count+1):
        v = i/count
        u = 1.-v
        p.append(tuple(a*u**3+3.*b*u*u*v+3.*c*u*v*v+d*v**3))


def circle(x, y, r, count=24):
    return C.circle(r, count).translate((x, y))


def round_box(x, y, sx, sy, r):
    core = C.square((sx-2.*r, sy-2.*r), True)
    return core.offset(r, m.JoinType.Round, 2., 24).translate((x, y))


@dataclass(frozen=True)
class Design:
    room: str
    style: str
    length: float
    width: float
    height: float
    rail: float
    thickness: float
    boards: int
    inset: float
    leg: float
    flare: float


class Member:
    def __init__(self, name, body, axis, normal):
        self.name = name
        self.body = body
        self.axis = np.asarray(axis, dtype=float)
        self.axis /= np.linalg.norm(self.axis)
        n = np.asarray(normal, dtype=float)
        n = n-n.dot(self.axis)*self.axis
        self.normal = n/np.linalg.norm(n)
        if not np.all(np.isfinite(self.normal)):
            raise ValueError("Cut face parallel to the grain axis")


class Table:
    def __init__(self, design):
        self.design = design
        self.parts = []
        self.length = design.length
        self.width = design.width
        self.top = design.height
        self.underside = self.top-design.thickness
        self.frame = []
        self.blades = []
        self.legs = []
        self.bindings = []

    def add(self, name, body, axis=(1,0,0), normal=(0,0,1)):
        member = Member(name, body, axis, normal)
        self.parts.append(member)
        return member

    def join(self, tenoned, socket, projecting):
        """Cut the mortise with the same tool solid that defines the tenon."""
        tenoned.body = tenoned.body+projecting
        socket.body = socket.body-projecting
        self.bindings.append((self.parts.index(tenoned), self.parts.index(socket)))

    def reflect(self, obj, end, side):
        if end:
            obj = across(obj, 0, self.length)
        if side:
            obj = across(obj, 1, self.width)
        return obj

    def frame_piece(self, length, rise=False):
        """A moulded edge with a round crown, narrow fillet and scooped underside."""
        w, h, top = self.design.rail, self.design.thickness, self.top
        p = [(w, -h), (8., -h), (7.2, -h+.8), (7.2, -h+3.25)]
        arch(p, (6.9, -h+6.), (4., -h+6.), (3.2, -h+8.8))
        p.extend([(3.15, -h+9.5), (3.15, -h+10.5)])
        arch(p, (1.1, -h+13.), (0., -h+15.), (0., -h+20.))
        if rise:
            # Raised scroll end formed in the end rail, clear of the vessels.
            p.append((0., 14.))
            arch(p, (0., 23.), (5., 25.), (9., 22.))
            arch(p, (16., 19.), (12., 4.), (25., 1.4))
            arch(p, (34., 0.), (37., 0.), (w-1., 0.))
        else:
            p.append((0., -3.))
            arch(p, (0., -1.34), (1.34, 0.), (3., 0.), 6)
            p.append((w-1., 0.))
        p.append((w, -.9))
        blank = along_x(section(p), 0., length).translate((0., 0., top))
        # Continue a raised end all the way through its mitred corners.
        if rise:
            blank = blank+box(0., length, 3., 19., top-3., top-.5)
        limit = section([(-1., -1.085), (length+1., -1.085),
                         (length-w-.085, w), (w+.085, w)])
        blank = blank ^ limit.extrude(top+40.)
        groove = box(w-2., length-w+2., w-9., w+2., top-13.75, top-7.75)
        return blank-groove

    def tabletop(self):
        d = self.design
        u, v, h, a = self.length, self.width, self.top, d.rail
        long = self.frame_piece(u)
        end = swap(self.frame_piece(v, d.style == 'altar'))
        for side in (0,1):
            self.frame.append(self.add("Table long rail", self.reflect(long, 0, side)))
        for e in (0,1):
            self.frame.append(self.add("Table end rail", self.reflect(end, e, 0), (0,1,0)))
        for side in (0,1):
            for e in (0,1):
                # Blind tongue, clear of the groove for the central panel.
                tenon = box(8., a-3., 17., 37., h-27., h-17.)
                self.join(self.frame[side], self.frame[2+e], self.reflect(tenon, e, side))
        n = d.boards
        clear = .65
        pitch = (v-2.*(a+clear))/n
        for i in range(n):
            y0 = a+clear+pitch*i
            y1 = y0+pitch
            if i:
                y0 += .075
            if i < n-1:
                y1 -= .075
            l, r = a+clear, u-a-clear
            # Small arrises on the deck. The long sides are ploughed for
            # their neighbours, and the skirts float in the frame groove.
            c = section([(y0, h-18.), (y0,h-.53), (y0+.38,h-.15),
                         (y1-.38,h-.15), (y1,h-.53), (y1,h-18.)])
            board = along_x(c, l, r)
            board += box(a-6., u-a+6., y0+1., y1-1., h-13.4, h-8.1)
            if i == 0:
                board += box(l+1., r-1., a-6., y0+4., h-13.4, h-8.1)
            else:
                board -= box(l+.75, r-.75, y0-.6, y0+6., h-13.6, h-7.9)
            reach = v-a+6. if i == n-1 else y1+5.5
            board += box(l+1., r-1., y1-3., reach, h-13.4, h-8.1)
            self.blades.append(self.add("Table panel board", board))
        # Trapezoidal keys slide across the grain. Keep the dust shoulders
        # integral to the battens, and stop them short of the ends.
        for x in np.linspace(.27*u, .73*u, 3 if u > 1600. else 2):
            shape = section([(x-18., h-41.),(x+18., h-41.),(x+18., h-18.),
                             (x+7., h-18.),(x+10., h-12.),
                             (x-10., h-12.),(x-7., h-18.),(x-18., h-18.)])
            key = along_y(shape, a+3., v-a-3.)
            for p in self.blades:
                p.body -= key
            self.add("Sliding batten", key, (0,1,0))

    def cloud_rail(self):
        """A continuous stretcher and its two pairs of scroll spandrels."""
        w, u, c, top = self.width, self.length, self.design.inset, self.underside
        # Follow the underside from the leg outwards, returning inside
        # the open scroll. All four volutes are cut in the apron itself.
        a = [(0., 145.), (35., 145.)]
        arch(a, (45., 136.), (47., 125.), (62., 116.))
        arch(a, (99., 97.), (96., 62.), (76., 60.))
        arch(a, (60., 58.), (49., 69.), (57., 82.))
        arch(a, (60., 87.), (69., 88.), (71., 80.))
        arch(a, (72., 77.), (76., 79.), (76., 83.))
        arch(a, (74., 104.), (41., 97.), (41., 75.))
        arch(a, (41., 47.), (73., 43.), (91., 60.))
        arch(a, (111., 42.), (131., 39.), (153., 39.))
        low = [(22., 37.), (24., 39.)]
        low += [(c-x,y) for x,y in a[:0:-1]]+[(c+x,y) for x,y in a]
        line = low+[(u-x,y) for x,y in low[::-1]]
        p = section([(22., top)]+[(x,top-y) for x,y in line]+[(u-22.,top)])
        std = along_y(p, 22., 44.)
        rim = p-p.offset(-2.9, m.JoinType.Round, 2., 12)
        std += along_y(rim, 20.6, 23.)
        for side in (0,1):
            self.add("Scroll apron", self.reflect(std, 0, side), normal=(0,1,0))

    def altar(self):
        h, c = self.underside, self.design.inset
        d, w = self.design.leg, self.width
        self.cloud_rail()
        # Match the rake of the legs on the end rail and captured panel.
        slope = self.design.flare/(h-32.)
        def rake(obj):
            return obj.transform([[1., 0., slope, -h*slope],
                                  [0., 1., 0., 0.], [0., 0., 1., 0.]])
        for end in (0,1):
            pair = []
            shoe = round_box(c-self.design.flare, .5*w, d+17., w-2., 5.)
            foot = self.add("Table shoe", self.reflect(shoe.extrude(32.), end, 0), (0,1,0))
            for side in (0,1):
                shape = round_box(c, 33., d, d, 3.6)
                for offset in (-.326*d,.326*d):
                    x = c+offset
                    shape -= circle(x, 33.-d/2.-.4, 1.6)
                    shape -= circle(x, 33.+d/2.+.4, 1.6)
                leg = shape.extrude(h-32.).translate([0.,0.,32.])
                # A bridle at the head receives the apron. Both cheeks
                # continue above it as two separate tenons into the rail.
                leg -= box(c-d, c+d, 20.47, 44.13, h-145.12, h+1.)
                post = self.add("Table bridle leg", self.reflect(rake(leg), end, side),
                                (-slope if end else slope, 0, 1), (0,1,0))
                pair.append(post)
                self.legs.append(post)
                for a,b in ((10.,18.5),(45.,52.)):
                    tenon = box(c-14., c+14., a, b, h-1., h+17.)
                    self.join(post, self.frame[side], self.reflect(rake(tenon), end, side))
                peg = box(c-13., c+13., 21., 45., 15., 33.)
                self.join(post, foot, self.reflect(rake(peg), end, side))

            inner = 33.+.5*d
            rail = box(c-19., c+19., inner, w-inner, h-64., h)
            tie = self.add("Table end tie", self.reflect(rake(rail),end,0), (0,1,0))
            for side,post in enumerate(pair):
                pin = box(c-9., c+9., inner-13., inner+3., h-53., h-15.)
                self.join(tie, post, self.reflect(rake(pin), end, side))
            # The paired pierced panels close the ends. Their outer tongues
            # are housed in the legs, clear of the tie and the foot mortises.
            span = w-2.*inner
            panel = self.openwork(span, h-96.).translate((inner, 32.))
            for side,post in enumerate(pair):
                cheek = along_x(panel, c-8., c+8.)
                cheek = cheek ^ box(c-16., c+16., inner, w/2.-.08, 32., h-64.)
                work = self.add("Pierced end panel",self.reflect(rake(cheek), end, side),
                                (-slope if end else slope, 0, 1), (1,0,0))
                self.join(work,post,self.reflect(rake(box(c-3.5,c+3.5,inner-7.,inner+1.,
                                                           39.,h-71.)),end,side))
                shoulder = box(c-3.5,c+3.5,inner+3.,w/2.-2.,h-65.,h-56.)
                self.join(work,tie,self.reflect(rake(shoulder),end,side))

    @staticmethod
    def openwork(width, height):
        """A pair of pierced cloud scrolls around a central lozenge.

        Each opening is cut through the full board thickness. Hold a broad
        margin at the four grooves and leave the lower bearing rail intact.
        """
        frame = C.square((width, height))
        scale = min(width/256.,height/515.)
        cx, cy = width/2., height*.417

        def pierce(path, ends=True):
            nonlocal frame
            a = np.array(path, float)
            for sx in (-1.,1.):
                for sy in ((-1.,1.) if ends else (1.,)):
                    cut = section(a*np.array([sx,sy])*scale+[cx,cy])
                    frame -= cut

        # A large returned opening at the waist of each dragon.
        a = [(9.,8.)]
        arch(a,(34.,13.),(46.,35.),(43.,62.))
        arch(a,(40.,82.),(25.,87.),(18.,82.))
        arch(a,(45.,56.),(18.,44.),(9.,35.))
        pierce(a)
        a = [(9.,48.)]
        arch(a,(23.,51.),(28.,61.),(10.,72.))
        pierce(a)
        a = [(52.,43.)]
        arch(a,(62.,54.),(74.,69.),(81.,85.))
        arch(a,(89.,105.),(78.,132.),(60.,141.))
        arch(a,(60.,121.),(47.,119.),(43.,126.))
        arch(a,(36.,139.),(18.,124.),(26.,112.))
        arch(a,(33.,103.),(43.,104.),(48.,111.))
        arch(a,(45.,94.),(61.,85.),(60.,69.))
        pierce(a)
        # Thin air between opposed central tendrils.
        a = [(25.,4.)]
        arch(a,(53.,5.),(74.,19.),(85.,42.))
        arch(a,(92.,59.),(92.,75.),(90.,79.))
        arch(a,(68.,40.),(47.,14.),(25.,4.))
        pierce(a)
        a = [(52.,5.),(94.,5.)]
        arch(a,(111.,23.),(102.,39.),(98.,57.))
        arch(a,(94.,27.),(76.,15.),(52.,5.))
        pierce(a)
        a = [(8.,92.)]
        arch(a,(13.,98.),(19.,97.),(23.,94.))
        arch(a,(11.,108.),(11.,131.),(27.,139.))
        arch(a,(37.,147.),(47.,140.),(50.,138.))
        arch(a,(54.,150.),(29.,165.),(8.,147.))
        pierce(a)
        a = [(8.,158.)]
        arch(a,(41.,179.),(62.,154.),(72.,144.))
        arch(a,(67.,178.),(50.,196.),(24.,184.))
        arch(a,(15.,180.),(11.,171.),(8.,158.))
        pierce(a)
        a = [(78.,154.)]
        arch(a,(86.,135.),(103.,140.),(104.,113.))
        arch(a,(110.,142.),(99.,162.),(78.,177.))
        pierce(a)
        for sign in (-1.,1.):
            for x,y,r in [(0.,206.,6.),(13.,198.,5.),(-13.,198.,5.),(98.,95.,6.),(-98.,95.,6.)]:
                frame -= circle(cx+scale*x, cy+sign*scale*y, r*scale)
        return frame

    def round_frame(self):
        """Slender round legs, shoulders and raised luoguocheng stretchers."""
        d, h = self.design, self.underside
        r, inset = d.leg*.5, d.inset
        side_rake = .7*d.flare/h
        end_rake = d.flare/h
        for e in (0,1):
            for side in (0,1):
                profile = M.cylinder(h, r*.946, r, 32)
                shear = [[1.,0.,end_rake,inset-d.flare], [0.,1.,side_rake,inset-.7*d.flare], [0.,0.,1.,0.]]
                nose = M.cylinder(16.,r*.48,r*.48,24).translate([0.,0.,h-1.])
                post = self.add("Table round leg", self.reflect(profile.transform(shear), e, side),
                                (end_rake*(-1. if e else 1.), side_rake*(-1. if side else 1.),1.), (0,1,0))
                self.join(post, self.frame[side], self.reflect(nose.transform(shear), e, side))
                # The round tenon passes the mitre. Cut the adjoining
                # mortise in both rails before assembling the top.
                self.frame[2+e].body -= self.reflect(nose.transform(shear),e,side)
                self.legs.append(post)

        for direction in (0,1):
            span = self.width if direction else self.length
            offset = self.length if direction else self.width
            slope = end_rake if direction else side_rake
            for far in (0,1):
                legs = (self.legs[2*far], self.legs[2*far+1]) if direction else (self.legs[far], self.legs[far+2])
                self.stretchers(span, offset, slope, direction, far, legs)

    def stretchers(self, u, w, slope, turn, far, legs):
        d, h = self.design, self.underside
        c, radius = d.inset, d.leg*.5
        axis = (0,1,0) if turn else (1,0,0)
        tea = d.style == "tea"
        bore = 11. if tea else 13.5
        depth = 100. if tea else 165.

        def orient(obj):
            v = obj.transform([[1.,0.,0.,0.],[0.,1.,slope,c-h*slope],[0.,0.,1.,0.]])
            if far:
                v = across(v,1,w)
            return swap(v) if turn else v

        def socket(name, shape):
            rail = self.add(name, orient(shape), axis)
            for post in legs:
                post.body -= rail.body
                self.bindings.append((self.parts.index(post), self.parts.index(rail)))
            return rail

        if not tea:
            # A fine raised moulding follows the shaped apron. The outer
            # portions return along the round legs at the corners.
            start = c+radius-7.
            below = [(start,78.), (start+16.,78.)]
            arch(below,(start+45.,78.),(start+47.,47.),(start+81.,47.))
            low = below+[(u-x,y) for x,y in below[::-1]]
            skirt = section([(start,h)]+[(x,h-y) for x,y in low]+[(u-start,h)])
            solid = along_y(skirt,-9.,9.)
            fillet = skirt-skirt.offset(-3.,m.JoinType.Round,2.,8)
            solid += along_y(fillet,-10.35,-8.)
            for k in (0,1):
                lip = box(c+12.,start+3.,-5.,5.,h-60.,h-16.)
                solid += across(lip,0,u) if k else lip
            socket("Desk shaped apron",solid)
            stop = c-radius+7.
            # Carved corner spandrel. A half-lapped corner stays close
            # to the posts without passing through either neighbouring rib.
            left = section([(10.,h), (stop,h), (stop,h-106.), (stop-4.,h-106.),
                            (stop-8.,h-100.), (stop-8.,h-47.), (10.,h-35.)])
            spur = along_y(left,-8.,8.)
            for i,post in enumerate(legs):
                block = orient(across(spur,0,u) if i else spur)
                brace = self.add("Desk corner bracket", block, (0,0,1), axis)
                post.body -= block
                self.bindings.append((self.parts.index(post), self.parts.index(brace)))

        # The elbow lies between two straight, cylindrical sections. A
        # hollowing cut below the high rail provides knee clearance.
        start = c+radius-10.
        lift = 20. if tea else 32.
        center = h-depth
        path = [(start, center-lift), (start+44., center-lift)]
        arch(path,(start+72., center-lift), (start+65., center), (start+98., center), 12)
        line = path+[(u-x,z) for x,z in path[::-1]]
        tube = loft_rail(line,bore)
        if tea:
            # Equal bays between the legs, with three upright stays on
            # the long side and one on the short return.
            count = 1 if turn else 3
            last = c+radius+100.
            for x in np.linspace(last, u-last, count+2)[1:-1]:
                rod = M.cylinder(h-center-4., 8.8, 8.8, 24).translate((x,0.,center+4.))
                tube -= rod
                self.add("Tea table stay",orient(rod),(0,0,1),axis)
        socket("Raised stretcher",tube)

    def make(self):
        self.tabletop()
        if self.design.style == "altar":
            self.altar()
        elif self.design.style in ("desk","tea"):
            self.round_frame()
        else:
            raise ValueError("Unknown table form")
        return self


def loft_rail(path, radius, sides=24):
    points, triangles = [], []
    for j, (x,z) in enumerate(path):
        for i in range(sides):
            a = i*2.*math.pi/sides
            points.append([x,radius*math.cos(a),z+radius*math.sin(a)])
            if j:
                u, v = (j-1)*sides+i,(j-1)*sides+(i+1)%sides
                triangles.extend(((u,v,u+sides),(u+sides,v,v+sides)))
    last = (len(path)-1)*sides
    for i in range(1,sides-1):
        triangles.extend(((0,i+1,i),(last,last+i,last+i+1)))
    return M(m.Mesh64(np.asarray(points,np.float64),np.asarray(triangles,np.uint64)))

# Both the survey and the native builder use this member order. The
# cutter also receives the grain and principal face axes of every blank.
HEADER = struct.Struct("<4sI3d")
PIECE = struct.Struct("<48sI6f")
POINT = np.dtype(("<f4", (8,)))


def surface(member):
    """Export outward CCW triangles before the museum's handedness change."""
    mesh = member.body.calculate_normals(38.).to_mesh64()
    xyz = mesh.vert_properties[mesh.tri_verts]
    if not np.all(np.isfinite(xyz)):
        raise ValueError("Non-finite member surface")
    p = xyz[:, :, :3]
    cross = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
    mag = np.linalg.norm(cross, axis=1)
    if np.min(mag) <= .0001:
        raise ValueError("Small face on "+member.name)
    normal = cross/mag[:, None]
    if np.any(np.einsum("ik,ijk->ij", normal, xyz[:, :, 3:]) < .45):
        raise ValueError("Normal faces into "+member.name)
    long, ref = member.axis, member.normal
    across = np.cross(ref, long)
    axes = np.stack((long,across,ref))
    # Unit projections for the stock inspection before cutting the atlas.
    q = p @ axes.T
    dominant = np.argmax(abs(normal @ axes.T),axis=1)
    uv = np.stack((np.where(dominant[:,None] == 0, q[:,:,1], q[:,:,0]),
                   np.where(dominant[:,None] == 2, q[:,:,1], q[:,:,2])),axis=2)
    return np.ascontiguousarray(np.concatenate((xyz,uv*.001),axis=2), dtype='<f4')


def check(table):
    """Every member is one closed solid. Check each potential interference."""
    pairs = 0
    volumes = []
    for i, item in enumerate(table.parts):
        obj = item.body
        if (obj.status() != m.Error.NoError or obj.volume() < 100. or
                len(obj.decompose()) != 1):
            raise ValueError(f"Bad solid {i} {item.name}")
        volumes.append(obj.volume())
        lo,hi = np.reshape(obj.bounding_box(), (2,3))
        limit = [table.length, table.width, table.top+(25. if table.design.style == "altar" else .01)]
        if np.any(lo < -.001) or np.any(hi > np.array(limit)+.001):
            raise ValueError(f"Outside table {i} {item.name} {lo} {hi}")
        for j,b in enumerate(table.parts[:i]):
            pairs += 1
            a0,a1 = np.reshape(b.body.bounding_box(), (2,3))
            if np.any(lo > a1) or np.any(a0 > hi):
                continue
            inter = obj ^ b.body
            if inter.status() != m.Error.NoError or inter.volume() > .001:
                raise ValueError(f"Members {j}, {i} intersect")
    return dict(checked_pairs=pairs, volumes_mm3=np.round(volumes, 3).tolist())


def pack(table):
    receipt = check(table)
    header = HEADER.pack(b"JN01", len(table.parts), table.length, table.width, table.top)
    raw = bytearray(header)
    members = []
    for i,p in enumerate(table.parts):
        data = surface(p)
        name = p.name.encode("ascii")
        if not 0 < len(name) < 48:
            raise ValueError("Invalid member name")
        raw.extend(PIECE.pack(name, 3*len(data), *p.axis, *p.normal))
        raw.extend(data.tobytes())
        members.append(dict(number=i, member=p.name, triangles=len(data), axis=p.axis.tolist(),
                            ref=p.normal.tolist(), bounds_mm=list(p.body.bounding_box())))
    return bytes(raw), dict(**asdict(table.design), **receipt, members=members,
                            joints=table.bindings, sha256=hashlib.sha256(raw).hexdigest())


def build(path, out):
    t = time.perf_counter()
    designs = [Design(**r) for r in json.loads(Path(path).read_text(encoding="utf-8-sig"))]
    if (len(designs) != 4 or {d.room for d in designs} !=
            {"Linchi", "Chenghuai", "Linquan", "Changnan"}):
        raise ValueError("Expected one table in each of four rooms")
    if out.exists():
        raise FileExistsError("Select an unused folder")
    orders = {}
    for d in designs:
        raw, order = pack(Table(d).make())
        orders[d.room] = raw, order
    out.mkdir(exist_ok=False,parents=True)
    records = []
    for room,(raw,order) in orders.items():
        (out/(room+".chft")).write_bytes(raw)
        records.append(order)
        tri = sum(p["triangles"] for p in order["members"])
        print(f'{room} | {len(order["members"])} members | {tri} faces | {order["checked_pairs"]} pairs')
    (out/"tables.json").write_text(json.dumps(records,indent=2),encoding="utf8",newline="\n")
    print(f"Setting out, fitting, inspection and export {time.perf_counter()-t:.3f} s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("order", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.order, args.out)
