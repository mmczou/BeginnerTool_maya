# -*- coding: utf-8 -*-
import math
import time
import os
import sys
import base64
import zlib
import maya.cmds as cmds
import maya.mel as mel
import maya.OpenMaya as om
try:
    _UNICODE = unicode
    _LONG = long
except NameError:
    _UNICODE = str
    _LONG = int
_PY3 = sys.version_info[0] >= 3
def _to_unicode(value):
    if isinstance(value, _UNICODE):
        return value
    if isinstance(value, bytes):
        for _enc in ("utf-8", "gbk", "latin-1"):
            try:
                return value.decode(_enc)
            except Exception:
                continue
        return value.decode("utf-8", "replace")
    try:
        return _UNICODE(value)
    except Exception:
        return u"未知错误"
WINDOW = "mmc_modelcheck_win"
TITLE = u"BeginnerTools"
COLORS = {
    "ok":   (0.72, 0.86, 0.72),
    "warn": (0.98, 0.88, 0.55),
    "bad":  (0.95, 0.70, 0.68),
    "info": (0.84, 0.84, 0.84),
}
VALUE_KEYS = set(["uv_channels", "uv_fill", "uv3_density", "uv_gap",
                  "unity_verts", "mat_type",
                  "normal_locked"])
UV_GAP_TEX_DEFAULT = 1024.0
UV_GAP_TEX_OPTIONS = [256, 512, 1024, 2048, 4096]
UV_GAP_TEX_PX = UV_GAP_TEX_DEFAULT
UV_GAP_PX_VALUE = 4.0
UV_GAP_LAST_INFO = u""
SCENE_KEYS = set(["empty_obj", "unused_shader", "mat_type"])
RESULT_FIELDS = {}
GAP_FIELDS = {}
SYSTEM_FIELDS = {}
RENAME_FIELDS = {}
IO_FIELDS = {}
VIRUS_SCAN_NODES = (
    "fuckVirus_gene", "breed_gene", "vaccine_gene",
    "MayaScanner", "MayaScannerCB",
    "virus_gene", "VirusGene", "virusGene", "infect_gene",
    "MayaVirus", "mayaVirus", "maya_virus", "MayaVirusCB",
    "virusCB", "virusCallback",
    "MayaTrojan", "mayaTrojan", "maya_trojan",
    "MayaWorm", "mayaWorm", "maya_worm",
    "MayaBackdoor", "mayaBackdoor", "maya_backdoor",
    "MayaMalware", "mayaMalware", "maya_malware",
    "MayaInfection", "mayaInfection", "maya_infection",
    "helloVirus", "HelloVirus", "hellovirus",
    "uifiguration", "MayaMelUIConfigurationFile",
    "uifiguration_gene", "petri_dish_path",
    "maya_secure_system_scriptNode", "codeExtractor", "codeChunk",
)
VIRUS_SCAN_NODE_PREFIXES = ("codechunk", "uifiguration_gene", "maya_secure_system_")
VIRUS_SCAN_MARKS = (
    "fuckvirus", "leukocyte", "putiantongqing", "daxunhuan",
    "petri_dish", "sysytenas", "vaccine_gene", "breed_gene",
    "mayaworm", "maya_worm", "mayatrojan", "maya_trojan",
    "mayabackdoor", "maya_backdoor", "mayamalware", "maya_malware",
    "hellovirus", "virus_gene", "virusgene", "infect_gene",
    "maya_infection", "mayainfection",
    "virus20240430", "pycode", "uifiguration",
    "maya_secure_system", "maya secure system stager",
    "codeextractor", "codechunk",
)
VIRUS_SCAN_REGEX = (
    r"python\(.*\);.+exec.+(pyCode).+;",
    r"python\s*\(\s*[\"\']import\s+base64;.*exec\s*\(\s*_pycode\s*\)",
    r"cmds\.evalDeferred.*leukocyte.+",
    r"import\s+maya_secure_system",
    r"maya_secure_system\.MayaSecureSystem\(\)\.startup\(\)",
)
VIRUS_SCAN_FILES = (
    "fuckvirus.py", "fuckvirus.pyc", "vaccine.py", "vaccine.pyc",
    "breed_gene.py", "breed_gene.pyc",
    "virus.py", "virus.pyc", "maya_virus.py", "maya_virus.pyc",
    "mayavirus.py", "mayavirus.pyc", "mayatrojan.py", "mayatrojan.pyc",
    "mayaworm.py", "mayaworm.pyc", "maya_backdoor.py", "maya_backdoor.pyc",
    "mayamalware.py", "mayamalware.pyc", "maya_malware.py", "maya_malware.pyc",
    "hellovirus.py", "hellovirus.pyc", "virus_gene.py", "virus_gene.pyc",
    "infect_gene.py", "infect_gene.pyc",
    "maya_infection.py", "maya_infection.pyc",
    "mayascanner.py", "mayascanner.pyc",
    "leukocyte.py", "petri_dish.py", "daxunhuan.py", "putiantongqing.py",
    "sysytenas.py",
    "maya_secure_system.py", "maya_secure_system.pyc",
    "uifiguration.py", "codeExtractor.py",
)
VIRUS_SCAN_PATTERNS = ("virus", "malware", "trojan", "backdoor", "worm", "infect")
VIRUS_SCAN_STRONG = (
    "fuckvirus", "leukocyte", "putiantongqing", "daxunhuan",
    "petri_dish", "sysytenas", "breed_gene", "vaccine_gene",
    "mayaworm", "maya_worm", "mayatrojan", "maya_trojan",
    "mayabackdoor", "maya_backdoor", "mayamalware", "maya_malware",
    "hellovirus", "virus_gene", "infect_gene", "maya_virus",
    "maya_secure_system", "maya secure system stager",
    "codeextractor", "codechunk", "virus20240430", "pycode", "uifiguration",
)
VIRUS_FIELDS = {}
VIRUS_GUARD_B64 = (
    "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"
)
VIRUS_SIG_TEMPLATE = u"""# MayaVirusGuard 追加特征清单  v1.4
# ---------------------------------------------------------------
# 本文件只做"追加"：内置特征始终生效，写错也不会削弱防护。
# 以后出现新变种，在此追加一行即可，不需要重装插件。
#
# 格式（一行一条，# 开头为注释）：
#   node:<脚本节点名>          例: node:new_gene
#                              命中即自动删除该节点
#   mark:<源码特征串>          例: mark:newvirus_keyword
#                              命中节点内嵌代码即判定为恶意
#   file:<scripts目录文件名>   例: file:newvirus.py
#                              命中即被隔离改名
#   pattern:<可疑词>           例: pattern:keylog
#                              节点名含该词 -> 只报可疑，不自动删
#   strong:<强特征串>          例: strong:evilkeyword
#                              命中才算 userSetup.py 被感染
#
# 修改后重启 Maya 生效。
# ---------------------------------------------------------------
"""
AXIS_FIELDS = {}
AXIS_COLORS = {
    "x": (0.95, 0.45, 0.45),
    "y": (0.40, 0.78, 0.40),
    "z": (0.40, 0.60, 0.92),
}
def _safe_text(value):
    if value is None:
        return u""
    if isinstance(value, _UNICODE):
        return value
    if isinstance(value, Exception):
        parts = [_safe_text(a) for a in value.args]
        return u" ".join(parts) if parts else value.__class__.__name__
    return _to_unicode(value)
_ACTIVE_CHECK = None
def _selection():
    if _ACTIVE_CHECK is not None:
        return _ACTIVE_CHECK["selection"]
    return cmds.ls(sl=True, long=True, objectsOnly=True) or []
def _hit(node, component=None, index=None):
    if _ACTIVE_CHECK is not None:
        hits = _ACTIVE_CHECK["hits"]
        ids = hits.setdefault((node, component), [])
        if component:
            ids.append(index)
def _meshes(sel=None):
    if sel is None:
        sel = _selection()
    out = []
    for n in sel:
        nt = cmds.nodeType(n)
        if nt == "transform":
            for s in (cmds.listRelatives(n, shapes=True, fullPath=True, ni=True) or []):
                if cmds.nodeType(s) == "mesh":
                    out.append(s)
        elif nt == "mesh":
            out.append(n)
    seen = set()
    return [s for s in out if not (s in seen or seen.add(s))]
def _parents_of(nodes, chunk=400):
    out = {}
    nodes = list(nodes or [])
    for i in range(0, len(nodes), chunk):
        part = nodes[i:i + chunk]
        try:
            parents = cmds.listRelatives(part, parent=True, fullPath=True) or []
        except Exception:
            parents = []
        if len(parents) == len(part):
            for n, p in zip(part, parents):
                if p:
                    out[n] = p
            continue
        for n in part:
            try:
                p = cmds.listRelatives(n, parent=True, fullPath=True) or []
                if p:
                    out[n] = p[0]
            except Exception:
                pass
    return out
def _fn_of(shape):
    cache = _ACTIVE_CHECK["cache"] if _ACTIVE_CHECK is not None else None
    if cache is not None and shape in cache:
        fn, dag, handle = cache[shape]
        if not handle.isValid() or not dag.isValid() or dag.fullPathName() != shape:
            raise ValueError(u"网格已变化，请重新检查")
        return fn, dag
    sl = om.MSelectionList()
    sl.add(shape)
    dag = om.MDagPath()
    sl.getDagPath(0, dag)
    fn = om.MFnMesh(dag)
    if cache is not None:
        cache[shape] = (fn, dag, om.MObjectHandle(dag.node()))
    return fn, dag
def _uv_sets(fn):
    a = []
    fn.getUVSetNames(a)
    return list(a)
_UV_GRID = 1024
def _raster_uv_coverage(polys, n=_UV_GRID):
    mask = bytearray(n * n)
    for poly in polys:
        for tri in _uv_tris(poly):
            ys = [p[1] for p in tri]
            y0 = int(math.floor(min(ys) * n))
            y1 = int(math.ceil(max(ys) * n))
            if y0 < 0:
                y0 = 0
            if y1 > n - 1:
                y1 = n - 1
            if y1 < y0:
                continue
            for j in range(y0, y1 + 1):
                y = (j + 0.5) / float(n)
                xs = []
                for k in range(3):
                    ax, ay = tri[k]
                    bx, by = tri[(k + 1) % 3]
                    if (ay <= y < by) or (by <= y < ay):
                        xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
                if len(xs) < 2:
                    continue
                x0 = int(math.ceil(min(xs) * n - 0.5))
                x1 = int(math.floor(max(xs) * n - 0.5))
                if x0 < 0:
                    x0 = 0
                if x1 > n - 1:
                    x1 = n - 1
                if x1 < x0:
                    continue
                row = j * n
                mask[row + x0:row + x1 + 1] = b"\x01" * (x1 - x0 + 1)
    return mask.count(b"\x01") / float(n * n)
class _UvCtx(object):
    def __init__(self):
        self._polys = {}
    def polys(self, shape, set_name):
        key = (shape, set_name)
        got = self._polys.get(key)
        if got is None:
            fn, dag = _fn_of(shape)
            got = _face_uv_polys(fn, set_name)
            self._polys[key] = got
        return got
    def clear(self):
        self._polys.clear()
def det_uv_fill(meshes, ctx=None):
    has_uv = False
    coverage = 0.0
    for s in meshes[:1]:
        fn, dag = _fn_of(s)
        sets = _uv_sets(fn)
        set_name = sets[0] if sets else None
        faces = ctx.polys(s, set_name) if ctx is not None else _face_uv_polys(fn, set_name)
        for poly in faces:
            if len(poly) >= 3 and _poly_area(poly) > _EPS:
                has_uv = True
        if has_uv:
            coverage = _raster_uv_coverage(faces)
    if not has_uv:
        return ("info", u"无UV")
    return ("info", u"%.1f%%" % (100.0 * coverage))
def det_uv_channels(meshes):
    parts = []
    all_match = True
    for s in meshes:
        fn, dag = _fn_of(s)
        sets = _uv_sets(fn)
        cnt = len(sets)
        if cnt == 0:
            all_match = False
        names = []
        for i, name in enumerate(sets, start=1):
            safe = _safe_text(name)
            names.append(safe)
            if safe != u"%du" % i:
                all_match = False
        if not names or any(n != u"%du" % i for i, n in enumerate(names, 1)):
            _hit(s)
        parts.append(u"%d(%s)" % (cnt, u",".join(names)) if names else u"%d" % cnt)
    if not parts:
        return ("info", u"未选网格")
    return ("ok" if all_match else "bad", u", ".join(parts))
def det_unity_verts(meshes, ctx=None):
    if not meshes:
        return ("info", u"未选网格")
    total = 0
    for s in meshes:
        fn, dag = _fn_of(s)
        pts = om.MPointArray()
        fn.getPoints(pts, om.MSpace.kObject)
        pos = [(round(pts[i].x, 4), round(pts[i].y, 4), round(pts[i].z, 4))
               for i in range(pts.length())]
        sets = _uv_sets(fn)
        uv_polys = []
        for name in sets:
            try:
                uv_polys.append(ctx.polys(s, name) if ctx is not None
                                else _face_uv_polys(fn, name))
            except Exception:
                uv_polys.append(None)
        has_color = False
        try:
            has_color = fn.numColorSets() > 0
        except Exception:
            has_color = False
        seen = set()
        for fi in range(fn.numPolygons()):
            verts = om.MIntArray()
            fn.getPolygonVertices(fi, verts)
            norms = om.MFloatVectorArray()
            try:
                fn.getFaceVertexNormals(fi, norms, om.MSpace.kObject)
            except Exception:
                pass
            cols = om.MColorArray()
            if has_color:
                try:
                    fn.getFaceVertexColors(cols, fi)
                except Exception:
                    pass
            for j in range(verts.length()):
                vi = verts[j]
                key = [pos[vi]]
                if j < norms.length():
                    nv = norms[j]
                    key.append((round(nv.x, 3), round(nv.y, 3), round(nv.z, 3)))
                for poly in uv_polys:
                    if poly is not None and fi < len(poly) and j < len(poly[fi]):
                        u, v = poly[fi][j]
                        key.append((round(u, 5), round(v, 5)))
                if has_color and j < cols.length():
                    c = cols[j]
                    key.append((round(c.r, 3), round(c.g, 3),
                                round(c.b, 3), round(c.a, 3)))
                seen.add(tuple(key))
        total += len(seen)
    return ("info", u"%d" % total)
def _mesh_world_area(fn, dag):
    m = dag.inclusiveMatrix()
    pts = om.MPointArray()
    fn.getPoints(pts, om.MSpace.kObject)
    wp = []
    for i in range(pts.length()):
        w = pts[i] * m
        wp.append((w.x, w.y, w.z))
    total = 0.0
    for fi in range(fn.numPolygons()):
        verts = om.MIntArray()
        fn.getPolygonVertices(fi, verts)
        if verts.length() < 3:
            continue
        idx = [verts[j] for j in range(verts.length())]
        ax, ay, az = wp[idx[0]]
        for k in range(1, len(idx) - 1):
            bx, by, bz = wp[idx[k]]
            cx, cy, cz = wp[idx[k + 1]]
            ux, uy, uz = bx - ax, by - ay, bz - az
            wx, wy, wz = cx - ax, cy - ay, cz - az
            nx = uy * wz - uz * wy
            ny = uz * wx - ux * wz
            nz = ux * wy - uy * wx
            total += 0.5 * math.sqrt(nx * nx + ny * ny + nz * nz)
    return total
    return total
def det_uv3_density(meshes, ctx=None):
    if not meshes:
        return ("info", u"未选网格")
    total_uv_area = 0.0
    total_world_area = 0.0
    has_uv3 = False
    for s in meshes:
        fn, dag = _fn_of(s)
        sets = _uv_sets(fn)
        if len(sets) < 3:
            continue
        polys = ctx.polys(s, sets[2]) if ctx is not None else _face_uv_polys(fn, sets[2])
        if not polys:
            continue
        has_uv3 = True
        for poly in polys:
            for tri in _uv_tris(poly):
                total_uv_area += _poly_area(tri)
        total_world_area += _mesh_world_area(fn, dag)
    if not has_uv3 or total_world_area <= 0.0 or total_uv_area <= 0.0:
        return ("info", u"无3U")
    density = math.sqrt(total_uv_area) * 1024.0 / math.sqrt(total_world_area)
    return ("info", u"%.3f" % density)
def det_uv2_flip(meshes, ctx=None):
    total_back = 0
    total_valid = 0
    any_uv2 = False
    for s in meshes:
        fn, dag = _fn_of(s)
        sets = _uv_sets(fn)
        if len(sets) < 2:
            continue
        any_uv2 = True
        faces = ctx.polys(s, sets[1]) if ctx is not None else _face_uv_polys(fn, sets[1])
        for fi, pts in enumerate(faces):
            if len(pts) < 3:
                continue
            area = 0.0
            for k in range(len(pts)):
                x1, y1 = pts[k]
                x2, y2 = pts[(k + 1) % len(pts)]
                area += x1 * y2 - x2 * y1
            area *= 0.5
            if area > 1e-7:
                total_valid += 1
            elif area < -1e-7:
                total_valid += 1
                total_back += 1
                _hit(s, "f", fi)
    if not any_uv2:
        return ("info", u"无UV2")
    if total_valid == 0:
        return ("info", u"无有效面")
    return ("ok" if total_back == 0 else "bad", u"%d" % total_back)
def det_uv2_out(meshes, ctx=None):
    out_n = 0
    any_uv2 = False
    for s in meshes:
        fn, dag = _fn_of(s)
        sets = _uv_sets(fn)
        if len(sets) < 2:
            continue
        any_uv2 = True
        u = om.MFloatArray()
        v = om.MFloatArray()
        fn.getUVs(u, v, sets[1])
        for i in range(u.length()):
            if u[i] < 0.0 or u[i] > 1.0 or v[i] < 0.0 or v[i] > 1.0:
                out_n += 1
                _hit(s)
    if not any_uv2:
        return ("info", u"无UV2")
    return ("ok" if out_n == 0 else "bad", u"%d" % out_n)
_EPS = 1e-9
def _poly_area(poly):
    if len(poly) < 3:
        return 0.0
    total = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        total += x1 * y2 - x2 * y1
    return abs(total) * 0.5
def _uv_cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
def _uv_tris(poly):
    if len(poly) < 3:
        return []
    if len(poly) == 3:
        return [poly] if _poly_area(poly) > _EPS else []
    pts = []
    for p in poly:
        if not pts or p != pts[-1]:
            pts.append(p)
    if pts and pts[0] == pts[-1]:
        pts.pop()
    if len(pts) < 3:
        return []
    signed = sum(_uv_cross(pts[0], pts[i-1], pts[i]) for i in range(2, len(pts)))
    if abs(signed) <= 2 * _EPS:
        return []
    if signed < 0:
        pts.reverse()
    if all(_uv_cross(pts[i-2], pts[i-1], pts[i]) >= 0 for i in range(len(pts))):
        return [[pts[0], pts[i-1], pts[i]] for i in range(2, len(pts))
                if _uv_cross(pts[0], pts[i-1], pts[i]) > 2 * _EPS]
    tris = []
    while len(pts) > 3:
        for i, b in enumerate(pts):
            a, c = pts[i-1], pts[(i+1) % len(pts)]
            if _uv_cross(a, b, c) <= 0:
                continue
            if any(_uv_cross(a, b, p) >= 0 and _uv_cross(b, c, p) >= 0
                   and _uv_cross(c, a, p) >= 0 for p in pts if p not in (a, b, c)):
                continue
            tris.append([a, b, c])
            pts.pop(i)
            break
        else:
            raise ValueError(u"UV 轮廓异常，无法三角化")
    tris.append(pts)
    return [t for t in tris if _poly_area(t) > _EPS]
