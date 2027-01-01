# -*- coding: utf-8 -*-
"""
BeginnerTools · 拖入即用
把本文件从资源管理器拖进 Maya 视口即可运行；关闭窗口后不残留、不留按钮。

说明：
  - 默认路径完全只读：不写文件、不改场景、不改 userSetup.py。
  - 批量导出会写入 FBX，防护安装和卸载会修改用户脚本目录。
  - 拖入即应急只体检不删节点：拖入时只读扫描场景并提示，
    真正清除恶意节点必须由用户点「注射疫苗」触发。

注释规范：
  - 只写「这段代码在做什么 / 为什么这么做」的功能注释，不写变更史：
    不写 rNNN 编号，不写「过去的实现 → 现在的实现」这类前后对比叙述。
  - 口径类约定（阈值、判定边界、容差、Maya API 版本限制）必须写清楚，
    因为它们决定结果对不对。
  - 改动代码时同步更新受影响的注释，不留过期叙述。
"""
import math
import time
import os
import sys
import base64
import zlib
import maya.cmds as cmds
import maya.mel as mel
import maya.OpenMaya as om

# Py2/Py3 兼容层。Maya 2017-2021 是 Py2（有 unicode/long）；
# Maya 2022+ 是 Py3（没有 unicode）。
try:
    _UNICODE = unicode      # noqa: F821  Py2
    _LONG = long            # noqa: F821  Py2
except NameError:
    _UNICODE = str          # Py3
    _LONG = int             # Py3
_PY3 = sys.version_info[0] >= 3


def _to_unicode(value):
    """把 str/bytes/任意对象安全转成 unicode 文本（Py2/Py3 通用）。"""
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

# 信息类：保留数值显示，不做正常/需调整判定
# uv_gap 显示数值（岛间/边界最小间距按贴图像素换算），按用户设定的像素阈值判红绿：
#   实际最小间距 >= 阈值像素 → 绿，否则红（文本原样显示）
VALUE_KEYS = set(["uv_channels", "uv_fill", "uv3_density", "uv_gap",
                  "unity_verts", "mat_type",
                  "normal_locked"])  # 法线锁定显示 是/否，中性色无红绿

# UV 分区由 ITEMS 每项的 group 字段（group=="uv"）决定，不另设集合，
# 避免新增检测项时漏改。

# UV 间距检查：显示岛↔岛 / 岛↔边界最小间隙，按当前贴图像素换算。
# 判定口径只有一个：实际最小间距（像素）是否 >= 用户设定的阈值像素。
# 不套用任何预设表，也不区分 padding / gutter 之类的换算。
UV_GAP_TEX_DEFAULT = 1024.0        # 下拉默认贴图分辨率
UV_GAP_TEX_OPTIONS = [256, 512, 1024, 2048, 4096]   # 像素下拉可选项
UV_GAP_TEX_PX = UV_GAP_TEX_DEFAULT  # 当前下拉选中的贴图分辨率，回调更新
UV_GAP_PX_VALUE = 4.0              # 阈值像素（用户手动设定，默认 4px）
UV_GAP_LAST_INFO = u""             # UV间距结果框 tooltip：象限/不达标数等详细统计

# 容差分级说明（四个数量级，各管各的，不要随手改）
#   1e-9  _EPS              UV 多边形/三角形面积下限。UV 空间是 0..1，1e-9
#                           已等价于「面积真的是 0」，用于剔除退化面。
#   1e-7  SAT / 有向面积     三角形重叠、正反面判定的面积阈值。必须比 1e-9 松
#                           一档，避开浮点噪声造成的假重叠 / 假翻转。
#   1e-5  轮廓拼接容差，UV 岛及边的拓扑按 UV ID 判断。
#   4px   UV_GAP_PX_VALUE 默认阈值像素（用户可改），
#                           判定时实际最小间距 >= 阈值即通过。

# 场景级项：整场景检查、不依赖当前选择；det_* 已统一接收 meshes（内部忽略）
# mat_type 允许直接选中材质球节点（此时没有选中的 mesh）；
# 否则会被引擎的"未选网格"短路，检测函数根本不会被调用。
SCENE_KEYS = set(["empty_obj", "unused_shader", "mat_type"])

RESULT_FIELDS = {}
GAP_FIELDS = {}   # UV间距像素下拉控件引用
SYSTEM_FIELDS = {}  # 便携指令分组（单位检查/自动保存）控件引用
RENAME_FIELDS = {}  # 「批量 > 重命名」子菜单控件引用
IO_FIELDS = {}      # 「批量 > 快速导出」子菜单控件引用
# 病毒防护（内嵌 MayaVirusGuard v1.4 源码，base64 存；安装时解码写出）
# 特征镜像，供「仅体检」在 Guard 未加载时使用（Guard 加载后自动改用其含外置清单的特征）
# 随 Guard v1.4 同步扩展；新增病毒正则与节点名前缀两组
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
    # 2024-04-29 定时破坏病毒（uifiguration / _gene 家族）
    "uifiguration", "MayaMelUIConfigurationFile",
    "uifiguration_gene", "petri_dish_path",
    # maya_secure_system 病毒（codeExtractor / codeChunk 家族）
    "maya_secure_system_scriptNode", "codeExtractor", "codeChunk",
)

# 节点名前缀黑名单：命中前缀即自动清除（如 codeChunk0..N）
VIRUS_SCAN_NODE_PREFIXES = ("codechunk", "uifiguration_gene", "maya_secure_system_")

VIRUS_SCAN_MARKS = (
    "fuckvirus", "leukocyte", "putiantongqing", "daxunhuan",
    "petri_dish", "sysytenas", "vaccine_gene", "breed_gene",
    "mayaworm", "maya_worm", "mayatrojan", "maya_trojan",
    "mayabackdoor", "maya_backdoor", "mayamalware", "maya_malware",
    "hellovirus", "virus_gene", "virusgene", "infect_gene",
    "maya_infection", "mayainfection",
    # 2024-04-30 与 maya_secure_system 家族（参考 maya_umbrella / VirusKiller）
    "virus20240430", "pycode", "uifiguration",
    "maya_secure_system", "maya secure system stager",
    "codeextractor", "codechunk",
)

# 正则特征：用于脚本节点与感染文件，比单纯子串更精确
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
    # 2024-04-30 与 maya_secure_system 本体
    "maya_secure_system.py", "maya_secure_system.pyc",
    "uifiguration.py", "codeExtractor.py",
)

# 模式层：节点名含这些词 -> 只报可疑，不自动删除（避免误伤用户自己的节点）
VIRUS_SCAN_PATTERNS = ("virus", "malware", "trojan", "backdoor", "worm", "infect")

# 强特征：只有命中这些才算 userSetup.py 被感染，宁可漏判不误伤用户初始化脚本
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
# MayaVirusGuard v1.4 内嵌源码：zlib 压缩后 base64 存储，解码见 _virus_embedded_src()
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

# 模型轴属性（轴心 pivot 世界坐标 X/Y/Z）三行独立数值框
AXIS_FIELDS = {}
AXIS_COLORS = {
    "x": (0.95, 0.45, 0.45),
    "y": (0.40, 0.78, 0.40),
    "z": (0.40, 0.60, 0.92),
}


def _safe_text(value):
    """把异常/字节串安全转成 unicode 文本；Py2/Py3 通用。"""
    if value is None:
        return u""
    if isinstance(value, _UNICODE):
        return value
    if isinstance(value, Exception):
        parts = [_safe_text(a) for a in value.args]
        return u" ".join(parts) if parts else value.__class__.__name__
    return _to_unicode(value)


# 检测执行期间使用固定选择；工具和按钮在检测之外仍读取实时选择。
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
    """批量取父节点：listRelatives 一次传多个对象、按顺序返回对应父节点。
    分块提交，避免超长命令行。返回 {child: parent}（无父的不进字典）。
    """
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
        # 长度不齐（混合层级 / 根节点）时退回逐个查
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


# 1U 覆盖率栅格分辨率：1024² 网格，单个纹素约 0.0001%
_UV_GRID = 1024


def _raster_uv_coverage(polys, n=_UV_GRID):
    """把第一套 UV 的面三角形画进 n×n 二值网格，返回 0..1 内的覆盖比例。
    重叠 UV 在二值网格里合并，只算一次；0..1 外的部分被网格边界天然裁掉。
    用扫描线填充三角形，复杂度与覆盖面积成正比，而非逐像素全图扫描。
    """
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
                # 整段切片赋值（C 级 memcpy）；逐像素写是纯 Python
                # 双层循环，1024² 栅格下这一项就能吃掉好几秒。
                mask[row + x0:row + x1 + 1] = b"\x01" * (x1 - x0 + 1)
    # Py3 的 bytearray.count 只接受 bytes-like 或 int，chr(1) 是 str →
    # TypeError（Py2 走 buffer 协议恰好能过，所以这个坑只会打在 Maya 2022+ 上，
    # 而文件头的兼容层明确宣称支持 2022+）。b"\x01" 两个版本都合法。
    return mask.count(b"\x01") / float(n * n)


class _UvCtx(object):
    """一次批量检查内复用的 UV 数据缓存。

    UV 数据按 (shape, uvSet) 缓存，一批检查里每个网格的每套 UV 只读一次，
    避免每项检测各调一次 _face_uv_polys（重新 getUVs + getAssignedUVs）。

    生命周期：只在一批检查（_run_group）内有效；单独点某一项时新建实例，
    读到的永远是当前数据，不会出现「改了 UV 但显示还是旧值」的陈旧缓存。

    """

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
    """1U填充率：第一套 UV 在 0..1 方块内的栅格化去重覆盖率（信息类，只显示占比）。
    把 UV 面三角化后画进 1024² 二值网格，数被覆盖的纹素：重叠只算一次，
    0..1 外的 UV 不计入，结果始终在 0..100%。
    只算第一个选中物体，不随多选累加；固定读第一通道 sets[0]，不受当前 UV 通道影响。
    """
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
    """UV 通道数量 + 括号内列出该物体已有的全部通道名（形如 "2(1u,2u)"）+ 命名规范判断。

    按序检查第 i 个通道名必须恰好为小写 "iu"（1u/2u/3u…，i 从 1 起）；
    全部符合 → ok（结果框绿色），任一不符（大写/乱序/多字/缺通道）→ bad（红色）。
    括号里显示「全部通道名」（逗号连接）；无通道则不显示括号。

    文本仍原样显示（VALUE_KEYS）。

    """
    parts = []
    all_match = True
    for s in meshes:
        fn, dag = _fn_of(s)
        sets = _uv_sets(fn)
        cnt = len(sets)
        # 命名规范：第 i 个通道（1-based）必须恰好叫小写 "%du"；无通道视为不合规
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
        # 括号里显示已有的全部通道名（逗号连接），无通道只显示数量
        parts.append(u"%d(%s)" % (cnt, u",".join(names)) if names else u"%d" % cnt)
    if not parts:
        return ("info", u"未选网格")
    return ("ok" if all_match else "bad", u", ".join(parts))


