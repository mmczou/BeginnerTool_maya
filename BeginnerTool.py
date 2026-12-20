# -*- coding: utf-8 -*-
"""
BeginnerTool · 拖入即用
把本文件从资源管理器拖进 Maya 视口即可运行；关闭窗口后不残留、不留按钮。

说明：
  - 默认路径完全只读：不写文件、不改场景、不改 userSetup.py。
  - 唯一会写盘的入口是「病毒防护」分组里的「注射疫苗」按钮：它会把
    内嵌的 MayaVirusGuard v1.3 写到 Maya 的 userAppDir/scripts/，并在
    userSetup.py 顶部插入一段引导（改前自动备份 userSetup.py.bak）。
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
import os
import sys
import base64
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
TITLE = u"BeginnerTool"

COLORS = {
    "ok":   (0.72, 0.86, 0.72),
    "warn": (0.98, 0.88, 0.55),
    "bad":  (0.95, 0.70, 0.68),
    "info": (0.84, 0.84, 0.84),
}

# 信息类：保留数值显示，不做正常/需调整判定
# uv_gap 为数值显示（岛间/边界最小间距按贴图像素换算）
VALUE_KEYS = set(["uv_channels", "uv_fill", "uv3_density", "uv_gap",
                  "mat_type"])  # 材质类型显示实际类型名，红绿判定不变

# UV 分区由 ITEMS 每项的 group 字段（group=="uv"）决定，不另设集合，
# 避免新增检测项时漏改。

# UV 间距检查：显示岛↔岛 / 岛↔边界最小间隙，按当前贴图像素换算
UV_GAP_TEX_DEFAULT = 1024.0        # 下拉默认贴图分辨率
UV_GAP_TEX_OPTIONS = [256, 512, 1024, 2048, 4096]   # 像素下拉可选项
# 达标阈值「随分辨率给预设 + 可手动覆盖」。固定 4px 在 2048/4096 上明显低于
# 业界值（mip 每级减半，4px 的沟到 mip3 只剩 0.5px，远处必串色）。
# 依据（业界常用区间）：
#   Milarus UV Padding 词条：512→2~4px、1024→2~8px、2048+→4~16px
#   NOVEDGE C4D UV 打包：     2K→4~8px、4K→8~16px
#   nhance / 火星人：          1K→几个px、4K→8~16px；中文烘焙管线更高
#                             （SP Dilation 16~32px：1024→8~16、2048→16~32）
#   CraftPBR：按最低可用 mip 反推，所需基础像素 ≈ 2^mip × (该层 1~2 texel)
#   Unreal 官方论坛(lightmap)：至少 2~4px
# 取各来源的低~中值：1024 为 4px，2048/4096 收紧。
# 手动改阈值会自动关掉「跟随预设」，用户可按自己管线自由覆盖。
UV_GAP_PX_PRESETS = {256: 2.0, 512: 4.0, 1024: 4.0, 2048: 8.0, 4096: 16.0}
UV_GAP_PX_DEFAULT = 4.0            # 兜底阈值（预设表里没有的分辨率用这个）
UV_GAP_TEX_PX = UV_GAP_TEX_DEFAULT  # 当前下拉选中的贴图分辨率，回调更新
UV_GAP_PX_VALUE = UV_GAP_PX_PRESETS.get(int(UV_GAP_TEX_DEFAULT), UV_GAP_PX_DEFAULT)
UV_GAP_FOLLOW = True               # 阈值是否跟随分辨率预设
_GAP_SUPPRESS = False              # 程序化改控件时的静默标志

# 容差分级说明（四个数量级，各管各的，不要随手改）
#   1e-9  _EPS              UV 多边形/三角形面积下限。UV 空间是 0..1，1e-9
#                           已等价于「面积真的是 0」，用于剔除退化面。
#   1e-7  SAT / 有向面积     三角形重叠、正反面判定的面积阈值。必须比 1e-9 松
#                           一档，避开浮点噪声造成的假重叠 / 假翻转。
#   1e-5  UV 岛量化         共享 UV 顶点的合并精度（= 0.001 像素 @1024）。
#                           比像素细，不会把相邻像素的岛误合并。
#   4px   UV_GAP_PX_DEFAULT  岛间距达标阈值，以贴图像素计，固定不随分辨率变。

# 场景级项：整场景检查、不依赖当前选择；det_* 已统一接收 meshes（内部忽略）
# mat_type 允许直接选中材质球节点（此时没有选中的 mesh）；
# 否则会被引擎的"未选网格"短路，检测函数根本不会被调用。
SCENE_KEYS = set(["empty_obj", "unused_shader", "mat_type"])

RESULT_FIELDS = {}
GAP_FIELDS = {}   # UV间距像素下拉控件引用
SYSTEM_FIELDS = {}  # 系统属性分组（单位检查/自动保存）控件引用
OPT_FIELDS = {}   # 专业优化面板控件引用
# 病毒防护（内嵌 MayaVirusGuard v1.3 源码，base64 存；安装时解码写出）
# 特征镜像，供「仅体检」在 Guard 未加载时使用（Guard 加载后自动改用其含外置清单的特征）
# 随 Guard v1.3 同步扩展；新增模式层与强特征两组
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
)

VIRUS_SCAN_MARKS = (
    "fuckvirus", "leukocyte", "putiantongqing", "daxunhuan",
    "petri_dish", "sysytenas", "vaccine_gene", "breed_gene",
    "mayaworm", "maya_worm", "mayatrojan", "maya_trojan",
    "mayabackdoor", "maya_backdoor", "mayamalware", "maya_malware",
    "hellovirus", "virus_gene", "virusgene", "infect_gene",
    "maya_infection", "mayainfection",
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
)
VIRUS_FIELDS = {}
VIRUS_GUARD_B64 = (
    "IyAtKi0gY29kaW5nOiB1dGYtOCAtKi0KIiIiCk1heWFWaXJ1c0d1YXJkICB2MS4z"
    "Cj09PT09PT09PT09PT09PT09PT09Ck1heWEg55eF5q+S77yIZnVja1ZpcnVzIC8g"
    "YnJlZWRfZ2VuZSAvIHZhY2NpbmUgLyBNYXlhU2Nhbm5lciDlrrbml4/vvInoh6rl"
    "iqjpmLLmiqTjgIIKCnYxLjMg5Y+Y5pu0CiAgKiDmianlsZXlhoXnva7nibnlvoHv"
    "vJroioLngrnlkI0gLyDnibnlvoHkuLIgLyDohJrmnKzmlofku7blkI3lkITooaXk"
    "uIDmibnluILpnaLluLjop4Hlj5jnp40KICAqIOaWsOWinuOAjOaooeW8j+WxguOA"
    "je+8muiKgueCueWQjeWQqyB2aXJ1cy9tYWx3YXJlL3Ryb2phbi9iYWNrZG9vci93"
    "b3JtL2luZmVjdCDml7YKICAgIOWPquWIl+S4uuWPr+eWkeW5tuaPkOekuu+8jOS4"
    "jeiHquWKqOWIoOmZpCDigJTigJQg5LiN6K+v5Lyk55So5oi36Ieq5bex5YaZ55qE"
    "5ZCM5ZCN6IqC54K5CiAgKiB1c2VyU2V0dXAg5oSf5p+T5Yik5a6a5pS257Sn5Li6"
    "44CM5by654m55b6B44CN5riF5Y2V77ya5a6B5Y+v5ryP5Yik5Lmf5LiN6K+v5Lyk"
    "55So5oi35Yid5aeL5YyW6ISa5pysCiAgKiDlpJbpg6jnibnlvoHmuIXljZXmlrDl"
    "op4gcGF0dGVybjogLyBzdHJvbmc6IOS4pOexu+adoeebrgogICog5L+d55WZIHYx"
    "LjIg5YWo6YOo6KGM5Li6Cgp2MS4yIOWPmOabtAogICog54m55b6B5riF5Y2V5Y+v"
    "5aSW572u6L+95Yqg77yac2NyaXB0cy9tYXlhX3ZpcnVzX3NpZ25hdHVyZXMudHh0"
    "77yI5YaF572u54m55b6B5aeL57uI55Sf5pWI77yJCiAgKiDlhbPplK7liqjkvZzl"
    "hpnmjIHkuYXml6Xlv5fvvJpzY3JpcHRzL01heWFWaXJ1c0d1YXJkLmxvZ++8iOWP"
    "r+i/vea6r+aOpeenjSAvIOafpeadgOiusOW9le+8iQogICog5paw5aKeIGluZm8o"
    "KSDov5Tlm57nu5PmnoTljJbnirbmgIHvvJtzdGF0dXMoKSDmlofmnKzkv53mjIHl"
    "kJHlkI7lhbzlrrkKICAqIOS/ruWkjeiKgueCueWxnuaAp+ivu+WPluaXtueahCBQ"
    "eTIg57yW56CB6ZqQ5oKjCgrlronoo4XlkI7oh6rliqjnlJ/mlYgKICAqIOaJk+W8"
    "gOWcuuaZryAvIOWvvOWFpeaWh+S7tuWQjiAtPiDliKDpmaTmgbbmhI/ohJrmnKzo"
    "ioLngrnvvIzkv67lpI3ooqvmlLnlhpnnmoTmnKzmnLrohJrmnKwKICAqIOS/neWt"
    "mOWcuuaZr+S5i+WJjSAgICAgICAgICAtPiDlhYjmuIXlubLlh4Dlho3lhpnnm5jv"
    "vIzkv53or4HlrZjlh7rljrvnmoTmlofku7bkuI3luKbmr5IKICAqIE1heWEg5ZCv"
    "5Yqo5pe2ICAgICAgICAgICAtPiDoh6rmo4DkuIDmrKEKCuaJi+WKqOiwg+eUqAog"
    "IGltcG9ydCBNYXlhVmlydXNHdWFyZCBhcyBnCiAgZy5wdXJnZSgpICAgICAg5Y+q"
    "5riF5b2T5YmN5Zy65pmvCiAgZy5zY2FuX3NjZW5lKCkg5Y+q5p+l5LiN5YigCiAg"
    "Zy5oZWFsKCkgICAgICAg5Y+q5L+u5pys5py66ISa5pysCiAgZy5zdGF0dXMoKSAg"
    "ICAg55yL57uf6K6hCiAgZy5pbmZvKCkgICAgICAg57uT5p6E5YyW54q25oCB77yI"
    "ZGljdO+8iQogIGcudW5pbnN0YWxsKCkgIOWNuOi9veWbnuiwgwoK5YW85a65IE1h"
    "eWEgMjAxOCB+IDIwMjTvvIhQeXRob24gMi43IC8gMy5477yJCiIiIgoKZnJvbSBf"
    "X2Z1dHVyZV9fIGltcG9ydCBwcmludF9mdW5jdGlvbgoKaW1wb3J0IG9zCmltcG9y"
    "dCBzeXMKaW1wb3J0IHRpbWUKCnRyeToKICAgIGltcG9ydCBtYXlhLmNtZHMgYXMg"
    "Y21kcwogICAgZnJvbSBtYXlhIGltcG9ydCBPcGVuTWF5YSBhcyBvbQpleGNlcHQg"
    "SW1wb3J0RXJyb3I6CiAgICBjbWRzID0gTm9uZQogICAgb20gPSBOb25lCgpWRVJT"
    "SU9OID0gJzEuMycKVEFHID0gJ1tWaXJ1c0d1YXJkXScKCnRyeToKICAgIF9URVhU"
    "ID0gdW5pY29kZSAgICAgICAgICAjIFB5MgpleGNlcHQgTmFtZUVycm9yOgogICAg"
    "X1RFWFQgPSBzdHIgICAgICAgICAgICAgICMgUHkzCl9QWTIgPSBzeXMudmVyc2lv"
    "bl9pbmZvWzBdIDwgMwoKIyAtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
    "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tIOWGhee9rueJueW+gQoj"
    "IOi/meS4iee7hOaYryLlhZzlupUi77yM5rC46L+c55Sf5pWI77yb5aSW6YOo5riF"
    "5Y2V5Y+q5Zyo5a6D5Lus5LmL5LiK6L+95Yqg77yM5YaZ6ZSZ5LqG5Lmf5LiN5Lya"
    "6K6p6Ziy5oqk5aSx5pWI44CCCiMgLS0tIOiKgueCueWQjem7keWQjeWNle+8muey"
    "vuehruWRveS4reaJjeiHquWKqOWIoOmZpCAtLS0KQkFEX05PREVTID0gKAogICAg"
    "IyBmdWNrVmlydXMgLyBicmVlZCAvIHZhY2NpbmUg5a625peP77yI57uP5YW4IE1h"
    "eWEg55eF5q+S77yJCiAgICAnZnVja1ZpcnVzX2dlbmUnLCAnYnJlZWRfZ2VuZScs"
    "ICd2YWNjaW5lX2dlbmUnLAogICAgJ01heWFTY2FubmVyJywgJ01heWFTY2FubmVy"
    "Q0InLAogICAgIyDlkIzml4/luLjop4Hlj5jnp43vvIjoioLngrnlkI3vvIkKICAg"
    "ICd2aXJ1c19nZW5lJywgJ1ZpcnVzR2VuZScsICd2aXJ1c0dlbmUnLCAnaW5mZWN0"
    "X2dlbmUnLAogICAgJ01heWFWaXJ1cycsICdtYXlhVmlydXMnLCAnbWF5YV92aXJ1"
    "cycsICdNYXlhVmlydXNDQicsCiAgICAndmlydXNDQicsICd2aXJ1c0NhbGxiYWNr"
    "JywKICAgICdNYXlhVHJvamFuJywgJ21heWFUcm9qYW4nLCAnbWF5YV90cm9qYW4n"
    "LAogICAgJ01heWFXb3JtJywgJ21heWFXb3JtJywgJ21heWFfd29ybScsCiAgICAn"
    "TWF5YUJhY2tkb29yJywgJ21heWFCYWNrZG9vcicsICdtYXlhX2JhY2tkb29yJywK"
    "ICAgICdNYXlhTWFsd2FyZScsICdtYXlhTWFsd2FyZScsICdtYXlhX21hbHdhcmUn"
    "LAogICAgJ01heWFJbmZlY3Rpb24nLCAnbWF5YUluZmVjdGlvbicsICdtYXlhX2lu"
    "ZmVjdGlvbicsCiAgICAnaGVsbG9WaXJ1cycsICdIZWxsb1ZpcnVzJywgJ2hlbGxv"
    "dmlydXMnLAopCgojIC0tLSDnibnlvoHkuLLvvJrmr5Tlr7nohJrmnKzoioLngrnp"
    "h4zltYzlhaXnmoTku6PnoIHlhoXlrrkgLS0tCkJBRF9NQVJLUyA9ICgKICAgICMg"
    "ZnVja1ZpcnVzIOWutuaXj+eahOagh+W/l+aAp+Wtl+espuS4sgogICAgJ2Z1Y2t2"
    "aXJ1cycsICdsZXVrb2N5dGUnLCAncHV0aWFudG9uZ3FpbmcnLCAnZGF4dW5odWFu"
    "JywKICAgICdwZXRyaV9kaXNoJywgJ3N5c3l0ZW5hcycsICd2YWNjaW5lX2dlbmUn"
    "LCAnYnJlZWRfZ2VuZScsCiAgICAjIOWFtuWug+W4gumdouW4uOingeWPmOenjQog"
    "ICAgJ21heWF3b3JtJywgJ21heWFfd29ybScsICdtYXlhdHJvamFuJywgJ21heWFf"
    "dHJvamFuJywKICAgICdtYXlhYmFja2Rvb3InLCAnbWF5YV9iYWNrZG9vcicsICdt"
    "YXlhbWFsd2FyZScsICdtYXlhX21hbHdhcmUnLAogICAgJ2hlbGxvdmlydXMnLCAn"
    "dmlydXNfZ2VuZScsICd2aXJ1c2dlbmUnLCAnaW5mZWN0X2dlbmUnLAogICAgJ21h"
    "eWFfaW5mZWN0aW9uJywgJ21heWFpbmZlY3Rpb24nLAopCgojIC0tLSDohJrmnKzm"
    "lofku7blkI3pu5HlkI3ljZXvvJpzY3JpcHRzIOebruW9lemHjOWRveS4reWNs+ma"
    "lOemuyAtLS0KQkFEX0ZJTEVTID0gKAogICAgIyBmdWNrVmlydXMg5a625peP5pys"
    "5L2TCiAgICAnZnVja3ZpcnVzLnB5JywgJ2Z1Y2t2aXJ1cy5weWMnLCAndmFjY2lu"
    "ZS5weScsICd2YWNjaW5lLnB5YycsCiAgICAnYnJlZWRfZ2VuZS5weScsICdicmVl"
    "ZF9nZW5lLnB5YycsCiAgICAjIOWFtuWug+W4gumdouW4uOingeWPmOenjQogICAg"
    "J3ZpcnVzLnB5JywgJ3ZpcnVzLnB5YycsICdtYXlhX3ZpcnVzLnB5JywgJ21heWFf"
    "dmlydXMucHljJywKICAgICdtYXlhdmlydXMucHknLCAnbWF5YXZpcnVzLnB5Yycs"
    "ICdtYXlhdHJvamFuLnB5JywgJ21heWF0cm9qYW4ucHljJywKICAgICdtYXlhd29y"
    "bS5weScsICdtYXlhd29ybS5weWMnLCAnbWF5YV9iYWNrZG9vci5weScsICdtYXlh"
    "X2JhY2tkb29yLnB5YycsCiAgICAnbWF5YW1hbHdhcmUucHknLCAnbWF5YW1hbHdh"
    "cmUucHljJywgJ21heWFfbWFsd2FyZS5weScsICdtYXlhX21hbHdhcmUucHljJywK"
    "ICAgICdoZWxsb3ZpcnVzLnB5JywgJ2hlbGxvdmlydXMucHljJywgJ3ZpcnVzX2dl"
    "bmUucHknLCAndmlydXNfZ2VuZS5weWMnLAogICAgJ2luZmVjdF9nZW5lLnB5Jywg"
    "J2luZmVjdF9nZW5lLnB5YycsCiAgICAnbWF5YV9pbmZlY3Rpb24ucHknLCAnbWF5"
    "YV9pbmZlY3Rpb24ucHljJywKICAgICdtYXlhc2Nhbm5lci5weScsICdtYXlhc2Nh"
    "bm5lci5weWMnLAogICAgJ2xldWtvY3l0ZS5weScsICdwZXRyaV9kaXNoLnB5Jywg"
    "J2RheHVuaHVhbi5weScsICdwdXRpYW50b25ncWluZy5weScsCiAgICAnc3lzeXRl"
    "bmFzLnB5JywKKQoKIyAtLS0g5qih5byP5bGC77ya6IqC54K55ZCN5ZCr6L+Z5Lqb"
    "6K+N5Y2z5YiX5Li644CM5Y+v55aR44CN44CC5Y+q5oql5ZGK5LiN6Ieq5Yqo5Yig"
    "6ZmkIC0tLQojIOeUqOaIt+iHquW3seWGmeeahCB2aXJ1c0NoZWNrIC8gbWFsd2Fy"
    "ZVNjYW4g5LmL57G76IqC54K55LiN6K+l6KKr56iL5bqP55u05o6l5Yig5o6J77yb"
    "CiMg56Gu6K6k5piv55eF5q+S5ZCO77yM5oqK57K+56Gu6IqC54K55ZCN5Yqg6L+b"
    "5aSW572u5riF5Y2VIG5vZGU6IOWNs+WPr+iHquWKqOa4hemZpOOAggpCQURfUEFU"
    "VEVSTlMgPSAoJ3ZpcnVzJywgJ21hbHdhcmUnLCAndHJvamFuJywgJ2JhY2tkb29y"
    "JywgJ3dvcm0nLCAnaW5mZWN0JykKCiMgLS0tIOW8uueJueW+ge+8muWPquiupOi/"
    "meS6m+aJjeeulyB1c2VyU2V0dXAucHkg6KKr5oSf5p+TIC0tLQojIHVzZXJTZXR1"
    "cC5weSDmmK/nlKjmiLfoh6rlt7HnmoTlkK/liqjohJrmnKzvvIzlroHlj6/mvI/l"
    "iKTkuZ/kuI3og73or6/kvKTjgIIKQkFEX1NUUk9OR19NQVJLUyA9ICgKICAgICdm"
    "dWNrdmlydXMnLCAnbGV1a29jeXRlJywgJ3B1dGlhbnRvbmdxaW5nJywgJ2RheHVu"
    "aHVhbicsCiAgICAncGV0cmlfZGlzaCcsICdzeXN5dGVuYXMnLCAnYnJlZWRfZ2Vu"
    "ZScsICd2YWNjaW5lX2dlbmUnLAogICAgJ21heWF3b3JtJywgJ21heWFfd29ybScs"
    "ICdtYXlhdHJvamFuJywgJ21heWFfdHJvamFuJywKICAgICdtYXlhYmFja2Rvb3In"
    "LCAnbWF5YV9iYWNrZG9vcicsICdtYXlhbWFsd2FyZScsICdtYXlhX21hbHdhcmUn"
    "LAogICAgJ2hlbGxvdmlydXMnLCAndmlydXNfZ2VuZScsICdpbmZlY3RfZ2VuZScs"
    "ICdtYXlhX3ZpcnVzJywKKQoKU0lHX05BTUUgPSAnbWF5YV92aXJ1c19zaWduYXR1"
    "cmVzLnR4dCcKTE9HX05BTUUgPSAnTWF5YVZpcnVzR3VhcmQubG9nJwpMT0dfTElN"
    "SVQgPSAyMDAgKiAxMDI0ICAgICAjIOi2hei/hyAyMDBLQiDmu5rlrZjkuLogLm9s"
    "ZAoKQk9PVFNUUkFQID0gdSIiIiMgLSotIGNvZGluZzogdXRmLTggLSotCiMgTWF5"
    "YVZpcnVzR3VhcmQgYm9vdHN0cmFwIC0gZG8gbm90IGRlbGV0ZQp0cnk6CiAgICBp"
    "bXBvcnQgTWF5YVZpcnVzR3VhcmQKICAgIE1heWFWaXJ1c0d1YXJkLmluc3RhbGwo"
    "KQpleGNlcHQgRXhjZXB0aW9uIGFzIF9lOgogICAgcHJpbnQoJ1tWaXJ1c0d1YXJk"
    "XSBib290c3RyYXAgZmFpbGVkOiAlcycgJSBfZSkKIiIiCgpfaW5zdGFsbGVkID0g"
    "RmFsc2UKX2NhbGxiYWNrcyA9IFtdCl9zdGF0cyA9IHsncHVyZ2VkJzogMCwgJ2hl"
    "YWxlZCc6IDAsICdydW5zJzogMH0KX3NpZ19sb2FkZWQgPSBGYWxzZQoKCiMgLS0t"
    "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
    "LS0tLS0tLS0tLS0tLSDln7rnoYDlt6XlhbcKZGVmIF91KHgpOgogICAgIiIi5bC9"
    "5Yqb6L2s5oiQIHVuaWNvZGXvvJvku7vkvZXlvILluLjpg73kuI3mipvjgIIiIiIK"
    "ICAgIGlmIGlzaW5zdGFuY2UoeCwgX1RFWFQpOgogICAgICAgIHJldHVybiB4CiAg"
    "ICB0cnk6CiAgICAgICAgcmV0dXJuIHguZGVjb2RlKCd1dGYtOCcpCiAgICBleGNl"
    "cHQgRXhjZXB0aW9uOgogICAgICAgIHBhc3MKICAgIHRyeToKICAgICAgICByZXR1"
    "cm4geC5kZWNvZGUoJ2diaycsICdyZXBsYWNlJykKICAgIGV4Y2VwdCBFeGNlcHRp"
    "b246CiAgICAgICAgcGFzcwogICAgdHJ5OgogICAgICAgIHJldHVybiByZXByKHgp"
    "CiAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgIHJldHVybiB1Jz8nCgoKZGVm"
    "IHNheShtc2cpOgogICAgdHJ5OgogICAgICAgIGxpbmUgPSB1JyVzICVzJyAlIChU"
    "QUcsIF91KG1zZykpCiAgICAgICAgaWYgX1BZMjoKICAgICAgICAgICAgcHJpbnQo"
    "bGluZS5lbmNvZGUoJ3V0Zi04JykpCiAgICAgICAgZWxzZToKICAgICAgICAgICAg"
    "cHJpbnQobGluZSkKICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgcGFzcwoK"
    "CmRlZiBfYmFzZV9kaXIoKToKICAgICIiIumYsuaKpOiHqui6q+aJgOWcqOebruW9"
    "le+8iHNjcmlwdHPvvInvvJvlvILluLjml7blm57pgIAgdXNlckFwcERpci9zY3Jp"
    "cHRz44CCIiIiCiAgICB0cnk6CiAgICAgICAgZCA9IG9zLnBhdGguZGlybmFtZShv"
    "cy5wYXRoLmFic3BhdGgoX19maWxlX18pKQogICAgICAgIGlmIGQgYW5kIG9zLnBh"
    "dGguaXNkaXIoZCk6CiAgICAgICAgICAgIHJldHVybiBkCiAgICBleGNlcHQgRXhj"
    "ZXB0aW9uOgogICAgICAgIHBhc3MKICAgIHRyeToKICAgICAgICByZXR1cm4gb3Mu"
    "cGF0aC5qb2luKGNtZHMuaW50ZXJuYWxWYXIodXNlckFwcERpcj1UcnVlKSwgJ3Nj"
    "cmlwdHMnKQogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICByZXR1cm4gb3Mu"
    "cGF0aC5leHBhbmR1c2VyKCd+JykKCgpkZWYgc2lnX3BhdGgoKToKICAgIHJldHVy"
    "biBvcy5wYXRoLmpvaW4oX2Jhc2VfZGlyKCksIFNJR19OQU1FKQoKCmRlZiBsb2df"
    "cGF0aCgpOgogICAgcmV0dXJuIG9zLnBhdGguam9pbihfYmFzZV9kaXIoKSwgTE9H"
    "X05BTUUpCgoKZGVmIF9sb2codGV4dCk6CiAgICAiIiLov73liqDkuIDooYzmjIHk"
    "uYXml6Xlv5fvvJvlpLHotKXpnZnpu5jvvIjml6Xlv5fkuI3og73lvbHlk43kuLvm"
    "tYHnqIvvvInjgIIiIiIKICAgIHRyeToKICAgICAgICBwID0gbG9nX3BhdGgoKQog"
    "ICAgICAgIHRyeToKICAgICAgICAgICAgaWYgb3MucGF0aC5pc2ZpbGUocCkgYW5k"
    "IG9zLnBhdGguZ2V0c2l6ZShwKSA+IExPR19MSU1JVDoKICAgICAgICAgICAgICAg"
    "IHRyeToKICAgICAgICAgICAgICAgICAgICBvcy5yZW1vdmUocCArICcub2xkJykK"
    "ICAgICAgICAgICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgICAg"
    "ICAgICAgcGFzcwogICAgICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAg"
    "ICAgIG9zLnJlbmFtZShwLCBwICsgJy5vbGQnKQogICAgICAgICAgICAgICAgZXhj"
    "ZXB0IEV4Y2VwdGlvbjoKICAgICAgICAgICAgICAgICAgICBwYXNzCiAgICAgICAg"
    "ZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICAgICAgcGFzcwogICAgICAgIGxpbmUg"
    "PSB1JyVzICVzXG4nICUgKHRpbWUuc3RyZnRpbWUoJyVZLSVtLSVkICVIOiVNOiVT"
    "JyksIF91KHRleHQpKQogICAgICAgIGYgPSBvcGVuKHAsICdhYicpCiAgICAgICAg"
    "dHJ5OgogICAgICAgICAgICBmLndyaXRlKGxpbmUuZW5jb2RlKCd1dGYtOCcpKQog"
    "ICAgICAgIGZpbmFsbHk6CiAgICAgICAgICAgIGYuY2xvc2UoKQogICAgZXhjZXB0"
    "IEV4Y2VwdGlvbjoKICAgICAgICBwYXNzCgoKIyAtLS0tLS0tLS0tLS0tLS0tLS0t"
    "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tIOeJ"
    "ueW+gea4heWNlQpkZWYgbG9hZF9zaWduYXR1cmVzKGZvcmNlPUZhbHNlLCB2ZXJi"
    "b3NlPUZhbHNlKToKICAgICIiIuaKiuWklumDqOa4heWNlei/veWKoOi/m+WGhee9"
    "rueJueW+gembhuWQiOOAguW5guetie+8m+i/lOWbniAobm9kZSwgbWFyaywgZmls"
    "ZSkg5paw5aKe5pWw44CCIiIiCiAgICBnbG9iYWwgX3NpZ19sb2FkZWQsIEJBRF9O"
    "T0RFUywgQkFEX01BUktTLCBCQURfRklMRVMKICAgIGdsb2JhbCBCQURfUEFUVEVS"
    "TlMsIEJBRF9TVFJPTkdfTUFSS1MKICAgIGlmIF9zaWdfbG9hZGVkIGFuZCBub3Qg"
    "Zm9yY2U6CiAgICAgICAgcmV0dXJuICgwLCAwLCAwKQogICAgX3NpZ19sb2FkZWQg"
    "PSBUcnVlCgogICAgcCA9IHNpZ19wYXRoKCkKICAgIGlmIG5vdCBvcy5wYXRoLmlz"
    "ZmlsZShwKToKICAgICAgICByZXR1cm4gKDAsIDAsIDApCiAgICB0cnk6CiAgICAg"
    "ICAgZiA9IG9wZW4ocCwgJ3JiJykKICAgICAgICB0cnk6CiAgICAgICAgICAgIHJh"
    "dyA9IGYucmVhZCgpCiAgICAgICAgZmluYWxseToKICAgICAgICAgICAgZi5jbG9z"
    "ZSgpCiAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgIHJldHVybiAoMCwgMCwg"
    "MCkKCiAgICBub2RlcyA9IGxpc3QoQkFEX05PREVTKQogICAgbWFya3MgPSBsaXN0"
    "KEJBRF9NQVJLUykKICAgIGZpbGVzID0gbGlzdChCQURfRklMRVMpCiAgICBwYXR0"
    "ZXJucyA9IGxpc3QoQkFEX1BBVFRFUk5TKQogICAgc3Ryb25ncyA9IGxpc3QoQkFE"
    "X1NUUk9OR19NQVJLUykKICAgIGxvd19ub2RlcyA9IFt4Lmxvd2VyKCkgZm9yIHgg"
    "aW4gbm9kZXNdCiAgICBsb3dfbWFya3MgPSBbeC5sb3dlcigpIGZvciB4IGluIG1h"
    "cmtzXQogICAgbG93X2ZpbGVzID0gW3gubG93ZXIoKSBmb3IgeCBpbiBmaWxlc10K"
    "ICAgIGxvd19wYXR0ZXJucyA9IFt4Lmxvd2VyKCkgZm9yIHggaW4gcGF0dGVybnNd"
    "CiAgICBsb3dfc3Ryb25ncyA9IFt4Lmxvd2VyKCkgZm9yIHggaW4gc3Ryb25nc10K"
    "ICAgIGFkZCA9IFswLCAwLCAwLCAwLCAwXQoKICAgIGZvciBsaW5lIGluIHJhdy5z"
    "cGxpdChiJ1xuJyk6CiAgICAgICAgbGluZSA9IGxpbmUuc3RyaXAoKQogICAgICAg"
    "IGlmIG5vdCBsaW5lIG9yIGxpbmUuc3RhcnRzd2l0aChiJyMnKToKICAgICAgICAg"
    "ICAgY29udGludWUKICAgICAgICBpZiBiJzonIG5vdCBpbiBsaW5lOgogICAgICAg"
    "ICAgICBjb250aW51ZQogICAgICAgIGtpbmQsIHZhbCA9IGxpbmUuc3BsaXQoYic6"
    "JywgMSkKICAgICAgICBraW5kID0ga2luZC5zdHJpcCgpLmxvd2VyKCkKICAgICAg"
    "ICB2YWwgPSB2YWwuc3RyaXAoKQogICAgICAgIGlmIG5vdCB2YWw6CiAgICAgICAg"
    "ICAgIGNvbnRpbnVlCiAgICAgICAgdHJ5OgogICAgICAgICAgICB2ID0gdmFsLmRl"
    "Y29kZSgndXRmLTgnKQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAg"
    "ICAgIGNvbnRpbnVlCiAgICAgICAgbHYgPSB2Lmxvd2VyKCkKICAgICAgICBpZiBr"
    "aW5kID09IGInbm9kZSc6CiAgICAgICAgICAgIGlmIGx2IG5vdCBpbiBsb3dfbm9k"
    "ZXM6CiAgICAgICAgICAgICAgICBub2Rlcy5hcHBlbmQodikKICAgICAgICAgICAg"
    "ICAgIGxvd19ub2Rlcy5hcHBlbmQobHYpCiAgICAgICAgICAgICAgICBhZGRbMF0g"
    "Kz0gMQogICAgICAgIGVsaWYga2luZCA9PSBiJ21hcmsnOgogICAgICAgICAgICBp"
    "ZiBsdiBub3QgaW4gbG93X21hcmtzOgogICAgICAgICAgICAgICAgbWFya3MuYXBw"
    "ZW5kKHYpCiAgICAgICAgICAgICAgICBsb3dfbWFya3MuYXBwZW5kKGx2KQogICAg"
    "ICAgICAgICAgICAgYWRkWzFdICs9IDEKICAgICAgICBlbGlmIGtpbmQgPT0gYidm"
    "aWxlJzoKICAgICAgICAgICAgaWYgbHYgbm90IGluIGxvd19maWxlczoKICAgICAg"
    "ICAgICAgICAgIGZpbGVzLmFwcGVuZCh2KQogICAgICAgICAgICAgICAgbG93X2Zp"
    "bGVzLmFwcGVuZChsdikKICAgICAgICAgICAgICAgIGFkZFsyXSArPSAxCiAgICAg"
    "ICAgZWxpZiBraW5kID09IGIncGF0dGVybic6CiAgICAgICAgICAgIGlmIGx2IG5v"
    "dCBpbiBsb3dfcGF0dGVybnM6CiAgICAgICAgICAgICAgICBwYXR0ZXJucy5hcHBl"
    "bmQodikKICAgICAgICAgICAgICAgIGxvd19wYXR0ZXJucy5hcHBlbmQobHYpCiAg"
    "ICAgICAgICAgICAgICBhZGRbM10gKz0gMQogICAgICAgIGVsaWYga2luZCA9PSBi"
    "J3N0cm9uZyc6CiAgICAgICAgICAgIGlmIGx2IG5vdCBpbiBsb3dfc3Ryb25nczoK"
    "ICAgICAgICAgICAgICAgIHN0cm9uZ3MuYXBwZW5kKHYpCiAgICAgICAgICAgICAg"
    "ICBsb3dfc3Ryb25ncy5hcHBlbmQobHYpCiAgICAgICAgICAgICAgICBhZGRbNF0g"
    "Kz0gMQoKICAgIEJBRF9OT0RFUyA9IHR1cGxlKG5vZGVzKQogICAgQkFEX01BUktT"
    "ID0gdHVwbGUobWFya3MpCiAgICBCQURfRklMRVMgPSB0dXBsZShmaWxlcykKICAg"
    "IEJBRF9QQVRURVJOUyA9IHR1cGxlKHBhdHRlcm5zKQogICAgQkFEX1NUUk9OR19N"
    "QVJLUyA9IHR1cGxlKHN0cm9uZ3MpCiAgICBpZiB2ZXJib3NlIGFuZCBzdW0oYWRk"
    "KToKICAgICAgICBtc2cgPSAoJ3NpZ25hdHVyZXMgKyVkIG5vZGUgLyArJWQgbWFy"
    "ayAvICslZCBmaWxlIC8gJwogICAgICAgICAgICAgICAnKyVkIHBhdHRlcm4gLyAr"
    "JWQgc3Ryb25nJyAlIHR1cGxlKGFkZCkpCiAgICAgICAgc2F5KG1zZykKICAgICAg"
    "ICBfbG9nKG1zZykKICAgIHJldHVybiB0dXBsZShhZGQpCgoKIyAtLS0tLS0tLS0t"
    "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
    "LS0tLS0tIOWcuuaZr+a4heeQhgpkZWYgX25vZGVfaXNfYmFkKG5vZGUpOgogICAg"
    "IiIi6IqC54K55ZCN5ZG95Lit6buR5ZCN5Y2V77yM5oiW6IqC54K56YeM55qE5Luj"
    "56CB5ZCr55eF5q+S54m55b6B44CCIiIiCiAgICBpZiBub3Qgbm9kZToKICAgICAg"
    "ICByZXR1cm4gRmFsc2UKICAgIGxvd19uYW1lID0gbm9kZS5sb3dlcigpCiAgICBm"
    "b3IgYiBpbiBCQURfTk9ERVM6CiAgICAgICAgaWYgYi5sb3dlcigpID09IGxvd19u"
    "YW1lOgogICAgICAgICAgICByZXR1cm4gVHJ1ZQogICAgdHh0ID0gdScnCiAgICBm"
    "b3IgYXR0ciBpbiAoJ2JlZm9yZScsICdhZnRlcicsICdub3RlcycpOgogICAgICAg"
    "IHRyeToKICAgICAgICAgICAgdiA9IGNtZHMuZ2V0QXR0cihub2RlICsgJy4nICsg"
    "YXR0cikKICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICBjb250"
    "aW51ZQogICAgICAgIGlmIHY6CiAgICAgICAgICAgIHR4dCArPSBfdSh2KQogICAg"
    "aWYgbm90IHR4dDoKICAgICAgICByZXR1cm4gRmFsc2UKICAgIGxvdyA9IHR4dC5s"
    "b3dlcigpCiAgICBmb3IgbSBpbiBCQURfTUFSS1M6CiAgICAgICAgaWYgbSBpbiBs"
    "b3c6CiAgICAgICAgICAgIHJldHVybiBUcnVlCiAgICByZXR1cm4gRmFsc2UKCgpk"
    "ZWYgX25vZGVfbmFtZV9zdXNwaWNpb3VzKG5vZGUpOgogICAgIiIi6IqC54K55ZCN"
    "5ZG95Lit5qih5byP5bGC77yI5Y+q5oql5ZGK77yM5LiN6Ieq5Yqo5Yig6Zmk77yJ"
    "44CCCgogICAgdjEuM++8muaooeW8j+WxgueUqOS6juWFnOS9j+ayoeingei/h+ea"
    "hOWPmOenjeKAlOKAlOWQjeWtl+mHjOW4piB2aXJ1cy9tYWx3YXJlL3Ryb2phbi8K"
    "ICAgIGJhY2tkb29yL3dvcm0vaW5mZWN0IOeahOiEmuacrOiKgueCueS4gOW+i+WI"
    "l+S4uuWPr+eWke+8jOS9hue7neS4jeiHquWKqOWIoO+8mgogICAg55So5oi36Ieq"
    "5bex5YaZ55qEIHZpcnVzQ2hlY2sg5LmL57G76IqC54K55LiN6K+l6KKr56iL5bqP"
    "6K+v5p2A44CC56Gu6K6k5piv55eF5q+S5ZCO77yMCiAgICDmiornsr7noa7oioLn"
    "grnlkI3lhpnov5vlpJbnva7muIXljZUgbm9kZTog6KGM5Y2z5Y+v6L2s5YWl6Ieq"
    "5Yqo5riF6Zmk44CCCiAgICAiIiIKICAgIGlmIG5vdCBub2RlOgogICAgICAgIHJl"
    "dHVybiBGYWxzZQogICAgbG93ID0gbm9kZS5sb3dlcigpCiAgICBmb3IgcCBpbiBC"
    "QURfUEFUVEVSTlM6CiAgICAgICAgaWYgcCBpbiBsb3c6CiAgICAgICAgICAgIHJl"
    "dHVybiBUcnVlCiAgICByZXR1cm4gRmFsc2UKCgpkZWYgc2Nhbl9zdXNwZWN0cygp"
    "OgogICAgIiIi5Y+q5p+l5LiN5Yig77yM6L+U5Zue5ZG95Lit5qih5byP5bGC55qE"
    "5Y+v55aR6IqC54K55YiX6KGo44CCIiIiCiAgICBpZiBjbWRzIGlzIE5vbmU6CiAg"
    "ICAgICAgcmV0dXJuIFtdCiAgICBsb2FkX3NpZ25hdHVyZXMoKQogICAgb3V0ID0g"
    "W10KICAgIHRyeToKICAgICAgICBmb3IgbiBpbiAoY21kcy5scyh0eXBlPSdzY3Jp"
    "cHQnKSBvciBbXSk6CiAgICAgICAgICAgIGlmIF9ub2RlX2lzX2JhZChuKToKICAg"
    "ICAgICAgICAgICAgIGNvbnRpbnVlICAgICAgICAgICMg5bey57uP5piv56Gu6K6k"
    "55qE5oG25oSP6IqC54K577yM5LiN6YeN5aSN5oqlCiAgICAgICAgICAgIGlmIF9u"
    "b2RlX25hbWVfc3VzcGljaW91cyhuKToKICAgICAgICAgICAgICAgIG91dC5hcHBl"
    "bmQobikKICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgcGFzcwogICAgcmV0"
    "dXJuIG91dAoKCmRlZiBwdXJnZSh2ZXJib3NlPVRydWUpOgogICAgIiIi5Yig6Zmk"
    "5b2T5YmN5Zy65pmv6YeM55qE5oG25oSP6ISa5pys6IqC54K577yM6L+U5Zue6KKr"
    "5Yig6IqC54K55ZCN5YiX6KGo44CCIiIiCiAgICBpZiBjbWRzIGlzIE5vbmU6CiAg"
    "ICAgICAgcmV0dXJuIFtdCiAgICBsb2FkX3NpZ25hdHVyZXMoKQogICAgcmVtb3Zl"
    "ZCA9IFtdCiAgICBub2RlcyA9IFtdCiAgICB0cnk6CiAgICAgICAgbm9kZXMgPSBj"
    "bWRzLmxzKHR5cGU9J3NjcmlwdCcpIG9yIFtdCiAgICBleGNlcHQgRXhjZXB0aW9u"
    "OgogICAgICAgIG5vZGVzID0gW10KCiAgICAjIOm7keWQjeWNleiKgueCueWNs+S+"
    "v+S4jeaYryBzY3JpcHQg57G75Z6L77yI6KKr5pS55oiQ5Yir55qE57G75Z6L77yJ"
    "5Lmf6KaB54K55ZCN5qOA5p+lCiAgICBmb3IgbmFtZSBpbiBCQURfTk9ERVM6CiAg"
    "ICAgICAgdHJ5OgogICAgICAgICAgICBpZiBjbWRzLm9iakV4aXN0cyhuYW1lKToK"
    "ICAgICAgICAgICAgICAgIG5vZGVzLmFwcGVuZChuYW1lKQogICAgICAgIGV4Y2Vw"
    "dCBFeGNlcHRpb246CiAgICAgICAgICAgIHBhc3MKCiAgICBzZWVuID0gc2V0KCkK"
    "ICAgIGZvciBuIGluIG5vZGVzOgogICAgICAgIGlmIG4gaW4gc2VlbjoKICAgICAg"
    "ICAgICAgY29udGludWUKICAgICAgICBzZWVuLmFkZChuKQogICAgICAgIGlmIG5v"
    "dCBfbm9kZV9pc19iYWQobik6CiAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAg"
    "dHJ5OgogICAgICAgICAgICBjbWRzLmxvY2tOb2RlKG4sIGxvY2s9RmFsc2UsIGxv"
    "Y2tOYW1lPUZhbHNlKQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAg"
    "ICAgIHBhc3MKICAgICAgICB0cnk6CiAgICAgICAgICAgIGNtZHMuZGVsZXRlKG4p"
    "CiAgICAgICAgICAgIHJlbW92ZWQuYXBwZW5kKG4pCiAgICAgICAgZXhjZXB0IEV4"
    "Y2VwdGlvbiBhcyBlOgogICAgICAgICAgICBzYXkoJ2RlbGV0ZSBmYWlsZWQ6ICVz"
    "ICglcyknICUgKG4sIGUpKQoKICAgIGlmIHJlbW92ZWQ6CiAgICAgICAgX3N0YXRz"
    "WydwdXJnZWQnXSArPSBsZW4ocmVtb3ZlZCkKICAgICAgICBuYW1lcyA9IHUnLCAn"
    "LmpvaW4oW191KHgpIGZvciB4IGluIHJlbW92ZWRdKQogICAgICAgIGlmIHZlcmJv"
    "c2U6CiAgICAgICAgICAgIHNheSgncmVtb3ZlZCAlZCBtYWxpY2lvdXMgbm9kZShz"
    "KTogJXMnICUgKGxlbihyZW1vdmVkKSwgbmFtZXMpKQogICAgICAgIF9sb2coJ3B1"
    "cmdlOiByZW1vdmVkICVkIG5vZGUocyk6ICVzJyAlIChsZW4ocmVtb3ZlZCksIG5h"
    "bWVzKSkKICAgIHJldHVybiByZW1vdmVkCgoKZGVmIHNjYW5fc2NlbmUoKToKICAg"
    "ICIiIuWPquajgOafpeS4jeWIoOmZpO+8jOi/lOWbnuWPr+eWkeiKgueCueWIl+ih"
    "qOOAgiIiIgogICAgaWYgY21kcyBpcyBOb25lOgogICAgICAgIHJldHVybiBbXQog"
    "ICAgbG9hZF9zaWduYXR1cmVzKCkKICAgIG91dCA9IFtdCiAgICB0cnk6CiAgICAg"
    "ICAgZm9yIG4gaW4gKGNtZHMubHModHlwZT0nc2NyaXB0Jykgb3IgW10pOgogICAg"
    "ICAgICAgICBpZiBfbm9kZV9pc19iYWQobik6CiAgICAgICAgICAgICAgICBvdXQu"
    "YXBwZW5kKG4pCiAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgIHBhc3MKICAg"
    "IHJldHVybiBvdXQKCgojIC0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
    "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0g5pys5py65L+u5aSNCmRl"
    "ZiBfc2V0dXBfcGF0aHMoKToKICAgICIiIuWPr+iDveiiq+eXheavkuaUueWGmeea"
    "hCB1c2VyU2V0dXAucHkg6Lev5b6E44CCIiIiCiAgICBwYXRocyA9IFtdCiAgICB0"
    "cnk6CiAgICAgICAgYXBwID0gY21kcy5pbnRlcm5hbFZhcih1c2VyQXBwRGlyPVRy"
    "dWUpCiAgICAgICAgcGF0aHMuYXBwZW5kKG9zLnBhdGguam9pbihhcHAsICdzY3Jp"
    "cHRzJywgJ3VzZXJTZXR1cC5weScpKQogICAgICAgIHRyeToKICAgICAgICAgICAg"
    "dmVyID0gX3UoY21kcy5hYm91dCh2ZXJzaW9uPVRydWUpKQogICAgICAgICAgICBw"
    "YXRocy5hcHBlbmQob3MucGF0aC5qb2luKGFwcCwgdmVyLCAnc2NyaXB0cycsICd1"
    "c2VyU2V0dXAucHknKSkKICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAg"
    "ICAgICBwYXNzCiAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgIHBhc3MKICAg"
    "IHJldHVybiBwYXRocwoKCmRlZiBfaXNfaW5mZWN0ZWRfZmlsZShwYXRoKToKICAg"
    "ICIiIuWPquiupOW8uueJueW+ge+8mmhlYWwg5Lya5pS55YaZIHVzZXJTZXR1cO+8"
    "jOWugeWPr+a8j+WIpOS5n+S4jeiDveivr+S8pOeUqOaIt+iHquW3seeahOWIneWn"
    "i+WMluS7o+eggeOAgiIiIgogICAgdHJ5OgogICAgICAgIGYgPSBvcGVuKHBhdGgs"
    "ICdyYicpCiAgICAgICAgdHJ5OgogICAgICAgICAgICBkYXRhID0gZi5yZWFkKCkK"
    "ICAgICAgICBmaW5hbGx5OgogICAgICAgICAgICBmLmNsb3NlKCkKICAgIGV4Y2Vw"
    "dCBFeGNlcHRpb246CiAgICAgICAgcmV0dXJuIEZhbHNlCiAgICBsb3cgPSBkYXRh"
    "Lmxvd2VyKCkKICAgIGZvciBtIGluIEJBRF9TVFJPTkdfTUFSS1M6CiAgICAgICAg"
    "dHJ5OgogICAgICAgICAgICBpZiBtLmVuY29kZSgnYXNjaWknKSBpbiBsb3c6CiAg"
    "ICAgICAgICAgICAgICByZXR1cm4gVHJ1ZQogICAgICAgIGV4Y2VwdCBFeGNlcHRp"
    "b246CiAgICAgICAgICAgIGNvbnRpbnVlCiAgICByZXR1cm4gRmFsc2UKCgpkZWYg"
    "aGVhbCh2ZXJib3NlPVRydWUpOgogICAgIiIi5L+u5aSN6KKr55eF5q+S5pS55YaZ"
    "55qEIHVzZXJTZXR1cC5wee+8jOenu+i1sOeXheavkuacrOS9k+OAgui/lOWbnuS/"
    "ruWkjemhueWIl+ihqOOAgiIiIgogICAgaWYgY21kcyBpcyBOb25lOgogICAgICAg"
    "IHJldHVybiBbXQogICAgZml4ZWQgPSBbXQogICAgc3RhbXAgPSB0aW1lLnN0cmZ0"
    "aW1lKCclWSVtJWRfJUglTSVTJykKCiAgICAjIDEpIHVzZXJTZXR1cC5weQogICAg"
    "Zm9yIHAgaW4gX3NldHVwX3BhdGhzKCk6CiAgICAgICAgaWYgbm90IG9zLnBhdGgu"
    "ZXhpc3RzKHApOgogICAgICAgICAgICBjb250aW51ZQogICAgICAgIGlmIG5vdCBf"
    "aXNfaW5mZWN0ZWRfZmlsZShwKToKICAgICAgICAgICAgY29udGludWUKICAgICAg"
    "ICBiYWsgPSBwICsgJy52aXJ1c19iYWtfJyArIHN0YW1wCiAgICAgICAgdHJ5Ogog"
    "ICAgICAgICAgICBvcy5yZW5hbWUocCwgYmFrKQogICAgICAgIGV4Y2VwdCBFeGNl"
    "cHRpb246CiAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgIG9zLnJlbW92"
    "ZShwKQogICAgICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICAg"
    "ICAgcGFzcwogICAgICAgIHRyeToKICAgICAgICAgICAgZiA9IG9wZW4ocCwgJ3di"
    "JykKICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgZi53cml0ZShCT09U"
    "U1RSQVAuZW5jb2RlKCd1dGYtOCcpKQogICAgICAgICAgICBmaW5hbGx5OgogICAg"
    "ICAgICAgICAgICAgZi5jbG9zZSgpCiAgICAgICAgICAgIGZpeGVkLmFwcGVuZChw"
    "KQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMgZToKICAgICAgICAgICAgc2F5"
    "KCdyZXdyaXRlIGZhaWxlZDogJXMgKCVzKScgJSAocCwgZSkpCiAgICAgICAgaWYg"
    "dmVyYm9zZToKICAgICAgICAgICAgc2F5KCdyZXBhaXJlZCB1c2VyU2V0dXAucHk6"
    "ICVzJyAlIHApCiAgICAgICAgX2xvZygnaGVhbDogcmVwYWlyZWQgJXMgKGJhY2t1"
    "cCAlcyknICUgKHAsIGJhaykpCgogICAgIyAyKSDnl4Xmr5LmnKzkvZMKICAgIHRy"
    "eToKICAgICAgICBhcHAgPSBjbWRzLmludGVybmFsVmFyKHVzZXJBcHBEaXI9VHJ1"
    "ZSkKICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgYXBwID0gTm9uZQogICAg"
    "aWYgYXBwOgogICAgICAgIGdvb2QgPSBzZXQoW3gubG93ZXIoKSBmb3IgeCBpbiBC"
    "QURfRklMRVNdKQogICAgICAgIGRpcnMgPSBbb3MucGF0aC5qb2luKGFwcCwgJ3Nj"
    "cmlwdHMnKV0KICAgICAgICB0cnk6CiAgICAgICAgICAgIGRpcnMuYXBwZW5kKG9z"
    "LnBhdGguam9pbihhcHAsIF91KGNtZHMuYWJvdXQodmVyc2lvbj1UcnVlKSksICdz"
    "Y3JpcHRzJykpCiAgICAgICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICAgICAg"
    "cGFzcwogICAgICAgIGZvciBkIGluIGRpcnM6CiAgICAgICAgICAgIGlmIG5vdCBv"
    "cy5wYXRoLmlzZGlyKGQpOgogICAgICAgICAgICAgICAgY29udGludWUKICAgICAg"
    "ICAgICAgdHJ5OgogICAgICAgICAgICAgICAgbmFtZXMgPSBvcy5saXN0ZGlyKGQp"
    "CiAgICAgICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgICAgICBj"
    "b250aW51ZQogICAgICAgICAgICBmb3IgZm4gaW4gbmFtZXM6CiAgICAgICAgICAg"
    "ICAgICBpZiBmbi5sb3dlcigpIG5vdCBpbiBnb29kOgogICAgICAgICAgICAgICAg"
    "ICAgIGNvbnRpbnVlCiAgICAgICAgICAgICAgICBzcmMgPSBvcy5wYXRoLmpvaW4o"
    "ZCwgZm4pCiAgICAgICAgICAgICAgICBkc3QgPSBzcmMgKyAnLnZpcnVzX2JhaycK"
    "ICAgICAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgICAgICBpZiBvcy5w"
    "YXRoLmV4aXN0cyhkc3QpOgogICAgICAgICAgICAgICAgICAgICAgICBvcy5yZW1v"
    "dmUoZHN0KQogICAgICAgICAgICAgICAgICAgIG9zLnJlbmFtZShzcmMsIGRzdCkK"
    "ICAgICAgICAgICAgICAgICAgICBmaXhlZC5hcHBlbmQoc3JjKQogICAgICAgICAg"
    "ICAgICAgICAgIGlmIHZlcmJvc2U6CiAgICAgICAgICAgICAgICAgICAgICAgIHNh"
    "eSgncXVhcmFudGluZWQ6ICVzJyAlIHNyYykKICAgICAgICAgICAgICAgICAgICBf"
    "bG9nKCdoZWFsOiBxdWFyYW50aW5lZCAlcycgJSBzcmMpCiAgICAgICAgICAgICAg"
    "ICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICAgICAgICAgIHBhc3MKCiAg"
    "ICBpZiBmaXhlZDoKICAgICAgICBfc3RhdHNbJ2hlYWxlZCddICs9IGxlbihmaXhl"
    "ZCkKICAgIHJldHVybiBmaXhlZAoKCiMgLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
    "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLSDlm57osIMK"
    "ZGVmIF9vbl9hZnRlcl9vcGVuKGNsaWVudERhdGE9Tm9uZSk6CiAgICBfc3RhdHNb"
    "J3J1bnMnXSArPSAxCiAgICB0cnk6CiAgICAgICAgcmVtb3ZlZCA9IHB1cmdlKCkK"
    "ICAgICAgICBoZWFsKCkKICAgICAgICBpZiByZW1vdmVkOgogICAgICAgICAgICB0"
    "cnk6CiAgICAgICAgICAgICAgICBjbWRzLmZpbGUobW9kaWZpZWQ9RmFsc2UpCiAg"
    "ICAgICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgICAgICBwYXNz"
    "CiAgICBleGNlcHQgRXhjZXB0aW9uIGFzIGU6CiAgICAgICAgc2F5KCdhZnRlck9w"
    "ZW4gZXJyb3I6ICVzJyAlIGUpCgoKZGVmIF9vbl9iZWZvcmVfc2F2ZShjbGllbnRE"
    "YXRhPU5vbmUpOgogICAgX3N0YXRzWydydW5zJ10gKz0gMQogICAgdHJ5OgogICAg"
    "ICAgIHB1cmdlKCkKICAgICAgICBoZWFsKCkKICAgIGV4Y2VwdCBFeGNlcHRpb24g"
    "YXMgZToKICAgICAgICBzYXkoJ2JlZm9yZVNhdmUgZXJyb3I6ICVzJyAlIGUpCgoK"
    "ZGVmIF9vbl9hZnRlcl9pbXBvcnQoY2xpZW50RGF0YT1Ob25lKToKICAgIF9zdGF0"
    "c1sncnVucyddICs9IDEKICAgIHRyeToKICAgICAgICBwdXJnZSgpCiAgICAgICAg"
    "aGVhbCgpCiAgICBleGNlcHQgRXhjZXB0aW9uIGFzIGU6CiAgICAgICAgc2F5KCdh"
    "ZnRlckltcG9ydCBlcnJvcjogJXMnICUgZSkKCgojIC0tLS0tLS0tLS0tLS0tLS0t"
    "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0g"
    "5a6J6KOFCmRlZiBpbnN0YWxsKCk6CiAgICBnbG9iYWwgX2luc3RhbGxlZAogICAg"
    "aWYgX2luc3RhbGxlZDoKICAgICAgICByZXR1cm4gVHJ1ZQogICAgaWYgY21kcyBp"
    "cyBOb25lIG9yIG9tIGlzIE5vbmU6CiAgICAgICAgc2F5KCdub3QgaW5zaWRlIE1h"
    "eWEsIHNraXAnKQogICAgICAgIHJldHVybiBGYWxzZQogICAgdHJ5OgogICAgICAg"
    "IF9jYWxsYmFja3MuYXBwZW5kKAogICAgICAgICAgICBvbS5NU2NlbmVNZXNzYWdl"
    "LmFkZENhbGxiYWNrKG9tLk1TY2VuZU1lc3NhZ2Uua0FmdGVyT3BlbiwgX29uX2Fm"
    "dGVyX29wZW4pKQogICAgICAgIF9jYWxsYmFja3MuYXBwZW5kKAogICAgICAgICAg"
    "ICBvbS5NU2NlbmVNZXNzYWdlLmFkZENhbGxiYWNrKG9tLk1TY2VuZU1lc3NhZ2Uu"
    "a0JlZm9yZVNhdmUsIF9vbl9iZWZvcmVfc2F2ZSkpCiAgICAgICAgX2NhbGxiYWNr"
    "cy5hcHBlbmQoCiAgICAgICAgICAgIG9tLk1TY2VuZU1lc3NhZ2UuYWRkQ2FsbGJh"
    "Y2sob20uTVNjZW5lTWVzc2FnZS5rQWZ0ZXJJbXBvcnQsIF9vbl9hZnRlcl9pbXBv"
    "cnQpKQogICAgZXhjZXB0IEV4Y2VwdGlvbiBhcyBlOgogICAgICAgIHNheSgnaW5z"
    "dGFsbCBmYWlsZWQ6ICVzJyAlIGUpCiAgICAgICAgX2xvZygnaW5zdGFsbCBGQUlM"
    "RUQ6ICVzJyAlIGUpCiAgICAgICAgcmV0dXJuIEZhbHNlCgogICAgX2luc3RhbGxl"
    "ZCA9IFRydWUKICAgIHNheSgndiVzIGxvYWRlZCAtIHNjZW5lIGlzIG5vdyBwcm90"
    "ZWN0ZWQnICUgVkVSU0lPTikKCiAgICB0cnk6CiAgICAgICAgdmVyID0gX3UoY21k"
    "cy5hYm91dCh2ZXJzaW9uPVRydWUpKQogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAg"
    "ICAgICB2ZXIgPSB1Jz8nCiAgICBfbG9nKCdpbnN0YWxsOiB2JXMgfCBtYXlhICVz"
    "IHwgY2FsbGJhY2tzPSVkIHwgcGlkPSVkJyAlICgKICAgICAgICBWRVJTSU9OLCB2"
    "ZXIsIGxlbihfY2FsbGJhY2tzKSwgb3MuZ2V0cGlkKCkpKQoKICAgICMg5ZCv5Yqo"
    "6Ieq5qOACiAgICB0cnk6CiAgICAgICAgcHVyZ2UodmVyYm9zZT1GYWxzZSkKICAg"
    "ICAgICBoZWFsKHZlcmJvc2U9RmFsc2UpCiAgICBleGNlcHQgRXhjZXB0aW9uOgog"
    "ICAgICAgIHBhc3MKICAgIHJldHVybiBUcnVlCgoKZGVmIHVuaW5zdGFsbCgpOgog"
    "ICAgZ2xvYmFsIF9pbnN0YWxsZWQKICAgIGlmIG9tIGlzIE5vbmU6CiAgICAgICAg"
    "cmV0dXJuCiAgICBmb3IgY2lkIGluIF9jYWxsYmFja3M6CiAgICAgICAgdHJ5Ogog"
    "ICAgICAgICAgICBvbS5NU2NlbmVNZXNzYWdlLnJlbW92ZUNhbGxiYWNrKGNpZCkK"
    "ICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICBwYXNzCiAgICBk"
    "ZWwgX2NhbGxiYWNrc1s6XQogICAgX2luc3RhbGxlZCA9IEZhbHNlCiAgICBzYXko"
    "J3VuaW5zdGFsbGVkJykKICAgIF9sb2coJ3VuaW5zdGFsbDogY2FsbGJhY2tzIHJl"
    "bW92ZWQnKQoKCiMgLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0t"
    "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLSDnirbmgIEKZGVmIGluZm8oKToK"
    "ICAgICIiIui/lOWbnue7k+aehOWMlueKtuaAge+8iGRpY3TvvInvvIzkvpvlpJbp"
    "g6ggVUkg5YGa6aqM5pS244CCIiIiCiAgICByZXR1cm4gewogICAgICAgICd2ZXJz"
    "aW9uJzogVkVSU0lPTiwKICAgICAgICAnaW5zdGFsbGVkJzogYm9vbChfaW5zdGFs"
    "bGVkKSwKICAgICAgICAnY2FsbGJhY2tzJzogbGVuKF9jYWxsYmFja3MpLAogICAg"
    "ICAgICdwdXJnZWQnOiBfc3RhdHNbJ3B1cmdlZCddLAogICAgICAgICdoZWFsZWQn"
    "OiBfc3RhdHNbJ2hlYWxlZCddLAogICAgICAgICdydW5zJzogX3N0YXRzWydydW5z"
    "J10sCiAgICAgICAgJ3NpZ25hdHVyZV9maWxlJzogc2lnX3BhdGgoKSwKICAgICAg"
    "ICAnbG9nX2ZpbGUnOiBsb2dfcGF0aCgpLAogICAgICAgICdub2Rlcyc6IGxlbihC"
    "QURfTk9ERVMpLAogICAgICAgICdtYXJrcyc6IGxlbihCQURfTUFSS1MpLAogICAg"
    "ICAgICdmaWxlcyc6IGxlbihCQURfRklMRVMpLAogICAgICAgICdwYXR0ZXJucyc6"
    "IGxlbihCQURfUEFUVEVSTlMpLAogICAgICAgICdzdHJvbmcnOiBsZW4oQkFEX1NU"
    "Uk9OR19NQVJLUyksCiAgICB9CgoKZGVmIHN0YXR1cygpOgogICAgbXNnID0gJ3Yl"
    "cyB8IGNhbGxiYWNrcz0lZCB8IHB1cmdlZD0lZCB8IGhlYWxlZD0lZCB8IHJ1bnM9"
    "JWQnICUgKAogICAgICAgIFZFUlNJT04sIGxlbihfY2FsbGJhY2tzKSwgX3N0YXRz"
    "WydwdXJnZWQnXSwgX3N0YXRzWydoZWFsZWQnXSwgX3N0YXRzWydydW5zJ10pCiAg"
    "ICBzYXkobXNnKQogICAgcmV0dXJuIG1zZwo="
)
VIRUS_SIG_TEMPLATE = u"""# MayaVirusGuard 追加特征清单  v1.3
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