def _project(tri, ax, ay):
    x0, y0 = tri[0]
    lo = hi = x0 * ax + y0 * ay
    for p in tri:
        v = p[0] * ax + p[1] * ay
        if v < lo:
            lo = v
        elif v > hi:
            hi = v
    return (lo, hi)
def _tri_overlap(t1, t2):
    for tri in (t1, t2):
        for i in range(len(tri)):
            x1, y1 = tri[i]
            x2, y2 = tri[(i + 1) % len(tri)]
            ax, ay = -(y2 - y1), (x2 - x1)
            a1, b1 = _project(t1, ax, ay)
            a2, b2 = _project(t2, ax, ay)
            if min(b1, b2) - max(a1, a2) <= 1e-7:
                return False
    return True
class _UvFaces(list):
    def __init__(self):
        list.__init__(self)
        self.uv_ids = []
def _face_uv_polys(fn, set_name):
    u = om.MFloatArray()
    v = om.MFloatArray()
    fn.getUVs(u, v, set_name)
    counts = om.MIntArray()
    ids = om.MIntArray()
    fn.getAssignedUVs(counts, ids, set_name)
    faces = _UvFaces()
    idx = 0
    for fi in range(fn.numPolygons()):
        face_ids = [ids[j] for j in range(idx, idx + counts[fi])]
        idx += counts[fi]
        if any(uid < 0 or uid >= u.length() for uid in face_ids):
            raise ValueError(u"无效的 UV ID")
        faces.uv_ids.append(face_ids)
        faces.append([(u[uid], v[uid]) for uid in face_ids])
    return faces
def det_uv2_overlap(meshes, ctx=None):
    for result in _uv2_steps(meshes, ctx):
        if result is not None:
            return result
def _uv2_steps(meshes, ctx):
    bad = 0
    checked = False
    for shape in meshes:
        fn, dag = _fn_of(shape)
        for result in _uv2_faces_steps(fn, ctx, shape):
            if result is None:
                yield None
                continue
            ok, ids = result
            checked = checked or ok
            bad += len(ids)
            for fi in ids:
                _hit(shape, "f", fi)
    if not checked:
        yield ("info", u"无UV2")
    else:
        yield ("bad" if bad else "ok", u"%d" % bad)
def _current_uv_set_name(shape, fn, sets):
    cur = None
    try:
        cur = fn.currentUVSetName()
    except Exception:
        cur = None
    if cur is not None:
        cur = _to_unicode(cur)
    if cur and cur in sets:
        return cur
    try:
        got = cmds.polyUVSet(shape, query=True, currentUVSet=True)
        if got:
            name = _to_unicode(got[0])
            if name in sets:
                return name
    except Exception:
        pass
    return None
def _uv_islands(polys):
    n = len(polys)
    if n == 0:
        return []
    parent = list(range(n))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    owner = {}
    for fi, ids in enumerate(polys.uv_ids):
        for uid in ids:
            if uid in owner:
                union(owner[uid], fi)
            else:
                owner[uid] = fi
    groups = {}
    for fi in range(n):
        groups.setdefault(find(fi), set()).add(fi)
    return list(groups.values())
def _island_edges(polys, face_ids):
    net = {}
    store = {}
    for fi in face_ids:
        poly = polys[fi]
        m = len(poly)
        for i in range(m):
            a = poly[i]
            b = poly[(i + 1) % m]
            ka = polys.uv_ids[fi][i]
            kb = polys.uv_ids[fi][(i + 1) % m]
            if ka == kb or a == b:
                continue
            if ka < kb:
                ek = (ka, kb)
                sign = 1
            else:
                ek = (kb, ka)
                sign = -1
            net[ek] = net.get(ek, 0) + sign
            if ek not in store:
                store[ek] = (a, b)
    edges = [store[k] for k, v in net.items() if v != 0]
    if edges:
        return edges
    return list(store.values())
def _islands_coincide(edges_a, edges_b, tol=1e-4, cache=None):
    if cache is None:
        cache = {}
    def sig(edges):
        key = ("vg", id(edges), tol)
        got = cache.get(key)
        if got is not None:
            return got
        out = []
        seen = set()
        for a, b in edges:
            for p in (a, b):
                k = (round(p[0], 7), round(p[1], 7))
                if k not in seen:
                    seen.add(k)
                    out.append((p[0], p[1]))
        inv = 1.0 / tol
        buckets = {}
        for px, py in out:
            bk = (int(math.floor(px * inv)), int(math.floor(py * inv)))
            buckets.setdefault(bk, []).append((px, py))
        got = (out, buckets)
        cache[key] = got
        return got
    pa, bka = sig(edges_a)
    pb, bkb = sig(edges_b)
    if not pa or not pb or len(pa) != len(pb):
        return False
    tol2 = tol * tol
    inv = 1.0 / tol
    def matched(src, dst_buckets):
        for ax, ay in src:
            ix = int(math.floor(ax * inv))
            iy = int(math.floor(ay * inv))
            ok = False
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for bx, by in dst_buckets.get((ix + dx, iy + dy), ()):
                        if (ax - bx) ** 2 + (ay - by) ** 2 <= tol2:
                            ok = True
                            break
                    if ok:
                        break
                if ok:
                    break
            if not ok:
                return False
        return True
    return matched(pa, bkb) and matched(pb, bka)
def _edges_to_loop(edges, tol=1e-5):
    if not edges:
        return None
    def k(p):
        return (int(round(p[0] / tol)), int(round(p[1] / tol)))
    adj = {}
    for a, b in edges:
        ka, kb = k(a), k(b)
        if ka == kb:
            continue
        adj.setdefault(ka, []).append(kb)
        adj.setdefault(kb, []).append(ka)
    if any(len(v) != 2 for v in adj.values()):
        return None
    start = next(iter(adj))
    loop = [start]
    prev = None
    cur = start
    while True:
        nxts = adj.get(cur, [])
        nxt = nxts[0] if nxts[0] != prev else (nxts[1] if len(nxts) > 1 else None)
        if nxt is None or nxt == start:
            break
        loop.append(nxt)
        prev, cur = cur, nxt
        if len(loop) > len(adj):
            return None
    if len(loop) != len(adj):
        return None
    return loop if len(loop) >= 3 else None
def _point_in_loop(pt, loop):
    def k(p):
        return (int(round(p[0] / 1e-5)), int(round(p[1] / 1e-5)))
    px, py = k(pt)
    inside = False
    n = len(loop)
    for i in range(n):
        x1, y1 = loop[i]
        x2, y2 = loop[(i + 1) % n]
        cross = (px - x1) * (y2 - y1) - (py - y1) * (x2 - x1)
        if abs(cross) <= 1 and min(x1, x2) - 1 <= px <= max(x1, x2) + 1 \
                and min(y1, y2) - 1 <= py <= max(y1, y2) + 1:
            return True
        if (y1 > py) != (y2 > py):
            xint = x1 + (py - y1) * (x2 - x1) / float(y2 - y1)
            if px < xint:
                inside = not inside
    return inside
def _point_in_loop_strict(pt, loop, tol=1e-5):
    if not loop:
        return False
    def k(p):
        return (int(round(p[0] / tol)), int(round(p[1] / tol)))
    px, py = k(pt)
    inside = False
    n = len(loop)
    for i in range(n):
        x1, y1 = loop[i]
        x2, y2 = loop[(i + 1) % n]
        cross = (px - x1) * (y2 - y1) - (py - y1) * (x2 - x1)
        if abs(cross) <= 1 and min(x1, x2) - 1 <= px <= max(x1, x2) + 1 \
                and min(y1, y2) - 1 <= py <= max(y1, y2) + 1:
            return False
        if (y1 > py) != (y2 > py):
            xint = x1 + (py - y1) * (x2 - x1) / float(y2 - y1)
            if px < xint:
                inside = not inside
    return inside
def _point_on_loop_normal(pt, loop, tol=1e-5):
    if not loop:
        return None
    px = int(round(pt[0] / tol))
    py = int(round(pt[1] / tol))
    n = len(loop)
    for i in range(n):
        x1, y1 = loop[i]
        x2, y2 = loop[(i + 1) % n]
        ex = x2 - x1
        ey = y2 - y1
        elen = math.sqrt(ex * ex + ey * ey)
        if elen < 1e-12:
            continue
        cross = (px - x1) * ey - (py - y1) * ex
        if abs(cross) <= 1 and min(x1, x2) - 1 <= px <= max(x1, x2) + 1 \
                and min(y1, y2) - 1 <= py <= max(y1, y2) + 1:
            return (-ey / elen, ex / elen)
    return None
def _sample_loop_edge_points(edges, step):
    pts = []
    if not edges or step <= 0.0:
        return pts
    for a, b in edges:
        dx = b[0] - a[0]
        dy = b[1] - a[1]
        length = math.sqrt(dx * dx + dy * dy)
        if length < 1e-15:
            continue
        n = max(1, int(math.ceil(length / step)))
        for i in range(n + 1):
            t = i / float(n)
            pts.append((a[0] + dx * t, a[1] + dy * t))
    return pts
def _raw_edges_index(edges, cache):
    key = ("rawidx", id(edges))
    got = cache.get(key)
    if got is not None:
        return got
    items = []
    for a, b in edges:
        ax, ay = a
        bx, by = b
        if ax <= bx:
            x0, x1 = ax, bx
        else:
            x0, x1 = bx, ax
        if ay <= by:
            y0, y1 = ay, by
        else:
            y0, y1 = by, ay
        items.append((x0, x1, y0, y1, a, b))
    items.sort(key=lambda t: t[0])
    cache[key] = items
    return items
def _loop_cached(edges, cache):
    key = ("loop", id(edges))
    if key not in cache:
        cache[key] = _edges_to_loop(edges)
    return cache[key]
def _loop_box_cached(loop, cache):
    key = ("loopbox", id(loop))
    got = cache.get(key)
    if got is None:
        xs = [p[0] for p in loop]
        ys = [p[1] for p in loop]
        got = (min(xs), max(xs), min(ys), max(ys))
        cache[key] = got
    return got
def _samples_cached(edges, step, cache):
    key = ("samples", id(edges), step)
    got = cache.get(key)
    if got is None:
        got = _sample_loop_edge_points(edges, step)
        cache[key] = got
    return got
def _islands_area_overlap(edges_a, edges_b, thr=None, cache=None, check_coincide=True):
    if cache is None:
        cache = {}
    if check_coincide and _islands_coincide(edges_a, edges_b, cache=cache):
        return False
    ia = _raw_edges_index(edges_a, cache)
    ib = _raw_edges_index(edges_b, cache)
    if len(ia) > len(ib):
        ia, ib = ib, ia
    for ax0, ax1, ay0, ay1, a, b in ia:
        for bx0, bx1, by0, by1, c, d in ib:
            if bx0 > ax1:
                break
            if bx1 < ax0 or by1 < ay0 or by0 > ay1:
                continue
            if _seg_intersect(a, b, c, d):
                return True
    loop_a = _loop_cached(edges_a, cache)
    loop_b = _loop_cached(edges_b, cache)
    step = (thr * 0.5) if (thr is not None and thr > 0.0) else 1e-4
    eps = max(2e-5, step * 0.01) if step > 0 else 2e-5
    box_a = _loop_box_cached(loop_a, cache) if loop_a else None
    box_b = _loop_box_cached(loop_b, cache) if loop_b else None
    inv_q = 1.0 / 1e-5
    def in_box(p, box):
        if box is None:
            return True
        px = int(round(p[0] * inv_q))
        py = int(round(p[1] * inv_q))
        return not (px < box[0] - 2 or px > box[1] + 2
                    or py < box[2] - 2 or py > box[3] + 2)
    def inside_direction(p, loop, box):
        if not loop or not in_box(p, box):
            return None
        normal = _point_on_loop_normal(p, loop)
        if normal is None:
            return None
        for sgn in (1.0, -1.0):
            q = (p[0] + normal[0] * eps * sgn, p[1] + normal[1] * eps * sgn)
            if _point_in_loop_strict(q, loop):
                return (normal[0] * sgn, normal[1] * sgn)
        return None
    def a_inside_b(p, loop_a, loop_b, box_b):
        if in_box(p, box_b) and _point_in_loop_strict(p, loop_b):
            return True
        d = inside_direction(p, loop_a, box_a)
        if d is None:
            return False
        q = (p[0] + d[0] * eps, p[1] + d[1] * eps)
        return in_box(q, box_b) and _point_in_loop_strict(q, loop_b)
    if loop_b:
        for p in _samples_cached(edges_a, step, cache):
            if a_inside_b(p, loop_a, loop_b, box_b):
                return True
    if loop_a:
        for p in _samples_cached(edges_b, step, cache):
            if a_inside_b(p, loop_b, loop_a, box_a):
                return True
    return False
def _seg_intersect(a, b, c, d):
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    eps = 1e-12
    d1 = cross(c, d, a)
    d2 = cross(c, d, b)
    d3 = cross(a, b, c)
    d4 = cross(a, b, d)
    if min(abs(d1), abs(d2), abs(d3), abs(d4)) <= eps:
        return False
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))
def _pt_seg_dist(p, a, b):
    vx = b[0] - a[0]
    vy = b[1] - a[1]
    wx = p[0] - a[0]
    wy = p[1] - a[1]
    den = vx * vx + vy * vy
    if den < 1e-18:
        return math.sqrt(wx * wx + wy * wy)
    t = (wx * vx + wy * vy) / den
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    dx = wx - t * vx
    dy = wy - t * vy
    return math.sqrt(dx * dx + dy * dy)
def _seg_seg_dist(a, b, c, d):
    if _seg_intersect(a, b, c, d):
        return 0.0
    return min(_pt_seg_dist(a, c, d), _pt_seg_dist(a, d, c),
               _pt_seg_dist(b, c, d), _pt_seg_dist(b, d, c))
def _pt_seg_dist2(p, a, b):
    vx = b[0] - a[0]
    vy = b[1] - a[1]
    wx = p[0] - a[0]
    wy = p[1] - a[1]
    den = vx * vx + vy * vy
    if den < 1e-18:
        return wx * wx + wy * wy
    t = (wx * vx + wy * vy) / den
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    dx = wx - t * vx
    dy = wy - t * vy
    return dx * dx + dy * dy
def _seg_seg_dist2(a, b, c, d):
    if _seg_intersect(a, b, c, d):
        return 0.0
    d2 = _pt_seg_dist2(a, c, d)
    t = _pt_seg_dist2(a, d, c)
    if t < d2:
        d2 = t
    t = _pt_seg_dist2(b, c, d)
    if t < d2:
        d2 = t
    t = _pt_seg_dist2(b, d, c)
    if t < d2:
        d2 = t
    return d2
def _edge_bbox(edge):
    a, b = edge
    return (min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]))
def _island_bbox(edges):
    us = []
    vs = []
    for a, b in edges:
        us.append(a[0])
        us.append(b[0])
        vs.append(a[1])
        vs.append(b[1])
    if not us:
        return None
    return (min(us), max(us), min(vs), max(vs))
def _bbox_gap(b1, b2):
    dx = max(b1[0] - b2[1], b2[0] - b1[1], 0.0)
    dy = max(b1[2] - b2[3], b2[2] - b1[3], 0.0)
    return math.sqrt(dx * dx + dy * dy)
def _bbox_gap2(b1, b2):
    dx = b1[0] - b2[1]
    t = b2[0] - b1[1]
    if t > dx:
        dx = t
    if dx < 0.0:
        dx = 0.0
    dy = b1[2] - b2[3]
    t = b2[2] - b1[3]
    if t > dy:
        dy = t
    if dy < 0.0:
        dy = 0.0
    return dx * dx + dy * dy
def _clip_seg_to_tile(p, q, tile=(0, 0)):
    tu, tv = tile
    u0, v0 = tu, tv
    u1, v1 = tu + 1.0, tv + 1.0
    x0, y0 = p
    x1, y1 = q
    dx = x1 - x0
    dy = y1 - y0
    t0 = 0.0
    t1 = 1.0
    for pp, qq in ((-dx, x0 - u0), (dx, u1 - x0), (-dy, y0 - v0), (dy, v1 - y0)):
        if abs(pp) < 1e-12:
            if qq < 0.0:
                return None
            continue
        r = qq / pp
        if pp < 0.0:
            if r > t1:
                return None
            if r > t0:
                t0 = r
        else:
            if r < t0:
                return None
            if r < t1:
                t1 = r
    if t0 <= 0.0 and t1 >= 1.0:
        return (p, q)
    if t1 - t0 <= 1e-12:
        return None
    return ((x0 + t0 * dx, y0 + t0 * dy), (x0 + t1 * dx, y0 + t1 * dy))
def _island_tile_and_cross(edges):
    if edges:
        u0, u1, v0, v1 = _island_bbox(edges)
        tu, tv = int(math.floor(u0)), int(math.floor(v0))
        if u1 <= tu + 1 and v1 <= tv + 1:
            return (tu, tv), False
    votes = {}
    first = None
    for a, b in edges:
        for (x, y) in (a, b):
            t = (int(math.floor(x)), int(math.floor(y)))
            if first is None:
                first = t
            votes[t] = votes.get(t, 0) + 1
    if not votes:
        return (0, 0), False
    best = max(votes.items(), key=lambda kv: (kv[1], kv[0] == first))
    return best[0], (len(votes) > 1)
def _island_to_border_dist(edges, tile=(0, 0)):
    bb = _island_bbox(edges)
    if bb is None:
        return 0.0
    tu, tv = tile
    u0, u1, v0, v1 = bb
    if u1 <= tu or u0 >= tu + 1.0 or v1 <= tv or v0 >= tv + 1.0:
        return 0.0
    d = u0 - tu
    t = tu + 1.0 - u1
    if t < d:
        d = t
    if v0 - tv < d:
        d = v0 - tv
    t = tv + 1.0 - v1
    if t < d:
        d = t
    return d if d > 0.0 else 0.0