def det_unity_verts(meshes, ctx=None):
    """Unity顶点数：模拟 Unity 导入时按属性拆分后的实际顶点数（纯数值显示）。

    Unity 的顶点不是 Maya 的几何顶点，导入时会按「位置 + 法线 + 全部 UV 通道
    + 顶点色」把面角点拆开，只有这些属性完全一致的角点才会焊接（见 Maya HUD
    「游戏顶点计数 / Unity 模式」说明）。这里对每个面角点生成属性 key 去重求和，
    只读不改网格；多模型时逐个累加。
    """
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
    """世界空间表面积：逐面三角化后用叉积长度求和（含物体缩放）。

    性能：顶点只变换一次（同一顶点被多个面引用时也只变换一次），
    叉积用纯 Python 浮点算（数学等价，同为双精度）。
    """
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
    """3U精度：第三套 UV 在 1024 贴图下的 texel density（px / 世界单位）。
    density = sqrt(UV面积) * 1024 / sqrt(世界面积)。信息类，只显示数字；
    没有第三套 UV（或面积无效）时显示「无3U」。
    """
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
    """2U反转：按 Maya 官方「面模式下 UV 背面」口径判断第二套 UV。

    Maya UV 编辑器 Shade UVs：逐面按 UV 二维绕序判正面/背面——
    正面(蓝)对应 UV 面有向面积 > 0，背面(红)对应 < 0。Maya 默认基本体
    UV 全部 area>0（实测），polyFlipUV 翻转后变 area<0。
    因此背面(area<0)即为反转面，逐面统计背面数；不用「少数服从多数」的
    折中判定（整壳镜像、所有面都翻转时那种口径会漏检报 ok）。
    遍历全部选中物体累加背面数——不能遇到第一个有 UV2 的物体就 return，
    否则「好物体在前、坏物体在后」时会漏检。
    """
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
    """2U溢出：第二套 UV 是否有坐标溢出 [0,1]。

    遍历全部选中物体累加溢出顶点数；不能遇到第一个有 UV2 的物体就 return，
    否则「好物体在前、坏物体在后」时会漏检。

    """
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


# EPS 用于 UV 重叠判定的容差
_EPS = 1e-9


def _poly_area(poly):
    """多边形有向面积绝对值（鞋带公式）。"""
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
    """简单 UV 多边形用耳切法，凸面走快速路径。无法剖分时不返回部分结果。"""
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
    """三角形在给定轴上的投影区间。

    不分配中间列表：SAT 内层调用极频繁（每对三角形 6 次）。

    """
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
    """SAT 分离轴：两三角形是否有实质面积重叠（共边/共点不算）。"""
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
    """面序与 Maya 一致，平行保存每个面角的 UV ID。"""
    def __init__(self):
        list.__init__(self)
        self.uv_ids = []


def _face_uv_polys(fn, set_name):
    """按面读取指定 UV 通道的多边形顶点 UV（不切换 currentUVSet）。"""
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
    """2U重叠（按面检查）：第二套 UV 的面之间是否存在 UV 面积重叠或退化面。

    性能：先算每个面的 UV 包围盒，按 Umin 扫描，只对比 U/V 包围盒相交的面，
    再对候选面做 SAT；避免对全部面对做 O(n^2) 的 SAT（面多时的主要卡顿源）。
    判定口径与逐对比对完全一致：共边/共点不算，退化面算异常。

    判定统一由 _uv2_faces_steps 提供，孤立和批量检查共用。

    """
    for result in _uv2_steps(meshes, ctx):
        if result is not None:
            return result


def _uv2_steps(meshes, ctx):
    """同步入口耗尽迭代器，界面入口在每个时间片后返回 Maya 事件循环。"""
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


# ---------------- UV 间距检查（UV岛 padding）----------------
# 业界口径（UV Inspect / UVO / Atlas QA Studio）：按共享 UV 顶点把面合并成岛，
# 不同岛之间保持足够间隙，否则烘焙/mipmap 时颜色会互相渗透。阈值以贴图像素计，
# 这里按 1024 贴图 4px = 4/1024 UV 单位；UV 坐标在 0..1 外仍按同一尺度比较。
# 口径：UV 间距只读「当前 UV 集」（当前正在编辑/显示的那一套 UV），
# 不检查其它 UV 集；不会因为当前 UV 集读取失败就退回第一套去算别的通道。


def _current_uv_set_name(shape, fn, sets):
    """返回当前 UV 集名；取不到时返回 None（回退与否由调用方决定）。

    当前 UV 集用 MFnMesh.currentUVSetName() 读取：它与 getUVSetNames()
    同源、命名一致（含命名空间），返回单个字符串，是 Maya 官方口径。
    cmds.polyUVSet -q -currentUVSet 返回 list，且在多物体/命名空间场景下
    不如 API 稳，仅作 API 不可用时的兜底。
    只在结果确实属于本网格的 UV 集列表时才采用；本函数不自行回退到 sets[0]，
    由调用方按「漏检代价」决定回退策略。
    """
    cur = None
    try:
        cur = fn.currentUVSetName()
    except Exception:
        cur = None
    if cur is not None:
        cur = _to_unicode(cur)
    if cur and cur in sets:
        return cur
    # API 不可用/读到空时的兜底：仍走 cmds 查询当前集，不回退第一套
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
    """按 Maya 分配的 UV ID 连通分组，坐标相同的独立 UV 保持分离。"""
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
    """收集岛的 UV 边界边（只被一个面使用的边），返回 [(p, q), ...]。

    性能：岛内两个面共享的边是内部边，对岛↔岛/岛↔边界最短距离没有贡献
    （最近点必在闭合边界上），也不参与环拼接；以前把所有面边都塞进列表，
    一个 1000 面的岛会多出上千条内部边，线段对距离/相交检测成倍放大。

    按「带方向」的边计数：相邻两面共享边方向相反，正负抵消（内部边）；
    边界边只出现一次，同向完全重叠的多张面则同向累加、正负不抵消，仍保留
    为边界边。这样全部 UV 完全重叠（同坐标同绕序叠在一起）时不会把边界
    全抵消掉、误判成「无 UV」。若所有边都正负抵消（例如反向绕序的完全
    重叠面），退化为保留全岛去重边，保证仍能量到几何。
    """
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
    # 退化：全部边方向互相抵消（反向叠面等），保留全部去重边
    return list(store.values())


def _islands_coincide(edges_a, edges_b, tol=1e-4, cache=None):
    """用 UV 顶点判定两岛是否「完全重合」（同一块 UV 的重叠副本）。

    独立的 UV 岛可以复用完整贴图区域，完全重合的副本不计入间距。

    判据（纯点集，不靠 bbox/边匹配）：两岛的 UV 顶点集合逐一对应——点数
    相同，且 A 的每个顶点在 B 中都能找到 tol 内的对应点，反之亦然。

    性能：旧实现是 O(|Va|×|Vb|) 的 any() 嵌套扫描，每次调用还重建顶点集，
    岛对一多直接平方爆炸。现在按 tol 分桶哈希（顶点预计算进 cache），
    每个顶点只查 3×3 邻桶，O(|Va|+|Vb|)；与旧判据逐点 tol 距离等价。
    """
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
    """把去重的边集合连成有序顶点环（用于点在岛内判定）。

    岛边界是闭合环；从任一边出发，按端点相接不断接下一条。遇到分叉
    （非流形/多环）时返回 None——此种岛不做嵌套判定，避免误判。
    """
    if not edges:
        return None
    # 端点量化成 key
    def k(p):
        return (int(round(p[0] / tol)), int(round(p[1] / tol)))
    adj = {}
    for a, b in edges:
        ka, kb = k(a), k(b)
        if ka == kb:
            continue
        adj.setdefault(ka, []).append(kb)
        adj.setdefault(kb, []).append(ka)
    # 有分叉（某端点连了 >2 条边）说明不是简单闭环，放弃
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
    # 多个互不相连的环（带洞岛 / 分叉岛）不拼成一个假环，跳过嵌套判定
    if len(loop) != len(adj):
        return None
    return loop if len(loop) >= 3 else None


def _point_in_loop(pt, loop):
    """射线法：点是否在多边形环内（边界上算内）。loop 为量化坐标点列表。"""
    def k(p):
        return (int(round(p[0] / 1e-5)), int(round(p[1] / 1e-5)))
    px, py = k(pt)
    inside = False
    n = len(loop)
    for i in range(n):
        x1, y1 = loop[i]
        x2, y2 = loop[(i + 1) % n]
        # 边界上（含端点共线）直接算在内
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
    """射线法：点是否在多边形环「严格内部」——落在边界上不算内。

    重叠判定专用：两岛仅共享边/共点/T 形接触（零面积）时，采样点恰好落在
    对方边界上，不应算重叠（业界正面积判据）。tol 以量化单位计。
    """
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
        # 落在边界上（含端点共线）→ 严格内部为 False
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
    """点是否落在环的某条边「边界上」；是则返回该边的单位法线 (nx, ny)。

    采样点恰好落在对方边界线上时，单靠「点在内/外」无法区分真重叠与
    贴边/共享边。返回法线后，沿 ±法线微偏移再测内部即可判定正面积重叠。
    不在边界上返回 None。loop 为量化坐标点列表（键=坐标/tol）。
    """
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
            # 法线（量化单位方向，转回 UV 单位）
            return (-ey / elen, ex / elen)
    return None