def _meshes():
    sel = cmds.ls(sl=True, long=True) or []
    out = []
    for n in sel:
        nt = cmds.nodeType(n)
        if nt == "transform":
            for s in (cmds.listRelatives(n, shapes=True, fullPath=True, ni=True) or []):
                if cmds.nodeType(s) == "mesh":
                    out.append(s)
        elif nt == "mesh":
            out.append(n)
    uniq = []
    for x in out:
        if x not in uniq:
            uniq.append(x)
    return uniq


def _meshes_of(nodes):
    """把给定节点列表(transform/mesh)转成 shape 列表，供法线传递取源模型。"""
    out = []
    for n in (nodes or []):
        if not cmds.objExists(n):
            continue
        nt = cmds.nodeType(n)
        if nt == "transform":
            for s in (cmds.listRelatives(n, shapes=True, fullPath=True, ni=True) or []):
                if cmds.nodeType(s) == "mesh" and s not in out:
                    out.append(s)
        elif nt == "mesh" and n not in out:
            out.append(n)
    return out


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
    sl = om.MSelectionList()
    sl.add(shape)
    dag = om.MDagPath()
    sl.getDagPath(0, dag)
    return om.MFnMesh(dag), dag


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
        for tri in _fan_tris(poly):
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
        # 括号里显示已有的全部通道名（逗号连接），无通道只显示数量
        parts.append(u"%d(%s)" % (cnt, u",".join(names)) if names else u"%d" % cnt)
    if not parts:
        return ("info", u"未选网格")
    return ("ok" if all_match else "bad", u", ".join(parts))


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
            for tri in _fan_tris(poly):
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
        for pts in faces:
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