def _uv_gap_min_distances(meshes, ctx=None, thr_uv=None):
    global UV_GAP_LAST_INFO
    island_gap = None
    border_gap = None
    bad_pairs = 0
    bad_border = 0
    out_islands = 0
    tile_groups = {}
    tiles_seen = set()
    current_sets = []
    for s in meshes:
        fn, dag = _fn_of(s)
        sets = _uv_sets(fn)
        if not sets:
            continue
        set_name = _current_uv_set_name(s, fn, sets)
        if not set_name:
            raise ValueError(u"当前 UV 集读取失败")
        current_sets.append(_to_unicode(set_name))
        polys = ctx.polys(s, set_name) if ctx is not None else _face_uv_polys(fn, set_name)
        if not polys:
            continue
        islands = _uv_islands(polys)
        for ids in islands:
            es = _island_edges(polys, ids)
            if not es:
                continue
            tile, crosses = _island_tile_and_cross(es)
            tiles_seen.add(tile)
            if crosses:
                out_islands += 1
            else:
                d = _island_to_border_dist(es, tile)
                if border_gap is None or d < border_gap:
                    border_gap = d
                if thr_uv is not None and d < thr_uv:
                    bad_border += 1
            ces = []
            for e in es:
                c = _clip_seg_to_tile(e[0], e[1], tile)
                if c is not None:
                    ces.append(c)
            if not ces:
                continue
            bucket = tile_groups.setdefault(tile, [])
            bucket.append((_island_bbox(ces), ces, [_edge_bbox(e) for e in ces],
                           es, _island_bbox(es)))
    for tile, bucket in tile_groups.items():
        boxes = [it[0] for it in bucket]
        edge_sets = [it[1] for it in bucket]
        edge_boxes = [it[2] for it in bucket]
        raw_sets = [it[3] for it in bucket]
        raw_boxes = [it[4] for it in bucket]
        n = len(boxes)
        if n < 2:
            continue
        INF = float("inf")
        cache = {}
        bbox_gap2 = _bbox_gap2
        use_bad = (thr_uv is not None and thr_uv > 0.0)
        thr2 = (thr_uv * thr_uv) if use_bad else 0.0
        def _edge_dist2(i, j, bound2):
            if bound2 <= 0.0:
                return INF
            es_i = edge_sets[i]
            es_j = edge_sets[j]
            eb_i = edge_boxes[i]
            eb_j = edge_boxes[j]
            cbox_j = boxes[j]
            cur2 = bound2
            pair2 = INF
            for p in range(len(es_i)):
                e1 = es_i[p]
                b1 = eb_i[p]
                if cur2 < INF and bbox_gap2(b1, cbox_j) >= cur2:
                    continue
                a, b = e1
                for q in range(len(es_j)):
                    b2 = eb_j[q]
                    if cur2 < INF and bbox_gap2(b1, b2) >= cur2:
                        continue
                    c, d = es_j[q]
                    d2 = _seg_seg_dist2(a, b, c, d)
                    if d2 < pair2:
                        pair2 = d2
                        if pair2 < cur2:
                            cur2 = pair2
                            if cur2 <= 0.0:
                                return 0.0
            return pair2
        order_u = sorted(range(n), key=lambda k: raw_boxes[k][0])
        order_v = sorted(range(n), key=lambda k: raw_boxes[k][2])
        cand = []
        for lst in (order_u, order_v):
            for t in range(n - 1):
                i = lst[t]
                j = lst[t + 1]
                bi = raw_boxes[i]
                bj = raw_boxes[j]
                dx = bi[0] - bj[1]
                t2 = bj[0] - bi[1]
                if t2 > dx:
                    dx = t2
                if dx < 0.0:
                    dx = 0.0
                dy = bi[2] - bj[3]
                t2 = bj[2] - bi[3]
                if t2 > dy:
                    dy = t2
                if dy < 0.0:
                    dy = 0.0
                cand.append((dx * dx + dy * dy, i, j))
        cand.sort(key=lambda t: t[0])
        best2 = INF
        tried = 0
        for gap2, i, j in cand:
            if gap2 == 0.0 and _islands_coincide(raw_sets[i], raw_sets[j], cache=cache):
                continue
            tried += 1
            d2 = _edge_dist2(i, j, best2)
            if d2 < best2:
                best2 = d2
            if best2 <= 0.0 or tried >= 8:
                break
        if not use_bad:
            scan2 = best2
        else:
            scan2 = best2 if best2 > thr2 else thr2
        if scan2 == 0.0 and not use_bad:
            island_gap = 0.0
        else:
            active = []
            for i in order_u:
                bi = raw_boxes[i]
                u0i = bi[0]
                v0i = bi[2]
                v1i = bi[3]
                nxt = []
                for j in active:
                    bj = raw_boxes[j]
                    dx = u0i - bj[1]
                    if dx < 0.0:
                        dx = 0.0
                    if dx * dx >= scan2:
                        continue
                    nxt.append(j)
                    dy = v0i - bj[3]
                    t2 = bj[2] - v1i
                    if t2 > dy:
                        dy = t2
                    if dy < 0.0:
                        dy = 0.0
                    if dx * dx + dy * dy >= scan2:
                        continue
                    overlap_box = (dx == 0.0 and dy == 0.0)
                    if overlap_box:
                        if _islands_coincide(raw_sets[i], raw_sets[j], cache=cache):
                            continue
                        if _islands_area_overlap(raw_sets[i], raw_sets[j], thr_uv,
                                                 cache=cache, check_coincide=False):
                            d2 = 0.0
                        else:
                            if bbox_gap2(boxes[i], boxes[j]) >= scan2:
                                continue
                            d2 = _edge_dist2(i, j, scan2)
                            if d2 >= INF:
                                continue
                    else:
                        if bbox_gap2(boxes[i], boxes[j]) >= scan2:
                            continue
                        d2 = _edge_dist2(i, j, scan2)
                        if d2 >= INF:
                            continue
                    if d2 <= 0.0:
                        if best2 > 0.0:
                            best2 = 0.0
                    elif d2 < best2:
                        best2 = d2
                    if use_bad and d2 < thr2:
                        bad_pairs += 1
                    scan2 = best2 if best2 > thr2 else thr2
                active = nxt
                if scan2 == 0.0 and not use_bad:
                    break
                active.append(i)
            if best2 < INF:
                gap = math.sqrt(best2) if best2 > 0.0 else 0.0
                if island_gap is None or gap < island_gap:
                    island_gap = gap
    UV_GAP_LAST_INFO = u"UV 集: %s；象限: %s；不达标岛对 %d；贴边岛 %d；跨象限岛 %d" % (
        u", ".join(current_sets) or u"—",
        u",".join(u"1001" if t == (0, 0) else u"%d" % (1001 + t[0] + t[1] * 10)
                  for t in sorted(tiles_seen)) or u"—",
        bad_pairs, bad_border, out_islands)
    return island_gap, border_gap, bad_pairs, bad_border, out_islands
def det_uv_gap(meshes, ctx=None):
    global UV_GAP_LAST_INFO
    UV_GAP_LAST_INFO = u""
    if len(meshes) > 1:
        UV_GAP_LAST_INFO = u"多选时跳过 UV 间距检查"
        return ("info", u"多选跳过")
    px = UV_GAP_TEX_PX
    thr_px = UV_GAP_PX_VALUE
    thr_uv = (thr_px / px) if px > 0 else 0.0
    island_gap, border_gap, _bad_pairs, _bad_border, out_islands = \
        _uv_gap_min_distances(meshes, ctx, thr_uv)
    if island_gap is None and border_gap is None and not out_islands:
        return ("info", u"无UV")
    if island_gap is None:
        island_txt = u"—"
    else:
        island_txt = u"%.1fpx" % (island_gap * px)
    if border_gap is None:
        border_txt = u"—"
    else:
        border_txt = u"%.1fpx" % (border_gap * px)
    text = u"间距%s/边%s" % (island_txt, border_txt)
    gaps = [v for v in (island_gap, border_gap) if v is not None]
    measured = min(gaps) if gaps else None
    measured_px = (measured * px) if (measured is not None and px > 0) else None
    if measured_px is None:
        return ("info", u"跨象限，无有效间距")
    ok = measured_px >= thr_px - 1e-6
    if not ok:
        _hit(meshes[0])
    return ("ok" if ok else "bad", text)
def _face_world_keys(fn, dag):
    m = dag.inclusiveMatrix()
    allpts = om.MPointArray()
    fn.getPoints(allpts, om.MSpace.kObject)
    wp = []
    for i in range(allpts.length()):
        w = allpts[i] * m
        wp.append((round(w.x, 4), round(w.y, 4), round(w.z, 4)))
    keys = []
    for fi in range(fn.numPolygons()):
        verts = om.MIntArray()
        fn.getPolygonVertices(fi, verts)
        pts = []
        for j in range(verts.length()):
            pts.append(wp[verts[j]])
        keys.append(tuple(sorted(pts)))
    return keys
def det_overlap_face(meshes):
    dups = 0
    for s in meshes:
        fn, dag = _fn_of(s)
        seen = {}
        for fi, key in enumerate(_face_world_keys(fn, dag)):
            if key in seen:
                dups += 1
                _hit(s, "f", seen[key])
                _hit(s, "f", fi)
            else:
                seen[key] = fi
    return ("ok" if dups == 0 else "bad", u"%d" % dups)
def det_ngon(meshes):
    n = 0
    total = 0
    for s in meshes:
        fn, dag = _fn_of(s)
        for fi in range(fn.numPolygons()):
            verts = om.MIntArray()
            fn.getPolygonVertices(fi, verts)
            total += 1
            if verts.length() > 4:
                n += 1
                _hit(s, "f", fi)
    return ("ok" if n == 0 else "bad", u"%d / %d" % (n, total))
def det_concave_face(meshes):
    n = 0
    for s in meshes:
        fn, dag = _fn_of(s)
        it = om.MItMeshPolygon(dag)
        while not it.isDone():
            if not it.isConvex():
                n += 1
                _hit(s, "f", it.index())
            it.next()
    return ("ok" if n == 0 else "bad", u"%d" % n)
def det_holed_face(meshes):
    n = 0
    for s in meshes:
        fn, dag = _fn_of(s)
        it = om.MItMeshPolygon(dag)
        while not it.isDone():
            if it.isHoled():
                n += 1
                _hit(s, "f", it.index())
            it.next()
    return ("ok" if n == 0 else "bad", u"%d" % n)
def _safe_attr(node_attr, default=False):
    try:
        return cmds.getAttr(node_attr)
    except Exception:
        return default
def _is_default_cam(t):
    short = t.split("|")[-1]
    if short not in ("persp", "top", "front", "side"):
        return False
    shapes = cmds.listRelatives(t, shapes=True, ni=True) or []
    for sh in shapes:
        try:
            if cmds.nodeType(sh) == "camera":
                return True
        except Exception:
            continue
    return False
def det_empty(meshes=None):
    defaults = set(cmds.ls(defaultNodes=True) or [])
    transforms = cmds.ls(type="transform", long=True) or []
    owners = []
    for t in transforms:
        try:
            shapes = cmds.listRelatives(t, shapes=True, ni=True, fullPath=True) or []
        except Exception:
            shapes = []
        valid = [sh for sh in shapes if not _safe_attr(sh + ".intermediateObject")]
        if valid:
            owners.append(t)
    parent_map = _parents_of(transforms)
    non_empty = set()
    for t in owners:
        cur = t
        while cur:
            if cur in non_empty:
                break
            non_empty.add(cur)
            cur = parent_map.get(cur)
    real = []
    for t in transforms:
        short = t.split("|")[-1]
        if short in defaults:
            continue
        if _is_default_cam(t):
            continue
        try:
            lights = cmds.listRelatives(t, shapes=True, ni=True) or []
            is_default_light = any(cmds.nodeType(sh) == "light" for sh in lights)
        except Exception:
            is_default_light = False
        if is_default_light and short.startswith("defaultLight"):
            continue
        if t in non_empty:
            continue
        real.append(t)
        _hit(t)
    return ("ok" if not real else "bad", u"%d" % len(real))
def det_dead_vertex(meshes):
    dead = 0
    for s in meshes:
        fn, dag = _fn_of(s)
        total = fn.numVertices()
        used = set()
        for fi in range(fn.numPolygons()):
            verts = om.MIntArray()
            fn.getPolygonVertices(fi, verts)
            for j in range(verts.length()):
                used.add(verts[j])
        dead += (total - len(used))
        if total > len(used):
            for i in range(total):
                if i not in used:
                    _hit(s, "vtx", i)
    return ("ok" if dead == 0 else "bad", u"%d" % dead)
def _mesh_has_color_data(shape):
    fn, dag = _fn_of(shape)
    names = []
    try:
        fn.getColorSetNames(names)
    except Exception:
        try:
            return bool(cmds.polyColorSet(shape, q=True, allColorSets=True))
        except Exception:
            return False
    for name in list(names):
        colors = om.MColorArray()
        got = False
        for arg in (name, _safe_text(name).encode("utf-8")):
            try:
                fn.getColors(colors, arg)
                got = True
                break
            except Exception:
                colors = om.MColorArray()
        if got and colors.length() > 0:
            return True
    return False
def det_vcolor(meshes):
    if not meshes:
        return ("info", u"未选网格")
    have = 0
    for s in meshes:
        try:
            if _mesh_has_color_data(s):
                have += 1
                _hit(s)
        except Exception:
            continue
    return ("bad" if have else "ok", u"%d / %d" % (have, len(meshes)))
def det_normal_locked(meshes):
    if not meshes:
        return ("info", u"未选网格")
    for s in meshes:
        try:
            states = cmds.polyNormalPerVertex(s + ".vtxFace[:][:]",
                                              query=True, freezeNormal=True)
            if states and any(bool(x) for x in states):
                return ("info", u"是")
        except Exception:
            continue
    return ("info", u"否")
def det_unused_shader(meshes=None):
    defaults = set(cmds.ls(defaultNodes=True) or [])
    unused = []
    for sg in (cmds.ls(type="shadingEngine") or []):
        short = sg.split("|")[-1]
        if short in defaults or sg in defaults:
            continue
        if short in ("initialShadingGroup", "initialParticleSE"):
            continue
        try:
            members = cmds.sets(sg, q=True)
        except Exception:
            members = None
        if not members:
            unused.append(short)
            _hit(sg)
    return ("ok" if not unused else "bad", u"%d" % len(unused))
def _is_texture_node(node):
    try:
        inh = cmds.nodeType(node, inherited=True) or []
    except Exception:
        return False
    for t in inh:
        if t in ("texture2d", "texture3d", "layeredTexture"):
            return True
    return False
def _shader_has_texture(shader):
    seen = set()
    stack = [shader]
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        try:
            ups = cmds.listConnections(cur, source=True, destination=False) or []
        except Exception:
            ups = []
        for u in ups:
            if u in seen:
                continue
            if _is_texture_node(u):
                return True
            stack.append(u)
    return False
def det_mat_texture(meshes):
    if not meshes:
        return ("info", u"未选网格")
    textured = 0
    for shape in meshes:
        try:
            sgs = cmds.listConnections(shape, type="shadingEngine") or []
        except Exception:
            sgs = []
        has = False
        for sg in sgs:
            try:
                shaders = cmds.listConnections(sg + ".surfaceShader",
                                               source=True, destination=False) or []
            except Exception:
                shaders = []
            for shader in shaders:
                if _shader_has_texture(shader):
                    has = True
                    break
            if has:
                break
        if has:
            textured += 1
            _hit(shape)
    return ("ok" if textured == 0 else "bad", u"%d" % textured)
def det_mat_type(meshes):
    try:
        all_mats = cmds.ls(materials=True, long=True) or []
    except Exception:
        all_mats = []
    try:
        all_mats_short = cmds.ls(materials=True) or []
    except Exception:
        all_mats_short = []
    mat_set = set(all_mats) | set(all_mats_short)
    def short_name(n):
        return n.split("|")[-1].split(":")[-1]
    picks = []
    sel = _selection()
    for n in sel:
        if n in mat_set or short_name(n) in mat_set or short_name(n) in [short_name(m) for m in mat_set]:
            if n not in picks:
                picks.append(n)
    if not picks:
        for shape in (meshes or []):
            try:
                sgs = cmds.listConnections(shape, type="shadingEngine") or []
            except Exception:
                sgs = []
            for sg in sgs:
                try:
                    shaders = cmds.listConnections(sg + ".surfaceShader",
                                                   source=True, destination=False) or []
                except Exception:
                    shaders = []
                for s in shaders:
                    if s not in picks:
                        picks.append(s)
    if not picks:
        return ("info", u"未选材质球")
    type_names = []
    for s in picks:
        try:
            nt = cmds.nodeType(s)
        except Exception:
            type_names.append(u"?")
            continue
        nt_u = _safe_text(nt)
        type_names.append(nt_u[:1].upper() + nt_u[1:] if nt_u else u"?")
    shown = []
    for t in type_names:
        if t not in shown:
            shown.append(t)
    display = u"/".join(shown) if shown else u"—"
    return ("info", display)
def _selected_transform():
    sel = _selection()
    for n in sel:
        if cmds.nodeType(n) == "transform":
            return n
    for n in sel:
        if cmds.nodeType(n) == "mesh":
            p = cmds.listRelatives(n, parent=True, fullPath=True) or []
            if p and cmds.nodeType(p[0]) == "transform":
                return p[0]
    return None
def det_axis_pivot():
    t = _selected_transform()
    if not t:
        return ("info", None)
    try:
        pos = cmds.xform(t, query=True, worldSpace=True, rotatePivot=True)
    except Exception:
        return ("info", None)
    if not pos or len(pos) < 3:
        return ("info", None)
    return ("info", (pos[0], pos[1], pos[2]))
def _transforms_of(meshes):
    out = []
    for s in meshes:
        p = cmds.listRelatives(s, parent=True, fullPath=True) or []
        if p and p[0] not in out:
            out.append(p[0])
    return out
def det_origin(meshes):
    bad = 0
    for t in _transforms_of(meshes):
        try:
            pos = cmds.xform(t, query=True, translation=True, worldSpace=True)
            rot = cmds.xform(t, query=True, rotation=True, worldSpace=True)
            sc = cmds.xform(t, query=True, scale=True, worldSpace=True)
        except Exception:
            continue
        trans_bad = not pos or len(pos) < 3 or any(abs(float(x)) > 1e-3 for x in pos[:3])
        rot_bad = not rot or len(rot) < 3 or any(abs(float(x)) > 1e-3 for x in rot[:3])
        scale_bad = not sc or len(sc) < 3 or any(abs(float(x) - 1.0) > 1e-3 for x in sc[:3])
        if trans_bad or rot_bad or scale_bad:
            bad += 1
            _hit(t)
    return ("ok" if bad == 0 else "bad", u"%d" % bad)
def _face_comps(shape, face_ids, component="f"):
    ids = sorted(set(int(i) for i in face_ids))
    if not ids:
        return []
    spans = []
    start = prev = ids[0]
    for i in ids[1:]:
        if i == prev + 1:
            prev = i
            continue
        spans.append((start, prev))
        start = prev = i
    spans.append((start, prev))
    comps = []
    for a, b in spans:
        if a == b:
            comps.append("%s.%s[%d]" % (shape, component, a))
        else:
            comps.append("%s.%s[%d:%d]" % (shape, component, a, b))
    return comps