def _sample_loop_edge_points(edges, step):
    """沿岛边界按 step 间隔撒采样点，返回点列表（UV 坐标）。

    业界做法（UVShellGapOverlay / UV Inspect）：重叠判定不靠顶点或角度启发式，
    而是沿边界撒点做「点是否在另一岛内」测试。顶点判定会漏掉「边界中段的
    窄重叠带」，采样点按距离铺满整条边才能覆盖到。step 取阈值的一半量级。
    """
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
        # 边中段均匀采样（含端点，避免极短边漏采）
        for i in range(n + 1):
            t = i / float(n)
            pts.append((a[0] + dx * t, a[1] + dy * t))
    return pts


def _raw_edges_index(edges, cache):
    """按 u0 排序的边索引（带边 bbox），用于边界相交的扫描剪枝。

    性能：旧实现每个岛对都对 A×B 全部边做严格相交，O(Ea×Eb)；
    排序后按 u 区间提前 break，只对 bbox 相交的边调用 _seg_intersect，
    结果与全量扫描等价。
    """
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
    """两岛区域是否「非完全重合」地重叠（业界：边界采样点法 + 严格相交）。

    完全重合（同一块 UV 的共用副本，stack）不算——由 _islands_coincide 判，
    在调用处先判本函数、再判 coincide，两者互斥不抢；调用处已判过 coincide
    时可传 check_coincide=False 避免重复扫顶点。

    重叠判据（正面积相交，不含「近平行窄缝」这类角度启发式）：
      1) 边界严格相交 —— 两岛边界交叉；
      2) 边界采样点落在另一岛内 —— 覆盖嵌套、部分重叠、边界中段的窄重叠带。
    采样间隔取 thr 的一半（thr 为阈值像素/贴图分辨率），保证窄于阈值的
    重叠带能被采到。仅共享边/共点/T 形接触（零面积）不算重叠——采样点只
    在另一岛边界上、不进内部时，_point_in_loop 的边界判定会算入，故这里
    对采样点用「严格内部」判定（排除恰好落在边界上的点）。

    性能：边索引/环/采样点都按岛预计算进 cache，整轮检查每个岛只算一次；
    边相交先过 bbox 扫描剪枝；点落在对方 bbox 外直接跳过 inside 检测。
    """
    if cache is None:
        cache = {}
    if check_coincide and _islands_coincide(edges_a, edges_b, cache=cache):
        return False
    # 1) 边界严格相交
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
    # 2) 边界采样点落在另一岛严格内部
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
        """点 p 落在 loop 边界上时，返回指向 loop 内部的单位方向；否则 None。"""
        # 岛边界非简单环（分叉/多环）时 _edges_to_loop 返回 None，跳过点靠边判定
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
        # 常规：采样点严格落在 B 内部
        if in_box(p, box_b) and _point_in_loop_strict(p, loop_b):
            return True
        # 点靠边：p 恰好压在 B 边界上也压在 A 边界上——沿指向 A 内部微移，
        # 再测是否进 B 内部。只有 A 的内部伸进 B 才算真重叠（正面积判据）；
        # 两岛仅在边界两侧贴合时，q 落在 B 外，不判重叠。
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
    """两线段是否「严格交叉」（正面积相交，排除共点/共线接触）。

    业界正面积判据：共享边、共享顶点、T 形接触、共线接触的裁剪面积为 0，
    不算重叠。原 cross 严格异号判定会把端点接触（某 cross 恰为 0）误判为
    交叉，这里要求四个 cross 都严格非零（真正穿过）才算。
    """
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    eps = 1e-12
    d1 = cross(c, d, a)
    d2 = cross(c, d, b)
    d3 = cross(a, b, c)
    d4 = cross(a, b, d)
    # 任一端点落在对方线段所在直线上（共线/共点接触）→ 不算严格交叉
    if min(abs(d1), abs(d2), abs(d3), abs(d4)) <= eps:
        return False
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def _pt_seg_dist(p, a, b):
    """点 p 到线段 ab 的最短距离。"""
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
    """两线段最短距离（相交为 0）。"""
    if _seg_intersect(a, b, c, d):
        return 0.0
    return min(_pt_seg_dist(a, c, d), _pt_seg_dist(a, d, c),
               _pt_seg_dist(b, c, d), _pt_seg_dist(b, d, c))


def _pt_seg_dist2(p, a, b):
    """点 p 到线段 ab 的最短距离的平方。"""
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
    """两线段最短距离的平方（严格相认为 0）。

    性能：内层循环只比平方距离，整对算完才开一次 sqrt，省掉大量开方。
    """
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
    """边的包围盒 (umin, umax, vmin, vmax)，与 _island_bbox 同格式。"""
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
    """两轴对齐包围盒的最短距离（不相交为正）。"""
    dx = max(b1[0] - b2[1], b2[0] - b1[1], 0.0)
    dy = max(b1[2] - b2[3], b2[2] - b1[3], 0.0)
    return math.sqrt(dx * dx + dy * dy)


def _bbox_gap2(b1, b2):
    """两包围盒最短距离的平方（省掉 sqrt，只用于剪枝比较）。

    与 _bbox_gap² 严格等价（包括盒子不合法的情况）：这里逐项照抄上面
    max(a, b, 0.0) 的语义写成显式分支，不依赖「u0<=u1、v0<=v1」的前提。
    """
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
    """把线段裁到指定 UDIM 象限 [tu,tu+1]×[tv,tv+1] 内，返回裁剪后的子线段；完全在外返回 None。

    UV 间距只在有效 UV 区域内有意义——烘焙时 tile 外的 UV 会被 clamp
    或裁掉，不产生任何像素，那里没有沟可留；跨象限本身不算间距不足，
    只在结果里以「跨象限岛数」标出。所以岛间距离只量裁到 tile 内的真实边界段。

    用 Liang-Barsky 参数裁剪。完全落在 tile 内时原样返回两端点（不做浮点
    重算），保证与逐段精算在数值上逐位一致。

    """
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
                return None              # 与该边平行且在外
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
        return (p, q)                    # 完全在 tile 内：原样返回
    if t1 - t0 <= 1e-12:
        return None                      # 退化（擦边或擦角）
    return ((x0 + t0 * dx, y0 + t0 * dy), (x0 + t1 * dx, y0 + t1 * dy))