def _fan_tris(poly):
    """扇形三角化，丢弃零面积三角形。"""
    tris = []
    for i in range(1, len(poly) - 1):
        tri = [poly[0], poly[i], poly[i + 1]]
        if _poly_area(tri) > _EPS:
            tris.append(tri)
    return tris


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


def _face_uv_polys(fn, set_name):
    """按面读取指定 UV 通道的多边形顶点 UV（不切换 currentUVSet）。"""
    u = om.MFloatArray()
    v = om.MFloatArray()
    fn.getUVs(u, v, set_name)
    counts = om.MIntArray()
    ids = om.MIntArray()
    fn.getAssignedUVs(counts, ids, set_name)
    faces = []
    idx = 0
    for fi in range(fn.numPolygons()):
        pts = []
        for j in range(counts[fi]):
            if idx >= ids.length():
                break
            uid = ids[idx]
            idx += 1
            if 0 <= uid < u.length():
                pts.append((u[uid], v[uid]))
        faces.append(pts)
    return faces


def det_uv2_overlap(meshes, ctx=None):
    """2U重叠（按面检查）：第二套 UV 的面之间是否存在 UV 面积重叠或退化面。

    性能：先算每个面的 UV 包围盒，按 Umin 扫描，只对比 U/V 包围盒相交的面，
    再对候选面做 SAT；避免对全部面对做 O(n^2) 的 SAT（面多时的主要卡顿源）。
    判定口径与逐对比对完全一致：共边/共点不算，退化面算异常。

    判定统一由 _uv2_overlap_bad_faces 提供，本函数只做汇总，避免两份实现漂移。

    """
    bad = 0
    checked = False
    for s in meshes:
        fn, dag = _fn_of(s)
        sets = _uv_sets(fn)
        if len(sets) < 2:
            continue
        ok, bad_faces = _uv2_overlap_bad_faces(fn, ctx=ctx, shape=s)
        if not ok:
            continue
        checked = True
        bad += len(bad_faces)
    if not checked:
        return ("info", u"无UV2")
    return ("ok" if bad == 0 else "bad", u"%d" % bad)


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
    """按共享 UV 顶点用并查集把面分成 UV 岛，返回 list[set(face_index)]。
    共享同一量化 UV 顶点的面归为同岛；接缝处同 3D 顶点因 UV 不同自然断开。"""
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

    key_faces = {}
    for fi, poly in enumerate(polys):
        for p in poly:
            key = (int(round(p[0] / 1e-5)), int(round(p[1] / 1e-5)))
            key_faces.setdefault(key, []).append(fi)
    for fis in key_faces.values():
        first = fis[0]
        for f in fis[1:]:
            union(first, f)
    groups = {}
    for fi in range(n):
        groups.setdefault(find(fi), set()).add(fi)
    return list(groups.values())


def _island_edges(polys, face_ids):
    """收集岛的 UV 边（去重），返回边列表 [(p, q), ...]。"""
    edges = {}
    for fi in face_ids:
        poly = polys[fi]
        m = len(poly)
        for i in range(m):
            a = poly[i]
            b = poly[(i + 1) % m]
            ka = (int(round(a[0] / 1e-5)), int(round(a[1] / 1e-5)))
            kb = (int(round(b[0] / 1e-5)), int(round(b[1] / 1e-5)))
            if ka == kb:
                continue
            ek = (ka, kb) if ka < kb else (kb, ka)
            if ek not in edges:
                edges[ek] = (a, b)
    return list(edges.values())


def _seg_intersect(a, b, c, d):
    """两线段是否严格相交（用于判定岛边界交叉 → 距离 0）。"""
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1 = cross(c, d, a)
    d2 = cross(c, d, b)
    d3 = cross(a, b, c)
    d4 = cross(a, b, d)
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


def _clip_seg_to_tile(p, q):
    """把线段裁到有效 UV 区域 [0,1]² 内，返回裁剪后的子线段；完全在外返回 None。

    UV 间距只在有效 UV 区域内有意义——烘焙时 tile 外的 UV 会被 clamp
    或裁掉，不产生任何像素，那里没有沟可留；越界本身不算间距不足，
    只在结果里以「N越界」标出。所以岛间距离只量裁到 tile 内的真实边界段。

    用 Liang-Barsky 参数裁剪。完全落在 tile 内时原样返回两端点（不做浮点
    重算），保证与逐段精算在数值上逐位一致。

    """
    x0, y0 = p
    x1, y1 = q
    dx = x1 - x0
    dy = y1 - y0
    t0 = 0.0
    t1 = 1.0
    for pp, qq in ((-dx, x0), (dx, 1.0 - x0), (-dy, y0), (dy, 1.0 - y0)):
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


def _island_out_of_tile(edges):
    """岛的边界是否越出有效 UV 区域 [0,1]²。

    用来把「越界」和「贴边」分开——两者的到边界距离都是 0，
    但性质完全不同：贴边是 padding 不足（间距项管），越界是 UV 溢出
    （只负责提示，不参与红绿判定）。
    判定与「2U溢出」一致：顶点坐标 < 0 或 > 1 即算越界。

    """
    for a, b in edges:
        for (x, y) in (a, b):
            if x < 0.0 or x > 1.0 or y < 0.0 or y > 1.0:
                return True
    return False


def _island_to_border_dist(edges):
    """单个 UV 岛到 UV 边界(0..1 tile)的最短距离（UV 单位）。

    用岛的实际边界线段到 tile 四条边的最短距离，与岛↔岛用同一套
    线段几何口径。

    对完全落在 tile 内的岛，这与 bbox 公式 min(u0, 1-u1, v0, 1-v1)
    数学等价——bbox 的 min-u 就是岛上某个点的 u，到竖直边的垂足也必然
    落在边段范围内。用真实边界是为了口径统一（两个指标同源），并把
    越界/压线这些边界情况显式判定出来。

    岛整体落在 tile 之外 → 距离记 0（已贴/越过边界）。

    """
    if not edges:
        return 0.0
    bb = _island_bbox(edges)
    if bb is None:
        return 0.0
    u0, u1, v0, v1 = bb
    # 完全在 tile 外（与 [0,1]² 不相交）→ 视为 0
    if u1 <= 0.0 or u0 >= 1.0 or v1 <= 0.0 or v0 >= 1.0:
        return 0.0
    square = (((0.0, 0.0), (1.0, 0.0)),
              ((1.0, 0.0), (1.0, 1.0)),
              ((1.0, 1.0), (0.0, 1.0)),
              ((0.0, 1.0), (0.0, 0.0)))
    best = None
    for e in edges:
        a, b = e
        for s1, s2 in square:
            d = _seg_seg_dist(a, b, s1, s2)
            if best is None or d < best:
                best = d
            if best <= 0.0:
                return 0.0
    return best


def _uv_gap_min_distances(meshes, ctx=None, thr_uv=None):
    """计算当前 UV 集（正在编辑/显示的那一套）里两类最小间距（UV 单位）：

    (island_gap, border_gap, bad_pairs, bad_border, out_islands)

      island_gap：不同 UV 岛之间的最小边界距离；不足 2 岛时为 None。
      border_gap：任一 UV 岛到 UV 边界(0..1)的最小距离；无岛时为 None。
      bad_pairs：间距低于阈值 thr_uv 的岛对数量（thr_uv 为 None 时恒为 0）。
      bad_border：到边界距离低于阈值的岛数量。
      out_islands：越出 [0,1]² 的岛数量。

    岛按共享 UV 顶点分组（接缝处断开）；岛间先 bbox 预过滤再算线段最短距离，
    并取全局最小值。多个物体取所有物体的最小值。每个物体只读它自己的当前
    UV 集（_current_uv_set_name），取不到当前集就跳过，不检查其它 UV 集。

    性能：线段-线段距离是纯 Python 双循环，UV 岛一多就是主要卡顿源
    （几十个岛就能到秒级）。给每条边预计算包围盒，边对之间先用
    「边 bbox vs 对方岛 bbox」「边 bbox vs 边 bbox」求距离下界，下界已经不
    小于当前最优解的直接跳过。只剪枝不算距离，判定结果与逐对精算完全一致。

    剪枝界取 max(当前最小值, 阈值)：bbox 下界 >= 该界时，这一对既不可能
    刷新全局最小值、也不可能低于阈值，所以最小值与计数两边都是精确的。

    岛间距离只量「有效 UV 区域」内的几何——越出 tile 的部分在烘焙时会被
    clamp 或裁掉，不产生像素，那里没有沟可留；越界本身不算间距不足，只做
    文字提示。所以每条真实边界边先裁到 [0,1]²，岛间距离只用裁到 tile 内的
    部分（逐段裁剪真实边，不生成沿 tile 边界的假边）。岛↔边界距离仍按
    未裁剪的边算：越出 tile 的岛距离记 0。

    越界的岛到边界距离恒为 0，但那属于 UV 溢出、不是 padding 不足，
    所以它们不计入 bad_border（贴边超标岛数）与 border_gap（到边界
    最小距离），单独记在 out_islands 上——只用它做文字提示，不参与红绿判定。

    """
    island_gap = None
    border_gap = None
    bad_pairs = 0
    bad_border = 0
    out_islands = 0
    for s in meshes:
        fn, dag = _fn_of(s)
        sets = _uv_sets(fn)
        if not sets:
            continue
        # 优先用当前 UV 集；取不到时回退第一套——模型自检工具宁可测到别的
        # 通道，也不能把整个网格踢出检查（那会让有 UV 的模型显示「无UV」）。
        set_name = _current_uv_set_name(s, fn, sets) or sets[0]
        polys = ctx.polys(s, set_name) if ctx is not None else _face_uv_polys(fn, set_name)
        if not polys:
            continue
        islands = _uv_islands(polys)
        # 岛间距离只量「有效 UV 区域」内的几何。
        # 越出 tile 的部分在烘焙时会被 clamp/裁掉，不产生像素，那里没有沟可留；
        # 越界本身不算间距不足。所以这里把每条真实边界边裁到 [0,1]²，
        # 只用裁到 tile 内的部分参与岛间距离计算。
        # 注意是「逐段裁剪真实边」，不做多边形裁剪——多边形裁剪会在 tile 边界上
        # 切出一条假边，两个贴边岛沿边界互相「贴」上，又会造出一个假间距。
        border_edges = []      # 原始边：用于岛↔边界距离
        clip_sets = []         # 裁到 tile 内的真实边：用于岛↔岛距离
        out_flags = []         # 每个岛是否越出 [0,1]²
        for ids in islands:
            es = _island_edges(polys, ids)
            if not es:
                continue
            border_edges.append(es)
            out_flags.append(_island_out_of_tile(es))
            ces = []
            for e in es:
                c = _clip_seg_to_tile(e[0], e[1])
                if c is not None:
                    ces.append(c)
            clip_sets.append(ces)
        # 岛↔边界：只统计「没有越界」的岛。
        # 越界岛的到边界距离恒为 0，但那是溢出信息、不是 padding 信息；
        # 混进「边超」会把溢出误报成间距不足——单独记到 out_islands。
        for k, es in enumerate(border_edges):
            if out_flags[k]:
                out_islands += 1
                continue
            d = _island_to_border_dist(es)
            if border_gap is None or d < border_gap:
                border_gap = d
            if thr_uv is not None and d < thr_uv:
                bad_border += 1
        # 岛↔岛：只用裁到 tile 内的真实边
        boxes = []
        edge_sets = []
        edge_boxes = []
        for ces in clip_sets:
            if not ces:
                continue                  # 整岛都在 tile 外：不参与岛间距离
            boxes.append(_island_bbox(ces))
            edge_sets.append(ces)
            edge_boxes.append([_edge_bbox(e) for e in ces])
        if not boxes:
            continue
        # 岛↔岛：bbox 预过滤 + 线段最短距离，取全局最小值 + 统计超标岛对
        n = len(boxes)
        for a in range(n):
            for b in range(a + 1, n):
                # 剪枝界：bbox 距离是实际距离的下界。下界 >= 界时，这一对
                # 既不可能刷新最小值、也不可能低于阈值，可以整对跳过。
                if island_gap is None:
                    limit = None          # 第一对必须精确算，才能得到真实最小值
                else:
                    limit = island_gap
                    if thr_uv is not None and thr_uv > limit:
                        limit = thr_uv
                # 剪枝界收紧：除「全局界 limit」外，边 bbox 距离是
                # 真实距离的下界，下界 >= 界就跳过这一对。界再压到
                # 「本岛对当前已找到的最优值 pair_best」：下界 >= pair_best 的
                # 边对不可能刷新本对最小值，跳过它不改变结果——密集排布的 UV
                # 里能省掉一个数量级的线段距离计算。
                # 全部用平方距离比较，省掉每对一次的 sqrt。
                lim2 = (limit * limit) if limit is not None else None
                if lim2 is not None and _bbox_gap2(boxes[a], boxes[b]) >= lim2:
                    continue
                pair_best = None
                for i1, e1 in enumerate(edge_sets[a]):
                    eb1 = edge_boxes[a][i1]
                    bound = limit
                    if pair_best is not None and (bound is None or pair_best < bound):
                        bound = pair_best
                    bnd2 = (bound * bound) if bound is not None else None
                    if bnd2 is not None and _bbox_gap2(eb1, boxes[b]) >= bnd2:
                        continue
                    for i2, e2 in enumerate(edge_sets[b]):
                        eb2 = edge_boxes[b][i2]
                        bound2 = limit
                        if pair_best is not None and (bound2 is None or pair_best < bound2):
                            bound2 = pair_best
                        bnd3 = (bound2 * bound2) if bound2 is not None else None
                        if bnd3 is not None and _bbox_gap2(eb1, eb2) >= bnd3:
                            continue
                        d = _seg_seg_dist(e1[0], e1[1], e2[0], e2[1])
                        if pair_best is None or d < pair_best:
                            pair_best = d
                            if pair_best <= 0.0:
                                break
                    if pair_best is not None and pair_best <= 0.0:
                        break
                if pair_best is None:
                    # 实际距离 >= 剪枝界：既不是新的最小值，也不超标
                    continue
                if island_gap is None or pair_best < island_gap:
                    island_gap = pair_best
                if thr_uv is not None and pair_best < thr_uv:
                    bad_pairs += 1
    return island_gap, border_gap, bad_pairs, bad_border, out_islands


def det_uv_gap(meshes, ctx=None):
    """UV间距数值显示：当前 UV 集里岛↔岛、岛↔UV边界两类最小间距，按贴图像素换算成 px。

    只检查当前 UV 集（UV 编辑器正在编辑/显示的那一套），不检查其它 UV 集。
    返回 info/ok/bad + 数值文本；加入 VALUE_KEYS 后文本原样显示。

    阈值取随分辨率的预设（UV_GAP_PX_PRESETS，可手动覆盖），
    并把「低于阈值的岛对数 / 贴边岛数」一起报出来，方便定位问题岛。

    口径：最小间距是【两岛之间共享】的距离，不是每岛各自的边距
    （CraftPBR：不要把两岛之间的完整距离当成每个岛的 padding）。

    红绿只跟「间距」同步——岛间间距不足或贴边不足才判红；
    越界（UV 溢出）不参与红绿判定，只在文本里以「N越界」标出。

    """
    px = UV_GAP_TEX_PX
    thr_px = UV_GAP_PX_VALUE
    thr_uv = (thr_px / px) if px > 0 else 0.0
    island_gap, border_gap, bad_pairs, bad_border, out_islands = _uv_gap_min_distances(
        meshes, ctx, thr_uv)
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
    # 结果框只有 122px 宽，用短标签
    text = u"间距%s/边%s" % (island_txt, border_txt)
    if bad_pairs:
        text += u"/%d对超" % bad_pairs
    if bad_border:
        text += u"/%d边超" % bad_border
    if out_islands:
        text += u"/%d越界" % out_islands
    # 红绿只跟「间距」同步——间距数值合格就绿，越界不参与红绿判定。
    # 越界只在文本里以「N越界」标出，提示这个间距数值是在有越界的前提下量的。
    return ("bad" if (bad_pairs or bad_border) else "ok", text)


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
        for key in _face_world_keys(fn, dag):
            seen[key] = seen.get(key, 0) + 1
        for k in seen:
            if seen[k] > 1:
                dups += (seen[k] - 1)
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
        except Exception:
            continue
    return ("bad" if have else "ok", u"%d / %d" % (have, len(meshes)))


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
    """材质贴图：选中 mesh 的材质球是否贴了贴图；没贴 → 正常，贴了 → 需调整。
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
    return ("ok" if textured == 0 else "bad", u"%d" % textured)


def det_mat_type(meshes):
    """材质类型：检查当前材质球是否为默认 lambert / blinn。
    是默认 → ok（绿）；含非默认（phong/standardSurface 等）→ bad（红）。

    判定口径与 Maya 版本无关：只有 lambert / blinn 判绿，
    其它材质（openPBRSurface / phong / aiStandardSurface 等）一律判红。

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
    sel = cmds.ls(sl=True) or []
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

    non_default = 0
    type_names = []
    for s in picks:
        try:
            nt = cmds.nodeType(s)
        except Exception:
            non_default += 1
            type_names.append(u"?")
            continue
        # blinn 是 lambert 的子类，Maya 里 nodeType 精确返回 'blinn'/'lambert'
        if nt not in ("lambert", "blinn"):
            non_default += 1
        # 显示实际类型名（首字母大写），如 Blinn / Lambert / Phong
        nt_u = _safe_text(nt)
        type_names.append(nt_u[:1].upper() + nt_u[1:] if nt_u else u"?")
    # 多个材质球时去重显示，用 / 分隔；红绿仍按"是否全默认"判定，与文本解耦
    shown = []
    for t in type_names:
        if t not in shown:
            shown.append(t)
    display = u"/".join(shown) if shown else u"—"
    return ("ok" if non_default == 0 else "bad", display)


# ---- 模型轴属性（坐标分组，纯数值显示，不改物体）----
def _selected_transform():
    """取当前选中的 transform；选中 shape 时回退到其父 transform。"""
    sel = cmds.ls(sl=True, long=True) or []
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
    return ("ok" if bad == 0 else "bad", u"%d" % bad)


def _face_comps(shape, face_ids):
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
            comps.append("%s.f[%d]" % (shape, a))
        else:
            comps.append("%s.f[%d:%d]" % (shape, a, b))
    return comps


def _comp_face_ids(comp):
    """把组件名 "shape.f[3]" / "shape.f[0:9]" 解析成面索引列表。"""
    try:
        inner = comp[comp.index("[") + 1:comp.rindex("]")]
        parts = inner.split(":")
        a = int(parts[0])
        b = int(parts[1]) if len(parts) > 1 else a
        return list(range(a, b + 1))
    except Exception:
        return []


def _restore_components(shape, face_ids):
    """恢复一组面组件的可见性，返回恢复成功的【面】数量。

    优先走 per-component visibility 属性（Maya 2016+ 支持，区间批量赋值最快）；
    该属性不可用时回退 showHidden；连区间形式都不被接受时，再逐面兜底。

    """
    ids = sorted(set(int(i) for i in face_ids))
    if not ids:
        return 0
    comps = _face_comps(shape, ids)
    # 1) per-component visibility 属性（Maya 2016+）
    try:
        for c in comps:
            cmds.setAttr(c + ".visibility", True)
        return len(ids)
    except Exception:
        pass
    # 2) showHidden 批量区间
    restored = set()
    bad = []
    for c in comps:
        try:
            cmds.showHidden(c)
        except Exception:
            bad.append(c)
            continue
        restored.update(_comp_face_ids(c))
    # 3) 区间形式不被接受时逐面兜底
    for c in bad:
        for i in sorted(_comp_face_ids(c)):
            try:
                cmds.showHidden("%s.f[%d]" % (shape, i))
                restored.add(i)
            except Exception:
                pass
    return len(restored)


def act_isolate_overlap():
    """孤立叠加面（模型网格分组独立按钮）：隐藏选中模型里「没有叠加」的面，只留叠加面（顶点完全重合口径）可见。
    改视口显示（可 Ctrl+Z 撤销）；无叠加面的模型跳过不动。
    只由独立按钮直接调用，不进 ITEMS、不随「检查模型」执行。
    """
    sel = cmds.ls(sl=True, type="transform") or []
    if not sel:
        return u"请先选择物体"
    total_hidden = 0
    total_shown = 0
    skipped = 0
    cmds.undoInfo(openChunk=True, chunkName="IsolateOverlap")
    try:
        for t in sel:
            shapes = cmds.listRelatives(t, shapes=True, ni=True, fullPath=True) or []
            shapes = [sh for sh in shapes if cmds.nodeType(sh) == "mesh"]
            if not shapes:
                continue
            for sh in shapes:
                fn, dag = _fn_of(sh)
                groups = {}
                for fi, key in enumerate(_face_world_keys(fn, dag)):
                    groups.setdefault(key, []).append(fi)
                overlap_faces = set()
                for key, ids in groups.items():
                    if len(ids) > 1:
                        for fi in ids:
                            overlap_faces.add(fi)
                if not overlap_faces:
                    skipped += 1
                    continue
                hide_ids = [fi for fi in range(fn.numPolygons()) if fi not in overlap_faces]
                if hide_ids:
                    comps = _face_comps(sh, hide_ids)
                    try:
                        cmds.hide(*comps)
                        total_hidden += len(hide_ids)
                    except Exception:
                        # 区间形式不被接受时退回逐面
                        hidden_one = 0
                        for fi in hide_ids:
                            try:
                                cmds.hide("%s.f[%d]" % (sh, fi))
                                hidden_one += 1
                            except Exception:
                                pass
                        total_hidden += hidden_one
                total_shown += len(overlap_faces)
    finally:
        cmds.undoInfo(closeChunk=True)
    if total_hidden == 0:
        return u"无可隐藏面（选中的模型均无叠加面）"
    return u"已隐藏 %d 个非叠加面，保留 %d 个叠加面" % (total_hidden, total_shown)


def _uv2_overlap_pairs(items):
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
        return set()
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
        if c0 < 0:
            c0 = 0
        if c1 > K - 1:
            c1 = K - 1
        if c1 < c0:
            c1 = c0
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
    bad = set()
    for idx in order:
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
    return bad