_ISOLATED = {}
def _isolate_faces(uv2):
    panels = cmds.getPanel(type="modelPanel") or []
    focus = cmds.getPanel(withFocus=True)
    visible = cmds.getPanel(visiblePanels=True) or []
    panel = focus if focus in panels else next((p for p in panels if p in visible), None)
    if not panel:
        return u"未找到可用模型视口"
    if cmds.isolateSelect(panel, query=True, state=True):
        return u"当前视口已隔离，请先退出已有隔离"
    comps = []
    for sh in _meshes():
        fn, dag = _fn_of(sh)
        if uv2:
            _, ids = _uv2_overlap_bad_faces(fn)
        else:
            groups = {}
            for fi, key in enumerate(_face_world_keys(fn, dag)):
                groups.setdefault(key, []).append(fi)
            ids = [fi for group in groups.values() if len(group) > 1 for fi in group]
        comps.extend(_face_comps(sh, ids))
    if not comps:
        return u"选中网格未发现重叠面"
    sel = cmds.ls(selection=True, long=True) or []
    cmds.undoInfo(openChunk=True, chunkName="IsolateProblemFaces")
    try:
        cmds.select(comps, replace=True)
        cmds.isolateSelect(panel, state=True)
        cmds.isolateSelect(panel, loadSelected=True)
        name = cmds.isolateSelect(panel, query=True, viewObjects=True)
        if not name:
            raise RuntimeError(u"视口未建立隔离集合")
        _ISOLATED[panel] = cmds.ls(name, uuid=True)[0]
    except Exception:
        cmds.isolateSelect(panel, state=False)
        raise
    finally:
        try:
            cmds.select(sel, replace=True, noExpand=True) if sel else cmds.select(clear=True)
        finally:
            cmds.undoInfo(closeChunk=True)
    return u"已在 %s 隔离重叠面" % panel
def act_isolate_overlap():
    return _isolate_faces(False)
def _uv2_overlap_pairs(items):
    bad = set()
    for _ in _uv2_sweep(items, bad):
        pass
    return bad
def _uv2_sweep(items, bad):
    import heapq
    n = len(items)
    if n < 2:
        return
    vmin_all = min(it[2] for it in items)
    vmax_all = max(it[3] for it in items)
    span_v = max(vmax_all - vmin_all, 1e-9)
    K = int(max(8, min(512, math.sqrt(n) * 2.0)))
    base = 1
    while base < K:
        base *= 2
    cells = []
    for it in items:
        c0 = int((it[2] - vmin_all) / span_v * K)
        c1 = int((it[3] - vmin_all) / span_v * K)
        c0 = max(0, min(K - 1, c0))
        c1 = max(c0, min(K - 1, c1))
        cells.append((c0, c1))
    tree = [None] * (base * 2)
    def seg_nodes(c0, c1):
        l = c0 + base
        r = c1 + base + 1
        res = []
        while l < r:
            if l & 1:
                res.append(l)
                l += 1
            if r & 1:
                r -= 1
                res.append(r)
            l >>= 1
            r >>= 1
        return res
    def add_face(idx):
        c0, c1 = cells[idx]
        for p in seg_nodes(c0, c1):
            lst = tree[p]
            if lst is None:
                lst = set()
                tree[p] = lst
            lst.add(idx)
    def drop_face(idx):
        c0, c1 = cells[idx]
        for p in seg_nodes(c0, c1):
            lst = tree[p]
            if lst:
                lst.discard(idx)
    def collect(p, lo, hi, d0, d1, out):
        if hi < d0 or d1 < lo:
            return
        lst = tree[p]
        if lst:
            out.extend(lst)
        if lo == hi:
            return
        mid = (lo + hi) >> 1
        collect(p << 1, lo, mid, d0, d1, out)
        collect((p << 1) | 1, mid + 1, hi, d0, d1, out)
    order = sorted(range(n), key=lambda i: items[i][0])
    expiring = []
    stamp = [0] * n
    round_no = 0
    deadline = time.time() + .035
    for idx in order:
        if round_no % 32 == 0 and time.time() >= deadline:
            yield None
            deadline = time.time() + .035
        round_no += 1
        ia = items[idx]
        umin_i = ia[0]
        umax_i = ia[1]
        while expiring and expiring[0][0] < umin_i:
            _, j = heapq.heappop(expiring)
            drop_face(j)
        d0, d1 = cells[idx]
        cand = []
        collect(1, 0, base - 1, d0, d1, cand)
        for j in cand:
            if stamp[j] == round_no:
                continue
            stamp[j] = round_no
            ib = items[j]
            if ib[0] > umax_i:
                continue
            if ib[2] > ia[3] or ib[3] < ia[2]:
                continue
            if ia[5] in bad and ib[5] in bad:
                continue
            hit = False
            for t1 in ia[4]:
                for t2 in ib[4]:
                    if _tri_overlap(t1, t2):
                        hit = True
                        break
                if hit:
                    break
            if hit:
                bad.add(ia[5])
                bad.add(ib[5])
        add_face(idx)
        heapq.heappush(expiring, (umax_i, idx))
def _uv2_overlap_bad_faces(fn, ctx=None, shape=None):
    for result in _uv2_faces_steps(fn, ctx, shape):
        if result is not None:
            return result
def _uv2_faces_steps(fn, ctx, shape):
    sets = _uv_sets(fn)
    if len(sets) < 2:
        yield False, set()
        return
    if ctx is not None and shape is not None:
        polys = ctx.polys(shape, sets[1])
    else:
        polys = _face_uv_polys(fn, sets[1])
    if not polys:
        yield False, set()
        return
    items = []
    bad_faces = set()
    for fi, poly in enumerate(polys):
        if fi and fi % 2048 == 0:
            yield None
        if len(poly) < 3 or _poly_area(poly) <= _EPS:
            bad_faces.add(fi)
            continue
        tris = _uv_tris(poly)
        if not tris:
            bad_faces.add(fi)
            continue
        us = [p[0] for p in poly]
        vs = [p[1] for p in poly]
        items.append((min(us), max(us), min(vs), max(vs), tris, fi))
    for _ in _uv2_sweep(items, bad_faces):
        yield None
    yield True, bad_faces
def act_isolate_uv2_overlap():
    return _isolate_faces(True)
def act_restore_visible():
    count = 0
    for panel, uid in list(_ISOLATED.items()):
        if panel in (cmds.getPanel(type="modelPanel") or []) and cmds.isolateSelect(
                panel, query=True, state=True):
            name = cmds.isolateSelect(panel, query=True, viewObjects=True)
            if name and cmds.ls(name, uuid=True) == [uid]:
                cmds.isolateSelect(panel, state=False)
                count += 1
        _ISOLATED.pop(panel, None)
    return u"退出 %d 个视口隔离" % count if count else u"没有工具创建的隔离"
def tool_namespace_editor():
    mel.eval("namespaceEditor()")
def tool_color_set_editor():
    mel.eval("colorSetEditor()")
def tool_file_path_editor():
    mel.eval("filePathEditorWin()")
def tool_delete_attribute():
    mel.eval("dynDeleteAttrWin({})")
_HARD_EDGE_NEXT = "color"
def _hard_edge_label():
    return (u"硬边（虚实线）" if _HARD_EDGE_NEXT == "soft" else u"硬边（颜色）")
def _selected_mesh_shapes():
    shapes = cmds.ls(type="mesh", long=True, selection=True)
    if not shapes:
        try:
            sel = cmds.ls(selection=True, long=True) or []
            shapes = cmds.listRelatives(sel, shapes=True, type="mesh", fullPath=True) or []
        except Exception:
            shapes = []
    return shapes
def _he_flag(shapes, flag):
    for sh in shapes:
        try:
            val = cmds.polyOptions(sh, query=True, **{flag: True})
            if val and val[0]:
                return True
        except Exception:
            pass
    return False
def tool_toggle_hard_edge_display():
    global _HARD_EDGE_NEXT
    shapes = _selected_mesh_shapes()
    if shapes:
        if _he_flag(shapes, "hardEdgeColor"):
            _HARD_EDGE_NEXT = "soft"
        elif _he_flag(shapes, "softEdge"):
            _HARD_EDGE_NEXT = "color"
    if _HARD_EDGE_NEXT == "color":
        cmds.polyOptions(hardEdgeColor=True, activeObjects=True)
        _HARD_EDGE_NEXT = "soft"
    else:
        cmds.polyOptions(softEdge=True, activeObjects=True)
        _HARD_EDGE_NEXT = "color"
    return _hard_edge_label()
_VERTEX_NORMALS_SHOWN = False
TOOL_BUTTONS = {}
def _vn_query(shapes):
    shown = False
    for sh in shapes:
        try:
            disp = cmds.polyOptions(sh, query=True, displayNormal=True)
            point = cmds.polyOptions(sh, query=True, point=True)
            if disp and disp[0] and point and point[0]:
                shown = True
        except Exception:
            pass
    return shown
def tool_toggle_vertex_normals():
    global _VERTEX_NORMALS_SHOWN
    shapes = cmds.ls(type="mesh", long=True, selection=True)
    if not shapes:
        try:
            sel = cmds.ls(selection=True, long=True) or []
            shapes = cmds.listRelatives(sel, shapes=True, type="mesh", fullPath=True) or []
        except Exception:
            shapes = []
    if shapes:
        cur = _vn_query(shapes)
        for sh in shapes:
            try:
                if cur:
                    cmds.polyOptions(sh, displayNormal=False)
                else:
                    cmds.polyOptions(sh, displayNormal=True, point=True)
            except Exception:
                pass
        _VERTEX_NORMALS_SHOWN = _vn_query(shapes)
    else:
        try:
            cmds.toggle(normal=True)
            _VERTEX_NORMALS_SHOWN = bool(cmds.toggle(query=True, normal=True))
        except Exception:
            _VERTEX_NORMALS_SHOWN = False
    return (u"隐藏顶点法线" if _VERTEX_NORMALS_SHOWN else u"显示顶点法线")
def tool_delete_unused_nodes():
    cmds.undoInfo(openChunk=True)
    msg = u""
    try:
        result = mel.eval(u"MLdeleteUnused;")
        try:
            count = int(result)
        except Exception:
            count = 0
        msg = (u"已删除 %d 个未使用节点" % count) if count else u"没有需要删除的未使用节点"
    except Exception as exc:
        msg = u"删除未使用节点失败:%s" % _safe_text(exc)[:60]
    finally:
        cmds.undoInfo(closeChunk=True)
    cmds.warning(msg)
    return msg
def tool_reset_camera():
    cams = []
    try:
        focus = cmds.getPanel(withFocus=True)
        if focus and cmds.getPanel(focus, exists=True) and \
                cmds.getPanel(typeOf=focus) == "modelPanel":
            cam = cmds.getPanel(focus, query=True, camera=True)
            if cam:
                cams.append(cam)
    except Exception:
        pass
    if not cams:
        try:
            panels = cmds.getPanel(type="modelPanel") or []
            for p in panels:
                cam = cmds.getPanel(p, query=True, camera=True)
                if cam and cam not in cams:
                    cams.append(cam)
        except Exception:
            pass
    if not cams:
        try:
            defaults = set(cmds.ls(defaultNodes=True) or [])
            allcams = cmds.ls(type="camera") or []
            cams = [c for c in allcams if c in defaults] or allcams
        except Exception:
            cams = []
    cmds.undoInfo(openChunk=True)
    done = 0
    try:
        for cam in cams:
            try:
                cmds.viewSet(cam, home=True)
                done += 1
            except Exception:
                continue
    finally:
        cmds.undoInfo(closeChunk=True)
    msg = (u"已重置 %d 个摄像机到初始位置" % done) if done else u"未找到可重置的摄像机"
    cmds.warning(msg)
    return msg
TOOLS = [
    (u"名称空间编辑器", tool_namespace_editor),
    (u"颜色集编辑器",   tool_color_set_editor),
    (u"文件路径编辑器", tool_file_path_editor),
    (u"删除属性",       tool_delete_attribute),
    (u"硬边（颜色）",    tool_toggle_hard_edge_display),
    (u"显示顶点法线",    tool_toggle_vertex_normals),
]
TOOL_LABEL_FUNCS = set([tool_toggle_vertex_normals, tool_toggle_hard_edge_display])
def _tool_label_for(func, default_label):
    if func is tool_toggle_vertex_normals:
        return (u"隐藏顶点法线" if _VERTEX_NORMALS_SHOWN else u"显示顶点法线")
    if func is tool_toggle_hard_edge_display:
        return _hard_edge_label()
    return default_label
def _run_tool(index):
    label, func = TOOLS[index]
    try:
        ret = func()
        if func in TOOL_LABEL_FUNCS and isinstance(ret, (str, _UNICODE)):
            btn = TOOL_BUTTONS.get(index)
            if btn:
                cmds.button(btn, edit=True, label=ret)
            cmds.warning(ret)
    except Exception as exc:
        cmds.warning(u"工具执行失败[%s]:%s" % (label, _safe_text(exc)[:40]))
def _run_isolate(kind):
    label, func = ((u"孤立叠加面", act_isolate_overlap) if kind == "face"
                   else (u"孤立2U重叠", act_isolate_uv2_overlap))
    try:
        msg = func()
        if msg:
            cmds.warning(msg)
    except Exception as exc:
        cmds.warning(u"孤立执行失败[%s]:%s" % (label, _safe_text(exc)[:40]))
def _run_restore():
    try:
        msg = act_restore_visible()
        if msg:
            cmds.warning(msg)
    except Exception as exc:
        cmds.warning(u"恢复显示失败:%s" % _safe_text(exc)[:40])
ITEMS = [
    ("uv_fill",      u"1U填充率",  "check",  det_uv_fill,        "uv"),
    ("unity_verts",  u"团结顶点",   "check", det_unity_verts,    "uv"),
    ("uv3_density",  u"3U精度",    "check",  det_uv3_density,    "uv"),
    ("uv_channels",  u"UV通道量",  "check",  det_uv_channels,    "uv"),
    ("uv2_flip",     u"2U反转",    "check",  det_uv2_flip,       "uv"),
    ("uv2_out",      u"2U溢出",    "check",  det_uv2_out,        "uv"),
    ("uv2_overlap",  u"2U重叠",    "check",  det_uv2_overlap,    "uv"),
    ("uv_gap",       u"UV间距",    "check",  det_uv_gap,         "uv"),
    ("overlap_face", u"叠加面",    "check",  det_overlap_face,   "mesh"),
    ("ngon",         u"多边形面",  "check",  det_ngon,           "mesh"),
    ("concave_face", u"凹面",    "check",  det_concave_face,   "mesh"),
    ("holed_face",   u"带洞面",   "check",  det_holed_face,     "mesh"),
    ("empty_obj",    u"空物体",    "check",  det_empty,          "mesh"),
    ("dead_vertex",  u"模型废点",  "check",  det_dead_vertex,    "mesh"),
    ("vertex_color", u"顶点颜色",  "check",  det_vcolor,         "mesh"),
    ("normal_locked", u"法线锁定",  "check",  det_normal_locked,  "mesh"),
    ("origin_zero",  u"冻结变化",  "check",  det_origin,         "coord"),
    ("unused_shader", u"未用材质球", "check", det_unused_shader, "mat"),
    ("mat_texture",  u"材质贴图",  "check",  det_mat_texture,   "mat"),
    ("mat_type",     u"材质类型",  "check",  det_mat_type,       "mat"),
    ("axis_rotate",  u"模型轴属性", "axis",   det_axis_pivot,     "coord"),
]
CTX_KEYS = set(["uv_fill", "uv3_density", "uv2_flip", "uv2_out",
                "uv2_overlap", "uv_gap", "unity_verts"])
def _items_of_group(group):
    return [e for e in ITEMS if e[4] == group]
def _display_text(key, kind, level, text):
    if key in VALUE_KEYS or level == "info":
        return text
    if key == "mat_texture":
        return u"无链接节点" if level == "ok" else u"有节点链接"
    return u"正常" if level == "ok" else u"需调整"
_JOB = None
_RESULTS = {}
_STATUS = {}
_REPORT = WINDOW + "_report"
_ENTRIES = dict((e[0], e) for e in ITEMS)
_COUNT_CHECKS = set(("uv2_overlap", "uv2_flip", "uv2_out", "overlap_face",
                     "concave_face", "holed_face", "dead_vertex", "mat_texture"))
def _status(msg, busy=False):
    if _STATUS:
        cmds.text(_STATUS["label"], edit=True, label=msg, annotation=msg)
        cmds.button(_STATUS["cancel"], edit=True, enable=busy)
def _issue_count():
    return sum(r["level"] in ("bad", "warn") for r in _RESULTS.values())
def _close_report():
    if cmds.window(_REPORT, exists=True):
        cmds.deleteUI(_REPORT)
def _locate(keys, models=False):
    targets = set()
    for key in keys:
        row = _RESULTS.get(key)
        if row and row["level"] in ("bad", "warn"):
            targets.update(row["nodes" if models else "targets"])
    valid = cmds.ls(sorted(targets), long=True) if targets else []
    if not valid:
        cmds.warning(u"无可定位项，场景变化后请重新检查")
        return
    cmds.select(valid, replace=True, noExpand=True)
def _save_report(*args):
    import json
    files = cmds.fileDialog2(fileMode=0, caption=u"保存检查报告", fileFilter="JSON (*.json)")
    if not files:
        return
    try:
        data = [_RESULTS[e[0]] for e in ITEMS if e[0] in _RESULTS]
        with open(files[0], "wb") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))
    except Exception as exc:
        cmds.warning(_safe_text(exc))
def _report(*args):
    if not _RESULTS or _JOB:
        cmds.warning(u"请完成检查或取消后再查看")
        return
    _close_report()
    cmds.window(_REPORT, title=u"检查汇总", widthHeight=(510, 410))
    cmds.columnLayout(adjustableColumn=True, rowSpacing=5)
    cmds.text(label=u"已检查 %d 项，异常或失败 %d 项。双击一行定位。" %
              (len(_RESULTS), _issue_count()))
    visible = []
    def locate(*_):
        indices = cmds.textScrollList(rows, q=True, selectIndexedItem=True) or []
        _locate([visible[i-1] for i in indices])
    def populate(*_):
        only = cmds.checkBox(toggle, q=True, value=True)
        cmds.textScrollList(rows, edit=True, removeAll=True)
        del visible[:]
        for key, label, _, _, _group in ITEMS:
            r = _RESULTS.get(key)
            if not r or (only and r["level"] not in ("bad", "warn")):
                continue
            visible.append(key)
            state = {"bad": u"异常", "warn": u"失败", "ok": u"通过", "info": u"信息"}
            cmds.textScrollList(rows, edit=True, append=u"[%s]  %s    %s    %.3fs" %
                                (state[r["level"]], label, r["text"], r["seconds"]))
    toggle = cmds.checkBox(label=u"只显示异常和失败", value=bool(_issue_count()), changeCommand=populate)
    rows = cmds.textScrollList(height=260, allowMultiSelection=True, doubleClickCommand=locate)
    populate()
    cmds.button(label=u"定位所选项", command=locate)
    cmds.button(label=u"选择全部异常节点", command=lambda *_: _locate(_RESULTS, True))
    cmds.button(label=u"保存 JSON 报告", command=_save_report)
    cmds.showWindow(_REPORT)