def _island_tile_and_cross(edges):
    """返回 (主 UDIM 象限 (tu,tv), 是否跨象限)。

    按岛的 UV 顶点象限投票（与 STUKACH 的 UDIM dominant tile 口径一致）：
    单象限岛归该象限，跨多个象限的岛归票数最多的象限并标记 crosses=True。
    UDIM 1001=(0,0)、1002=(1,0)、1011=(0,1)……
    """
    # 上界恰好落在整数线上是贴边，只有越过边界才跨象限。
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
    """单个 UV 岛到指定 UDIM 象限边界的最短距离（UV 单位）。

    岛完全落在 [tu,tu+1]×[tv,tv+1] 内时，最近点到象限边界的距离恒等于
    min(u0-tu, tu+1-u1, v0-tv, tv+1-v1)（u0/u1/v0/v1 为岛包围盒极值，
    极值点必在边界上）；与逐条边对四条 tile 边求线段距离数学等价。旧实现对
    所有边做 4 次 _seg_seg_dist，10 万面模型光这一项就要跑几十万次线段距离；
    公式 O(1) 出结果，数值完全一致。跨象限岛由调用方单独统计、不走这里。
    """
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
    """计算当前 UV 集（正在编辑/显示的那一套）里两类最小间距（UV 单位）：

    (island_gap, border_gap, bad_pairs, bad_border, out_islands)

      island_gap：不同 UV 岛之间的最小边界距离；不足 2 岛时为 None。
      border_gap：任一 UV 岛到所属 UDIM 象限边界的最小距离；无岛时为 None。
      bad_pairs：间距低于阈值 thr_uv 的岛对数量（thr_uv 为 None 时恒为 0）。
      bad_border：到象限边距离低于阈值的岛数量。
      out_islands：跨 UDIM 象限（UV 溢出/跨 tile 线）的岛数量。

    岛按共享 UV 顶点分组（接缝处断开）；再按主 UDIM 象限分组，只比较同一
    象限内的岛（不同 UDIM 象限对应不同贴图，彼此不需要留间距；参考 STUKACH
    UV Padding 的 per-UDIM-tile 口径）。同象限内先 bbox 预过滤再算线段最短
    距离，并取全局最小值。岛↔象限边距离也是按各自主象限算。

    性能（10 万面级实测：纯几何阶段约 1~3 秒）：
      - 每岛只收集「边界边」（内部共享边剔除），边数从 ~2V 降到外轮廓；
      - 每岛的顶点哈希桶 / 排序边索引 / 环 / 采样点都按岛预计算缓存，
        整轮检查每个岛只算一次，不再每个岛对重建；
      - 岛对不做 O(N²) 全扫：按 u0 扫描线只保留 bbox 足够近的候选对；
        扫描界 = max(全局最优, 阈值)，用平方距离剪枝，结果与逐对精算一致；
      - bbox 分离的岛对直接跳过重合/重叠判定（几何上不可能相交），
        只有 bbox 相交/相碰的岛对才做重合（O(V) 哈希桶）与重叠检测；
      - 边对距离用边 bbox 下界剪枝，全程平方距离，最后只开一次 sqrt；
      - 岛↔边界距离用等价 bbox 公式 O(1) 求，不再逐边对四条 tile 边求距。
    所有剪枝只跳过「不可能更小 / 不可能低于阈值」的对，最小值与计数精确。

    岛间距离只量「有效 UV 区域」内的几何——越出所属象限的部分在烘焙时会被
    clamp 或裁掉，不产生像素，那里没有沟可留；越界本身不算间距不足，只做
    文字提示。所以每条真实边界边先裁到其主象限，岛间距离只用裁到象限内的
    部分（逐段裁剪真实边，不生成沿 tile 边界的假边）。岛↔象限边距离仍按
    未裁剪的边算：跨象限岛由调用方单独统计、不走这里。

    跨象限的岛到象限边距离恒为 0，但那属于 UV 溢出、不是 padding 不足，
    所以它们不计入 bad_border（贴边超标岛数）与 border_gap（到边界
    最小距离），单独记在 out_islands 上——只做统计提示，不参与红绿判定。

    """
    global UV_GAP_LAST_INFO
    island_gap = None
    border_gap = None
    bad_pairs = 0
    bad_border = 0
    out_islands = 0
    # 按主 UDIM 象限分组收集岛，后面只在同一象限内比较岛↔岛距离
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
            # 岛↔象限边：只统计「没有跨象限」的岛。跨象限岛单独记 out_islands，
            # 不参与 border_gap / bad_border（溢出 ≠ 间距不足）。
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
                continue                  # 整岛都在主象限外：不参与岛间距离
            bucket = tile_groups.setdefault(tile, [])
            bucket.append((_island_bbox(ces), ces, [_edge_bbox(e) for e in ces],
                           es, _island_bbox(es)))

    # 岛↔岛：逐象限汇总后统一比较，每象限内按 u0 扫描线找近邻候选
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
            """岛 i/j 裁到象限内边界的最短距离平方；>= bound2 时返回 INF。"""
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

        # 先取一个紧的初始上界：按 u/v 排序相邻的岛对里，挑 bbox 最近的前几对
        # 实算一次距离。有了上界，扫描线才能把远离的岛对整体裁掉。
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
                        continue              # u 方向已超过扫描界：不再保留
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
                        # 顺序：先排除完全重合（共用 UV 副本），再判区域重叠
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
                        # bbox 分离：不可能重叠/重合，直接算边界距离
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
    """UV间距检查：当前 UV 集里岛↔岛、岛↔UV边界的最小间距，按贴图像素换算成 px。

    只检查当前 UV 集（UV 编辑器正在编辑/显示的那一套），不检查其它 UV 集。
    结果框文本原样显示「间距Xpx/边Ypx」，红绿判定只看一条：
      实际最小间距（px） >= 用户设定的阈值像素（UV_GAP_PX_VALUE）→ 绿，否则红。
    实际最小间距 = 岛间最小间距与岛到所属 UDIM 象限边最小间距两者中的较小值
    （参考 STUKACH UV Padding 同时检查 shell/border 两项）。只有一项有值时
    用那一项；越界/跨象限岛不参与红绿判定，只计入 tooltip 统计。

    只支持单选网格：一次选中多个模型时跳过检查，结果框提示「多选跳过」。

    """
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
    # 结果框只有 122px 宽，用短标签；只报两个数值，详细统计放 tooltip。
    text = u"间距%s/边%s" % (island_txt, border_txt)
    # 判定：岛间与边间距都算「实际最小间距」，取较小值与阈值比较。
    # 比较放在 px 空间并留 1e-6 容差，避免浮点误差把刚好等于阈值判成不达标。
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
    """按面返回顶点世界坐标排序 key（round 4 位），叠加面检测与孤立叠加面共用。

    性能：顶点只变换一次（每个面不重复变换自己的顶点引用），
    结果与逐面变换完全一致。
    """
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
    """凹面：非凸面（凹多边形）。

    直接用 Maya 自带的凸凹性判定（MItMeshPolygon.isConvex），等价于 Maya
    自己的 concavity 检查，不自己算几何、不改任何数据。
    isConvex() 返回 False 即凹面；非平面面/带洞面的边界情况交给 Maya 判定。

    判定为「发现多余数据 → 需调整」，与空物体/模型废点/叠加面同一类。

    """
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
    """带洞面：面上带洞的多边形。

    直接用 Maya 内置判定（MItMeshPolygon.isHoled），对应 Maya 自己的
    holed face 检查。

    """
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
    """安全读节点属性：特殊 shape / 失效节点上 getAttr 会抛中文异常，这里吞掉取默认值。"""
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
    """空物体：场景内只有坐标轴（整个子树无有效 shape）的物体。

    排除默认相机/灯光与 Maya 内部默认节点；装了模型的 group 不算空物体。
    场景级检查：meshes 参数保留统一签名但忽略，不依赖当前选择。

    性能：每个 transform 只查一次自己的 shape 子节点（线性），
    再用一次批量父子映射把「有内容的 transform」沿父链向上标记。
    对每个 transform 都调一次 listRelendents(allDescendents=True) 是 O(n²)
    次树遍历，场景一复杂 Maya 直接卡住，所以必须按上面的线性方式查。
    判定口径：含中间物体的 shape 不算有效内容。
    """
    defaults = set(cmds.ls(defaultNodes=True) or [])
    transforms = cmds.ls(type="transform", long=True) or []
    # 1) 每个 transform 的直接 shape 子节点里有没有「有效内容」
    owners = []
    for t in transforms:
        try:
            shapes = cmds.listRelatives(t, shapes=True, ni=True, fullPath=True) or []
        except Exception:
            shapes = []
        # 属性读不到的 shape 保守当作有效，避免把含特殊节点的物体误报为空物体
        valid = [sh for sh in shapes if not _safe_attr(sh + ".intermediateObject")]
        if valid:
            owners.append(t)
    # 2) 有内容的 transform，其所有祖先 transform 也算「有内容」（装了模型的 group 不算空物体）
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
        # 默认灯光也是系统节点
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
    """模型废点：未被任何面使用的顶点（孤立/游离顶点）。"""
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
    """Mesh 是否真的包含 Color 数据（顶点颜色值），而非只有一个空颜色集名。
    API 1.0：getColorSetNames + getColors；颜色数组为空的颜色集不算包含数据。
    """
    fn, dag = _fn_of(shape)
    names = []
    try:
        fn.getColorSetNames(names)
    except Exception:
        # 极老版本兜底：只能查到颜色集名、读不到数组时，保守视为包含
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
    """顶点颜色：检查 Mesh 是否混入了多余的 Color 数据。
    与空物体 / 模型废点 / 叠加面一致，属于「发现多余数据 → 需调整」的检查：
    任一被检 Mesh 含真实顶点颜色数据 → 需调整；全部不含 → 正常。
    """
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
    """法线锁定：检查选中网格是否存在被锁定（冻结）的法线。

    Maya 里「锁定法线」即 freezeNormal（与本文件清除逻辑用的 unFreezeNormal
    对应）。查询只能对组件层做——polyNormalPerVertex -q -freezeNormal 传 shape
    会抛 RuntimeError，传 vtxFace 组件返回逐面布尔列表。

    纯信息告知：任一网格的任一顶点面法线被冻结 → "是"，否则 → "否"。
    恒返回 info（中性灰，无红绿），文本原样显示。
    """
    if not meshes:
        return ("info", u"未选网格")
    for s in meshes:
        try:
            # 用 vtxFace 通配覆盖全部顶点面；空网格会返回空列表
            states = cmds.polyNormalPerVertex(s + ".vtxFace[:][:]",
                                              query=True, freezeNormal=True)
            if states and any(bool(x) for x in states):
                return ("info", u"是")
        except Exception:
            continue
    return ("info", u"否")


# ---- 材质 / 材质球（场景级检查，不依赖选择）----
def det_unused_shader(meshes=None):
    """未用材质球：场景内是否有没被任何对象/面使用的材质球（shadingEngine）。
    排除 Maya 默认节点（initialShadingGroup / initialParticleSE 等）。
    判断类：有未用 → 需调整；全部都在用 → 正常。
    场景级检查：meshes 参数保留统一签名但忽略，不依赖当前选择。
    """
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
    """节点是否为贴图节点（继承链含 texture2d / texture3d / layeredTexture）。"""
    try:
        inh = cmds.nodeType(node, inherited=True) or []
    except Exception:
        return False
    for t in inh:
        if t in ("texture2d", "texture3d", "layeredTexture"):
            return True
    return False


def _shader_has_texture(shader):
    """着色器输入网络上是否存在贴图节点（含经 bump 等中间节点间接连接的贴图）。"""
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
    """材质贴图：选中 mesh 的材质球是否贴了贴图；没贴 → 无链接节点，贴了 → 有节点链接。
    遍历每个 mesh 的 shadingEngine → surfaceShader，向上查贴图节点。
    """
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
    """材质类型：只显示当前材质球的实际类型名（纯数值/info，不做红绿判定）。

    选择来源优先级：
      1) 直接选中的材质球节点（Hypershade / 大纲选中 lambert2、blinn2 等）
      2) 选中 mesh 身上绑定的材质球
    用 cmds.ls(materials=True) 拿全场景材质球白名单来判断某节点是不是材质球，
    避免把 transform / shadingEngine 误当材质球。
    """
    # 全场景材质球节点集合（短名 + 长名都收，便于比对）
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

    # 1) 直接选中的材质球节点
    sel = _selection()
    for n in sel:
        if n in mat_set or short_name(n) in mat_set or short_name(n) in [short_name(m) for m in mat_set]:
            if n not in picks:
                picks.append(n)

    # 2) 选中 mesh 身上绑定的材质球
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
        # 显示实际类型名（首字母大写），如 Blinn / Lambert / Phong / StandardSurface
        nt_u = _safe_text(nt)
        type_names.append(nt_u[:1].upper() + nt_u[1:] if nt_u else u"?")
    # 多个材质球时去重显示，用 / 分隔；纯 info 中性色，不再判红绿
    shown = []
    for t in type_names:
        if t not in shown:
            shown.append(t)
    display = u"/".join(shown) if shown else u"—"
    return ("info", display)