def _uv2_overlap_bad_faces(fn, ctx=None, shape=None):
    """返回单个 mesh 第二套 UV 中发生重叠或退化的面索引集合（det_uv2_overlap 同口径）。

    返回 (checked, bad_faces)：checked=False 表示无 UV2 或无 UV 面；bad_faces 为面索引 set。
    共边/共点不算，退化面算异常——与 det_uv2_overlap 完全一致，供面级孤立与计数共用。

    ctx 非空时复用批量检查的 UV 缓存，避免重复读取。

    """
    sets = _uv_sets(fn)
    if len(sets) < 2:
        return False, set()
    if ctx is not None and shape is not None:
        polys = ctx.polys(shape, sets[1])
    else:
        polys = _face_uv_polys(fn, sets[1])
    if not polys:
        return False, set()
    items = []
    bad_faces = set()
    for fi, poly in enumerate(polys):
        if len(poly) < 3 or _poly_area(poly) <= _EPS:
            bad_faces.add(fi)
        tris = _fan_tris(poly)
        if not poly:
            continue
        us = [p[0] for p in poly]
        vs = [p[1] for p in poly]
        items.append((min(us), max(us), min(vs), max(vs), tris, fi))
    bad_faces |= _uv2_overlap_pairs(items)
    return True, bad_faces


def _uv2_overlap_face_count(fn):
    """统计单个 mesh 第二套 UV 中发生重叠或退化的面数（det_uv2_overlap 同口径）。
    返回 (checked, bad_count)：checked=False 表示无 UV2 或无 UV 面。
    基于 _uv2_overlap_bad_faces，保留供计数类调用。
    """
    checked, bad_faces = _uv2_overlap_bad_faces(fn)
    return checked, len(bad_faces)


def act_isolate_uv2_overlap():
    """孤立2U重叠（UV 菜单按钮）：隐藏选中模型里「没有 2U 重叠」的面，只留 2U 重叠/退化面可见。
    判定与 det_uv2_overlap 同口径（第二套 UV 面间面积重叠或退化面，共边/共点不算）。
    面级隐藏（与孤立叠加面一致），改视口显示（可 Ctrl+Z 撤销）；无可隐藏面的物体跳过不动。
    """
    sel = cmds.ls(sl=True, type="transform") or []
    if not sel:
        return u"请先选择物体"
    total_hidden = 0
    total_shown = 0
    skipped = 0
    cmds.undoInfo(openChunk=True, chunkName="IsolateUV2Overlap")
    try:
        for t in sel:
            shapes = cmds.listRelatives(t, shapes=True, ni=True, fullPath=True) or []
            shapes = [sh for sh in shapes if cmds.nodeType(sh) == "mesh"]
            if not shapes:
                continue
            for sh in shapes:
                try:
                    fn, dag = _fn_of(sh)
                    checked, overlap_faces = _uv2_overlap_bad_faces(fn)
                except Exception:
                    skipped += 1
                    continue
                if not checked or not overlap_faces:
                    skipped += 1
                    continue
                hide_ids = [fi for fi in range(fn.numPolygons()) if fi not in overlap_faces]
                if hide_ids:
                    comps = _face_comps(sh, hide_ids)
                    try:
                        cmds.hide(*comps)
                        total_hidden += len(hide_ids)
                    except Exception:
                        hidden_one = 0
                        for fi in hide_ids:
                            try:
                                cmds.hide("%s.f[%d]" % (sh, fi))
                                hidden_one += 1
                            except Exception:
                                pass
                        total_hidden += hidden_one
                total_shown += len(overlap_faces)
    finally:
        cmds.undoInfo(closeChunk=True)
    if total_hidden == 0:
        return u"无可隐藏面（选中的模型均无 2U 重叠面）"
    return u"已隐藏 %d 个非重叠面，保留 %d 个 2U 重叠面" % (total_hidden, total_shown)


def act_restore_visible():
    """恢复显示（孤立操作的逆操作）：把选中物体所有被隐藏的面组件重新显示；
    未选物体时恢复全场景所有 mesh 的隐藏面/隐藏对象。只改视口显示（可 Ctrl+Z 撤销），
    不改几何/属性，不进 ITEMS、不随任何检测执行。
    """
    sel = cmds.ls(sl=True, type="transform") or []
    meshes = []
    if sel:
        for t in sel:
            shapes = cmds.listRelatives(t, shapes=True, ni=True, fullPath=True) or []
            for sh in shapes:
                if cmds.nodeType(sh) == "mesh" and sh not in meshes:
                    meshes.append(sh)
    else:
        # 未选物体：恢复全场景所有 mesh 的隐藏面
        meshes = cmds.ls(type="mesh", long=True) or []
    shown = 0
    if meshes:
        cmds.undoInfo(openChunk=True, chunkName="RestoreVisible")
        try:
            for sh in meshes:
                try:
                    n = cmds.polyEvaluate(sh, face=True)
                except Exception:
                    continue
                shown += _restore_components(sh, range(n))
        finally:
            cmds.undoInfo(closeChunk=True)
    # 顺带恢复对象级隐藏：有选择时只恢复选中的，没选择才恢复全场景
    obj_restored = 0
    obj_targets = sel if sel else (cmds.ls(type="transform", long=True) or [])
    for t in obj_targets:
        try:
            if not cmds.getAttr(t + ".visibility"):
                cmds.showHidden(t)
                obj_restored += 1
        except Exception:
            pass
    if shown == 0 and obj_restored == 0:
        return u"无需恢复（未发现隐藏的面或对象）"
    return u"已恢复 %d 组面组件 / %d 个对象显示" % (shown, obj_restored)


# ---------------- 常用工具（按钮直接调用，不进 ITEMS，不参与检查模型/清空结果） ----------------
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


def tool_hard_edge_color():
    """按颜色显示硬边：等价 Display > Polygons > Hard Edges (color)。
    activeObjects 只作用于当前选择；无选择时 Maya 按全局显示处理。
    """
    cmds.polyOptions(hardEdgeColor=True, activeObjects=True)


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


# ---------------- 法线分组：维克托工具包（加权法线）口径 ----------------
# 参考 viktor_toolkit_allinone.py 的 weighted_normal_core：
#   逐顶点按软/硬边分组（尊重现有平滑设计），组内按 面积×顶点夹角 加权；
#   「捕捉最大面」直接取组内最大面法线，彻底消除大平面弧度。
#   结果为 Maya user normals，可 Ctrl+Z 撤销。
NORMAL_FIELDS = {}
FWN_DOMINANT_RATIO_DEFAULT = 8.0
FWN_AUTO_SMOOTH_DEFAULT = True
FWN_SMOOTH_ANGLE_DEFAULT = 50.0
FWN_COPLANAR_ANGLE_DEFAULT = 5.0

# IFW_HN 硬化参数（按 IFW_HN.md 说明移植，默认值同说明）
FWN_HN_AREA_POWER_DEFAULT = 8.0        # 面积权重（回退平均的面积指数）
FWN_HN_DOMINANT_MULT_DEFAULT = 1.0     # 主导倍数
FWN_HN_AREA_MULT_DEFAULT = 2.0         # 面积倍数（可比区域/跨组面积比）
FWN_HN_FOLLOW_ANGLE_DEFAULT = 60.0     # 硬边角度（跟随夹角上限）
FWN_HN_FOLLOW_DEFAULT = True           # 小倒角跟相邻大面

# 法线参数预设：一键套用已验证的参数组合。
# 每项顺序对应 _normal_section 里 optionMenu 的菜单项。
# 字段：use_area, use_angle, capture, dominant, ratio, auto_smooth, smooth_angle
# 可选 hn_* 字段（仅「IFW_HN硬化」预设带，其余用 .get 默认关）
FWN_PRESETS = [
    (u"IFW标准(推荐)",
     dict(use_area=True, use_angle=False, capture=False, dominant=False,
          ratio=FWN_DOMINANT_RATIO_DEFAULT, auto_smooth=True,
          smooth_angle=FWN_SMOOTH_ANGLE_DEFAULT)),
    (u"温和-主导面积比",
     dict(use_area=True, use_angle=False, capture=False, dominant=True,
          ratio=FWN_DOMINANT_RATIO_DEFAULT, auto_smooth=True,
          smooth_angle=FWN_SMOOTH_ANGLE_DEFAULT)),
    (u"强力-捕捉最大面",
     dict(use_area=True, use_angle=False, capture=True, dominant=False,
          ratio=FWN_DOMINANT_RATIO_DEFAULT, auto_smooth=True,
          smooth_angle=FWN_SMOOTH_ANGLE_DEFAULT)),
    (u"IFW_HN硬化(近似实现)",
     dict(use_area=True, use_angle=False, capture=False, dominant=False,
          ratio=FWN_DOMINANT_RATIO_DEFAULT, auto_smooth=True,
          smooth_angle=FWN_SMOOTH_ANGLE_DEFAULT,
          hn_mode=True, hn_area_power=FWN_HN_AREA_POWER_DEFAULT,
          hn_dominant_mult=FWN_HN_DOMINANT_MULT_DEFAULT,
          hn_area_mult=FWN_HN_AREA_MULT_DEFAULT,
          hn_follow_angle=FWN_HN_FOLLOW_ANGLE_DEFAULT,
          hn_follow=FWN_HN_FOLLOW_DEFAULT)),
]


def _norm3(v):
    length = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if length < 1e-12:
        return (0.0, 0.0, 0.0)
    return (v[0] / length, v[1] / length, v[2] / length)


def _fwn_corner_angle(face_verts, points, v_idx):
    """顶点 v_idx 在面 face_verts 上的内角（弧度），对应维克托角度加权。"""
    n = len(face_verts)
    if n < 3 or v_idx not in face_verts:
        return 0.0
    pos = face_verts.index(v_idx)
    prev_v = face_verts[(pos - 1) % n]
    next_v = face_verts[(pos + 1) % n]
    pv = points[v_idx]
    pp = points[prev_v]
    pn = points[next_v]
    v0 = om.MVector(pv[0], pv[1], pv[2])
    v1 = om.MVector(pp[0] - v0.x, pp[1] - v0.y, pp[2] - v0.z)
    v2 = om.MVector(pn[0] - v0.x, pn[1] - v0.y, pn[2] - v0.z)
    l1 = math.sqrt(v1.x * v1.x + v1.y * v1.y + v1.z * v1.z)
    l2 = math.sqrt(v2.x * v2.x + v2.y * v2.y + v2.z * v2.z)
    if l1 < 1e-9 or l2 < 1e-9:
        return 0.0
    dot = (v1.x * v2.x + v1.y * v2.y + v1.z * v2.z) / (l1 * l2)
    dot = max(-1.0, min(1.0, dot))
    return math.acos(dot)


def _fwn_build_context(fn, dag, auto_smooth=False, smooth_angle_deg=50.0):
    """一次性构建网格上下文：面法线/面积/顶点 + 软硬边分组依据。

    auto_smooth=True 时，夹角不超过阈值的相邻面视为软边连通，用于给
    FBX 导入后「全是硬边但其实是曲面」的模型自动生成平滑组。
    结果只作为分组依据；写回 user normals 后不改边标记，避免重算法线。
    """
    pts = om.MPointArray()
    fn.getPoints(pts, om.MSpace.kObject)
    points = [(pts[i].x, pts[i].y, pts[i].z) for i in range(pts.length())]

    face_normals = {}
    face_vertices = {}
    face_vsets = {}
    face_areas = {}
    for fi in range(fn.numPolygons()):
        verts = om.MIntArray()
        fn.getPolygonVertices(fi, verts)
        fv = [verts[i] for i in range(verts.length())]
        face_vertices[fi] = fv
        face_vsets[fi] = set(fv)
        nv = om.MVector()
        fn.getPolygonNormal(fi, nv, om.MSpace.kObject)
        face_normals[fi] = (nv.x, nv.y, nv.z)
        # 扇形三角化叉积求面积
        area = 0.0
        if len(fv) >= 3:
            p0 = points[fv[0]]
            ax = ay = az = 0.0
            for i in range(1, len(fv) - 1):
                p1 = points[fv[i]]
                p2 = points[fv[i + 1]]
                bx, by, bz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
                cx, cy, cz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
                ax += by * cz - bz * cy
                ay += bz * cx - bx * cz
                az += bx * cy - by * cx
            area = 0.5 * math.sqrt(ax * ax + ay * ay + az * az)
        face_areas[fi] = area

    edge_soft = {}
    edge_faces = {}
    try:
        eit = om.MItMeshEdge(dag)
    except Exception:
        eit = None
    while eit is not None and not eit.isDone():
        idx = eit.index()
        original = bool(eit.isSmooth())
        effective = original
        cf = om.MIntArray()
        eit.getConnectedFaces(cf)
        faces = [cf[i] for i in range(cf.length())]
        edge_faces[idx] = faces
        if auto_smooth and len(faces) == 2:
            f0, f1 = faces
            # 共享顶点数：预建的顶点集合求交，避免逐个 list 查找的 O(n²)
            shared = len(face_vsets[f0] & face_vsets[f1])
            if shared >= 2:
                n0 = face_normals[f0]
                n1 = face_normals[f1]
                dot = n0[0] * n1[0] + n0[1] * n1[1] + n0[2] * n1[2]
                dot = max(-1.0, min(1.0, dot))
                angle_deg = math.degrees(math.acos(dot))
                if angle_deg <= max(0.0, float(smooth_angle_deg)):
                    effective = True
        edge_soft[idx] = effective
        eit.next()

    # 共面组（IFW 的 Improved 核心）：共享边且面法线夹角<=阈值的面并成一组，
    # 代表一块连续大平面。加权时同一共面组只贡献一次（按组面积），避免大平面
    # 被拆成多面后重复计权、把平面顶点拽向倒角小面（删掉此机制会导致偏差 2.7°）。
    coplanar_parent = dict((f, f) for f in face_normals)

    def _cp_find(x):
        while coplanar_parent[x] != x:
            coplanar_parent[x] = coplanar_parent[coplanar_parent[x]]
            x = coplanar_parent[x]
        return x

    def _cp_union(a, b):
        ra, rb = _cp_find(a), _cp_find(b)
        if ra != rb:
            coplanar_parent[rb] = ra

    cos_limit = math.cos(math.radians(max(0.0, float(FWN_COPLANAR_ANGLE_DEFAULT))))
    for idx, faces in edge_faces.items():
        if len(faces) != 2:
            continue
        f0, f1 = faces
        if f0 not in coplanar_parent or f1 not in coplanar_parent:
            continue
        n0, n1 = face_normals[f0], face_normals[f1]
        dot = n0[0] * n1[0] + n0[1] * n1[1] + n0[2] * n1[2]
        if dot >= cos_limit:
            _cp_union(f0, f1)

    face_coplanar_root = dict((f, _cp_find(f)) for f in face_normals)
    coplanar_area = {}
    coplanar_normal = {}
    for f, root in face_coplanar_root.items():
        coplanar_area[root] = coplanar_area.get(root, 0.0) + face_areas[f]
    vec_acc = {}
    for f, root in face_coplanar_root.items():
        n, a = face_normals[f], face_areas[f]
        acc = vec_acc.setdefault(root, [0.0, 0.0, 0.0])
        acc[0] += n[0] * a
        acc[1] += n[1] * a
        acc[2] += n[2] * a
    for root, acc in vec_acc.items():
        coplanar_normal[root] = _norm3(tuple(acc))

    return {
        "edge_soft": edge_soft, "edge_faces": edge_faces,
        "face_normals": face_normals, "face_vertices": face_vertices,
        "face_areas": face_areas, "points": points,
        "face_coplanar_root": face_coplanar_root,
        "coplanar_area": coplanar_area, "coplanar_normal": coplanar_normal,
    }


def _fwn_group_faces_at_vertex(ctx, v_idx, connected_faces, connected_edges):
    """逐顶点把关联面按软边连通分组：共享软边合并、硬边断开（尊重现有软硬边）。"""
    edge_soft = ctx["edge_soft"]
    edge_faces = ctx["edge_faces"]
    parent = dict((f, f) for f in connected_faces)

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for e in connected_edges:
        if not edge_soft.get(e, True):
            continue
        fos = [ff for ff in edge_faces.get(e, []) if ff in parent]
        if len(fos) == 2:
            union(fos[0], fos[1])

    groups = {}
    for f in connected_faces:
        groups.setdefault(find(f), []).append(f)
    return list(groups.values())


def _fwn_weighted_normal(ctx, v_idx, faces_in_group, use_area, use_angle,
                         dominant_ratio=None):
    """对一组面在顶点处求加权法线；返回 (归一化三元组或 None)。"""
    face_normals = ctx["face_normals"]
    face_areas = ctx["face_areas"]
    face_vertices = ctx["face_vertices"]
    points = ctx["points"]

    # 捕捉最大面：ratio<=0 极端模式直接取最大面法线；>0 温和模式按面积比判断
    if dominant_ratio is not None and len(faces_in_group) > 1:
        dominant_face = max(faces_in_group, key=lambda f: face_areas[f])
        capture = dominant_ratio <= 0
        if not capture:
            others = sum(face_areas[f] for f in faces_in_group if f != dominant_face)
            dom = face_areas[dominant_face]
            capture = others <= 1e-9 or dom / max(others, 1e-9) > dominant_ratio
        if capture:
            return face_normals[dominant_face]

    nx = ny = nz = 0.0
    # IFW 共面组去重：同一块连续大平面只贡献一次（组面积 + 组法线），
    # 避免共面多面被重复计权。顶点夹角权重是逐面属性，启用时不走此路径。
    croot = ctx.get("face_coplanar_root")
    carea = ctx.get("coplanar_area")
    cnorm = ctx.get("coplanar_normal")
    if use_area and not use_angle and croot and carea and cnorm:
        used_roots = set()
        for f in faces_in_group:
            root = croot.get(f, f)
            if root in used_roots:
                continue
            used_roots.add(root)
            n = cnorm.get(root, face_normals[f])
            a = max(carea.get(root, face_areas[f]), 1e-9)
            nx += n[0] * a
            ny += n[1] * a
            nz += n[2] * a
    else:
        for f in faces_in_group:
            weight = 1.0
            if use_area:
                weight *= max(face_areas[f], 1e-9)
            if use_angle:
                weight *= max(_fwn_corner_angle(face_vertices[f], points, v_idx), 1e-6)
            n = face_normals[f]
            nx += n[0] * weight
            ny += n[1] * weight
            nz += n[2] * weight
    return _norm3((nx, ny, nz))


def _fwn_hn_weighted_normal(ctx, v_idx, faces_in_group, area_power,
                            dominant_mult, area_mult):
    """IFW_HN 硬化口径：按共面区域判定主导/可比，再选择性指数加权。

    依据 IFW_HN.md 硬化法线说明：
      1) 把面按共面区域（coplanar root）聚合，每区域面积合计、法线面积加权；
         同一区域对一条顶点法线只贡献一次（避免共面三角化数量影响）。
      2) 主导判定：若某区域面积 >= 其他区域面积和 × dominant_mult，直接取该区域法线。
      3) 可比平均：否则取面积 >= 最大区域 / area_mult 的「可比区域」，线性面积加权。
      4) 回退指数：当只有单一主区域但未达主导条件时，按 area^area_power 指数加权
         （area_power=0 等权，越大越偏大区域）——对应说明里的「面积权重」。
    未启用 hn_mode 时本函数不被调用。返回归一化三元组或 None。
    """
    croot = ctx.get("face_coplanar_root")
    carea = ctx.get("coplanar_area")
    cnorm = ctx.get("coplanar_normal")
    face_normals = ctx["face_normals"]
    face_areas = ctx["face_areas"]
    if not faces_in_group:
        return None

    # 1) 共面区域聚合（同根只算一次）
    regions = {}
    for f in faces_in_group:
        root = croot.get(f, f) if croot else f
        r = regions.setdefault(root, {"area": 0.0, "n": [0.0, 0.0, 0.0]})
        a = max(carea.get(root, face_areas[f]) if carea else face_areas[f], 1e-9)
        n = cnorm.get(root, face_normals[f]) if cnorm else face_normals[f]
        r["area"] += a
        r["n"][0] += n[0] * a
        r["n"][1] += n[1] * a
        r["n"][2] += n[2] * a
    region_list = []
    for root, r in regions.items():
        region_list.append((r["area"], _norm3(tuple(r["n"]))))
    if not region_list:
        return None
    region_list.sort(key=lambda x: x[0], reverse=True)
    max_area = region_list[0][0]
    others_area = sum(x[0] for x in region_list[1:])

    # 2) 主导判定
    if others_area <= 1e-9 or max_area >= others_area * max(0.0, float(dominant_mult)):
        return region_list[0][1]

    # 3) 可比区域：面积 >= 最大 / area_mult
    try:
        mult = max(1.0, float(area_mult))
    except Exception:
        mult = 2.0
    cutoff = max_area / mult
    comparable = [x for x in region_list if x[0] >= cutoff]
    if len(comparable) >= 2:
        nx = ny = nz = 0.0
        for a, n in comparable:
            nx += n[0] * a
            ny += n[1] * a
            nz += n[2] * a
        return _norm3((nx, ny, nz))

    # 4) 回退指数（单一主区域但未达主导条件）
    try:
        power = max(0.0, float(area_power))
    except Exception:
        power = 0.0
    nx = ny = nz = 0.0
    for a, n in region_list:
        w = math.pow(a, power)
        nx += n[0] * w
        ny += n[1] * w
        nz += n[2] * w
    return _norm3((nx, ny, nz))


def _fwn_hn_follow_pass(ctx, entries, area_mult, follow_angle):
    """IFW_HN「小倒角跟相邻大面」近似：对共享硬边两侧的分离法线组，
    若两组法线夹角 ≤ follow_angle、两侧面夹角 ≤ follow_angle、且大组面积 >
    小组面积 × area_mult，则把小组法线复制为大组法线（原硬边处不合并分组，
    只统一法线方向，视觉上不硬）。

    entries: dict[(vertex, face)] -> (nx, ny, nz) 普通字典，就地改写，
    避免 Maya2018/2020 的 MVectorArray.set 绑定缺陷（set 要求 double[3]，
    传 MVector/list 均 TypeError）。

    说明：Maya 的软硬边模型与 3ds Max Normal ID/光滑组并非一一对应，
    本实现是保守近似——「处理前法线方向相同」用「两侧面法线夹角 ≤ follow_angle」
    近似；不修改光滑组/Normal ID，不新建分组。返回改写条数。
    """
    edge_faces = ctx.get("edge_faces") or {}
    edge_soft = ctx.get("edge_soft") or {}
    face_normals = ctx.get("face_normals") or {}
    face_areas = ctx.get("face_areas") or {}
    try:
        mult = max(1.0, float(area_mult))
    except Exception:
        mult = 2.0
    try:
        cos_limit = math.cos(math.radians(max(0.0, min(180.0, float(follow_angle)))))
    except Exception:
        cos_limit = math.cos(math.radians(60.0))
    changed = 0
    for e, faces in edge_faces.items():
        if edge_soft.get(e, True):
            continue  # 软边两侧已属同组，无需跨组跟随
        if len(faces) != 2:
            continue
        fa, fb = faces
        if fa not in face_normals or fb not in face_normals:
            continue
        na, nb = face_normals[fa], face_normals[fb]
        dot = na[0] * nb[0] + na[1] * nb[1] + na[2] * nb[2]
        dot = max(-1.0, min(1.0, dot))
        if dot < cos_limit:
            continue  # 两侧面夹角过大，属原硬边，保护
        aa = max(face_areas.get(fa, 0.0), 0.0)
        ab = max(face_areas.get(fb, 0.0), 0.0)
        if aa >= ab:
            big, small = fa, fb
            if aa <= ab * mult:
                continue
        else:
            big, small = fb, fa
            if ab <= aa * mult:
                continue
        vbig = _verts_of_face(ctx, big)
        vsmall = _verts_of_face(ctx, small)
        for v in set(vbig) & set(vsmall):
            nbv = entries.get((v, big))
            nsv = entries.get((v, small))
            if nbv is None or nsv is None:
                continue
            d = nbv[0] * nsv[0] + nbv[1] * nsv[1] + nbv[2] * nsv[2]
            ln1 = math.sqrt(nbv[0] ** 2 + nbv[1] ** 2 + nbv[2] ** 2)
            ln2 = math.sqrt(nsv[0] ** 2 + nsv[1] ** 2 + nsv[2] ** 2)
            if ln1 < 1e-12 or ln2 < 1e-12:
                continue
            d = max(-1.0, min(1.0, d / (ln1 * ln2)))
            if d < cos_limit:
                continue
            entries[(v, small)] = nbv
            changed += 1
    return changed


def _verts_of_face(ctx, f):
    """取面的顶点列表（供跨边跟随找共享顶点）。"""
    fv = (ctx.get("face_vertices") or {}).get(f)
    return fv if fv else []


def _fwn_apply_mesh(shape, use_area=True, use_angle=False, dominant_ratio=None,
                    auto_smooth=False, smooth_angle_deg=50.0,
                    hn_mode=False, hn_area_power=None, hn_dominant_mult=None,
                    hn_area_mult=None, hn_follow=False, hn_follow_angle=None):
    """按维克托口径生成加权法线，最后一步写 user normals。

    刻意不在写后再改边平滑标记：Maya 会在改边时重算并覆盖 user normals，
    导致法线方向错乱/发黑。user normals 本身决定最终着色，边标记只影响
    后续建模操作；清除时用 unFreezeNormal 可还原导入时的软硬边。
    """
    fn, dag = _fn_of(shape)
    if fn.numPolygons() == 0:
        return (0, 0)
    # 先解锁旧用户法线再建上下文。解锁会改变 dag 与法线状态，
    # ctx 必须建立在解锁之后，否则与实际网格对不上。
    try:
        cmds.polyNormalPerVertex(shape, unFreezeNormal=True)
    except Exception:
        pass
    fn, dag = _fn_of(shape)
    ctx = _fwn_build_context(fn, dag, auto_smooth, smooth_angle_deg)
    if not ctx["face_normals"]:
        return (0, 0)

    # 先用普通 dict 收集 (vertex, face)->法线，便于跨边跟随就地改写；
    # 最后统一 append 到 MVectorArray（规避 set 绑定缺陷）。
    entries = {}
    try:
        vit = om.MItMeshVertex(dag)
    except Exception:
        return (0, 0)
    while not vit.isDone():
        v_idx = vit.index()
        cf = om.MIntArray()
        vit.getConnectedFaces(cf)
        connected_faces = [cf[i] for i in range(cf.length())]
        ce = om.MIntArray()
        vit.getConnectedEdges(ce)
        connected_edges = [ce[i] for i in range(ce.length())]
        if connected_faces:
            for faces_in_group in _fwn_group_faces_at_vertex(
                    ctx, v_idx, connected_faces, connected_edges):
                if hn_mode:
                    n = _fwn_hn_weighted_normal(
                        ctx, v_idx, faces_in_group,
                        hn_area_power if hn_area_power is not None else FWN_HN_AREA_POWER_DEFAULT,
                        hn_dominant_mult if hn_dominant_mult is not None else FWN_HN_DOMINANT_MULT_DEFAULT,
                        hn_area_mult if hn_area_mult is not None else FWN_HN_AREA_MULT_DEFAULT)
                else:
                    n = _fwn_weighted_normal(ctx, v_idx, faces_in_group,
                                             use_area, use_angle, dominant_ratio)
                if n is None:
                    continue
                for f in faces_in_group:
                    entries[(v_idx, f)] = n
        vit.next()

    if not entries:
        return (0, 0)
    # IFW_HN 跨边跟随（小倒角跟相邻大面）近似后处理，仅 hn_mode+hn_follow 时执行
    if hn_mode and hn_follow:
        try:
            _fwn_hn_follow_pass(
                ctx, entries,
                hn_area_mult if hn_area_mult is not None else FWN_HN_AREA_MULT_DEFAULT,
                hn_follow_angle if hn_follow_angle is not None else FWN_HN_FOLLOW_ANGLE_DEFAULT)
        except Exception as exc:
            # 跨边跟随没生效必须让用户知道，不能静默吞掉
            _FWN_WARN.append(u"跨边跟随失败:%s" % _safe_text(exc)[:16])
    normals = om.MVectorArray()
    face_ids = om.MIntArray()
    vert_ids = om.MIntArray()
    for (v_idx, f), n in entries.items():
        normals.append(om.MVector(n[0], n[1], n[2]))
        face_ids.append(f)
        vert_ids.append(v_idx)
    # 用户法线已在开头解锁；不用 polySetToFaceNormal（它会把软边全部改硬）
    fn.setFaceVertexNormals(normals, face_ids, vert_ids, om.MSpace.kObject)
    fn.updateSurface()
    return (normals.length(), len(ctx["face_normals"]))


# 清除用户法线时按方法2还原软硬边。
# 原理：锁定/用户法线里每个「面-顶点」的法线仍可读；若一条边两侧面在同一
# 端点的法线重合（阈值内），这条边就是软边。先记录软边，再解锁，
# 最后只对软边执行 polySoftEdge(angle=180)，把软硬边数据还原回来。
_SOFT_EDGE_TOL = 0.05  # 法线向量差阈值（智伤帝脚本默认 0.05，越小越保守）