def _record(job, key, level, text):
    targets, nodes = [], set()
    for (node, kind), ids in job["hits"].items():
        nodes.add(node)
        targets.extend(_face_comps(node, ids, kind) if kind else [node])
    row = dict(key=key, label=_ENTRIES[key][1], level=level, text=text,
               seconds=round(job["elapsed"], 5), nodes=sorted(nodes), targets=sorted(targets),
               selection=job["selection"])
    if key == "uv_gap":
        row.update(detail=UV_GAP_LAST_INFO, texture=UV_GAP_TEX_PX, threshold=UV_GAP_PX_VALUE)
    _RESULTS[key] = row
    if key in RESULT_FIELDS:
        tip = u"%s  %.3fs  %s" % (text, row["seconds"], row.get("detail", u""))
        display = text if level == "warn" else _display_text(key, "check", level, text)
        cmds.textField(RESULT_FIELDS[key], edit=True, text=display,
                       backgroundColor=COLORS[level], annotation=tip)
def _evaluate(job, key, meshes):
    if key == "axis_rotate":
        return _run_axis()
    if not meshes and key not in SCENE_KEYS:
        return "info", u"未选网格"
    func = _ENTRIES[key][3]
    if key in CTX_KEYS:
        return func(meshes, job["uv"])
    return func(meshes)
def _step(job):
    global _ACTIVE_CHECK
    key = job["keys"][job["index"]]
    meshes = job["meshes"]
    split = key in _COUNT_CHECKS and len(meshes) > 1
    start = job["offset"]
    part = meshes[start:start+4] if split else meshes
    before = time.time()
    _ACTIVE_CHECK = job
    try:
        if key == "uv2_overlap" and part:
            if "sweep" not in job:
                job["sweep"] = _uv2_steps(part, job["uv"])
            result = next(job["sweep"])
            if result is None:
                return
            del job["sweep"]
            level, text = result
        else:
            level, text = _evaluate(job, key, part)
        if split:
            if level != "info":
                job["total"] += int(text)
            elif job["total"] == 0:
                job["notes"].append(text)
            job["offset"] += len(part)
            if job["offset"] < len(meshes):
                return
            if len(job["notes"]) == (len(meshes)+3)//4:
                level, text = "info", u"无有效面" if u"无有效面" in job["notes"] else text
            else:
                level, text = ("bad" if job["total"] else "ok"), u"%d" % job["total"]
    except Exception as exc:
        level, text = "warn", u"检测失败 " + _safe_text(exc)
        job.pop("sweep", None)
        job["hits"].clear()
    finally:
        _ACTIVE_CHECK = None
        job["elapsed"] += time.time() - before
    _record(job, key, level, text)
    job.update(index=job["index"]+1, offset=0, hits={}, elapsed=0., total=0, notes=[])
def _cancel(*args):
    global _JOB
    if _JOB:
        _JOB = None
        _status(u"已取消，保留已完成结果")
def _tick(job):
    global _JOB
    if job is not _JOB:
        return
    if not cmds.window(WINDOW, exists=True):
        _JOB = None
        return
    try:
        import maya.utils
        if job["index"] < len(job["keys"]):
            key = job["keys"][job["index"]]
            _status(u"%d/%d  %s  %d 个网格" % (job["index"]+1, len(job["keys"]),
                    _ENTRIES[key][1], len(job["meshes"])), True)
            _step(job)
            maya.utils.executeDeferred(_tick, job)
            return
        _JOB = None
        _status(u"本次 %d 项 · 累计异常 %d · %.2fs" %
                (len(job["keys"]), _issue_count(), time.time()-job["start"]))
        if job.get("finish"):
            job["finish"]()
    except Exception as exc:
        _JOB = None
        _status(u"任务中止")
        cmds.warning(_safe_text(exc))
def _start(keys, selection=None, finish=None):
    global _JOB
    _cancel()
    _close_report()
    sel = _selection() if selection is None else selection
    if any(r["selection"] != sel for r in _RESULTS.values()):
        _reset_results()
    for key in keys:
        _RESULTS.pop(key, None)
        if key in RESULT_FIELDS:
            cmds.textField(RESULT_FIELDS[key], edit=True, text=u"—", annotation=u"",
                           backgroundColor=COLORS["info"])
        if key == "axis_rotate":
            for field in AXIS_FIELDS.values():
                cmds.textField(field, edit=True, text=u"—", backgroundColor=COLORS["info"])
    _JOB = dict(keys=keys, selection=sel, meshes=_meshes(sel), uv=_UvCtx(), cache={},
                hits={}, index=0, offset=0, elapsed=0., total=0, notes=[],
                start=time.time(), finish=finish)
    import maya.utils
    _status(u"准备检查 %d 个网格" % len(_JOB["meshes"]), True)
    maya.utils.executeDeferred(_tick, _JOB)
def _run_item(key):
    _start([key])
def _run_group(want_uv):
    _start([e[0] for e in ITEMS if (e[4] == "uv") == want_uv])
def _reset_results(*args):
    global _JOB
    _JOB = None
    _RESULTS.clear()
    _close_report()
    if cmds.window(WINDOW, exists=True):
        for field in list(RESULT_FIELDS.values()) + list(AXIS_FIELDS.values()):
            cmds.textField(field, edit=True, text=u"—", annotation=u"", backgroundColor=COLORS["info"])
        _status(u"等待检查")
def _gap_mark_stale():
    global UV_GAP_LAST_INFO
    UV_GAP_LAST_INFO = u""
    if _JOB and "uv_gap" in _JOB["keys"]:
        _cancel()
    _RESULTS.pop("uv_gap", None)
    _close_report()
    field = RESULT_FIELDS.get("uv_gap")
    if not field:
        return
    try:
        cmds.textField(field, edit=True, text=u"需点UV检查重算",
                       backgroundColor=COLORS["info"], annotation=u"")
    except Exception:
        pass
def _uv_preset(save):
    import json
    global UV_GAP_TEX_PX, UV_GAP_PX_VALUE
    paths = cmds.fileDialog2(fileMode=0 if save else 1, fileFilter="UV preset (*.json)",
                             caption=u"保存 UV 预设" if save else u"加载 UV 预设")
    if not paths:
        return
    try:
        if save:
            with open(paths[0], "wb") as f:
                f.write(json.dumps(dict(texture=UV_GAP_TEX_PX, threshold=UV_GAP_PX_VALUE)).encode("ascii"))
            return
        with open(paths[0], "rb") as f:
            data = json.loads(f.read().decode("utf-8-sig"))
        tex, thr = float(data["texture"]), float(data["threshold"])
        if tex not in UV_GAP_TEX_OPTIONS or not 0 <= thr <= 64:
            raise ValueError(u"不支持的分辨率或间距阈值")
        cmds.optionMenu(GAP_FIELDS["tex_px"], edit=True, select=UV_GAP_TEX_OPTIONS.index(tex)+1)
        cmds.floatField(GAP_FIELDS["px_thr"], edit=True, value=thr)
        UV_GAP_TEX_PX, UV_GAP_PX_VALUE = tex, thr
        _gap_mark_stale()
    except Exception as exc:
        cmds.warning(u"预设操作失败 " + _safe_text(exc))
def _gap_tex_changed(*_args):
    global UV_GAP_TEX_PX
    field = GAP_FIELDS.get("tex_px")
    if not field:
        return
    try:
        idx = int(cmds.optionMenu(field, query=True, select=True)) - 1
    except Exception:
        idx = UV_GAP_TEX_OPTIONS.index(int(UV_GAP_TEX_DEFAULT))
    if idx < 0 or idx >= len(UV_GAP_TEX_OPTIONS):
        idx = UV_GAP_TEX_OPTIONS.index(int(UV_GAP_TEX_DEFAULT))
    UV_GAP_TEX_PX = float(UV_GAP_TEX_OPTIONS[idx])
    _gap_mark_stale()
def _gap_thr_changed(*_args):
    global UV_GAP_PX_VALUE
    field = GAP_FIELDS.get("px_thr")
    if not field:
        return
    try:
        val = float(cmds.floatField(field, query=True, value=True))
    except Exception:
        return
    UV_GAP_PX_VALUE = max(0.0, val)
    _gap_mark_stale()
def _run_axis():
    level, vals = det_axis_pivot()
    if vals is None:
        texts = [u"—", u"—", u"—"]
        color = COLORS["info"]
    else:
        texts = [u"%.2f" % vals[0], u"%.2f" % vals[1], u"%.2f" % vals[2]]
        all_zero = all(abs(float(v)) < 1e-6 for v in vals)
        color = COLORS["ok"] if all_zero else COLORS["bad"]
    for axis, txt in zip(("x", "y", "z"), texts):
        cmds.textField(AXIS_FIELDS[axis], edit=True, text=txt, backgroundColor=color)
    if vals is not None and not all_zero:
        _hit(_selected_transform())
        return "bad", u", ".join(texts)
    return ("info" if vals is None else "ok"), u", ".join(texts)
def _run_uv():
    _run_group(True)
def _run_all():
    _run_group(False)
def _clear():
    _reset_results()
    _system_result(u"—", "info")
    try:
        _virus_refresh()
    except Exception:
        pass
def _system_result(text, color="info"):
    field = SYSTEM_FIELDS.get("result")
    if field and cmds.textField(field, exists=True):
        cmds.textField(field, edit=True, text=text,
                       backgroundColor=COLORS.get(color, COLORS["info"]))
UNITS_DEFAULT = {"linear": "cm", "angle": "deg", "time": "film"}
_UNITS_RESET_ARMED = False
def _units_button_label():
    return u"重置默认单位" if _UNITS_RESET_ARMED else u"单位检查"
def _refresh_units_button():
    try:
        btn = SYSTEM_FIELDS.get("units_btn")
        if btn and cmds.button(btn, exists=True):
            cmds.button(btn, edit=True, label=_units_button_label())
    except Exception:
        pass
def _check_units(*_args):
    global _UNITS_RESET_ARMED
    try:
        linear = cmds.currentUnit(query=True, linear=True)
        angle = cmds.currentUnit(query=True, angle=True)
        time_u = cmds.currentUnit(query=True, time=True)
        text = u"线性:%s 角度:%s 时间:%s" % (linear, angle, time_u)
        is_default = (linear == UNITS_DEFAULT["linear"] and
                      angle == UNITS_DEFAULT["angle"] and
                      time_u == UNITS_DEFAULT["time"])
        if is_default:
            _UNITS_RESET_ARMED = False
            _refresh_units_button()
            _system_result(u"默认单位 · %s" % text, "ok")
            return
        if _UNITS_RESET_ARMED:
            cmds.currentUnit(linear=UNITS_DEFAULT["linear"],
                             angle=UNITS_DEFAULT["angle"],
                             time=UNITS_DEFAULT["time"],
                             updateAnimation=False)
            _UNITS_RESET_ARMED = False
            _refresh_units_button()
            after = (cmds.currentUnit(query=True, linear=True),
                     cmds.currentUnit(query=True, angle=True),
                     cmds.currentUnit(query=True, time=True))
            ok = (after == (UNITS_DEFAULT["linear"],
                            UNITS_DEFAULT["angle"],
                            UNITS_DEFAULT["time"]))
            if ok:
                _system_result(u"已重置为默认单位(cm / deg / 24fps)", "ok")
            else:
                _system_result(u"重置未生效: %s" % (
                    u"线性:%s 角度:%s 时间:%s" % after), "bad")
            return
        _UNITS_RESET_ARMED = True
        _refresh_units_button()
        _system_result(u"%s · 非默认，再点一次重置" % text, "warn")
    except Exception as exc:
        _system_result(u"单位检查失败:%s" % _safe_text(exc)[:24], "bad")
def _autosave(*_args):
    try:
        enabled = bool(cmds.autoSave(query=True, enable=True))
        interval = float(cmds.autoSave(query=True, interval=True))
        if interval >= 60.0 and abs(interval % 60.0) < 1e-3:
            span = u"每%d分钟" % int(interval / 60.0)
        else:
            span = u"每%s秒" % (int(interval) if interval == int(interval) else interval)
        if enabled:
            _system_result(u"自动保存:已启动(%s)" % span, "ok")
            return
        cmds.autoSave(enable=True, prompt=False, limitBackups=True,
                      maxBackups=10, interval=900, destination=0)
        _system_result(u"自动保存已开启(每15分钟/最多10份)", "ok")
    except Exception as exc:
        _system_result(u"自动保存操作失败:%s" % _safe_text(exc)[:24], "bad")
def _open_autosave_folder(*_args):
    try:
        dest = int(cmds.autoSave(query=True, destination=True))
        raw = cmds.autoSave(query=True, destinationFolder=True)
        if dest == 1:
            named = cmds.autoSave(query=True, folder=True)
            if not named:
                _system_result(u"Maya 未设置命名文件夹，请先到偏好设置指定", "warn")
                return
        elif dest == 2:
            env_dir = os.environ.get("MAYA_AUTOSAVE_FOLDER")
            if not env_dir:
                _system_result(u"环境变量 MAYA_AUTOSAVE_FOLDER 未设置", "warn")
                return
        if not raw:
            _system_result(u"未获取到自动保存路径", "warn")
            return
        folder = os.path.normpath(raw)
        if not os.path.isdir(folder):
            try:
                os.makedirs(folder)
            except Exception:
                pass
        try:
            import subprocess
            if sys.platform == "win32":
                subprocess.Popen(["explorer", folder])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
        except Exception:
            os.startfile(folder)
        tag = (u"项目", u"命名文件夹", u"环境变量")[dest] if dest in (0, 1, 2) else u"Maya"
        _system_result(u"已打开(%s): %s" % (tag, folder), "ok")
        field = SYSTEM_FIELDS.get("result")
        if field and cmds.textField(field, exists=True):
            cmds.textField(field, edit=True, annotation=folder)
    except Exception as exc:
        _system_result(u"打开文件夹失败:%s" % _safe_text(exc)[:24], "bad")
def _clear_selected_attrs(*_args):
    meshes = _meshes()
    if not meshes:
        _system_result(u"未选网格", "warn")
        return
    nodes = []
    for sh in meshes:
        if sh not in nodes:
            nodes.append(sh)
        try:
            parents = cmds.listRelatives(sh, parent=True, fullPath=True) or []
        except Exception:
            parents = []
        for p in parents:
            try:
                is_xform = (cmds.nodeType(p) == "transform")
            except Exception:
                is_xform = False
            if is_xform and p not in nodes:
                nodes.append(p)
    removed = 0
    skipped = 0
    old_err = None
    old_warn = None
    try:
        old_err = bool(cmds.scriptEditorInfo(query=True, suppressErrors=True))
        old_warn = bool(cmds.scriptEditorInfo(query=True, suppressWarnings=True))
        cmds.scriptEditorInfo(edit=True, suppressErrors=True, suppressWarnings=True)
    except Exception:
        old_err = None
    try:
        cmds.undoInfo(openChunk=True, chunkName=u"一键删除属性")
    except Exception:
        pass
    try:
        for node in nodes:
            try:
                names = cmds.listAttr(node, userDefined=True) or []
            except Exception:
                continue
            for attr in names:
                try:
                    if cmds.attributeQuery(attr, node=node, listParent=True):
                        continue
                except Exception:
                    pass
                plug = node + "." + attr
                try:
                    cmds.deleteAttr(node, attribute=attr)
                    removed += 1
                except Exception:
                    try:
                        if cmds.getAttr(plug, lock=True):
                            cmds.setAttr(plug, edit=True, lock=False)
                            cmds.deleteAttr(node, attribute=attr)
                            removed += 1
                        else:
                            skipped += 1
                    except Exception:
                        skipped += 1
    finally:
        try:
            cmds.undoInfo(closeChunk=True)
        except Exception:
            pass
        if old_err is not None:
            try:
                cmds.scriptEditorInfo(
                    edit=True, suppressErrors=old_err, suppressWarnings=old_warn)
            except Exception:
                pass
    if removed == 0 and skipped == 0:
        _system_result(u"所选模型没有自定义属性", "info")
    else:
        msg = u"已删除 %d 个自定义属性（%d 个节点）" % (removed, len(nodes))
        if skipped:
            msg += u"，跳过 %d 个" % skipped
        _system_result(msg, "ok" if skipped == 0 else "warn")
_CLEAN_TYPES = frozenset(("unitConversion", "multiplyDivide", "plusMinusAverage",
                          "multDoubleLinear", "addDoubleLinear", "reverse", "clamp",
                          "condition", "blendColors", "setRange"))
def _single_path(name):
    paths = cmds.ls(name, long=True) or []
    if len(paths) != 1:
        raise ValueError(u"无法唯一识别节点")
    return paths[0]
def _cleanup_candidates():
    defaults = set(cmds.ls(defaultNodes=True) or [])
    selected = set(cmds.ls(selection=True, long=True, objectsOnly=True) or [])
    result = {}
    for src in selected:
        try:
            kind = cmds.nodeType(src)
            if kind == "transform":
                if not cmds.listRelatives(src, shapes=True, ni=True, type="mesh"):
                    continue
            elif kind != "mesh":
                continue
            outputs = cmds.listConnections(src, source=False, destination=True) or []
        except Exception:
            continue
        for name in outputs:
            try:
                node = _single_path(name)
                nt = cmds.nodeType(node)
                if nt not in _CLEAN_TYPES or node in selected or node in defaults:
                    continue
                if cmds.referenceQuery(node, isNodeReferenced=True) or cmds.lockNode(
                        node, query=True, lock=True)[0]:
                    continue
                if cmds.listConnections(node, source=False, destination=True):
                    continue
                inputs = cmds.listConnections(node, source=True, destination=False) or []
                if set(_single_path(n) for n in inputs) != set([src]):
                    continue
                uid = cmds.ls(node, uuid=True)[0]
                result[uid] = (node, nt, src)
            except Exception:
                continue
    return result
def _delete_selected_output_nodes(*_args):
    candidates = _cleanup_candidates()
    if not candidates:
        _system_result(u"没有可安全清理的输出节点", "info")
        return
    chosen = []
    def preview():
        form = cmds.setParent(query=True)
        column = cmds.columnLayout(adjustableColumn=True, rowSpacing=6, width=480)
        cmds.text(label=u"可清理 %d 个无下游的计算节点。仅删除勾选项。" % len(candidates))
        cmds.scrollLayout(height=230, childResizable=True)
        cmds.columnLayout(adjustableColumn=True)
        boxes = []
        for uid, (node, nt, src) in sorted(candidates.items(), key=lambda item: item[1]):
            box = cmds.checkBox(label=u"%s  [%s]" % (node, nt), value=False,
                                annotation=u"来源模型  " + _to_unicode(src))
            boxes.append((uid, box))
        cmds.setParent(column)
        def accept(*_):
            chosen[:] = [uid for uid, box in boxes if cmds.checkBox(box, q=True, value=True)]
            cmds.layoutDialog(dismiss="apply")
        cmds.button(label=u"删除勾选项", command=accept)
        cmds.button(label=u"取消", command=lambda *_: cmds.layoutDialog(dismiss="cancel"))
        cmds.formLayout(form, edit=True, attachForm=[(column, side, 8)
                        for side in ("top", "bottom", "left", "right")])
    if cmds.layoutDialog(title=u"预览输出节点", ui=preview) != "apply" or not chosen:
        return
    if not cmds.undoInfo(query=True, state=True):
        _system_result(u"撤销已关闭，未删除", "warn")
        return
    current = _cleanup_candidates()
    deleted = 0
    cmds.undoInfo(openChunk=True, chunkName="CleanUnusedOutputs")
    try:
        for uid in chosen:
            if current.get(uid) != candidates[uid]:
                continue
            node = current[uid][0]
            try:
                cmds.delete(node)
                deleted += 1
            except Exception as exc:
                cmds.warning(u"%s  %s" % (node, _safe_text(exc)))
    finally:
        cmds.undoInfo(closeChunk=True)
    skipped = len(chosen) - deleted
    _system_result(u"已删除 %d，跳过 %d" % (deleted, skipped), "warn" if skipped else "ok")