# ---- 模型轴属性（坐标分组，纯数值显示，不改物体）----
def _selected_transform():
    """取当前选中的 transform；选中 shape 时回退到其父 transform。"""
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
    """模型轴属性：取选中物体轴心（pivot）的世界坐标 X/Y/Z，只读不改。
    轴心 = 物体位移 + 局部 rotatePivot，即 Maya 操纵器黄色方块的位置。
    用 xform(q=True, ws=True, rotatePivot=True) 直接读世界坐标。
    返回 ("info", (x, y, z))；未选物体返回 ("info", None)。纯信息类。
    """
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
    """冻结变化：只读检测选中物体的 平移/旋转/缩放 是否处于冻结态。
    口径：平移=0、旋转=0、缩放=1（世界空间）。任一项不符 → 该物体计入需调整。
    返回 (ok/bad, 需调整数量)；不修改任何变换。
    """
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
    """把面索引列表压成区间形式的组件名：pCube.f[0:10]、pCube.f[20]。

    性能：逐面生成字符串会让 5 万面变成 5 万个参数，一次性传给
    cmds.hide / cmds.showHidden 会卡住。压成区间后参数数量降两个数量级，
    可传的面数上限也高得多。
    """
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
    """只改变一个视口的隔离集合，不改模型、隐藏组件或场景 visibility。"""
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
    """找出 UV 面积重叠的面，返回这些面的索引集合（items 里第 5 列是面号）。

    性能：用「U 方向扫描线 + V 方向区间索引」。
    动机：同一张 UV 岛里几千个面时，各面 U 区间几乎全部重叠，
    「排序后剪枝」完全失效，退化成 n² 次 Python 比较（几万面就是几十秒），
    这正是「UV检查」卡死的元凶。所以这里用：
      * 面按 Umin 排序后依次处理，只保留 umax >= 当前 umin 的「活跃面」，
        U 向不相交的面根本不会进入候选；
      * 活跃面按自己的 V 区间挂到一棵线段树上（区间分解存储，每个面只存
        O(log K) 个节点，插入与删除都是 O(log K)）；
      * 查询一个面时只取 V 区间与它相交的活跃面，再做精确的 U/V 相交判定
        和三角形 SAT。
    复杂度 O(n log K + k)，k 为包围盒真正相交的面对数——竖条式 UV 布局
    （面横跨整个 U、只占一条窄 V 带）和方格式布局都快。
    判定口径：共边/共点不算，退化面算异常。
    items 元素格式：(umin, umax, vmin, vmax, tris, face_index)。
    """
    import heapq

    n = len(items)
    if n < 2:
        return
    # --- V 方向单元划分 ---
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

    # --- 线段树：区间分解存储（迭代布局，节点 p 的孩子是 2p / 2p+1）---
    tree = [None] * (base * 2)

    def seg_nodes(c0, c1):
        """区间 [c0,c1] 的 canonical 分解，返回节点下标列表（O(log K) 个）。"""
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
        """收集 V 区间与 [d0,d1] 相交的已挂载面。

        挂在节点 p 上的面覆盖整个 [lo,hi]，所以只要这个节点与查询区间相交，
        里面的面就一定与查询区间相交——部分覆盖的节点也要收。
        """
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

    # --- U 方向扫描线 ---
    order = sorted(range(n), key=lambda i: items[i][0])
    expiring = []          # (umax, idx) 最小堆
    stamp = [0] * n        # 本轮去重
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
        # 过期：umax < 当前 umin 的面，之后不可能再与任何面 U 相交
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
            if ib[0] > umax_i:                     # U 不相交
                continue
            if ib[2] > ia[3] or ib[3] < ia[2]:     # V 不相交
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
    """返回单个 mesh 第二套 UV 中发生重叠或退化的面索引集合（det_uv2_overlap 同口径）。

    返回 (checked, bad_faces)：checked=False 表示无 UV2 或无 UV 面；bad_faces 为面索引 set。
    共边/共点不算，退化面算异常——与 det_uv2_overlap 完全一致，供面级孤立与计数共用。

    ctx 非空时复用批量检查的 UV 缓存，避免重复读取。

    """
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
    """只退出本工具创建、仍存在的视口隔离，不显示用户预先隐藏的内容。"""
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
    """打开 Maya 自带的名称空间编辑器（Display/Window 里的 Namespace Editor）。"""
    mel.eval("namespaceEditor()")


def tool_color_set_editor():
    """打开 Maya 自带的颜色集编辑器（Color Set Editor）。"""
    mel.eval("colorSetEditor()")


def tool_file_path_editor():
    """打开 Maya 自带的文件路径编辑器（File Path Editor），管理/重定向贴图等外部路径。"""
    mel.eval("filePathEditorWin()")


def tool_delete_attribute():
    """打开 Maya 自带的删除属性窗口，空数组表示自动用当前选择。"""
    mel.eval("dynDeleteAttrWin({})")


# 硬边显示切换状态：下一次点击将切换到的模式 "color"=硬边（颜色） / "soft"=Maya 虚实线
_HARD_EDGE_NEXT = "color"


def _hard_edge_label():
    """按钮文字表示「下一次点击将切换到的模式」，与顶点法线按钮的动作式标签一致。"""
    return (u"硬边（虚实线）" if _HARD_EDGE_NEXT == "soft" else u"硬边（颜色）")


def _selected_mesh_shapes():
    """取当前选中的网格 shape（含选中 transform 时展开其 mesh 子节点）。"""
    shapes = cmds.ls(type="mesh", long=True, selection=True)
    if not shapes:
        try:
            sel = cmds.ls(selection=True, long=True) or []
            shapes = cmds.listRelatives(sel, shapes=True, type="mesh", fullPath=True) or []
        except Exception:
            shapes = []
    return shapes


def _he_flag(shapes, flag):
    """任一选中网格的指定 polyOptions 显示开关为开即返回 True。"""
    for sh in shapes:
        try:
            val = cmds.polyOptions(sh, query=True, **{flag: True})
            if val and val[0]:
                return True
        except Exception:
            pass
    return False


def tool_toggle_hard_edge_display():
    """同一按钮在「硬边（颜色）」与 Maya 自带「虚实线（Soft/Hard Edges）」间来回切换。

    颜色：  polyOptions(hardEdgeColor=True, activeObjects=True)
    虚实线：polyOptions(softEdge=True, activeObjects=True)
    每次点击按选中网格当前显示状态决定下一个模式（无选中时沿用上次状态）；
    返回新的按钮 label。
    """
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


# 顶点法线显示状态 + 常用工具按钮控件名（用于 toggle 后刷新按钮文字）
_VERTEX_NORMALS_SHOWN = False
TOOL_BUTTONS = {}


def _vn_query(shapes):
    """回读顶点法线显示状态：任一网格显示即为开（对齐 Maya 菜单口径）。"""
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
    """切换顶点法线显示（等价 Maya Display > Polygons > Vertex Normals）。

    注意：cmds.toggle(normal=True) 是「面法线」开关，显示的是面法线不是
    顶点法线，所以这里用 polyOptions(displayNormal, point) 按选中网格
    逐个切换（与 Maya 官方 buildDisplayMenu.mel 一致）；无选中网格
    时回退到全局 toggle(normal=True) 兜底，避免点了没反应。
    翻转后回读真实状态，返回新的按钮 label。
    """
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
        # 无选中网格：全局兜底（沿用旧口径，至少能让视图有反应）
        try:
            cmds.toggle(normal=True)
            _VERTEX_NORMALS_SHOWN = bool(cmds.toggle(query=True, normal=True))
        except Exception:
            _VERTEX_NORMALS_SHOWN = False
    return (u"隐藏顶点法线" if _VERTEX_NORMALS_SHOWN else u"显示顶点法线")


# 等价 Maya Hypershade「编辑 > 删除未使用节点」按钮。
# Maya 无同名 Python 命令，菜单项内部调用 MEL 全局过程 MLdeleteUnused()
# （scripts/others/MLdeleteUnused.mel，返回删除节点数，不弹确认框）。
def tool_delete_unused_nodes():
    """删除场景中未使用的渲染节点：等价 Hypershade 编辑 > 删除未使用节点。
    undo 包裹可撤销；结果在脚本编辑器提示，异常安全不外抛。
    """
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
    """重置摄像机：把视图里的摄像机还原到它最初（home）的位置。

    Maya 官方口径：viewSet(cam, home=True) 执行摄像机的 home 命令，
    把 persp/top/front/side 等默认摄像机精确还原到新建场景时的默认变换
    （已实测：打乱后 home 能精确回到 persp(28,21,28)、top(0,1000.1,0) 等）。

    取摄像机优先级：
      1) 当前有焦点的 modelPanel 的摄像机；
      2) 所有 modelPanel 的摄像机（去重）；
      3) 取不到面板时回退到场景内默认摄像机（persp/top/front/side…）。
    viewSet 对整台视图生效、可撤销；headless 下无面板也不报错。
    """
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
            # 默认视图摄像机优先；没有默认标记时退回全部摄像机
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


# 常用工具清单：2 列按钮，label 与回调一一对应
TOOLS = [
    (u"名称空间编辑器", tool_namespace_editor),
    (u"颜色集编辑器",   tool_color_set_editor),
    (u"文件路径编辑器", tool_file_path_editor),
    (u"删除属性",       tool_delete_attribute),
    (u"硬边（颜色）",    tool_toggle_hard_edge_display),
    (u"显示顶点法线",    tool_toggle_vertex_normals),
]

# 返回 label 的工具（toggle 类）在执行后据此刷新按钮文字
TOOL_LABEL_FUNCS = set([tool_toggle_vertex_normals, tool_toggle_hard_edge_display])


def _tool_label_for(func, default_label):
    """构建按钮时取 toggle 类工具的当前文字；普通工具返回默认 label。"""
    if func is tool_toggle_vertex_normals:
        return (u"隐藏顶点法线" if _VERTEX_NORMALS_SHOWN else u"显示顶点法线")
    if func is tool_toggle_hard_edge_display:
        return _hard_edge_label()
    return default_label


def _run_tool(index):
    """执行常用工具按钮；异常安全（Py2 中文异常不二次崩溃）。
    toggle 类工具返回新 label 时同步刷新按钮文字与全局状态。"""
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
    """执行孤立类独立按钮（face=孤立叠加面 / uv2=孤立2U重叠）；异常安全。"""
    label, func = ((u"孤立叠加面", act_isolate_overlap) if kind == "face"
                   else (u"孤立2U重叠", act_isolate_uv2_overlap))
    try:
        msg = func()
        if msg:
            cmds.warning(msg)
    except Exception as exc:
        cmds.warning(u"孤立执行失败[%s]:%s" % (label, _safe_text(exc)[:40]))


def _run_restore():
    """执行「恢复显示」按钮（孤立操作的逆操作）；异常安全。"""
    try:
        msg = act_restore_visible()
        if msg:
            cmds.warning(msg)
    except Exception as exc:
        cmds.warning(u"恢复显示失败:%s" % _safe_text(exc)[:40])