def _collect_soft_edges(shape, tol=_SOFT_EDGE_TOL):
    """返回 (soft_edge_ids, total_edges, skipped)。在解锁前调用。
    API1.0：MItMeshFaceVertex.getNormal(MVector, space) 读(vert,face)->法线；
    MItMeshEdge.getConnectedFaces + index 遍历，跳过边界/非流形边。
    """
    fn, dag = _fn_of(shape)
    # 逐面顶点建字典：key=(vertId, faceId)，value=(nx,ny,nz)
    mesh_normal = {}
    # 同时建 faceId->[vertId] 用于反推边的端点（避免 getEdgeVertices 的 int2& 绑定问题）
    face_verts = {}
    fv = om.MItMeshFaceVertex(dag)
    while not fv.isDone():
        nvec = om.MVector()
        fv.getNormal(nvec, om.MSpace.kObject)
        v_id, f_id = fv.vertId(), fv.faceId()
        mesh_normal[(v_id, f_id)] = (nvec.x, nvec.y, nvec.z)
        face_verts.setdefault(f_id, []).append(v_id)
        fv.next()

    soft = []
    total = 0
    skipped = 0
    eit = om.MItMeshEdge(dag)
    while not eit.isDone():
        total += 1
        cf = om.MIntArray()
        eit.getConnectedFaces(cf)
        # 非流形(>2面)或边界(<2面)跳过：方法2的"两侧面"前提不成立
        if cf.length() != 2 or eit.onBoundary():
            skipped += 1
            eit.next()
            continue
        f1, f2 = cf[0], cf[1]
        eidx = eit.index()
        # 两端点 = 两个相邻面共有的顶点（各2个）
        common = set(face_verts.get(f1, [])) & set(face_verts.get(f2, []))
        if len(common) != 2:
            skipped += 1
            eit.next()
            continue
        verts = list(common)

        all_soft = True
        has_data = True
        for v in verts:
            n1 = mesh_normal.get((v, f1))
            n2 = mesh_normal.get((v, f2))
            if n1 is None or n2 is None:
                has_data = False
                break
            dx = n1[0] - n2[0]
            dy = n1[1] - n2[1]
            dz = n1[2] - n2[2]
            if (dx * dx + dy * dy + dz * dz) ** 0.5 > tol:
                all_soft = False
                break
        if has_data and all_soft:
            soft.append(eidx)
        eit.next()
    return soft, total, skipped


# IFW_HN 法线修改器剩余三项功能（按 IFW_HN.md 口径，Maya 侧等价实现）。
# 共用基础：读 (vert,face)->法线字典 + 把新法线写回（世界/物体空间）。
# 法线传递的结果附注（复制了多少条软硬边），供 _run_normal 显示
TRANSFER_INFO = {}
# 法线生成过程中的告警（异常不静默吞掉），由 _run_normal 汇总进结果文本
_FWN_WARN = []


def _fwn_read_normals(shape, space=None):
    """返回 {(vertId,faceId): (nx,ny,nz)}，space=None 用物体空间。"""
    fn, dag = _fn_of(shape)
    sp = space if space is not None else om.MSpace.kObject
    data = {}
    fv = om.MItMeshFaceVertex(dag)
    while not fv.isDone():
        n = om.MVector()
        fv.getNormal(n, sp)
        data[(fv.vertId(), fv.faceId())] = (n.x, n.y, n.z)
        fv.next()
    return data


def _fwn_write_normals(shape, data, space=None):
    """把 {(vertId,faceId):(nx,ny,nz)} 写回；返回写入条数。"""
    fn, dag = _fn_of(shape)
    sp = space if space is not None else om.MSpace.kObject
    ns = om.MVectorArray()
    fi = om.MIntArray()
    vi = om.MIntArray()
    for (v, f), n in data.items():
        ns.append(om.MVector(n[0], n[1], n[2]))
        fi.append(f)
        vi.append(v)
    if ns.length():
        fn.setFaceVertexNormals(ns, fi, vi, sp)
        fn.updateSurface()
    return ns.length()


def _fwn_blend(a, b, pct):
    """向量混合：pct=0 取 a，100 取 b；归一化。"""
    t = max(0.0, min(100.0, pct)) / 100.0
    n = (a[0] * (1 - t) + b[0] * t,
         a[1] * (1 - t) + b[1] * t,
         a[2] * (1 - t) + b[2] * t)
    return _norm3(n)


def _fwn_vertex_positions(shape, space="object"):
    """返回 {vertId: (x,y,z)}，space='object'/'world'。"""
    fn, dag = _fn_of(shape)
    sp = om.MSpace.kWorld if space == "world" else om.MSpace.kObject
    out = {}
    vit = om.MItMeshVertex(dag)
    while not vit.isDone():
        p = om.MPoint()
        fn.getPoint(vit.index(), p, sp)
        out[vit.index()] = (p.x, p.y, p.z)
        vit.next()
    return out


def _fwn_unfreeze(shape):
    try:
        cmds.polyNormalPerVertex(shape, unFreezeNormal=True)
    except Exception:
        pass


def _fwn_pick_source(*_args):
    """拾取法线传递的源模型：读取当前选择里的第一个网格，记入 NORMAL_FIELDS。"""
    picked = _meshes()
    if not picked:
        _normal_result(u"请先选中源模型", "bad")
        return
    NORMAL_FIELDS["transfer_src"] = [picked[0]]
    _normal_result(u"已拾取源:%s" % picked[0].split("|")[-1], "ok")


def _grid_cell_key(p, cell):
    """点 p 在边长为 cell 的均匀网格中的整数格坐标。"""
    return (int(math.floor(p[0] / cell)),
            int(math.floor(p[1] / cell)),
            int(math.floor(p[2] / cell)))


def _build_vertex_grid(pos, cell):
    """把 {vertId:(x,y,z)} 分桶成 {cellKey:[(vertId,pos),...]}，O(n)。"""
    grid = {}
    for vid, p in pos.items():
        grid.setdefault(_grid_cell_key(p, cell), []).append((vid, p))
    return grid


def _grid_cell_size(pos, count_hint=8):
    """按源点云包围盒与顶点数估算 cell 边长，使每格平均约 count_hint 个点。"""
    if not pos:
        return 1.0
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    zs = [p[2] for p in pos.values()]
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    if span <= 1e-12:
        return 1.0
    cell = span / max(1.0, (len(pos) / float(count_hint)) ** (1.0 / 3.0))
    return max(cell, 1e-9)


def _dist_sq(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _nearest_in_grid(grid, p, cell, radius=0.0, max_cells=64):
    """在网格中查最近顶点 / 半径内顶点，返回按 (dist,id) 排序的 [(id,dist2),...]。
    radius=0：逐环扩展，找到含点的环后多扫一环即停（环内取最小）。
    radius>0：扫覆盖半径的环数（ceil(radius/cell)+1），再按真实距离过滤。
    结果与全量遍历一致（排序键 (dist,id) 等价于原稳定排序，因 id 升序）。
    """
    cx, cy, cz = _grid_cell_key(p, cell)
    if radius > 0:
        rings = int(math.ceil(radius / cell)) + 1
        if rings > max_cells:
            # 半径远大于格边长：grid 无优势，展开全部格（等价全量遍历）
            all_cells = list(grid.values())
        else:
            all_cells = [grid.get((cx + dx, cy + dy, cz + dz), ())
                         for dx in range(-rings, rings + 1)
                         for dy in range(-rings, rings + 1)
                         for dz in range(-rings, rings + 1)]
        r2 = radius * radius
        cand = []
        for bucket in all_cells:
            for vid, sp in bucket:
                d2 = _dist_sq(p, sp)
                if d2 <= r2:
                    cand.append((vid, d2))
        cand.sort(key=lambda x: (x[1], x[0]))
        return cand
    # radius=0：从中心环逐层扩展；找到点后再多扫一环，确保不漏跨格最近点
    cand = []
    extra_after_found = -1
    ring = 0
    while ring <= max_cells:
        layer = []
        for dx in range(-ring, ring + 1):
            for dy in range(-ring, ring + 1):
                for dz in range(-ring, ring + 1):
                    if max(abs(dx), abs(dy), abs(dz)) != ring:
                        continue
                    for vid, sp in grid.get((cx + dx, cy + dy, cz + dz), ()):
                        layer.append((vid, _dist_sq(p, sp)))
        cand.extend(layer)
        if layer and extra_after_found < 0:
            extra_after_found = 1   # 本环有点，再扫一环后停
        elif extra_after_found == 0:
            break
        if extra_after_found > 0:
            extra_after_found -= 1
        ring += 1
    if not cand:
        return []
    cand.sort(key=lambda x: (x[1], x[0]))
    return cand


def _copy_edge_smooth_flags(src_shape, dst_shape):
    """把源网格的软/硬边标记复制到目标网格（要求拓扑一致）。

    用边的两端顶点号做对应键（拓扑一致时顶点号可直接对应），
    逐边把源的 isSmooth 写到目标。

    写入优先用 MFnMesh.setEdgeSmoothings（API 1.0，2011+ 可用）；不可用时退化
    为 polySoftEdge(angle=180) 只处理「应当是软边」的子集，硬边保持目标原状。

    返回 (成功边数, 总边数)。

    """
    try:
        fn_s, dag_s = _fn_of(src_shape)
        fn_d, dag_d = _fn_of(dst_shape)
    except Exception:
        return (0, 0)
    src_flags = {}
    try:
        eit = om.MItMeshEdge(dag_s)
        while not eit.isDone():
            v0 = eit.vertexId(0)
            v1 = eit.vertexId(1)
            key = (v0, v1) if v0 < v1 else (v1, v0)
            src_flags[key] = bool(eit.isSmooth())
            eit.next()
    except Exception:
        return (0, 0)
    dst_edges = []
    try:
        eit = om.MItMeshEdge(dag_d)
        while not eit.isDone():
            v0 = eit.vertexId(0)
            v1 = eit.vertexId(1)
            key = (v0, v1) if v0 < v1 else (v1, v0)
            dst_edges.append((eit.index(), key))
            eit.next()
    except Exception:
        return (0, 0)
    if not dst_edges:
        return (0, 0)
    try:
        ids = om.MIntArray()
        flags = om.MIntArray()
        for eid, key in dst_edges:
            flag = src_flags.get(key)
            if flag is None:
                continue
            ids.append(eid)
            flags.append(1 if flag else 0)
        fn_d.setEdgeSmoothings(ids, flags)
        fn_d.updateSurface()
        return (len(ids), len(dst_edges))
    except Exception:
        pass
    # 回退：只软化「应为软边」的子集
    soft_ids = []
    for eid, key in dst_edges:
        if src_flags.get(key) is True:
            soft_ids.append(eid)
    ok = 0
    if soft_ids:
        try:
            cmds.polySoftEdge(["%s.e[%d]" % (dst_shape, e) for e in soft_ids],
                              angle=180)
            ok = len(soft_ids)
        except Exception:
            ok = 0
    return (ok, len(dst_edges))


def ifw_transfer_normals(src_shape, dst_shape, by_local=True, transfer_smooth=False,
                         radius=0.0, blend_pct=100.0):
    """法线传递：把源实际法线传给目标（不修改源）。
    src_shape 可以是单个 shape，也可以是 shape 列表：多源时把所有源的顶点
    法线合并成一个点云，按最近点匹配（多个参考模型一起提供法线）。
    by_local=True 各自物体空间比较；False 世界空间。
    radius=0 最近顶点；>0 半径内按距离加权，无结果回退最近。
    transfer_smooth=True 时要求拓扑一致才传（否则拒绝，返回 -1）；
    多源时自动挑第一个拓扑一致的源来传光滑组。
    """
    if isinstance(src_shape, (list, tuple)):
        src_shapes = [s for s in src_shape if s]
    else:
        src_shapes = [src_shape] if src_shape else []
    src_shapes = [s for s in src_shapes if s != dst_shape]
    if not src_shapes:
        return 0
    space_name = "object" if by_local else "world"
    space = om.MSpace.kObject if by_local else om.MSpace.kWorld
    # 先读所有源的顶点位置；空源直接跳过，全部为空才放弃
    src_positions = []
    for s in src_shapes:
        spos = _fwn_vertex_positions(s, space_name)
        if spos:
            src_positions.append((s, spos))
    dst_pos = _fwn_vertex_positions(dst_shape, space_name)
    if not src_positions or not dst_pos:
        return 0
    smooth_copied = 0
    smooth_total = 0
    if transfer_smooth:
        # 拓扑一致必要条件：顶点数 + 边数都相同（只看顶点数会漏掉边结构不同的拓扑）
        # 多源时自动挑第一个拓扑一致的源
        fn_d, _ = _fn_of(dst_shape)
        smooth_src = None
        for s, _spos in src_positions:
            fn_s, _ = _fn_of(s)
            if fn_s.numVertices == fn_d.numVertices and fn_s.numEdges == fn_d.numEdges:
                smooth_src = s
                break
        if smooth_src is None:
            return -1
        # 先复制软硬边，再写用户法线：反过来写可能被改边时的法线重算覆盖掉
        smooth_copied, smooth_total = _copy_edge_smooth_flags(smooth_src, dst_shape)
    # 源顶点法线（按顶点平均其所有面顶点法线）；多源合并成一个点云，gid 全局唯一
    src_pos = {}
    v_norm = {}
    offset = 0
    for s, spos in src_positions:
        src_n = _fwn_read_normals(s, space)
        per_v = {}
        for (v, f), n in src_n.items():
            per_v.setdefault(v, []).append(n)
        for v, p in spos.items():
            gid = offset + v
            src_pos[gid] = p
            arr = per_v.get(v)
            if arr:
                v_norm[gid] = _norm3([sum(n[i] for n in arr) for i in range(3)])
        offset += (max(spos.keys()) + 1) if spos else 0
    # 源顶点建均匀网格，查询只扫邻近格（O(目标面顶点×源顶点) → 近似 O(n)）
    cell = _grid_cell_size(src_pos)
    grid = _build_vertex_grid(src_pos, cell)
    # 目标每个面顶点：按位置匹配源顶点法线
    cur = _fwn_read_normals(dst_shape,
                            om.MSpace.kObject if by_local else om.MSpace.kWorld)
    new = {}
    for (v, f), old in cur.items():
        p = dst_pos.get(v)
        if not p:
            new[(v, f)] = old
            continue
        near = _nearest_in_grid(grid, p, cell, radius)
        if radius > 0 and not near:
            # 半径内无点 → 回退最近顶点（原算法行为）
            near = _nearest_in_grid(grid, p, cell, 0.0)
            target = v_norm.get(near[0][0], (0, 0, 1)) if near else (0, 0, 1)
        elif radius > 0:
            total_w = sum(1.0 / (dist ** 0.5 + 1e-8) for sid, dist in near)
            acc = [0.0, 0.0, 0.0]
            for sid, dist in near:
                w = 1.0 / (dist ** 0.5 + 1e-8) / total_w
                n = v_norm.get(sid, (0, 0, 1))
                for i in range(3):
                    acc[i] += n[i] * w
            target = _norm3(acc)
        else:
            # radius=0：直接取最近顶点法线（原算法不加权）
            target = v_norm.get(near[0][0], (0, 0, 1)) if near else (0, 0, 1)
        new[(v, f)] = _fwn_blend(old, target, blend_pct)
    _fwn_unfreeze(dst_shape)
    written = _fwn_write_normals(
        dst_shape, new, om.MSpace.kObject if by_local else om.MSpace.kWorld)
    TRANSFER_INFO["smooth_copied"] = smooth_copied
    TRANSFER_INFO["smooth_total"] = smooth_total
    return written


def _normal_result(text, color="info"):
    field = NORMAL_FIELDS.get("result")
    if field and cmds.textField(field, exists=True):
        cmds.textField(field, edit=True, text=text,
                       backgroundColor=COLORS.get(color, COLORS["info"]))


def _run_normal(mode):
    """法线按钮回调：生成或清除用户法线；整批可 Ctrl+Z 一次撤销。"""
    try:
        meshes = _meshes()
        if not meshes:
            _normal_result(u"未选网格")
            return
        cmds.undoInfo(openChunk=True, chunkName=u"IFW法线")
        try:
            if mode == "generate":
                use_area = bool(cmds.checkBox(NORMAL_FIELDS["use_area"], query=True, value=True))
                use_angle = bool(cmds.checkBox(NORMAL_FIELDS["use_angle"], query=True, value=True))
                capture = bool(cmds.checkBox(NORMAL_FIELDS["capture"], query=True, value=True))
                dominant_on = bool(cmds.checkBox(NORMAL_FIELDS["dominant"], query=True, value=True))
                auto_smooth = bool(cmds.checkBox(NORMAL_FIELDS["auto_smooth"], query=True, value=True))
                smooth_angle = float(cmds.floatField(
                    NORMAL_FIELDS["smooth_angle"], query=True, value=True))
                dominant_ratio = None
                if capture:
                    dominant_ratio = 0.0
                elif dominant_on:
                    dominant_ratio = float(cmds.floatField(
                        NORMAL_FIELDS["ratio"], query=True, value=True))
                # IFW_HN 参数（仅字段存在时读取，兼容旧界面）
                hn_mode = False
                hn_area_power = hn_dominant_mult = hn_area_mult = hn_follow_angle = None
                hn_follow = False
                if "hn_mode" in NORMAL_FIELDS:
                    hn_mode = bool(cmds.checkBox(NORMAL_FIELDS["hn_mode"], query=True, value=True))
                if hn_mode:
                    hn_area_power = float(cmds.floatField(NORMAL_FIELDS["hn_area_power"], query=True, value=True))
                    hn_dominant_mult = float(cmds.floatField(NORMAL_FIELDS["hn_dominant_mult"], query=True, value=True))
                    hn_area_mult = float(cmds.floatField(NORMAL_FIELDS["hn_area_mult"], query=True, value=True))
                    hn_follow_angle = float(cmds.floatField(NORMAL_FIELDS["hn_follow_angle"], query=True, value=True))
                    hn_follow = bool(cmds.checkBox(NORMAL_FIELDS["hn_follow"], query=True, value=True))
                total = 0
                face_total = 0
                _FWN_WARN[:] = []
                for shape in meshes:
                    n_normals, n_faces = _fwn_apply_mesh(
                        shape, use_area, use_angle, dominant_ratio, auto_smooth, smooth_angle,
                        hn_mode, hn_area_power, hn_dominant_mult, hn_area_mult,
                        hn_follow, hn_follow_angle)
                    total += n_normals
                    face_total += n_faces
                text = u"已处理 %d 物体 / %d 面 / %d 条法线" % (len(meshes), face_total, total)
                if _FWN_WARN:
                    text += u"（%s）" % u"；".join(_FWN_WARN[:2])
            elif mode == "transfer":
                src = (NORMAL_FIELDS.get("transfer_src") or [])
                if not src:
                    _normal_result(u"未拾取源模型", "bad")
                    return
                by_local = bool(cmds.checkBox(
                    NORMAL_FIELDS["transfer_local"], query=True, value=True))
                smooth = bool(cmds.checkBox(
                    NORMAL_FIELDS["transfer_smooth"], query=True, value=True))
                radius = float(cmds.floatField(
                    NORMAL_FIELDS["transfer_radius"], query=True, value=True))
                bp = float(cmds.floatField(
                    NORMAL_FIELDS["transfer_blend"], query=True, value=True))
                src_shapes = _meshes_of(src)
                if not src_shapes:
                    _normal_result(u"源非网格", "bad")
                    return
                total = 0
                soft_copied = 0
                soft_total = 0
                for shape in meshes:
                    TRANSFER_INFO.clear()
                    # 全部源一起提供法线参考；只有一个源时等价于单源传入
                    r = ifw_transfer_normals(
                        src_shapes, shape, by_local, smooth, radius, bp)
                    if r < 0:
                        _normal_result(u"源与目标拓扑不一致,拒绝传递", "bad")
                        return
                    total += r
                    soft_copied += TRANSFER_INFO.get("smooth_copied", 0)
                    soft_total += TRANSFER_INFO.get("smooth_total", 0)
                src_txt = (u"（源 %d 个）" % len(src_shapes)) if len(src_shapes) > 1 else u""
                if smooth and soft_total:
                    text = u"传递法线完成 %d 物体 / %d 条%s（光滑组 %d/%d 条）" % (
                        len(meshes), total, src_txt, soft_copied, soft_total)
                else:
                    text = u"传递法线完成 %d 物体 / %d 条%s" % (len(meshes), total, src_txt)
                NORMAL_FIELDS["transfer_src"] = []
            else:
                # 方法2——解锁前先从锁定法线反推软边，解锁后只软化这些边，
                # 避免默认重算把已有的软硬边数据全部抹平（全硬边）。
                soft_total = 0
                edge_total = 0
                skip_total = 0
                for shape in meshes:
                    soft_edges, n_edges, n_skip = _collect_soft_edges(shape)
                    edge_total += n_edges
                    skip_total += n_skip
                    # 先解锁（还原默认法线），再把识别出的软边软化回去
                    cmds.polyNormalPerVertex(shape, unFreezeNormal=True)
                    if soft_edges:
                        cmds.polySoftEdge(
                            ["%s.e[%d]" % (shape, e) for e in soft_edges],
                            angle=180)
                    soft_total += len(soft_edges)
                if skip_total:
                    text = u"已清除 %d 物体 / 还原软边 %d/%d 条(跳过%d非流形)" % (
                        len(meshes), soft_total, edge_total, skip_total)
                else:
                    text = u"已清除 %d 物体 / 还原软边 %d/%d 条" % (
                        len(meshes), soft_total, edge_total)
        finally:
            cmds.undoInfo(closeChunk=True)
        _normal_result(text, "ok")
    except Exception as exc:
        _normal_result(u"失败:%s" % _safe_text(exc)[:18], "bad")


# 常用工具清单：2 列按钮，label 与回调一一对应
TOOLS = [
    (u"名称空间编辑器", tool_namespace_editor),
    (u"颜色集编辑器",   tool_color_set_editor),
    (u"文件路径编辑器", tool_file_path_editor),
    (u"删除属性",       tool_delete_attribute),
    (u"硬边（颜色）",    tool_hard_edge_color),
    (u"显示顶点法线",    tool_toggle_vertex_normals),
    (u"删除未使用材质球",  tool_delete_unused_nodes),
]

# 返回 label 的工具（toggle 类）在执行后据此刷新按钮文字
TOOL_LABEL_FUNCS = set([tool_toggle_vertex_normals])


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

    ("uv_channels",  u"UV通道量",  "check",  det_uv_channels,    "uv"),
    ("uv3_density",  u"3U精度",    "check",  det_uv3_density,    "uv"),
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
                "uv2_overlap", "uv_gap"])


def _items_of_group(group):
    """按 group 字段取出检测项（保持 ITEMS 里的定义顺序）。"""
    return [e for e in ITEMS if e[4] == group]


def _display_text(key, kind, level, text):
    """判断类只显示 正常/需调整；信息类与操作项保留原文本；info 保留提示。"""
    if key in VALUE_KEYS or level == "info":
        return text
    return u"正常" if level == "ok" else u"需调整"


def _run_item(key, ctx=None):
    entry = [e for e in ITEMS if e[0] == key][0]
    kind = entry[2]
    func = entry[3]
    if kind == "axis":
        _run_axis()
        return
    try:
        # 统一调用：所有 det_*（含场景级）均接收 meshes；场景级内部忽略该参数。
        meshes = _meshes()
        if not (meshes or key in SCENE_KEYS):
            res = ("info", u"未选网格")
        elif ctx is not None and key in CTX_KEYS:
            res = func(meshes, ctx)
        else:
            res = func(meshes)
    except Exception as exc:
        # 不调用 str(exc)：Py2 下中文异常消息会按 ascii 编码再次抛 UnicodeEncodeError
        res = ("info", u"检测失败[%s]:%s" % (entry[1], _safe_text(exc)[:24]))
    level, text = res
    display = _display_text(key, kind, level, text)
    cmds.textField(RESULT_FIELDS[key], edit=True, text=display, backgroundColor=COLORS[level])


def _gap_set_thr_field(field, value):
    """程序化写阈值浮点框：静默，避免触发 changeCommand 取消「跟随预设」。"""
    global _GAP_SUPPRESS
    _GAP_SUPPRESS = True
    try:
        cmds.floatField(field, edit=True, value=value)
    except Exception:
        pass
    finally:
        _GAP_SUPPRESS = False


def _gap_mark_stale():
    """标记 UV间距 结果已过期：只改提示文字，不跑检测。

    切分辨率/阈值/跟随开关时不自动重跑检测——间距计算是 UV 检查里
    最重的一项（岛对 × 边对的纯 Python 双循环），每切一次控件就卡一次。
    只更新状态，结果框提示「需点UV检查重算」，实际数据由顶部按钮触发。

    """
    field = RESULT_FIELDS.get("uv_gap")
    if not field:
        return
    try:
        cmds.textField(field, edit=True, text=u"需点UV检查重算",
                       backgroundColor=COLORS["info"])
    except Exception:
        pass


def _gap_tex_changed(*_args):
    """贴图分辨率下拉回调：更新分辨率；若「跟随预设」开着，阈值同步换成
    该分辨率的预设值。只更新状态，不跑检测（见 _gap_mark_stale）。"""
    global UV_GAP_TEX_PX, UV_GAP_PX_VALUE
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
    if UV_GAP_FOLLOW:
        preset = UV_GAP_PX_PRESETS.get(int(UV_GAP_TEX_OPTIONS[idx]), UV_GAP_PX_DEFAULT)
        UV_GAP_PX_VALUE = float(preset)
        thr = GAP_FIELDS.get("px_thr")
        if thr and cmds.floatField(thr, exists=True):
            _gap_set_thr_field(thr, UV_GAP_PX_VALUE)
    _gap_mark_stale()


def _gap_thr_changed(*_args):
    """阈值浮点框回调：用户手动改阈值 → 视为放弃「跟随预设」，保留手填值。
    只更新状态，不跑检测（见 _gap_mark_stale）。"""
    global UV_GAP_PX_VALUE, UV_GAP_FOLLOW, _GAP_SUPPRESS
    if _GAP_SUPPRESS:
        return
    field = GAP_FIELDS.get("px_thr")
    if not field:
        return
    try:
        val = float(cmds.floatField(field, query=True, value=True))
    except Exception:
        return
    UV_GAP_PX_VALUE = max(0.0, val)
    if UV_GAP_FOLLOW:
        UV_GAP_FOLLOW = False
        cb = GAP_FIELDS.get("follow")
        if cb and cmds.checkBox(cb, exists=True):
            _GAP_SUPPRESS = True
            try:
                cmds.checkBox(cb, edit=True, value=False)
            except Exception:
                pass
            finally:
                _GAP_SUPPRESS = False
    _gap_mark_stale()


def _gap_follow_toggle(*_args):
    """「跟随预设」开关：开 → 立即套用当前分辨率的预设阈值；关 → 保留手填值。
    只更新状态，不跑检测（见 _gap_mark_stale）。"""
    global UV_GAP_FOLLOW, UV_GAP_PX_VALUE
    cb = GAP_FIELDS.get("follow")
    if not cb:
        return
    try:
        UV_GAP_FOLLOW = bool(cmds.checkBox(cb, query=True, value=True))
    except Exception:
        UV_GAP_FOLLOW = False
    if UV_GAP_FOLLOW:
        preset = UV_GAP_PX_PRESETS.get(int(UV_GAP_TEX_PX), UV_GAP_PX_DEFAULT)
        UV_GAP_PX_VALUE = float(preset)
        thr = GAP_FIELDS.get("px_thr")
        if thr and cmds.floatField(thr, exists=True):
            _gap_set_thr_field(thr, UV_GAP_PX_VALUE)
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


def _run_item_deferred(key, ctx):
    """单项检查的执行包装：跑完刷新界面，让结果逐项出现。"""
    try:
        _run_item(key, ctx=ctx)
    except Exception:
        pass
    try:
        cmds.refresh()
    except Exception:
        pass


def _schedule_item(key, ctx):
    """把单项检查排到主线程空闲时执行（executeDeferred）。

    体验：逐项排进主线程空闲队列，界面能继续刷新、结果逐项出现，
    执行顺序不变，cmds 调用仍然全部发生在主线程（Maya 的 cmds 不是线程安全的）。
    （整个批量检查放在一个同步循环里跑完时，模型一复杂 Maya 就假死、
    窗口也没响应。）
    """
    try:
        import maya.utils
        maya.utils.executeDeferred(_run_item_deferred, key, ctx)
        return
    except Exception:
        pass
    _run_item_deferred(key, ctx)


def _run_group(want_uv):
    """统一批量调度：want_uv=True 只跑 UV 分组项，False 跑其余项。

    分组来源为 ITEMS 的 group 字段；同一批共用一个 UV 上下文缓存（_UvCtx），
    UV 数据只读一遍。

    """
    ctx = _UvCtx()
    for e in ITEMS:
        if (e[4] == "uv") != want_uv:
            continue
        _schedule_item(e[0], ctx)


def _run_uv():
    """只跑 UV 分区 7 项（1U填充率 / UV通道量 / 3U精度 / 2U反转 / 2U溢出 / 2U重叠 / UV间距）。"""
    _run_group(True)


def _run_all():
    """检查模型：按用户要求不含 UV 项，跑模型网格 + 坐标 + 材质 + 轴显示。"""
    _run_group(False)


def _clear():
    """清空全部结果框。

    结果框（含法线结果框、系统属性框）一并清空。
    防护面板显示的是状态而不是检查结果，这里重新回读状态而不是抹成空白。

    """
    for key in RESULT_FIELDS:
        cmds.textField(RESULT_FIELDS[key], edit=True, text=u"—", backgroundColor=COLORS["info"])
    for axis in ("x", "y", "z"):
        if axis in AXIS_FIELDS:
            cmds.textField(AXIS_FIELDS[axis], edit=True, text=u"—",
                           backgroundColor=COLORS["info"])
    field = NORMAL_FIELDS.get("result")
    if field and cmds.textField(field, exists=True):
        cmds.textField(field, edit=True, text=u"—", backgroundColor=COLORS["info"])
    _system_result(u"—", "info")
    try:
        _virus_refresh()
    except Exception:
        pass