def _clear_vertex_colors(*_args):
    meshes = _meshes()
    if not meshes:
        _system_result(u"未选网格", "warn")
        return
    total = 0
    done_mesh = 0
    failed = 0
    try:
        cmds.undoInfo(openChunk=True, chunkName=u"一键删除顶点颜色")
    except Exception:
        pass
    try:
        for shape in meshes:
            try:
                sets = cmds.polyColorSet(shape, query=True, allColorSets=True) or []
            except Exception:
                sets = []
            if not sets:
                continue
            hit = 0
            for cs in list(sets):
                try:
                    cmds.polyColorSet(shape, delete=True, colorSet=cs)
                    hit += 1
                except Exception:
                    failed += 1
            try:
                left = cmds.polyColorSet(shape, query=True, allColorSets=True) or []
                failed += len(left)
            except Exception:
                pass
            if hit:
                total += hit
                done_mesh += 1
    finally:
        try:
            cmds.undoInfo(closeChunk=True)
        except Exception:
            pass
    if total:
        msg = u"已删除 %d 个顶点颜色集（%d 个网格）" % (total, done_mesh)
        if failed:
            msg += u"，%d 个未清除" % failed
        _system_result(msg, "ok" if not failed else "warn")
    elif failed:
        _system_result(u"%d 个顶点颜色集清除失败" % failed, "warn")
    else:
        _system_result(u"所选模型没有顶点颜色", "info")
def _rename_result(text, color="info"):
    field = RENAME_FIELDS.get("result")
    if field and cmds.textField(field, exists=True):
        cmds.textField(field, edit=True, text=text,
                       backgroundColor=COLORS.get(color, COLORS["info"]))
def _panel_ctrl(store, key, kind, default):
    w = store.get(key)
    if not w:
        return default
    try:
        if kind == "optionMenu":
            return cmds.optionMenu(w, query=True, select=True)
        if kind == "checkBox":
            return bool(cmds.checkBox(w, query=True, value=True))
        if kind == "radioButton":
            return bool(cmds.radioButton(w, query=True, select=True))
        if kind == "textField":
            return cmds.textField(w, query=True, text=True)
        if kind == "intField":
            return cmds.intField(w, query=True, value=True)
    except Exception:
        pass
    return default
def _rename_ctrl(key, kind, default):
    return _panel_ctrl(RENAME_FIELDS, key, kind, default)
def _io_ctrl(key, kind, default):
    return _panel_ctrl(IO_FIELDS, key, kind, default)
def _io_result(text, color="info"):
    field = IO_FIELDS.get("result")
    if field and cmds.textField(field, exists=True):
        cmds.textField(field, edit=True, text=text,
                       backgroundColor=COLORS.get(color, COLORS["info"]))
def _io_sync_name_editable(*_args):
    w = IO_FIELDS.get("name_txt")
    if not w or not cmds.textField(w, exists=True):
        return
    each = _io_ctrl("mode_each", "radioButton", True)
    try:
        cmds.textField(w, edit=True, editable=not bool(each))
    except Exception:
        pass
def _rename_text_error(text, check_first=True):
    text = text or u""
    bad = []
    seen = set()
    for ch in text:
        o = ord(ch)
        if (65 <= o <= 90) or (97 <= o <= 122) or (48 <= o <= 57) or o == 95:
            continue
        if ch not in seen:
            seen.add(ch)
            bad.append(ch)
    first = text[0] if text else u""
    first_bad = bool(check_first and first) and not (
        first == u"_" or (65 <= ord(first) <= 90) or (97 <= ord(first) <= 122))
    if not bad and not first_bad:
        return None
    def show(ch):
        if ch == u" ":
            return u"空格"
        if ch == u"\t":
            return u"Tab"
        if ch in (u"\r", u"\n"):
            return u"换行"
        return ch
    parts = []
    if first_bad:
        parts.append(u"首字符不能以数字或非法字符开头")
    if bad:
        parts.append(u"含非法字符 " + u"、".join(u"“%s”" % show(c) for c in bad[:8]))
    short = u"；".join(parts)
    full = short + u"。Maya 节点名仅允许英文字母、数字和下划线" + (
        u"，且必须以字母或下划线开头" if check_first else u"")
    return short, full
def _rename_prefix_error(prefix):
    return _rename_text_error(prefix, True)
def _confirm_rename(planned):
    seen = set()
    rows = []
    blocked = False
    for node, name in planned:
        path = node.rsplit("|", 1)[0] + "|" + name
        issue = u""
        if path in seen or (path != node and cmds.objExists(path)):
            issue = u" [重名]"
        elif cmds.lockNode(node, q=True, lock=True)[0] or cmds.referenceQuery(node, isNodeReferenced=True):
            issue = u" [锁定或引用]"
        seen.add(path)
        blocked = blocked or bool(issue)
        rows.append(u"%s  →  %s%s" % (node, name, issue))
    def preview():
        form = cmds.setParent(q=True)
        col = cmds.columnLayout(adjustableColumn=True, width=540, rowSpacing=5)
        cmds.text(label=u"发现冲突，请调整命名规则" if blocked else u"将处理 %d 个模型" % len(rows))
        cmds.textScrollList(append=rows, height=255)
        cmds.button(label=u"确认重命名", enable=not blocked,
                    command=lambda *_: cmds.layoutDialog(dismiss="apply"))
        cmds.button(label=u"取消", command=lambda *_: cmds.layoutDialog(dismiss="cancel"))
        cmds.formLayout(form, edit=True, attachForm=[(col, side, 8)
                        for side in ("top", "left", "bottom", "right")])
    return cmds.layoutDialog(title=u"重命名预览", ui=preview) == "apply" and not blocked
def _rename_selected_models(*_args):
    fields = RENAME_FIELDS
    use_base = bool(_rename_ctrl("base_cb", "checkBox", False))
    base_name = _rename_ctrl("base_txt", "textField", u"")
    use_prefix = bool(_rename_ctrl("prefix_cb", "checkBox", False))
    prefix = _rename_ctrl("prefix_txt", "textField", u"")
    del_first = bool(_rename_ctrl("delfirst_cb", "checkBox", False))
    n_first = int(_rename_ctrl("delfirst_int", "intField", 0) or 0)
    use_suffix = bool(_rename_ctrl("suffix_cb", "checkBox", False))
    suffix = _rename_ctrl("suffix_txt", "textField", u"")
    del_last = bool(_rename_ctrl("dellast_cb", "checkBox", False))
    n_last = int(_rename_ctrl("dellast_int", "intField", 0) or 0)
    use_num = bool(_rename_ctrl("number_cb", "checkBox", True))
    num_start = int(_rename_ctrl("numstart_int", "intField", 0) or 0)
    num_step = int(_rename_ctrl("numstep_int", "intField", 1) or 1)
    if use_base and not base_name.strip():
        _rename_result(u"请填写基础名称", "warn")
        return
    inputs = []
    if use_base and base_name.strip():
        inputs.append((u"基础名称", base_name.strip(), True))
    if use_prefix and prefix:
        inputs.append((u"前缀", prefix, True))
    if use_suffix and suffix:
        inputs.append((u"后缀", suffix, False))
    for label, value, check_first in inputs:
        err = _rename_text_error(value, check_first)
        if err:
            short, full = err
            _rename_result(u"%s无效，未执行：%s" % (label, short), "bad")
            try:
                cmds.warning(u"%s“%s”无效，本次重命名未执行。%s" % (label, value, full))
            except Exception:
                pass
            return
    try:
        sel = cmds.ls(selection=True, long=True) or []
    except Exception:
        sel = []
    targets = []
    for n in sel:
        try:
            if cmds.nodeType(n) != "transform":
                continue
            shapes = cmds.listRelatives(n, shapes=True, fullPath=True, ni=True) or []
            if any(cmds.nodeType(s) == "mesh" for s in shapes) and n not in targets:
                targets.append(n)
        except Exception:
            continue
    if not targets:
        _rename_result(u"未选中模型", "warn")
        return
    targets.sort(key=lambda p: p.count("|"), reverse=True)
    planned = []
    for idx, node in enumerate(targets):
        short = node.split("|")[-1]
        name = base_name.strip() if use_base else short
        if del_first and n_first > 0:
            name = name[n_first:]
        if del_last and n_last > 0:
            name = name[:len(name) - n_last] if n_last < len(name) else u""
        if use_prefix and prefix:
            name = prefix + name
        if use_suffix and suffix:
            name = name + suffix
        if use_num:
            name = name + u"%d" % (num_start + idx * num_step)
        if not name:
            _rename_result(u"生成的名称为空（删除位数过多），未执行", "bad")
            try:
                cmds.warning(u"由“%s”生成的名称为空，本次重命名未执行。" % short)
            except Exception:
                pass
            return
        err = _rename_text_error(name, True)
        if err:
            reason, full = err
            _rename_result(u"生成的名称“%s”无效，未执行：%s" % (name, reason), "bad")
            try:
                cmds.warning(u"由“%s”生成的名称“%s”无效，本次重命名未执行。%s"
                             % (short, name, full))
            except Exception:
                pass
            return
        planned.append((node, name))
    if not _confirm_rename(planned):
        _rename_result(u"未执行重命名", "info")
        return
    _reset_results()
    old_err = None
    old_warn = None
    try:
        old_err = bool(cmds.scriptEditorInfo(query=True, suppressErrors=True))
        old_warn = bool(cmds.scriptEditorInfo(query=True, suppressWarnings=True))
        cmds.scriptEditorInfo(edit=True, suppressErrors=True, suppressWarnings=True)
    except Exception:
        old_err = None
    try:
        cmds.undoInfo(openChunk=True, chunkName=u"重命名模型")
    except Exception:
        pass
    renamed = 0
    failed = 0
    try:
        for node, name in planned:
            try:
                cmds.rename(node, name)
                renamed += 1
            except Exception:
                failed += 1
    finally:
        try:
            cmds.undoInfo(closeChunk=True)
        except Exception:
            pass
        if old_err is not None:
            try:
                cmds.scriptEditorInfo(
                    edit=True, suppressErrors=old_err, suppressWarnings=old_warn)
            except Exception:
                pass
    if renamed:
        msg = u"已重命名 %d 个模型" % renamed
        if failed:
            msg += u"，%d 个失败（名称非法或重名）" % failed
        _rename_result(msg, "ok" if not failed else "warn")
    else:
        _rename_result(u"%d 个模型重命名失败（名称非法或重名）" % failed, "bad")
def _io_default_dir():
    try:
        d = cmds.workspace(q=True, rootDirectory=True)
        if d and os.path.isdir(d):
            return d
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), "Documents", "maya")
def _io_choose_dir(*_args):
    try:
        cur = _io_ctrl("dir_txt", "textField", u"") or _io_default_dir()
        folders = cmds.fileDialog2(fileMode=3, dialogStyle=2,
                                   startingDirectory=cur, caption=u"选择 FBX 导出目录")
        if folders and folders[0]:
            w = IO_FIELDS.get("dir_txt")
            if w and cmds.textField(w, exists=True):
                cmds.textField(w, edit=True, text=folders[0])
            _io_result(u"导出目录：" + folders[0], "info")
    except Exception:
        return
def _io_models(scope):
    try:
        if scope == "selected":
            raw = cmds.ls(selection=True, long=True) or []
        else:
            raw = cmds.ls(type="transform", long=True) or []
    except Exception:
        return []
    cand = []
    for n in raw:
        try:
            if cmds.nodeType(n) != "transform":
                continue
            shapes = cmds.listRelatives(n, shapes=True, fullPath=True, ni=True) or []
            if not any(cmds.nodeType(s) == "mesh" and not cmds.getAttr(s + ".intermediateObject")
                       for s in shapes):
                continue
            cand.append(n)
        except Exception:
            continue
    cand_set = set(cand)
    out = []
    for n in cand:
        parts = n.split("|")
        covered = False
        for i in range(1, len(parts)):
            if "|".join(parts[:i]) in cand_set:
                covered = True
                break
        if not covered:
            out.append(n)
    return out
def _io_ensure_fbx_plugin():
    try:
        if not cmds.pluginInfo("fbxmaya", q=True, loaded=True):
            cmds.loadPlugin("fbxmaya", quiet=True)
        return bool(cmds.pluginInfo("fbxmaya", q=True, loaded=True))
    except Exception:
        return False
def _io_safe_filename(name):
    stem = u"".join(ch if ch.isalnum() or ch in u"_-" else u"_"
                    for ch in _to_unicode(name)) or u"model"
    if stem.upper() in (["CON", "PRN", "AUX", "NUL"] +
                        [prefix + str(i) for prefix in ("COM", "LPT") for i in range(1, 10)]):
        stem = u"_" + stem
    return stem
def _io_destination(folder, stem, used, policy):
    idx = 0
    while True:
        filename = (stem if not idx else u"%s_%d" % (stem, idx)) + u".fbx"
        idx += 1
        key = filename.lower()
        if key in used:
            continue
        path = os.path.join(folder, filename)
        exists = os.path.lexists(path)
        if exists and policy not in (2, 3):
            continue
        used.add(key)
        if exists:
            if policy != 3 or os.path.islink(path) or not os.path.isfile(path):
                return None, False
            answer = cmds.confirmDialog(title=u"确认替换 FBX", message=path,
                        button=[u"覆盖", u"跳过"], defaultButton=u"跳过",
                        cancelButton=u"跳过", dismissString=u"跳过")
            if answer != u"覆盖":
                return None, False
        return path, exists
def _export_fbx(nodes, path, replace):
    import tempfile
    folder = tempfile.mkdtemp(prefix=u".beginner_", dir=os.path.dirname(path))
    temp = os.path.join(folder, os.path.basename(path))
    try:
        cmds.select(nodes, replace=True)
        cmds.file(temp, force=True, options="v=0;", type="FBX export",
                  exportSelected=True, preserveReferences=True)
        if not os.path.getsize(temp):
            raise IOError(u"FBX 内容为空")
        if replace:
            if hasattr(os, "replace"):
                os.replace(temp, path)
            elif os.name == "nt":
                import ctypes
                if not ctypes.windll.kernel32.MoveFileExW(_to_unicode(temp), _to_unicode(path), 1):
                    raise ctypes.WinError()
            else:
                os.rename(temp, path)
        elif os.name == "nt":
            os.rename(temp, path)
        else:
            os.link(temp, path)
    finally:
        if os.path.isfile(temp):
            os.remove(temp)
        try:
            os.rmdir(folder)
        except OSError:
            cmds.warning(u"导出器生成了附加文件，请检查 " + _to_unicode(folder))
def _io_batch_export(*_args):
    scope = u"selected" if _io_ctrl("scope_sel", "radioButton", True) else u"all"
    per_model = bool(_io_ctrl("mode_each", "radioButton", True))
    custom = _io_ctrl("name_txt", "textField", u"") or u"batch_export"
    out_dir = _io_ctrl("dir_txt", "textField", u"") or _io_default_dir()
    targets = _io_models(scope)
    if not targets:
        _io_result(u"未找到可导出的模型", "warn")
        return
    policy = _io_ctrl("conflict", "optionMenu", 1)
    if _io_ctrl("preflight", "checkBox", False):
        selection = list(targets)
        for node in targets:
            selection.extend(cmds.listRelatives(node, allDescendents=True,
                                               type="transform", fullPath=True) or [])
        def finish():
            issues = [r["label"] for r in _RESULTS.values() if r["level"] in ("bad", "warn")]
            msg = u"异常或失败 %d 项  %s" % (len(issues), u"、".join(issues))
            if _RESULTS.get("uv_gap", {}).get("level") == "info":
                msg += u"\nUV 间距  " + _RESULTS["uv_gap"]["text"]
            if cmds.confirmDialog(title=u"导出前检查", message=msg + u"\n是否导出 %d 个目标？" % len(targets),
                                  button=[u"导出", u"查看报告"], defaultButton=u"查看报告",
                                  cancelButton=u"查看报告", dismissString=u"查看报告") == u"导出":
                _export_targets(targets, per_model, custom, out_dir, policy)
            else:
                _report()
        _reset_results()
        _start([e[0] for e in ITEMS if e[0] not in ("empty_obj", "unused_shader",
               "axis_rotate", "mat_type", "uv_fill", "unity_verts", "uv3_density", "normal_locked")],
               selection, finish)
        return
    _export_targets(targets, per_model, custom, out_dir, policy)
def _export_targets(targets, per_model, custom, out_dir, policy):
    if not _io_ensure_fbx_plugin():
        _io_result(u"FBX 插件加载失败", "bad")
        return
    try:
        if not os.path.isdir(out_dir):
            os.makedirs(out_dir)
    except Exception:
        _io_result(u"导出目录无效", "bad")
        return
    try:
        orig_sel = cmds.ls(selection=True, long=True) or []
    except Exception:
        orig_sel = []
    jobs = [([n], n.split("|")[-1]) for n in targets] if per_model else [(targets, custom)]
    done = skipped = failed = 0
    used = set()
    try:
        for nodes, name in jobs:
            path = None
            try:
                path, replace = _io_destination(out_dir, _io_safe_filename(name), used, policy)
                if not path:
                    skipped += 1
                    continue
                _export_fbx(nodes, path, replace)
                done += 1
            except Exception as exc:
                failed += 1
                cmds.warning(u"FBX 导出失败 %s → %s  %s" % (
                    u", ".join(_to_unicode(n) for n in nodes), path or out_dir, _safe_text(exc)))
    finally:
        if orig_sel:
            cmds.select(orig_sel, replace=True)
        else:
            cmds.select(clear=True)
    _io_result(u"导出 %d，跳过 %d，失败 %d" % (done, skipped, failed),
               "bad" if failed and not done else ("warn" if failed or skipped else "ok"))
def _virus_app_dir():
    try:
        app = cmds.internalVar(userAppDir=True)
        if app and os.path.isdir(app):
            return app
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), "Documents", "maya")
def _virus_paths():
    app = _virus_app_dir()
    scripts = os.path.join(app, "scripts")
    return (app, scripts,
            os.path.join(scripts, "MayaVirusGuard.py"),
            os.path.join(scripts, "userSetup.py"),
            os.path.join(scripts, "maya_virus_signatures.txt"),
            os.path.join(scripts, "MayaVirusGuard.log"),
            os.path.join(scripts, "MayaVirusGuard.py.disabled"))