# 每项多带一个 group 字段，分组靠字段而不是 ITEMS 的魔法下标。
# group: uv=UV分区 / mesh=模型网格 / coord=坐标变换 / mat=材质
# 「UV检查」跑 group=="uv"，「检查模型」跑其余。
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
    # 坐标分组只保留「冻结变化」——它已完整覆盖平移/旋转/缩放；
    # 「Y轴朝上」「当前缩放」与它重复，不另设检测项。
    ("origin_zero",  u"冻结变化",  "check",  det_origin,         "coord"),
    ("unused_shader", u"未用材质球", "check", det_unused_shader, "mat"),
    ("mat_texture",  u"材质贴图",  "check",  det_mat_texture,   "mat"),
    ("mat_type",     u"材质类型",  "check",  det_mat_type,       "mat"),
    ("axis_rotate",  u"模型轴属性", "axis",   det_axis_pivot,     "coord"),
]

# 需要接收 UV 上下文缓存的检测项（其余检测项仍走 func(meshes)）
CTX_KEYS = set(["uv_fill", "uv3_density", "uv2_flip", "uv2_out",
                "uv2_overlap", "uv_gap", "unity_verts"])


def _items_of_group(group):
    """按 group 字段取出检测项（保持 ITEMS 里的定义顺序）。"""
    return [e for e in ITEMS if e[4] == group]


def _display_text(key, kind, level, text):
    """判断类只显示 正常/需调整；信息类与操作项保留原文本；info 保留提示。"""
    if key in VALUE_KEYS or level == "info":
        return text
    if key == "mat_texture":
        # 材质贴图单独用节点链接口径描述：无贴图链接 → 无链接节点；有 → 有节点链接
        return u"无链接节点" if level == "ok" else u"有节点链接"
    return u"正常" if level == "ok" else u"需调整"


_JOB = None
_RESULTS = {}
_STATUS = {}
_REPORT = WINDOW + "_report"
_ENTRIES = dict((e[0], e) for e in ITEMS)
# 计数可相加的检测按模型分片；依赖全场景、单选或多选语义的检测保持整批。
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
    """标记 UV间距 结果已过期：只改提示文字，不跑检测。

    切分辨率/改阈值时不自动重跑检测——间距计算是 UV 检查里
    最重的一项（岛对 × 边对的纯 Python 双循环），每改一次控件就卡一次。
    只更新状态，结果框提示「需点UV检查重算」，实际数据由顶部按钮触发。

    """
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
    """项目预设只记录有界的贴图尺寸和像素阈值。"""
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
    """贴图分辨率下拉回调：只更新换算基准；不跑检测（见 _gap_mark_stale）。"""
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
    """阈值浮点框回调：记录用户设定的阈值像素；不跑检测（见 _gap_mark_stale）。"""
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
    """刷新模型轴属性三行数值框：选中物体轴心（pivot）的世界坐标，两位小数。
    未选物体或读取失败 → 三个框都显示 —。纯显示，不修改任何属性。
    """
    level, vals = det_axis_pivot()
    if vals is None:
        texts = [u"—", u"—", u"—"]
        color = COLORS["info"]
    else:
        texts = [u"%.2f" % vals[0], u"%.2f" % vals[1], u"%.2f" % vals[2]]
        # 三个值全为 0（轴心已归零）→ 绿；只要有一个非 0 → 红。
        # EPS 容忍浮点误差（如 1e-12 视作 0）。
        all_zero = all(abs(float(v)) < 1e-6 for v in vals)
        color = COLORS["ok"] if all_zero else COLORS["bad"]
    for axis, txt in zip(("x", "y", "z"), texts):
        cmds.textField(AXIS_FIELDS[axis], edit=True, text=txt, backgroundColor=color)


    if vals is not None and not all_zero:
        _hit(_selected_transform())
        return "bad", u", ".join(texts)
    return ("info" if vals is None else "ok"), u", ".join(texts)


def _run_uv():
    """只跑 UV 分区 8 项（1U填充率 / 团结顶点 / 3U精度 / UV通道量 / 2U反转 / 2U溢出 / 2U重叠 / UV间距）。"""
    _run_group(True)


def _run_all():
    """检查模型：按用户要求不含 UV 项，跑模型网格 + 坐标 + 材质 + 轴显示。"""
    _run_group(False)


def _clear():
    """清空全部结果框。

    结果框（含法线结果框、便携指令框）一并清空。
    防护面板显示的是状态而不是检查结果，这里重新回读状态而不是抹成空白。

    """
    _reset_results()
    _system_result(u"—", "info")
    try:
        _virus_refresh()
    except Exception:
        pass


def _system_result(text, color="info"):
    """便携指令结果框显示（复用 COLORS 配色）。"""
    field = SYSTEM_FIELDS.get("result")
    if field and cmds.textField(field, exists=True):
        cmds.textField(field, edit=True, text=text,
                       backgroundColor=COLORS.get(color, COLORS["info"]))


# Maya 新建场景的默认单位（2018~2027 一致）：厘米 / 度 / 电影 24fps(film)
UNITS_DEFAULT = {"linear": "cm", "angle": "deg", "time": "film"}
_UNITS_RESET_ARMED = False      # 非默认单位已提示过，下一次点击执行重置


def _units_button_label():
    """单位按钮文字：默认检查态 / 待重置态。"""
    return u"重置默认单位" if _UNITS_RESET_ARMED else u"单位检查"


def _refresh_units_button():
    """同步单位按钮文字（首次排查 → 非默认时变成重置）。"""
    try:
        btn = SYSTEM_FIELDS.get("units_btn")
        if btn and cmds.button(btn, exists=True):
            cmds.button(btn, edit=True, label=_units_button_label())
    except Exception:
        pass


def _check_units(*_args):
    """单位检查：先排查是否为 Maya 默认单位；非默认时再次点击重置为默认。

    第一次点击只读取线性/角度/时间单位，不改场景：
      默认(cm / deg / film=24fps) → 显示绿色「默认单位」，按钮保持「单位检查」；
      非默认 → 显示黄色当前单位 +「再点一次重置」，按钮变为「重置默认单位」。
    再点一次即写回默认单位（updateAnimation=False，不改动已有动画曲线），
    按钮恢复「单位检查」。异常安全。
    """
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
            # 回读确认，避免个别版本写属性未生效却报成功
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
    """自动保存：先检查当前是否启用及间隔，已启用则显示状态（不改设置）；
    未启用则按 Maya 自动保存设置面板的标准配置开启：启用、不提示、限制备份 10 个、
    间隔 15 分钟（autoSave 的 interval 单位为秒，900 秒）、目标为项目目录。
    异常安全，不改场景。
    """
    try:
        enabled = bool(cmds.autoSave(query=True, enable=True))
        interval = float(cmds.autoSave(query=True, interval=True))
        # autoSave 的 interval 单位是秒，与设置面板的「间隔(分钟)」换算一致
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
    """每次点击都先按当前 Maya 设置实时解析自动保存路径，再跳转。

    不缓存、不写死任何本机路径：依次读 destination（项目 / 命名文件夹 /
    环境变量 MAYA_AUTOSAVE_FOLDER）与 destinationFolder，换电脑或改设置后
    都能打开那台机器实际生效的目录。
    """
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
        # 统一成系统原生分隔符（Windows 反斜杠），与资源管理器地址栏一致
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
            os.startfile(folder)     # Windows 兜底
        tag = (u"项目", u"命名文件夹", u"环境变量")[dest] if dest in (0, 1, 2) else u"Maya"
        _system_result(u"已打开(%s): %s" % (tag, folder), "ok")
        field = SYSTEM_FIELDS.get("result")
        if field and cmds.textField(field, exists=True):
            cmds.textField(field, edit=True, annotation=folder)
    except Exception as exc:
        _system_result(u"打开文件夹失败:%s" % _safe_text(exc)[:24], "bad")


def _clear_selected_attrs(*_args):
    """一键删除选中模型上的全部自定义属性（让 Maya「删除属性」窗口列表变空）。

    只删 userDefined=True 的动态属性，不动 translate/rotate/scale/outMesh
    等 Maya 内置属性；transform 与其 shape 一起清，锁定属性先解锁再删。
    整批包在 undoInfo 里，可 Ctrl+Z 一次撤销。
    """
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
    # 个别自定义属性（中文名 / 消息 / 复合等）删除时 Maya 会在脚本编辑器
    # 打印「无法解析命令参数列表」，即使 Python 层已捕获异常。这里临时
    # 静默脚本错误/警告输出，失败项只计入 skipped 提示，保持界面干净。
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
                # 复合属性的子属性随父属性一起删除，不单独处理
                try:
                    if cmds.attributeQuery(attr, node=node, listParent=True):
                        continue
                except Exception:
                    pass
                plug = node + "." + attr
                try:
                    # 用 -at 标志形式，避免 node.attr 字符串里含特殊字符时
                    # Maya 的 MEL 参数解析失败
                    cmds.deleteAttr(node, attribute=attr)
                    removed += 1
                except Exception:
                    try:
                        # 只对确实锁定的属性尝试解锁；message/复合属性不调 setAttr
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


# 仅清理没有后续用途的计算节点，保留所有场景管理、动画、绑定和材质节点。
_CLEAN_TYPES = frozenset(("unitConversion", "multiplyDivide", "plusMinusAverage",
                          "multDoubleLinear", "addDoubleLinear", "reverse", "clamp",
                          "condition", "blendColors", "setRange"))


def _single_path(name):
    paths = cmds.ls(name, long=True) or []
    if len(paths) != 1:
        raise ValueError(u"无法唯一识别节点")
    return paths[0]


def _cleanup_candidates():
    """以 UUID 和完整名称记录候选，无法确认归属的节点一律保留。"""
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
    """在模态预览中明确勾选，关闭窗口或无选择时不删除。"""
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
    """一键删除顶点颜色：清空选中网格上的全部颜色集（colorSet）。

    遍历每个选中 mesh 的所有颜色集逐个删除（含只有一个空颜色集名的残留），
    整批包在 undoInfo 里，Ctrl+Z 可一次撤销；模型与材质不受影响。
    """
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
                    # Maya 的 Python 标志是 delete（MEL 里写作 -delete）
                    cmds.polyColorSet(shape, delete=True, colorSet=cs)
                    hit += 1
                except Exception:
                    failed += 1
            # 删除后回读确认，残留未清的也计入失败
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
    """重命名分组结果框显示（复用 COLORS 配色）。"""
    field = RENAME_FIELDS.get("result")
    if field and cmds.textField(field, exists=True):
        cmds.textField(field, edit=True, text=text,
                       backgroundColor=COLORS.get(color, COLORS["info"]))