def _system_result(text, color="info"):
    """系统属性结果框显示（复用 COLORS 配色）。"""
    field = SYSTEM_FIELDS.get("result")
    if field and cmds.textField(field, exists=True):
        cmds.textField(field, edit=True, text=text,
                       backgroundColor=COLORS.get(color, COLORS["info"]))


def _check_units(*_args):
    """单位检查：读取 Maya 当前线性/角度/时间单位并显示。异常安全，不改场景。"""
    try:
        linear = cmds.currentUnit(query=True, linear=True)
        angle = cmds.currentUnit(query=True, angle=True)
        time_u = cmds.currentUnit(query=True, time=True)
        _system_result(u"线性:%s 角度:%s 时间:%s" % (linear, angle, time_u), "ok")
    except Exception as exc:
        _system_result(u"单位检查失败:%s" % _safe_text(exc)[:24], "bad")


def _check_autosave(*_args):
    """自动保存检查：读取 Maya 自动保存是否启用及间隔秒数。异常安全，不改设置。"""
    try:
        enabled = bool(cmds.autoSave(query=True, enable=True))
        interval = cmds.autoSave(query=True, interval=True)
        if enabled:
            _system_result(u"自动保存:已启动(每%s秒)" % interval, "ok")
        else:
            _system_result(u"自动保存:未启动(间隔%s秒)" % interval, "warn")
    except Exception as exc:
        _system_result(u"自动保存检查失败:%s" % _safe_text(exc)[:24], "bad")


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


def _virus_write_guard(guard):
    """解码内嵌源码写出。已存在更新版本时不覆盖（防降级）。
    返回 (bytes, action, old_ver, new_ver)，action = written / newer。"""
    data = base64.b64decode(VIRUS_GUARD_B64)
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

    共五组 —— 节点名 / 特征串 / 文件名 / 模式词 / 强特征。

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
                tuple(getattr(g, "BAD_STRONG_MARKS", VIRUS_SCAN_STRONG)))
    return (VIRUS_SCAN_NODES, VIRUS_SCAN_MARKS, VIRUS_SCAN_FILES,
            VIRUS_SCAN_PATTERNS, VIRUS_SCAN_STRONG)


def _virus_scene_suspects(node_set, mark_set, pattern_set=None):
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
            emb = _virus_src_version(base64.b64decode(VIRUS_GUARD_B64))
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
        node_set, mark_set, file_set, pattern_set, strong_set = _virus_sig_sets()
        bad_nodes, suspect_nodes = _virus_scene_suspects(
            node_set, mark_set, pattern_set)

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
        node_set, mark_set, file_set, pattern_set, strong_set = _virus_sig_sets()
        suspects, suspect_nodes = _virus_scene_suspects(
            node_set, mark_set, pattern_set)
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

# ---- 专业优化：Maya polyReduce 封装（保留历史、可撤销）----
OPT_DEFAULTS = {
    "level_mode": 0,        # 0=按百分比 1=按顶点数
    "percent": 100.0,
    "vertex_count": 0,
    "border_mode": 1,       # 0=压缩 1=保护 2=排除
    "keep_mat": True,       # 官方默认 on
    "keep_tex": False,      # 官方默认 off
    "uv_weight": 0.5,       # keepMapBorderWeight，官方默认 0.5
    "keep_vcolor": False,
    "color_weight": 0.5,    # keepColorBorderWeight，官方默认 0.5
    "keep_normal": False,   # 官方默认 off
    "normal_mode": 1,       # 0=压缩 1=保护 2=排除
    "normal_weight": 0.5,   # keepHardEdgeWeight / keepCreaseEdgeWeight
    "merge_vert": False,
    "merge_vert_tol": 0.0,  # 物体空间包围盒最大边的百分比
    "merge_face": False,
    "merge_face_tol": 0.0,  # 度
    "symmetry": 0,          # 0=无 1=XY 2=YZ 3=XZ
    "sym_tol": 0.01,        # 官方默认 0.01（物体空间距离）
    "prevent_flip": True,   # preserveTopology：保持流形拓扑
    "sharpness": 0.0,       # 细节锐度，官方默认 0
    "favor_compact": True,  # 收藏精简面：keepQuadsWeight=1.0 走四边形专用精简
    "lock_vertex": False,   # 锁定顶点位置：锁定顶点所在的面不参与精简
}


def _opt_mesh_stats(meshes, triangles=False):
    """统计网格顶点数/面数，只读。

    triangles=True 时面数按三角面算：收藏精简面输出的是四边形面，
    按三角面统计才能和「前」保持同一口径。
    """
    v = f = 0
    for s in (meshes or []):
        try:
            v += int(cmds.polyEvaluate(s, vertex=True))
            if triangles:
                f += int(cmds.polyEvaluate(s, triangle=True))
            else:
                f += int(cmds.polyEvaluate(s, face=True))
        except Exception:
            continue
    return v, f


def _opt_mesh_stats_full(meshes):
    """一次统计顶点数、真实面数与三角面数（只读）。"""
    v = f = t = 0
    for s in (meshes or []):
        try:
            v += int(cmds.polyEvaluate(s, vertex=True))
            f += int(cmds.polyEvaluate(s, face=True))
            t += int(cmds.polyEvaluate(s, triangle=True))
        except Exception:
            continue
    return v, f, t


def _opt_radio_index(btn_key, default=0):
    """取 radio 组当前选中的序号；查不到就用 default。

    直接查各 radioButton 自身的 select 状态，不比对 radioCollection 的返回值
    ——后者是全路径名，与创建时存的短名未必相等，会把判断搞反。
    """
    for i, b in enumerate(OPT_FIELDS.get(btn_key) or []):
        try:
            if cmds.radioButton(b, query=True, select=True):
                return i
        except Exception:
            continue
    return default


def _opt_read_ui():
    """从专业优化面板读取当前参数，缺省回落到 OPT_DEFAULTS。"""
    p = dict(OPT_DEFAULTS)

    def fval(key):
        f = OPT_FIELDS.get(key)
        if not f:
            return p[key]
        try:
            return float(cmds.floatField(f, query=True, value=True))
        except Exception:
            return p[key]

    def ival(key):
        f = OPT_FIELDS.get(key)
        if not f:
            return p[key]
        try:
            return int(cmds.intField(f, query=True, value=True))
        except Exception:
            return p[key]

    def cval(key):
        f = OPT_FIELDS.get(key)
        if not f:
            return p[key]
        try:
            return bool(cmds.checkBox(f, query=True, value=True))
        except Exception:
            return p[key]

    def mval(key):
        f = OPT_FIELDS.get(key)
        if not f:
            return p[key]
        try:
            return int(cmds.optionMenu(f, query=True, select=True)) - 1
        except Exception:
            return p[key]

    for k in ("percent", "uv_weight", "color_weight", "normal_weight",
              "merge_vert_tol", "merge_face_tol", "sym_tol", "sharpness"):
        p[k] = fval(k)
    p["level_mode"] = _opt_level_mode()
    p["border_mode"] = _opt_radio_index("border_btns", OPT_DEFAULTS["border_mode"])
    p["normal_mode"] = _opt_radio_index("normal_btns", OPT_DEFAULTS["normal_mode"])
    for k in ("vertex_count", "symmetry"):
        p[k] = ival(k) if k == "vertex_count" else mval(k)
    for k in ("keep_mat", "keep_tex", "keep_vcolor", "keep_normal",
              "merge_vert", "merge_face", "prevent_flip",
              "favor_compact", "lock_vertex"):
        p[k] = cval(k)
    return p


# 优化级别模式：0=顶点%，1=顶点数。没有 radio，改哪个框就以哪个为准（Max 行为）。
_OPT_LEVEL_MODE = [0]


def _opt_level_mode():
    """当前优化级别模式：0=顶点%，1=顶点数。

    布局采用 Max 那种「输入框 + 标签」两行、去掉 radio，模式由最后一次
    编辑的框决定：改顶点%框 → 0，改顶点数框 → 1。两个框都常驻可编辑，
    不会有 radio 选中态与输入框启用态错位的可能。
    """
    return _OPT_LEVEL_MODE[0]


def _opt_clamp01(v):
    """把数值夹到 0..1（权重类参数的统一入口）。"""
    try:
        v = float(v)
    except Exception:
        return 0.0
    if v < 0.0:
        return 0.0
    if v > 1.0:
        return 1.0
    return v


def _opt_reduce_kwargs(p):
    """把面板参数翻译成 polyReduce 参数，口径按 Autodesk 官方 polyReduce 文档。

    工具固定用 version=1（Softimage 新算法）：只有新算法下 termination /
    vertexCount / keep*Weight / preserveTopology / sharpness / 对称 才参与计算；
    旧算法专属参数（compactness、uvWeights、colorWeights、keepOriginalVertices、
    border、line、detail）一律不下发。

    所有开关都写成显式值（含 False）：节点是复用的，只在勾选时才下发参数的话，
    用户取消勾选后节点仍留着旧值，开关就再也关不掉。
    """
    kw = {"constructionHistory": True, "replaceOriginal": True, "version": 1}

    # 优化级别：百分比=保留比例（换算成 Maya 的删除比例）；顶点数=保留顶点数。
    if p.get("level_mode") == 1 and int(p.get("vertex_count", 0)) > 0:
        kw["termination"] = 1
        kw["vertexCount"] = int(p["vertex_count"])
    else:
        kw["termination"] = 0
        keep = max(0.0, min(100.0, float(p.get("percent", 100.0))))
        kw["percentage"] = 100.0 - keep

    # 边界三档（官方 Feature Preservation 的边界项）：
    #   压缩 Crunch  = 不保留边界 → keepBorder=False
    #   保护 Protect = 尽量保留 → keepBorder=True + 权重 0.5（官方默认）
    #   排除 Exclude = 完全保留边界顶点 → keepBorder=True + 权重 1.0
    bm = int(p.get("border_mode", 1))
    kw["keepBorder"] = bool(bm > 0)
    kw["keepBorderWeight"] = 1.0 if bm == 2 else 0.5

    # 材质 / UV / 顶点颜色：勾选=保留该类边界，权重单独给（0..1）。
    kw["keepFaceGroupBorder"] = bool(p.get("keep_mat"))
    kw["keepFaceGroupBorderWeight"] = 1.0
    kw["keepMapBorder"] = bool(p.get("keep_tex"))
    kw["keepMapBorderWeight"] = _opt_clamp01(p.get("uv_weight", 0.5))
    kw["keepColorBorder"] = bool(p.get("keep_vcolor"))
    kw["keepColorBorderWeight"] = _opt_clamp01(p.get("color_weight", 0.5))

    # 法线：Maya 保护的是网格里已标为硬边/折痕的边，没有角度阈值参数。
    #   压缩法线 = 不保护硬边/折痕
    #   保护法线 = 按权重保护
    #   排除法线 = 权重 1.0，完全钉住
    nm = int(p.get("normal_mode", 1))
    if p.get("keep_normal") and nm > 0:
        w = 1.0 if nm == 2 else _opt_clamp01(p.get("normal_weight", 0.5))
        kw["keepHardEdge"] = True
        kw["keepCreaseEdge"] = True
        kw["keepHardEdgeWeight"] = w
        kw["keepCreaseEdgeWeight"] = w
    else:
        kw["keepHardEdge"] = False
        kw["keepCreaseEdge"] = False
        kw["keepHardEdgeWeight"] = 0.5
        kw["keepCreaseEdgeWeight"] = 0.5

    # 高级选项：防止翻转=preserveTopology（保持流形拓扑、别让破洞被封）；
    # 细节锐度=sharpness（新算法下小细节的保留力度）；
    # 收藏精简面=keepQuadsWeight——官方置 1.0 时启用四边形专用精简算法，
    # 输出以规整四边形面为主；官方同时说明该算法会忽略对称设置。
    kw["preserveTopology"] = bool(p.get("prevent_flip", True))
    kw["sharpness"] = _opt_clamp01(p.get("sharpness", 0.0))
    kw["keepQuadsWeight"] = 1.0 if p.get("favor_compact") else 0.0

    # 对称：命令层用官方 flag（useVirtualSymmetry / symmetryPlaneX/Y/Z/W /
    # symmetryTolerance），节点层由 _opt_apply_node_extras 再写一遍，
    # 这样不重建节点也能改对称设置。
    sym = int(p.get("symmetry", 0))
    sx, sy, sz = {1: (0.0, 0.0, 1.0),
                  2: (1.0, 0.0, 0.0),
                  3: (0.0, 1.0, 0.0)}.get(sym, (0.0, 0.0, 0.0))
    kw["useVirtualSymmetry"] = 2 if sym > 0 else 0
    kw["symmetryPlaneX"] = sx
    kw["symmetryPlaneY"] = sy
    kw["symmetryPlaneZ"] = sz
    kw["symmetryPlaneW"] = 0.0
    kw["symmetryTolerance"] = max(0.0, float(p.get("sym_tol", 0.01)))

    # 缓存中间精简结果：官方文档写明新算法（version=1）下推荐开启，
    # 反复调参时省掉重算，代价是多占内存。
    # 别和另一个 caching 开关混：caching 是「所有属性都不重算」，
    # 输入变了还沿用旧结果；工具不写它。
    kw["cachingReduce"] = True
    return kw

# ---- 基线（非破坏性反复优化）----
# 对齐 Max ProOptimizer：点「计算」= 初始化一条「三角化 → polyReduce」历史链，
# 之后每次改参数只改这条链上 polyReduce 节点的属性，永远从原始网格重算，
# 所以能反复来回调百分比/顶点数而不累积破坏。塌陷（删除历史）才固化成真实网格。
# 节点上打自定义属性 mmcOptBase 作标记，context/重新拖入后仍能靠扫描历史找回。
_OPT_BASE_ATTR = "mmcOptBase"          # 打在 polyReduce 节点上的基线标记
_OPT_TRI_ATTR = "mmcOptTri"            # 打在 polyTriangulate 节点上的标记
_OPT_MERGE_ATTR = "mmcOptMerge"        # 打在合并顶点/合面节点上的标记（还原时一起删）
_OPT_MERGE_ANGLE = "mmcOptMergeAngle"  # 合面用的夹角阈值（double）
_OPT_MERGE_ON = "mmcOptMergeOn"        # 合面开关状态（bool）
_OPT_COMPACT_ATTR = "mmcOptCompact"    # 基线链是不是「收藏精简面」形态（bool）
_OPT_ORIG_V = "mmcOptOrigV"            # 基线建立前的原始顶点数（int）
_OPT_ORIG_F = "mmcOptOrigF"            # 基线建立前的原始三角面数（int）
_OPT_ORIG_FACE = "mmcOptOrigFace"      # 基线建立前的原始真实面数（int）
_OPT_MERGE_BATCH = 64                 # 合面一次删几条边（一批互不共面）

# 这些是写进 polyReduce 节点的属性（constructionHistory / replaceOriginal
# 是命令参数、不是节点属性，写参数时要排除）。
# 只列新算法（version=1）下真正参与计算的属性：旧算法专属的 compactness /
# uvWeights / colorWeights / keepOriginalVertices / border / line / detail
# 在新算法下不参与计算，写了也没有效果。
_OPT_NODE_ATTRS = (
    "version", "termination", "percentage", "vertexCount",
    "keepBorder", "keepBorderWeight",
    "keepFaceGroupBorder", "keepFaceGroupBorderWeight",
    "keepMapBorder", "keepMapBorderWeight",
    "keepColorBorder", "keepColorBorderWeight",
    "keepHardEdge", "keepHardEdgeWeight",
    "keepCreaseEdge", "keepCreaseEdgeWeight",
    "sharpness", "preserveTopology", "keepQuadsWeight", "cachingReduce",
)


def _opt_find_reduce_node(shape):
    """在该 shape 的历史里找本工具建的基线 polyReduce 节点；没有返回 None。"""
    try:
        hist = cmds.listHistory(shape) or []
    except Exception:
        return None
    for h in hist:
        try:
            if (cmds.nodeType(h) == "polyReduce" and
                    cmds.attributeQuery(_OPT_BASE_ATTR, node=h, exists=True)):
                return h
        except Exception:
            continue
    return None


def _opt_mark(node, attr):
    """给节点打布尔标记（幂等）。"""
    try:
        if not cmds.attributeQuery(attr, node=node, exists=True):
            cmds.addAttr(node, longName=attr, attributeType="bool")
        cmds.setAttr(node + "." + attr, True)
    except Exception:
        pass


def _opt_set_node_bool(node, attr, val):
    """给节点写一个布尔属性；属性不存在时先建。"""
    try:
        if not cmds.attributeQuery(attr, node=node, exists=True):
            cmds.addAttr(node, longName=attr, attributeType="bool")
        cmds.setAttr(node + "." + attr, bool(val))
        return True
    except Exception:
        return False


def _opt_chain_compact_state(shape):
    """读基线链是不是「收藏精简面」形态；没有基线链返回 None。"""
    rn = _opt_find_reduce_node(shape)
    if not rn:
        return None
    try:
        if not cmds.attributeQuery(_OPT_COMPACT_ATTR, node=rn, exists=True):
            return False
        return bool(cmds.getAttr(rn + "." + _OPT_COMPACT_ATTR))
    except Exception:
        return None


def _opt_ensure_triangulated(shape):
    """给 shape 补一条三角化历史节点，已经有就不动。

    ProOptimizer 的输出是三角面，基线链里三角化必须排在减面之前。
    单独拆出来是为了统计「前」面数时也能先保证口径一致：首轮还没有基线
    节点，统计发生在建基线之前，不先三角化的话「前」是四边形面数、
    「后」是三角面数，四边形模型会显示「前 6 / 后 12」这种假涨。
    """
    try:
        for h in (cmds.listHistory(shape) or []):
            try:
                if cmds.nodeType(h) == "polyTriangulate" and \
                        cmds.attributeQuery(_OPT_TRI_ATTR, node=h, exists=True):
                    return True
            except Exception:
                continue
        tri = cmds.polyTriangulate(shape, constructionHistory=True)
        if tri:
            _opt_mark(tri[0], _OPT_TRI_ATTR)
            return True
    except Exception:
        pass
    return False


def _opt_prepare_baseline(shape, kw, compact=False):
    """确保 shape 有一条基线链，返回 polyReduce 节点。

    基线链有两种形态：
      * 三角化 → polyReduce（默认）：ProOptimizer 的输出是三角面，
        「前/后」统一按三角面统计。
      * polyReduce 直接接原网格（收藏精简面）：官方 keepQuadsWeight 的四边形
        专用精简算法要有四边形才起作用，全三角输入下它不产生任何差异。
    之后：直接复用，绝不新建节点——这是「反复改不累积破坏」的关键。
    """
    rn = _opt_find_reduce_node(shape)
    if rn:
        return rn
    # 记录原始顶点数（三角化不改顶点数，何时读都一样），供结果框「前」显示；
    # 它必须始终是原始网格的数，不是被减面后的当前数，否则反复调时「前」一路跟着掉。
    try:
        ov = int(cmds.polyEvaluate(shape, vertex=True))
    except Exception:
        ov = 0
    # 原始真实面数要在三角化之前取：三角化把四边形拆成三角形，
    # 之后再取只剩三角面数，结果框的「前」会偏大。
    try:
        of_face = int(cmds.polyEvaluate(shape, face=True))
    except Exception:
        of_face = 0
    if not compact:
        # 三角化：ProOptimizer 的输出就是三角面；保留信息由 keep* 参数在 reduce 阶段控制。
        # 只在还没三角化过时做，避免重复堆历史节点。
        _opt_ensure_triangulated(shape)
    # 「前」面数按三角面算：与「后」面数同为三角面口径，
    # 否则四边形模型会显示「前1400→后2800」这种假涨（其实只是被三角化了）。
    try:
        of = int(cmds.polyEvaluate(shape, triangle=True))
    except Exception:
        of = 0
    # 建基线 polyReduce 节点：写入全部参数，构造历史保留（可撤销、可反复改）。
    init = dict(kw)
    init["constructionHistory"] = True
    init["replaceOriginal"] = True
    # 异常不吞：让 _opt_run 显示失败原因（例如 flag 名写错）。
    made = cmds.polyReduce(shape, **init)
    # 用命令返回值定位自己刚建的节点；拿不到才退到扫描历史，且只在
    # 「恰好有一个未标记的 polyReduce」时才认——用户自己建过 polyReduce 时
    # 认错会让「还原」把用户的节点删掉。
    rn = None
    if isinstance(made, (list, tuple)):
        made = made[0] if made else None
    if made:
        try:
            if cmds.objExists(made):
                rn = made
        except Exception:
            rn = None
    if rn is None:
        cands = []
        for h in (cmds.listHistory(shape) or []):
            try:
                if cmds.nodeType(h) == "polyReduce" and \
                        not cmds.attributeQuery(_OPT_BASE_ATTR, node=h, exists=True):
                    cands.append(h)
            except Exception:
                continue
        if len(cands) == 1:
            rn = cands[0]
    if rn:
        _opt_mark(rn, _OPT_BASE_ATTR)
        _opt_set_node_bool(rn, _OPT_COMPACT_ATTR, bool(compact))
        for attr, val in ((_OPT_ORIG_V, ov), (_OPT_ORIG_F, of),
                          (_OPT_ORIG_FACE, of_face)):
            try:
                if not cmds.attributeQuery(attr, node=rn, exists=True):
                    cmds.addAttr(rn, longName=attr, attributeType="long")
                cmds.setAttr(rn + "." + attr, int(val))
            except Exception:
                pass
    return rn


def _opt_selected_meshes():
    """当前选择对应的网格（物体选择与组件选择都算）。

    「锁定顶点位置」要先选中点/边/面，组件选择里取不到网格，
    这里把组件名解析成所属网格；整个物体被选中时按网格处理。
    """
    out = []
    try:
        sel = cmds.ls(selection=True, long=True) or []
    except Exception:
        sel = []
    for n in sel:
        if "." in n:
            n = n.split(".")[0]
        try:
            nt = cmds.nodeType(n)
        except Exception:
            continue
        if nt == "transform":
            for s in (cmds.listRelatives(n, shapes=True, fullPath=True, ni=True) or []):
                try:
                    if cmds.nodeType(s) == "mesh":
                        out.append(s)
                except Exception:
                    continue
        elif nt == "mesh":
            out.append(n)
    uniq = []
    for x in out:
        if x not in uniq:
            uniq.append(x)
    return uniq


def _opt_vertex_position(shape, vid):
    """读单个顶点的物体空间坐标；读不到返回 None。"""
    try:
        fn, dag = _fn_of(shape)
        p = om.MPoint()
        fn.getPoint(vid, p)
        return (round(p.x, 5), round(p.y, 5), round(p.z, 5))
    except Exception:
        return None


def _opt_shape_key(name):
    """名字的短名（去掉命名空间、路径前缀与组件后缀），用于跨函数对齐。"""
    s = name.split(".")[0]
    return s.split("|")[-1]


def _opt_transform_key(shape):
    """网格所属 transform 的短名。

    组件选择里的名字写的是 transform（transform.vtx[0]），网格本身是 shape，
    两边要按 transform 对齐才认得出是同一个物体。
    """
    try:
        parents = cmds.listRelatives(shape, parent=True, fullPath=True) or []
    except Exception:
        parents = []
    if parents:
        return _opt_shape_key(parents[0])
    return _opt_shape_key(shape)


def _opt_locked_positions_by_shape():
    """当前选择里被选中的组件顶点位置，按所属形状分组（物体空间）。

    选了边或面时取它们的全部顶点；只选了整个物体、没有具体组件时没有锁定点。
    必须按形状分组：顶点位置是物体空间的，同一份坐标喂给另一个模型，
    会把别的模型上位置相同的点也锁上。
    """
    out = {}
    try:
        sel = cmds.ls(selection=True, flatten=True) or []
    except Exception:
        sel = []
    for c in sel:
        if "." not in c:
            continue
        if ".vtx[" in c:
            vs = [c]
        else:
            # 选的是边或面：ls 没有 vertices 这个 flag，用官方转换命令取顶点
            try:
                vs = cmds.polyListComponentConversion(c, toVertex=True) or []
            except Exception:
                vs = []
        for v in vs:
            if ".vtx[" not in v:
                continue
            shape, idx = v.split(".vtx[", 1)
            try:
                vid = int(idx.split("]")[0])
            except Exception:
                continue
            pos = _opt_vertex_position(shape, vid)
            if pos:
                out.setdefault(_opt_shape_key(shape), []).append(pos)
    return out


def _opt_locked_positions():
    """当前选择里被选中的组件顶点位置（物体空间），跨模型合并成一张表。

    锁点要按模型分组时用 _opt_locked_positions_by_shape。
    """
    out = []
    for _key, pts in _opt_locked_positions_by_shape().items():
        out.extend(pts)
    return out


def _opt_reduce_input_mesh(rn):
    """取 polyReduce 节点的输入网格数据，返回面表与顶点连接关系。

    polyReduce 的输入插口是 inputPolymesh，上游是历史节点（合并节点或
    三角化节点），网格数据挂在那个节点的 output 插口上；顺着插口用 API
    取出 MFnMesh，就能拿到输入网格的面数、面-顶点连接关系和顶点坐标。
    精简区域（inputComponents）里的面号就是相对这份网格编号的，
    用的是 Maya 的组件编号（0 基）。
    """
    try:
        ups = cmds.listConnections(rn + ".inputPolymesh", source=True,
                                    destination=False) or []
    except Exception:
        ups = []
    for up in ups:
        try:
            sel = om.MSelectionList()
            sel.add(up)
            mobj = om.MObject()
            # API 1.0 的 getDependNode 第二个参数是输出参数
            sel.getDependNode(0, mobj)
            dfn = om.MFnDependencyNode(mobj)
        except Exception:
            continue
        for attr in ("output", "outputPolymesh", "outputGeometry"):
            try:
                plug = dfn.findPlug(attr, False)
                fn = om.MFnMesh(plug.asMObject())
                n_poly = fn.numPolygons()
                face_verts = []
                edge2face = {}
                v2f = {}
                for i in range(n_poly):
                    arr = om.MIntArray()
                    fn.getPolygonVertices(i, arr)
                    vs = [arr[j] for j in range(arr.length())]
                    face_verts.append(vs)
                    for j in range(len(vs)):
                        a = vs[j]
                        b = vs[(j + 1) % len(vs)]
                        key = (a, b) if a < b else (b, a)
                        edge2face.setdefault(key, []).append(i)
                        v2f.setdefault(a, []).append(i)
                pts = om.MPointArray()
                fn.getPoints(pts)
            except Exception:
                continue
            return {"faces": face_verts, "points": pts,
                    "v2f": v2f, "edge2face": edge2face}
    return None


def _opt_locked_face_ids(mesh, positions, tol=1e-3):
    """在精简输入网格上找出包含锁定顶点的面号（组件编号，0 基）。

    合并与三角化都不移动顶点，按坐标匹配就能把锁定点对应到输入网格，
    再取这些顶点关联的面。

    性能：锁点少时直接扫顶点最快；锁点多时（框选一片顶点）把顶点按容差
    量级分桶，锁点只查相邻的桶，把「逐点两两比」压成近线性。
    """
    faces = set()
    if not positions or not mesh:
        return faces
    pts = mesh["points"]
    v2f = mesh["v2f"]
    if len(positions) <= 2:
        for vid in range(pts.length()):
            p = pts[vid]
            for q in positions:
                if (abs(p.x - q[0]) <= tol and abs(p.y - q[1]) <= tol
                        and abs(p.z - q[2]) <= tol):
                    faces.update(v2f.get(vid, []))
                    break
        return faces
    cell = tol if tol > 1e-6 else 1e-6
    buckets = {}
    for vid in range(pts.length()):
        p = pts[vid]
        key = (int(math.floor(p.x / cell)),
               int(math.floor(p.y / cell)),
               int(math.floor(p.z / cell)))
        buckets.setdefault(key, []).append(vid)
    for q in positions:
        bx = int(math.floor(q[0] / cell))
        by = int(math.floor(q[1] / cell))
        bz = int(math.floor(q[2] / cell))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for vid in buckets.get((bx + dx, by + dy, bz + dz), ()):
                        p = pts[vid]
                        if (abs(p.x - q[0]) <= tol and abs(p.y - q[1]) <= tol
                                and abs(p.z - q[2]) <= tol):
                            faces.update(v2f.get(vid, []))
    return faces


def _opt_dilate_faces(mesh, faces):
    """把锁定面按共边关系向外扩一圈。

    只排除锁点所在的面时，保留区与精简区的交界仍可能被压边，锁点会跟着
    位移；外扩一圈后锁点成为保留区的内部顶点，位置分毫不动。
    """
    out = set(faces)
    if not faces:
        return out
    edge2face = mesh["edge2face"]
    for f in faces:
        vs = mesh["faces"][f]
        for i in range(len(vs)):
            a = vs[i]
            b = vs[(i + 1) % len(vs)]
            key = (a, b) if a < b else (b, a)
            for g in edge2face.get(key, []):
                out.add(g)
    return out