def _virus_src_version(text):
    if not isinstance(text, type(u"")):
        text = _to_unicode(text)
        if not text:
            return None
    for line in text.split("\n"):
        s = line.strip()
        if not s.startswith("VERSION"):
            continue
        if "=" not in s:
            continue
        try:
            return s.split("=", 1)[1].strip().strip("'\"")
        except Exception:
            return None
    return None
def _virus_ver_tuple(v):
    try:
        return tuple([int(x) for x in str(v).split(".")]) or (0,)
    except Exception:
        return (0,)
def _virus_file_version(path):
    try:
        f = open(path, "rb")
        try:
            raw = f.read()
        finally:
            f.close()
        return _virus_src_version(raw)
    except Exception:
        return None
def _virus_purge_pyc(guard):
    d = os.path.dirname(guard)
    cands = [guard + "c"]
    if guard.endswith(".py"):
        cands.append(guard[:-3] + ".pyc")
    pc_dir = os.path.join(d, "__pycache__")
    try:
        if os.path.isdir(pc_dir):
            for fn in os.listdir(pc_dir):
                if fn.startswith("MayaVirusGuard.") and fn.endswith(".pyc"):
                    cands.append(os.path.join(pc_dir, fn))
    except Exception:
        pass
    n = 0
    for p in cands:
        if p == guard:
            continue
        try:
            if os.path.isfile(p):
                os.remove(p)
                n += 1
        except Exception:
            pass
    return n
def _virus_embedded_src():
    return zlib.decompress(base64.b64decode(VIRUS_GUARD_B64))
def _virus_write_guard(guard):
    data = _virus_embedded_src()
    new_ver = _virus_src_version(data) or u""
    old_ver = _virus_file_version(guard) if os.path.isfile(guard) else None
    if old_ver and new_ver and _virus_ver_tuple(old_ver) > _virus_ver_tuple(new_ver):
        return 0, "newer", old_ver, new_ver
    f = open(guard, "wb")
    try:
        f.write(data)
    finally:
        f.close()
    _virus_purge_pyc(guard)
    return len(data), "written", old_ver, new_ver
def _virus_write_sig(sig):
    if os.path.isfile(sig):
        return "exists"
    try:
        f = open(sig, "wb")
        try:
            f.write(VIRUS_SIG_TEMPLATE.encode("utf-8"))
        finally:
            f.close()
        return "created"
    except Exception:
        return "fail"
def _virus_bootstrap_text():
    lines = [
        "# -*- coding: utf-8 -*-",
        "# MayaVirusGuard bootstrap - do not delete",
        "try:",
        "    import MayaVirusGuard",
        "    MayaVirusGuard.install()",
        "except Exception as _e:",
        "    print('[VirusGuard] bootstrap failed: %s' % _e)",
        "",
    ]
    return u"\n".join(lines)
def _virus_boot_ok(raw):
    if not raw:
        return False
    text = _to_unicode(raw)
    if not text:
        return False
    for line in text.split("\n"):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if "import mayavirusguard" in s.lower():
            return True
    return False
def _virus_strip_bootstrap(raw):
    boot = _virus_bootstrap_text().encode("utf-8")
    if not raw:
        return raw
    if boot in raw:
        return raw.replace(boot, b"")
    lines = raw.split(b"\n")
    keep = []
    i = 0
    while i < len(lines):
        low = lines[i].lower()
        if b"mayavirusguard" in low:
            if b"try:" in low or (i + 1 < len(lines) and b"mayavirusguard" in lines[i + 1].lower()):
                j = i
                while j < len(lines) and j < i + 8:
                    l = lines[j].lower()
                    if (j > i and b"mayavirusguard" not in l and b"try:" not in l
                            and b"except" not in l and b"print(" not in l
                            and lines[j].strip() and not lines[j].startswith(b"    ")):
                        break
                    j += 1
                i = j
                continue
            i += 1
            continue
        keep.append(lines[i])
        i += 1
    return b"\n".join(keep)
def _virus_prepend_boot(boot, raw):
    if not boot.endswith(b"\n"):
        boot = boot + b"\n"
    if not raw:
        return boot
    lines = raw.split(b"\n")
    if lines and lines[0].strip().startswith(b"# -*- coding"):
        return lines[0] + b"\n" + boot + b"\n".join(lines[1:])
    return boot + raw
def _virus_boot_is_first(raw):
    marker = b"# mayavirusguard bootstrap - do not delete"
    idx = raw.lower().find(marker)
    if idx < 0:
        return False
    for line in raw[:idx].split(b"\n"):
        v = line.strip()
        if not v or v.startswith(b"#"):
            continue
        return False
    return True
def _virus_backup_user_setup(user_setup):
    if not os.path.isfile(user_setup):
        return None
    bak = user_setup + ".bak"
    try:
        f = open(user_setup, "rb")
        try:
            raw = f.read()
        finally:
            f.close()
        f = open(bak, "wb")
        try:
            f.write(raw)
        finally:
            f.close()
        return bak
    except Exception:
        return None
def _virus_ensure_bootstrap(user_setup):
    boot = _virus_bootstrap_text().encode("utf-8")
    if not os.path.isfile(user_setup):
        d = os.path.dirname(user_setup)
        if d and not os.path.isdir(d):
            os.makedirs(d)
        f = open(user_setup, "wb")
        try:
            f.write(boot)
        finally:
            f.close()
        return "created"
    try:
        f = open(user_setup, "rb")
        try:
            old = f.read()
        finally:
            f.close()
    except Exception:
        old = b""
    if _virus_boot_ok(old):
        if _virus_boot_is_first(old):
            return "exists"
        new = _virus_prepend_boot(boot, _virus_strip_bootstrap(old))
        mode = "moved"
    else:
        new = _virus_prepend_boot(boot, old)
        mode = "added"
    _virus_backup_user_setup(user_setup)
    f = open(user_setup, "wb")
    try:
        f.write(new)
    finally:
        f.close()
    return mode
def _virus_remove_bootstrap(user_setup):
    if not os.path.isfile(user_setup):
        return False
    try:
        f = open(user_setup, "rb")
        try:
            raw = f.read()
        finally:
            f.close()
    except Exception:
        return False
    new = _virus_strip_bootstrap(raw)
    if new == raw:
        return False
    _virus_backup_user_setup(user_setup)
    f = open(user_setup, "wb")
    try:
        f.write(new)
    finally:
        f.close()
    return True
def _virus_set_result(text, color="info"):
    fld = VIRUS_FIELDS.get("result")
    if not fld:
        return
    try:
        cmds.scrollField(fld, edit=True, text=text,
                         backgroundColor=COLORS.get(color, COLORS["info"]))
        return
    except Exception:
        pass
    try:
        cmds.scrollField(fld, edit=True, text=text)
    except Exception:
        pass
def _virus_active():
    g = sys.modules.get("MayaVirusGuard")
    return bool(g and getattr(g, "_installed", False))
def _virus_status():
    try:
        app, scripts, guard, user_setup, sig, log, disabled = _virus_paths()
    except Exception:
        return False, u"状态读取失败", "warn", "none"
    src = False
    try:
        src = bool(os.path.isfile(guard) and os.path.getsize(guard) > 0)
    except Exception:
        pass
    boot = False
    try:
        if os.path.isfile(user_setup):
            f = open(user_setup, "rb")
            try:
                boot = _virus_boot_ok(f.read())
            finally:
                f.close()
    except Exception:
        pass
    try:
        quarantined = os.path.isfile(disabled)
    except Exception:
        quarantined = False
    active = _virus_active()
    ver = _virus_file_version(guard) if src else None
    vs = (u" v" + _safe_text(ver)) if ver else u""
    if src and boot:
        if active:
            return True, u"已接种%s · 本会话免疫中" % vs, "ok", "active"
        return True, u"已接种%s · 重启Maya后生效" % vs, "ok", "ready"
    if quarantined and not src:
        return False, u"已隔离 · 点注射疫苗可恢复", "warn", "disabled"
    if src or boot:
        return False, u"接种不完整(源码%s/引导%s)" % (
            u"在" if src else u"缺", u"在" if boot else u"缺"), "warn", "partial"
    return False, u"未接种 · 无防护", "info", "none"
def _virus_refresh(keep_text=False):
    installed, status, color, state = _virus_status()
    btn = VIRUS_FIELDS.get("install_btn")
    if btn:
        try:
            cmds.button(btn, edit=True,
                        label=u"注射疫苗",
                        backgroundColor=COLORS.get(color, COLORS["info"]))
        except Exception:
            pass
    if not keep_text:
        fld = VIRUS_FIELDS.get("result")
        if fld:
            try:
                cmds.scrollField(fld, edit=True, text=status,
                                 backgroundColor=COLORS.get(color, COLORS["info"]))
            except Exception:
                pass
    return installed
def _virus_sig_sets():
    g = sys.modules.get("MayaVirusGuard")
    if g is not None:
        try:
            g.load_signatures()
        except Exception:
            pass
        return (tuple(getattr(g, "BAD_NODES", VIRUS_SCAN_NODES)),
                tuple(getattr(g, "BAD_MARKS", VIRUS_SCAN_MARKS)),
                tuple(getattr(g, "BAD_FILES", VIRUS_SCAN_FILES)),
                tuple(getattr(g, "BAD_PATTERNS", VIRUS_SCAN_PATTERNS)),
                tuple(getattr(g, "BAD_STRONG_MARKS", VIRUS_SCAN_STRONG)),
                tuple(getattr(g, "BAD_REGEX", VIRUS_SCAN_REGEX)),
                tuple(getattr(g, "BAD_NODE_PREFIXES", VIRUS_SCAN_NODE_PREFIXES)))
    return (VIRUS_SCAN_NODES, VIRUS_SCAN_MARKS, VIRUS_SCAN_FILES,
            VIRUS_SCAN_PATTERNS, VIRUS_SCAN_STRONG,
            VIRUS_SCAN_REGEX, VIRUS_SCAN_NODE_PREFIXES)
def _virus_scene_suspects(node_set, mark_set, pattern_set=None,
                          regex_set=None, prefix_set=None):
    out = []
    suspect = []
    seen = set()
    try:
        candidates = cmds.ls(type="script") or []
    except Exception:
        candidates = []
    for n in candidates:
        if n in seen:
            continue
        seen.add(n)
        hit = False
        low = n.lower()
        for b in node_set:
            if _safe_text(b).lower() == low:
                hit = True
                break
        if not hit and prefix_set:
            for pref in prefix_set:
                if low.startswith(_safe_text(pref).lower()):
                    hit = True
                    break
        if not hit:
            txt = u""
            for attr in ("before", "after", "notes"):
                try:
                    v = cmds.getAttr(n + "." + attr)
                except Exception:
                    continue
                if v:
                    txt += _safe_text(v)
            lowt = txt.lower()
            for m in mark_set:
                if _safe_text(m).lower() in lowt:
                    hit = True
                    break
            if not hit and regex_set:
                import re as _re
                for pat in regex_set:
                    try:
                        if _re.search(_safe_text(pat), txt, _re.IGNORECASE | _re.DOTALL):
                            hit = True
                            break
                    except Exception:
                        continue
        if hit:
            out.append(n)
            continue
        for p in (pattern_set or ()):
            if _safe_text(p).lower() in low:
                suspect.append(n)
                break
    return out, suspect
def _virus_install(*_args):
    try:
        app, scripts, guard, user_setup, sig, log, disabled = _virus_paths()
        try:
            cur = _virus_file_version(guard)
            emb = _virus_src_version(_virus_embedded_src())
            g0 = sys.modules.get("MayaVirusGuard")
            mod_ver = getattr(g0, "VERSION", None) if g0 is not None else None
            boot_ready = False
            if os.path.isfile(user_setup):
                f = open(user_setup, "rb")
                try:
                    raw = f.read()
                finally:
                    f.close()
                boot_ready = _virus_boot_ok(raw) and _virus_boot_is_first(raw)
            if (cur and emb and mod_ver
                    and _virus_ver_tuple(cur) == _virus_ver_tuple(emb)
                    and _virus_ver_tuple(mod_ver) == _virus_ver_tuple(emb)
                    and _virus_active() and boot_ready):
                _virus_set_result(
                    u"已接种 v%s · 本会话免疫中，无需重复注射" % _safe_text(cur), "ok")
                _virus_refresh(keep_text=True)
                return
        except Exception:
            pass
        if not os.path.isdir(scripts):
            os.makedirs(scripts)
        n, action, old_ver, new_ver = _virus_write_guard(guard)
        if action == "newer":
            _virus_set_result(
                u"本机已有更新版 v%s，本次未覆盖\n如需强制改为 v%s 请先卸载再注射" % (
                    _safe_text(old_ver), _safe_text(new_ver)), "warn")
            _virus_refresh(keep_text=True)
            return
        sig_state = _virus_write_sig(sig)
        boot_state = _virus_ensure_bootstrap(user_setup)
        try:
            if os.path.isfile(disabled):
                os.remove(disabled)
        except Exception:
            pass
        cbs, suspects, purged, note = 0, 0, 0, u"本次会话免疫中"
        try:
            if scripts not in sys.path:
                sys.path.insert(0, scripts)
            old = sys.modules.pop("MayaVirusGuard", None)
            if old is not None and getattr(old, "_installed", False):
                try:
                    old.uninstall()
                except Exception:
                    pass
            import MayaVirusGuard as g
            if g.install():
                inf = g.info()
                cbs = inf.get("callbacks", 0)
                purged = inf.get("purged", 0)
                suspects = len(g.scan_scene())
            else:
                note = u"本会话加载失败(重启后生效)"
        except Exception as e:
            note = u"本会话加载失败(重启后生效: %s)" % _safe_text(e)[:32]
        msg = u"已接种 v%s (%d字节 · 清单%s)\n回调 %d/3 · 场景可疑 %d · %s" % (
            _safe_text(new_ver) or u"?", n, sig_state, cbs, suspects, note)
        msg += u"\n源码已明文写出: %s" % guard
        if os.path.isfile(user_setup + ".bak"):
            msg += u"\n原 userSetup.py 已备份: %s.bak" % user_setup
        if purged:
            msg += u"\n已清 %d 个恶意节点，建议重启Maya重开文件" % purged
        _virus_set_result(msg, "ok")
        _virus_refresh(keep_text=True)
    except Exception as e:
        _virus_set_result(u"注射失败: %s" % _safe_text(e)[:60], "bad")
        _virus_refresh(keep_text=True)
def _virus_uninstall(*_args):
    try:
        try:
            g = sys.modules.get("MayaVirusGuard")
            if g:
                g.uninstall()
        except Exception:
            pass
        app, scripts, guard, user_setup, sig, log, disabled = _virus_paths()
        changed = _virus_remove_bootstrap(user_setup)
        renamed = False
        if os.path.isfile(guard):
            try:
                if os.path.exists(disabled):
                    os.remove(disabled)
                os.rename(guard, disabled)
                renamed = True
            except Exception:
                pass
        n_pyc = _virus_purge_pyc(guard)
        _virus_set_result(
            u"已卸载(引导%s · 源码%s · 清缓存%d)\n已隔离，随时可再注射恢复" % (
                u"移除" if changed else u"本无",
                u"隔离" if renamed else u"本无", n_pyc), "warn")
        _virus_refresh(keep_text=True)
    except Exception as e:
        _virus_set_result(u"卸载失败: %s" % _safe_text(e)[:60], "bad")
        _virus_refresh(keep_text=True)
def _virus_scan(*_args):
    try:
        app, scripts, guard, user_setup, sig, log, disabled = _virus_paths()
        (node_set, mark_set, file_set, pattern_set, strong_set,
         regex_set, prefix_set) = _virus_sig_sets()
        bad_nodes, suspect_nodes = _virus_scene_suspects(
            node_set, mark_set, pattern_set, regex_set, prefix_set)
        setup_bad = []
        cands = [user_setup]
        try:
            ver = _safe_text(cmds.about(version=True))
            cands.append(os.path.join(app, ver, "scripts", "userSetup.py"))
        except Exception:
            pass
        for p in cands:
            if not os.path.isfile(p):
                continue
            try:
                f = open(p, "rb")
                try:
                    raw = f.read().lower()
                finally:
                    f.close()
            except Exception:
                continue
            for m in strong_set:
                try:
                    mb = _safe_text(m).encode("utf-8").lower()
                except Exception:
                    continue
                if mb in raw:
                    tag = os.path.basename(os.path.dirname(p)) or u"Maya"
                    if tag not in setup_bad:
                        setup_bad.append(tag)
                    break
        leftovers = []
        low_files = [_safe_text(x).lower() for x in file_set]
        try:
            for fn in os.listdir(scripts):
                if fn.lower() in low_files:
                    leftovers.append(fn)
        except Exception:
            pass
        installed, status, color, state = _virus_status()
        score = len(bad_nodes) + len(setup_bad) + len(leftovers)
        if bad_nodes:
            scene_txt = u"%d个恶意 %s" % (
                len(bad_nodes), u", ".join([_safe_text(x) for x in bad_nodes[:3]]))
        elif suspect_nodes:
            scene_txt = u"无恶意节点"
        else:
            scene_txt = u"无恶意节点"
        lines = [
            u"体检: %s" % (u"干净" if score == 0 else u"发现 %d 项风险" % score),
            u"防护: %s" % status,
            u"场景: %s" % scene_txt,
            u"userSetup: %s" % (u"干净" if not setup_bad else u"被感染(%s)" % u",".join(setup_bad[:2])),
            u"scripts残留: %s" % (u"无" if not leftovers else u", ".join(leftovers[:3])),
        ]
        if suspect_nodes:
            lines.append(u"可疑节点(只提示不删除): %d个 %s" % (
                len(suspect_nodes),
                u", ".join([_safe_text(x) for x in suspect_nodes[:3]])))
        if bad_nodes:
            lines.append(u"提示: 先点注射疫苗清场，再重启Maya重开文件")
        _virus_set_result(u"\n".join(lines), "bad" if score else "ok")
    except Exception as e:
        _virus_set_result(u"体检失败: %s" % _safe_text(e)[:60], "bad")
def _virus_emergency():
    mark_set = VIRUS_SCAN_MARKS
    try:
        (node_set, mark_set, file_set, pattern_set, strong_set,
         regex_set, prefix_set) = _virus_sig_sets()
        suspects, suspect_nodes = _virus_scene_suspects(
            node_set, mark_set, pattern_set, regex_set, prefix_set)
    except Exception:
        suspects = []
        suspect_nodes = []
    setup_bad = False
    try:
        app, scripts, guard, user_setup, sig, log, disabled = _virus_paths()
        if os.path.isfile(user_setup):
            f = open(user_setup, "rb")
            try:
                raw = f.read().lower()
            finally:
                f.close()
            for m in strong_set:
                mb = _safe_text(m).encode("utf-8").lower()
                if mb and mb in raw:
                    setup_bad = True
                    break
    except Exception:
        pass
    if not suspects and not suspect_nodes and not setup_bad:
        return
    lines = []
    if suspects:
        lines.append(u"注意: 场景中发现 %d 个恶意节点（本次未删除）" % len(suspects))
        lines.append(u"节点: %s" % u", ".join([_safe_text(x) for x in suspects[:3]]))
    if suspect_nodes:
        lines.append(u"可疑节点 %d 个（只提示不删除）: %s" % (
            len(suspect_nodes),
            u", ".join([_safe_text(x) for x in suspect_nodes[:3]])))
    if setup_bad:
        lines.append(u"注意: userSetup.py 含病毒特征（本次未修改）")
    lines.append(u"请展开右侧「病毒防护」点「注射疫苗」清理，"
                 u"并重启 Maya 后重开文件")
    msg = u"\n".join(lines)
    _virus_set_result(msg, "bad")
    try:
        cmds.warning(msg)
    except Exception:
        pass