def _panel_ctrl(store, key, kind, default):
    """安全读取面板某个控件的值，控件缺失或查询失败返回 default。"""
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
    """安全读取重命名面板某个控件的值。"""
    return _panel_ctrl(RENAME_FIELDS, key, kind, default)


def _io_ctrl(key, kind, default):
    """安全读取快速导出面板某个控件的值。"""
    return _panel_ctrl(IO_FIELDS, key, kind, default)


def _io_result(text, color="info"):
    """快速导出分组结果框显示（复用 COLORS 配色）。"""
    field = IO_FIELDS.get("result")
    if field and cmds.textField(field, exists=True):
        cmds.textField(field, edit=True, text=text,
                       backgroundColor=COLORS.get(color, COLORS["info"]))


def _io_sync_name_editable(*_args):
    """「逐个模型」时禁用合并名称输入框；切换到「一并导出」才允许编辑。"""
    w = IO_FIELDS.get("name_txt")
    if not w or not cmds.textField(w, exists=True):
        return
    each = _io_ctrl("mode_each", "radioButton", True)
    try:
        cmds.textField(w, edit=True, editable=not bool(each))
    except Exception:
        pass


def _rename_text_error(text, check_first=True):
    """按 Maya 官方节点命名规则校验重命名文本；合法返回 None，非法返回 (简短原因, 完整说明)。

    官方规则（help.autodesk.com「非法节点名称疑难解答」/「更改一个或多个对象的名称」）：
    合法节点名以 a-z、A-Z 或下划线开头，其后仅允许 a-z、A-Z、下划线或数字；
    空格、中文及标点（含 - . # : | 等）均为非法字符，Maya 会将其转成 "_" 并报警告。
    check_first=False 用于后缀这类拼接在末尾的片段，只校验字符集不校验首字符。
    """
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
    """兼容旧调用：等价于 _rename_text_error(prefix, check_first=True)。"""
    return _rename_text_error(prefix, True)


def _confirm_rename(planned):
    """同一父级内的名称冲突在执行前拦截，避免 Maya 自动追加数字。"""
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
    """按「重命名」面板的设置批量重命名选中的模型。

    作用范围只限当前选中的模型 transform（有 mesh 形状），不改子级、
    不改形状节点、不扫描全场景；选中父与子时按层级从深到浅依次处理。
    名称组合顺序：基础名称(替换原名) → 删除前N位/删除后N位 → 前缀/后缀 → 编号。
    整批包在 undoInfo 里，Ctrl+Z 可一次撤销。
    """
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
    # 所有用户可输入的文本字段按 Maya 官方命名规则预检，任一非法即整体不执行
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
    # 父子同时选中时先改子级，避免父级改名后全路径失效
    targets.sort(key=lambda p: p.count("|"), reverse=True)

    # 先预生成并校验全部目标名称，避免「删除前/后 N 位」或非法编号导致部分改名后报错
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
    """默认导出目录：当前 Maya 项目根目录，取不到时回退 ~/Documents/maya。"""
    try:
        d = cmds.workspace(q=True, rootDirectory=True)
        if d and os.path.isdir(d):
            return d
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), "Documents", "maya")


def _io_choose_dir(*_args):
    """弹出目录选择框，设定 FBX 导出目录。"""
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
    """按「选中/全部」收集模型 transform（有有效 mesh 形状，父子同选只取顶层）。"""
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
    """确保 FBX 插件已加载。"""
    try:
        if not cmds.pluginInfo("fbxmaya", q=True, loaded=True):
            cmds.loadPlugin("fbxmaya", quiet=True)
        return bool(cmds.pluginInfo("fbxmaya", q=True, loaded=True))
    except Exception:
        return False


def _io_safe_filename(name):
    """保留中文和其他 Unicode 字母，避开 Windows 设备名。"""
    stem = u"".join(ch if ch.isalnum() or ch in u"_-" else u"_"
                    for ch in _to_unicode(name)) or u"model"
    if stem.upper() in (["CON", "PRN", "AUX", "NUL"] +
                        [prefix + str(i) for prefix in ("COM", "LPT") for i in range(1, 10)]):
        stem = u"_" + stem
    return stem


def _io_destination(folder, stem, used, policy):
    """批次内重名始终编号。磁盘同名按策略处理，只有用户确认后才允许替换。"""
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
    """同盘临时目录导出成功后发布，失败时保留已有文件。"""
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
            os.rename(temp, path)  # Windows 目标已存在时失败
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
    """按面板设置批量导出 FBX；使用 Maya 当前默认 FBX 导出设置，不改动导出器参数。

    范围：选中（默认）/ 全部；方式：逐个模型（命名跟随模型）/ 一并导出（命名自定义）。
    """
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
    """返回 Maya 用户目录（跨版本全局 scripts 所在），失败回退 ~/Documents/maya。"""
    try:
        app = cmds.internalVar(userAppDir=True)
        if app and os.path.isdir(app):
            return app
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), "Documents", "maya")


def _virus_paths():
    """返回 (app, scripts, guard, user_setup, sig, log, disabled) 七个路径。"""
    app = _virus_app_dir()
    scripts = os.path.join(app, "scripts")
    return (app, scripts,
            os.path.join(scripts, "MayaVirusGuard.py"),
            os.path.join(scripts, "userSetup.py"),
            os.path.join(scripts, "maya_virus_signatures.txt"),
            os.path.join(scripts, "MayaVirusGuard.log"),
            os.path.join(scripts, "MayaVirusGuard.py.disabled"))


def _virus_src_version(text):
    """从源码文本里取 VERSION = 'x.y'，取不到返回 None。Py2/Py3 通用。"""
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
    """'1.2' -> (1, 2)；无法解析返回 (0,)。"""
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
    """清掉可能优先于 .py 加载的旧 .pyc（Py2 同目录 pyc + Py3 __pycache__）。"""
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
    """解码内嵌 MayaVirusGuard 源码（zlib + base64，Py2/Py3 通用）。"""
    return zlib.decompress(base64.b64decode(VIRUS_GUARD_B64))


def _virus_write_guard(guard):
    """解码内嵌源码写出。已存在更新版本时不覆盖（防降级）。
    返回 (bytes, action, old_ver, new_ver)，action = written / newer。"""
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
    """签名清单不存在时写默认模板；已存在不覆盖（保留用户追加）。"""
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
    """返回要写进 userSetup.py 的引导块（纯文本，运行时构造，避免源码内三引号）。"""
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
    """userSetup.py 里是否存在【未注释的】import MayaVirusGuard。
    只看是否出现关键字会被注释行骗过，这里逐行跳过 # 开头的行。"""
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
    """从 userSetup 的字节内容里删掉我们的引导块，返回剩余字节（不写盘）。"""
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
    """引导块前置：coding 声明之后、用户代码之前。"""
    if not boot.endswith(b"\n"):
        boot = boot + b"\n"
    if not raw:
        return boot
    lines = raw.split(b"\n")
    if lines and lines[0].strip().startswith(b"# -*- coding"):
        return lines[0] + b"\n" + boot + b"\n".join(lines[1:])
    return boot + raw


def _virus_boot_is_first(raw):
    """引导是否已在最前面（只允许 coding 声明/注释/空白在它之前）。"""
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
    """改写 userSetup.py 前先留一份 .bak（只保留最近一次）。返回备份路径或 None。

    userSetup.py 是用户的全局启动脚本，_virus_strip_bootstrap 又是按行的启发式
    删除，误伤时没有退路，所以先留备份。

    """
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
    """确保引导位于 userSetup.py 最前面（coding 之后、用户代码之前）。
    病毒常把自身代码写在 userSetup 前部；引导放末尾会让病毒先执行，疫苗永远慢半拍。
    已有引导但位置靠后时自动前移。返回 added / moved / exists / created。"""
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
    """从 userSetup.py 移除引导块，保留其他内容。返回是否改动。"""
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
    """当前会话是否已 install。"""
    g = sys.modules.get("MayaVirusGuard")
    return bool(g and getattr(g, "_installed", False))