def _opt_face_ranges(exclude, total):
    """把「要排除的面号」之外的面压成区间字符串列表（f[0:10] 形式）。

    逐面写成 f[N] 会让 setAttr 的参数数量随面数膨胀，压缩成连续段后参数很少。
    面号用 Maya 的组件编号（0 基），与 inputComponents 的口径一致。
    """
    keep = sorted(set(range(0, total)) - set(exclude))
    if not keep:
        return []
    segs = []
    start = prev = keep[0]
    for f in keep[1:]:
        if f == prev + 1:
            prev = f
            continue
        segs.append((start, prev))
        start = prev = f
    segs.append((start, prev))
    return [(u"f[%d]" % a) if a == b else (u"f[%d:%d]" % (a, b)) for a, b in segs]


def _opt_apply_locked_region(rn, positions):
    """把锁定顶点所在的面排除在精简区域外，返回 (锁定顶点数, 排除面数)。

    polyReduce 只精简 inputComponents 指定的区域，未指定的面原样保留，
    锁定顶点的位置因此分毫不动。面号必须相对节点输入网格：默认是三角化
    后的网格，收藏精简面时是直接接的原网格。
    """
    if not rn or not positions:
        return (0, 0)
    mesh = _opt_reduce_input_mesh(rn)
    if not mesh:
        return (0, 0)
    locked = _opt_locked_face_ids(mesh, positions)
    if not locked:
        return (0, 0)
    total = len(mesh["faces"])
    exclude = _opt_dilate_faces(mesh, locked)
    n_verts = len(set(positions))
    if len(exclude) >= total:
        # 整张网格都被锁定：不做精简，直接回到原始面数。
        try:
            cmds.setAttr(rn + ".termination", 0)
            cmds.setAttr(rn + ".percentage", 0.0)
        except Exception:
            pass
        return (n_verts, len(exclude))
    ranges = _opt_face_ranges(exclude, total)
    if not ranges:
        return (0, 0)
    try:
        cmds.setAttr(rn + ".inputComponents", len(ranges), *ranges,
                     type="componentList")
    except Exception:
        return (0, 0)
    return (n_verts, len(exclude))


def _opt_reset_locked_region(rn):
    """把精简区域恢复成整张网格。

    精简区域写在节点的 inputComponents 上，取消勾选锁定时必须写回全网格，
    否则上一轮锁住的面会一直留在精简范围外。
    """
    if not rn:
        return
    try:
        cmds.setAttr(rn + ".inputComponents", 1, u"f[*]", type="componentList")
    except Exception:
        pass


def _opt_apply_node_extras(rn, p):
    """写只能落在节点上的属性：对称类型与对称平面。

    对称：官方是「对称类型 + 平面法线」两处独立设置——
      useVirtualSymmetry 是枚举属性（0=无 1=自动 2=平面对称）；
      平面法线是 sx/sy/sz/sw 四个 float（节点上没有 symmetryPlane 这个属性）。
      XY 对称 → 法线 Z；YZ 对称 → 法线 X；XZ 对称 → 法线 Y。
    切回「无对称」时要把 useVirtualSymmetry 写回 0 并清零法线，
    否则上一次选的对称会一直留着。
    """
    if not rn:
        return
    sym = int(p.get("symmetry", 0))
    if sym > 0:
        sx, sy, sz, sw = {1: (0.0, 0.0, 1.0, 0.0),
                          2: (1.0, 0.0, 0.0, 0.0),
                          3: (0.0, 1.0, 0.0, 0.0)}[sym]
    else:
        sx = sy = sz = sw = 0.0
    for attr, val in (("sx", sx), ("sy", sy), ("sz", sz), ("sw", sw),
                      ("symmetryTolerance", max(0.0, float(p.get("sym_tol", 0.01))))):
        try:
            if cmds.attributeQuery(attr, node=rn, exists=True):
                cmds.setAttr(rn + "." + attr, val)
        except Exception:
            pass
    # 对称类型：2 = 平面对称，0 = 不做对称。
    try:
        if cmds.attributeQuery("useVirtualSymmetry", node=rn, exists=True):
            cmds.setAttr(rn + ".useVirtualSymmetry", 2 if sym > 0 else 0)
    except Exception:
        pass


def _opt_reduce_achieved(rn):
    """回读 polyReduce 节点的实际结果（输入/达成的顶点数与三角数）。

    API 1.0 没有 MStatus，命令没报错不等于结果对；节点上的
    vertexCountIn / vertexCountAchieved 是 Maya 自己算出来的实际数，
    回读它们才能判断「参数写进去了但一个点都没减」。
    """
    out = {}
    for key, attr in (("vin", "vertexCountIn"),
                      ("vout", "vertexCountAchieved"),
                      ("tin", "triangleCountIn"),
                      ("tout", "triangleCountAchieved")):
        try:
            if cmds.attributeQuery(attr, node=rn, exists=True):
                out[key] = int(cmds.getAttr(rn + "." + attr))
        except Exception:
            pass
    return out


def _opt_write_params(rn, kw):
    """把当前参数写进已有的 polyReduce 节点——不新建节点，从原始重算。"""
    if not rn:
        return
    for key in _OPT_NODE_ATTRS:
        if key not in kw:
            continue
        try:
            if not cmds.attributeQuery(key, node=rn, exists=True):
                continue
            val = kw[key]
            if isinstance(val, bool):
                # keep* 类属性是 int（0/1）不是布尔：先按布尔试，失败再按整数
                try:
                    cmds.setAttr(rn + "." + key, bool(val))
                except Exception:
                    cmds.setAttr(rn + "." + key, 1 if val else 0)
            else:
                cmds.setAttr(rn + "." + key, val)
        except Exception:
            continue
    # 对称相关属性（useVirtualSymmetry / sx / sy / sz / sw / symmetryTolerance）
    # 不在本清单里，统一由 _opt_apply_node_extras 写到节点上。


def _opt_object_span(shape):
    """物体空间包围盒的最大边长。

    polyMergeVertex 的 distance 按物体空间算（与变换节点上的缩放无关），
    阈值必须换算到同一空间；拿世界包围盒换算的话，缩放过（非单位缩放）
    的模型阈值会跟着缩放偏掉。
    shape 上的 boundingBoxMin/Max 就是物体空间；boundingBox 是复合类型，
    getAttr 在 Maya 2018 上读不出来。
    """
    try:
        lo = cmds.getAttr(shape + ".boundingBoxMin")
        hi = cmds.getAttr(shape + ".boundingBoxMax")
        if lo and hi:
            return max(hi[0][0] - lo[0][0], hi[0][1] - lo[0][1],
                       hi[0][2] - lo[0][2])
    except Exception:
        pass
    try:
        fn, _dag = _fn_of(shape)
        bb = fn.boundingBox()
        return max(bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z)
    except Exception:
        return 0.0


def _opt_merge_distance(shape, tol):
    """顶点阈值百分比 → 物体空间绝对距离。

    0 → 包围盒最大边的 0.0001%，100 → 5%；给一个极小正数，
    避免 0 距离完全不合并。
    """
    span = _opt_object_span(shape)
    if span <= 0.0:
        span = 1.0
    tol = max(0.0, min(100.0, float(tol)))
    return span * (0.000001 + tol / 100.0 * 0.05)


def _opt_find_merge_nodes(shape):
    """返回历史里本工具建的合并顶点节点与合面节点列表。

    polyMergeVertex 命令建出来的节点类型是 polyMergeVert；
    合面走 polyDelEdge（删两张面之间的公共边），每合一次多一个节点。
    """
    mv = None
    mfs = []
    try:
        hist = cmds.listHistory(shape) or []
    except Exception:
        return None, []
    for h in hist:
        try:
            if not cmds.attributeQuery(_OPT_MERGE_ATTR, node=h, exists=True):
                continue
            nt = cmds.nodeType(h)
            if nt == "polyMergeVert" and mv is None:
                mv = h
            elif nt == "polyDelEdge":
                mfs.append(h)
        except Exception:
            continue
    return mv, mfs


def _opt_rebuild_chain(shape):
    """删掉本工具加的全部历史节点，把网格退回优化前的状态。

    合并顶点/面的节点必须待在三角化之前，而 Maya 的建模命令只能插到历史链
    末端，已经建好的链中间插不进去——所以合并的勾选状态变了就整条重建。
    只删打了本工具标记的节点，用户自己的历史节点不动。
    """
    for n in reversed(_opt_marked_nodes(shape)):
        try:
            if cmds.objExists(n):
                cmds.delete(n)
        except Exception:
            pass


def _opt_set_node_float(node, attr, val):
    """给节点写一个 float 属性；属性不存在时静默跳过。"""
    try:
        if cmds.attributeQuery(attr, node=node, exists=True):
            cmds.setAttr(node + "." + attr, float(val))
            return True
    except Exception:
        pass
    return False


def _opt_face_count(shape):
    """当前面数；读不到返回 0。"""
    try:
        return int(cmds.polyEvaluate(shape, face=True))
    except Exception:
        return 0


def _opt_all_verts(shape):
    """整网格的顶点组件串。

    polyMergeVertex 必须给顶点列表，不给会转入鼠标点选的交互等待状态。
    """
    try:
        n = _fn_of(shape)[0].numVertices()
    except Exception:
        n = 0
    if n <= 0:
        return shape
    return shape + ".vtx[0:%d]" % (n - 1)


def _opt_edge_vertex_ids(shape):
    """顶点对 -> 边号（组件编号）。

    边号必须与组件 e[N] 对得上，删边才删得准。API 1.0 的 getEdgeVertices
    要 int2 参数、Python 侧没有对应类型；MItMeshPolygon.getConnectedEdges
    给的是网格内部边号，与组件编号对不上（实测立方体会把相邻面配错）。
    polyInfo 的边表用的就是组件编号，靠它建映射最稳。
    """
    out = {}
    try:
        info = cmds.polyInfo(shape, edgeToVertex=True) or []
    except Exception:
        return out
    for line in info:
        try:
            parts = line.split(":")
            if len(parts) < 2:
                continue
            head = parts[0].split()
            eid = int(head[-1])
            nums = []
            for tok in parts[1].split():
                try:
                    nums.append(int(tok))
                except ValueError:
                    continue
            if len(nums) < 2:
                continue
            a = nums[0]
            b = nums[1]
            out[(a, b) if a < b else (b, a)] = eid
        except Exception:
            continue
    return out


def _opt_edge_face_table(shape):
    """相邻面表：[(边号, 面A, 面B, 夹角度)]，只含两边都有面的边。

    面的顶点序列里相邻两个顶点就是它的一条边，用 (小顶点号, 大顶点号)
    当边的唯一键；同一条边出现在两张面上即这两面相邻。
    夹角取物体空间两个面法线的夹角，0 度即共面、90 度即互相垂直。
    """
    out = []
    try:
        fn, _dag = _fn_of(shape)
        nfaces = fn.numPolygons()
    except Exception:
        return out
    edge_id = _opt_edge_vertex_ids(shape)
    edge_faces = {}
    normals = {}
    for fi in range(nfaces):
        try:
            verts = om.MIntArray()
            fn.getPolygonVertices(fi, verts)
            nrm = om.MVector()
            fn.getPolygonNormal(fi, nrm, om.MSpace.kObject)
        except Exception:
            continue
        normals[fi] = nrm
        fv = [verts[j] for j in range(verts.length())]
        if len(fv) < 3:
            continue
        for j in range(len(fv)):
            a = fv[j]
            b = fv[(j + 1) % len(fv)]
            key = (a, b) if a < b else (b, a)
            edge_faces.setdefault(key, []).append(fi)
    for key in edge_faces:
        items = edge_faces[key]
        if len(items) != 2:
            continue
        eid = edge_id.get(key)
        if eid is None:
            continue
        na = normals[items[0]]
        nb = normals[items[1]]
        d = na * nb
        if d > 1.0:
            d = 1.0
        elif d < -1.0:
            d = -1.0
        out.append((eid, items[0], items[1], math.degrees(math.acos(d))))
    out.sort(key=lambda item: (item[3], item[0]))
    return out


def _opt_set_merge_angle(node, val):
    """在节点上记下这次用的夹角阈值，用来判断阈值有没有变。"""
    try:
        if not cmds.attributeQuery(_OPT_MERGE_ANGLE, node=node, exists=True):
            cmds.addAttr(node, longName=_OPT_MERGE_ANGLE, attributeType="double")
        cmds.setAttr(node + "." + _OPT_MERGE_ANGLE, float(val))
    except Exception:
        pass


def _opt_merge_angle_of(node):
    """取节点上记录的夹角阈值；没记录返回 None。"""
    try:
        if cmds.attributeQuery(_OPT_MERGE_ANGLE, node=node, exists=True):
            return float(cmds.getAttr(node + "." + _OPT_MERGE_ANGLE))
    except Exception:
        pass
    return None


def _opt_merge_faces_by_angle(shape, angle_deg, limit=200):
    """把夹角小于阈值的相邻面合成一张 n-gon，返回建出的节点列表。

    Maya 没有「按角度合并面」的命令：polyMergeFacet 是 Make Hole
    （把第二张面做成第一张面上的洞），polyCollapseFacet 是塌陷面，
    两者都不是合面。可用的原生做法是删掉两张面之间的公共边——两张面随即
    合成一张 n-gon，UV 完整保留。
    性能：删一条边会让后面的面号与边号全部重排，组件号必须重取。
    逐边重取意味着每合一次就要重建整张边表，1.4 万面的网格要几十秒。
    这里按批推进：一批里挑的边互不共用面——每条边涉及的两张面在批内归它
    自己，别处的合并动不到它的面，夹角判定仍按合面前的真实值。
    一批的边在同一次 polyDelEdge 里一起删：Maya 按命令执行前的网格解析整份
    组件清单，删掉的正是请求的那几条（实测升序降序结果一致）。
    删完面数没减少就撤掉这一步换下一批。
    """
    nodes = []
    failed = set()
    left = int(limit)
    while left > 0:
        table = _opt_edge_face_table(shape)
        if not table:
            break
        batch = []
        used_faces = set()
        for item in table:
            eid = item[0]
            if eid in failed:
                continue
            if item[3] > angle_deg + 0.001:
                continue
            fa = item[1]
            fb = item[2]
            if fa in used_faces or fb in used_faces:
                continue
            used_faces.add(fa)
            used_faces.add(fb)
            batch.append(eid)
            # 一批不超过批次上限，也不能超过剩下的额度
            if len(batch) >= _OPT_MERGE_BATCH or len(batch) >= left:
                break
        if not batch:
            break
        before = _opt_face_count(shape)
        made = None
        try:
            # polyInfo 的边号就是组件编号，eid 直接当组件号用
            made = cmds.polyDelEdge([shape + ".e[%d]" % eid for eid in batch],
                                     constructionHistory=True)
        except Exception:
            made = None
        after = _opt_face_count(shape)
        if made and after < before:
            node = made[0]
            _opt_mark(node, _OPT_MERGE_ATTR)
            _opt_set_merge_angle(node, angle_deg)
            nodes.append(node)
            left -= (before - after)
            continue
        if made:
            try:
                cmds.delete(made[0])
            except Exception:
                pass
        # 这一批一条都没合上：这些边大概合不了，记下来换下一批
        failed.update(batch)
    return nodes


def _opt_merge_state(shape):
    """读基线节点上记的合面设置：(开合面, 夹角)；没有记录返回 None。"""
    rn = _opt_find_reduce_node(shape)
    if not rn:
        return None
    try:
        if not cmds.attributeQuery(_OPT_MERGE_ON, node=rn, exists=True):
            return None
        on = bool(cmds.getAttr(rn + "." + _OPT_MERGE_ON))
        ang = _opt_merge_angle_of(rn)
        return (on, round(ang if ang is not None else 0.0, 4))
    except Exception:
        return None


def _opt_store_merge_state(shape, p):
    """把本次的合面设置记到基线节点上。

    开了合面但一组合并都不成立时，链上没有合面节点，靠这条记录分辨
    「合面开着但没得合」与「合面没开」，免得每次点计算都重建整条链。
    """
    rn = _opt_find_reduce_node(shape)
    if not rn:
        return
    try:
        if not cmds.attributeQuery(_OPT_MERGE_ON, node=rn, exists=True):
            cmds.addAttr(rn, longName=_OPT_MERGE_ON, attributeType="bool")
        cmds.setAttr(rn + "." + _OPT_MERGE_ON, bool(p.get("merge_face")))
        _opt_set_merge_angle(rn, max(0.0, float(p.get("merge_face_tol", 0.0))))
    except Exception:
        pass


def _opt_prepare_merge(shape, p):
    """按当前勾选状态准备合并顶点/合面节点。

    勾选状态或面阈值变化时重建整条优化链（合并节点只能待在三角化之前；
    合面是删边写死在历史里的操作，改阈值只能重建）；顶点阈值变化则直接
    改节点上的 distance，Maya 会立即重算。
    """
    want_v = bool(p.get("merge_vert"))
    want_f = bool(p.get("merge_face"))
    angle = max(0.0, float(p.get("merge_face_tol", 0.0)))
    mv, mfs = _opt_find_merge_nodes(shape)
    rebuild = (want_v != (mv is not None))
    if want_f:
        if mfs:
            old = _opt_merge_angle_of(mfs[0])
            if old is None or abs(old - angle) > 1e-6:
                rebuild = True
        elif _opt_merge_state(shape) != (True, round(angle, 4)):
            rebuild = True
    elif mfs:
        rebuild = True
    if rebuild:
        _opt_rebuild_chain(shape)
        mv = None
        mfs = []
    if want_v and mv is None:
        try:
            dist = _opt_merge_distance(shape, p.get("merge_vert_tol", 0.0))
            made = cmds.polyMergeVertex(_opt_all_verts(shape), distance=dist,
                                        constructionHistory=True)
            if made:
                mv = made[0]
                _opt_mark(mv, _OPT_MERGE_ATTR)
        except Exception:
            mv = None
    if want_f and not mfs:
        try:
            mfs = _opt_merge_faces_by_angle(shape, angle)
        except Exception:
            mfs = []
    if mv:
        _opt_set_node_float(mv, "distance",
                            _opt_merge_distance(shape, p.get("merge_vert_tol", 0.0)))
    return mv, mfs


def _opt_result(text):
    """写专业优化的结果框，避免字段未建时报错。"""
    fld = OPT_FIELDS.get("result")
    if fld:
        try:
            cmds.scrollField(fld, edit=True, text=text)
        except Exception:
            pass


def _opt_run(kind):
    """计算 / 优化共用的执行体：反复改参数都从三角化基线重算，不累积破坏。

    kind: "calc" 显示统计信息；"apply" 显示优化完成。两者行为一致——都在原网格上
    维护一条「三角化 → polyReduce」历史链（可撤销），只改链上节点的属性。这样
    就像 Max ProOptimizer：调百分比/顶点数永远相对原始网格，不会 10% 再 10% 变 1%。
    """
    meshes = _opt_selected_meshes()
    if not meshes:
        _opt_result(u"未选网格")
        return
    p = _opt_read_ui()
    kw = _opt_reduce_kwargs(p)
    # 锁定点在动手之前先记下坐标：优化过程会重建历史链，
    # 事后再按选择取坐标会拿到已经被合并掉的点。
    lock_by_shape = _opt_locked_positions_by_shape() if p.get("lock_vertex") else {}
    lock_positions = []
    for _key, _pts in lock_by_shape.items():
        lock_positions.extend(_pts)
    locked_verts = 0
    locked_faces = 0
    issues = []
    prefix = u"统计信息(前 / 后)" if kind == "calc" else u"优化完成 · 可撤销"
    v0 = f0 = 0
    try:
        # 合并顶点/面是优化前的预处理，必须在建基线链之前准备好；
        # 勾选状态变化会重建整条链，所以先做这一步再统计原始点数。
        compact = bool(p.get("favor_compact"))
        for s in meshes:
            # 收藏精简面切换时基线链形态要跟着换（三角化 ↔ 直连原网格），
            # 先重建整条链，再准备合并节点。
            was = _opt_chain_compact_state(s)
            if was is not None and was != compact:
                _opt_rebuild_chain(s)
            _opt_prepare_merge(s, p)
        # 先收集每个模型的原始顶点/面数（基线记录优先），用于顶点数按比例分配和「前」显示
        orig_v = []
        orig_f = []
        orig_face = []
        for s in meshes:
            ov = of = off = None
            try:
                rn0 = _opt_find_reduce_node(s)
                if rn0 and cmds.attributeQuery(_OPT_ORIG_V, node=rn0, exists=True):
                    ov = int(cmds.getAttr(rn0 + "." + _OPT_ORIG_V))
                    of = int(cmds.getAttr(rn0 + "." + _OPT_ORIG_F))
                    # 原始真实面数：老链没有这个属性时用三角面数顶上
                    if cmds.attributeQuery(_OPT_ORIG_FACE, node=rn0, exists=True):
                        off = int(cmds.getAttr(rn0 + "." + _OPT_ORIG_FACE))
                    else:
                        off = of
            except Exception:
                pass
            if ov is None:
                # 首轮还没有基线节点：统计口径要和基线一致——
                # 默认先三角化再统计，收藏精简面不三角化，
                # 否则「前」是四边形面数、「后」是三角面数，
                # 四边形模型会显示「前 6 / 后 12」这种假涨。
                if not compact:
                    _opt_ensure_triangulated(s)
                ov, of = _opt_mesh_stats([s], triangles=True)
                # 基线输入的真实面数：默认路径下基线输入已经三角化，
                # 真实面数就是三角面数；收藏精简面下基线输入没三角化，
                # 真实面数是四边形面数。
                if compact:
                    try:
                        off = int(cmds.polyEvaluate(s, face=True))
                    except Exception:
                        off = 0
                else:
                    off = of
            orig_v.append(ov)
            orig_f.append(of)
            orig_face.append(off)
        total_v = sum(orig_v)

        # 顶点数模式：输入值是「所有选中模型合计」的目标顶点数。
        # 按各模型原始顶点数比例分配，并 clamp 到 [3, 原始数]——这样一次选多个模型
        # 用同一个数就能合理减面，不用逐个模型单选来回切；也杜绝目标超过原始数时
        # polyReduce 不减面反而因三角化把面数翻倍（截图 747/747 面数 1254→1490 的成因）。
        per_count = None
        no_reduce = False
        if p.get("level_mode") == 1:
            goal = int(p.get("vertex_count", 0))
            if goal > 0 and total_v > 0 and goal >= total_v:
                # 目标不低于原始合计：等于「保留 100%」，从基线重算回原始网格。
                # 用 termination=0 + percentage=0（不减），而不是写 vertexCount=goal
                # ——后者超过原始数会让 polyReduce 不减反增面。
                no_reduce = True
            elif goal > 0 and total_v > 0:
                per_count = []
                for ov in orig_v:
                    alloc = int(round(float(goal) * ov / total_v)) if ov > 0 else 0
                    alloc = max(3, min(alloc, ov))
                    per_count.append(alloc)

        for i, s in enumerate(meshes):
            ov = orig_v[i]
            of = orig_f[i]
            v0 += ov
            f0 += of
            mkw = dict(kw)
            if no_reduce:
                # 从基线重算回原始：不减面
                mkw["termination"] = 0
                mkw["percentage"] = 0.0
            elif per_count is not None:
                mkw["termination"] = 1
                mkw["vertexCount"] = per_count[i]
            rn = _opt_prepare_baseline(s, mkw, compact=compact)
            _opt_write_params(rn, mkw)
            # 收藏精简面开启时官方会忽略对称设置，这里直接把节点的对称关掉，
            # 免得面板上看着对称生效、实际结果不对称。
            np = p
            if p.get("favor_compact"):
                np = dict(p)
                np["symmetry"] = 0
                np["sym_tol"] = 0.0
            _opt_apply_node_extras(rn, np)
            _opt_store_merge_state(s, p)
            # 每个模型只锁自己身上的点
            mesh_positions = lock_by_shape.get(_opt_transform_key(s), [])
            if mesh_positions:
                lv, lf = _opt_apply_locked_region(rn, mesh_positions)
                locked_verts += lv
                locked_faces += lf
            else:
                _opt_reset_locked_region(rn)
            # 回读校验：API 1.0 没有 MStatus，只能靠节点自己算出的实际数
            # 判断精简有没有生效（要求精简却一个点没减 = 参数没起作用）
            ach = _opt_reduce_achieved(rn)
            vin = ach.get("vin") or 0
            vout = ach.get("vout") or 0
            want_m = (mkw.get("termination") == 1
                      or float(mkw.get("percentage", 0.0)) > 0.0)
            if want_m and vin > 0 and vout >= vin:
                issues.append(u"注意：%s 精简未生效（节点回读 输入 %d / 实际 %d）"
                              % (_opt_transform_key(s), vin, vout))
        v1, f1_face, f1_tri = _opt_mesh_stats_full(meshes)
        text = u"%s\n顶点: %d / %d\n面数: %d / %d\n三角: %d / %d" % (
            prefix, v0, v1, sum(orig_face), f1_face, f0, f1_tri)
        if p.get("lock_vertex"):
            if lock_positions:
                text += u"\n锁定 %d 个顶点（%d 个面不参与精简）" % (locked_verts, locked_faces)
            else:
                text += u"\n未选中组件，没有可锁定的顶点"
        if issues:
            text += u"\n" + u"\n".join(issues[:3])
        _opt_result(text)
    except Exception as e:
        _opt_result(u"%s失败: %s" % (u"预演" if kind == "calc" else u"优化", _safe_text(e)[:24]))


def _opt_calc(*_args):
    """计算（Max 的 Calculate）：建三角化基线 + 写参数 + 显示前后统计，可反复改。"""
    _opt_run("calc")


def _opt_marked_nodes(shape):
    """返回该 shape 历史里所有由本工具添加的节点（合并/三角化/polyReduce），
    按历史顺序从早到晚。用三个自定义属性标记识别，绝不碰用户自己的历史节点。"""
    out = []
    marks = (_OPT_MERGE_ATTR, _OPT_TRI_ATTR, _OPT_BASE_ATTR)
    try:
        hist = cmds.listHistory(shape) or []
    except Exception:
        return out
    for h in hist:
        try:
            for attr in marks:
                if cmds.attributeQuery(attr, node=h, exists=True):
                    out.append(h)
                    break
        except Exception:
            continue
    return out


def _opt_restore(*_args):
    """还原：删除本工具添加的历史节点（合并/三角化/polyReduce），
    把选中网格恢复到优化前、未三角化的最初状态。用户自己的历史节点不动。"""
    meshes = _meshes()
    if not meshes:
        _opt_result(u"未选网格")
        return
    restored = 0
    for s in meshes:
        nodes = _opt_marked_nodes(s)
        if not nodes:
            continue
        # 从最晚（叶子）往最早删：每次只删当前链尾的标记节点，
        # 不会连带删掉夹在中间的用户历史节点。
        for n in reversed(nodes):
            try:
                if cmds.objExists(n):
                    cmds.delete(n)
            except Exception:
                pass
        restored += 1
    if restored:
        _opt_result(u"已还原 %d 个网格\n回到优化前未三角化状态" % restored)
        # 模式/联动框复位到初始，避免下次计算沿用旧值
        _OPT_LEVEL_MODE[0] = 0
        fp = OPT_FIELDS.get("percent")
        fc = OPT_FIELDS.get("vertex_count")
        try:
            if fp:
                cmds.floatField(fp, edit=True, value=OPT_DEFAULTS["percent"])
        except Exception:
            pass
        try:
            if fc:
                cmds.intField(fc, edit=True, value=OPT_DEFAULTS["vertex_count"])
        except Exception:
            pass
    else:
        _opt_result(u"所选网格未优化过，无需还原")


# 联动换算的防递归守卫：程序化 edit 另一个输入框时不触发它的 changeCommand，
# 但个别 Maya 版本/脚本编辑器粘贴会绕过，这里用显式标志兜底，避免来回触发。
_OPT_SYNCING = [False]


def _opt_current_vertex_total():
    """选中网格的原始顶点总数，供「顶点 % ↔ 顶点数」联动换算。

    优先取基线记录的原始顶点数（减面后当前顶点数会变小，不能拿它当换算基准，
    否则越调越偏）；没有基线时才退回当前顶点数。
    """
    total = 0
    for s in _meshes():
        try:
            rn = _opt_find_reduce_node(s)
            if rn and cmds.attributeQuery(_OPT_ORIG_V, node=rn, exists=True):
                total += int(cmds.getAttr(rn + "." + _OPT_ORIG_V))
                continue
        except Exception:
            pass
        try:
            total += int(cmds.polyEvaluate(s, vertex=True))
        except Exception:
            pass
    return total


def _opt_percent_typed(*_args):
    """顶点 % 框输入确认：以顶点%为当前模式，联动换算顶点数，并实时预演。

    改哪个框就以哪个为准（Max 行为）——不依赖 radio。换算基于选中网格
    原始顶点总数：顶点数 = 总数 × 保留比例。程序化 edit 不回触发本回调。
    """
    _OPT_LEVEL_MODE[0] = 0
    if _OPT_SYNCING[0]:
        return
    _OPT_SYNCING[0] = True
    try:
        total = _opt_current_vertex_total()
        fp = OPT_FIELDS.get("percent")
        fc = OPT_FIELDS.get("vertex_count")
        if total > 0 and fp and fc:
            try:
                pct = float(cmds.floatField(fp, query=True, value=True))
                cnt = int(round(total * pct / 100.0))
                cmds.intField(fc, edit=True, value=cnt)
            except Exception:
                pass
    finally:
        _OPT_SYNCING[0] = False
    _opt_calc()