def _ui_btn_row(pairs, heights=26):
    if not pairs:
        return []
    form = cmds.formLayout()
    btns = [cmds.button(label=lbl, command=cmd, height=heights, width=1)
            for lbl, cmd in pairs]
    n = len(btns)
    af = []
    ap = []
    for i, b in enumerate(btns):
        af.append((b, "top", 0))
        af.append((b, "bottom", 0))
        if i == 0:
            af.append((b, "left", 0))
        else:
            ap.append((b, "left", 2, i * 100 // n))
        if i == n - 1:
            af.append((b, "right", 0))
        else:
            ap.append((b, "right", 2, (i + 1) * 100 // n))
    cmds.formLayout(form, edit=True, attachForm=af, attachPosition=ap)
    cmds.setParent("..")
    return btns
def _virus_section(title):
    VIRUS_FIELDS.clear()
    cmds.frameLayout(label=title, collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4,
                     collapseCommand=lambda *_: _virus_refresh())
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    installed0, status0, color0, state0 = _virus_status()
    btns = _ui_btn_row([
        (u"注射疫苗", _virus_install),
        (u"仅体检", _virus_scan),
        (u"卸载", _virus_uninstall)])
    VIRUS_FIELDS["install_btn"] = btns[0]
    try:
        VIRUS_FIELDS["result"] = cmds.scrollField(
            editable=False, wordWrap=True, text=status0, height=36, width=1,
            backgroundColor=COLORS.get(color0, COLORS["info"]))
    except Exception:
        VIRUS_FIELDS["result"] = cmds.scrollField(
            editable=False, wordWrap=True, text=status0, height=36, width=1)
    cmds.text(label=u"注射后本插件可删除", align="left", width=1,
              font="smallPlainLabelFont")
    cmds.text(label=u"2018~2027 全版本生效", align="left", width=1,
              font="smallPlainLabelFont")
    cmds.setParent("..")
    cmds.setParent("..")
def _sys_reset_camera(*_args):
    try:
        msg = tool_reset_camera()
        _system_result(msg, "ok" if u"已重置" in msg else "warn")
    except Exception as exc:
        _system_result(u"重置摄像机失败:%s" % _safe_text(exc)[:24], "bad")
def _sys_delete_unused_shaders(*_args):
    try:
        msg = tool_delete_unused_nodes()
        ok = (u"已删除" in msg) or (u"没有需要删除" in msg)
        _system_result(msg, "ok" if ok else "warn")
    except Exception as exc:
        _system_result(u"删除未使用材质球失败:%s" % _safe_text(exc)[:24], "bad")
def _system_section(title):
    global _UNITS_RESET_ARMED
    _UNITS_RESET_ARMED = False
    SYSTEM_FIELDS.clear()
    cmds.frameLayout(label=title, collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    SYSTEM_FIELDS["units_btn"] = _ui_btn_row(
        [(_units_button_label(), _check_units), (u"清理输出节点", _delete_selected_output_nodes)])[0]
    _ui_btn_row([(u"存储路径", _open_autosave_folder),
                 (u"一键删除属性", _clear_selected_attrs)])
    _ui_btn_row([(u"自动保存", _autosave),
                 (u"一键删除顶点颜色", _clear_vertex_colors)])
    _ui_btn_row([(u"重置摄像机", _sys_reset_camera),
                 (u"删除未使用材质球", _sys_delete_unused_shaders)])
    SYSTEM_FIELDS["result"] = cmds.textField(
        text=u"—", editable=False, width=188, backgroundColor=COLORS["info"])
    cmds.setParent("..")
    cmds.setParent("..")
def _rename_fields():
    RENAME_FIELDS.clear()
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    def _cb_row(label, cb_key, txt_key, default_on, note):
        cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(74, 112),
                       columnAttach=[(1, "left", 0), (2, "left", 2)])
        RENAME_FIELDS[cb_key] = cmds.checkBox(
            label=label, value=default_on, annotation=note)
        RENAME_FIELDS[txt_key] = cmds.textField(
            text=u"", width=112, annotation=note)
        cmds.setParent("..")
    def _int_cb_row(label, cb_key, int_key, default_val, note):
        cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(74, 112),
                       columnAttach=[(1, "left", 0), (2, "left", 2)])
        RENAME_FIELDS[cb_key] = cmds.checkBox(
            label=label, value=False, annotation=note)
        RENAME_FIELDS[int_key] = cmds.intField(
            value=default_val, minValue=0, maxValue=9999, width=112, annotation=note)
        cmds.setParent("..")
    def _int_row(label, int_key, default_val, note):
        cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(74, 112),
                       columnAttach=[(1, "left", 0), (2, "left", 2)])
        cmds.text(label=u"  " + label, align="left", width=74, annotation=note)
        RENAME_FIELDS[int_key] = cmds.intField(
            value=default_val, minValue=0, maxValue=99999, width=112, annotation=note)
        cmds.setParent("..")
    _cb_row(u"基础名称", "base_cb", "base_txt", True,
            u"勾选后以此名称替换每个选中模型的原名")
    _cb_row(u"前缀", "prefix_cb", "prefix_txt", False,
            u"勾选后在名称前面添加的字符")
    _int_cb_row(u"删除前", "delfirst_cb", "delfirst_int", 0,
                u"勾选后从名称开头删除指定字符数")
    _cb_row(u"后缀", "suffix_cb", "suffix_txt", False,
            u"勾选后在名称后面添加的字符")
    _int_cb_row(u"删除后", "dellast_cb", "dellast_int", 0,
                u"勾选后从名称结尾删除指定字符数")
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(74, 112),
                   columnAttach=[(1, "left", 0), (2, "left", 2)])
    RENAME_FIELDS["number_cb"] = cmds.checkBox(
        label=u"编号", value=True,
        annotation=u"勾选后按基础编号与步长依次为选中模型追加编号")
    cmds.text(label=u"依次追加编号", align="left",
              annotation=u"勾选后按基础编号与步长依次为选中模型追加编号")
    cmds.setParent("..")
    _int_row(u"基础编号", "numstart_int", 0, u"第一个模型追加的编号")
    _int_row(u"步长", "numstep_int", 1, u"相邻模型编号的增量")
    _ui_btn_row([(u"重命名", _rename_selected_models)])
    RENAME_FIELDS["result"] = cmds.textField(
        text=u"—", editable=False, width=188, backgroundColor=COLORS["info"])
    cmds.setParent("..")
def _io_section():
    IO_FIELDS.clear()
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    cmds.text(label=u"导出设置（使用默认 FBX 设置）", align="left",
              annotation=u"导出沿用 Maya 当前默认 FBX 导出设置，不改动导出器参数")
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(94, 94),
                   columnAttach=[(1, "left", 0), (2, "left", 0)])
    IO_FIELDS["scope_col"] = cmds.radioCollection()
    IO_FIELDS["scope_sel"] = cmds.radioButton(
        label=u"导出选中", select=True, annotation=u"仅导出当前选中的模型（默认）")
    IO_FIELDS["scope_all"] = cmds.radioButton(
        label=u"导出全部", annotation=u"导出场景中全部模型")
    cmds.setParent("..")
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(94, 94),
                   columnAttach=[(1, "left", 0), (2, "left", 0)])
    IO_FIELDS["mode_col"] = cmds.radioCollection()
    IO_FIELDS["mode_each"] = cmds.radioButton(
        label=u"逐个模型", select=True, changeCommand=_io_sync_name_editable,
        annotation=u"每个模型单独导出一个 FBX，文件名跟随模型名")
    IO_FIELDS["mode_one"] = cmds.radioButton(
        label=u"一并导出", changeCommand=_io_sync_name_editable,
        annotation=u"所选模型合并导出为一个 FBX，文件名可自定义")
    cmds.setParent("..")
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(66, 122),
                   columnAttach=[(1, "left", 0), (2, "left", 2)])
    cmds.text(label=u"合并名称", align="left", width=66,
              annotation=u"仅在「一并导出」时生效")
    IO_FIELDS["name_txt"] = cmds.textField(
        text=u"batch_export", width=122, editable=False,
        annotation=u"仅在「一并导出」时生效")
    cmds.setParent("..")
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(66, 122),
                   columnAttach=[(1, "left", 0), (2, "left", 2)])
    cmds.text(label=u"导出目录", align="left", width=66)
    IO_FIELDS["dir_txt"] = cmds.textField(
        text=_io_default_dir(), width=122, editable=False)
    cmds.setParent("..")
    IO_FIELDS["conflict"] = cmds.optionMenu(label=u"重名时")
    for label in (u"自动编号", u"跳过已有文件", u"逐个确认覆盖"):
        cmds.menuItem(label=label)
    IO_FIELDS["preflight"] = cmds.checkBox(label=u"导出前检查模型和 UV", value=False,
            annotation=u"按导出目标和子级检查。多网格跳过 UV 间距，检查结束后确认导出。")
    _ui_btn_row([(u"选择目录", _io_choose_dir)])
    _ui_btn_row([(u"批量导出 FBX", _io_batch_export)])
    IO_FIELDS["result"] = cmds.textField(
        text=u"—", editable=False, width=188, backgroundColor=COLORS["info"])
    cmds.setParent("..")
def _batch_section(title):
    cmds.frameLayout(label=title, collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=2)
    cmds.frameLayout(label=u"重命名", collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4)
    _rename_fields()
    cmds.setParent("..")
    cmds.frameLayout(label=u"快速导出", collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4)
    _io_section()
    cmds.setParent("..")
    cmds.setParent("..")
    cmds.setParent("..")
def _section(title, items, extra_button=None, gap_control=False):
    cmds.frameLayout(label=title, collapsable=True, collapse=False, marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=2)
    for key, label, kind, func, _grp in items:
        if kind == "axis":
            cmds.button(label=label, width=64, align="left",
                        command=lambda x: _run_item("axis_rotate"))
            axis_form = cmds.formLayout()
            axis_cells = []
            for axis in ("x", "y", "z"):
                cell = cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                                      columnWidth2=(20, 42),
                                      columnAttach=[(1, "left", 0), (2, "left", 2)])
                cmds.text(label=axis.upper(), backgroundColor=AXIS_COLORS[axis],
                          width=20, align="center")
                AXIS_FIELDS[axis] = cmds.textField(
                    text=u"—", editable=False, width=42,
                    backgroundColor=COLORS["info"])
                cmds.setParent("..")
                axis_cells.append(cell)
            af = []
            ap = []
            for i, cell in enumerate(axis_cells):
                af.append((cell, "top", 0))
                af.append((cell, "bottom", 0))
                if i == 0:
                    af.append((cell, "left", 0))
                else:
                    ap.append((cell, "left", 2, i * 100 // 3))
                if i == 2:
                    af.append((cell, "right", 0))
                else:
                    ap.append((cell, "right", 2, (i + 1) * 100 // 3))
            cmds.formLayout(axis_form, edit=True, attachForm=af, attachPosition=ap)
            cmds.setParent("..")
            continue
        cmds.rowLayout(numberOfColumns=3, adjustableColumn=2, columnWidth3=(64, 122, 36))
        cmds.button(label=label, width=64, align="left",
                    command=lambda x, k=key: _run_item(k))
        RESULT_FIELDS[key] = cmds.textField(text=u"—", editable=False, width=122,
                                           backgroundColor=COLORS["info"])
        cmds.button(label=u"定位", width=36, command=lambda x, k=key: _locate([k]),
                    enable=key not in ("uv_fill", "uv3_density", "unity_verts", "normal_locked", "mat_type"))
        cmds.setParent("..")
    if gap_control:
        default_idx = UV_GAP_TEX_OPTIONS.index(int(UV_GAP_TEX_PX))
        cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(64, 122),
                       columnAttach=[(1, "left", 0), (2, "left", 2)])
        cmds.text(label=u"  贴图分辨率:", align="left", width=64)
        GAP_FIELDS["tex_px"] = cmds.optionMenu(
            width=122, changeCommand=_gap_tex_changed)
        for px in UV_GAP_TEX_OPTIONS:
            cmds.menuItem(label=u"%d" % px)
        cmds.optionMenu(GAP_FIELDS["tex_px"], edit=True, select=default_idx + 1)
        cmds.setParent("..")
        thr_note = u"期望的最小 UV 间距（像素）。实际最小间距 >= 该值判绿，否则判红"
        cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(64, 122),
                       columnAttach=[(1, "left", 0), (2, "left", 2)])
        cmds.text(label=u"  阈值像素:", align="left", width=64, annotation=thr_note)
        GAP_FIELDS["px_thr"] = cmds.floatField(
            value=UV_GAP_PX_VALUE, minValue=0.0, maxValue=64.0, precision=1,
            width=122, changeCommand=_gap_thr_changed, annotation=thr_note)
        cmds.setParent("..")
        _ui_btn_row([(u"加载 UV 预设", lambda *_: _uv_preset(False)),
                     (u"保存 UV 预设", lambda *_: _uv_preset(True))])
    if extra_button:
        btns = [extra_button] if isinstance(extra_button, tuple) and len(extra_button) == 2 \
            and callable(extra_button[1]) else list(extra_button)
        for row_start in range(0, len(btns), 2):
            pair = btns[row_start:row_start + 2]
            _ui_btn_row(pair)
    cmds.setParent("..")
    cmds.setParent("..")
def _tool_section(title):
    global _VERTEX_NORMALS_SHOWN
    TOOL_BUTTONS.clear()
    try:
        meshes = cmds.ls(type="mesh", long=True) or []
        _VERTEX_NORMALS_SHOWN = _vn_query(meshes)
    except Exception:
        _VERTEX_NORMALS_SHOWN = False
    cmds.frameLayout(label=title, collapsable=True, collapse=True, marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    for row_start in range(0, len(TOOLS), 2):
        pair = TOOLS[row_start:row_start + 2]
        specs = []
        for i, (label, _func) in enumerate(pair):
            idx = row_start + i
            label = _tool_label_for(_func, label)
            specs.append((label, lambda x, k=idx: _run_tool(k)))
        btns = _ui_btn_row(specs)
        for i, btn in enumerate(btns):
            TOOL_BUTTONS[row_start + i] = btn
    cmds.setParent("..")
    cmds.setParent("..")
def _clear_all_fields():
    for d in (RESULT_FIELDS, GAP_FIELDS, SYSTEM_FIELDS, VIRUS_FIELDS,
              AXIS_FIELDS, TOOL_BUTTONS, RENAME_FIELDS, IO_FIELDS):
        d.clear()
def build_ui():
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW)
    _STATUS.clear()
    _reset_results()
    _clear_all_fields()
    cmds.window(WINDOW, title=TITLE, widthHeight=(540, 820), sizeable=True, closeCommand=_reset_results)
    main = cmds.formLayout()
    header = cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    btn_form = cmds.formLayout(height=28)
    b1 = cmds.button(label=u"UV检查", command=lambda x: _run_uv())
    b2 = cmds.button(label=u"检查模型", command=lambda x: _run_all())
    b3 = cmds.button(label=u"清空结果", command=lambda x: _clear())
    cmds.formLayout(btn_form, edit=True,
                    attachForm=[(b1, "top", 0), (b1, "left", 0), (b1, "bottom", 0),
                                (b2, "top", 0), (b2, "bottom", 0),
                                (b3, "top", 0), (b3, "right", 0), (b3, "bottom", 0)],
                    attachPosition=[(b1, "right", 2, 33), (b2, "left", 2, 33),
                                    (b2, "right", 2, 67), (b3, "left", 2, 67)])
    cmds.setParent("..")
    cmds.rowLayout(numberOfColumns=4, adjustableColumn=1, columnWidth4=(215, 65, 78, 78))
    _STATUS["label"] = cmds.text(label=u"等待检查", align="left")
    _STATUS["cancel"] = cmds.button(label=u"取消", enable=False, command=_cancel)
    cmds.button(label=u"全部检查", command=lambda *_: _start([e[0] for e in ITEMS]))
    cmds.button(label=u"检查汇总", command=_report)
    cmds.setParent("..")
    cmds.setParent("..")
    for event in ("NewSceneOpened", "SceneOpened"):
        cmds.scriptJob(event=[event, _reset_results], parent=WINDOW)
    left_col = cmds.scrollLayout(childResizable=True, horizontalScrollBarThickness=0)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    _section(u"UV", _items_of_group("uv"), gap_control=True,
             extra_button=[(u"孤立2U重叠", lambda x: _run_isolate("uv2")),
                           (u"恢复显示",   lambda x: _run_restore())])
    _section(u"坐标", _items_of_group("coord"))
    _tool_section(u"常用工具")
    _system_section(u"便携指令")
    cmds.setParent("..")
    cmds.setParent(main)
    right_col = cmds.scrollLayout(childResizable=True, horizontalScrollBarThickness=0)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    _section(u"模型网格", _items_of_group("mesh"),
             extra_button=[(u"孤立叠加面", lambda x: _run_isolate("face")),
                           (u"恢复显示",   lambda x: _run_restore())])
    _section(u"材质", _items_of_group("mat"))
    _batch_section(u"批量")
    _virus_section(u"病毒防护")
    cmds.setParent("..")
    cmds.setParent(main)
    cmds.formLayout(main, edit=True,
                    attachForm=[(header, "top", 6), (header, "left", 6),
                                (header, "right", 6),
                                (left_col, "left", 6), (left_col, "bottom", 6),
                                (right_col, "right", 6), (right_col, "bottom", 6)],
                    attachControl=[(left_col, "top", 3, header),
                                   (right_col, "top", 3, header)],
                    attachPosition=[(left_col, "right", -6, 50),
                                    (right_col, "left", 6, 50)])
    cmds.showWindow(WINDOW)
def show(*_args):
    try:
        if cmds.window(WINDOW, exists=True):
            cmds.showWindow(WINDOW)
            return
    except Exception:
        pass
    build_ui()
def onMayaDroppedPythonFile(*args):
    try:
        import os as _os
        import struct as _struct
        _py = os.path.abspath(__file__)
        _pyc = _py + "c"
        if sys.version_info[0] < 3 and _os.path.isfile(_pyc):
            f = open(_pyc, "rb")
            try:
                _head = f.read(8)
            finally:
                f.close()
            if len(_head) >= 8:
                _stamp = _struct.unpack("<I", _head[4:8])[0]
                if int(_os.path.getmtime(_py)) != _stamp:
                    cmds.warning(u"提示: BeginnerTool.pyc 与当前源码不匹配,请删除后重新拖入")
    except Exception:
        pass
    build_ui()
    try:
        _virus_emergency()
    except Exception:
        pass