def _virus_status():
    """综合检测防护状态，返回 (installed, text, color, state)。
    state: none / disabled / partial / ready / active
    """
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
    """刷新注射按钮文字/配色与状态框。keep_text=True 时只刷按钮，保留验收报告。"""
    installed, status, color, state = _virus_status()
    btn = VIRUS_FIELDS.get("install_btn")
    if btn:
        try:
            cmds.button(btn, edit=True,
                        label=u"注射疫苗",  # 状态在绿框+按钮底色显示，按钮文字不带"·已接种"（长文字撑宽窗口）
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
    """取特征集合：优先用已加载 Guard（含外置清单），否则用内置镜像。

    共七组 —— 节点名 / 特征串 / 文件名 / 模式词 / 强特征 / 正则 / 前缀。

    """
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
    """只读扫描当前场景里的恶意 / 可疑脚本节点（不改场景、不写盘）。

    返回 (恶意, 可疑) 两个列表。
      恶意：节点名精确命中黑名单，或内嵌代码命中特征串 -> 会被自动清除。
      可疑：节点名命中模式词（virus/malware/trojan/...）-> 只提示不删除，
            避免误伤用户自己写的同名节点。

    """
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
    """注射疫苗：写源码 + 签名清单 + userSetup 引导 + 本会话 install() + 验收。"""
    try:
        app, scripts, guard, user_setup, sig, log, disabled = _virus_paths()
        # 同版本且本会话已生效、引导已前置时，不重复卸载/安装
        # （避免回调出现空窗，也避免 Script Editor 刷 uninstall/loaded）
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
        # 卸载残留的 .disabled 清掉，避免状态歧义
        try:
            if os.path.isfile(disabled):
                os.remove(disabled)
        except Exception:
            pass

        # 本会话立即加载 + 验收
        cbs, suspects, purged, note = 0, 0, 0, u"本次会话免疫中"
        try:
            if scripts not in sys.path:
                sys.path.insert(0, scripts)
            # 会话里已有其它版本时先摘回调再重新加载，避免重复注册
            old = sys.modules.pop("MayaVirusGuard", None)
            # 已卸载的残留模块不调 uninstall，避免多打一行无意义日志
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
    """卸载防护：停回调 + 移除引导 + 源码改名隔离（保留可恢复）+ 清 pyc。"""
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
    """仅体检：只读扫描场景与本机脚本，一个文件都不写（便携场景、看别人机器用）。"""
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
            # userSetup.py 只用强特征判定，别拿通用词去扫用户自己的初始化脚本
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
    """拖入即体检（只读，不改场景）。

    这一步只做只读扫描并提示，磁盘配置一概不动。
    真正清除必须由用户点「注射疫苗」触发（那里才调用 purge / delete）——
    拖一下文件就删场景里的节点属于破坏性默认行为，不能那样做。
    """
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
            # 同 B7，userSetup.py 只认强特征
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
    """在父 columnLayout 里建一行可拉伸的按钮。

    pairs: [(label, command), ...]；按钮等分宽度、间距 4px，随窗口左右拉伸。
    返回按钮控件名列表（供需要刷新文字的按钮保存引用）。

    """
    if not pairs:
        return []
    form = cmds.formLayout()
    # 必须设 width=1。Maya 的 button 若不设 width，会按 label 文字算一个
    # 最小宽度（"注射疫苗·已接种"这种长文字尤其大），把 formLayout 连同
    # columnLayout 一起撑宽，展开病毒防护分组时整个窗口被撑大且拖不回去。
    # formLayout 的 attachForm/attachPosition 会覆盖这个 1px，让按钮等分填充格子，
    # 过长文字自动省略，不会再撑宽窗口。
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
            # 右边界锁在 (i+1)/n 处（写成 i/n 会让第0个=0%，首个按钮被挤窄）
            ap.append((b, "right", 2, (i + 1) * 100 // n))
    cmds.formLayout(form, edit=True, attachForm=af, attachPosition=ap)
    cmds.setParent("..")
    return btns




def _virus_section(title):
    """病毒防护分组：注射/体检/卸载 三按钮 + 多行报告，默认折叠。"""
    VIRUS_FIELDS.clear()
    cmds.frameLayout(label=title, collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4,
                     collapseCommand=lambda *_: _virus_refresh())
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    installed0, status0, color0, state0 = _virus_status()
    btns = _ui_btn_row([
        (u"注射疫苗", _virus_install),  # 状态在绿框+底色显示，按钮保持短文字避免撑宽
        (u"仅体检", _virus_scan),
        (u"卸载", _virus_uninstall)])
    VIRUS_FIELDS["install_btn"] = btns[0]
    # width=1 让 adjustableColumn 拉伸填满，避免 scrollField/text 的
    # 自然文字宽度撑宽列（展开病毒防护时窗口被撑大且拖不回去的根因之一）。
    try:
        VIRUS_FIELDS["result"] = cmds.scrollField(
            editable=False, wordWrap=True, text=status0, height=36, width=1,
            backgroundColor=COLORS.get(color0, COLORS["info"]))
    except Exception:
        VIRUS_FIELDS["result"] = cmds.scrollField(
            editable=False, wordWrap=True, text=status0, height=36, width=1)
    # 拆两行短文本（长文本在窄列里会被截断，且是右列潜在撑宽源）
    cmds.text(label=u"注射后本插件可删除", align="left", width=1,
              font="smallPlainLabelFont")
    cmds.text(label=u"2018~2027 全版本生效", align="left", width=1,
              font="smallPlainLabelFont")
    cmds.setParent("..")
    cmds.setParent("..")


def _sys_reset_camera(*_args):
    """便携指令里的重置摄像机：执行后把结果同步到分组结果框。"""
    try:
        msg = tool_reset_camera()
        _system_result(msg, "ok" if u"已重置" in msg else "warn")
    except Exception as exc:
        _system_result(u"重置摄像机失败:%s" % _safe_text(exc)[:24], "bad")


def _sys_delete_unused_shaders(*_args):
    """便携指令里的删除未使用材质球：执行后把结果同步到分组结果框。"""
    try:
        msg = tool_delete_unused_nodes()
        ok = (u"已删除" in msg) or (u"没有需要删除" in msg)
        _system_result(msg, "ok" if ok else "warn")
    except Exception as exc:
        _system_result(u"删除未使用材质球失败:%s" % _safe_text(exc)[:24], "bad")


def _system_section(title):
    """便携指令分组：检查/设置按钮 + 结果框，默认折叠。"""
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
    """「批量 > 重命名」子菜单内容：参考「重命名对象」面板，去掉选取范围，只改选中模型。"""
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
    """「批量 > 快速导出」子菜单内容：一键批量导出 FBX。"""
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
    """批量大菜单：内含「重命名」「快速导出」两个折叠子菜单，整体默认折叠。"""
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
    """检测分组：一个 frameLayout，内含各检测项行；extra_button 为可选的
    (label, command) 元组，或若干个这样的元组组成的列表。

    孤立2U重叠/孤立叠加面分别并入 UV/模型网格分组，不单独开 frame。
    extra_button 支持传列表，便于孤立按钮旁并列「恢复显示」按钮。
    额外按钮每两个一行左右并排，节省上下空间。
    gap_control=True 时在 UV 分组插入「间距像素」下拉，切换即时换算。"""
    cmds.frameLayout(label=title, collapsable=True, collapse=False, marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=2)
    for key, label, kind, func, _grp in items:
        if kind == "axis":
            # 模型轴属性：标题按钮 + X/Y/Z 三组并排一排（原三行改一排省垂直空间）
            cmds.button(label=label, width=64, align="left",
                        command=lambda x: _run_item("axis_rotate"))
            # 3 个 X/Y/Z 格子用 formLayout 百分比三等分。
            # 用 rowLayout(3列, adjustableColumn=3) 会让第 3 列吃掉全部多余宽度，
            # 窗口拉宽后 Z 值框被拉成 X/Y 的三倍宽。
            # 每格锁 33/67 边界、随窗口等比缩放、三框始终等宽。
            axis_form = cmds.formLayout()
            axis_cells = []
            for axis in ("x", "y", "z"):
                # 每格内嵌 2 列（标签+值），adjustableColumn=2 让值框填满格子。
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
        # 分辨率下拉（换算基准）+ 阈值像素浮点框（唯一判定标准）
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
        # 阈值行：用户设定的最小 UV 间距（像素）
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
        # 额外按钮每两个一行左右并排；columnWidth2 必须恰好两个 int，
        # 否则 Maya2018 rowLayout 报 TypeError。
        for row_start in range(0, len(btns), 2):
            pair = btns[row_start:row_start + 2]
            _ui_btn_row(pair)
    cmds.setParent("..")
    cmds.setParent("..")


def _tool_section(title):
    """常用工具分组：2 列按钮，奇数时末行单列；每个按钮直接调用对应工具，无结果框。
    默认折叠，展开后功能不变。孤立叠加面/孤立2U重叠已移出本组。
    记录按钮名供 toggle 工具刷新文字；初始化时按 Maya 真实状态设「显示/隐藏顶点法线」。"""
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
    """集中清理全部 UI 控件引用字典，避免新增分组时漏 clear。"""
    for d in (RESULT_FIELDS, GAP_FIELDS, SYSTEM_FIELDS, VIRUS_FIELDS,
              AXIS_FIELDS, TOOL_BUTTONS, RENAME_FIELDS, IO_FIELDS):
        d.clear()


def build_ui():
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW)
    _STATUS.clear()
    _reset_results()
    _clear_all_fields()
    # 左右各自独立一列，一边折叠不影响另一边；两列各占 50% 随窗口等比缩放。
    # 顶部三按钮单独一个 form，attachPosition 33/67 三等分，随窗口等距。
    cmds.window(WINDOW, title=TITLE, widthHeight=(540, 820), sizeable=True, closeCommand=_reset_results)
    main = cmds.formLayout()

    # ---- 顶部按钮行：三等分等距 ----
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

    # ---- 左列：UV / 坐标 / 常用工具 / 便携指令 ----
    # 两列等比缩放（adjustableColumn=True）——固定列宽会导致两列铺不满窗口、
    # 右侧留白，观感更差。撑宽元凶是长按钮文字，已通过缩短按钮文字解决，
    # 无需牺牲布局。
    left_col = cmds.scrollLayout(childResizable=True, horizontalScrollBarThickness=0)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    _section(u"UV", _items_of_group("uv"), gap_control=True,
             extra_button=[(u"孤立2U重叠", lambda x: _run_isolate("uv2")),
                           (u"恢复显示",   lambda x: _run_restore())])
    _section(u"坐标", _items_of_group("coord"))
    _tool_section(u"常用工具")
    _system_section(u"便携指令")
    cmds.setParent("..")

    # ---- 右列：模型网格 / 材质 / 重命名 / 病毒防护 ----
    cmds.setParent(main)
    right_col = cmds.scrollLayout(childResizable=True, horizontalScrollBarThickness=0)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    _section(u"模型网格", _items_of_group("mesh"),
             extra_button=[(u"孤立叠加面", lambda x: _run_isolate("face")),
                           (u"恢复显示",   lambda x: _run_restore())])
    _section(u"材质", _items_of_group("mat"))  # 未用材质球/材质贴图/材质类型
    _batch_section(u"批量")  # 内含「重命名」「快速导出」两个子菜单
    _virus_section(u"病毒防护")  # 最末，默认折叠
    cmds.setParent("..")

    cmds.setParent(main)
    # 两列都用 attachPosition 对称锁 50%，中间间距 12px（左列右边界 -6 / 右列左边界 +6）。
    # 用 attachControl left + attachForm right 写右列会让右边距被吃掉、
    # 结果框贴到窗口边缘。
    # 两列高度独立：一边折叠只改自己这列，另一边不动。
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
    """常规版 shelf 按钮入口。窗口已开则前置/恢复，未开则重建。供 install 版调用。"""
    try:
        if cmds.window(WINDOW, exists=True):
            cmds.showWindow(WINDOW)   # 已存在则显示（Maya 会自动前置）
            return
    except Exception:
        pass
    build_ui()


def onMayaDroppedPythonFile(*args):
    # 只有 pyc 里记录的源码 mtime 与当前 .py 不一致时才提示。
    # 比较 pyc 文件自身 mtime 会误报——新生成的 pyc 永远较新，每次拖入都提示。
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
    # 插件晚于病毒进场，拖入这一刻先做一次应急清场
    try:
        _virus_emergency()
    except Exception:
        pass