def _opt_count_typed(*_args):
    """顶点数框输入确认：以顶点数为当前模式，联动换算顶点 %，并实时预演。"""
    _OPT_LEVEL_MODE[0] = 1
    if _OPT_SYNCING[0]:
        return
    _OPT_SYNCING[0] = True
    try:
        total = _opt_current_vertex_total()
        fp = OPT_FIELDS.get("percent")
        fc = OPT_FIELDS.get("vertex_count")
        if total > 0 and fp and fc:
            try:
                cnt = int(cmds.intField(fc, query=True, value=True))
                pct = round(100.0 * cnt / total, 1)
                cmds.floatField(fp, edit=True, value=pct)
            except Exception:
                pass
    finally:
        _OPT_SYNCING[0] = False
    _opt_calc()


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


def _opt_row(label, ctrl_width=96):
    """面板内一行：左侧标签 + 右侧控件，返回 rowLayout 便于填控件。"""
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                   columnWidth2=(88, ctrl_width),
                   columnAttach=[(1, "left", 0), (2, "left", 3)])


def _opt_option(label, items, change=None):
    """下拉选择行，返回 optionMenu 控件名。"""
    _opt_row(label)
    cmds.text(label=label, width=88, align="left", font="smallPlainLabelFont")
    kw = {}
    if change:
        kw["changeCommand"] = change
    menu = cmds.optionMenu(width=96, **kw)
    for it in items:
        cmds.menuItem(label=it)
    cmds.setParent("..")
    return menu


def _opt_radio(label, items, default=0, change=None):
    """radio 组（三选一），返回 (radioCollection, [radioButton...])。"""
    cmds.text(label=label, align="left", font="smallPlainLabelFont")
    col = cmds.radioCollection()
    btns = []
    for i, it in enumerate(items):
        kw = {}
        if change:
            kw["changeCommand"] = change
        btns.append(cmds.radioButton(label=it, select=(i == default), **kw))
    return col, btns


def _opt_check(label, default=False, annotation=u"", change=None):
    """勾选行，返回 checkBox 控件名。"""
    _opt_row(label)
    kw = {}
    if change:
        kw["changeCommand"] = change
    cb = cmds.checkBox(label=label, value=default, align="left",
                       width=184, annotation=annotation, **kw)
    cmds.setParent("..")
    return cb


def _opt_number(label, value, kind="float", width=96, annotation=u"",
                 precision=1):
    """数值输入行，返回 field 控件名。"""
    _opt_row(label)
    cmds.text(label=label, width=88, align="left", font="smallPlainLabelFont")
    if kind == "int":
        fld = cmds.intField(value=int(value), width=width, annotation=annotation)
    else:
        fld = cmds.floatField(value=float(value), precision=precision, width=width,
                              annotation=annotation)
    cmds.setParent("..")
    return fld


def _opt_refresh_enabled(*_args):
    """按当前勾选/单选状态刷新子控件的可用状态。

    被父开关挡掉的参数在 Maya 里不参与计算，控件若还显示成可编辑，
    用户改了没反应会以为功能坏了；这里让父开关关掉时子控件直接置灰。
    """
    def checked(key):
        f = OPT_FIELDS.get(key)
        if not f:
            return False
        try:
            return bool(cmds.checkBox(f, query=True, value=True))
        except Exception:
            return False

    def en_field(key, on):
        f = OPT_FIELDS.get(key)
        if not f:
            return
        try:
            cmds.floatField(f, edit=True, enable=bool(on))
        except Exception:
            pass

    def en_radios(key, on):
        for b in (OPT_FIELDS.get(key) or []):
            try:
                cmds.radioButton(b, edit=True, enable=bool(on))
            except Exception:
                pass

    keep_tex = checked("keep_tex")
    keep_vcol = checked("keep_vcolor")
    keep_nrm = checked("keep_normal")
    en_field("uv_weight", keep_tex)
    en_field("color_weight", keep_vcol)
    en_radios("normal_btns", keep_nrm)
    en_field("normal_weight", keep_nrm and _opt_radio_index("normal_btns", 1) > 0)
    en_field("merge_vert_tol", checked("merge_vert"))
    en_field("merge_face_tol", checked("merge_face"))
    sym = OPT_FIELDS.get("symmetry")
    sym_on = False
    if sym:
        try:
            sym_on = int(cmds.optionMenu(sym, query=True, select=True)) - 1 > 0
        except Exception:
            sym_on = False
    # 官方说明 keepQuadsWeight=1.0 的四边形专用算法会忽略对称设置，
    # 这里照官方 AE 的做法把对称控件置灰，避免用户以为对称生效了。
    compact = checked("favor_compact")
    en_field("sym_tol", sym_on and not compact)
    symm = OPT_FIELDS.get("symmetry")
    if symm:
        try:
            cmds.optionMenu(symm, edit=True, enable=bool(not compact))
        except Exception:
            pass


def _optimize_section(title):
    """专业优化：封装 Maya polyReduce，复刻 Max ProOptimizer 的主要选项。"""
    OPT_FIELDS.clear()
    cmds.frameLayout(label=title, collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=2)

    def subgroup(label, collapsed=True):
        """可折叠的功能子分组，内部是 columnLayout。"""
        cmds.frameLayout(label=label, collapsable=True, collapse=collapsed,
                         marginWidth=4, marginHeight=2)
        cmds.columnLayout(adjustableColumn=True, rowSpacing=2)

    # 优化级别：对齐 Max 的「输入框 + 标签」两行布局（无 radio）。
    # 两个框都常驻可编辑，改哪个就以哪个为准——避免 radio 选中态与框启用态错位，
    # 也不用为了切模式来回点 radio。
    subgroup(u"优化级别", collapsed=False)
    _OPT_LEVEL_MODE[0] = 0
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=1,
                   columnWidth2=(120, 64),
                   columnAttach=[(1, "left", 0), (2, "left", 6)])
    OPT_FIELDS["percent"] = cmds.floatField(
        value=OPT_DEFAULTS["percent"], precision=1, width=120,
        changeCommand=_opt_percent_typed,
        annotation=u"保留比例：100=不减，20=保留20%；输入即实时预演")
    cmds.text(label=u"顶点 %", align="left", width=64)
    cmds.setParent("..")
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=1,
                   columnWidth2=(120, 64),
                   columnAttach=[(1, "left", 0), (2, "left", 6)])
    OPT_FIELDS["vertex_count"] = cmds.intField(
        value=OPT_DEFAULTS["vertex_count"], width=120,
        changeCommand=_opt_count_typed,
        annotation=u"目标顶点数；输入即实时预演")
    cmds.text(label=u"顶点数", align="left", width=64)
    cmds.setParent("..")
    _ui_btn_row([(u"计算", _opt_calc), (u"还原", _opt_restore)])
    OPT_FIELDS["result"] = cmds.scrollField(
        editable=False, wordWrap=True, text=u"选中模型后点「计算」预演（会实时改模型，Ctrl+Z 可撤销）",
        height=52, width=1)
    cmds.setParent("..")
    cmds.setParent("..")

    # 优化模式：radio 三选一，默认保护边界（官方默认）
    subgroup(u"优化模式")
    OPT_FIELDS["border_radio"], OPT_FIELDS["border_btns"] = _opt_radio(
        u"边界处理", [u"压缩边界", u"保护边界", u"排除边界"],
        default=OPT_DEFAULTS["border_mode"])
    cmds.setParent("..")
    cmds.setParent("..")

    # 材质和 UV：默认值对齐官方（保持材质 on、保持纹理 off）
    subgroup(u"材质和 UV")
    OPT_FIELDS["keep_mat"] = _opt_check(u"保持材质边界", OPT_DEFAULTS["keep_mat"])
    OPT_FIELDS["keep_tex"] = _opt_check(
        u"保持纹理", OPT_DEFAULTS["keep_tex"], change=_opt_refresh_enabled,
        annotation=u"保留 UV 边界（官方 keepMapBorder）")
    OPT_FIELDS["uv_weight"] = _opt_number(
        u"UV 权重", OPT_DEFAULTS["uv_weight"], "float", precision=2,
        annotation=u"UV 边界的保护强度：0=不保护，1=完全保留（官方 keepMapBorderWeight）")
    cmds.setParent("..")
    cmds.setParent("..")

    # 顶点颜色
    subgroup(u"顶点颜色")
    OPT_FIELDS["keep_vcolor"] = _opt_check(
        u"保持顶点颜色", OPT_DEFAULTS["keep_vcolor"], change=_opt_refresh_enabled,
        annotation=u"保留顶点颜色边界（官方 keepColorBorder）")
    OPT_FIELDS["color_weight"] = _opt_number(
        u"颜色权重", OPT_DEFAULTS["color_weight"], "float", precision=2,
        annotation=u"颜色边界的保护强度：0=不保护，1=完全保留（官方 keepColorBorderWeight）")
    cmds.setParent("..")
    cmds.setParent("..")

    # 法线选项（改名避免与顶层「法线」分组同名）
    subgroup(u"法线选项")
    OPT_FIELDS["keep_normal"] = _opt_check(
        u"保留法线", OPT_DEFAULTS["keep_normal"], change=_opt_refresh_enabled,
        annotation=u"官方默认关闭；开启后保护网格里已标为硬边/折痕的边")
    OPT_FIELDS["normal_radio"], OPT_FIELDS["normal_btns"] = _opt_radio(
        u"法线处理", [u"压缩法线", u"保护法线", u"排除法线"],
        default=OPT_DEFAULTS["normal_mode"], change=_opt_refresh_enabled)
    OPT_FIELDS["normal_weight"] = _opt_number(
        u"硬边权重", OPT_DEFAULTS["normal_weight"], "float", precision=2,
        annotation=u"硬边/折痕的保护强度：0=不保护，1=完全保留（排除法线时固定 1）")
    cmds.setParent("..")
    cmds.setParent("..")

    # 合并工具
    subgroup(u"合并工具")
    OPT_FIELDS["merge_vert"] = _opt_check(
        u"合并顶点", OPT_DEFAULTS["merge_vert"], change=_opt_refresh_enabled,
        annotation=u"优化前合并距离小于阈值的顶点；勾选状态变化会重建优化链")
    OPT_FIELDS["merge_vert_tol"] = _opt_number(
        u"顶点阈值", OPT_DEFAULTS["merge_vert_tol"], "float",
        annotation=u"物体空间包围盒最大边的百分比：0=极严，100=5%")
    OPT_FIELDS["merge_face"] = _opt_check(
        u"合并面", OPT_DEFAULTS["merge_face"], change=_opt_refresh_enabled,
        annotation=u"优化前把夹角小于阈值的相邻面合成一张 n-gon；改阈值会重建优化链")
    OPT_FIELDS["merge_face_tol"] = _opt_number(
        u"面阈值角度", OPT_DEFAULTS["merge_face_tol"], "float",
        annotation=u"相邻面夹角阈值（度）：夹角小于该值的相邻面会被合成一张")
    cmds.setParent("..")
    cmds.setParent("..")

    # 对称选项
    subgroup(u"对称选项")
    OPT_FIELDS["symmetry"] = _opt_option(
        u"对称平面", [u"无对称", u"XY 对称", u"YZ 对称", u"XZ 对称"],
        change=_opt_refresh_enabled)
    OPT_FIELDS["sym_tol"] = _opt_number(
        u"对称公差", OPT_DEFAULTS["sym_tol"], "float", precision=3,
        annotation=u"物体空间距离：越大越容易找到对称点，越小越严格")
    cmds.setParent("..")
    cmds.setParent("..")

    # 高级选项
    subgroup(u"高级选项")
    OPT_FIELDS["favor_compact"] = _opt_check(
        u"收藏精简面", OPT_DEFAULTS["favor_compact"], change=_opt_refresh_enabled,
        annotation=u"官方 keepQuadsWeight=1.0：优先保留规整四边形面；"
                   u"官方限制：该算法会忽略对称设置")
    OPT_FIELDS["prevent_flip"] = _opt_check(
        u"防止翻转的法线", OPT_DEFAULTS["prevent_flip"],
        annotation=u"官方 preserveTopology：保持流形拓扑、避免破洞被封")
    OPT_FIELDS["lock_vertex"] = _opt_check(
        u"锁定顶点位置", OPT_DEFAULTS["lock_vertex"], change=_opt_refresh_enabled,
        annotation=u"保护当前选中的点/边/面：这些顶点所在的面不参与精简，"
                   u"位置分毫不动（需先在视口里选中组件）")
    OPT_FIELDS["sharpness"] = _opt_number(
        u"细节锐度", OPT_DEFAULTS["sharpness"], "float", precision=2,
        annotation=u"官方 sharpness：小细节的保留力度，越大越保留锐利结构")
    cmds.setParent("..")
    cmds.setParent("..")

    cmds.setParent("..")
    cmds.setParent("..")
    # 面板建好后按初始勾选状态刷新子控件的可用状态
    _opt_refresh_enabled()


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
    cmds.text(label=u"2018~2024 全版本生效", align="left", width=1,
              font="smallPlainLabelFont")
    cmds.setParent("..")
    cmds.setParent("..")


def _system_section(title):
    """系统属性分组：两个检查按钮 + 结果框，默认折叠。"""
    SYSTEM_FIELDS.clear()
    cmds.frameLayout(label=title, collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    _ui_btn_row([(u"单位检查", _check_units), (u"自动保存", _check_autosave)])
    SYSTEM_FIELDS["result"] = cmds.textField(
        text=u"—", editable=False, width=188, backgroundColor=COLORS["info"])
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
                        command=lambda x: _run_axis())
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
        cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(64, 122))
        cmds.button(label=label, width=64, align="left",
                    command=lambda x, k=key: _run_item(k))
        RESULT_FIELDS[key] = cmds.textField(text=u"—", editable=False, width=122,
                                           backgroundColor=COLORS["info"])
        cmds.setParent("..")
    if gap_control:
        # 分辨率下拉 + 阈值浮点框 + 跟随预设开关
        default_idx = UV_GAP_TEX_OPTIONS.index(int(UV_GAP_TEX_DEFAULT))
        cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(64, 122),
                       columnAttach=[(1, "left", 0), (2, "left", 2)])
        cmds.text(label=u"  贴图分辨率:", align="left", width=64)
        GAP_FIELDS["tex_px"] = cmds.optionMenu(
            width=122, changeCommand=_gap_tex_changed)
        for px in UV_GAP_TEX_OPTIONS:
            cmds.menuItem(label=u"%d" % px)
        cmds.optionMenu(GAP_FIELDS["tex_px"], edit=True, select=default_idx + 1)
        cmds.setParent("..")
        # 阈值行：手填阈值 + 跟随预设勾选（手动改阈值会自动取消跟随）
        cmds.rowLayout(numberOfColumns=3, adjustableColumn=2,
                       columnWidth3=(64, 56, 62),
                       columnAttach=[(1, "left", 0), (2, "left", 2), (3, "left", 2)])
        cmds.text(label=u"  阈值像素:", align="left", width=64)
        GAP_FIELDS["px_thr"] = cmds.floatField(
            value=UV_GAP_PX_VALUE, minValue=0.0, maxValue=64.0, precision=1,
            width=56, changeCommand=_gap_thr_changed)
        GAP_FIELDS["follow"] = cmds.checkBox(
            label=u"跟随预设", value=UV_GAP_FOLLOW,
            changeCommand=_gap_follow_toggle)
        cmds.setParent("..")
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
            if _func in TOOL_LABEL_FUNCS:
                label = (u"隐藏顶点法线" if _VERTEX_NORMALS_SHOWN else u"显示顶点法线")
            specs.append((label, lambda x, k=idx: _run_tool(k)))
        btns = _ui_btn_row(specs)
        for i, btn in enumerate(btns):
            TOOL_BUTTONS[row_start + i] = btn
    cmds.setParent("..")
    cmds.setParent("..")


def _fwn_capture_toggle(*_args):
    """捕捉最大面开 → 主导面积比禁用；关 → 按主导开关决定。"""
    field = NORMAL_FIELDS
    if not field:
        return
    capture = cmds.checkBox(field["capture"], query=True, value=True)
    dominant = cmds.checkBox(field["dominant"], query=True, value=True)
    cmds.checkBox(field["dominant"], edit=True, enable=not capture)
    cmds.floatField(field["ratio"], edit=True, enable=(not capture and dominant))


def _fwn_dominant_toggle(*_args):
    field = NORMAL_FIELDS
    if not field:
        return
    dominant = cmds.checkBox(field["dominant"], query=True, value=True)
    cmds.floatField(field["ratio"], edit=True, enable=dominant)


def _fwn_auto_toggle(*_args):
    field = NORMAL_FIELDS
    if not field:
        return
    auto_smooth = cmds.checkBox(field["auto_smooth"], query=True, value=True)
    cmds.floatField(field["smooth_angle"], edit=True, enable=auto_smooth)


def _fwn_hn_toggle(*_args):
    """IFW_HN 硬化开 → 启用 hn 参数、禁用原口径参数（二者互斥）；
    关 → 反之。避免两套口径混淆。"""
    field = NORMAL_FIELDS
    if not field or "hn_mode" not in field:
        return
    try:
        on = bool(cmds.checkBox(field["hn_mode"], query=True, value=True))
    except Exception:
        on = False
    for k in ("hn_area_power", "hn_dominant_mult", "hn_area_mult", "hn_follow_angle"):
        if k in field:
            cmds.floatField(field[k], edit=True, enable=on)
    if "hn_follow" in field:
        cmds.checkBox(field["hn_follow"], edit=True, enable=on)
    # 原口径参数在 hn 模式下禁用
    for k in ("use_area", "use_angle", "capture", "dominant", "auto_smooth"):
        if k in field:
            cmds.checkBox(field[k], edit=True, enable=not on)
    for k in ("ratio", "smooth_angle"):
        if k in field:
            cmds.floatField(field[k], edit=True, enable=not on)


def _fwn_apply_preset(*_args):
    """按 optionMenu 当前选中项把参数一键套用到各控件，并刷新 enable 联动。
    选择「IFW标准(推荐)」即套用对齐 IFW 的默认参数组合。
    支持「IFW_HN硬化」预设的 hn_* 字段（其余预设 .get 默认关闭）。"""
    field = NORMAL_FIELDS
    if not field or "preset" not in field:
        return
    try:
        idx = int(cmds.optionMenu(field["preset"], query=True, select=True)) - 1
    except Exception:
        idx = 0
    if idx < 0 or idx >= len(FWN_PRESETS):
        idx = 0
    cfg = FWN_PRESETS[idx][1]
    cmds.checkBox(field["use_area"], edit=True, value=cfg["use_area"])
    cmds.checkBox(field["use_angle"], edit=True, value=cfg["use_angle"])
    cmds.checkBox(field["capture"], edit=True, value=cfg["capture"])
    cmds.checkBox(field["dominant"], edit=True, value=cfg["dominant"])
    cmds.floatField(field["ratio"], edit=True, value=cfg["ratio"])
    cmds.checkBox(field["auto_smooth"], edit=True, value=cfg["auto_smooth"])
    cmds.floatField(field["smooth_angle"], edit=True, value=cfg["smooth_angle"])
    # hn_* 字段（仅 IFW_HN 预设带）
    hn_on = bool(cfg.get("hn_mode", False))
    if "hn_mode" in field:
        cmds.checkBox(field["hn_mode"], edit=True, value=hn_on)
    for key, fkey in (("hn_area_power", "hn_area_power"),
                      ("hn_dominant_mult", "hn_dominant_mult"),
                      ("hn_area_mult", "hn_area_mult"),
                      ("hn_follow_angle", "hn_follow_angle")):
        if fkey in field:
            cmds.floatField(field[fkey], edit=True, value=cfg.get(
                key, {"hn_area_power": FWN_HN_AREA_POWER_DEFAULT,
                      "hn_dominant_mult": FWN_HN_DOMINANT_MULT_DEFAULT,
                      "hn_area_mult": FWN_HN_AREA_MULT_DEFAULT,
                      "hn_follow_angle": FWN_HN_FOLLOW_ANGLE_DEFAULT}[key]))
    if "hn_follow" in field:
        cmds.checkBox(field["hn_follow"], edit=True, value=cfg.get("hn_follow", False))
    # 刷新互斥/联动 enable（hn 模式与原口径互斥；捕捉→主导禁用；自动软边→角度禁用）
    _fwn_hn_toggle()
    _fwn_capture_toggle()
    _fwn_auto_toggle()


def _normal_section(title):
    """法线分组：维克托口径的加权参数 + 生成/清除按钮 + 结果反馈。默认折叠。"""
    cmds.frameLayout(label=title, collapsable=True, collapse=True, marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    # 参数预设下拉：一键套用 IFW标准/温和/强力 三组已验证参数组合
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                   columnWidth2=(64, 122),
                   columnAttach=[(1, "left", 0), (2, "left", 2)])
    cmds.text(label=u"  参数预设:", align="left", width=64)
    NORMAL_FIELDS["preset"] = cmds.optionMenu(
        width=122, changeCommand=_fwn_apply_preset)
    for _label, _cfg in FWN_PRESETS:
        cmds.menuItem(label=_label)
    cmds.setParent("..")
    NORMAL_FIELDS["use_area"] = cmds.checkBox(
        label=u"按面积加权", value=True, align="left")
    NORMAL_FIELDS["use_angle"] = cmds.checkBox(
        label=u"按顶点处夹角加权", value=False, align="left")
    # 长标签缩短 + annotation 保留说明；Maya checkBox 无 wordWrap，
    # 长 label 会撑宽 columnLayout 导致右列展开时整窗右扩。
    NORMAL_FIELDS["capture"] = cmds.checkBox(
        label=u"捕捉最大面", annotation=u"捕捉最大面(彻底消除大平面弧度)",
        value=False, align="left", changeCommand=_fwn_capture_toggle)
    NORMAL_FIELDS["dominant"] = cmds.checkBox(
        label=u"主导面积比", annotation=u"主导面积比(温和模式)",
        value=False, align="left", enable=True, changeCommand=_fwn_dominant_toggle)
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                   columnWidth2=(94, 94),
                   columnAttach=[(1, "left", 0), (2, "left", 2)])
    cmds.text(label=u"  主导面积比阈值:", align="left")
    NORMAL_FIELDS["ratio"] = cmds.floatField(
        value=FWN_DOMINANT_RATIO_DEFAULT, minValue=0.1, precision=1, enable=False, width=94)
    cmds.setParent("..")
    NORMAL_FIELDS["auto_smooth"] = cmds.checkBox(
        label=u"自动软边", annotation=u"自动软边(相邻面夹角≤阈值视为平滑)",
        value=FWN_AUTO_SMOOTH_DEFAULT, align="left", changeCommand=_fwn_auto_toggle)
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                   columnWidth2=(94, 94),
                   columnAttach=[(1, "left", 0), (2, "left", 2)])
    cmds.text(label=u"  自动软边角度阈值:", align="left")
    NORMAL_FIELDS["smooth_angle"] = cmds.floatField(
        value=FWN_SMOOTH_ANGLE_DEFAULT, minValue=0.0, maxValue=180.0,
        precision=1, width=94)
    cmds.setParent("..")
    # IFW_HN 硬化参数区（默认关闭，与原口径互斥）
    NORMAL_FIELDS["hn_mode"] = cmds.checkBox(
        label=u"IFW_HN硬化", annotation=u"IFW_HN硬化(近似实现,需黑盒验证)",
        value=False, align="left", changeCommand=_fwn_hn_toggle)
    _hn_specs = (
        (u"  面积权重(指数):", "hn_area_power", FWN_HN_AREA_POWER_DEFAULT, 1, 0.0, None),
        (u"  主导倍数:", "hn_dominant_mult", FWN_HN_DOMINANT_MULT_DEFAULT, 2, 0.0, None),
        (u"  面积倍数:", "hn_area_mult", FWN_HN_AREA_MULT_DEFAULT, 2, 1.0, None),
        (u"  硬边角度:", "hn_follow_angle", FWN_HN_FOLLOW_ANGLE_DEFAULT, 1, 0.0, 180.0),
    )
    for _lbl, _key, _val, _prec, _minv, _maxv in _hn_specs:
        cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                       columnWidth2=(94, 94),
                       columnAttach=[(1, "left", 0), (2, "left", 2)])
        cmds.text(label=_lbl, align="left")
        if _maxv is None:
            NORMAL_FIELDS[_key] = cmds.floatField(
                value=_val, minValue=_minv, precision=_prec, width=94, enable=False)
        else:
            NORMAL_FIELDS[_key] = cmds.floatField(
                value=_val, minValue=_minv, maxValue=_maxv,
                precision=_prec, width=94, enable=False)
        cmds.setParent("..")
    NORMAL_FIELDS["hn_follow"] = cmds.checkBox(
        label=u"小倒角跟相邻大面", value=FWN_HN_FOLLOW_DEFAULT, align="left", enable=False)
    _ui_btn_row([(u"生成加权法线", lambda x: _run_normal("generate")),
                 (u"清除用户法线", lambda x: _run_normal("clear"))])
    # IFW_HN 剩余三项功能（每个独立折叠，默认收起，不撑高窗口）
    def _field_row(label, key, value, prec=1, minv=0.0, maxv=None):
        cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                       columnWidth2=(94, 94),
                       columnAttach=[(1, "left", 0), (2, "left", 2)])
        cmds.text(label=label, align="left")
        if maxv is None:
            NORMAL_FIELDS[key] = cmds.floatField(
                value=value, minValue=minv, precision=prec, width=94)
        else:
            NORMAL_FIELDS[key] = cmds.floatField(
                value=value, minValue=minv, maxValue=maxv, precision=prec, width=94)
        cmds.setParent("..")

    # 法线传递
    cmds.frameLayout(label=u"法线传递", collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    NORMAL_FIELDS["transfer_src"] = []
    cmds.button(label=u"拾取源模型", command=_fwn_pick_source)
    NORMAL_FIELDS["transfer_local"] = cmds.checkBox(
        label=u"按各自坐标轴对齐", value=True, align="left")
    NORMAL_FIELDS["transfer_smooth"] = cmds.checkBox(
        label=u"同时传递光滑组", annotation=u"同时传递光滑组(需拓扑一致)",
        value=False, align="left")
    _field_row(u"  搜索半径:", "transfer_radius", 0.0, 2, 0.0)
    _field_row(u"  混合 %:", "transfer_blend", 100.0, 1, 0.0, 100.0)
    cmds.button(label=u"传递法线",
                command=lambda x: _run_normal("transfer"))
    cmds.setParent("..")
    cmds.setParent("..")
    NORMAL_FIELDS["result"] = cmds.textField(
        text=u"—", editable=False, width=188, backgroundColor=COLORS["info"])
    cmds.setParent("..")
    cmds.setParent("..")


def _clear_all_fields():
    """集中清理全部 UI 控件引用字典，避免新增分组时漏 clear。"""
    for d in (RESULT_FIELDS, GAP_FIELDS, SYSTEM_FIELDS, VIRUS_FIELDS,
              AXIS_FIELDS, TOOL_BUTTONS, NORMAL_FIELDS, OPT_FIELDS):
        d.clear()


def build_ui():
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW)
    _clear_all_fields()
    # 左右各自独立一列，一边折叠不影响另一边；两列各占 50% 随窗口等比缩放。
    # 顶部三按钮单独一个 form，attachPosition 33/67 三等分，随窗口等距。
    cmds.window(WINDOW, title=TITLE, widthHeight=(400, 760), sizeable=True)
    main = cmds.formLayout()

    # ---- 顶部按钮行：三等分等距 ----
    btn_form = cmds.formLayout()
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

    # ---- 左列：UV / 坐标 / 常用工具 / 系统属性 ----
    # 两列等比缩放（adjustableColumn=True）——固定列宽会导致两列铺不满窗口、
    # 右侧留白，观感更差。撑宽元凶是长按钮文字，已通过缩短按钮文字解决，
    # 无需牺牲布局。
    left_col = cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    _section(u"UV", _items_of_group("uv"), gap_control=True,
             extra_button=[(u"孤立2U重叠", lambda x: _run_isolate("uv2")),
                           (u"恢复显示",   lambda x: _run_restore())])
    _section(u"坐标", _items_of_group("coord"))
    _tool_section(u"常用工具")
    _system_section(u"系统属性")
    _optimize_section(u"专业优化")
    cmds.setParent("..")

    # ---- 右列：模型网格 / 材质 / 法线 / 病毒防护 ----
    right_col = cmds.columnLayout(adjustableColumn=True, rowSpacing=3)  # 两列等比缩放
    _section(u"模型网格", _items_of_group("mesh"),
             extra_button=[(u"孤立叠加面", lambda x: _run_isolate("face")),
                           (u"恢复显示",   lambda x: _run_restore())])
    _section(u"材质", _items_of_group("mat"))  # 未用材质球/材质贴图/材质类型
    _normal_section(u"法线")
    _virus_section(u"病毒防护")  # 最末，默认折叠
    cmds.setParent("..")

    # 两列都用 attachPosition 对称锁 50%，中间间距 12px（左列右边界 -6 / 右列左边界 +6）。
    # 用 attachControl left + attachForm right 写右列会让右边距被吃掉、
    # 结果框贴到窗口边缘。
    # 两列高度独立：一边折叠只改自己这列，另一边不动。
    cmds.formLayout(main, edit=True,
                    attachForm=[(btn_form, "top", 6), (btn_form, "left", 6),
                                (btn_form, "right", 6),
                                (left_col, "left", 6), (left_col, "bottom", 6),
                                (right_col, "right", 6), (right_col, "bottom", 6)],
                    attachControl=[(left_col, "top", 3, btn_form),
                                   (right_col, "top", 3, btn_form)],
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
