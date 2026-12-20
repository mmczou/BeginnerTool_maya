# -*- coding: utf-8 -*-
# BEGINNERTOOL_VER=1.1.0
"""
BeginnerTool \u00b7 \u62d6\u5165\u5373\u7528
\u628a\u672c\u6587\u4ef6\u4ece\u8d44\u6e90\u7ba1\u7406\u5668\u62d6\u8fdb Maya \u89c6\u53e3\u5373\u53ef\u8fd0\u884c\uff1b\u5173\u95ed\u7a97\u53e3\u540e\u4e0d\u6b8b\u7559\u3001\u4e0d\u7559\u6309\u94ae\u3002

\u8bf4\u660e\uff1a
  - \u9ed8\u8ba4\u8def\u5f84\u5b8c\u5168\u53ea\u8bfb\uff1a\u4e0d\u5199\u6587\u4ef6\u3001\u4e0d\u6539\u573a\u666f\u3001\u4e0d\u6539 userSetup.py\u3002
  - \u552f\u4e00\u4f1a\u5199\u76d8\u7684\u5165\u53e3\u662f\u300c\u75c5\u6bd2\u9632\u62a4\u300d\u5206\u7ec4\u91cc\u7684\u300c\u6ce8\u5c04\u75ab\u82d7\u300d\u6309\u94ae\uff1a\u5b83\u4f1a\u628a
    \u5185\u5d4c\u7684 MayaVirusGuard v1.3 \u5199\u5230 Maya \u7684 userAppDir/scripts/\uff0c\u5e76\u5728
    userSetup.py \u9876\u90e8\u63d2\u5165\u4e00\u6bb5\u5f15\u5bfc\uff08\u6539\u524d\u81ea\u52a8\u5907\u4efd userSetup.py.bak\uff09\u3002
  - \u62d6\u5165\u5373\u5e94\u6025\u53ea\u4f53\u68c0\u4e0d\u5220\u8282\u70b9\uff1a\u62d6\u5165\u65f6\u53ea\u8bfb\u626b\u63cf\u573a\u666f\u5e76\u63d0\u793a\uff0c
    \u771f\u6b63\u6e05\u9664\u6076\u610f\u8282\u70b9\u5fc5\u987b\u7531\u7528\u6237\u70b9\u300c\u6ce8\u5c04\u75ab\u82d7\u300d\u89e6\u53d1\u3002

\u6ce8\u91ca\u89c4\u8303\uff1a
  - \u53ea\u5199\u300c\u8fd9\u6bb5\u4ee3\u7801\u5728\u505a\u4ec0\u4e48 / \u4e3a\u4ec0\u4e48\u8fd9\u4e48\u505a\u300d\u7684\u529f\u80fd\u6ce8\u91ca\uff0c\u4e0d\u5199\u53d8\u66f4\u53f2\uff1a
    \u4e0d\u5199 rNNN \u7f16\u53f7\uff0c\u4e0d\u5199\u300c\u8fc7\u53bb\u7684\u5b9e\u73b0 \u2192 \u73b0\u5728\u7684\u5b9e\u73b0\u300d\u8fd9\u7c7b\u524d\u540e\u5bf9\u6bd4\u53d9\u8ff0\u3002
  - \u53e3\u5f84\u7c7b\u7ea6\u5b9a\uff08\u9608\u503c\u3001\u5224\u5b9a\u8fb9\u754c\u3001\u5bb9\u5dee\u3001Maya API \u7248\u672c\u9650\u5236\uff09\u5fc5\u987b\u5199\u6e05\u695a\uff0c
    \u56e0\u4e3a\u5b83\u4eec\u51b3\u5b9a\u7ed3\u679c\u5bf9\u4e0d\u5bf9\u3002
  - \u6539\u52a8\u4ee3\u7801\u65f6\u540c\u6b65\u66f4\u65b0\u53d7\u5f71\u54cd\u7684\u6ce8\u91ca\uff0c\u4e0d\u7559\u8fc7\u671f\u53d9\u8ff0\u3002
"""
import math
import os
import sys
import base64
import maya.cmds as cmds
import maya.mel as mel
import maya.OpenMaya as om

# Py2/Py3 \u517c\u5bb9\u5c42\u3002Maya 2017-2021 \u662f Py2\uff08\u6709 unicode/long\uff09\uff1b
# Maya 2022+ \u662f Py3\uff08\u6ca1\u6709 unicode\uff09\u3002
try:
    _UNICODE = unicode      # noqa: F821  Py2
    _LONG = long            # noqa: F821  Py2
except NameError:
    _UNICODE = str          # Py3
    _LONG = int             # Py3
_PY3 = sys.version_info[0] >= 3


def _to_unicode(value):
    """\u628a str/bytes/\u4efb\u610f\u5bf9\u8c61\u5b89\u5168\u8f6c\u6210 unicode \u6587\u672c\uff08Py2/Py3 \u901a\u7528\uff09\u3002"""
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
        return u"\u672a\u77e5\u9519\u8bef"


WINDOW = "mmc_modelcheck_win"
TITLE = u"BeginnerTool"

COLORS = {
    "ok":   (0.72, 0.86, 0.72),
    "warn": (0.98, 0.88, 0.55),
    "bad":  (0.95, 0.70, 0.68),
    "info": (0.84, 0.84, 0.84),
}

# \u4fe1\u606f\u7c7b\uff1a\u4fdd\u7559\u6570\u503c\u663e\u793a\uff0c\u4e0d\u505a\u6b63\u5e38/\u9700\u8c03\u6574\u5224\u5b9a
# uv_gap \u4e3a\u6570\u503c\u663e\u793a\uff08\u5c9b\u95f4/\u8fb9\u754c\u6700\u5c0f\u95f4\u8ddd\u6309\u8d34\u56fe\u50cf\u7d20\u6362\u7b97\uff09
VALUE_KEYS = set(["uv_channels", "uv_fill", "uv3_density", "uv_gap",
                  "mat_type"])  # \u6750\u8d28\u7c7b\u578b\u663e\u793a\u5b9e\u9645\u7c7b\u578b\u540d\uff0c\u7ea2\u7eff\u5224\u5b9a\u4e0d\u53d8

# UV \u5206\u533a\u7531 ITEMS \u6bcf\u9879\u7684 group \u5b57\u6bb5\uff08group=="uv"\uff09\u51b3\u5b9a\uff0c\u4e0d\u53e6\u8bbe\u96c6\u5408\uff0c
# \u907f\u514d\u65b0\u589e\u68c0\u6d4b\u9879\u65f6\u6f0f\u6539\u3002

# UV \u95f4\u8ddd\u68c0\u67e5\uff1a\u663e\u793a\u5c9b\u2194\u5c9b / \u5c9b\u2194\u8fb9\u754c\u6700\u5c0f\u95f4\u9699\uff0c\u6309\u5f53\u524d\u8d34\u56fe\u50cf\u7d20\u6362\u7b97
UV_GAP_TEX_DEFAULT = 1024.0        # \u4e0b\u62c9\u9ed8\u8ba4\u8d34\u56fe\u5206\u8fa8\u7387
UV_GAP_TEX_OPTIONS = [256, 512, 1024, 2048, 4096]   # \u50cf\u7d20\u4e0b\u62c9\u53ef\u9009\u9879
# \u8fbe\u6807\u9608\u503c\u300c\u968f\u5206\u8fa8\u7387\u7ed9\u9884\u8bbe + \u53ef\u624b\u52a8\u8986\u76d6\u300d\u3002\u56fa\u5b9a 4px \u5728 2048/4096 \u4e0a\u660e\u663e\u4f4e\u4e8e
# \u4e1a\u754c\u503c\uff08mip \u6bcf\u7ea7\u51cf\u534a\uff0c4px \u7684\u6c9f\u5230 mip3 \u53ea\u5269 0.5px\uff0c\u8fdc\u5904\u5fc5\u4e32\u8272\uff09\u3002
# \u4f9d\u636e\uff08\u4e1a\u754c\u5e38\u7528\u533a\u95f4\uff09\uff1a
#   Milarus UV Padding \u8bcd\u6761\uff1a512\u21922~4px\u30011024\u21922~8px\u30012048+\u21924~16px
#   NOVEDGE C4D UV \u6253\u5305\uff1a     2K\u21924~8px\u30014K\u21928~16px
#   nhance / \u706b\u661f\u4eba\uff1a          1K\u2192\u51e0\u4e2apx\u30014K\u21928~16px\uff1b\u4e2d\u6587\u70d8\u7119\u7ba1\u7ebf\u66f4\u9ad8
#                             \uff08SP Dilation 16~32px\uff1a1024\u21928~16\u30012048\u219216~32\uff09
#   CraftPBR\uff1a\u6309\u6700\u4f4e\u53ef\u7528 mip \u53cd\u63a8\uff0c\u6240\u9700\u57fa\u7840\u50cf\u7d20 \u2248 2^mip \u00d7 (\u8be5\u5c42 1~2 texel)
#   Unreal \u5b98\u65b9\u8bba\u575b(lightmap)\uff1a\u81f3\u5c11 2~4px
# \u53d6\u5404\u6765\u6e90\u7684\u4f4e~\u4e2d\u503c\uff1a1024 \u4e3a 4px\uff0c2048/4096 \u6536\u7d27\u3002
# \u624b\u52a8\u6539\u9608\u503c\u4f1a\u81ea\u52a8\u5173\u6389\u300c\u8ddf\u968f\u9884\u8bbe\u300d\uff0c\u7528\u6237\u53ef\u6309\u81ea\u5df1\u7ba1\u7ebf\u81ea\u7531\u8986\u76d6\u3002
UV_GAP_PX_PRESETS = {256: 2.0, 512: 4.0, 1024: 4.0, 2048: 8.0, 4096: 16.0}
UV_GAP_PX_DEFAULT = 4.0            # \u515c\u5e95\u9608\u503c\uff08\u9884\u8bbe\u8868\u91cc\u6ca1\u6709\u7684\u5206\u8fa8\u7387\u7528\u8fd9\u4e2a\uff09
UV_GAP_TEX_PX = UV_GAP_TEX_DEFAULT  # \u5f53\u524d\u4e0b\u62c9\u9009\u4e2d\u7684\u8d34\u56fe\u5206\u8fa8\u7387\uff0c\u56de\u8c03\u66f4\u65b0
UV_GAP_PX_VALUE = UV_GAP_PX_PRESETS.get(int(UV_GAP_TEX_DEFAULT), UV_GAP_PX_DEFAULT)
UV_GAP_FOLLOW = True               # \u9608\u503c\u662f\u5426\u8ddf\u968f\u5206\u8fa8\u7387\u9884\u8bbe
_GAP_SUPPRESS = False              # \u7a0b\u5e8f\u5316\u6539\u63a7\u4ef6\u65f6\u7684\u9759\u9ed8\u6807\u5fd7

# \u5bb9\u5dee\u5206\u7ea7\u8bf4\u660e\uff08\u56db\u4e2a\u6570\u91cf\u7ea7\uff0c\u5404\u7ba1\u5404\u7684\uff0c\u4e0d\u8981\u968f\u624b\u6539\uff09
#   1e-9  _EPS              UV \u591a\u8fb9\u5f62/\u4e09\u89d2\u5f62\u9762\u79ef\u4e0b\u9650\u3002UV \u7a7a\u95f4\u662f 0..1\uff0c1e-9
#                           \u5df2\u7b49\u4ef7\u4e8e\u300c\u9762\u79ef\u771f\u7684\u662f 0\u300d\uff0c\u7528\u4e8e\u5254\u9664\u9000\u5316\u9762\u3002
#   1e-7  SAT / \u6709\u5411\u9762\u79ef     \u4e09\u89d2\u5f62\u91cd\u53e0\u3001\u6b63\u53cd\u9762\u5224\u5b9a\u7684\u9762\u79ef\u9608\u503c\u3002\u5fc5\u987b\u6bd4 1e-9 \u677e
#                           \u4e00\u6863\uff0c\u907f\u5f00\u6d6e\u70b9\u566a\u58f0\u9020\u6210\u7684\u5047\u91cd\u53e0 / \u5047\u7ffb\u8f6c\u3002
#   1e-5  UV \u5c9b\u91cf\u5316         \u5171\u4eab UV \u9876\u70b9\u7684\u5408\u5e76\u7cbe\u5ea6\uff08= 0.001 \u50cf\u7d20 @1024\uff09\u3002
#                           \u6bd4\u50cf\u7d20\u7ec6\uff0c\u4e0d\u4f1a\u628a\u76f8\u90bb\u50cf\u7d20\u7684\u5c9b\u8bef\u5408\u5e76\u3002
#   4px   UV_GAP_PX_DEFAULT  \u5c9b\u95f4\u8ddd\u8fbe\u6807\u9608\u503c\uff0c\u4ee5\u8d34\u56fe\u50cf\u7d20\u8ba1\uff0c\u56fa\u5b9a\u4e0d\u968f\u5206\u8fa8\u7387\u53d8\u3002

# \u573a\u666f\u7ea7\u9879\uff1a\u6574\u573a\u666f\u68c0\u67e5\u3001\u4e0d\u4f9d\u8d56\u5f53\u524d\u9009\u62e9\uff1bdet_* \u5df2\u7edf\u4e00\u63a5\u6536 meshes\uff08\u5185\u90e8\u5ffd\u7565\uff09
# mat_type \u5141\u8bb8\u76f4\u63a5\u9009\u4e2d\u6750\u8d28\u7403\u8282\u70b9\uff08\u6b64\u65f6\u6ca1\u6709\u9009\u4e2d\u7684 mesh\uff09\uff1b
# \u5426\u5219\u4f1a\u88ab\u5f15\u64ce\u7684"\u672a\u9009\u7f51\u683c"\u77ed\u8def\uff0c\u68c0\u6d4b\u51fd\u6570\u6839\u672c\u4e0d\u4f1a\u88ab\u8c03\u7528\u3002
SCENE_KEYS = set(["empty_obj", "unused_shader", "mat_type"])

RESULT_FIELDS = {}
GAP_FIELDS = {}   # UV\u95f4\u8ddd\u50cf\u7d20\u4e0b\u62c9\u63a7\u4ef6\u5f15\u7528
SYSTEM_FIELDS = {}  # \u7cfb\u7edf\u5c5e\u6027\u5206\u7ec4\uff08\u5355\u4f4d\u68c0\u67e5/\u81ea\u52a8\u4fdd\u5b58\uff09\u63a7\u4ef6\u5f15\u7528
OPT_FIELDS = {}   # \u4e13\u4e1a\u4f18\u5316\u9762\u677f\u63a7\u4ef6\u5f15\u7528
# \u75c5\u6bd2\u9632\u62a4\uff08\u5185\u5d4c MayaVirusGuard v1.3 \u6e90\u7801\uff0cbase64 \u5b58\uff1b\u5b89\u88c5\u65f6\u89e3\u7801\u5199\u51fa\uff09
# \u7279\u5f81\u955c\u50cf\uff0c\u4f9b\u300c\u4ec5\u4f53\u68c0\u300d\u5728 Guard \u672a\u52a0\u8f7d\u65f6\u4f7f\u7528\uff08Guard \u52a0\u8f7d\u540e\u81ea\u52a8\u6539\u7528\u5176\u542b\u5916\u7f6e\u6e05\u5355\u7684\u7279\u5f81\uff09
# \u968f Guard v1.3 \u540c\u6b65\u6269\u5c55\uff1b\u65b0\u589e\u6a21\u5f0f\u5c42\u4e0e\u5f3a\u7279\u5f81\u4e24\u7ec4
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

# \u6a21\u5f0f\u5c42\uff1a\u8282\u70b9\u540d\u542b\u8fd9\u4e9b\u8bcd -> \u53ea\u62a5\u53ef\u7591\uff0c\u4e0d\u81ea\u52a8\u5220\u9664\uff08\u907f\u514d\u8bef\u4f24\u7528\u6237\u81ea\u5df1\u7684\u8282\u70b9\uff09
VIRUS_SCAN_PATTERNS = ("virus", "malware", "trojan", "backdoor", "worm", "infect")

# \u5f3a\u7279\u5f81\uff1a\u53ea\u6709\u547d\u4e2d\u8fd9\u4e9b\u624d\u7b97 userSetup.py \u88ab\u611f\u67d3\uff0c\u5b81\u53ef\u6f0f\u5224\u4e0d\u8bef\u4f24\u7528\u6237\u521d\u59cb\u5316\u811a\u672c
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
VIRUS_SIG_TEMPLATE = u"""# MayaVirusGuard \u8ffd\u52a0\u7279\u5f81\u6e05\u5355  v1.3
# ---------------------------------------------------------------
# \u672c\u6587\u4ef6\u53ea\u505a"\u8ffd\u52a0"\uff1a\u5185\u7f6e\u7279\u5f81\u59cb\u7ec8\u751f\u6548\uff0c\u5199\u9519\u4e5f\u4e0d\u4f1a\u524a\u5f31\u9632\u62a4\u3002
# \u4ee5\u540e\u51fa\u73b0\u65b0\u53d8\u79cd\uff0c\u5728\u6b64\u8ffd\u52a0\u4e00\u884c\u5373\u53ef\uff0c\u4e0d\u9700\u8981\u91cd\u88c5\u63d2\u4ef6\u3002
#
# \u683c\u5f0f\uff08\u4e00\u884c\u4e00\u6761\uff0c# \u5f00\u5934\u4e3a\u6ce8\u91ca\uff09\uff1a
#   node:<\u811a\u672c\u8282\u70b9\u540d>          \u4f8b: node:new_gene
#                              \u547d\u4e2d\u5373\u81ea\u52a8\u5220\u9664\u8be5\u8282\u70b9
#   mark:<\u6e90\u7801\u7279\u5f81\u4e32>          \u4f8b: mark:newvirus_keyword
#                              \u547d\u4e2d\u8282\u70b9\u5185\u5d4c\u4ee3\u7801\u5373\u5224\u5b9a\u4e3a\u6076\u610f
#   file:<scripts\u76ee\u5f55\u6587\u4ef6\u540d>   \u4f8b: file:newvirus.py
#                              \u547d\u4e2d\u5373\u88ab\u9694\u79bb\u6539\u540d
#   pattern:<\u53ef\u7591\u8bcd>           \u4f8b: pattern:keylog
#                              \u8282\u70b9\u540d\u542b\u8be5\u8bcd -> \u53ea\u62a5\u53ef\u7591\uff0c\u4e0d\u81ea\u52a8\u5220
#   strong:<\u5f3a\u7279\u5f81\u4e32>          \u4f8b: strong:evilkeyword
#                              \u547d\u4e2d\u624d\u7b97 userSetup.py \u88ab\u611f\u67d3
#
# \u4fee\u6539\u540e\u91cd\u542f Maya \u751f\u6548\u3002
# ---------------------------------------------------------------
"""

# \u6a21\u578b\u8f74\u5c5e\u6027\uff08\u8f74\u5fc3 pivot \u4e16\u754c\u5750\u6807 X/Y/Z\uff09\u4e09\u884c\u72ec\u7acb\u6570\u503c\u6846
AXIS_FIELDS = {}
AXIS_COLORS = {
    "x": (0.95, 0.45, 0.45),
    "y": (0.40, 0.78, 0.40),
    "z": (0.40, 0.60, 0.92),
}


def _safe_text(value):
    """\u628a\u5f02\u5e38/\u5b57\u8282\u4e32\u5b89\u5168\u8f6c\u6210 unicode \u6587\u672c\uff1bPy2/Py3 \u901a\u7528\u3002"""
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
    """\u628a\u7ed9\u5b9a\u8282\u70b9\u5217\u8868(transform/mesh)\u8f6c\u6210 shape \u5217\u8868\uff0c\u4f9b\u6cd5\u7ebf\u4f20\u9012\u53d6\u6e90\u6a21\u578b\u3002"""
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
    """\u6279\u91cf\u53d6\u7236\u8282\u70b9\uff1alistRelatives \u4e00\u6b21\u4f20\u591a\u4e2a\u5bf9\u8c61\u3001\u6309\u987a\u5e8f\u8fd4\u56de\u5bf9\u5e94\u7236\u8282\u70b9\u3002
    \u5206\u5757\u63d0\u4ea4\uff0c\u907f\u514d\u8d85\u957f\u547d\u4ee4\u884c\u3002\u8fd4\u56de {child: parent}\uff08\u65e0\u7236\u7684\u4e0d\u8fdb\u5b57\u5178\uff09\u3002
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
        # \u957f\u5ea6\u4e0d\u9f50\uff08\u6df7\u5408\u5c42\u7ea7 / \u6839\u8282\u70b9\uff09\u65f6\u9000\u56de\u9010\u4e2a\u67e5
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


# 1U \u8986\u76d6\u7387\u6805\u683c\u5206\u8fa8\u7387\uff1a1024\u00b2 \u7f51\u683c\uff0c\u5355\u4e2a\u7eb9\u7d20\u7ea6 0.0001%
_UV_GRID = 1024


def _raster_uv_coverage(polys, n=_UV_GRID):
    """\u628a\u7b2c\u4e00\u5957 UV \u7684\u9762\u4e09\u89d2\u5f62\u753b\u8fdb n\u00d7n \u4e8c\u503c\u7f51\u683c\uff0c\u8fd4\u56de 0..1 \u5185\u7684\u8986\u76d6\u6bd4\u4f8b\u3002
    \u91cd\u53e0 UV \u5728\u4e8c\u503c\u7f51\u683c\u91cc\u5408\u5e76\uff0c\u53ea\u7b97\u4e00\u6b21\uff1b0..1 \u5916\u7684\u90e8\u5206\u88ab\u7f51\u683c\u8fb9\u754c\u5929\u7136\u88c1\u6389\u3002
    \u7528\u626b\u63cf\u7ebf\u586b\u5145\u4e09\u89d2\u5f62\uff0c\u590d\u6742\u5ea6\u4e0e\u8986\u76d6\u9762\u79ef\u6210\u6b63\u6bd4\uff0c\u800c\u975e\u9010\u50cf\u7d20\u5168\u56fe\u626b\u63cf\u3002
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
                # \u6574\u6bb5\u5207\u7247\u8d4b\u503c\uff08C \u7ea7 memcpy\uff09\uff1b\u9010\u50cf\u7d20\u5199\u662f\u7eaf Python
                # \u53cc\u5c42\u5faa\u73af\uff0c1024\u00b2 \u6805\u683c\u4e0b\u8fd9\u4e00\u9879\u5c31\u80fd\u5403\u6389\u597d\u51e0\u79d2\u3002
                mask[row + x0:row + x1 + 1] = b"\x01" * (x1 - x0 + 1)
    # Py3 \u7684 bytearray.count \u53ea\u63a5\u53d7 bytes-like \u6216 int\uff0cchr(1) \u662f str \u2192
    # TypeError\uff08Py2 \u8d70 buffer \u534f\u8bae\u6070\u597d\u80fd\u8fc7\uff0c\u6240\u4ee5\u8fd9\u4e2a\u5751\u53ea\u4f1a\u6253\u5728 Maya 2022+ \u4e0a\uff0c
    # \u800c\u6587\u4ef6\u5934\u7684\u517c\u5bb9\u5c42\u660e\u786e\u5ba3\u79f0\u652f\u6301 2022+\uff09\u3002b"\x01" \u4e24\u4e2a\u7248\u672c\u90fd\u5408\u6cd5\u3002
    return mask.count(b"\x01") / float(n * n)


class _UvCtx(object):
    """\u4e00\u6b21\u6279\u91cf\u68c0\u67e5\u5185\u590d\u7528\u7684 UV \u6570\u636e\u7f13\u5b58\u3002

    UV \u6570\u636e\u6309 (shape, uvSet) \u7f13\u5b58\uff0c\u4e00\u6279\u68c0\u67e5\u91cc\u6bcf\u4e2a\u7f51\u683c\u7684\u6bcf\u5957 UV \u53ea\u8bfb\u4e00\u6b21\uff0c
    \u907f\u514d\u6bcf\u9879\u68c0\u6d4b\u5404\u8c03\u4e00\u6b21 _face_uv_polys\uff08\u91cd\u65b0 getUVs + getAssignedUVs\uff09\u3002

    \u751f\u547d\u5468\u671f\uff1a\u53ea\u5728\u4e00\u6279\u68c0\u67e5\uff08_run_group\uff09\u5185\u6709\u6548\uff1b\u5355\u72ec\u70b9\u67d0\u4e00\u9879\u65f6\u65b0\u5efa\u5b9e\u4f8b\uff0c
    \u8bfb\u5230\u7684\u6c38\u8fdc\u662f\u5f53\u524d\u6570\u636e\uff0c\u4e0d\u4f1a\u51fa\u73b0\u300c\u6539\u4e86 UV \u4f46\u663e\u793a\u8fd8\u662f\u65e7\u503c\u300d\u7684\u9648\u65e7\u7f13\u5b58\u3002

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
    """1U\u586b\u5145\u7387\uff1a\u7b2c\u4e00\u5957 UV \u5728 0..1 \u65b9\u5757\u5185\u7684\u6805\u683c\u5316\u53bb\u91cd\u8986\u76d6\u7387\uff08\u4fe1\u606f\u7c7b\uff0c\u53ea\u663e\u793a\u5360\u6bd4\uff09\u3002
    \u628a UV \u9762\u4e09\u89d2\u5316\u540e\u753b\u8fdb 1024\u00b2 \u4e8c\u503c\u7f51\u683c\uff0c\u6570\u88ab\u8986\u76d6\u7684\u7eb9\u7d20\uff1a\u91cd\u53e0\u53ea\u7b97\u4e00\u6b21\uff0c
    0..1 \u5916\u7684 UV \u4e0d\u8ba1\u5165\uff0c\u7ed3\u679c\u59cb\u7ec8\u5728 0..100%\u3002
    \u53ea\u7b97\u7b2c\u4e00\u4e2a\u9009\u4e2d\u7269\u4f53\uff0c\u4e0d\u968f\u591a\u9009\u7d2f\u52a0\uff1b\u56fa\u5b9a\u8bfb\u7b2c\u4e00\u901a\u9053 sets[0]\uff0c\u4e0d\u53d7\u5f53\u524d UV \u901a\u9053\u5f71\u54cd\u3002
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
        return ("info", u"\u65e0UV")
    return ("info", u"%.1f%%" % (100.0 * coverage))


def det_uv_channels(meshes):
    """UV \u901a\u9053\u6570\u91cf + \u62ec\u53f7\u5185\u5217\u51fa\u8be5\u7269\u4f53\u5df2\u6709\u7684\u5168\u90e8\u901a\u9053\u540d\uff08\u5f62\u5982 "2(1u,2u)"\uff09+ \u547d\u540d\u89c4\u8303\u5224\u65ad\u3002

    \u6309\u5e8f\u68c0\u67e5\u7b2c i \u4e2a\u901a\u9053\u540d\u5fc5\u987b\u6070\u597d\u4e3a\u5c0f\u5199 "iu"\uff081u/2u/3u\u2026\uff0ci \u4ece 1 \u8d77\uff09\uff1b
    \u5168\u90e8\u7b26\u5408 \u2192 ok\uff08\u7ed3\u679c\u6846\u7eff\u8272\uff09\uff0c\u4efb\u4e00\u4e0d\u7b26\uff08\u5927\u5199/\u4e71\u5e8f/\u591a\u5b57/\u7f3a\u901a\u9053\uff09\u2192 bad\uff08\u7ea2\u8272\uff09\u3002
    \u62ec\u53f7\u91cc\u663e\u793a\u300c\u5168\u90e8\u901a\u9053\u540d\u300d\uff08\u9017\u53f7\u8fde\u63a5\uff09\uff1b\u65e0\u901a\u9053\u5219\u4e0d\u663e\u793a\u62ec\u53f7\u3002

    \u6587\u672c\u4ecd\u539f\u6837\u663e\u793a\uff08VALUE_KEYS\uff09\u3002

    """
    parts = []
    all_match = True
    for s in meshes:
        fn, dag = _fn_of(s)
        sets = _uv_sets(fn)
        cnt = len(sets)
        # \u547d\u540d\u89c4\u8303\uff1a\u7b2c i \u4e2a\u901a\u9053\uff081-based\uff09\u5fc5\u987b\u6070\u597d\u53eb\u5c0f\u5199 "%du"\uff1b\u65e0\u901a\u9053\u89c6\u4e3a\u4e0d\u5408\u89c4
        if cnt == 0:
            all_match = False
        names = []
        for i, name in enumerate(sets, start=1):
            safe = _safe_text(name)
            names.append(safe)
            if safe != u"%du" % i:
                all_match = False
        # \u62ec\u53f7\u91cc\u663e\u793a\u5df2\u6709\u7684\u5168\u90e8\u901a\u9053\u540d\uff08\u9017\u53f7\u8fde\u63a5\uff09\uff0c\u65e0\u901a\u9053\u53ea\u663e\u793a\u6570\u91cf
        parts.append(u"%d(%s)" % (cnt, u",".join(names)) if names else u"%d" % cnt)
    if not parts:
        return ("info", u"\u672a\u9009\u7f51\u683c")
    return ("ok" if all_match else "bad", u", ".join(parts))


def _mesh_world_area(fn, dag):
    """\u4e16\u754c\u7a7a\u95f4\u8868\u9762\u79ef\uff1a\u9010\u9762\u4e09\u89d2\u5316\u540e\u7528\u53c9\u79ef\u957f\u5ea6\u6c42\u548c\uff08\u542b\u7269\u4f53\u7f29\u653e\uff09\u3002

    \u6027\u80fd\uff1a\u9876\u70b9\u53ea\u53d8\u6362\u4e00\u6b21\uff08\u540c\u4e00\u9876\u70b9\u88ab\u591a\u4e2a\u9762\u5f15\u7528\u65f6\u4e5f\u53ea\u53d8\u6362\u4e00\u6b21\uff09\uff0c
    \u53c9\u79ef\u7528\u7eaf Python \u6d6e\u70b9\u7b97\uff08\u6570\u5b66\u7b49\u4ef7\uff0c\u540c\u4e3a\u53cc\u7cbe\u5ea6\uff09\u3002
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
    """3U\u7cbe\u5ea6\uff1a\u7b2c\u4e09\u5957 UV \u5728 1024 \u8d34\u56fe\u4e0b\u7684 texel density\uff08px / \u4e16\u754c\u5355\u4f4d\uff09\u3002
    density = sqrt(UV\u9762\u79ef) * 1024 / sqrt(\u4e16\u754c\u9762\u79ef)\u3002\u4fe1\u606f\u7c7b\uff0c\u53ea\u663e\u793a\u6570\u5b57\uff1b
    \u6ca1\u6709\u7b2c\u4e09\u5957 UV\uff08\u6216\u9762\u79ef\u65e0\u6548\uff09\u65f6\u663e\u793a\u300c\u65e03U\u300d\u3002
    """
    if not meshes:
        return ("info", u"\u672a\u9009\u7f51\u683c")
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
        return ("info", u"\u65e03U")
    density = math.sqrt(total_uv_area) * 1024.0 / math.sqrt(total_world_area)
    return ("info", u"%.3f" % density)


def det_uv2_flip(meshes, ctx=None):
    """2U\u53cd\u8f6c\uff1a\u6309 Maya \u5b98\u65b9\u300c\u9762\u6a21\u5f0f\u4e0b UV \u80cc\u9762\u300d\u53e3\u5f84\u5224\u65ad\u7b2c\u4e8c\u5957 UV\u3002

    Maya UV \u7f16\u8f91\u5668 Shade UVs\uff1a\u9010\u9762\u6309 UV \u4e8c\u7ef4\u7ed5\u5e8f\u5224\u6b63\u9762/\u80cc\u9762\u2014\u2014
    \u6b63\u9762(\u84dd)\u5bf9\u5e94 UV \u9762\u6709\u5411\u9762\u79ef > 0\uff0c\u80cc\u9762(\u7ea2)\u5bf9\u5e94 < 0\u3002Maya \u9ed8\u8ba4\u57fa\u672c\u4f53
    UV \u5168\u90e8 area>0\uff08\u5b9e\u6d4b\uff09\uff0cpolyFlipUV \u7ffb\u8f6c\u540e\u53d8 area<0\u3002
    \u56e0\u6b64\u80cc\u9762(area<0)\u5373\u4e3a\u53cd\u8f6c\u9762\uff0c\u9010\u9762\u7edf\u8ba1\u80cc\u9762\u6570\uff1b\u4e0d\u7528\u300c\u5c11\u6570\u670d\u4ece\u591a\u6570\u300d\u7684
    \u6298\u4e2d\u5224\u5b9a\uff08\u6574\u58f3\u955c\u50cf\u3001\u6240\u6709\u9762\u90fd\u7ffb\u8f6c\u65f6\u90a3\u79cd\u53e3\u5f84\u4f1a\u6f0f\u68c0\u62a5 ok\uff09\u3002
    \u904d\u5386\u5168\u90e8\u9009\u4e2d\u7269\u4f53\u7d2f\u52a0\u80cc\u9762\u6570\u2014\u2014\u4e0d\u80fd\u9047\u5230\u7b2c\u4e00\u4e2a\u6709 UV2 \u7684\u7269\u4f53\u5c31 return\uff0c
    \u5426\u5219\u300c\u597d\u7269\u4f53\u5728\u524d\u3001\u574f\u7269\u4f53\u5728\u540e\u300d\u65f6\u4f1a\u6f0f\u68c0\u3002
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
        return ("info", u"\u65e0UV2")
    if total_valid == 0:
        return ("info", u"\u65e0\u6709\u6548\u9762")
    return ("ok" if total_back == 0 else "bad", u"%d" % total_back)


def det_uv2_out(meshes, ctx=None):
    """2U\u6ea2\u51fa\uff1a\u7b2c\u4e8c\u5957 UV \u662f\u5426\u6709\u5750\u6807\u6ea2\u51fa [0,1]\u3002

    \u904d\u5386\u5168\u90e8\u9009\u4e2d\u7269\u4f53\u7d2f\u52a0\u6ea2\u51fa\u9876\u70b9\u6570\uff1b\u4e0d\u80fd\u9047\u5230\u7b2c\u4e00\u4e2a\u6709 UV2 \u7684\u7269\u4f53\u5c31 return\uff0c
    \u5426\u5219\u300c\u597d\u7269\u4f53\u5728\u524d\u3001\u574f\u7269\u4f53\u5728\u540e\u300d\u65f6\u4f1a\u6f0f\u68c0\u3002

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
        return ("info", u"\u65e0UV2")
    return ("ok" if out_n == 0 else "bad", u"%d" % out_n)


# EPS \u7528\u4e8e UV \u91cd\u53e0\u5224\u5b9a\u7684\u5bb9\u5dee
_EPS = 1e-9


def _poly_area(poly):
    """\u591a\u8fb9\u5f62\u6709\u5411\u9762\u79ef\u7edd\u5bf9\u503c\uff08\u978b\u5e26\u516c\u5f0f\uff09\u3002"""
    if len(poly) < 3:
        return 0.0
    total = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        total += x1 * y2 - x2 * y1
    return abs(total) * 0.5


def _fan_tris(poly):
    """\u6247\u5f62\u4e09\u89d2\u5316\uff0c\u4e22\u5f03\u96f6\u9762\u79ef\u4e09\u89d2\u5f62\u3002"""
    tris = []
    for i in range(1, len(poly) - 1):
        tri = [poly[0], poly[i], poly[i + 1]]
        if _poly_area(tri) > _EPS:
            tris.append(tri)
    return tris


def _project(tri, ax, ay):
    """\u4e09\u89d2\u5f62\u5728\u7ed9\u5b9a\u8f74\u4e0a\u7684\u6295\u5f71\u533a\u95f4\u3002

    \u4e0d\u5206\u914d\u4e2d\u95f4\u5217\u8868\uff1aSAT \u5185\u5c42\u8c03\u7528\u6781\u9891\u7e41\uff08\u6bcf\u5bf9\u4e09\u89d2\u5f62 6 \u6b21\uff09\u3002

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
    """SAT \u5206\u79bb\u8f74\uff1a\u4e24\u4e09\u89d2\u5f62\u662f\u5426\u6709\u5b9e\u8d28\u9762\u79ef\u91cd\u53e0\uff08\u5171\u8fb9/\u5171\u70b9\u4e0d\u7b97\uff09\u3002"""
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
    """\u6309\u9762\u8bfb\u53d6\u6307\u5b9a UV \u901a\u9053\u7684\u591a\u8fb9\u5f62\u9876\u70b9 UV\uff08\u4e0d\u5207\u6362 currentUVSet\uff09\u3002"""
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
    """2U\u91cd\u53e0\uff08\u6309\u9762\u68c0\u67e5\uff09\uff1a\u7b2c\u4e8c\u5957 UV \u7684\u9762\u4e4b\u95f4\u662f\u5426\u5b58\u5728 UV \u9762\u79ef\u91cd\u53e0\u6216\u9000\u5316\u9762\u3002

    \u6027\u80fd\uff1a\u5148\u7b97\u6bcf\u4e2a\u9762\u7684 UV \u5305\u56f4\u76d2\uff0c\u6309 Umin \u626b\u63cf\uff0c\u53ea\u5bf9\u6bd4 U/V \u5305\u56f4\u76d2\u76f8\u4ea4\u7684\u9762\uff0c
    \u518d\u5bf9\u5019\u9009\u9762\u505a SAT\uff1b\u907f\u514d\u5bf9\u5168\u90e8\u9762\u5bf9\u505a O(n^2) \u7684 SAT\uff08\u9762\u591a\u65f6\u7684\u4e3b\u8981\u5361\u987f\u6e90\uff09\u3002
    \u5224\u5b9a\u53e3\u5f84\u4e0e\u9010\u5bf9\u6bd4\u5bf9\u5b8c\u5168\u4e00\u81f4\uff1a\u5171\u8fb9/\u5171\u70b9\u4e0d\u7b97\uff0c\u9000\u5316\u9762\u7b97\u5f02\u5e38\u3002

    \u5224\u5b9a\u7edf\u4e00\u7531 _uv2_overlap_bad_faces \u63d0\u4f9b\uff0c\u672c\u51fd\u6570\u53ea\u505a\u6c47\u603b\uff0c\u907f\u514d\u4e24\u4efd\u5b9e\u73b0\u6f02\u79fb\u3002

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
        return ("info", u"\u65e0UV2")
    return ("ok" if bad == 0 else "bad", u"%d" % bad)


# ---------------- UV \u95f4\u8ddd\u68c0\u67e5\uff08UV\u5c9b padding\uff09----------------
# \u4e1a\u754c\u53e3\u5f84\uff08UV Inspect / UVO / Atlas QA Studio\uff09\uff1a\u6309\u5171\u4eab UV \u9876\u70b9\u628a\u9762\u5408\u5e76\u6210\u5c9b\uff0c
# \u4e0d\u540c\u5c9b\u4e4b\u95f4\u4fdd\u6301\u8db3\u591f\u95f4\u9699\uff0c\u5426\u5219\u70d8\u7119/mipmap \u65f6\u989c\u8272\u4f1a\u4e92\u76f8\u6e17\u900f\u3002\u9608\u503c\u4ee5\u8d34\u56fe\u50cf\u7d20\u8ba1\uff0c
# \u8fd9\u91cc\u6309 1024 \u8d34\u56fe 4px = 4/1024 UV \u5355\u4f4d\uff1bUV \u5750\u6807\u5728 0..1 \u5916\u4ecd\u6309\u540c\u4e00\u5c3a\u5ea6\u6bd4\u8f83\u3002
# \u53e3\u5f84\uff1aUV \u95f4\u8ddd\u53ea\u8bfb\u300c\u5f53\u524d UV \u96c6\u300d\uff08\u5f53\u524d\u6b63\u5728\u7f16\u8f91/\u663e\u793a\u7684\u90a3\u4e00\u5957 UV\uff09\uff0c
# \u4e0d\u68c0\u67e5\u5176\u5b83 UV \u96c6\uff1b\u4e0d\u4f1a\u56e0\u4e3a\u5f53\u524d UV \u96c6\u8bfb\u53d6\u5931\u8d25\u5c31\u9000\u56de\u7b2c\u4e00\u5957\u53bb\u7b97\u522b\u7684\u901a\u9053\u3002


def _current_uv_set_name(shape, fn, sets):
    """\u8fd4\u56de\u5f53\u524d UV \u96c6\u540d\uff1b\u53d6\u4e0d\u5230\u65f6\u8fd4\u56de None\uff08\u56de\u9000\u4e0e\u5426\u7531\u8c03\u7528\u65b9\u51b3\u5b9a\uff09\u3002

    \u5f53\u524d UV \u96c6\u7528 MFnMesh.currentUVSetName() \u8bfb\u53d6\uff1a\u5b83\u4e0e getUVSetNames()
    \u540c\u6e90\u3001\u547d\u540d\u4e00\u81f4\uff08\u542b\u547d\u540d\u7a7a\u95f4\uff09\uff0c\u8fd4\u56de\u5355\u4e2a\u5b57\u7b26\u4e32\uff0c\u662f Maya \u5b98\u65b9\u53e3\u5f84\u3002
    cmds.polyUVSet -q -currentUVSet \u8fd4\u56de list\uff0c\u4e14\u5728\u591a\u7269\u4f53/\u547d\u540d\u7a7a\u95f4\u573a\u666f\u4e0b
    \u4e0d\u5982 API \u7a33\uff0c\u4ec5\u4f5c API \u4e0d\u53ef\u7528\u65f6\u7684\u515c\u5e95\u3002
    \u53ea\u5728\u7ed3\u679c\u786e\u5b9e\u5c5e\u4e8e\u672c\u7f51\u683c\u7684 UV \u96c6\u5217\u8868\u65f6\u624d\u91c7\u7528\uff1b\u672c\u51fd\u6570\u4e0d\u81ea\u884c\u56de\u9000\u5230 sets[0]\uff0c
    \u7531\u8c03\u7528\u65b9\u6309\u300c\u6f0f\u68c0\u4ee3\u4ef7\u300d\u51b3\u5b9a\u56de\u9000\u7b56\u7565\u3002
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
    # API \u4e0d\u53ef\u7528/\u8bfb\u5230\u7a7a\u65f6\u7684\u515c\u5e95\uff1a\u4ecd\u8d70 cmds \u67e5\u8be2\u5f53\u524d\u96c6\uff0c\u4e0d\u56de\u9000\u7b2c\u4e00\u5957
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
    """\u6309\u5171\u4eab UV \u9876\u70b9\u7528\u5e76\u67e5\u96c6\u628a\u9762\u5206\u6210 UV \u5c9b\uff0c\u8fd4\u56de list[set(face_index)]\u3002
    \u5171\u4eab\u540c\u4e00\u91cf\u5316 UV \u9876\u70b9\u7684\u9762\u5f52\u4e3a\u540c\u5c9b\uff1b\u63a5\u7f1d\u5904\u540c 3D \u9876\u70b9\u56e0 UV \u4e0d\u540c\u81ea\u7136\u65ad\u5f00\u3002"""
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
    """\u6536\u96c6\u5c9b\u7684 UV \u8fb9\uff08\u53bb\u91cd\uff09\uff0c\u8fd4\u56de\u8fb9\u5217\u8868 [(p, q), ...]\u3002"""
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
    """\u4e24\u7ebf\u6bb5\u662f\u5426\u4e25\u683c\u76f8\u4ea4\uff08\u7528\u4e8e\u5224\u5b9a\u5c9b\u8fb9\u754c\u4ea4\u53c9 \u2192 \u8ddd\u79bb 0\uff09\u3002"""
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1 = cross(c, d, a)
    d2 = cross(c, d, b)
    d3 = cross(a, b, c)
    d4 = cross(a, b, d)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def _pt_seg_dist(p, a, b):
    """\u70b9 p \u5230\u7ebf\u6bb5 ab \u7684\u6700\u77ed\u8ddd\u79bb\u3002"""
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
    """\u4e24\u7ebf\u6bb5\u6700\u77ed\u8ddd\u79bb\uff08\u76f8\u4ea4\u4e3a 0\uff09\u3002"""
    if _seg_intersect(a, b, c, d):
        return 0.0
    return min(_pt_seg_dist(a, c, d), _pt_seg_dist(a, d, c),
               _pt_seg_dist(b, c, d), _pt_seg_dist(b, d, c))


def _edge_bbox(edge):
    """\u8fb9\u7684\u5305\u56f4\u76d2 (umin, umax, vmin, vmax)\uff0c\u4e0e _island_bbox \u540c\u683c\u5f0f\u3002"""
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
    """\u4e24\u8f74\u5bf9\u9f50\u5305\u56f4\u76d2\u7684\u6700\u77ed\u8ddd\u79bb\uff08\u4e0d\u76f8\u4ea4\u4e3a\u6b63\uff09\u3002"""
    dx = max(b1[0] - b2[1], b2[0] - b1[1], 0.0)
    dy = max(b1[2] - b2[3], b2[2] - b1[3], 0.0)
    return math.sqrt(dx * dx + dy * dy)


def _bbox_gap2(b1, b2):
    """\u4e24\u5305\u56f4\u76d2\u6700\u77ed\u8ddd\u79bb\u7684\u5e73\u65b9\uff08\u7701\u6389 sqrt\uff0c\u53ea\u7528\u4e8e\u526a\u679d\u6bd4\u8f83\uff09\u3002

    \u4e0e _bbox_gap\u00b2 \u4e25\u683c\u7b49\u4ef7\uff08\u5305\u62ec\u76d2\u5b50\u4e0d\u5408\u6cd5\u7684\u60c5\u51b5\uff09\uff1a\u8fd9\u91cc\u9010\u9879\u7167\u6284\u4e0a\u9762
    max(a, b, 0.0) \u7684\u8bed\u4e49\u5199\u6210\u663e\u5f0f\u5206\u652f\uff0c\u4e0d\u4f9d\u8d56\u300cu0<=u1\u3001v0<=v1\u300d\u7684\u524d\u63d0\u3002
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
    """\u628a\u7ebf\u6bb5\u88c1\u5230\u6709\u6548 UV \u533a\u57df [0,1]\u00b2 \u5185\uff0c\u8fd4\u56de\u88c1\u526a\u540e\u7684\u5b50\u7ebf\u6bb5\uff1b\u5b8c\u5168\u5728\u5916\u8fd4\u56de None\u3002

    UV \u95f4\u8ddd\u53ea\u5728\u6709\u6548 UV \u533a\u57df\u5185\u6709\u610f\u4e49\u2014\u2014\u70d8\u7119\u65f6 tile \u5916\u7684 UV \u4f1a\u88ab clamp
    \u6216\u88c1\u6389\uff0c\u4e0d\u4ea7\u751f\u4efb\u4f55\u50cf\u7d20\uff0c\u90a3\u91cc\u6ca1\u6709\u6c9f\u53ef\u7559\uff1b\u8d8a\u754c\u672c\u8eab\u4e0d\u7b97\u95f4\u8ddd\u4e0d\u8db3\uff0c
    \u53ea\u5728\u7ed3\u679c\u91cc\u4ee5\u300cN\u8d8a\u754c\u300d\u6807\u51fa\u3002\u6240\u4ee5\u5c9b\u95f4\u8ddd\u79bb\u53ea\u91cf\u88c1\u5230 tile \u5185\u7684\u771f\u5b9e\u8fb9\u754c\u6bb5\u3002

    \u7528 Liang-Barsky \u53c2\u6570\u88c1\u526a\u3002\u5b8c\u5168\u843d\u5728 tile \u5185\u65f6\u539f\u6837\u8fd4\u56de\u4e24\u7aef\u70b9\uff08\u4e0d\u505a\u6d6e\u70b9
    \u91cd\u7b97\uff09\uff0c\u4fdd\u8bc1\u4e0e\u9010\u6bb5\u7cbe\u7b97\u5728\u6570\u503c\u4e0a\u9010\u4f4d\u4e00\u81f4\u3002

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
                return None              # \u4e0e\u8be5\u8fb9\u5e73\u884c\u4e14\u5728\u5916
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
        return (p, q)                    # \u5b8c\u5168\u5728 tile \u5185\uff1a\u539f\u6837\u8fd4\u56de
    if t1 - t0 <= 1e-12:
        return None                      # \u9000\u5316\uff08\u64e6\u8fb9\u6216\u64e6\u89d2\uff09
    return ((x0 + t0 * dx, y0 + t0 * dy), (x0 + t1 * dx, y0 + t1 * dy))


def _island_out_of_tile(edges):
    """\u5c9b\u7684\u8fb9\u754c\u662f\u5426\u8d8a\u51fa\u6709\u6548 UV \u533a\u57df [0,1]\u00b2\u3002

    \u7528\u6765\u628a\u300c\u8d8a\u754c\u300d\u548c\u300c\u8d34\u8fb9\u300d\u5206\u5f00\u2014\u2014\u4e24\u8005\u7684\u5230\u8fb9\u754c\u8ddd\u79bb\u90fd\u662f 0\uff0c
    \u4f46\u6027\u8d28\u5b8c\u5168\u4e0d\u540c\uff1a\u8d34\u8fb9\u662f padding \u4e0d\u8db3\uff08\u95f4\u8ddd\u9879\u7ba1\uff09\uff0c\u8d8a\u754c\u662f UV \u6ea2\u51fa
    \uff08\u53ea\u8d1f\u8d23\u63d0\u793a\uff0c\u4e0d\u53c2\u4e0e\u7ea2\u7eff\u5224\u5b9a\uff09\u3002
    \u5224\u5b9a\u4e0e\u300c2U\u6ea2\u51fa\u300d\u4e00\u81f4\uff1a\u9876\u70b9\u5750\u6807 < 0 \u6216 > 1 \u5373\u7b97\u8d8a\u754c\u3002

    """
    for a, b in edges:
        for (x, y) in (a, b):
            if x < 0.0 or x > 1.0 or y < 0.0 or y > 1.0:
                return True
    return False


def _island_to_border_dist(edges):
    """\u5355\u4e2a UV \u5c9b\u5230 UV \u8fb9\u754c(0..1 tile)\u7684\u6700\u77ed\u8ddd\u79bb\uff08UV \u5355\u4f4d\uff09\u3002

    \u7528\u5c9b\u7684\u5b9e\u9645\u8fb9\u754c\u7ebf\u6bb5\u5230 tile \u56db\u6761\u8fb9\u7684\u6700\u77ed\u8ddd\u79bb\uff0c\u4e0e\u5c9b\u2194\u5c9b\u7528\u540c\u4e00\u5957
    \u7ebf\u6bb5\u51e0\u4f55\u53e3\u5f84\u3002

    \u5bf9\u5b8c\u5168\u843d\u5728 tile \u5185\u7684\u5c9b\uff0c\u8fd9\u4e0e bbox \u516c\u5f0f min(u0, 1-u1, v0, 1-v1)
    \u6570\u5b66\u7b49\u4ef7\u2014\u2014bbox \u7684 min-u \u5c31\u662f\u5c9b\u4e0a\u67d0\u4e2a\u70b9\u7684 u\uff0c\u5230\u7ad6\u76f4\u8fb9\u7684\u5782\u8db3\u4e5f\u5fc5\u7136
    \u843d\u5728\u8fb9\u6bb5\u8303\u56f4\u5185\u3002\u7528\u771f\u5b9e\u8fb9\u754c\u662f\u4e3a\u4e86\u53e3\u5f84\u7edf\u4e00\uff08\u4e24\u4e2a\u6307\u6807\u540c\u6e90\uff09\uff0c\u5e76\u628a
    \u8d8a\u754c/\u538b\u7ebf\u8fd9\u4e9b\u8fb9\u754c\u60c5\u51b5\u663e\u5f0f\u5224\u5b9a\u51fa\u6765\u3002

    \u5c9b\u6574\u4f53\u843d\u5728 tile \u4e4b\u5916 \u2192 \u8ddd\u79bb\u8bb0 0\uff08\u5df2\u8d34/\u8d8a\u8fc7\u8fb9\u754c\uff09\u3002

    """
    if not edges:
        return 0.0
    bb = _island_bbox(edges)
    if bb is None:
        return 0.0
    u0, u1, v0, v1 = bb
    # \u5b8c\u5168\u5728 tile \u5916\uff08\u4e0e [0,1]\u00b2 \u4e0d\u76f8\u4ea4\uff09\u2192 \u89c6\u4e3a 0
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
    """\u8ba1\u7b97\u5f53\u524d UV \u96c6\uff08\u6b63\u5728\u7f16\u8f91/\u663e\u793a\u7684\u90a3\u4e00\u5957\uff09\u91cc\u4e24\u7c7b\u6700\u5c0f\u95f4\u8ddd\uff08UV \u5355\u4f4d\uff09\uff1a

    (island_gap, border_gap, bad_pairs, bad_border, out_islands)

      island_gap\uff1a\u4e0d\u540c UV \u5c9b\u4e4b\u95f4\u7684\u6700\u5c0f\u8fb9\u754c\u8ddd\u79bb\uff1b\u4e0d\u8db3 2 \u5c9b\u65f6\u4e3a None\u3002
      border_gap\uff1a\u4efb\u4e00 UV \u5c9b\u5230 UV \u8fb9\u754c(0..1)\u7684\u6700\u5c0f\u8ddd\u79bb\uff1b\u65e0\u5c9b\u65f6\u4e3a None\u3002
      bad_pairs\uff1a\u95f4\u8ddd\u4f4e\u4e8e\u9608\u503c thr_uv \u7684\u5c9b\u5bf9\u6570\u91cf\uff08thr_uv \u4e3a None \u65f6\u6052\u4e3a 0\uff09\u3002
      bad_border\uff1a\u5230\u8fb9\u754c\u8ddd\u79bb\u4f4e\u4e8e\u9608\u503c\u7684\u5c9b\u6570\u91cf\u3002
      out_islands\uff1a\u8d8a\u51fa [0,1]\u00b2 \u7684\u5c9b\u6570\u91cf\u3002

    \u5c9b\u6309\u5171\u4eab UV \u9876\u70b9\u5206\u7ec4\uff08\u63a5\u7f1d\u5904\u65ad\u5f00\uff09\uff1b\u5c9b\u95f4\u5148 bbox \u9884\u8fc7\u6ee4\u518d\u7b97\u7ebf\u6bb5\u6700\u77ed\u8ddd\u79bb\uff0c
    \u5e76\u53d6\u5168\u5c40\u6700\u5c0f\u503c\u3002\u591a\u4e2a\u7269\u4f53\u53d6\u6240\u6709\u7269\u4f53\u7684\u6700\u5c0f\u503c\u3002\u6bcf\u4e2a\u7269\u4f53\u53ea\u8bfb\u5b83\u81ea\u5df1\u7684\u5f53\u524d
    UV \u96c6\uff08_current_uv_set_name\uff09\uff0c\u53d6\u4e0d\u5230\u5f53\u524d\u96c6\u5c31\u8df3\u8fc7\uff0c\u4e0d\u68c0\u67e5\u5176\u5b83 UV \u96c6\u3002

    \u6027\u80fd\uff1a\u7ebf\u6bb5-\u7ebf\u6bb5\u8ddd\u79bb\u662f\u7eaf Python \u53cc\u5faa\u73af\uff0cUV \u5c9b\u4e00\u591a\u5c31\u662f\u4e3b\u8981\u5361\u987f\u6e90
    \uff08\u51e0\u5341\u4e2a\u5c9b\u5c31\u80fd\u5230\u79d2\u7ea7\uff09\u3002\u7ed9\u6bcf\u6761\u8fb9\u9884\u8ba1\u7b97\u5305\u56f4\u76d2\uff0c\u8fb9\u5bf9\u4e4b\u95f4\u5148\u7528
    \u300c\u8fb9 bbox vs \u5bf9\u65b9\u5c9b bbox\u300d\u300c\u8fb9 bbox vs \u8fb9 bbox\u300d\u6c42\u8ddd\u79bb\u4e0b\u754c\uff0c\u4e0b\u754c\u5df2\u7ecf\u4e0d
    \u5c0f\u4e8e\u5f53\u524d\u6700\u4f18\u89e3\u7684\u76f4\u63a5\u8df3\u8fc7\u3002\u53ea\u526a\u679d\u4e0d\u7b97\u8ddd\u79bb\uff0c\u5224\u5b9a\u7ed3\u679c\u4e0e\u9010\u5bf9\u7cbe\u7b97\u5b8c\u5168\u4e00\u81f4\u3002

    \u526a\u679d\u754c\u53d6 max(\u5f53\u524d\u6700\u5c0f\u503c, \u9608\u503c)\uff1abbox \u4e0b\u754c >= \u8be5\u754c\u65f6\uff0c\u8fd9\u4e00\u5bf9\u65e2\u4e0d\u53ef\u80fd
    \u5237\u65b0\u5168\u5c40\u6700\u5c0f\u503c\u3001\u4e5f\u4e0d\u53ef\u80fd\u4f4e\u4e8e\u9608\u503c\uff0c\u6240\u4ee5\u6700\u5c0f\u503c\u4e0e\u8ba1\u6570\u4e24\u8fb9\u90fd\u662f\u7cbe\u786e\u7684\u3002

    \u5c9b\u95f4\u8ddd\u79bb\u53ea\u91cf\u300c\u6709\u6548 UV \u533a\u57df\u300d\u5185\u7684\u51e0\u4f55\u2014\u2014\u8d8a\u51fa tile \u7684\u90e8\u5206\u5728\u70d8\u7119\u65f6\u4f1a\u88ab
    clamp \u6216\u88c1\u6389\uff0c\u4e0d\u4ea7\u751f\u50cf\u7d20\uff0c\u90a3\u91cc\u6ca1\u6709\u6c9f\u53ef\u7559\uff1b\u8d8a\u754c\u672c\u8eab\u4e0d\u7b97\u95f4\u8ddd\u4e0d\u8db3\uff0c\u53ea\u505a
    \u6587\u5b57\u63d0\u793a\u3002\u6240\u4ee5\u6bcf\u6761\u771f\u5b9e\u8fb9\u754c\u8fb9\u5148\u88c1\u5230 [0,1]\u00b2\uff0c\u5c9b\u95f4\u8ddd\u79bb\u53ea\u7528\u88c1\u5230 tile \u5185\u7684
    \u90e8\u5206\uff08\u9010\u6bb5\u88c1\u526a\u771f\u5b9e\u8fb9\uff0c\u4e0d\u751f\u6210\u6cbf tile \u8fb9\u754c\u7684\u5047\u8fb9\uff09\u3002\u5c9b\u2194\u8fb9\u754c\u8ddd\u79bb\u4ecd\u6309
    \u672a\u88c1\u526a\u7684\u8fb9\u7b97\uff1a\u8d8a\u51fa tile \u7684\u5c9b\u8ddd\u79bb\u8bb0 0\u3002

    \u8d8a\u754c\u7684\u5c9b\u5230\u8fb9\u754c\u8ddd\u79bb\u6052\u4e3a 0\uff0c\u4f46\u90a3\u5c5e\u4e8e UV \u6ea2\u51fa\u3001\u4e0d\u662f padding \u4e0d\u8db3\uff0c
    \u6240\u4ee5\u5b83\u4eec\u4e0d\u8ba1\u5165 bad_border\uff08\u8d34\u8fb9\u8d85\u6807\u5c9b\u6570\uff09\u4e0e border_gap\uff08\u5230\u8fb9\u754c
    \u6700\u5c0f\u8ddd\u79bb\uff09\uff0c\u5355\u72ec\u8bb0\u5728 out_islands \u4e0a\u2014\u2014\u53ea\u7528\u5b83\u505a\u6587\u5b57\u63d0\u793a\uff0c\u4e0d\u53c2\u4e0e\u7ea2\u7eff\u5224\u5b9a\u3002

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
        # \u4f18\u5148\u7528\u5f53\u524d UV \u96c6\uff1b\u53d6\u4e0d\u5230\u65f6\u56de\u9000\u7b2c\u4e00\u5957\u2014\u2014\u6a21\u578b\u81ea\u68c0\u5de5\u5177\u5b81\u53ef\u6d4b\u5230\u522b\u7684
        # \u901a\u9053\uff0c\u4e5f\u4e0d\u80fd\u628a\u6574\u4e2a\u7f51\u683c\u8e22\u51fa\u68c0\u67e5\uff08\u90a3\u4f1a\u8ba9\u6709 UV \u7684\u6a21\u578b\u663e\u793a\u300c\u65e0UV\u300d\uff09\u3002
        set_name = _current_uv_set_name(s, fn, sets) or sets[0]
        polys = ctx.polys(s, set_name) if ctx is not None else _face_uv_polys(fn, set_name)
        if not polys:
            continue
        islands = _uv_islands(polys)
        # \u5c9b\u95f4\u8ddd\u79bb\u53ea\u91cf\u300c\u6709\u6548 UV \u533a\u57df\u300d\u5185\u7684\u51e0\u4f55\u3002
        # \u8d8a\u51fa tile \u7684\u90e8\u5206\u5728\u70d8\u7119\u65f6\u4f1a\u88ab clamp/\u88c1\u6389\uff0c\u4e0d\u4ea7\u751f\u50cf\u7d20\uff0c\u90a3\u91cc\u6ca1\u6709\u6c9f\u53ef\u7559\uff1b
        # \u8d8a\u754c\u672c\u8eab\u4e0d\u7b97\u95f4\u8ddd\u4e0d\u8db3\u3002\u6240\u4ee5\u8fd9\u91cc\u628a\u6bcf\u6761\u771f\u5b9e\u8fb9\u754c\u8fb9\u88c1\u5230 [0,1]\u00b2\uff0c
        # \u53ea\u7528\u88c1\u5230 tile \u5185\u7684\u90e8\u5206\u53c2\u4e0e\u5c9b\u95f4\u8ddd\u79bb\u8ba1\u7b97\u3002
        # \u6ce8\u610f\u662f\u300c\u9010\u6bb5\u88c1\u526a\u771f\u5b9e\u8fb9\u300d\uff0c\u4e0d\u505a\u591a\u8fb9\u5f62\u88c1\u526a\u2014\u2014\u591a\u8fb9\u5f62\u88c1\u526a\u4f1a\u5728 tile \u8fb9\u754c\u4e0a
        # \u5207\u51fa\u4e00\u6761\u5047\u8fb9\uff0c\u4e24\u4e2a\u8d34\u8fb9\u5c9b\u6cbf\u8fb9\u754c\u4e92\u76f8\u300c\u8d34\u300d\u4e0a\uff0c\u53c8\u4f1a\u9020\u51fa\u4e00\u4e2a\u5047\u95f4\u8ddd\u3002
        border_edges = []      # \u539f\u59cb\u8fb9\uff1a\u7528\u4e8e\u5c9b\u2194\u8fb9\u754c\u8ddd\u79bb
        clip_sets = []         # \u88c1\u5230 tile \u5185\u7684\u771f\u5b9e\u8fb9\uff1a\u7528\u4e8e\u5c9b\u2194\u5c9b\u8ddd\u79bb
        out_flags = []         # \u6bcf\u4e2a\u5c9b\u662f\u5426\u8d8a\u51fa [0,1]\u00b2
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
        # \u5c9b\u2194\u8fb9\u754c\uff1a\u53ea\u7edf\u8ba1\u300c\u6ca1\u6709\u8d8a\u754c\u300d\u7684\u5c9b\u3002
        # \u8d8a\u754c\u5c9b\u7684\u5230\u8fb9\u754c\u8ddd\u79bb\u6052\u4e3a 0\uff0c\u4f46\u90a3\u662f\u6ea2\u51fa\u4fe1\u606f\u3001\u4e0d\u662f padding \u4fe1\u606f\uff1b
        # \u6df7\u8fdb\u300c\u8fb9\u8d85\u300d\u4f1a\u628a\u6ea2\u51fa\u8bef\u62a5\u6210\u95f4\u8ddd\u4e0d\u8db3\u2014\u2014\u5355\u72ec\u8bb0\u5230 out_islands\u3002
        for k, es in enumerate(border_edges):
            if out_flags[k]:
                out_islands += 1
                continue
            d = _island_to_border_dist(es)
            if border_gap is None or d < border_gap:
                border_gap = d
            if thr_uv is not None and d < thr_uv:
                bad_border += 1
        # \u5c9b\u2194\u5c9b\uff1a\u53ea\u7528\u88c1\u5230 tile \u5185\u7684\u771f\u5b9e\u8fb9
        boxes = []
        edge_sets = []
        edge_boxes = []
        for ces in clip_sets:
            if not ces:
                continue                  # \u6574\u5c9b\u90fd\u5728 tile \u5916\uff1a\u4e0d\u53c2\u4e0e\u5c9b\u95f4\u8ddd\u79bb
            boxes.append(_island_bbox(ces))
            edge_sets.append(ces)
            edge_boxes.append([_edge_bbox(e) for e in ces])
        if not boxes:
            continue
        # \u5c9b\u2194\u5c9b\uff1abbox \u9884\u8fc7\u6ee4 + \u7ebf\u6bb5\u6700\u77ed\u8ddd\u79bb\uff0c\u53d6\u5168\u5c40\u6700\u5c0f\u503c + \u7edf\u8ba1\u8d85\u6807\u5c9b\u5bf9
        n = len(boxes)
        for a in range(n):
            for b in range(a + 1, n):
                # \u526a\u679d\u754c\uff1abbox \u8ddd\u79bb\u662f\u5b9e\u9645\u8ddd\u79bb\u7684\u4e0b\u754c\u3002\u4e0b\u754c >= \u754c\u65f6\uff0c\u8fd9\u4e00\u5bf9
                # \u65e2\u4e0d\u53ef\u80fd\u5237\u65b0\u6700\u5c0f\u503c\u3001\u4e5f\u4e0d\u53ef\u80fd\u4f4e\u4e8e\u9608\u503c\uff0c\u53ef\u4ee5\u6574\u5bf9\u8df3\u8fc7\u3002
                if island_gap is None:
                    limit = None          # \u7b2c\u4e00\u5bf9\u5fc5\u987b\u7cbe\u786e\u7b97\uff0c\u624d\u80fd\u5f97\u5230\u771f\u5b9e\u6700\u5c0f\u503c
                else:
                    limit = island_gap
                    if thr_uv is not None and thr_uv > limit:
                        limit = thr_uv
                # \u526a\u679d\u754c\u6536\u7d27\uff1a\u9664\u300c\u5168\u5c40\u754c limit\u300d\u5916\uff0c\u8fb9 bbox \u8ddd\u79bb\u662f
                # \u771f\u5b9e\u8ddd\u79bb\u7684\u4e0b\u754c\uff0c\u4e0b\u754c >= \u754c\u5c31\u8df3\u8fc7\u8fd9\u4e00\u5bf9\u3002\u754c\u518d\u538b\u5230
                # \u300c\u672c\u5c9b\u5bf9\u5f53\u524d\u5df2\u627e\u5230\u7684\u6700\u4f18\u503c pair_best\u300d\uff1a\u4e0b\u754c >= pair_best \u7684
                # \u8fb9\u5bf9\u4e0d\u53ef\u80fd\u5237\u65b0\u672c\u5bf9\u6700\u5c0f\u503c\uff0c\u8df3\u8fc7\u5b83\u4e0d\u6539\u53d8\u7ed3\u679c\u2014\u2014\u5bc6\u96c6\u6392\u5e03\u7684 UV
                # \u91cc\u80fd\u7701\u6389\u4e00\u4e2a\u6570\u91cf\u7ea7\u7684\u7ebf\u6bb5\u8ddd\u79bb\u8ba1\u7b97\u3002
                # \u5168\u90e8\u7528\u5e73\u65b9\u8ddd\u79bb\u6bd4\u8f83\uff0c\u7701\u6389\u6bcf\u5bf9\u4e00\u6b21\u7684 sqrt\u3002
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
                    # \u5b9e\u9645\u8ddd\u79bb >= \u526a\u679d\u754c\uff1a\u65e2\u4e0d\u662f\u65b0\u7684\u6700\u5c0f\u503c\uff0c\u4e5f\u4e0d\u8d85\u6807
                    continue
                if island_gap is None or pair_best < island_gap:
                    island_gap = pair_best
                if thr_uv is not None and pair_best < thr_uv:
                    bad_pairs += 1
    return island_gap, border_gap, bad_pairs, bad_border, out_islands


def det_uv_gap(meshes, ctx=None):
    """UV\u95f4\u8ddd\u6570\u503c\u663e\u793a\uff1a\u5f53\u524d UV \u96c6\u91cc\u5c9b\u2194\u5c9b\u3001\u5c9b\u2194UV\u8fb9\u754c\u4e24\u7c7b\u6700\u5c0f\u95f4\u8ddd\uff0c\u6309\u8d34\u56fe\u50cf\u7d20\u6362\u7b97\u6210 px\u3002

    \u53ea\u68c0\u67e5\u5f53\u524d UV \u96c6\uff08UV \u7f16\u8f91\u5668\u6b63\u5728\u7f16\u8f91/\u663e\u793a\u7684\u90a3\u4e00\u5957\uff09\uff0c\u4e0d\u68c0\u67e5\u5176\u5b83 UV \u96c6\u3002
    \u8fd4\u56de info/ok/bad + \u6570\u503c\u6587\u672c\uff1b\u52a0\u5165 VALUE_KEYS \u540e\u6587\u672c\u539f\u6837\u663e\u793a\u3002

    \u9608\u503c\u53d6\u968f\u5206\u8fa8\u7387\u7684\u9884\u8bbe\uff08UV_GAP_PX_PRESETS\uff0c\u53ef\u624b\u52a8\u8986\u76d6\uff09\uff0c
    \u5e76\u628a\u300c\u4f4e\u4e8e\u9608\u503c\u7684\u5c9b\u5bf9\u6570 / \u8d34\u8fb9\u5c9b\u6570\u300d\u4e00\u8d77\u62a5\u51fa\u6765\uff0c\u65b9\u4fbf\u5b9a\u4f4d\u95ee\u9898\u5c9b\u3002

    \u53e3\u5f84\uff1a\u6700\u5c0f\u95f4\u8ddd\u662f\u3010\u4e24\u5c9b\u4e4b\u95f4\u5171\u4eab\u3011\u7684\u8ddd\u79bb\uff0c\u4e0d\u662f\u6bcf\u5c9b\u5404\u81ea\u7684\u8fb9\u8ddd
    \uff08CraftPBR\uff1a\u4e0d\u8981\u628a\u4e24\u5c9b\u4e4b\u95f4\u7684\u5b8c\u6574\u8ddd\u79bb\u5f53\u6210\u6bcf\u4e2a\u5c9b\u7684 padding\uff09\u3002

    \u7ea2\u7eff\u53ea\u8ddf\u300c\u95f4\u8ddd\u300d\u540c\u6b65\u2014\u2014\u5c9b\u95f4\u95f4\u8ddd\u4e0d\u8db3\u6216\u8d34\u8fb9\u4e0d\u8db3\u624d\u5224\u7ea2\uff1b
    \u8d8a\u754c\uff08UV \u6ea2\u51fa\uff09\u4e0d\u53c2\u4e0e\u7ea2\u7eff\u5224\u5b9a\uff0c\u53ea\u5728\u6587\u672c\u91cc\u4ee5\u300cN\u8d8a\u754c\u300d\u6807\u51fa\u3002

    """
    px = UV_GAP_TEX_PX
    thr_px = UV_GAP_PX_VALUE
    thr_uv = (thr_px / px) if px > 0 else 0.0
    island_gap, border_gap, bad_pairs, bad_border, out_islands = _uv_gap_min_distances(
        meshes, ctx, thr_uv)
    if island_gap is None and border_gap is None and not out_islands:
        return ("info", u"\u65e0UV")
    if island_gap is None:
        island_txt = u"\u2014"
    else:
        island_txt = u"%.1fpx" % (island_gap * px)
    if border_gap is None:
        border_txt = u"\u2014"
    else:
        border_txt = u"%.1fpx" % (border_gap * px)
    # \u7ed3\u679c\u6846\u53ea\u6709 122px \u5bbd\uff0c\u7528\u77ed\u6807\u7b7e
    text = u"\u95f4\u8ddd%s/\u8fb9%s" % (island_txt, border_txt)
    if bad_pairs:
        text += u"/%d\u5bf9\u8d85" % bad_pairs
    if bad_border:
        text += u"/%d\u8fb9\u8d85" % bad_border
    if out_islands:
        text += u"/%d\u8d8a\u754c" % out_islands
    # \u7ea2\u7eff\u53ea\u8ddf\u300c\u95f4\u8ddd\u300d\u540c\u6b65\u2014\u2014\u95f4\u8ddd\u6570\u503c\u5408\u683c\u5c31\u7eff\uff0c\u8d8a\u754c\u4e0d\u53c2\u4e0e\u7ea2\u7eff\u5224\u5b9a\u3002
    # \u8d8a\u754c\u53ea\u5728\u6587\u672c\u91cc\u4ee5\u300cN\u8d8a\u754c\u300d\u6807\u51fa\uff0c\u63d0\u793a\u8fd9\u4e2a\u95f4\u8ddd\u6570\u503c\u662f\u5728\u6709\u8d8a\u754c\u7684\u524d\u63d0\u4e0b\u91cf\u7684\u3002
    return ("bad" if (bad_pairs or bad_border) else "ok", text)


def _face_world_keys(fn, dag):
    """\u6309\u9762\u8fd4\u56de\u9876\u70b9\u4e16\u754c\u5750\u6807\u6392\u5e8f key\uff08round 4 \u4f4d\uff09\uff0c\u53e0\u52a0\u9762\u68c0\u6d4b\u4e0e\u5b64\u7acb\u53e0\u52a0\u9762\u5171\u7528\u3002

    \u6027\u80fd\uff1a\u9876\u70b9\u53ea\u53d8\u6362\u4e00\u6b21\uff08\u6bcf\u4e2a\u9762\u4e0d\u91cd\u590d\u53d8\u6362\u81ea\u5df1\u7684\u9876\u70b9\u5f15\u7528\uff09\uff0c
    \u7ed3\u679c\u4e0e\u9010\u9762\u53d8\u6362\u5b8c\u5168\u4e00\u81f4\u3002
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
    """\u51f9\u9762\uff1a\u975e\u51f8\u9762\uff08\u51f9\u591a\u8fb9\u5f62\uff09\u3002

    \u76f4\u63a5\u7528 Maya \u81ea\u5e26\u7684\u51f8\u51f9\u6027\u5224\u5b9a\uff08MItMeshPolygon.isConvex\uff09\uff0c\u7b49\u4ef7\u4e8e Maya
    \u81ea\u5df1\u7684 concavity \u68c0\u67e5\uff0c\u4e0d\u81ea\u5df1\u7b97\u51e0\u4f55\u3001\u4e0d\u6539\u4efb\u4f55\u6570\u636e\u3002
    isConvex() \u8fd4\u56de False \u5373\u51f9\u9762\uff1b\u975e\u5e73\u9762\u9762/\u5e26\u6d1e\u9762\u7684\u8fb9\u754c\u60c5\u51b5\u4ea4\u7ed9 Maya \u5224\u5b9a\u3002

    \u5224\u5b9a\u4e3a\u300c\u53d1\u73b0\u591a\u4f59\u6570\u636e \u2192 \u9700\u8c03\u6574\u300d\uff0c\u4e0e\u7a7a\u7269\u4f53/\u6a21\u578b\u5e9f\u70b9/\u53e0\u52a0\u9762\u540c\u4e00\u7c7b\u3002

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
    """\u5e26\u6d1e\u9762\uff1a\u9762\u4e0a\u5e26\u6d1e\u7684\u591a\u8fb9\u5f62\u3002

    \u76f4\u63a5\u7528 Maya \u5185\u7f6e\u5224\u5b9a\uff08MItMeshPolygon.isHoled\uff09\uff0c\u5bf9\u5e94 Maya \u81ea\u5df1\u7684
    holed face \u68c0\u67e5\u3002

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
    """\u5b89\u5168\u8bfb\u8282\u70b9\u5c5e\u6027\uff1a\u7279\u6b8a shape / \u5931\u6548\u8282\u70b9\u4e0a getAttr \u4f1a\u629b\u4e2d\u6587\u5f02\u5e38\uff0c\u8fd9\u91cc\u541e\u6389\u53d6\u9ed8\u8ba4\u503c\u3002"""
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
    """\u7a7a\u7269\u4f53\uff1a\u573a\u666f\u5185\u53ea\u6709\u5750\u6807\u8f74\uff08\u6574\u4e2a\u5b50\u6811\u65e0\u6709\u6548 shape\uff09\u7684\u7269\u4f53\u3002

    \u6392\u9664\u9ed8\u8ba4\u76f8\u673a/\u706f\u5149\u4e0e Maya \u5185\u90e8\u9ed8\u8ba4\u8282\u70b9\uff1b\u88c5\u4e86\u6a21\u578b\u7684 group \u4e0d\u7b97\u7a7a\u7269\u4f53\u3002
    \u573a\u666f\u7ea7\u68c0\u67e5\uff1ameshes \u53c2\u6570\u4fdd\u7559\u7edf\u4e00\u7b7e\u540d\u4f46\u5ffd\u7565\uff0c\u4e0d\u4f9d\u8d56\u5f53\u524d\u9009\u62e9\u3002

    \u6027\u80fd\uff1a\u6bcf\u4e2a transform \u53ea\u67e5\u4e00\u6b21\u81ea\u5df1\u7684 shape \u5b50\u8282\u70b9\uff08\u7ebf\u6027\uff09\uff0c
    \u518d\u7528\u4e00\u6b21\u6279\u91cf\u7236\u5b50\u6620\u5c04\u628a\u300c\u6709\u5185\u5bb9\u7684 transform\u300d\u6cbf\u7236\u94fe\u5411\u4e0a\u6807\u8bb0\u3002
    \u5bf9\u6bcf\u4e2a transform \u90fd\u8c03\u4e00\u6b21 listRelendents(allDescendents=True) \u662f O(n\u00b2)
    \u6b21\u6811\u904d\u5386\uff0c\u573a\u666f\u4e00\u590d\u6742 Maya \u76f4\u63a5\u5361\u4f4f\uff0c\u6240\u4ee5\u5fc5\u987b\u6309\u4e0a\u9762\u7684\u7ebf\u6027\u65b9\u5f0f\u67e5\u3002
    \u5224\u5b9a\u53e3\u5f84\uff1a\u542b\u4e2d\u95f4\u7269\u4f53\u7684 shape \u4e0d\u7b97\u6709\u6548\u5185\u5bb9\u3002
    """
    defaults = set(cmds.ls(defaultNodes=True) or [])
    transforms = cmds.ls(type="transform", long=True) or []
    # 1) \u6bcf\u4e2a transform \u7684\u76f4\u63a5 shape \u5b50\u8282\u70b9\u91cc\u6709\u6ca1\u6709\u300c\u6709\u6548\u5185\u5bb9\u300d
    owners = []
    for t in transforms:
        try:
            shapes = cmds.listRelatives(t, shapes=True, ni=True, fullPath=True) or []
        except Exception:
            shapes = []
        # \u5c5e\u6027\u8bfb\u4e0d\u5230\u7684 shape \u4fdd\u5b88\u5f53\u4f5c\u6709\u6548\uff0c\u907f\u514d\u628a\u542b\u7279\u6b8a\u8282\u70b9\u7684\u7269\u4f53\u8bef\u62a5\u4e3a\u7a7a\u7269\u4f53
        valid = [sh for sh in shapes if not _safe_attr(sh + ".intermediateObject")]
        if valid:
            owners.append(t)
    # 2) \u6709\u5185\u5bb9\u7684 transform\uff0c\u5176\u6240\u6709\u7956\u5148 transform \u4e5f\u7b97\u300c\u6709\u5185\u5bb9\u300d\uff08\u88c5\u4e86\u6a21\u578b\u7684 group \u4e0d\u7b97\u7a7a\u7269\u4f53\uff09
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
        # \u9ed8\u8ba4\u706f\u5149\u4e5f\u662f\u7cfb\u7edf\u8282\u70b9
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
    """\u6a21\u578b\u5e9f\u70b9\uff1a\u672a\u88ab\u4efb\u4f55\u9762\u4f7f\u7528\u7684\u9876\u70b9\uff08\u5b64\u7acb/\u6e38\u79bb\u9876\u70b9\uff09\u3002"""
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
    """Mesh \u662f\u5426\u771f\u7684\u5305\u542b Color \u6570\u636e\uff08\u9876\u70b9\u989c\u8272\u503c\uff09\uff0c\u800c\u975e\u53ea\u6709\u4e00\u4e2a\u7a7a\u989c\u8272\u96c6\u540d\u3002
    API 1.0\uff1agetColorSetNames + getColors\uff1b\u989c\u8272\u6570\u7ec4\u4e3a\u7a7a\u7684\u989c\u8272\u96c6\u4e0d\u7b97\u5305\u542b\u6570\u636e\u3002
    """
    fn, dag = _fn_of(shape)
    names = []
    try:
        fn.getColorSetNames(names)
    except Exception:
        # \u6781\u8001\u7248\u672c\u515c\u5e95\uff1a\u53ea\u80fd\u67e5\u5230\u989c\u8272\u96c6\u540d\u3001\u8bfb\u4e0d\u5230\u6570\u7ec4\u65f6\uff0c\u4fdd\u5b88\u89c6\u4e3a\u5305\u542b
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
    """\u9876\u70b9\u989c\u8272\uff1a\u68c0\u67e5 Mesh \u662f\u5426\u6df7\u5165\u4e86\u591a\u4f59\u7684 Color \u6570\u636e\u3002
    \u4e0e\u7a7a\u7269\u4f53 / \u6a21\u578b\u5e9f\u70b9 / \u53e0\u52a0\u9762\u4e00\u81f4\uff0c\u5c5e\u4e8e\u300c\u53d1\u73b0\u591a\u4f59\u6570\u636e \u2192 \u9700\u8c03\u6574\u300d\u7684\u68c0\u67e5\uff1a
    \u4efb\u4e00\u88ab\u68c0 Mesh \u542b\u771f\u5b9e\u9876\u70b9\u989c\u8272\u6570\u636e \u2192 \u9700\u8c03\u6574\uff1b\u5168\u90e8\u4e0d\u542b \u2192 \u6b63\u5e38\u3002
    """
    if not meshes:
        return ("info", u"\u672a\u9009\u7f51\u683c")
    have = 0
    for s in meshes:
        try:
            if _mesh_has_color_data(s):
                have += 1
        except Exception:
            continue
    return ("bad" if have else "ok", u"%d / %d" % (have, len(meshes)))


# ---- \u6750\u8d28 / \u6750\u8d28\u7403\uff08\u573a\u666f\u7ea7\u68c0\u67e5\uff0c\u4e0d\u4f9d\u8d56\u9009\u62e9\uff09----
def det_unused_shader(meshes=None):
    """\u672a\u7528\u6750\u8d28\u7403\uff1a\u573a\u666f\u5185\u662f\u5426\u6709\u6ca1\u88ab\u4efb\u4f55\u5bf9\u8c61/\u9762\u4f7f\u7528\u7684\u6750\u8d28\u7403\uff08shadingEngine\uff09\u3002
    \u6392\u9664 Maya \u9ed8\u8ba4\u8282\u70b9\uff08initialShadingGroup / initialParticleSE \u7b49\uff09\u3002
    \u5224\u65ad\u7c7b\uff1a\u6709\u672a\u7528 \u2192 \u9700\u8c03\u6574\uff1b\u5168\u90e8\u90fd\u5728\u7528 \u2192 \u6b63\u5e38\u3002
    \u573a\u666f\u7ea7\u68c0\u67e5\uff1ameshes \u53c2\u6570\u4fdd\u7559\u7edf\u4e00\u7b7e\u540d\u4f46\u5ffd\u7565\uff0c\u4e0d\u4f9d\u8d56\u5f53\u524d\u9009\u62e9\u3002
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
    """\u8282\u70b9\u662f\u5426\u4e3a\u8d34\u56fe\u8282\u70b9\uff08\u7ee7\u627f\u94fe\u542b texture2d / texture3d / layeredTexture\uff09\u3002"""
    try:
        inh = cmds.nodeType(node, inherited=True) or []
    except Exception:
        return False
    for t in inh:
        if t in ("texture2d", "texture3d", "layeredTexture"):
            return True
    return False


def _shader_has_texture(shader):
    """\u7740\u8272\u5668\u8f93\u5165\u7f51\u7edc\u4e0a\u662f\u5426\u5b58\u5728\u8d34\u56fe\u8282\u70b9\uff08\u542b\u7ecf bump \u7b49\u4e2d\u95f4\u8282\u70b9\u95f4\u63a5\u8fde\u63a5\u7684\u8d34\u56fe\uff09\u3002"""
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
    """\u6750\u8d28\u8d34\u56fe\uff1a\u9009\u4e2d mesh \u7684\u6750\u8d28\u7403\u662f\u5426\u8d34\u4e86\u8d34\u56fe\uff1b\u6ca1\u8d34 \u2192 \u6b63\u5e38\uff0c\u8d34\u4e86 \u2192 \u9700\u8c03\u6574\u3002
    \u904d\u5386\u6bcf\u4e2a mesh \u7684 shadingEngine \u2192 surfaceShader\uff0c\u5411\u4e0a\u67e5\u8d34\u56fe\u8282\u70b9\u3002
    """
    if not meshes:
        return ("info", u"\u672a\u9009\u7f51\u683c")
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
    """\u6750\u8d28\u7c7b\u578b\uff1a\u68c0\u67e5\u5f53\u524d\u6750\u8d28\u7403\u662f\u5426\u4e3a\u9ed8\u8ba4 lambert / blinn\u3002
    \u662f\u9ed8\u8ba4 \u2192 ok\uff08\u7eff\uff09\uff1b\u542b\u975e\u9ed8\u8ba4\uff08phong/standardSurface \u7b49\uff09\u2192 bad\uff08\u7ea2\uff09\u3002

    \u5224\u5b9a\u53e3\u5f84\u4e0e Maya \u7248\u672c\u65e0\u5173\uff1a\u53ea\u6709 lambert / blinn \u5224\u7eff\uff0c
    \u5176\u5b83\u6750\u8d28\uff08openPBRSurface / phong / aiStandardSurface \u7b49\uff09\u4e00\u5f8b\u5224\u7ea2\u3002

    \u9009\u62e9\u6765\u6e90\u4f18\u5148\u7ea7\uff1a
      1) \u76f4\u63a5\u9009\u4e2d\u7684\u6750\u8d28\u7403\u8282\u70b9\uff08Hypershade / \u5927\u7eb2\u9009\u4e2d lambert2\u3001blinn2 \u7b49\uff09
      2) \u9009\u4e2d mesh \u8eab\u4e0a\u7ed1\u5b9a\u7684\u6750\u8d28\u7403
    \u7528 cmds.ls(materials=True) \u62ff\u5168\u573a\u666f\u6750\u8d28\u7403\u767d\u540d\u5355\u6765\u5224\u65ad\u67d0\u8282\u70b9\u662f\u4e0d\u662f\u6750\u8d28\u7403\uff0c
    \u907f\u514d\u628a transform / shadingEngine \u8bef\u5f53\u6750\u8d28\u7403\u3002
    """
    # \u5168\u573a\u666f\u6750\u8d28\u7403\u8282\u70b9\u96c6\u5408\uff08\u77ed\u540d + \u957f\u540d\u90fd\u6536\uff0c\u4fbf\u4e8e\u6bd4\u5bf9\uff09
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

    # 1) \u76f4\u63a5\u9009\u4e2d\u7684\u6750\u8d28\u7403\u8282\u70b9
    sel = cmds.ls(sl=True) or []
    for n in sel:
        if n in mat_set or short_name(n) in mat_set or short_name(n) in [short_name(m) for m in mat_set]:
            if n not in picks:
                picks.append(n)

    # 2) \u9009\u4e2d mesh \u8eab\u4e0a\u7ed1\u5b9a\u7684\u6750\u8d28\u7403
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
        return ("info", u"\u672a\u9009\u6750\u8d28\u7403")

    non_default = 0
    type_names = []
    for s in picks:
        try:
            nt = cmds.nodeType(s)
        except Exception:
            non_default += 1
            type_names.append(u"?")
            continue
        # blinn \u662f lambert \u7684\u5b50\u7c7b\uff0cMaya \u91cc nodeType \u7cbe\u786e\u8fd4\u56de 'blinn'/'lambert'
        if nt not in ("lambert", "blinn"):
            non_default += 1
        # \u663e\u793a\u5b9e\u9645\u7c7b\u578b\u540d\uff08\u9996\u5b57\u6bcd\u5927\u5199\uff09\uff0c\u5982 Blinn / Lambert / Phong
        nt_u = _safe_text(nt)
        type_names.append(nt_u[:1].upper() + nt_u[1:] if nt_u else u"?")
    # \u591a\u4e2a\u6750\u8d28\u7403\u65f6\u53bb\u91cd\u663e\u793a\uff0c\u7528 / \u5206\u9694\uff1b\u7ea2\u7eff\u4ecd\u6309"\u662f\u5426\u5168\u9ed8\u8ba4"\u5224\u5b9a\uff0c\u4e0e\u6587\u672c\u89e3\u8026
    shown = []
    for t in type_names:
        if t not in shown:
            shown.append(t)
    display = u"/".join(shown) if shown else u"\u2014"
    return ("ok" if non_default == 0 else "bad", display)


# ---- \u6a21\u578b\u8f74\u5c5e\u6027\uff08\u5750\u6807\u5206\u7ec4\uff0c\u7eaf\u6570\u503c\u663e\u793a\uff0c\u4e0d\u6539\u7269\u4f53\uff09----
def _selected_transform():
    """\u53d6\u5f53\u524d\u9009\u4e2d\u7684 transform\uff1b\u9009\u4e2d shape \u65f6\u56de\u9000\u5230\u5176\u7236 transform\u3002"""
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
    """\u6a21\u578b\u8f74\u5c5e\u6027\uff1a\u53d6\u9009\u4e2d\u7269\u4f53\u8f74\u5fc3\uff08pivot\uff09\u7684\u4e16\u754c\u5750\u6807 X/Y/Z\uff0c\u53ea\u8bfb\u4e0d\u6539\u3002
    \u8f74\u5fc3 = \u7269\u4f53\u4f4d\u79fb + \u5c40\u90e8 rotatePivot\uff0c\u5373 Maya \u64cd\u7eb5\u5668\u9ec4\u8272\u65b9\u5757\u7684\u4f4d\u7f6e\u3002
    \u7528 xform(q=True, ws=True, rotatePivot=True) \u76f4\u63a5\u8bfb\u4e16\u754c\u5750\u6807\u3002
    \u8fd4\u56de ("info", (x, y, z))\uff1b\u672a\u9009\u7269\u4f53\u8fd4\u56de ("info", None)\u3002\u7eaf\u4fe1\u606f\u7c7b\u3002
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
    """\u51bb\u7ed3\u53d8\u5316\uff1a\u53ea\u8bfb\u68c0\u6d4b\u9009\u4e2d\u7269\u4f53\u7684 \u5e73\u79fb/\u65cb\u8f6c/\u7f29\u653e \u662f\u5426\u5904\u4e8e\u51bb\u7ed3\u6001\u3002
    \u53e3\u5f84\uff1a\u5e73\u79fb=0\u3001\u65cb\u8f6c=0\u3001\u7f29\u653e=1\uff08\u4e16\u754c\u7a7a\u95f4\uff09\u3002\u4efb\u4e00\u9879\u4e0d\u7b26 \u2192 \u8be5\u7269\u4f53\u8ba1\u5165\u9700\u8c03\u6574\u3002
    \u8fd4\u56de (ok/bad, \u9700\u8c03\u6574\u6570\u91cf)\uff1b\u4e0d\u4fee\u6539\u4efb\u4f55\u53d8\u6362\u3002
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
    """\u628a\u9762\u7d22\u5f15\u5217\u8868\u538b\u6210\u533a\u95f4\u5f62\u5f0f\u7684\u7ec4\u4ef6\u540d\uff1apCube.f[0:10]\u3001pCube.f[20]\u3002

    \u6027\u80fd\uff1a\u9010\u9762\u751f\u6210\u5b57\u7b26\u4e32\u4f1a\u8ba9 5 \u4e07\u9762\u53d8\u6210 5 \u4e07\u4e2a\u53c2\u6570\uff0c\u4e00\u6b21\u6027\u4f20\u7ed9
    cmds.hide / cmds.showHidden \u4f1a\u5361\u4f4f\u3002\u538b\u6210\u533a\u95f4\u540e\u53c2\u6570\u6570\u91cf\u964d\u4e24\u4e2a\u6570\u91cf\u7ea7\uff0c
    \u53ef\u4f20\u7684\u9762\u6570\u4e0a\u9650\u4e5f\u9ad8\u5f97\u591a\u3002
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
    """\u628a\u7ec4\u4ef6\u540d "shape.f[3]" / "shape.f[0:9]" \u89e3\u6790\u6210\u9762\u7d22\u5f15\u5217\u8868\u3002"""
    try:
        inner = comp[comp.index("[") + 1:comp.rindex("]")]
        parts = inner.split(":")
        a = int(parts[0])
        b = int(parts[1]) if len(parts) > 1 else a
        return list(range(a, b + 1))
    except Exception:
        return []


def _restore_components(shape, face_ids):
    """\u6062\u590d\u4e00\u7ec4\u9762\u7ec4\u4ef6\u7684\u53ef\u89c1\u6027\uff0c\u8fd4\u56de\u6062\u590d\u6210\u529f\u7684\u3010\u9762\u3011\u6570\u91cf\u3002

    \u4f18\u5148\u8d70 per-component visibility \u5c5e\u6027\uff08Maya 2016+ \u652f\u6301\uff0c\u533a\u95f4\u6279\u91cf\u8d4b\u503c\u6700\u5feb\uff09\uff1b
    \u8be5\u5c5e\u6027\u4e0d\u53ef\u7528\u65f6\u56de\u9000 showHidden\uff1b\u8fde\u533a\u95f4\u5f62\u5f0f\u90fd\u4e0d\u88ab\u63a5\u53d7\u65f6\uff0c\u518d\u9010\u9762\u515c\u5e95\u3002

    """
    ids = sorted(set(int(i) for i in face_ids))
    if not ids:
        return 0
    comps = _face_comps(shape, ids)
    # 1) per-component visibility \u5c5e\u6027\uff08Maya 2016+\uff09
    try:
        for c in comps:
            cmds.setAttr(c + ".visibility", True)
        return len(ids)
    except Exception:
        pass
    # 2) showHidden \u6279\u91cf\u533a\u95f4
    restored = set()
    bad = []
    for c in comps:
        try:
            cmds.showHidden(c)
        except Exception:
            bad.append(c)
            continue
        restored.update(_comp_face_ids(c))
    # 3) \u533a\u95f4\u5f62\u5f0f\u4e0d\u88ab\u63a5\u53d7\u65f6\u9010\u9762\u515c\u5e95
    for c in bad:
        for i in sorted(_comp_face_ids(c)):
            try:
                cmds.showHidden("%s.f[%d]" % (shape, i))
                restored.add(i)
            except Exception:
                pass
    return len(restored)


def act_isolate_overlap():
    """\u5b64\u7acb\u53e0\u52a0\u9762\uff08\u6a21\u578b\u7f51\u683c\u5206\u7ec4\u72ec\u7acb\u6309\u94ae\uff09\uff1a\u9690\u85cf\u9009\u4e2d\u6a21\u578b\u91cc\u300c\u6ca1\u6709\u53e0\u52a0\u300d\u7684\u9762\uff0c\u53ea\u7559\u53e0\u52a0\u9762\uff08\u9876\u70b9\u5b8c\u5168\u91cd\u5408\u53e3\u5f84\uff09\u53ef\u89c1\u3002
    \u6539\u89c6\u53e3\u663e\u793a\uff08\u53ef Ctrl+Z \u64a4\u9500\uff09\uff1b\u65e0\u53e0\u52a0\u9762\u7684\u6a21\u578b\u8df3\u8fc7\u4e0d\u52a8\u3002
    \u53ea\u7531\u72ec\u7acb\u6309\u94ae\u76f4\u63a5\u8c03\u7528\uff0c\u4e0d\u8fdb ITEMS\u3001\u4e0d\u968f\u300c\u68c0\u67e5\u6a21\u578b\u300d\u6267\u884c\u3002
    """
    sel = cmds.ls(sl=True, type="transform") or []
    if not sel:
        return u"\u8bf7\u5148\u9009\u62e9\u7269\u4f53"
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
                        # \u533a\u95f4\u5f62\u5f0f\u4e0d\u88ab\u63a5\u53d7\u65f6\u9000\u56de\u9010\u9762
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
        return u"\u65e0\u53ef\u9690\u85cf\u9762\uff08\u9009\u4e2d\u7684\u6a21\u578b\u5747\u65e0\u53e0\u52a0\u9762\uff09"
    return u"\u5df2\u9690\u85cf %d \u4e2a\u975e\u53e0\u52a0\u9762\uff0c\u4fdd\u7559 %d \u4e2a\u53e0\u52a0\u9762" % (total_hidden, total_shown)


def _uv2_overlap_pairs(items):
    """\u627e\u51fa UV \u9762\u79ef\u91cd\u53e0\u7684\u9762\uff0c\u8fd4\u56de\u8fd9\u4e9b\u9762\u7684\u7d22\u5f15\u96c6\u5408\uff08items \u91cc\u7b2c 5 \u5217\u662f\u9762\u53f7\uff09\u3002

    \u6027\u80fd\uff1a\u7528\u300cU \u65b9\u5411\u626b\u63cf\u7ebf + V \u65b9\u5411\u533a\u95f4\u7d22\u5f15\u300d\u3002
    \u52a8\u673a\uff1a\u540c\u4e00\u5f20 UV \u5c9b\u91cc\u51e0\u5343\u4e2a\u9762\u65f6\uff0c\u5404\u9762 U \u533a\u95f4\u51e0\u4e4e\u5168\u90e8\u91cd\u53e0\uff0c
    \u300c\u6392\u5e8f\u540e\u526a\u679d\u300d\u5b8c\u5168\u5931\u6548\uff0c\u9000\u5316\u6210 n\u00b2 \u6b21 Python \u6bd4\u8f83\uff08\u51e0\u4e07\u9762\u5c31\u662f\u51e0\u5341\u79d2\uff09\uff0c
    \u8fd9\u6b63\u662f\u300cUV\u68c0\u67e5\u300d\u5361\u6b7b\u7684\u5143\u51f6\u3002\u6240\u4ee5\u8fd9\u91cc\u7528\uff1a
      * \u9762\u6309 Umin \u6392\u5e8f\u540e\u4f9d\u6b21\u5904\u7406\uff0c\u53ea\u4fdd\u7559 umax >= \u5f53\u524d umin \u7684\u300c\u6d3b\u8dc3\u9762\u300d\uff0c
        U \u5411\u4e0d\u76f8\u4ea4\u7684\u9762\u6839\u672c\u4e0d\u4f1a\u8fdb\u5165\u5019\u9009\uff1b
      * \u6d3b\u8dc3\u9762\u6309\u81ea\u5df1\u7684 V \u533a\u95f4\u6302\u5230\u4e00\u68f5\u7ebf\u6bb5\u6811\u4e0a\uff08\u533a\u95f4\u5206\u89e3\u5b58\u50a8\uff0c\u6bcf\u4e2a\u9762\u53ea\u5b58
        O(log K) \u4e2a\u8282\u70b9\uff0c\u63d2\u5165\u4e0e\u5220\u9664\u90fd\u662f O(log K)\uff09\uff1b
      * \u67e5\u8be2\u4e00\u4e2a\u9762\u65f6\u53ea\u53d6 V \u533a\u95f4\u4e0e\u5b83\u76f8\u4ea4\u7684\u6d3b\u8dc3\u9762\uff0c\u518d\u505a\u7cbe\u786e\u7684 U/V \u76f8\u4ea4\u5224\u5b9a
        \u548c\u4e09\u89d2\u5f62 SAT\u3002
    \u590d\u6742\u5ea6 O(n log K + k)\uff0ck \u4e3a\u5305\u56f4\u76d2\u771f\u6b63\u76f8\u4ea4\u7684\u9762\u5bf9\u6570\u2014\u2014\u7ad6\u6761\u5f0f UV \u5e03\u5c40
    \uff08\u9762\u6a2a\u8de8\u6574\u4e2a U\u3001\u53ea\u5360\u4e00\u6761\u7a84 V \u5e26\uff09\u548c\u65b9\u683c\u5f0f\u5e03\u5c40\u90fd\u5feb\u3002
    \u5224\u5b9a\u53e3\u5f84\uff1a\u5171\u8fb9/\u5171\u70b9\u4e0d\u7b97\uff0c\u9000\u5316\u9762\u7b97\u5f02\u5e38\u3002
    items \u5143\u7d20\u683c\u5f0f\uff1a(umin, umax, vmin, vmax, tris, face_index)\u3002
    """
    import heapq

    n = len(items)
    if n < 2:
        return set()
    # --- V \u65b9\u5411\u5355\u5143\u5212\u5206 ---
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

    # --- \u7ebf\u6bb5\u6811\uff1a\u533a\u95f4\u5206\u89e3\u5b58\u50a8\uff08\u8fed\u4ee3\u5e03\u5c40\uff0c\u8282\u70b9 p \u7684\u5b69\u5b50\u662f 2p / 2p+1\uff09---
    tree = [None] * (base * 2)

    def seg_nodes(c0, c1):
        """\u533a\u95f4 [c0,c1] \u7684 canonical \u5206\u89e3\uff0c\u8fd4\u56de\u8282\u70b9\u4e0b\u6807\u5217\u8868\uff08O(log K) \u4e2a\uff09\u3002"""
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
        """\u6536\u96c6 V \u533a\u95f4\u4e0e [d0,d1] \u76f8\u4ea4\u7684\u5df2\u6302\u8f7d\u9762\u3002

        \u6302\u5728\u8282\u70b9 p \u4e0a\u7684\u9762\u8986\u76d6\u6574\u4e2a [lo,hi]\uff0c\u6240\u4ee5\u53ea\u8981\u8fd9\u4e2a\u8282\u70b9\u4e0e\u67e5\u8be2\u533a\u95f4\u76f8\u4ea4\uff0c
        \u91cc\u9762\u7684\u9762\u5c31\u4e00\u5b9a\u4e0e\u67e5\u8be2\u533a\u95f4\u76f8\u4ea4\u2014\u2014\u90e8\u5206\u8986\u76d6\u7684\u8282\u70b9\u4e5f\u8981\u6536\u3002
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

    # --- U \u65b9\u5411\u626b\u63cf\u7ebf ---
    order = sorted(range(n), key=lambda i: items[i][0])
    expiring = []          # (umax, idx) \u6700\u5c0f\u5806
    stamp = [0] * n        # \u672c\u8f6e\u53bb\u91cd
    round_no = 0
    bad = set()
    for idx in order:
        round_no += 1
        ia = items[idx]
        umin_i = ia[0]
        umax_i = ia[1]
        # \u8fc7\u671f\uff1aumax < \u5f53\u524d umin \u7684\u9762\uff0c\u4e4b\u540e\u4e0d\u53ef\u80fd\u518d\u4e0e\u4efb\u4f55\u9762 U \u76f8\u4ea4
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
            if ib[0] > umax_i:                     # U \u4e0d\u76f8\u4ea4
                continue
            if ib[2] > ia[3] or ib[3] < ia[2]:     # V \u4e0d\u76f8\u4ea4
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
    """\u8fd4\u56de\u5355\u4e2a mesh \u7b2c\u4e8c\u5957 UV \u4e2d\u53d1\u751f\u91cd\u53e0\u6216\u9000\u5316\u7684\u9762\u7d22\u5f15\u96c6\u5408\uff08det_uv2_overlap \u540c\u53e3\u5f84\uff09\u3002

    \u8fd4\u56de (checked, bad_faces)\uff1achecked=False \u8868\u793a\u65e0 UV2 \u6216\u65e0 UV \u9762\uff1bbad_faces \u4e3a\u9762\u7d22\u5f15 set\u3002
    \u5171\u8fb9/\u5171\u70b9\u4e0d\u7b97\uff0c\u9000\u5316\u9762\u7b97\u5f02\u5e38\u2014\u2014\u4e0e det_uv2_overlap \u5b8c\u5168\u4e00\u81f4\uff0c\u4f9b\u9762\u7ea7\u5b64\u7acb\u4e0e\u8ba1\u6570\u5171\u7528\u3002

    ctx \u975e\u7a7a\u65f6\u590d\u7528\u6279\u91cf\u68c0\u67e5\u7684 UV \u7f13\u5b58\uff0c\u907f\u514d\u91cd\u590d\u8bfb\u53d6\u3002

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
    """\u7edf\u8ba1\u5355\u4e2a mesh \u7b2c\u4e8c\u5957 UV \u4e2d\u53d1\u751f\u91cd\u53e0\u6216\u9000\u5316\u7684\u9762\u6570\uff08det_uv2_overlap \u540c\u53e3\u5f84\uff09\u3002
    \u8fd4\u56de (checked, bad_count)\uff1achecked=False \u8868\u793a\u65e0 UV2 \u6216\u65e0 UV \u9762\u3002
    \u57fa\u4e8e _uv2_overlap_bad_faces\uff0c\u4fdd\u7559\u4f9b\u8ba1\u6570\u7c7b\u8c03\u7528\u3002
    """
    checked, bad_faces = _uv2_overlap_bad_faces(fn)
    return checked, len(bad_faces)


def act_isolate_uv2_overlap():
    """\u5b64\u7acb2U\u91cd\u53e0\uff08UV \u83dc\u5355\u6309\u94ae\uff09\uff1a\u9690\u85cf\u9009\u4e2d\u6a21\u578b\u91cc\u300c\u6ca1\u6709 2U \u91cd\u53e0\u300d\u7684\u9762\uff0c\u53ea\u7559 2U \u91cd\u53e0/\u9000\u5316\u9762\u53ef\u89c1\u3002
    \u5224\u5b9a\u4e0e det_uv2_overlap \u540c\u53e3\u5f84\uff08\u7b2c\u4e8c\u5957 UV \u9762\u95f4\u9762\u79ef\u91cd\u53e0\u6216\u9000\u5316\u9762\uff0c\u5171\u8fb9/\u5171\u70b9\u4e0d\u7b97\uff09\u3002
    \u9762\u7ea7\u9690\u85cf\uff08\u4e0e\u5b64\u7acb\u53e0\u52a0\u9762\u4e00\u81f4\uff09\uff0c\u6539\u89c6\u53e3\u663e\u793a\uff08\u53ef Ctrl+Z \u64a4\u9500\uff09\uff1b\u65e0\u53ef\u9690\u85cf\u9762\u7684\u7269\u4f53\u8df3\u8fc7\u4e0d\u52a8\u3002
    """
    sel = cmds.ls(sl=True, type="transform") or []
    if not sel:
        return u"\u8bf7\u5148\u9009\u62e9\u7269\u4f53"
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
        return u"\u65e0\u53ef\u9690\u85cf\u9762\uff08\u9009\u4e2d\u7684\u6a21\u578b\u5747\u65e0 2U \u91cd\u53e0\u9762\uff09"
    return u"\u5df2\u9690\u85cf %d \u4e2a\u975e\u91cd\u53e0\u9762\uff0c\u4fdd\u7559 %d \u4e2a 2U \u91cd\u53e0\u9762" % (total_hidden, total_shown)


def act_restore_visible():
    """\u6062\u590d\u663e\u793a\uff08\u5b64\u7acb\u64cd\u4f5c\u7684\u9006\u64cd\u4f5c\uff09\uff1a\u628a\u9009\u4e2d\u7269\u4f53\u6240\u6709\u88ab\u9690\u85cf\u7684\u9762\u7ec4\u4ef6\u91cd\u65b0\u663e\u793a\uff1b
    \u672a\u9009\u7269\u4f53\u65f6\u6062\u590d\u5168\u573a\u666f\u6240\u6709 mesh \u7684\u9690\u85cf\u9762/\u9690\u85cf\u5bf9\u8c61\u3002\u53ea\u6539\u89c6\u53e3\u663e\u793a\uff08\u53ef Ctrl+Z \u64a4\u9500\uff09\uff0c
    \u4e0d\u6539\u51e0\u4f55/\u5c5e\u6027\uff0c\u4e0d\u8fdb ITEMS\u3001\u4e0d\u968f\u4efb\u4f55\u68c0\u6d4b\u6267\u884c\u3002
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
        # \u672a\u9009\u7269\u4f53\uff1a\u6062\u590d\u5168\u573a\u666f\u6240\u6709 mesh \u7684\u9690\u85cf\u9762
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
    # \u987a\u5e26\u6062\u590d\u5bf9\u8c61\u7ea7\u9690\u85cf\uff1a\u6709\u9009\u62e9\u65f6\u53ea\u6062\u590d\u9009\u4e2d\u7684\uff0c\u6ca1\u9009\u62e9\u624d\u6062\u590d\u5168\u573a\u666f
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
        return u"\u65e0\u9700\u6062\u590d\uff08\u672a\u53d1\u73b0\u9690\u85cf\u7684\u9762\u6216\u5bf9\u8c61\uff09"
    return u"\u5df2\u6062\u590d %d \u7ec4\u9762\u7ec4\u4ef6 / %d \u4e2a\u5bf9\u8c61\u663e\u793a" % (shown, obj_restored)


# ---------------- \u5e38\u7528\u5de5\u5177\uff08\u6309\u94ae\u76f4\u63a5\u8c03\u7528\uff0c\u4e0d\u8fdb ITEMS\uff0c\u4e0d\u53c2\u4e0e\u68c0\u67e5\u6a21\u578b/\u6e05\u7a7a\u7ed3\u679c\uff09 ----------------
def tool_namespace_editor():
    """\u6253\u5f00 Maya \u81ea\u5e26\u7684\u540d\u79f0\u7a7a\u95f4\u7f16\u8f91\u5668\uff08Display/Window \u91cc\u7684 Namespace Editor\uff09\u3002"""
    mel.eval("namespaceEditor()")


def tool_color_set_editor():
    """\u6253\u5f00 Maya \u81ea\u5e26\u7684\u989c\u8272\u96c6\u7f16\u8f91\u5668\uff08Color Set Editor\uff09\u3002"""
    mel.eval("colorSetEditor()")


def tool_file_path_editor():
    """\u6253\u5f00 Maya \u81ea\u5e26\u7684\u6587\u4ef6\u8def\u5f84\u7f16\u8f91\u5668\uff08File Path Editor\uff09\uff0c\u7ba1\u7406/\u91cd\u5b9a\u5411\u8d34\u56fe\u7b49\u5916\u90e8\u8def\u5f84\u3002"""
    mel.eval("filePathEditorWin()")


def tool_delete_attribute():
    """\u6253\u5f00 Maya \u81ea\u5e26\u7684\u5220\u9664\u5c5e\u6027\u7a97\u53e3\uff0c\u7a7a\u6570\u7ec4\u8868\u793a\u81ea\u52a8\u7528\u5f53\u524d\u9009\u62e9\u3002"""
    mel.eval("dynDeleteAttrWin({})")


def tool_hard_edge_color():
    """\u6309\u989c\u8272\u663e\u793a\u786c\u8fb9\uff1a\u7b49\u4ef7 Display > Polygons > Hard Edges (color)\u3002
    activeObjects \u53ea\u4f5c\u7528\u4e8e\u5f53\u524d\u9009\u62e9\uff1b\u65e0\u9009\u62e9\u65f6 Maya \u6309\u5168\u5c40\u663e\u793a\u5904\u7406\u3002
    """
    cmds.polyOptions(hardEdgeColor=True, activeObjects=True)


# \u9876\u70b9\u6cd5\u7ebf\u663e\u793a\u72b6\u6001 + \u5e38\u7528\u5de5\u5177\u6309\u94ae\u63a7\u4ef6\u540d\uff08\u7528\u4e8e toggle \u540e\u5237\u65b0\u6309\u94ae\u6587\u5b57\uff09
_VERTEX_NORMALS_SHOWN = False
TOOL_BUTTONS = {}


def _vn_query(shapes):
    """\u56de\u8bfb\u9876\u70b9\u6cd5\u7ebf\u663e\u793a\u72b6\u6001\uff1a\u4efb\u4e00\u7f51\u683c\u663e\u793a\u5373\u4e3a\u5f00\uff08\u5bf9\u9f50 Maya \u83dc\u5355\u53e3\u5f84\uff09\u3002"""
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
    """\u5207\u6362\u9876\u70b9\u6cd5\u7ebf\u663e\u793a\uff08\u7b49\u4ef7 Maya Display > Polygons > Vertex Normals\uff09\u3002

    \u6ce8\u610f\uff1acmds.toggle(normal=True) \u662f\u300c\u9762\u6cd5\u7ebf\u300d\u5f00\u5173\uff0c\u663e\u793a\u7684\u662f\u9762\u6cd5\u7ebf\u4e0d\u662f
    \u9876\u70b9\u6cd5\u7ebf\uff0c\u6240\u4ee5\u8fd9\u91cc\u7528 polyOptions(displayNormal, point) \u6309\u9009\u4e2d\u7f51\u683c
    \u9010\u4e2a\u5207\u6362\uff08\u4e0e Maya \u5b98\u65b9 buildDisplayMenu.mel \u4e00\u81f4\uff09\uff1b\u65e0\u9009\u4e2d\u7f51\u683c
    \u65f6\u56de\u9000\u5230\u5168\u5c40 toggle(normal=True) \u515c\u5e95\uff0c\u907f\u514d\u70b9\u4e86\u6ca1\u53cd\u5e94\u3002
    \u7ffb\u8f6c\u540e\u56de\u8bfb\u771f\u5b9e\u72b6\u6001\uff0c\u8fd4\u56de\u65b0\u7684\u6309\u94ae label\u3002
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
        # \u65e0\u9009\u4e2d\u7f51\u683c\uff1a\u5168\u5c40\u515c\u5e95\uff08\u6cbf\u7528\u65e7\u53e3\u5f84\uff0c\u81f3\u5c11\u80fd\u8ba9\u89c6\u56fe\u6709\u53cd\u5e94\uff09
        try:
            cmds.toggle(normal=True)
            _VERTEX_NORMALS_SHOWN = bool(cmds.toggle(query=True, normal=True))
        except Exception:
            _VERTEX_NORMALS_SHOWN = False
    return (u"\u9690\u85cf\u9876\u70b9\u6cd5\u7ebf" if _VERTEX_NORMALS_SHOWN else u"\u663e\u793a\u9876\u70b9\u6cd5\u7ebf")


# \u7b49\u4ef7 Maya Hypershade\u300c\u7f16\u8f91 > \u5220\u9664\u672a\u4f7f\u7528\u8282\u70b9\u300d\u6309\u94ae\u3002
# Maya \u65e0\u540c\u540d Python \u547d\u4ee4\uff0c\u83dc\u5355\u9879\u5185\u90e8\u8c03\u7528 MEL \u5168\u5c40\u8fc7\u7a0b MLdeleteUnused()
# \uff08scripts/others/MLdeleteUnused.mel\uff0c\u8fd4\u56de\u5220\u9664\u8282\u70b9\u6570\uff0c\u4e0d\u5f39\u786e\u8ba4\u6846\uff09\u3002
def tool_delete_unused_nodes():
    """\u5220\u9664\u573a\u666f\u4e2d\u672a\u4f7f\u7528\u7684\u6e32\u67d3\u8282\u70b9\uff1a\u7b49\u4ef7 Hypershade \u7f16\u8f91 > \u5220\u9664\u672a\u4f7f\u7528\u8282\u70b9\u3002
    undo \u5305\u88f9\u53ef\u64a4\u9500\uff1b\u7ed3\u679c\u5728\u811a\u672c\u7f16\u8f91\u5668\u63d0\u793a\uff0c\u5f02\u5e38\u5b89\u5168\u4e0d\u5916\u629b\u3002
    """
    cmds.undoInfo(openChunk=True)
    msg = u""
    try:
        result = mel.eval(u"MLdeleteUnused;")
        try:
            count = int(result)
        except Exception:
            count = 0
        msg = (u"\u5df2\u5220\u9664 %d \u4e2a\u672a\u4f7f\u7528\u8282\u70b9" % count) if count else u"\u6ca1\u6709\u9700\u8981\u5220\u9664\u7684\u672a\u4f7f\u7528\u8282\u70b9"
    except Exception as exc:
        msg = u"\u5220\u9664\u672a\u4f7f\u7528\u8282\u70b9\u5931\u8d25:%s" % _safe_text(exc)[:60]
    finally:
        cmds.undoInfo(closeChunk=True)
    cmds.warning(msg)
    return msg


# ---------------- \u6cd5\u7ebf\u5206\u7ec4\uff1a\u7ef4\u514b\u6258\u5de5\u5177\u5305\uff08\u52a0\u6743\u6cd5\u7ebf\uff09\u53e3\u5f84 ----------------
# \u53c2\u8003 viktor_toolkit_allinone.py \u7684 weighted_normal_core\uff1a
#   \u9010\u9876\u70b9\u6309\u8f6f/\u786c\u8fb9\u5206\u7ec4\uff08\u5c0a\u91cd\u73b0\u6709\u5e73\u6ed1\u8bbe\u8ba1\uff09\uff0c\u7ec4\u5185\u6309 \u9762\u79ef\u00d7\u9876\u70b9\u5939\u89d2 \u52a0\u6743\uff1b
#   \u300c\u6355\u6349\u6700\u5927\u9762\u300d\u76f4\u63a5\u53d6\u7ec4\u5185\u6700\u5927\u9762\u6cd5\u7ebf\uff0c\u5f7b\u5e95\u6d88\u9664\u5927\u5e73\u9762\u5f27\u5ea6\u3002
#   \u7ed3\u679c\u4e3a Maya user normals\uff0c\u53ef Ctrl+Z \u64a4\u9500\u3002
NORMAL_FIELDS = {}
FWN_DOMINANT_RATIO_DEFAULT = 8.0
FWN_AUTO_SMOOTH_DEFAULT = True
FWN_SMOOTH_ANGLE_DEFAULT = 50.0
FWN_COPLANAR_ANGLE_DEFAULT = 5.0

# IFW_HN \u786c\u5316\u53c2\u6570\uff08\u6309 IFW_HN.md \u8bf4\u660e\u79fb\u690d\uff0c\u9ed8\u8ba4\u503c\u540c\u8bf4\u660e\uff09
FWN_HN_AREA_POWER_DEFAULT = 8.0        # \u9762\u79ef\u6743\u91cd\uff08\u56de\u9000\u5e73\u5747\u7684\u9762\u79ef\u6307\u6570\uff09
FWN_HN_DOMINANT_MULT_DEFAULT = 1.0     # \u4e3b\u5bfc\u500d\u6570
FWN_HN_AREA_MULT_DEFAULT = 2.0         # \u9762\u79ef\u500d\u6570\uff08\u53ef\u6bd4\u533a\u57df/\u8de8\u7ec4\u9762\u79ef\u6bd4\uff09
FWN_HN_FOLLOW_ANGLE_DEFAULT = 60.0     # \u786c\u8fb9\u89d2\u5ea6\uff08\u8ddf\u968f\u5939\u89d2\u4e0a\u9650\uff09
FWN_HN_FOLLOW_DEFAULT = True           # \u5c0f\u5012\u89d2\u8ddf\u76f8\u90bb\u5927\u9762

# \u6cd5\u7ebf\u53c2\u6570\u9884\u8bbe\uff1a\u4e00\u952e\u5957\u7528\u5df2\u9a8c\u8bc1\u7684\u53c2\u6570\u7ec4\u5408\u3002
# \u6bcf\u9879\u987a\u5e8f\u5bf9\u5e94 _normal_section \u91cc optionMenu \u7684\u83dc\u5355\u9879\u3002
# \u5b57\u6bb5\uff1ause_area, use_angle, capture, dominant, ratio, auto_smooth, smooth_angle
# \u53ef\u9009 hn_* \u5b57\u6bb5\uff08\u4ec5\u300cIFW_HN\u786c\u5316\u300d\u9884\u8bbe\u5e26\uff0c\u5176\u4f59\u7528 .get \u9ed8\u8ba4\u5173\uff09
FWN_PRESETS = [
    (u"IFW\u6807\u51c6(\u63a8\u8350)",
     dict(use_area=True, use_angle=False, capture=False, dominant=False,
          ratio=FWN_DOMINANT_RATIO_DEFAULT, auto_smooth=True,
          smooth_angle=FWN_SMOOTH_ANGLE_DEFAULT)),
    (u"\u6e29\u548c-\u4e3b\u5bfc\u9762\u79ef\u6bd4",
     dict(use_area=True, use_angle=False, capture=False, dominant=True,
          ratio=FWN_DOMINANT_RATIO_DEFAULT, auto_smooth=True,
          smooth_angle=FWN_SMOOTH_ANGLE_DEFAULT)),
    (u"\u5f3a\u529b-\u6355\u6349\u6700\u5927\u9762",
     dict(use_area=True, use_angle=False, capture=True, dominant=False,
          ratio=FWN_DOMINANT_RATIO_DEFAULT, auto_smooth=True,
          smooth_angle=FWN_SMOOTH_ANGLE_DEFAULT)),
    (u"IFW_HN\u786c\u5316(\u8fd1\u4f3c\u5b9e\u73b0)",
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
    """\u9876\u70b9 v_idx \u5728\u9762 face_verts \u4e0a\u7684\u5185\u89d2\uff08\u5f27\u5ea6\uff09\uff0c\u5bf9\u5e94\u7ef4\u514b\u6258\u89d2\u5ea6\u52a0\u6743\u3002"""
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
    """\u4e00\u6b21\u6027\u6784\u5efa\u7f51\u683c\u4e0a\u4e0b\u6587\uff1a\u9762\u6cd5\u7ebf/\u9762\u79ef/\u9876\u70b9 + \u8f6f\u786c\u8fb9\u5206\u7ec4\u4f9d\u636e\u3002

    auto_smooth=True \u65f6\uff0c\u5939\u89d2\u4e0d\u8d85\u8fc7\u9608\u503c\u7684\u76f8\u90bb\u9762\u89c6\u4e3a\u8f6f\u8fb9\u8fde\u901a\uff0c\u7528\u4e8e\u7ed9
    FBX \u5bfc\u5165\u540e\u300c\u5168\u662f\u786c\u8fb9\u4f46\u5176\u5b9e\u662f\u66f2\u9762\u300d\u7684\u6a21\u578b\u81ea\u52a8\u751f\u6210\u5e73\u6ed1\u7ec4\u3002
    \u7ed3\u679c\u53ea\u4f5c\u4e3a\u5206\u7ec4\u4f9d\u636e\uff1b\u5199\u56de user normals \u540e\u4e0d\u6539\u8fb9\u6807\u8bb0\uff0c\u907f\u514d\u91cd\u7b97\u6cd5\u7ebf\u3002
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
        # \u6247\u5f62\u4e09\u89d2\u5316\u53c9\u79ef\u6c42\u9762\u79ef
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
            # \u5171\u4eab\u9876\u70b9\u6570\uff1a\u9884\u5efa\u7684\u9876\u70b9\u96c6\u5408\u6c42\u4ea4\uff0c\u907f\u514d\u9010\u4e2a list \u67e5\u627e\u7684 O(n\u00b2)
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

    # \u5171\u9762\u7ec4\uff08IFW \u7684 Improved \u6838\u5fc3\uff09\uff1a\u5171\u4eab\u8fb9\u4e14\u9762\u6cd5\u7ebf\u5939\u89d2<=\u9608\u503c\u7684\u9762\u5e76\u6210\u4e00\u7ec4\uff0c
    # \u4ee3\u8868\u4e00\u5757\u8fde\u7eed\u5927\u5e73\u9762\u3002\u52a0\u6743\u65f6\u540c\u4e00\u5171\u9762\u7ec4\u53ea\u8d21\u732e\u4e00\u6b21\uff08\u6309\u7ec4\u9762\u79ef\uff09\uff0c\u907f\u514d\u5927\u5e73\u9762
    # \u88ab\u62c6\u6210\u591a\u9762\u540e\u91cd\u590d\u8ba1\u6743\u3001\u628a\u5e73\u9762\u9876\u70b9\u62fd\u5411\u5012\u89d2\u5c0f\u9762\uff08\u5220\u6389\u6b64\u673a\u5236\u4f1a\u5bfc\u81f4\u504f\u5dee 2.7\u00b0\uff09\u3002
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
    """\u9010\u9876\u70b9\u628a\u5173\u8054\u9762\u6309\u8f6f\u8fb9\u8fde\u901a\u5206\u7ec4\uff1a\u5171\u4eab\u8f6f\u8fb9\u5408\u5e76\u3001\u786c\u8fb9\u65ad\u5f00\uff08\u5c0a\u91cd\u73b0\u6709\u8f6f\u786c\u8fb9\uff09\u3002"""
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
    """\u5bf9\u4e00\u7ec4\u9762\u5728\u9876\u70b9\u5904\u6c42\u52a0\u6743\u6cd5\u7ebf\uff1b\u8fd4\u56de (\u5f52\u4e00\u5316\u4e09\u5143\u7ec4\u6216 None)\u3002"""
    face_normals = ctx["face_normals"]
    face_areas = ctx["face_areas"]
    face_vertices = ctx["face_vertices"]
    points = ctx["points"]

    # \u6355\u6349\u6700\u5927\u9762\uff1aratio<=0 \u6781\u7aef\u6a21\u5f0f\u76f4\u63a5\u53d6\u6700\u5927\u9762\u6cd5\u7ebf\uff1b>0 \u6e29\u548c\u6a21\u5f0f\u6309\u9762\u79ef\u6bd4\u5224\u65ad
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
    # IFW \u5171\u9762\u7ec4\u53bb\u91cd\uff1a\u540c\u4e00\u5757\u8fde\u7eed\u5927\u5e73\u9762\u53ea\u8d21\u732e\u4e00\u6b21\uff08\u7ec4\u9762\u79ef + \u7ec4\u6cd5\u7ebf\uff09\uff0c
    # \u907f\u514d\u5171\u9762\u591a\u9762\u88ab\u91cd\u590d\u8ba1\u6743\u3002\u9876\u70b9\u5939\u89d2\u6743\u91cd\u662f\u9010\u9762\u5c5e\u6027\uff0c\u542f\u7528\u65f6\u4e0d\u8d70\u6b64\u8def\u5f84\u3002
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
    """IFW_HN \u786c\u5316\u53e3\u5f84\uff1a\u6309\u5171\u9762\u533a\u57df\u5224\u5b9a\u4e3b\u5bfc/\u53ef\u6bd4\uff0c\u518d\u9009\u62e9\u6027\u6307\u6570\u52a0\u6743\u3002

    \u4f9d\u636e IFW_HN.md \u786c\u5316\u6cd5\u7ebf\u8bf4\u660e\uff1a
      1) \u628a\u9762\u6309\u5171\u9762\u533a\u57df\uff08coplanar root\uff09\u805a\u5408\uff0c\u6bcf\u533a\u57df\u9762\u79ef\u5408\u8ba1\u3001\u6cd5\u7ebf\u9762\u79ef\u52a0\u6743\uff1b
         \u540c\u4e00\u533a\u57df\u5bf9\u4e00\u6761\u9876\u70b9\u6cd5\u7ebf\u53ea\u8d21\u732e\u4e00\u6b21\uff08\u907f\u514d\u5171\u9762\u4e09\u89d2\u5316\u6570\u91cf\u5f71\u54cd\uff09\u3002
      2) \u4e3b\u5bfc\u5224\u5b9a\uff1a\u82e5\u67d0\u533a\u57df\u9762\u79ef >= \u5176\u4ed6\u533a\u57df\u9762\u79ef\u548c \u00d7 dominant_mult\uff0c\u76f4\u63a5\u53d6\u8be5\u533a\u57df\u6cd5\u7ebf\u3002
      3) \u53ef\u6bd4\u5e73\u5747\uff1a\u5426\u5219\u53d6\u9762\u79ef >= \u6700\u5927\u533a\u57df / area_mult \u7684\u300c\u53ef\u6bd4\u533a\u57df\u300d\uff0c\u7ebf\u6027\u9762\u79ef\u52a0\u6743\u3002
      4) \u56de\u9000\u6307\u6570\uff1a\u5f53\u53ea\u6709\u5355\u4e00\u4e3b\u533a\u57df\u4f46\u672a\u8fbe\u4e3b\u5bfc\u6761\u4ef6\u65f6\uff0c\u6309 area^area_power \u6307\u6570\u52a0\u6743
         \uff08area_power=0 \u7b49\u6743\uff0c\u8d8a\u5927\u8d8a\u504f\u5927\u533a\u57df\uff09\u2014\u2014\u5bf9\u5e94\u8bf4\u660e\u91cc\u7684\u300c\u9762\u79ef\u6743\u91cd\u300d\u3002
    \u672a\u542f\u7528 hn_mode \u65f6\u672c\u51fd\u6570\u4e0d\u88ab\u8c03\u7528\u3002\u8fd4\u56de\u5f52\u4e00\u5316\u4e09\u5143\u7ec4\u6216 None\u3002
    """
    croot = ctx.get("face_coplanar_root")
    carea = ctx.get("coplanar_area")
    cnorm = ctx.get("coplanar_normal")
    face_normals = ctx["face_normals"]
    face_areas = ctx["face_areas"]
    if not faces_in_group:
        return None

    # 1) \u5171\u9762\u533a\u57df\u805a\u5408\uff08\u540c\u6839\u53ea\u7b97\u4e00\u6b21\uff09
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

    # 2) \u4e3b\u5bfc\u5224\u5b9a
    if others_area <= 1e-9 or max_area >= others_area * max(0.0, float(dominant_mult)):
        return region_list[0][1]

    # 3) \u53ef\u6bd4\u533a\u57df\uff1a\u9762\u79ef >= \u6700\u5927 / area_mult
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

    # 4) \u56de\u9000\u6307\u6570\uff08\u5355\u4e00\u4e3b\u533a\u57df\u4f46\u672a\u8fbe\u4e3b\u5bfc\u6761\u4ef6\uff09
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
    """IFW_HN\u300c\u5c0f\u5012\u89d2\u8ddf\u76f8\u90bb\u5927\u9762\u300d\u8fd1\u4f3c\uff1a\u5bf9\u5171\u4eab\u786c\u8fb9\u4e24\u4fa7\u7684\u5206\u79bb\u6cd5\u7ebf\u7ec4\uff0c
    \u82e5\u4e24\u7ec4\u6cd5\u7ebf\u5939\u89d2 \u2264 follow_angle\u3001\u4e24\u4fa7\u9762\u5939\u89d2 \u2264 follow_angle\u3001\u4e14\u5927\u7ec4\u9762\u79ef >
    \u5c0f\u7ec4\u9762\u79ef \u00d7 area_mult\uff0c\u5219\u628a\u5c0f\u7ec4\u6cd5\u7ebf\u590d\u5236\u4e3a\u5927\u7ec4\u6cd5\u7ebf\uff08\u539f\u786c\u8fb9\u5904\u4e0d\u5408\u5e76\u5206\u7ec4\uff0c
    \u53ea\u7edf\u4e00\u6cd5\u7ebf\u65b9\u5411\uff0c\u89c6\u89c9\u4e0a\u4e0d\u786c\uff09\u3002

    entries: dict[(vertex, face)] -> (nx, ny, nz) \u666e\u901a\u5b57\u5178\uff0c\u5c31\u5730\u6539\u5199\uff0c
    \u907f\u514d Maya2018/2020 \u7684 MVectorArray.set \u7ed1\u5b9a\u7f3a\u9677\uff08set \u8981\u6c42 double[3]\uff0c
    \u4f20 MVector/list \u5747 TypeError\uff09\u3002

    \u8bf4\u660e\uff1aMaya \u7684\u8f6f\u786c\u8fb9\u6a21\u578b\u4e0e 3ds Max Normal ID/\u5149\u6ed1\u7ec4\u5e76\u975e\u4e00\u4e00\u5bf9\u5e94\uff0c
    \u672c\u5b9e\u73b0\u662f\u4fdd\u5b88\u8fd1\u4f3c\u2014\u2014\u300c\u5904\u7406\u524d\u6cd5\u7ebf\u65b9\u5411\u76f8\u540c\u300d\u7528\u300c\u4e24\u4fa7\u9762\u6cd5\u7ebf\u5939\u89d2 \u2264 follow_angle\u300d
    \u8fd1\u4f3c\uff1b\u4e0d\u4fee\u6539\u5149\u6ed1\u7ec4/Normal ID\uff0c\u4e0d\u65b0\u5efa\u5206\u7ec4\u3002\u8fd4\u56de\u6539\u5199\u6761\u6570\u3002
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
            continue  # \u8f6f\u8fb9\u4e24\u4fa7\u5df2\u5c5e\u540c\u7ec4\uff0c\u65e0\u9700\u8de8\u7ec4\u8ddf\u968f
        if len(faces) != 2:
            continue
        fa, fb = faces
        if fa not in face_normals or fb not in face_normals:
            continue
        na, nb = face_normals[fa], face_normals[fb]
        dot = na[0] * nb[0] + na[1] * nb[1] + na[2] * nb[2]
        dot = max(-1.0, min(1.0, dot))
        if dot < cos_limit:
            continue  # \u4e24\u4fa7\u9762\u5939\u89d2\u8fc7\u5927\uff0c\u5c5e\u539f\u786c\u8fb9\uff0c\u4fdd\u62a4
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
    """\u53d6\u9762\u7684\u9876\u70b9\u5217\u8868\uff08\u4f9b\u8de8\u8fb9\u8ddf\u968f\u627e\u5171\u4eab\u9876\u70b9\uff09\u3002"""
    fv = (ctx.get("face_vertices") or {}).get(f)
    return fv if fv else []


def _fwn_apply_mesh(shape, use_area=True, use_angle=False, dominant_ratio=None,
                    auto_smooth=False, smooth_angle_deg=50.0,
                    hn_mode=False, hn_area_power=None, hn_dominant_mult=None,
                    hn_area_mult=None, hn_follow=False, hn_follow_angle=None):
    """\u6309\u7ef4\u514b\u6258\u53e3\u5f84\u751f\u6210\u52a0\u6743\u6cd5\u7ebf\uff0c\u6700\u540e\u4e00\u6b65\u5199 user normals\u3002

    \u523b\u610f\u4e0d\u5728\u5199\u540e\u518d\u6539\u8fb9\u5e73\u6ed1\u6807\u8bb0\uff1aMaya \u4f1a\u5728\u6539\u8fb9\u65f6\u91cd\u7b97\u5e76\u8986\u76d6 user normals\uff0c
    \u5bfc\u81f4\u6cd5\u7ebf\u65b9\u5411\u9519\u4e71/\u53d1\u9ed1\u3002user normals \u672c\u8eab\u51b3\u5b9a\u6700\u7ec8\u7740\u8272\uff0c\u8fb9\u6807\u8bb0\u53ea\u5f71\u54cd
    \u540e\u7eed\u5efa\u6a21\u64cd\u4f5c\uff1b\u6e05\u9664\u65f6\u7528 unFreezeNormal \u53ef\u8fd8\u539f\u5bfc\u5165\u65f6\u7684\u8f6f\u786c\u8fb9\u3002
    """
    fn, dag = _fn_of(shape)
    if fn.numPolygons() == 0:
        return (0, 0)
    # \u5148\u89e3\u9501\u65e7\u7528\u6237\u6cd5\u7ebf\u518d\u5efa\u4e0a\u4e0b\u6587\u3002\u89e3\u9501\u4f1a\u6539\u53d8 dag \u4e0e\u6cd5\u7ebf\u72b6\u6001\uff0c
    # ctx \u5fc5\u987b\u5efa\u7acb\u5728\u89e3\u9501\u4e4b\u540e\uff0c\u5426\u5219\u4e0e\u5b9e\u9645\u7f51\u683c\u5bf9\u4e0d\u4e0a\u3002
    try:
        cmds.polyNormalPerVertex(shape, unFreezeNormal=True)
    except Exception:
        pass
    fn, dag = _fn_of(shape)
    ctx = _fwn_build_context(fn, dag, auto_smooth, smooth_angle_deg)
    if not ctx["face_normals"]:
        return (0, 0)

    # \u5148\u7528\u666e\u901a dict \u6536\u96c6 (vertex, face)->\u6cd5\u7ebf\uff0c\u4fbf\u4e8e\u8de8\u8fb9\u8ddf\u968f\u5c31\u5730\u6539\u5199\uff1b
    # \u6700\u540e\u7edf\u4e00 append \u5230 MVectorArray\uff08\u89c4\u907f set \u7ed1\u5b9a\u7f3a\u9677\uff09\u3002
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
    # IFW_HN \u8de8\u8fb9\u8ddf\u968f\uff08\u5c0f\u5012\u89d2\u8ddf\u76f8\u90bb\u5927\u9762\uff09\u8fd1\u4f3c\u540e\u5904\u7406\uff0c\u4ec5 hn_mode+hn_follow \u65f6\u6267\u884c
    if hn_mode and hn_follow:
        try:
            _fwn_hn_follow_pass(
                ctx, entries,
                hn_area_mult if hn_area_mult is not None else FWN_HN_AREA_MULT_DEFAULT,
                hn_follow_angle if hn_follow_angle is not None else FWN_HN_FOLLOW_ANGLE_DEFAULT)
        except Exception as exc:
            # \u8de8\u8fb9\u8ddf\u968f\u6ca1\u751f\u6548\u5fc5\u987b\u8ba9\u7528\u6237\u77e5\u9053\uff0c\u4e0d\u80fd\u9759\u9ed8\u541e\u6389
            _FWN_WARN.append(u"\u8de8\u8fb9\u8ddf\u968f\u5931\u8d25:%s" % _safe_text(exc)[:16])
    normals = om.MVectorArray()
    face_ids = om.MIntArray()
    vert_ids = om.MIntArray()
    for (v_idx, f), n in entries.items():
        normals.append(om.MVector(n[0], n[1], n[2]))
        face_ids.append(f)
        vert_ids.append(v_idx)
    # \u7528\u6237\u6cd5\u7ebf\u5df2\u5728\u5f00\u5934\u89e3\u9501\uff1b\u4e0d\u7528 polySetToFaceNormal\uff08\u5b83\u4f1a\u628a\u8f6f\u8fb9\u5168\u90e8\u6539\u786c\uff09
    fn.setFaceVertexNormals(normals, face_ids, vert_ids, om.MSpace.kObject)
    fn.updateSurface()
    return (normals.length(), len(ctx["face_normals"]))


# \u6e05\u9664\u7528\u6237\u6cd5\u7ebf\u65f6\u6309\u65b9\u6cd52\u8fd8\u539f\u8f6f\u786c\u8fb9\u3002
# \u539f\u7406\uff1a\u9501\u5b9a/\u7528\u6237\u6cd5\u7ebf\u91cc\u6bcf\u4e2a\u300c\u9762-\u9876\u70b9\u300d\u7684\u6cd5\u7ebf\u4ecd\u53ef\u8bfb\uff1b\u82e5\u4e00\u6761\u8fb9\u4e24\u4fa7\u9762\u5728\u540c\u4e00
# \u7aef\u70b9\u7684\u6cd5\u7ebf\u91cd\u5408\uff08\u9608\u503c\u5185\uff09\uff0c\u8fd9\u6761\u8fb9\u5c31\u662f\u8f6f\u8fb9\u3002\u5148\u8bb0\u5f55\u8f6f\u8fb9\uff0c\u518d\u89e3\u9501\uff0c
# \u6700\u540e\u53ea\u5bf9\u8f6f\u8fb9\u6267\u884c polySoftEdge(angle=180)\uff0c\u628a\u8f6f\u786c\u8fb9\u6570\u636e\u8fd8\u539f\u56de\u6765\u3002
_SOFT_EDGE_TOL = 0.05  # \u6cd5\u7ebf\u5411\u91cf\u5dee\u9608\u503c\uff08\u667a\u4f24\u5e1d\u811a\u672c\u9ed8\u8ba4 0.05\uff0c\u8d8a\u5c0f\u8d8a\u4fdd\u5b88\uff09


def _collect_soft_edges(shape, tol=_SOFT_EDGE_TOL):
    """\u8fd4\u56de (soft_edge_ids, total_edges, skipped)\u3002\u5728\u89e3\u9501\u524d\u8c03\u7528\u3002
    API1.0\uff1aMItMeshFaceVertex.getNormal(MVector, space) \u8bfb(vert,face)->\u6cd5\u7ebf\uff1b
    MItMeshEdge.getConnectedFaces + index \u904d\u5386\uff0c\u8df3\u8fc7\u8fb9\u754c/\u975e\u6d41\u5f62\u8fb9\u3002
    """
    fn, dag = _fn_of(shape)
    # \u9010\u9762\u9876\u70b9\u5efa\u5b57\u5178\uff1akey=(vertId, faceId)\uff0cvalue=(nx,ny,nz)
    mesh_normal = {}
    # \u540c\u65f6\u5efa faceId->[vertId] \u7528\u4e8e\u53cd\u63a8\u8fb9\u7684\u7aef\u70b9\uff08\u907f\u514d getEdgeVertices \u7684 int2& \u7ed1\u5b9a\u95ee\u9898\uff09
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
        # \u975e\u6d41\u5f62(>2\u9762)\u6216\u8fb9\u754c(<2\u9762)\u8df3\u8fc7\uff1a\u65b9\u6cd52\u7684"\u4e24\u4fa7\u9762"\u524d\u63d0\u4e0d\u6210\u7acb
        if cf.length() != 2 or eit.onBoundary():
            skipped += 1
            eit.next()
            continue
        f1, f2 = cf[0], cf[1]
        eidx = eit.index()
        # \u4e24\u7aef\u70b9 = \u4e24\u4e2a\u76f8\u90bb\u9762\u5171\u6709\u7684\u9876\u70b9\uff08\u54042\u4e2a\uff09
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


# IFW_HN \u6cd5\u7ebf\u4fee\u6539\u5668\u5269\u4f59\u4e09\u9879\u529f\u80fd\uff08\u6309 IFW_HN.md \u53e3\u5f84\uff0cMaya \u4fa7\u7b49\u4ef7\u5b9e\u73b0\uff09\u3002
# \u5171\u7528\u57fa\u7840\uff1a\u8bfb (vert,face)->\u6cd5\u7ebf\u5b57\u5178 + \u628a\u65b0\u6cd5\u7ebf\u5199\u56de\uff08\u4e16\u754c/\u7269\u4f53\u7a7a\u95f4\uff09\u3002
# \u6cd5\u7ebf\u4f20\u9012\u7684\u7ed3\u679c\u9644\u6ce8\uff08\u590d\u5236\u4e86\u591a\u5c11\u6761\u8f6f\u786c\u8fb9\uff09\uff0c\u4f9b _run_normal \u663e\u793a
TRANSFER_INFO = {}
# \u6cd5\u7ebf\u751f\u6210\u8fc7\u7a0b\u4e2d\u7684\u544a\u8b66\uff08\u5f02\u5e38\u4e0d\u9759\u9ed8\u541e\u6389\uff09\uff0c\u7531 _run_normal \u6c47\u603b\u8fdb\u7ed3\u679c\u6587\u672c
_FWN_WARN = []


def _fwn_read_normals(shape, space=None):
    """\u8fd4\u56de {(vertId,faceId): (nx,ny,nz)}\uff0cspace=None \u7528\u7269\u4f53\u7a7a\u95f4\u3002"""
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
    """\u628a {(vertId,faceId):(nx,ny,nz)} \u5199\u56de\uff1b\u8fd4\u56de\u5199\u5165\u6761\u6570\u3002"""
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
    """\u5411\u91cf\u6df7\u5408\uff1apct=0 \u53d6 a\uff0c100 \u53d6 b\uff1b\u5f52\u4e00\u5316\u3002"""
    t = max(0.0, min(100.0, pct)) / 100.0
    n = (a[0] * (1 - t) + b[0] * t,
         a[1] * (1 - t) + b[1] * t,
         a[2] * (1 - t) + b[2] * t)
    return _norm3(n)


def _fwn_vertex_positions(shape, space="object"):
    """\u8fd4\u56de {vertId: (x,y,z)}\uff0cspace='object'/'world'\u3002"""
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
    """\u62fe\u53d6\u6cd5\u7ebf\u4f20\u9012\u7684\u6e90\u6a21\u578b\uff1a\u8bfb\u53d6\u5f53\u524d\u9009\u62e9\u91cc\u7684\u7b2c\u4e00\u4e2a\u7f51\u683c\uff0c\u8bb0\u5165 NORMAL_FIELDS\u3002"""
    picked = _meshes()
    if not picked:
        _normal_result(u"\u8bf7\u5148\u9009\u4e2d\u6e90\u6a21\u578b", "bad")
        return
    NORMAL_FIELDS["transfer_src"] = [picked[0]]
    _normal_result(u"\u5df2\u62fe\u53d6\u6e90:%s" % picked[0].split("|")[-1], "ok")


def _grid_cell_key(p, cell):
    """\u70b9 p \u5728\u8fb9\u957f\u4e3a cell \u7684\u5747\u5300\u7f51\u683c\u4e2d\u7684\u6574\u6570\u683c\u5750\u6807\u3002"""
    return (int(math.floor(p[0] / cell)),
            int(math.floor(p[1] / cell)),
            int(math.floor(p[2] / cell)))


def _build_vertex_grid(pos, cell):
    """\u628a {vertId:(x,y,z)} \u5206\u6876\u6210 {cellKey:[(vertId,pos),...]}\uff0cO(n)\u3002"""
    grid = {}
    for vid, p in pos.items():
        grid.setdefault(_grid_cell_key(p, cell), []).append((vid, p))
    return grid


def _grid_cell_size(pos, count_hint=8):
    """\u6309\u6e90\u70b9\u4e91\u5305\u56f4\u76d2\u4e0e\u9876\u70b9\u6570\u4f30\u7b97 cell \u8fb9\u957f\uff0c\u4f7f\u6bcf\u683c\u5e73\u5747\u7ea6 count_hint \u4e2a\u70b9\u3002"""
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
    """\u5728\u7f51\u683c\u4e2d\u67e5\u6700\u8fd1\u9876\u70b9 / \u534a\u5f84\u5185\u9876\u70b9\uff0c\u8fd4\u56de\u6309 (dist,id) \u6392\u5e8f\u7684 [(id,dist2),...]\u3002
    radius=0\uff1a\u9010\u73af\u6269\u5c55\uff0c\u627e\u5230\u542b\u70b9\u7684\u73af\u540e\u591a\u626b\u4e00\u73af\u5373\u505c\uff08\u73af\u5185\u53d6\u6700\u5c0f\uff09\u3002
    radius>0\uff1a\u626b\u8986\u76d6\u534a\u5f84\u7684\u73af\u6570\uff08ceil(radius/cell)+1\uff09\uff0c\u518d\u6309\u771f\u5b9e\u8ddd\u79bb\u8fc7\u6ee4\u3002
    \u7ed3\u679c\u4e0e\u5168\u91cf\u904d\u5386\u4e00\u81f4\uff08\u6392\u5e8f\u952e (dist,id) \u7b49\u4ef7\u4e8e\u539f\u7a33\u5b9a\u6392\u5e8f\uff0c\u56e0 id \u5347\u5e8f\uff09\u3002
    """
    cx, cy, cz = _grid_cell_key(p, cell)
    if radius > 0:
        rings = int(math.ceil(radius / cell)) + 1
        if rings > max_cells:
            # \u534a\u5f84\u8fdc\u5927\u4e8e\u683c\u8fb9\u957f\uff1agrid \u65e0\u4f18\u52bf\uff0c\u5c55\u5f00\u5168\u90e8\u683c\uff08\u7b49\u4ef7\u5168\u91cf\u904d\u5386\uff09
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
    # radius=0\uff1a\u4ece\u4e2d\u5fc3\u73af\u9010\u5c42\u6269\u5c55\uff1b\u627e\u5230\u70b9\u540e\u518d\u591a\u626b\u4e00\u73af\uff0c\u786e\u4fdd\u4e0d\u6f0f\u8de8\u683c\u6700\u8fd1\u70b9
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
            extra_after_found = 1   # \u672c\u73af\u6709\u70b9\uff0c\u518d\u626b\u4e00\u73af\u540e\u505c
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
    """\u628a\u6e90\u7f51\u683c\u7684\u8f6f/\u786c\u8fb9\u6807\u8bb0\u590d\u5236\u5230\u76ee\u6807\u7f51\u683c\uff08\u8981\u6c42\u62d3\u6251\u4e00\u81f4\uff09\u3002

    \u7528\u8fb9\u7684\u4e24\u7aef\u9876\u70b9\u53f7\u505a\u5bf9\u5e94\u952e\uff08\u62d3\u6251\u4e00\u81f4\u65f6\u9876\u70b9\u53f7\u53ef\u76f4\u63a5\u5bf9\u5e94\uff09\uff0c
    \u9010\u8fb9\u628a\u6e90\u7684 isSmooth \u5199\u5230\u76ee\u6807\u3002

    \u5199\u5165\u4f18\u5148\u7528 MFnMesh.setEdgeSmoothings\uff08API 1.0\uff0c2011+ \u53ef\u7528\uff09\uff1b\u4e0d\u53ef\u7528\u65f6\u9000\u5316
    \u4e3a polySoftEdge(angle=180) \u53ea\u5904\u7406\u300c\u5e94\u5f53\u662f\u8f6f\u8fb9\u300d\u7684\u5b50\u96c6\uff0c\u786c\u8fb9\u4fdd\u6301\u76ee\u6807\u539f\u72b6\u3002

    \u8fd4\u56de (\u6210\u529f\u8fb9\u6570, \u603b\u8fb9\u6570)\u3002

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
    # \u56de\u9000\uff1a\u53ea\u8f6f\u5316\u300c\u5e94\u4e3a\u8f6f\u8fb9\u300d\u7684\u5b50\u96c6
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
    """\u6cd5\u7ebf\u4f20\u9012\uff1a\u628a\u6e90\u5b9e\u9645\u6cd5\u7ebf\u4f20\u7ed9\u76ee\u6807\uff08\u4e0d\u4fee\u6539\u6e90\uff09\u3002
    src_shape \u53ef\u4ee5\u662f\u5355\u4e2a shape\uff0c\u4e5f\u53ef\u4ee5\u662f shape \u5217\u8868\uff1a\u591a\u6e90\u65f6\u628a\u6240\u6709\u6e90\u7684\u9876\u70b9
    \u6cd5\u7ebf\u5408\u5e76\u6210\u4e00\u4e2a\u70b9\u4e91\uff0c\u6309\u6700\u8fd1\u70b9\u5339\u914d\uff08\u591a\u4e2a\u53c2\u8003\u6a21\u578b\u4e00\u8d77\u63d0\u4f9b\u6cd5\u7ebf\uff09\u3002
    by_local=True \u5404\u81ea\u7269\u4f53\u7a7a\u95f4\u6bd4\u8f83\uff1bFalse \u4e16\u754c\u7a7a\u95f4\u3002
    radius=0 \u6700\u8fd1\u9876\u70b9\uff1b>0 \u534a\u5f84\u5185\u6309\u8ddd\u79bb\u52a0\u6743\uff0c\u65e0\u7ed3\u679c\u56de\u9000\u6700\u8fd1\u3002
    transfer_smooth=True \u65f6\u8981\u6c42\u62d3\u6251\u4e00\u81f4\u624d\u4f20\uff08\u5426\u5219\u62d2\u7edd\uff0c\u8fd4\u56de -1\uff09\uff1b
    \u591a\u6e90\u65f6\u81ea\u52a8\u6311\u7b2c\u4e00\u4e2a\u62d3\u6251\u4e00\u81f4\u7684\u6e90\u6765\u4f20\u5149\u6ed1\u7ec4\u3002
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
    # \u5148\u8bfb\u6240\u6709\u6e90\u7684\u9876\u70b9\u4f4d\u7f6e\uff1b\u7a7a\u6e90\u76f4\u63a5\u8df3\u8fc7\uff0c\u5168\u90e8\u4e3a\u7a7a\u624d\u653e\u5f03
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
        # \u62d3\u6251\u4e00\u81f4\u5fc5\u8981\u6761\u4ef6\uff1a\u9876\u70b9\u6570 + \u8fb9\u6570\u90fd\u76f8\u540c\uff08\u53ea\u770b\u9876\u70b9\u6570\u4f1a\u6f0f\u6389\u8fb9\u7ed3\u6784\u4e0d\u540c\u7684\u62d3\u6251\uff09
        # \u591a\u6e90\u65f6\u81ea\u52a8\u6311\u7b2c\u4e00\u4e2a\u62d3\u6251\u4e00\u81f4\u7684\u6e90
        fn_d, _ = _fn_of(dst_shape)
        smooth_src = None
        for s, _spos in src_positions:
            fn_s, _ = _fn_of(s)
            if fn_s.numVertices == fn_d.numVertices and fn_s.numEdges == fn_d.numEdges:
                smooth_src = s
                break
        if smooth_src is None:
            return -1
        # \u5148\u590d\u5236\u8f6f\u786c\u8fb9\uff0c\u518d\u5199\u7528\u6237\u6cd5\u7ebf\uff1a\u53cd\u8fc7\u6765\u5199\u53ef\u80fd\u88ab\u6539\u8fb9\u65f6\u7684\u6cd5\u7ebf\u91cd\u7b97\u8986\u76d6\u6389
        smooth_copied, smooth_total = _copy_edge_smooth_flags(smooth_src, dst_shape)
    # \u6e90\u9876\u70b9\u6cd5\u7ebf\uff08\u6309\u9876\u70b9\u5e73\u5747\u5176\u6240\u6709\u9762\u9876\u70b9\u6cd5\u7ebf\uff09\uff1b\u591a\u6e90\u5408\u5e76\u6210\u4e00\u4e2a\u70b9\u4e91\uff0cgid \u5168\u5c40\u552f\u4e00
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
    # \u6e90\u9876\u70b9\u5efa\u5747\u5300\u7f51\u683c\uff0c\u67e5\u8be2\u53ea\u626b\u90bb\u8fd1\u683c\uff08O(\u76ee\u6807\u9762\u9876\u70b9\u00d7\u6e90\u9876\u70b9) \u2192 \u8fd1\u4f3c O(n)\uff09
    cell = _grid_cell_size(src_pos)
    grid = _build_vertex_grid(src_pos, cell)
    # \u76ee\u6807\u6bcf\u4e2a\u9762\u9876\u70b9\uff1a\u6309\u4f4d\u7f6e\u5339\u914d\u6e90\u9876\u70b9\u6cd5\u7ebf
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
            # \u534a\u5f84\u5185\u65e0\u70b9 \u2192 \u56de\u9000\u6700\u8fd1\u9876\u70b9\uff08\u539f\u7b97\u6cd5\u884c\u4e3a\uff09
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
            # radius=0\uff1a\u76f4\u63a5\u53d6\u6700\u8fd1\u9876\u70b9\u6cd5\u7ebf\uff08\u539f\u7b97\u6cd5\u4e0d\u52a0\u6743\uff09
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
    """\u6cd5\u7ebf\u6309\u94ae\u56de\u8c03\uff1a\u751f\u6210\u6216\u6e05\u9664\u7528\u6237\u6cd5\u7ebf\uff1b\u6574\u6279\u53ef Ctrl+Z \u4e00\u6b21\u64a4\u9500\u3002"""
    try:
        meshes = _meshes()
        if not meshes:
            _normal_result(u"\u672a\u9009\u7f51\u683c")
            return
        cmds.undoInfo(openChunk=True, chunkName=u"IFW\u6cd5\u7ebf")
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
                # IFW_HN \u53c2\u6570\uff08\u4ec5\u5b57\u6bb5\u5b58\u5728\u65f6\u8bfb\u53d6\uff0c\u517c\u5bb9\u65e7\u754c\u9762\uff09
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
                text = u"\u5df2\u5904\u7406 %d \u7269\u4f53 / %d \u9762 / %d \u6761\u6cd5\u7ebf" % (len(meshes), face_total, total)
                if _FWN_WARN:
                    text += u"\uff08%s\uff09" % u"\uff1b".join(_FWN_WARN[:2])
            elif mode == "transfer":
                src = (NORMAL_FIELDS.get("transfer_src") or [])
                if not src:
                    _normal_result(u"\u672a\u62fe\u53d6\u6e90\u6a21\u578b", "bad")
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
                    _normal_result(u"\u6e90\u975e\u7f51\u683c", "bad")
                    return
                total = 0
                soft_copied = 0
                soft_total = 0
                for shape in meshes:
                    TRANSFER_INFO.clear()
                    # \u5168\u90e8\u6e90\u4e00\u8d77\u63d0\u4f9b\u6cd5\u7ebf\u53c2\u8003\uff1b\u53ea\u6709\u4e00\u4e2a\u6e90\u65f6\u7b49\u4ef7\u4e8e\u5355\u6e90\u4f20\u5165
                    r = ifw_transfer_normals(
                        src_shapes, shape, by_local, smooth, radius, bp)
                    if r < 0:
                        _normal_result(u"\u6e90\u4e0e\u76ee\u6807\u62d3\u6251\u4e0d\u4e00\u81f4,\u62d2\u7edd\u4f20\u9012", "bad")
                        return
                    total += r
                    soft_copied += TRANSFER_INFO.get("smooth_copied", 0)
                    soft_total += TRANSFER_INFO.get("smooth_total", 0)
                src_txt = (u"\uff08\u6e90 %d \u4e2a\uff09" % len(src_shapes)) if len(src_shapes) > 1 else u""
                if smooth and soft_total:
                    text = u"\u4f20\u9012\u6cd5\u7ebf\u5b8c\u6210 %d \u7269\u4f53 / %d \u6761%s\uff08\u5149\u6ed1\u7ec4 %d/%d \u6761\uff09" % (
                        len(meshes), total, src_txt, soft_copied, soft_total)
                else:
                    text = u"\u4f20\u9012\u6cd5\u7ebf\u5b8c\u6210 %d \u7269\u4f53 / %d \u6761%s" % (len(meshes), total, src_txt)
                NORMAL_FIELDS["transfer_src"] = []
            else:
                # \u65b9\u6cd52\u2014\u2014\u89e3\u9501\u524d\u5148\u4ece\u9501\u5b9a\u6cd5\u7ebf\u53cd\u63a8\u8f6f\u8fb9\uff0c\u89e3\u9501\u540e\u53ea\u8f6f\u5316\u8fd9\u4e9b\u8fb9\uff0c
                # \u907f\u514d\u9ed8\u8ba4\u91cd\u7b97\u628a\u5df2\u6709\u7684\u8f6f\u786c\u8fb9\u6570\u636e\u5168\u90e8\u62b9\u5e73\uff08\u5168\u786c\u8fb9\uff09\u3002
                soft_total = 0
                edge_total = 0
                skip_total = 0
                for shape in meshes:
                    soft_edges, n_edges, n_skip = _collect_soft_edges(shape)
                    edge_total += n_edges
                    skip_total += n_skip
                    # \u5148\u89e3\u9501\uff08\u8fd8\u539f\u9ed8\u8ba4\u6cd5\u7ebf\uff09\uff0c\u518d\u628a\u8bc6\u522b\u51fa\u7684\u8f6f\u8fb9\u8f6f\u5316\u56de\u53bb
                    cmds.polyNormalPerVertex(shape, unFreezeNormal=True)
                    if soft_edges:
                        cmds.polySoftEdge(
                            ["%s.e[%d]" % (shape, e) for e in soft_edges],
                            angle=180)
                    soft_total += len(soft_edges)
                if skip_total:
                    text = u"\u5df2\u6e05\u9664 %d \u7269\u4f53 / \u8fd8\u539f\u8f6f\u8fb9 %d/%d \u6761(\u8df3\u8fc7%d\u975e\u6d41\u5f62)" % (
                        len(meshes), soft_total, edge_total, skip_total)
                else:
                    text = u"\u5df2\u6e05\u9664 %d \u7269\u4f53 / \u8fd8\u539f\u8f6f\u8fb9 %d/%d \u6761" % (
                        len(meshes), soft_total, edge_total)
        finally:
            cmds.undoInfo(closeChunk=True)
        _normal_result(text, "ok")
    except Exception as exc:
        _normal_result(u"\u5931\u8d25:%s" % _safe_text(exc)[:18], "bad")


# \u5e38\u7528\u5de5\u5177\u6e05\u5355\uff1a2 \u5217\u6309\u94ae\uff0clabel \u4e0e\u56de\u8c03\u4e00\u4e00\u5bf9\u5e94
TOOLS = [
    (u"\u540d\u79f0\u7a7a\u95f4\u7f16\u8f91\u5668", tool_namespace_editor),
    (u"\u989c\u8272\u96c6\u7f16\u8f91\u5668",   tool_color_set_editor),
    (u"\u6587\u4ef6\u8def\u5f84\u7f16\u8f91\u5668", tool_file_path_editor),
    (u"\u5220\u9664\u5c5e\u6027",       tool_delete_attribute),
    (u"\u786c\u8fb9\uff08\u989c\u8272\uff09",    tool_hard_edge_color),
    (u"\u663e\u793a\u9876\u70b9\u6cd5\u7ebf",    tool_toggle_vertex_normals),
    (u"\u5220\u9664\u672a\u4f7f\u7528\u6750\u8d28\u7403",  tool_delete_unused_nodes),
]

# \u8fd4\u56de label \u7684\u5de5\u5177\uff08toggle \u7c7b\uff09\u5728\u6267\u884c\u540e\u636e\u6b64\u5237\u65b0\u6309\u94ae\u6587\u5b57
TOOL_LABEL_FUNCS = set([tool_toggle_vertex_normals])


def _run_tool(index):
    """\u6267\u884c\u5e38\u7528\u5de5\u5177\u6309\u94ae\uff1b\u5f02\u5e38\u5b89\u5168\uff08Py2 \u4e2d\u6587\u5f02\u5e38\u4e0d\u4e8c\u6b21\u5d29\u6e83\uff09\u3002
    toggle \u7c7b\u5de5\u5177\u8fd4\u56de\u65b0 label \u65f6\u540c\u6b65\u5237\u65b0\u6309\u94ae\u6587\u5b57\u4e0e\u5168\u5c40\u72b6\u6001\u3002"""
    label, func = TOOLS[index]
    try:
        ret = func()
        if func in TOOL_LABEL_FUNCS and isinstance(ret, (str, _UNICODE)):
            btn = TOOL_BUTTONS.get(index)
            if btn:
                cmds.button(btn, edit=True, label=ret)
            cmds.warning(ret)
    except Exception as exc:
        cmds.warning(u"\u5de5\u5177\u6267\u884c\u5931\u8d25[%s]:%s" % (label, _safe_text(exc)[:40]))


def _run_isolate(kind):
    """\u6267\u884c\u5b64\u7acb\u7c7b\u72ec\u7acb\u6309\u94ae\uff08face=\u5b64\u7acb\u53e0\u52a0\u9762 / uv2=\u5b64\u7acb2U\u91cd\u53e0\uff09\uff1b\u5f02\u5e38\u5b89\u5168\u3002"""
    label, func = ((u"\u5b64\u7acb\u53e0\u52a0\u9762", act_isolate_overlap) if kind == "face"
                   else (u"\u5b64\u7acb2U\u91cd\u53e0", act_isolate_uv2_overlap))
    try:
        msg = func()
        if msg:
            cmds.warning(msg)
    except Exception as exc:
        cmds.warning(u"\u5b64\u7acb\u6267\u884c\u5931\u8d25[%s]:%s" % (label, _safe_text(exc)[:40]))


def _run_restore():
    """\u6267\u884c\u300c\u6062\u590d\u663e\u793a\u300d\u6309\u94ae\uff08\u5b64\u7acb\u64cd\u4f5c\u7684\u9006\u64cd\u4f5c\uff09\uff1b\u5f02\u5e38\u5b89\u5168\u3002"""
    try:
        msg = act_restore_visible()
        if msg:
            cmds.warning(msg)
    except Exception as exc:
        cmds.warning(u"\u6062\u590d\u663e\u793a\u5931\u8d25:%s" % _safe_text(exc)[:40])


# \u6bcf\u9879\u591a\u5e26\u4e00\u4e2a group \u5b57\u6bb5\uff0c\u5206\u7ec4\u9760\u5b57\u6bb5\u800c\u4e0d\u662f ITEMS \u7684\u9b54\u6cd5\u4e0b\u6807\u3002
# group: uv=UV\u5206\u533a / mesh=\u6a21\u578b\u7f51\u683c / coord=\u5750\u6807\u53d8\u6362 / mat=\u6750\u8d28
# \u300cUV\u68c0\u67e5\u300d\u8dd1 group=="uv"\uff0c\u300c\u68c0\u67e5\u6a21\u578b\u300d\u8dd1\u5176\u4f59\u3002
ITEMS = [
    ("uv_fill",      u"1U\u586b\u5145\u7387",  "check",  det_uv_fill,        "uv"),

    ("uv_channels",  u"UV\u901a\u9053\u91cf",  "check",  det_uv_channels,    "uv"),
    ("uv3_density",  u"3U\u7cbe\u5ea6",    "check",  det_uv3_density,    "uv"),
    ("uv2_flip",     u"2U\u53cd\u8f6c",    "check",  det_uv2_flip,       "uv"),
    ("uv2_out",      u"2U\u6ea2\u51fa",    "check",  det_uv2_out,        "uv"),
    ("uv2_overlap",  u"2U\u91cd\u53e0",    "check",  det_uv2_overlap,    "uv"),
    ("uv_gap",       u"UV\u95f4\u8ddd",    "check",  det_uv_gap,         "uv"),
    ("overlap_face", u"\u53e0\u52a0\u9762",    "check",  det_overlap_face,   "mesh"),
    ("ngon",         u"\u591a\u8fb9\u5f62\u9762",  "check",  det_ngon,           "mesh"),
    ("concave_face", u"\u51f9\u9762",    "check",  det_concave_face,   "mesh"),
    ("holed_face",   u"\u5e26\u6d1e\u9762",   "check",  det_holed_face,     "mesh"),
    ("empty_obj",    u"\u7a7a\u7269\u4f53",    "check",  det_empty,          "mesh"),
    ("dead_vertex",  u"\u6a21\u578b\u5e9f\u70b9",  "check",  det_dead_vertex,    "mesh"),
    ("vertex_color", u"\u9876\u70b9\u989c\u8272",  "check",  det_vcolor,         "mesh"),
    # \u5750\u6807\u5206\u7ec4\u53ea\u4fdd\u7559\u300c\u51bb\u7ed3\u53d8\u5316\u300d\u2014\u2014\u5b83\u5df2\u5b8c\u6574\u8986\u76d6\u5e73\u79fb/\u65cb\u8f6c/\u7f29\u653e\uff1b
    # \u300cY\u8f74\u671d\u4e0a\u300d\u300c\u5f53\u524d\u7f29\u653e\u300d\u4e0e\u5b83\u91cd\u590d\uff0c\u4e0d\u53e6\u8bbe\u68c0\u6d4b\u9879\u3002
    ("origin_zero",  u"\u51bb\u7ed3\u53d8\u5316",  "check",  det_origin,         "coord"),
    ("unused_shader", u"\u672a\u7528\u6750\u8d28\u7403", "check", det_unused_shader, "mat"),
    ("mat_texture",  u"\u6750\u8d28\u8d34\u56fe",  "check",  det_mat_texture,   "mat"),
    ("mat_type",     u"\u6750\u8d28\u7c7b\u578b",  "check",  det_mat_type,       "mat"),
    ("axis_rotate",  u"\u6a21\u578b\u8f74\u5c5e\u6027", "axis",   det_axis_pivot,     "coord"),
]

# \u9700\u8981\u63a5\u6536 UV \u4e0a\u4e0b\u6587\u7f13\u5b58\u7684\u68c0\u6d4b\u9879\uff08\u5176\u4f59\u68c0\u6d4b\u9879\u4ecd\u8d70 func(meshes)\uff09
CTX_KEYS = set(["uv_fill", "uv3_density", "uv2_flip", "uv2_out",
                "uv2_overlap", "uv_gap"])


def _items_of_group(group):
    """\u6309 group \u5b57\u6bb5\u53d6\u51fa\u68c0\u6d4b\u9879\uff08\u4fdd\u6301 ITEMS \u91cc\u7684\u5b9a\u4e49\u987a\u5e8f\uff09\u3002"""
    return [e for e in ITEMS if e[4] == group]


def _display_text(key, kind, level, text):
    """\u5224\u65ad\u7c7b\u53ea\u663e\u793a \u6b63\u5e38/\u9700\u8c03\u6574\uff1b\u4fe1\u606f\u7c7b\u4e0e\u64cd\u4f5c\u9879\u4fdd\u7559\u539f\u6587\u672c\uff1binfo \u4fdd\u7559\u63d0\u793a\u3002"""
    if key in VALUE_KEYS or level == "info":
        return text
    return u"\u6b63\u5e38" if level == "ok" else u"\u9700\u8c03\u6574"


def _run_item(key, ctx=None):
    entry = [e for e in ITEMS if e[0] == key][0]
    kind = entry[2]
    func = entry[3]
    if kind == "axis":
        _run_axis()
        return
    try:
        # \u7edf\u4e00\u8c03\u7528\uff1a\u6240\u6709 det_*\uff08\u542b\u573a\u666f\u7ea7\uff09\u5747\u63a5\u6536 meshes\uff1b\u573a\u666f\u7ea7\u5185\u90e8\u5ffd\u7565\u8be5\u53c2\u6570\u3002
        meshes = _meshes()
        if not (meshes or key in SCENE_KEYS):
            res = ("info", u"\u672a\u9009\u7f51\u683c")
        elif ctx is not None and key in CTX_KEYS:
            res = func(meshes, ctx)
        else:
            res = func(meshes)
    except Exception as exc:
        # \u4e0d\u8c03\u7528 str(exc)\uff1aPy2 \u4e0b\u4e2d\u6587\u5f02\u5e38\u6d88\u606f\u4f1a\u6309 ascii \u7f16\u7801\u518d\u6b21\u629b UnicodeEncodeError
        res = ("info", u"\u68c0\u6d4b\u5931\u8d25[%s]:%s" % (entry[1], _safe_text(exc)[:24]))
    level, text = res
    display = _display_text(key, kind, level, text)
    cmds.textField(RESULT_FIELDS[key], edit=True, text=display, backgroundColor=COLORS[level])


def _gap_set_thr_field(field, value):
    """\u7a0b\u5e8f\u5316\u5199\u9608\u503c\u6d6e\u70b9\u6846\uff1a\u9759\u9ed8\uff0c\u907f\u514d\u89e6\u53d1 changeCommand \u53d6\u6d88\u300c\u8ddf\u968f\u9884\u8bbe\u300d\u3002"""
    global _GAP_SUPPRESS
    _GAP_SUPPRESS = True
    try:
        cmds.floatField(field, edit=True, value=value)
    except Exception:
        pass
    finally:
        _GAP_SUPPRESS = False


def _gap_mark_stale():
    """\u6807\u8bb0 UV\u95f4\u8ddd \u7ed3\u679c\u5df2\u8fc7\u671f\uff1a\u53ea\u6539\u63d0\u793a\u6587\u5b57\uff0c\u4e0d\u8dd1\u68c0\u6d4b\u3002

    \u5207\u5206\u8fa8\u7387/\u9608\u503c/\u8ddf\u968f\u5f00\u5173\u65f6\u4e0d\u81ea\u52a8\u91cd\u8dd1\u68c0\u6d4b\u2014\u2014\u95f4\u8ddd\u8ba1\u7b97\u662f UV \u68c0\u67e5\u91cc
    \u6700\u91cd\u7684\u4e00\u9879\uff08\u5c9b\u5bf9 \u00d7 \u8fb9\u5bf9\u7684\u7eaf Python \u53cc\u5faa\u73af\uff09\uff0c\u6bcf\u5207\u4e00\u6b21\u63a7\u4ef6\u5c31\u5361\u4e00\u6b21\u3002
    \u53ea\u66f4\u65b0\u72b6\u6001\uff0c\u7ed3\u679c\u6846\u63d0\u793a\u300c\u9700\u70b9UV\u68c0\u67e5\u91cd\u7b97\u300d\uff0c\u5b9e\u9645\u6570\u636e\u7531\u9876\u90e8\u6309\u94ae\u89e6\u53d1\u3002

    """
    field = RESULT_FIELDS.get("uv_gap")
    if not field:
        return
    try:
        cmds.textField(field, edit=True, text=u"\u9700\u70b9UV\u68c0\u67e5\u91cd\u7b97",
                       backgroundColor=COLORS["info"])
    except Exception:
        pass


def _gap_tex_changed(*_args):
    """\u8d34\u56fe\u5206\u8fa8\u7387\u4e0b\u62c9\u56de\u8c03\uff1a\u66f4\u65b0\u5206\u8fa8\u7387\uff1b\u82e5\u300c\u8ddf\u968f\u9884\u8bbe\u300d\u5f00\u7740\uff0c\u9608\u503c\u540c\u6b65\u6362\u6210
    \u8be5\u5206\u8fa8\u7387\u7684\u9884\u8bbe\u503c\u3002\u53ea\u66f4\u65b0\u72b6\u6001\uff0c\u4e0d\u8dd1\u68c0\u6d4b\uff08\u89c1 _gap_mark_stale\uff09\u3002"""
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
    """\u9608\u503c\u6d6e\u70b9\u6846\u56de\u8c03\uff1a\u7528\u6237\u624b\u52a8\u6539\u9608\u503c \u2192 \u89c6\u4e3a\u653e\u5f03\u300c\u8ddf\u968f\u9884\u8bbe\u300d\uff0c\u4fdd\u7559\u624b\u586b\u503c\u3002
    \u53ea\u66f4\u65b0\u72b6\u6001\uff0c\u4e0d\u8dd1\u68c0\u6d4b\uff08\u89c1 _gap_mark_stale\uff09\u3002"""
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
    """\u300c\u8ddf\u968f\u9884\u8bbe\u300d\u5f00\u5173\uff1a\u5f00 \u2192 \u7acb\u5373\u5957\u7528\u5f53\u524d\u5206\u8fa8\u7387\u7684\u9884\u8bbe\u9608\u503c\uff1b\u5173 \u2192 \u4fdd\u7559\u624b\u586b\u503c\u3002
    \u53ea\u66f4\u65b0\u72b6\u6001\uff0c\u4e0d\u8dd1\u68c0\u6d4b\uff08\u89c1 _gap_mark_stale\uff09\u3002"""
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
    """\u5237\u65b0\u6a21\u578b\u8f74\u5c5e\u6027\u4e09\u884c\u6570\u503c\u6846\uff1a\u9009\u4e2d\u7269\u4f53\u8f74\u5fc3\uff08pivot\uff09\u7684\u4e16\u754c\u5750\u6807\uff0c\u4e24\u4f4d\u5c0f\u6570\u3002
    \u672a\u9009\u7269\u4f53\u6216\u8bfb\u53d6\u5931\u8d25 \u2192 \u4e09\u4e2a\u6846\u90fd\u663e\u793a \u2014\u3002\u7eaf\u663e\u793a\uff0c\u4e0d\u4fee\u6539\u4efb\u4f55\u5c5e\u6027\u3002
    """
    level, vals = det_axis_pivot()
    if vals is None:
        texts = [u"\u2014", u"\u2014", u"\u2014"]
        color = COLORS["info"]
    else:
        texts = [u"%.2f" % vals[0], u"%.2f" % vals[1], u"%.2f" % vals[2]]
        # \u4e09\u4e2a\u503c\u5168\u4e3a 0\uff08\u8f74\u5fc3\u5df2\u5f52\u96f6\uff09\u2192 \u7eff\uff1b\u53ea\u8981\u6709\u4e00\u4e2a\u975e 0 \u2192 \u7ea2\u3002
        # EPS \u5bb9\u5fcd\u6d6e\u70b9\u8bef\u5dee\uff08\u5982 1e-12 \u89c6\u4f5c 0\uff09\u3002
        all_zero = all(abs(float(v)) < 1e-6 for v in vals)
        color = COLORS["ok"] if all_zero else COLORS["bad"]
    for axis, txt in zip(("x", "y", "z"), texts):
        cmds.textField(AXIS_FIELDS[axis], edit=True, text=txt, backgroundColor=color)


def _run_item_deferred(key, ctx):
    """\u5355\u9879\u68c0\u67e5\u7684\u6267\u884c\u5305\u88c5\uff1a\u8dd1\u5b8c\u5237\u65b0\u754c\u9762\uff0c\u8ba9\u7ed3\u679c\u9010\u9879\u51fa\u73b0\u3002"""
    try:
        _run_item(key, ctx=ctx)
    except Exception:
        pass
    try:
        cmds.refresh()
    except Exception:
        pass


def _schedule_item(key, ctx):
    """\u628a\u5355\u9879\u68c0\u67e5\u6392\u5230\u4e3b\u7ebf\u7a0b\u7a7a\u95f2\u65f6\u6267\u884c\uff08executeDeferred\uff09\u3002

    \u4f53\u9a8c\uff1a\u9010\u9879\u6392\u8fdb\u4e3b\u7ebf\u7a0b\u7a7a\u95f2\u961f\u5217\uff0c\u754c\u9762\u80fd\u7ee7\u7eed\u5237\u65b0\u3001\u7ed3\u679c\u9010\u9879\u51fa\u73b0\uff0c
    \u6267\u884c\u987a\u5e8f\u4e0d\u53d8\uff0ccmds \u8c03\u7528\u4ecd\u7136\u5168\u90e8\u53d1\u751f\u5728\u4e3b\u7ebf\u7a0b\uff08Maya \u7684 cmds \u4e0d\u662f\u7ebf\u7a0b\u5b89\u5168\u7684\uff09\u3002
    \uff08\u6574\u4e2a\u6279\u91cf\u68c0\u67e5\u653e\u5728\u4e00\u4e2a\u540c\u6b65\u5faa\u73af\u91cc\u8dd1\u5b8c\u65f6\uff0c\u6a21\u578b\u4e00\u590d\u6742 Maya \u5c31\u5047\u6b7b\u3001
    \u7a97\u53e3\u4e5f\u6ca1\u54cd\u5e94\u3002\uff09
    """
    try:
        import maya.utils
        maya.utils.executeDeferred(_run_item_deferred, key, ctx)
        return
    except Exception:
        pass
    _run_item_deferred(key, ctx)


def _run_group(want_uv):
    """\u7edf\u4e00\u6279\u91cf\u8c03\u5ea6\uff1awant_uv=True \u53ea\u8dd1 UV \u5206\u7ec4\u9879\uff0cFalse \u8dd1\u5176\u4f59\u9879\u3002

    \u5206\u7ec4\u6765\u6e90\u4e3a ITEMS \u7684 group \u5b57\u6bb5\uff1b\u540c\u4e00\u6279\u5171\u7528\u4e00\u4e2a UV \u4e0a\u4e0b\u6587\u7f13\u5b58\uff08_UvCtx\uff09\uff0c
    UV \u6570\u636e\u53ea\u8bfb\u4e00\u904d\u3002

    """
    ctx = _UvCtx()
    for e in ITEMS:
        if (e[4] == "uv") != want_uv:
            continue
        _schedule_item(e[0], ctx)


def _run_uv():
    """\u53ea\u8dd1 UV \u5206\u533a 7 \u9879\uff081U\u586b\u5145\u7387 / UV\u901a\u9053\u91cf / 3U\u7cbe\u5ea6 / 2U\u53cd\u8f6c / 2U\u6ea2\u51fa / 2U\u91cd\u53e0 / UV\u95f4\u8ddd\uff09\u3002"""
    _run_group(True)


def _run_all():
    """\u68c0\u67e5\u6a21\u578b\uff1a\u6309\u7528\u6237\u8981\u6c42\u4e0d\u542b UV \u9879\uff0c\u8dd1\u6a21\u578b\u7f51\u683c + \u5750\u6807 + \u6750\u8d28 + \u8f74\u663e\u793a\u3002"""
    _run_group(False)


def _clear():
    """\u6e05\u7a7a\u5168\u90e8\u7ed3\u679c\u6846\u3002

    \u7ed3\u679c\u6846\uff08\u542b\u6cd5\u7ebf\u7ed3\u679c\u6846\u3001\u7cfb\u7edf\u5c5e\u6027\u6846\uff09\u4e00\u5e76\u6e05\u7a7a\u3002
    \u9632\u62a4\u9762\u677f\u663e\u793a\u7684\u662f\u72b6\u6001\u800c\u4e0d\u662f\u68c0\u67e5\u7ed3\u679c\uff0c\u8fd9\u91cc\u91cd\u65b0\u56de\u8bfb\u72b6\u6001\u800c\u4e0d\u662f\u62b9\u6210\u7a7a\u767d\u3002

    """
    for key in RESULT_FIELDS:
        cmds.textField(RESULT_FIELDS[key], edit=True, text=u"\u2014", backgroundColor=COLORS["info"])
    for axis in ("x", "y", "z"):
        if axis in AXIS_FIELDS:
            cmds.textField(AXIS_FIELDS[axis], edit=True, text=u"\u2014",
                           backgroundColor=COLORS["info"])
    field = NORMAL_FIELDS.get("result")
    if field and cmds.textField(field, exists=True):
        cmds.textField(field, edit=True, text=u"\u2014", backgroundColor=COLORS["info"])
    _system_result(u"\u2014", "info")
    try:
        _virus_refresh()
    except Exception:
        pass


def _system_result(text, color="info"):
    """\u7cfb\u7edf\u5c5e\u6027\u7ed3\u679c\u6846\u663e\u793a\uff08\u590d\u7528 COLORS \u914d\u8272\uff09\u3002"""
    field = SYSTEM_FIELDS.get("result")
    if field and cmds.textField(field, exists=True):
        cmds.textField(field, edit=True, text=text,
                       backgroundColor=COLORS.get(color, COLORS["info"]))


def _check_units(*_args):
    """\u5355\u4f4d\u68c0\u67e5\uff1a\u8bfb\u53d6 Maya \u5f53\u524d\u7ebf\u6027/\u89d2\u5ea6/\u65f6\u95f4\u5355\u4f4d\u5e76\u663e\u793a\u3002\u5f02\u5e38\u5b89\u5168\uff0c\u4e0d\u6539\u573a\u666f\u3002"""
    try:
        linear = cmds.currentUnit(query=True, linear=True)
        angle = cmds.currentUnit(query=True, angle=True)
        time_u = cmds.currentUnit(query=True, time=True)
        _system_result(u"\u7ebf\u6027:%s \u89d2\u5ea6:%s \u65f6\u95f4:%s" % (linear, angle, time_u), "ok")
    except Exception as exc:
        _system_result(u"\u5355\u4f4d\u68c0\u67e5\u5931\u8d25:%s" % _safe_text(exc)[:24], "bad")


def _check_autosave(*_args):
    """\u81ea\u52a8\u4fdd\u5b58\u68c0\u67e5\uff1a\u8bfb\u53d6 Maya \u81ea\u52a8\u4fdd\u5b58\u662f\u5426\u542f\u7528\u53ca\u95f4\u9694\u79d2\u6570\u3002\u5f02\u5e38\u5b89\u5168\uff0c\u4e0d\u6539\u8bbe\u7f6e\u3002"""
    try:
        enabled = bool(cmds.autoSave(query=True, enable=True))
        interval = cmds.autoSave(query=True, interval=True)
        if enabled:
            _system_result(u"\u81ea\u52a8\u4fdd\u5b58:\u5df2\u542f\u52a8(\u6bcf%s\u79d2)" % interval, "ok")
        else:
            _system_result(u"\u81ea\u52a8\u4fdd\u5b58:\u672a\u542f\u52a8(\u95f4\u9694%s\u79d2)" % interval, "warn")
    except Exception as exc:
        _system_result(u"\u81ea\u52a8\u4fdd\u5b58\u68c0\u67e5\u5931\u8d25:%s" % _safe_text(exc)[:24], "bad")


def _virus_app_dir():
    """\u8fd4\u56de Maya \u7528\u6237\u76ee\u5f55\uff08\u8de8\u7248\u672c\u5168\u5c40 scripts \u6240\u5728\uff09\uff0c\u5931\u8d25\u56de\u9000 ~/Documents/maya\u3002"""
    try:
        app = cmds.internalVar(userAppDir=True)
        if app and os.path.isdir(app):
            return app
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), "Documents", "maya")


def _virus_paths():
    """\u8fd4\u56de (app, scripts, guard, user_setup, sig, log, disabled) \u4e03\u4e2a\u8def\u5f84\u3002"""
    app = _virus_app_dir()
    scripts = os.path.join(app, "scripts")
    return (app, scripts,
            os.path.join(scripts, "MayaVirusGuard.py"),
            os.path.join(scripts, "userSetup.py"),
            os.path.join(scripts, "maya_virus_signatures.txt"),
            os.path.join(scripts, "MayaVirusGuard.log"),
            os.path.join(scripts, "MayaVirusGuard.py.disabled"))


def _virus_src_version(text):
    """\u4ece\u6e90\u7801\u6587\u672c\u91cc\u53d6 VERSION = 'x.y'\uff0c\u53d6\u4e0d\u5230\u8fd4\u56de None\u3002Py2/Py3 \u901a\u7528\u3002"""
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
    """'1.2' -> (1, 2)\uff1b\u65e0\u6cd5\u89e3\u6790\u8fd4\u56de (0,)\u3002"""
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
    """\u6e05\u6389\u53ef\u80fd\u4f18\u5148\u4e8e .py \u52a0\u8f7d\u7684\u65e7 .pyc\uff08Py2 \u540c\u76ee\u5f55 pyc + Py3 __pycache__\uff09\u3002"""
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
    """\u89e3\u7801\u5185\u5d4c\u6e90\u7801\u5199\u51fa\u3002\u5df2\u5b58\u5728\u66f4\u65b0\u7248\u672c\u65f6\u4e0d\u8986\u76d6\uff08\u9632\u964d\u7ea7\uff09\u3002
    \u8fd4\u56de (bytes, action, old_ver, new_ver)\uff0caction = written / newer\u3002"""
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
    """\u7b7e\u540d\u6e05\u5355\u4e0d\u5b58\u5728\u65f6\u5199\u9ed8\u8ba4\u6a21\u677f\uff1b\u5df2\u5b58\u5728\u4e0d\u8986\u76d6\uff08\u4fdd\u7559\u7528\u6237\u8ffd\u52a0\uff09\u3002"""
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
    """\u8fd4\u56de\u8981\u5199\u8fdb userSetup.py \u7684\u5f15\u5bfc\u5757\uff08\u7eaf\u6587\u672c\uff0c\u8fd0\u884c\u65f6\u6784\u9020\uff0c\u907f\u514d\u6e90\u7801\u5185\u4e09\u5f15\u53f7\uff09\u3002"""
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
    """userSetup.py \u91cc\u662f\u5426\u5b58\u5728\u3010\u672a\u6ce8\u91ca\u7684\u3011import MayaVirusGuard\u3002
    \u53ea\u770b\u662f\u5426\u51fa\u73b0\u5173\u952e\u5b57\u4f1a\u88ab\u6ce8\u91ca\u884c\u9a97\u8fc7\uff0c\u8fd9\u91cc\u9010\u884c\u8df3\u8fc7 # \u5f00\u5934\u7684\u884c\u3002"""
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
    """\u4ece userSetup \u7684\u5b57\u8282\u5185\u5bb9\u91cc\u5220\u6389\u6211\u4eec\u7684\u5f15\u5bfc\u5757\uff0c\u8fd4\u56de\u5269\u4f59\u5b57\u8282\uff08\u4e0d\u5199\u76d8\uff09\u3002"""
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
    """\u5f15\u5bfc\u5757\u524d\u7f6e\uff1acoding \u58f0\u660e\u4e4b\u540e\u3001\u7528\u6237\u4ee3\u7801\u4e4b\u524d\u3002"""
    if not boot.endswith(b"\n"):
        boot = boot + b"\n"
    if not raw:
        return boot
    lines = raw.split(b"\n")
    if lines and lines[0].strip().startswith(b"# -*- coding"):
        return lines[0] + b"\n" + boot + b"\n".join(lines[1:])
    return boot + raw


def _virus_boot_is_first(raw):
    """\u5f15\u5bfc\u662f\u5426\u5df2\u5728\u6700\u524d\u9762\uff08\u53ea\u5141\u8bb8 coding \u58f0\u660e/\u6ce8\u91ca/\u7a7a\u767d\u5728\u5b83\u4e4b\u524d\uff09\u3002"""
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
    """\u6539\u5199 userSetup.py \u524d\u5148\u7559\u4e00\u4efd .bak\uff08\u53ea\u4fdd\u7559\u6700\u8fd1\u4e00\u6b21\uff09\u3002\u8fd4\u56de\u5907\u4efd\u8def\u5f84\u6216 None\u3002

    userSetup.py \u662f\u7528\u6237\u7684\u5168\u5c40\u542f\u52a8\u811a\u672c\uff0c_virus_strip_bootstrap \u53c8\u662f\u6309\u884c\u7684\u542f\u53d1\u5f0f
    \u5220\u9664\uff0c\u8bef\u4f24\u65f6\u6ca1\u6709\u9000\u8def\uff0c\u6240\u4ee5\u5148\u7559\u5907\u4efd\u3002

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
    """\u786e\u4fdd\u5f15\u5bfc\u4f4d\u4e8e userSetup.py \u6700\u524d\u9762\uff08coding \u4e4b\u540e\u3001\u7528\u6237\u4ee3\u7801\u4e4b\u524d\uff09\u3002
    \u75c5\u6bd2\u5e38\u628a\u81ea\u8eab\u4ee3\u7801\u5199\u5728 userSetup \u524d\u90e8\uff1b\u5f15\u5bfc\u653e\u672b\u5c3e\u4f1a\u8ba9\u75c5\u6bd2\u5148\u6267\u884c\uff0c\u75ab\u82d7\u6c38\u8fdc\u6162\u534a\u62cd\u3002
    \u5df2\u6709\u5f15\u5bfc\u4f46\u4f4d\u7f6e\u9760\u540e\u65f6\u81ea\u52a8\u524d\u79fb\u3002\u8fd4\u56de added / moved / exists / created\u3002"""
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
    """\u4ece userSetup.py \u79fb\u9664\u5f15\u5bfc\u5757\uff0c\u4fdd\u7559\u5176\u4ed6\u5185\u5bb9\u3002\u8fd4\u56de\u662f\u5426\u6539\u52a8\u3002"""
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
    """\u5f53\u524d\u4f1a\u8bdd\u662f\u5426\u5df2 install\u3002"""
    g = sys.modules.get("MayaVirusGuard")
    return bool(g and getattr(g, "_installed", False))


def _virus_status():
    """\u7efc\u5408\u68c0\u6d4b\u9632\u62a4\u72b6\u6001\uff0c\u8fd4\u56de (installed, text, color, state)\u3002
    state: none / disabled / partial / ready / active
    """
    try:
        app, scripts, guard, user_setup, sig, log, disabled = _virus_paths()
    except Exception:
        return False, u"\u72b6\u6001\u8bfb\u53d6\u5931\u8d25", "warn", "none"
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
            return True, u"\u5df2\u63a5\u79cd%s \u00b7 \u672c\u4f1a\u8bdd\u514d\u75ab\u4e2d" % vs, "ok", "active"
        return True, u"\u5df2\u63a5\u79cd%s \u00b7 \u91cd\u542fMaya\u540e\u751f\u6548" % vs, "ok", "ready"
    if quarantined and not src:
        return False, u"\u5df2\u9694\u79bb \u00b7 \u70b9\u6ce8\u5c04\u75ab\u82d7\u53ef\u6062\u590d", "warn", "disabled"
    if src or boot:
        return False, u"\u63a5\u79cd\u4e0d\u5b8c\u6574(\u6e90\u7801%s/\u5f15\u5bfc%s)" % (
            u"\u5728" if src else u"\u7f3a", u"\u5728" if boot else u"\u7f3a"), "warn", "partial"
    return False, u"\u672a\u63a5\u79cd \u00b7 \u65e0\u9632\u62a4", "info", "none"


def _virus_refresh(keep_text=False):
    """\u5237\u65b0\u6ce8\u5c04\u6309\u94ae\u6587\u5b57/\u914d\u8272\u4e0e\u72b6\u6001\u6846\u3002keep_text=True \u65f6\u53ea\u5237\u6309\u94ae\uff0c\u4fdd\u7559\u9a8c\u6536\u62a5\u544a\u3002"""
    installed, status, color, state = _virus_status()
    btn = VIRUS_FIELDS.get("install_btn")
    if btn:
        try:
            cmds.button(btn, edit=True,
                        label=u"\u6ce8\u5c04\u75ab\u82d7",  # \u72b6\u6001\u5728\u7eff\u6846+\u6309\u94ae\u5e95\u8272\u663e\u793a\uff0c\u6309\u94ae\u6587\u5b57\u4e0d\u5e26"\u00b7\u5df2\u63a5\u79cd"\uff08\u957f\u6587\u5b57\u6491\u5bbd\u7a97\u53e3\uff09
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
    """\u53d6\u7279\u5f81\u96c6\u5408\uff1a\u4f18\u5148\u7528\u5df2\u52a0\u8f7d Guard\uff08\u542b\u5916\u7f6e\u6e05\u5355\uff09\uff0c\u5426\u5219\u7528\u5185\u7f6e\u955c\u50cf\u3002

    \u5171\u4e94\u7ec4 \u2014\u2014 \u8282\u70b9\u540d / \u7279\u5f81\u4e32 / \u6587\u4ef6\u540d / \u6a21\u5f0f\u8bcd / \u5f3a\u7279\u5f81\u3002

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
    """\u53ea\u8bfb\u626b\u63cf\u5f53\u524d\u573a\u666f\u91cc\u7684\u6076\u610f / \u53ef\u7591\u811a\u672c\u8282\u70b9\uff08\u4e0d\u6539\u573a\u666f\u3001\u4e0d\u5199\u76d8\uff09\u3002

    \u8fd4\u56de (\u6076\u610f, \u53ef\u7591) \u4e24\u4e2a\u5217\u8868\u3002
      \u6076\u610f\uff1a\u8282\u70b9\u540d\u7cbe\u786e\u547d\u4e2d\u9ed1\u540d\u5355\uff0c\u6216\u5185\u5d4c\u4ee3\u7801\u547d\u4e2d\u7279\u5f81\u4e32 -> \u4f1a\u88ab\u81ea\u52a8\u6e05\u9664\u3002
      \u53ef\u7591\uff1a\u8282\u70b9\u540d\u547d\u4e2d\u6a21\u5f0f\u8bcd\uff08virus/malware/trojan/...\uff09-> \u53ea\u63d0\u793a\u4e0d\u5220\u9664\uff0c
            \u907f\u514d\u8bef\u4f24\u7528\u6237\u81ea\u5df1\u5199\u7684\u540c\u540d\u8282\u70b9\u3002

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
    """\u6ce8\u5c04\u75ab\u82d7\uff1a\u5199\u6e90\u7801 + \u7b7e\u540d\u6e05\u5355 + userSetup \u5f15\u5bfc + \u672c\u4f1a\u8bdd install() + \u9a8c\u6536\u3002"""
    try:
        app, scripts, guard, user_setup, sig, log, disabled = _virus_paths()
        # \u540c\u7248\u672c\u4e14\u672c\u4f1a\u8bdd\u5df2\u751f\u6548\u3001\u5f15\u5bfc\u5df2\u524d\u7f6e\u65f6\uff0c\u4e0d\u91cd\u590d\u5378\u8f7d/\u5b89\u88c5
        # \uff08\u907f\u514d\u56de\u8c03\u51fa\u73b0\u7a7a\u7a97\uff0c\u4e5f\u907f\u514d Script Editor \u5237 uninstall/loaded\uff09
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
                    u"\u5df2\u63a5\u79cd v%s \u00b7 \u672c\u4f1a\u8bdd\u514d\u75ab\u4e2d\uff0c\u65e0\u9700\u91cd\u590d\u6ce8\u5c04" % _safe_text(cur), "ok")
                _virus_refresh(keep_text=True)
                return
        except Exception:
            pass
        if not os.path.isdir(scripts):
            os.makedirs(scripts)

        n, action, old_ver, new_ver = _virus_write_guard(guard)
        if action == "newer":
            _virus_set_result(
                u"\u672c\u673a\u5df2\u6709\u66f4\u65b0\u7248 v%s\uff0c\u672c\u6b21\u672a\u8986\u76d6\n\u5982\u9700\u5f3a\u5236\u6539\u4e3a v%s \u8bf7\u5148\u5378\u8f7d\u518d\u6ce8\u5c04" % (
                    _safe_text(old_ver), _safe_text(new_ver)), "warn")
            _virus_refresh(keep_text=True)
            return

        sig_state = _virus_write_sig(sig)
        boot_state = _virus_ensure_bootstrap(user_setup)
        # \u5378\u8f7d\u6b8b\u7559\u7684 .disabled \u6e05\u6389\uff0c\u907f\u514d\u72b6\u6001\u6b67\u4e49
        try:
            if os.path.isfile(disabled):
                os.remove(disabled)
        except Exception:
            pass

        # \u672c\u4f1a\u8bdd\u7acb\u5373\u52a0\u8f7d + \u9a8c\u6536
        cbs, suspects, purged, note = 0, 0, 0, u"\u672c\u6b21\u4f1a\u8bdd\u514d\u75ab\u4e2d"
        try:
            if scripts not in sys.path:
                sys.path.insert(0, scripts)
            # \u4f1a\u8bdd\u91cc\u5df2\u6709\u5176\u5b83\u7248\u672c\u65f6\u5148\u6458\u56de\u8c03\u518d\u91cd\u65b0\u52a0\u8f7d\uff0c\u907f\u514d\u91cd\u590d\u6ce8\u518c
            old = sys.modules.pop("MayaVirusGuard", None)
            # \u5df2\u5378\u8f7d\u7684\u6b8b\u7559\u6a21\u5757\u4e0d\u8c03 uninstall\uff0c\u907f\u514d\u591a\u6253\u4e00\u884c\u65e0\u610f\u4e49\u65e5\u5fd7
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
                note = u"\u672c\u4f1a\u8bdd\u52a0\u8f7d\u5931\u8d25(\u91cd\u542f\u540e\u751f\u6548)"
        except Exception as e:
            note = u"\u672c\u4f1a\u8bdd\u52a0\u8f7d\u5931\u8d25(\u91cd\u542f\u540e\u751f\u6548: %s)" % _safe_text(e)[:32]

        msg = u"\u5df2\u63a5\u79cd v%s (%d\u5b57\u8282 \u00b7 \u6e05\u5355%s)\n\u56de\u8c03 %d/3 \u00b7 \u573a\u666f\u53ef\u7591 %d \u00b7 %s" % (
            _safe_text(new_ver) or u"?", n, sig_state, cbs, suspects, note)
        msg += u"\n\u6e90\u7801\u5df2\u660e\u6587\u5199\u51fa: %s" % guard
        if os.path.isfile(user_setup + ".bak"):
            msg += u"\n\u539f userSetup.py \u5df2\u5907\u4efd: %s.bak" % user_setup
        if purged:
            msg += u"\n\u5df2\u6e05 %d \u4e2a\u6076\u610f\u8282\u70b9\uff0c\u5efa\u8bae\u91cd\u542fMaya\u91cd\u5f00\u6587\u4ef6" % purged
        _virus_set_result(msg, "ok")
        _virus_refresh(keep_text=True)
    except Exception as e:
        _virus_set_result(u"\u6ce8\u5c04\u5931\u8d25: %s" % _safe_text(e)[:60], "bad")
        _virus_refresh(keep_text=True)


def _virus_uninstall(*_args):
    """\u5378\u8f7d\u9632\u62a4\uff1a\u505c\u56de\u8c03 + \u79fb\u9664\u5f15\u5bfc + \u6e90\u7801\u6539\u540d\u9694\u79bb\uff08\u4fdd\u7559\u53ef\u6062\u590d\uff09+ \u6e05 pyc\u3002"""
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
            u"\u5df2\u5378\u8f7d(\u5f15\u5bfc%s \u00b7 \u6e90\u7801%s \u00b7 \u6e05\u7f13\u5b58%d)\n\u5df2\u9694\u79bb\uff0c\u968f\u65f6\u53ef\u518d\u6ce8\u5c04\u6062\u590d" % (
                u"\u79fb\u9664" if changed else u"\u672c\u65e0",
                u"\u9694\u79bb" if renamed else u"\u672c\u65e0", n_pyc), "warn")
        _virus_refresh(keep_text=True)
    except Exception as e:
        _virus_set_result(u"\u5378\u8f7d\u5931\u8d25: %s" % _safe_text(e)[:60], "bad")
        _virus_refresh(keep_text=True)


def _virus_scan(*_args):
    """\u4ec5\u4f53\u68c0\uff1a\u53ea\u8bfb\u626b\u63cf\u573a\u666f\u4e0e\u672c\u673a\u811a\u672c\uff0c\u4e00\u4e2a\u6587\u4ef6\u90fd\u4e0d\u5199\uff08\u4fbf\u643a\u573a\u666f\u3001\u770b\u522b\u4eba\u673a\u5668\u7528\uff09\u3002"""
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
            # userSetup.py \u53ea\u7528\u5f3a\u7279\u5f81\u5224\u5b9a\uff0c\u522b\u62ff\u901a\u7528\u8bcd\u53bb\u626b\u7528\u6237\u81ea\u5df1\u7684\u521d\u59cb\u5316\u811a\u672c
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
            scene_txt = u"%d\u4e2a\u6076\u610f %s" % (
                len(bad_nodes), u", ".join([_safe_text(x) for x in bad_nodes[:3]]))
        elif suspect_nodes:
            scene_txt = u"\u65e0\u6076\u610f\u8282\u70b9"
        else:
            scene_txt = u"\u65e0\u6076\u610f\u8282\u70b9"
        lines = [
            u"\u4f53\u68c0: %s" % (u"\u5e72\u51c0" if score == 0 else u"\u53d1\u73b0 %d \u9879\u98ce\u9669" % score),
            u"\u9632\u62a4: %s" % status,
            u"\u573a\u666f: %s" % scene_txt,
            u"userSetup: %s" % (u"\u5e72\u51c0" if not setup_bad else u"\u88ab\u611f\u67d3(%s)" % u",".join(setup_bad[:2])),
            u"scripts\u6b8b\u7559: %s" % (u"\u65e0" if not leftovers else u", ".join(leftovers[:3])),
        ]
        if suspect_nodes:
            lines.append(u"\u53ef\u7591\u8282\u70b9(\u53ea\u63d0\u793a\u4e0d\u5220\u9664): %d\u4e2a %s" % (
                len(suspect_nodes),
                u", ".join([_safe_text(x) for x in suspect_nodes[:3]])))
        if bad_nodes:
            lines.append(u"\u63d0\u793a: \u5148\u70b9\u6ce8\u5c04\u75ab\u82d7\u6e05\u573a\uff0c\u518d\u91cd\u542fMaya\u91cd\u5f00\u6587\u4ef6")
        _virus_set_result(u"\n".join(lines), "bad" if score else "ok")
    except Exception as e:
        _virus_set_result(u"\u4f53\u68c0\u5931\u8d25: %s" % _safe_text(e)[:60], "bad")


def _virus_emergency():
    """\u62d6\u5165\u5373\u4f53\u68c0\uff08\u53ea\u8bfb\uff0c\u4e0d\u6539\u573a\u666f\uff09\u3002

    \u8fd9\u4e00\u6b65\u53ea\u505a\u53ea\u8bfb\u626b\u63cf\u5e76\u63d0\u793a\uff0c\u78c1\u76d8\u914d\u7f6e\u4e00\u6982\u4e0d\u52a8\u3002
    \u771f\u6b63\u6e05\u9664\u5fc5\u987b\u7531\u7528\u6237\u70b9\u300c\u6ce8\u5c04\u75ab\u82d7\u300d\u89e6\u53d1\uff08\u90a3\u91cc\u624d\u8c03\u7528 purge / delete\uff09\u2014\u2014
    \u62d6\u4e00\u4e0b\u6587\u4ef6\u5c31\u5220\u573a\u666f\u91cc\u7684\u8282\u70b9\u5c5e\u4e8e\u7834\u574f\u6027\u9ed8\u8ba4\u884c\u4e3a\uff0c\u4e0d\u80fd\u90a3\u6837\u505a\u3002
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
            # \u540c B7\uff0cuserSetup.py \u53ea\u8ba4\u5f3a\u7279\u5f81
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
        lines.append(u"\u6ce8\u610f: \u573a\u666f\u4e2d\u53d1\u73b0 %d \u4e2a\u6076\u610f\u8282\u70b9\uff08\u672c\u6b21\u672a\u5220\u9664\uff09" % len(suspects))
        lines.append(u"\u8282\u70b9: %s" % u", ".join([_safe_text(x) for x in suspects[:3]]))
    if suspect_nodes:
        lines.append(u"\u53ef\u7591\u8282\u70b9 %d \u4e2a\uff08\u53ea\u63d0\u793a\u4e0d\u5220\u9664\uff09: %s" % (
            len(suspect_nodes),
            u", ".join([_safe_text(x) for x in suspect_nodes[:3]])))
    if setup_bad:
        lines.append(u"\u6ce8\u610f: userSetup.py \u542b\u75c5\u6bd2\u7279\u5f81\uff08\u672c\u6b21\u672a\u4fee\u6539\uff09")
    lines.append(u"\u8bf7\u5c55\u5f00\u53f3\u4fa7\u300c\u75c5\u6bd2\u9632\u62a4\u300d\u70b9\u300c\u6ce8\u5c04\u75ab\u82d7\u300d\u6e05\u7406\uff0c"
                 u"\u5e76\u91cd\u542f Maya \u540e\u91cd\u5f00\u6587\u4ef6")
    msg = u"\n".join(lines)
    _virus_set_result(msg, "bad")
    try:
        cmds.warning(msg)
    except Exception:
        pass

# ---- \u4e13\u4e1a\u4f18\u5316\uff1aMaya polyReduce \u5c01\u88c5\uff08\u4fdd\u7559\u5386\u53f2\u3001\u53ef\u64a4\u9500\uff09----
OPT_DEFAULTS = {
    "level_mode": 0,        # 0=\u6309\u767e\u5206\u6bd4 1=\u6309\u9876\u70b9\u6570
    "percent": 100.0,
    "vertex_count": 0,
    "border_mode": 1,       # 0=\u538b\u7f29 1=\u4fdd\u62a4 2=\u6392\u9664
    "keep_mat": True,       # \u5b98\u65b9\u9ed8\u8ba4 on
    "keep_tex": False,      # \u5b98\u65b9\u9ed8\u8ba4 off
    "uv_weight": 0.5,       # keepMapBorderWeight\uff0c\u5b98\u65b9\u9ed8\u8ba4 0.5
    "keep_vcolor": False,
    "color_weight": 0.5,    # keepColorBorderWeight\uff0c\u5b98\u65b9\u9ed8\u8ba4 0.5
    "keep_normal": False,   # \u5b98\u65b9\u9ed8\u8ba4 off
    "normal_mode": 1,       # 0=\u538b\u7f29 1=\u4fdd\u62a4 2=\u6392\u9664
    "normal_weight": 0.5,   # keepHardEdgeWeight / keepCreaseEdgeWeight
    "merge_vert": False,
    "merge_vert_tol": 0.0,  # \u7269\u4f53\u7a7a\u95f4\u5305\u56f4\u76d2\u6700\u5927\u8fb9\u7684\u767e\u5206\u6bd4
    "merge_face": False,
    "merge_face_tol": 0.0,  # \u5ea6
    "symmetry": 0,          # 0=\u65e0 1=XY 2=YZ 3=XZ
    "sym_tol": 0.01,        # \u5b98\u65b9\u9ed8\u8ba4 0.01\uff08\u7269\u4f53\u7a7a\u95f4\u8ddd\u79bb\uff09
    "prevent_flip": True,   # preserveTopology\uff1a\u4fdd\u6301\u6d41\u5f62\u62d3\u6251
    "sharpness": 0.0,       # \u7ec6\u8282\u9510\u5ea6\uff0c\u5b98\u65b9\u9ed8\u8ba4 0
    "favor_compact": True,  # \u6536\u85cf\u7cbe\u7b80\u9762\uff1akeepQuadsWeight=1.0 \u8d70\u56db\u8fb9\u5f62\u4e13\u7528\u7cbe\u7b80
    "lock_vertex": False,   # \u9501\u5b9a\u9876\u70b9\u4f4d\u7f6e\uff1a\u9501\u5b9a\u9876\u70b9\u6240\u5728\u7684\u9762\u4e0d\u53c2\u4e0e\u7cbe\u7b80
}


def _opt_mesh_stats(meshes, triangles=False):
    """\u7edf\u8ba1\u7f51\u683c\u9876\u70b9\u6570/\u9762\u6570\uff0c\u53ea\u8bfb\u3002

    triangles=True \u65f6\u9762\u6570\u6309\u4e09\u89d2\u9762\u7b97\uff1a\u6536\u85cf\u7cbe\u7b80\u9762\u8f93\u51fa\u7684\u662f\u56db\u8fb9\u5f62\u9762\uff0c
    \u6309\u4e09\u89d2\u9762\u7edf\u8ba1\u624d\u80fd\u548c\u300c\u524d\u300d\u4fdd\u6301\u540c\u4e00\u53e3\u5f84\u3002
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
    """\u4e00\u6b21\u7edf\u8ba1\u9876\u70b9\u6570\u3001\u771f\u5b9e\u9762\u6570\u4e0e\u4e09\u89d2\u9762\u6570\uff08\u53ea\u8bfb\uff09\u3002"""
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
    """\u53d6 radio \u7ec4\u5f53\u524d\u9009\u4e2d\u7684\u5e8f\u53f7\uff1b\u67e5\u4e0d\u5230\u5c31\u7528 default\u3002

    \u76f4\u63a5\u67e5\u5404 radioButton \u81ea\u8eab\u7684 select \u72b6\u6001\uff0c\u4e0d\u6bd4\u5bf9 radioCollection \u7684\u8fd4\u56de\u503c
    \u2014\u2014\u540e\u8005\u662f\u5168\u8def\u5f84\u540d\uff0c\u4e0e\u521b\u5efa\u65f6\u5b58\u7684\u77ed\u540d\u672a\u5fc5\u76f8\u7b49\uff0c\u4f1a\u628a\u5224\u65ad\u641e\u53cd\u3002
    """
    for i, b in enumerate(OPT_FIELDS.get(btn_key) or []):
        try:
            if cmds.radioButton(b, query=True, select=True):
                return i
        except Exception:
            continue
    return default


def _opt_read_ui():
    """\u4ece\u4e13\u4e1a\u4f18\u5316\u9762\u677f\u8bfb\u53d6\u5f53\u524d\u53c2\u6570\uff0c\u7f3a\u7701\u56de\u843d\u5230 OPT_DEFAULTS\u3002"""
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


# \u4f18\u5316\u7ea7\u522b\u6a21\u5f0f\uff1a0=\u9876\u70b9%\uff0c1=\u9876\u70b9\u6570\u3002\u6ca1\u6709 radio\uff0c\u6539\u54ea\u4e2a\u6846\u5c31\u4ee5\u54ea\u4e2a\u4e3a\u51c6\uff08Max \u884c\u4e3a\uff09\u3002
_OPT_LEVEL_MODE = [0]


def _opt_level_mode():
    """\u5f53\u524d\u4f18\u5316\u7ea7\u522b\u6a21\u5f0f\uff1a0=\u9876\u70b9%\uff0c1=\u9876\u70b9\u6570\u3002

    \u5e03\u5c40\u91c7\u7528 Max \u90a3\u79cd\u300c\u8f93\u5165\u6846 + \u6807\u7b7e\u300d\u4e24\u884c\u3001\u53bb\u6389 radio\uff0c\u6a21\u5f0f\u7531\u6700\u540e\u4e00\u6b21
    \u7f16\u8f91\u7684\u6846\u51b3\u5b9a\uff1a\u6539\u9876\u70b9%\u6846 \u2192 0\uff0c\u6539\u9876\u70b9\u6570\u6846 \u2192 1\u3002\u4e24\u4e2a\u6846\u90fd\u5e38\u9a7b\u53ef\u7f16\u8f91\uff0c
    \u4e0d\u4f1a\u6709 radio \u9009\u4e2d\u6001\u4e0e\u8f93\u5165\u6846\u542f\u7528\u6001\u9519\u4f4d\u7684\u53ef\u80fd\u3002
    """
    return _OPT_LEVEL_MODE[0]


def _opt_clamp01(v):
    """\u628a\u6570\u503c\u5939\u5230 0..1\uff08\u6743\u91cd\u7c7b\u53c2\u6570\u7684\u7edf\u4e00\u5165\u53e3\uff09\u3002"""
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
    """\u628a\u9762\u677f\u53c2\u6570\u7ffb\u8bd1\u6210 polyReduce \u53c2\u6570\uff0c\u53e3\u5f84\u6309 Autodesk \u5b98\u65b9 polyReduce \u6587\u6863\u3002

    \u5de5\u5177\u56fa\u5b9a\u7528 version=1\uff08Softimage \u65b0\u7b97\u6cd5\uff09\uff1a\u53ea\u6709\u65b0\u7b97\u6cd5\u4e0b termination /
    vertexCount / keep*Weight / preserveTopology / sharpness / \u5bf9\u79f0 \u624d\u53c2\u4e0e\u8ba1\u7b97\uff1b
    \u65e7\u7b97\u6cd5\u4e13\u5c5e\u53c2\u6570\uff08compactness\u3001uvWeights\u3001colorWeights\u3001keepOriginalVertices\u3001
    border\u3001line\u3001detail\uff09\u4e00\u5f8b\u4e0d\u4e0b\u53d1\u3002

    \u6240\u6709\u5f00\u5173\u90fd\u5199\u6210\u663e\u5f0f\u503c\uff08\u542b False\uff09\uff1a\u8282\u70b9\u662f\u590d\u7528\u7684\uff0c\u53ea\u5728\u52fe\u9009\u65f6\u624d\u4e0b\u53d1\u53c2\u6570\u7684\u8bdd\uff0c
    \u7528\u6237\u53d6\u6d88\u52fe\u9009\u540e\u8282\u70b9\u4ecd\u7559\u7740\u65e7\u503c\uff0c\u5f00\u5173\u5c31\u518d\u4e5f\u5173\u4e0d\u6389\u3002
    """
    kw = {"constructionHistory": True, "replaceOriginal": True, "version": 1}

    # \u4f18\u5316\u7ea7\u522b\uff1a\u767e\u5206\u6bd4=\u4fdd\u7559\u6bd4\u4f8b\uff08\u6362\u7b97\u6210 Maya \u7684\u5220\u9664\u6bd4\u4f8b\uff09\uff1b\u9876\u70b9\u6570=\u4fdd\u7559\u9876\u70b9\u6570\u3002
    if p.get("level_mode") == 1 and int(p.get("vertex_count", 0)) > 0:
        kw["termination"] = 1
        kw["vertexCount"] = int(p["vertex_count"])
    else:
        kw["termination"] = 0
        keep = max(0.0, min(100.0, float(p.get("percent", 100.0))))
        kw["percentage"] = 100.0 - keep

    # \u8fb9\u754c\u4e09\u6863\uff08\u5b98\u65b9 Feature Preservation \u7684\u8fb9\u754c\u9879\uff09\uff1a
    #   \u538b\u7f29 Crunch  = \u4e0d\u4fdd\u7559\u8fb9\u754c \u2192 keepBorder=False
    #   \u4fdd\u62a4 Protect = \u5c3d\u91cf\u4fdd\u7559 \u2192 keepBorder=True + \u6743\u91cd 0.5\uff08\u5b98\u65b9\u9ed8\u8ba4\uff09
    #   \u6392\u9664 Exclude = \u5b8c\u5168\u4fdd\u7559\u8fb9\u754c\u9876\u70b9 \u2192 keepBorder=True + \u6743\u91cd 1.0
    bm = int(p.get("border_mode", 1))
    kw["keepBorder"] = bool(bm > 0)
    kw["keepBorderWeight"] = 1.0 if bm == 2 else 0.5

    # \u6750\u8d28 / UV / \u9876\u70b9\u989c\u8272\uff1a\u52fe\u9009=\u4fdd\u7559\u8be5\u7c7b\u8fb9\u754c\uff0c\u6743\u91cd\u5355\u72ec\u7ed9\uff080..1\uff09\u3002
    kw["keepFaceGroupBorder"] = bool(p.get("keep_mat"))
    kw["keepFaceGroupBorderWeight"] = 1.0
    kw["keepMapBorder"] = bool(p.get("keep_tex"))
    kw["keepMapBorderWeight"] = _opt_clamp01(p.get("uv_weight", 0.5))
    kw["keepColorBorder"] = bool(p.get("keep_vcolor"))
    kw["keepColorBorderWeight"] = _opt_clamp01(p.get("color_weight", 0.5))

    # \u6cd5\u7ebf\uff1aMaya \u4fdd\u62a4\u7684\u662f\u7f51\u683c\u91cc\u5df2\u6807\u4e3a\u786c\u8fb9/\u6298\u75d5\u7684\u8fb9\uff0c\u6ca1\u6709\u89d2\u5ea6\u9608\u503c\u53c2\u6570\u3002
    #   \u538b\u7f29\u6cd5\u7ebf = \u4e0d\u4fdd\u62a4\u786c\u8fb9/\u6298\u75d5
    #   \u4fdd\u62a4\u6cd5\u7ebf = \u6309\u6743\u91cd\u4fdd\u62a4
    #   \u6392\u9664\u6cd5\u7ebf = \u6743\u91cd 1.0\uff0c\u5b8c\u5168\u9489\u4f4f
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

    # \u9ad8\u7ea7\u9009\u9879\uff1a\u9632\u6b62\u7ffb\u8f6c=preserveTopology\uff08\u4fdd\u6301\u6d41\u5f62\u62d3\u6251\u3001\u522b\u8ba9\u7834\u6d1e\u88ab\u5c01\uff09\uff1b
    # \u7ec6\u8282\u9510\u5ea6=sharpness\uff08\u65b0\u7b97\u6cd5\u4e0b\u5c0f\u7ec6\u8282\u7684\u4fdd\u7559\u529b\u5ea6\uff09\uff1b
    # \u6536\u85cf\u7cbe\u7b80\u9762=keepQuadsWeight\u2014\u2014\u5b98\u65b9\u7f6e 1.0 \u65f6\u542f\u7528\u56db\u8fb9\u5f62\u4e13\u7528\u7cbe\u7b80\u7b97\u6cd5\uff0c
    # \u8f93\u51fa\u4ee5\u89c4\u6574\u56db\u8fb9\u5f62\u9762\u4e3a\u4e3b\uff1b\u5b98\u65b9\u540c\u65f6\u8bf4\u660e\u8be5\u7b97\u6cd5\u4f1a\u5ffd\u7565\u5bf9\u79f0\u8bbe\u7f6e\u3002
    kw["preserveTopology"] = bool(p.get("prevent_flip", True))
    kw["sharpness"] = _opt_clamp01(p.get("sharpness", 0.0))
    kw["keepQuadsWeight"] = 1.0 if p.get("favor_compact") else 0.0

    # \u5bf9\u79f0\uff1a\u547d\u4ee4\u5c42\u7528\u5b98\u65b9 flag\uff08useVirtualSymmetry / symmetryPlaneX/Y/Z/W /
    # symmetryTolerance\uff09\uff0c\u8282\u70b9\u5c42\u7531 _opt_apply_node_extras \u518d\u5199\u4e00\u904d\uff0c
    # \u8fd9\u6837\u4e0d\u91cd\u5efa\u8282\u70b9\u4e5f\u80fd\u6539\u5bf9\u79f0\u8bbe\u7f6e\u3002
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

    # \u7f13\u5b58\u4e2d\u95f4\u7cbe\u7b80\u7ed3\u679c\uff1a\u5b98\u65b9\u6587\u6863\u5199\u660e\u65b0\u7b97\u6cd5\uff08version=1\uff09\u4e0b\u63a8\u8350\u5f00\u542f\uff0c
    # \u53cd\u590d\u8c03\u53c2\u65f6\u7701\u6389\u91cd\u7b97\uff0c\u4ee3\u4ef7\u662f\u591a\u5360\u5185\u5b58\u3002
    # \u522b\u548c\u53e6\u4e00\u4e2a caching \u5f00\u5173\u6df7\uff1acaching \u662f\u300c\u6240\u6709\u5c5e\u6027\u90fd\u4e0d\u91cd\u7b97\u300d\uff0c
    # \u8f93\u5165\u53d8\u4e86\u8fd8\u6cbf\u7528\u65e7\u7ed3\u679c\uff1b\u5de5\u5177\u4e0d\u5199\u5b83\u3002
    kw["cachingReduce"] = True
    return kw

# ---- \u57fa\u7ebf\uff08\u975e\u7834\u574f\u6027\u53cd\u590d\u4f18\u5316\uff09----
# \u5bf9\u9f50 Max ProOptimizer\uff1a\u70b9\u300c\u8ba1\u7b97\u300d= \u521d\u59cb\u5316\u4e00\u6761\u300c\u4e09\u89d2\u5316 \u2192 polyReduce\u300d\u5386\u53f2\u94fe\uff0c
# \u4e4b\u540e\u6bcf\u6b21\u6539\u53c2\u6570\u53ea\u6539\u8fd9\u6761\u94fe\u4e0a polyReduce \u8282\u70b9\u7684\u5c5e\u6027\uff0c\u6c38\u8fdc\u4ece\u539f\u59cb\u7f51\u683c\u91cd\u7b97\uff0c
# \u6240\u4ee5\u80fd\u53cd\u590d\u6765\u56de\u8c03\u767e\u5206\u6bd4/\u9876\u70b9\u6570\u800c\u4e0d\u7d2f\u79ef\u7834\u574f\u3002\u584c\u9677\uff08\u5220\u9664\u5386\u53f2\uff09\u624d\u56fa\u5316\u6210\u771f\u5b9e\u7f51\u683c\u3002
# \u8282\u70b9\u4e0a\u6253\u81ea\u5b9a\u4e49\u5c5e\u6027 mmcOptBase \u4f5c\u6807\u8bb0\uff0ccontext/\u91cd\u65b0\u62d6\u5165\u540e\u4ecd\u80fd\u9760\u626b\u63cf\u5386\u53f2\u627e\u56de\u3002
_OPT_BASE_ATTR = "mmcOptBase"          # \u6253\u5728 polyReduce \u8282\u70b9\u4e0a\u7684\u57fa\u7ebf\u6807\u8bb0
_OPT_TRI_ATTR = "mmcOptTri"            # \u6253\u5728 polyTriangulate \u8282\u70b9\u4e0a\u7684\u6807\u8bb0
_OPT_MERGE_ATTR = "mmcOptMerge"        # \u6253\u5728\u5408\u5e76\u9876\u70b9/\u5408\u9762\u8282\u70b9\u4e0a\u7684\u6807\u8bb0\uff08\u8fd8\u539f\u65f6\u4e00\u8d77\u5220\uff09
_OPT_MERGE_ANGLE = "mmcOptMergeAngle"  # \u5408\u9762\u7528\u7684\u5939\u89d2\u9608\u503c\uff08double\uff09
_OPT_MERGE_ON = "mmcOptMergeOn"        # \u5408\u9762\u5f00\u5173\u72b6\u6001\uff08bool\uff09
_OPT_COMPACT_ATTR = "mmcOptCompact"    # \u57fa\u7ebf\u94fe\u662f\u4e0d\u662f\u300c\u6536\u85cf\u7cbe\u7b80\u9762\u300d\u5f62\u6001\uff08bool\uff09
_OPT_ORIG_V = "mmcOptOrigV"            # \u57fa\u7ebf\u5efa\u7acb\u524d\u7684\u539f\u59cb\u9876\u70b9\u6570\uff08int\uff09
_OPT_ORIG_F = "mmcOptOrigF"            # \u57fa\u7ebf\u5efa\u7acb\u524d\u7684\u539f\u59cb\u4e09\u89d2\u9762\u6570\uff08int\uff09
_OPT_ORIG_FACE = "mmcOptOrigFace"      # \u57fa\u7ebf\u5efa\u7acb\u524d\u7684\u539f\u59cb\u771f\u5b9e\u9762\u6570\uff08int\uff09
_OPT_MERGE_BATCH = 64                 # \u5408\u9762\u4e00\u6b21\u5220\u51e0\u6761\u8fb9\uff08\u4e00\u6279\u4e92\u4e0d\u5171\u9762\uff09

# \u8fd9\u4e9b\u662f\u5199\u8fdb polyReduce \u8282\u70b9\u7684\u5c5e\u6027\uff08constructionHistory / replaceOriginal
# \u662f\u547d\u4ee4\u53c2\u6570\u3001\u4e0d\u662f\u8282\u70b9\u5c5e\u6027\uff0c\u5199\u53c2\u6570\u65f6\u8981\u6392\u9664\uff09\u3002
# \u53ea\u5217\u65b0\u7b97\u6cd5\uff08version=1\uff09\u4e0b\u771f\u6b63\u53c2\u4e0e\u8ba1\u7b97\u7684\u5c5e\u6027\uff1a\u65e7\u7b97\u6cd5\u4e13\u5c5e\u7684 compactness /
# uvWeights / colorWeights / keepOriginalVertices / border / line / detail
# \u5728\u65b0\u7b97\u6cd5\u4e0b\u4e0d\u53c2\u4e0e\u8ba1\u7b97\uff0c\u5199\u4e86\u4e5f\u6ca1\u6709\u6548\u679c\u3002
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
    """\u5728\u8be5 shape \u7684\u5386\u53f2\u91cc\u627e\u672c\u5de5\u5177\u5efa\u7684\u57fa\u7ebf polyReduce \u8282\u70b9\uff1b\u6ca1\u6709\u8fd4\u56de None\u3002"""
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
    """\u7ed9\u8282\u70b9\u6253\u5e03\u5c14\u6807\u8bb0\uff08\u5e42\u7b49\uff09\u3002"""
    try:
        if not cmds.attributeQuery(attr, node=node, exists=True):
            cmds.addAttr(node, longName=attr, attributeType="bool")
        cmds.setAttr(node + "." + attr, True)
    except Exception:
        pass


def _opt_set_node_bool(node, attr, val):
    """\u7ed9\u8282\u70b9\u5199\u4e00\u4e2a\u5e03\u5c14\u5c5e\u6027\uff1b\u5c5e\u6027\u4e0d\u5b58\u5728\u65f6\u5148\u5efa\u3002"""
    try:
        if not cmds.attributeQuery(attr, node=node, exists=True):
            cmds.addAttr(node, longName=attr, attributeType="bool")
        cmds.setAttr(node + "." + attr, bool(val))
        return True
    except Exception:
        return False


def _opt_chain_compact_state(shape):
    """\u8bfb\u57fa\u7ebf\u94fe\u662f\u4e0d\u662f\u300c\u6536\u85cf\u7cbe\u7b80\u9762\u300d\u5f62\u6001\uff1b\u6ca1\u6709\u57fa\u7ebf\u94fe\u8fd4\u56de None\u3002"""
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
    """\u7ed9 shape \u8865\u4e00\u6761\u4e09\u89d2\u5316\u5386\u53f2\u8282\u70b9\uff0c\u5df2\u7ecf\u6709\u5c31\u4e0d\u52a8\u3002

    ProOptimizer \u7684\u8f93\u51fa\u662f\u4e09\u89d2\u9762\uff0c\u57fa\u7ebf\u94fe\u91cc\u4e09\u89d2\u5316\u5fc5\u987b\u6392\u5728\u51cf\u9762\u4e4b\u524d\u3002
    \u5355\u72ec\u62c6\u51fa\u6765\u662f\u4e3a\u4e86\u7edf\u8ba1\u300c\u524d\u300d\u9762\u6570\u65f6\u4e5f\u80fd\u5148\u4fdd\u8bc1\u53e3\u5f84\u4e00\u81f4\uff1a\u9996\u8f6e\u8fd8\u6ca1\u6709\u57fa\u7ebf
    \u8282\u70b9\uff0c\u7edf\u8ba1\u53d1\u751f\u5728\u5efa\u57fa\u7ebf\u4e4b\u524d\uff0c\u4e0d\u5148\u4e09\u89d2\u5316\u7684\u8bdd\u300c\u524d\u300d\u662f\u56db\u8fb9\u5f62\u9762\u6570\u3001
    \u300c\u540e\u300d\u662f\u4e09\u89d2\u9762\u6570\uff0c\u56db\u8fb9\u5f62\u6a21\u578b\u4f1a\u663e\u793a\u300c\u524d 6 / \u540e 12\u300d\u8fd9\u79cd\u5047\u6da8\u3002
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
    """\u786e\u4fdd shape \u6709\u4e00\u6761\u57fa\u7ebf\u94fe\uff0c\u8fd4\u56de polyReduce \u8282\u70b9\u3002

    \u57fa\u7ebf\u94fe\u6709\u4e24\u79cd\u5f62\u6001\uff1a
      * \u4e09\u89d2\u5316 \u2192 polyReduce\uff08\u9ed8\u8ba4\uff09\uff1aProOptimizer \u7684\u8f93\u51fa\u662f\u4e09\u89d2\u9762\uff0c
        \u300c\u524d/\u540e\u300d\u7edf\u4e00\u6309\u4e09\u89d2\u9762\u7edf\u8ba1\u3002
      * polyReduce \u76f4\u63a5\u63a5\u539f\u7f51\u683c\uff08\u6536\u85cf\u7cbe\u7b80\u9762\uff09\uff1a\u5b98\u65b9 keepQuadsWeight \u7684\u56db\u8fb9\u5f62
        \u4e13\u7528\u7cbe\u7b80\u7b97\u6cd5\u8981\u6709\u56db\u8fb9\u5f62\u624d\u8d77\u4f5c\u7528\uff0c\u5168\u4e09\u89d2\u8f93\u5165\u4e0b\u5b83\u4e0d\u4ea7\u751f\u4efb\u4f55\u5dee\u5f02\u3002
    \u4e4b\u540e\uff1a\u76f4\u63a5\u590d\u7528\uff0c\u7edd\u4e0d\u65b0\u5efa\u8282\u70b9\u2014\u2014\u8fd9\u662f\u300c\u53cd\u590d\u6539\u4e0d\u7d2f\u79ef\u7834\u574f\u300d\u7684\u5173\u952e\u3002
    """
    rn = _opt_find_reduce_node(shape)
    if rn:
        return rn
    # \u8bb0\u5f55\u539f\u59cb\u9876\u70b9\u6570\uff08\u4e09\u89d2\u5316\u4e0d\u6539\u9876\u70b9\u6570\uff0c\u4f55\u65f6\u8bfb\u90fd\u4e00\u6837\uff09\uff0c\u4f9b\u7ed3\u679c\u6846\u300c\u524d\u300d\u663e\u793a\uff1b
    # \u5b83\u5fc5\u987b\u59cb\u7ec8\u662f\u539f\u59cb\u7f51\u683c\u7684\u6570\uff0c\u4e0d\u662f\u88ab\u51cf\u9762\u540e\u7684\u5f53\u524d\u6570\uff0c\u5426\u5219\u53cd\u590d\u8c03\u65f6\u300c\u524d\u300d\u4e00\u8def\u8ddf\u7740\u6389\u3002
    try:
        ov = int(cmds.polyEvaluate(shape, vertex=True))
    except Exception:
        ov = 0
    # \u539f\u59cb\u771f\u5b9e\u9762\u6570\u8981\u5728\u4e09\u89d2\u5316\u4e4b\u524d\u53d6\uff1a\u4e09\u89d2\u5316\u628a\u56db\u8fb9\u5f62\u62c6\u6210\u4e09\u89d2\u5f62\uff0c
    # \u4e4b\u540e\u518d\u53d6\u53ea\u5269\u4e09\u89d2\u9762\u6570\uff0c\u7ed3\u679c\u6846\u7684\u300c\u524d\u300d\u4f1a\u504f\u5927\u3002
    try:
        of_face = int(cmds.polyEvaluate(shape, face=True))
    except Exception:
        of_face = 0
    if not compact:
        # \u4e09\u89d2\u5316\uff1aProOptimizer \u7684\u8f93\u51fa\u5c31\u662f\u4e09\u89d2\u9762\uff1b\u4fdd\u7559\u4fe1\u606f\u7531 keep* \u53c2\u6570\u5728 reduce \u9636\u6bb5\u63a7\u5236\u3002
        # \u53ea\u5728\u8fd8\u6ca1\u4e09\u89d2\u5316\u8fc7\u65f6\u505a\uff0c\u907f\u514d\u91cd\u590d\u5806\u5386\u53f2\u8282\u70b9\u3002
        _opt_ensure_triangulated(shape)
    # \u300c\u524d\u300d\u9762\u6570\u6309\u4e09\u89d2\u9762\u7b97\uff1a\u4e0e\u300c\u540e\u300d\u9762\u6570\u540c\u4e3a\u4e09\u89d2\u9762\u53e3\u5f84\uff0c
    # \u5426\u5219\u56db\u8fb9\u5f62\u6a21\u578b\u4f1a\u663e\u793a\u300c\u524d1400\u2192\u540e2800\u300d\u8fd9\u79cd\u5047\u6da8\uff08\u5176\u5b9e\u53ea\u662f\u88ab\u4e09\u89d2\u5316\u4e86\uff09\u3002
    try:
        of = int(cmds.polyEvaluate(shape, triangle=True))
    except Exception:
        of = 0
    # \u5efa\u57fa\u7ebf polyReduce \u8282\u70b9\uff1a\u5199\u5165\u5168\u90e8\u53c2\u6570\uff0c\u6784\u9020\u5386\u53f2\u4fdd\u7559\uff08\u53ef\u64a4\u9500\u3001\u53ef\u53cd\u590d\u6539\uff09\u3002
    init = dict(kw)
    init["constructionHistory"] = True
    init["replaceOriginal"] = True
    # \u5f02\u5e38\u4e0d\u541e\uff1a\u8ba9 _opt_run \u663e\u793a\u5931\u8d25\u539f\u56e0\uff08\u4f8b\u5982 flag \u540d\u5199\u9519\uff09\u3002
    made = cmds.polyReduce(shape, **init)
    # \u7528\u547d\u4ee4\u8fd4\u56de\u503c\u5b9a\u4f4d\u81ea\u5df1\u521a\u5efa\u7684\u8282\u70b9\uff1b\u62ff\u4e0d\u5230\u624d\u9000\u5230\u626b\u63cf\u5386\u53f2\uff0c\u4e14\u53ea\u5728
    # \u300c\u6070\u597d\u6709\u4e00\u4e2a\u672a\u6807\u8bb0\u7684 polyReduce\u300d\u65f6\u624d\u8ba4\u2014\u2014\u7528\u6237\u81ea\u5df1\u5efa\u8fc7 polyReduce \u65f6
    # \u8ba4\u9519\u4f1a\u8ba9\u300c\u8fd8\u539f\u300d\u628a\u7528\u6237\u7684\u8282\u70b9\u5220\u6389\u3002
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
    """\u5f53\u524d\u9009\u62e9\u5bf9\u5e94\u7684\u7f51\u683c\uff08\u7269\u4f53\u9009\u62e9\u4e0e\u7ec4\u4ef6\u9009\u62e9\u90fd\u7b97\uff09\u3002

    \u300c\u9501\u5b9a\u9876\u70b9\u4f4d\u7f6e\u300d\u8981\u5148\u9009\u4e2d\u70b9/\u8fb9/\u9762\uff0c\u7ec4\u4ef6\u9009\u62e9\u91cc\u53d6\u4e0d\u5230\u7f51\u683c\uff0c
    \u8fd9\u91cc\u628a\u7ec4\u4ef6\u540d\u89e3\u6790\u6210\u6240\u5c5e\u7f51\u683c\uff1b\u6574\u4e2a\u7269\u4f53\u88ab\u9009\u4e2d\u65f6\u6309\u7f51\u683c\u5904\u7406\u3002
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
    """\u8bfb\u5355\u4e2a\u9876\u70b9\u7684\u7269\u4f53\u7a7a\u95f4\u5750\u6807\uff1b\u8bfb\u4e0d\u5230\u8fd4\u56de None\u3002"""
    try:
        fn, dag = _fn_of(shape)
        p = om.MPoint()
        fn.getPoint(vid, p)
        return (round(p.x, 5), round(p.y, 5), round(p.z, 5))
    except Exception:
        return None


def _opt_shape_key(name):
    """\u540d\u5b57\u7684\u77ed\u540d\uff08\u53bb\u6389\u547d\u540d\u7a7a\u95f4\u3001\u8def\u5f84\u524d\u7f00\u4e0e\u7ec4\u4ef6\u540e\u7f00\uff09\uff0c\u7528\u4e8e\u8de8\u51fd\u6570\u5bf9\u9f50\u3002"""
    s = name.split(".")[0]
    return s.split("|")[-1]


def _opt_transform_key(shape):
    """\u7f51\u683c\u6240\u5c5e transform \u7684\u77ed\u540d\u3002

    \u7ec4\u4ef6\u9009\u62e9\u91cc\u7684\u540d\u5b57\u5199\u7684\u662f transform\uff08transform.vtx[0]\uff09\uff0c\u7f51\u683c\u672c\u8eab\u662f shape\uff0c
    \u4e24\u8fb9\u8981\u6309 transform \u5bf9\u9f50\u624d\u8ba4\u5f97\u51fa\u662f\u540c\u4e00\u4e2a\u7269\u4f53\u3002
    """
    try:
        parents = cmds.listRelatives(shape, parent=True, fullPath=True) or []
    except Exception:
        parents = []
    if parents:
        return _opt_shape_key(parents[0])
    return _opt_shape_key(shape)


def _opt_locked_positions_by_shape():
    """\u5f53\u524d\u9009\u62e9\u91cc\u88ab\u9009\u4e2d\u7684\u7ec4\u4ef6\u9876\u70b9\u4f4d\u7f6e\uff0c\u6309\u6240\u5c5e\u5f62\u72b6\u5206\u7ec4\uff08\u7269\u4f53\u7a7a\u95f4\uff09\u3002

    \u9009\u4e86\u8fb9\u6216\u9762\u65f6\u53d6\u5b83\u4eec\u7684\u5168\u90e8\u9876\u70b9\uff1b\u53ea\u9009\u4e86\u6574\u4e2a\u7269\u4f53\u3001\u6ca1\u6709\u5177\u4f53\u7ec4\u4ef6\u65f6\u6ca1\u6709\u9501\u5b9a\u70b9\u3002
    \u5fc5\u987b\u6309\u5f62\u72b6\u5206\u7ec4\uff1a\u9876\u70b9\u4f4d\u7f6e\u662f\u7269\u4f53\u7a7a\u95f4\u7684\uff0c\u540c\u4e00\u4efd\u5750\u6807\u5582\u7ed9\u53e6\u4e00\u4e2a\u6a21\u578b\uff0c
    \u4f1a\u628a\u522b\u7684\u6a21\u578b\u4e0a\u4f4d\u7f6e\u76f8\u540c\u7684\u70b9\u4e5f\u9501\u4e0a\u3002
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
            # \u9009\u7684\u662f\u8fb9\u6216\u9762\uff1als \u6ca1\u6709 vertices \u8fd9\u4e2a flag\uff0c\u7528\u5b98\u65b9\u8f6c\u6362\u547d\u4ee4\u53d6\u9876\u70b9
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
    """\u5f53\u524d\u9009\u62e9\u91cc\u88ab\u9009\u4e2d\u7684\u7ec4\u4ef6\u9876\u70b9\u4f4d\u7f6e\uff08\u7269\u4f53\u7a7a\u95f4\uff09\uff0c\u8de8\u6a21\u578b\u5408\u5e76\u6210\u4e00\u5f20\u8868\u3002

    \u9501\u70b9\u8981\u6309\u6a21\u578b\u5206\u7ec4\u65f6\u7528 _opt_locked_positions_by_shape\u3002
    """
    out = []
    for _key, pts in _opt_locked_positions_by_shape().items():
        out.extend(pts)
    return out


def _opt_reduce_input_mesh(rn):
    """\u53d6 polyReduce \u8282\u70b9\u7684\u8f93\u5165\u7f51\u683c\u6570\u636e\uff0c\u8fd4\u56de\u9762\u8868\u4e0e\u9876\u70b9\u8fde\u63a5\u5173\u7cfb\u3002

    polyReduce \u7684\u8f93\u5165\u63d2\u53e3\u662f inputPolymesh\uff0c\u4e0a\u6e38\u662f\u5386\u53f2\u8282\u70b9\uff08\u5408\u5e76\u8282\u70b9\u6216
    \u4e09\u89d2\u5316\u8282\u70b9\uff09\uff0c\u7f51\u683c\u6570\u636e\u6302\u5728\u90a3\u4e2a\u8282\u70b9\u7684 output \u63d2\u53e3\u4e0a\uff1b\u987a\u7740\u63d2\u53e3\u7528 API
    \u53d6\u51fa MFnMesh\uff0c\u5c31\u80fd\u62ff\u5230\u8f93\u5165\u7f51\u683c\u7684\u9762\u6570\u3001\u9762-\u9876\u70b9\u8fde\u63a5\u5173\u7cfb\u548c\u9876\u70b9\u5750\u6807\u3002
    \u7cbe\u7b80\u533a\u57df\uff08inputComponents\uff09\u91cc\u7684\u9762\u53f7\u5c31\u662f\u76f8\u5bf9\u8fd9\u4efd\u7f51\u683c\u7f16\u53f7\u7684\uff0c
    \u7528\u7684\u662f Maya \u7684\u7ec4\u4ef6\u7f16\u53f7\uff080 \u57fa\uff09\u3002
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
            # API 1.0 \u7684 getDependNode \u7b2c\u4e8c\u4e2a\u53c2\u6570\u662f\u8f93\u51fa\u53c2\u6570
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
    """\u5728\u7cbe\u7b80\u8f93\u5165\u7f51\u683c\u4e0a\u627e\u51fa\u5305\u542b\u9501\u5b9a\u9876\u70b9\u7684\u9762\u53f7\uff08\u7ec4\u4ef6\u7f16\u53f7\uff0c0 \u57fa\uff09\u3002

    \u5408\u5e76\u4e0e\u4e09\u89d2\u5316\u90fd\u4e0d\u79fb\u52a8\u9876\u70b9\uff0c\u6309\u5750\u6807\u5339\u914d\u5c31\u80fd\u628a\u9501\u5b9a\u70b9\u5bf9\u5e94\u5230\u8f93\u5165\u7f51\u683c\uff0c
    \u518d\u53d6\u8fd9\u4e9b\u9876\u70b9\u5173\u8054\u7684\u9762\u3002

    \u6027\u80fd\uff1a\u9501\u70b9\u5c11\u65f6\u76f4\u63a5\u626b\u9876\u70b9\u6700\u5feb\uff1b\u9501\u70b9\u591a\u65f6\uff08\u6846\u9009\u4e00\u7247\u9876\u70b9\uff09\u628a\u9876\u70b9\u6309\u5bb9\u5dee
    \u91cf\u7ea7\u5206\u6876\uff0c\u9501\u70b9\u53ea\u67e5\u76f8\u90bb\u7684\u6876\uff0c\u628a\u300c\u9010\u70b9\u4e24\u4e24\u6bd4\u300d\u538b\u6210\u8fd1\u7ebf\u6027\u3002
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
    """\u628a\u9501\u5b9a\u9762\u6309\u5171\u8fb9\u5173\u7cfb\u5411\u5916\u6269\u4e00\u5708\u3002

    \u53ea\u6392\u9664\u9501\u70b9\u6240\u5728\u7684\u9762\u65f6\uff0c\u4fdd\u7559\u533a\u4e0e\u7cbe\u7b80\u533a\u7684\u4ea4\u754c\u4ecd\u53ef\u80fd\u88ab\u538b\u8fb9\uff0c\u9501\u70b9\u4f1a\u8ddf\u7740
    \u4f4d\u79fb\uff1b\u5916\u6269\u4e00\u5708\u540e\u9501\u70b9\u6210\u4e3a\u4fdd\u7559\u533a\u7684\u5185\u90e8\u9876\u70b9\uff0c\u4f4d\u7f6e\u5206\u6beb\u4e0d\u52a8\u3002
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
    """\u628a\u300c\u8981\u6392\u9664\u7684\u9762\u53f7\u300d\u4e4b\u5916\u7684\u9762\u538b\u6210\u533a\u95f4\u5b57\u7b26\u4e32\u5217\u8868\uff08f[0:10] \u5f62\u5f0f\uff09\u3002

    \u9010\u9762\u5199\u6210 f[N] \u4f1a\u8ba9 setAttr \u7684\u53c2\u6570\u6570\u91cf\u968f\u9762\u6570\u81a8\u80c0\uff0c\u538b\u7f29\u6210\u8fde\u7eed\u6bb5\u540e\u53c2\u6570\u5f88\u5c11\u3002
    \u9762\u53f7\u7528 Maya \u7684\u7ec4\u4ef6\u7f16\u53f7\uff080 \u57fa\uff09\uff0c\u4e0e inputComponents \u7684\u53e3\u5f84\u4e00\u81f4\u3002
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
    """\u628a\u9501\u5b9a\u9876\u70b9\u6240\u5728\u7684\u9762\u6392\u9664\u5728\u7cbe\u7b80\u533a\u57df\u5916\uff0c\u8fd4\u56de (\u9501\u5b9a\u9876\u70b9\u6570, \u6392\u9664\u9762\u6570)\u3002

    polyReduce \u53ea\u7cbe\u7b80 inputComponents \u6307\u5b9a\u7684\u533a\u57df\uff0c\u672a\u6307\u5b9a\u7684\u9762\u539f\u6837\u4fdd\u7559\uff0c
    \u9501\u5b9a\u9876\u70b9\u7684\u4f4d\u7f6e\u56e0\u6b64\u5206\u6beb\u4e0d\u52a8\u3002\u9762\u53f7\u5fc5\u987b\u76f8\u5bf9\u8282\u70b9\u8f93\u5165\u7f51\u683c\uff1a\u9ed8\u8ba4\u662f\u4e09\u89d2\u5316
    \u540e\u7684\u7f51\u683c\uff0c\u6536\u85cf\u7cbe\u7b80\u9762\u65f6\u662f\u76f4\u63a5\u63a5\u7684\u539f\u7f51\u683c\u3002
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
        # \u6574\u5f20\u7f51\u683c\u90fd\u88ab\u9501\u5b9a\uff1a\u4e0d\u505a\u7cbe\u7b80\uff0c\u76f4\u63a5\u56de\u5230\u539f\u59cb\u9762\u6570\u3002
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
    """\u628a\u7cbe\u7b80\u533a\u57df\u6062\u590d\u6210\u6574\u5f20\u7f51\u683c\u3002

    \u7cbe\u7b80\u533a\u57df\u5199\u5728\u8282\u70b9\u7684 inputComponents \u4e0a\uff0c\u53d6\u6d88\u52fe\u9009\u9501\u5b9a\u65f6\u5fc5\u987b\u5199\u56de\u5168\u7f51\u683c\uff0c
    \u5426\u5219\u4e0a\u4e00\u8f6e\u9501\u4f4f\u7684\u9762\u4f1a\u4e00\u76f4\u7559\u5728\u7cbe\u7b80\u8303\u56f4\u5916\u3002
    """
    if not rn:
        return
    try:
        cmds.setAttr(rn + ".inputComponents", 1, u"f[*]", type="componentList")
    except Exception:
        pass


def _opt_apply_node_extras(rn, p):
    """\u5199\u53ea\u80fd\u843d\u5728\u8282\u70b9\u4e0a\u7684\u5c5e\u6027\uff1a\u5bf9\u79f0\u7c7b\u578b\u4e0e\u5bf9\u79f0\u5e73\u9762\u3002

    \u5bf9\u79f0\uff1a\u5b98\u65b9\u662f\u300c\u5bf9\u79f0\u7c7b\u578b + \u5e73\u9762\u6cd5\u7ebf\u300d\u4e24\u5904\u72ec\u7acb\u8bbe\u7f6e\u2014\u2014
      useVirtualSymmetry \u662f\u679a\u4e3e\u5c5e\u6027\uff080=\u65e0 1=\u81ea\u52a8 2=\u5e73\u9762\u5bf9\u79f0\uff09\uff1b
      \u5e73\u9762\u6cd5\u7ebf\u662f sx/sy/sz/sw \u56db\u4e2a float\uff08\u8282\u70b9\u4e0a\u6ca1\u6709 symmetryPlane \u8fd9\u4e2a\u5c5e\u6027\uff09\u3002
      XY \u5bf9\u79f0 \u2192 \u6cd5\u7ebf Z\uff1bYZ \u5bf9\u79f0 \u2192 \u6cd5\u7ebf X\uff1bXZ \u5bf9\u79f0 \u2192 \u6cd5\u7ebf Y\u3002
    \u5207\u56de\u300c\u65e0\u5bf9\u79f0\u300d\u65f6\u8981\u628a useVirtualSymmetry \u5199\u56de 0 \u5e76\u6e05\u96f6\u6cd5\u7ebf\uff0c
    \u5426\u5219\u4e0a\u4e00\u6b21\u9009\u7684\u5bf9\u79f0\u4f1a\u4e00\u76f4\u7559\u7740\u3002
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
    # \u5bf9\u79f0\u7c7b\u578b\uff1a2 = \u5e73\u9762\u5bf9\u79f0\uff0c0 = \u4e0d\u505a\u5bf9\u79f0\u3002
    try:
        if cmds.attributeQuery("useVirtualSymmetry", node=rn, exists=True):
            cmds.setAttr(rn + ".useVirtualSymmetry", 2 if sym > 0 else 0)
    except Exception:
        pass


def _opt_reduce_achieved(rn):
    """\u56de\u8bfb polyReduce \u8282\u70b9\u7684\u5b9e\u9645\u7ed3\u679c\uff08\u8f93\u5165/\u8fbe\u6210\u7684\u9876\u70b9\u6570\u4e0e\u4e09\u89d2\u6570\uff09\u3002

    API 1.0 \u6ca1\u6709 MStatus\uff0c\u547d\u4ee4\u6ca1\u62a5\u9519\u4e0d\u7b49\u4e8e\u7ed3\u679c\u5bf9\uff1b\u8282\u70b9\u4e0a\u7684
    vertexCountIn / vertexCountAchieved \u662f Maya \u81ea\u5df1\u7b97\u51fa\u6765\u7684\u5b9e\u9645\u6570\uff0c
    \u56de\u8bfb\u5b83\u4eec\u624d\u80fd\u5224\u65ad\u300c\u53c2\u6570\u5199\u8fdb\u53bb\u4e86\u4f46\u4e00\u4e2a\u70b9\u90fd\u6ca1\u51cf\u300d\u3002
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
    """\u628a\u5f53\u524d\u53c2\u6570\u5199\u8fdb\u5df2\u6709\u7684 polyReduce \u8282\u70b9\u2014\u2014\u4e0d\u65b0\u5efa\u8282\u70b9\uff0c\u4ece\u539f\u59cb\u91cd\u7b97\u3002"""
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
                # keep* \u7c7b\u5c5e\u6027\u662f int\uff080/1\uff09\u4e0d\u662f\u5e03\u5c14\uff1a\u5148\u6309\u5e03\u5c14\u8bd5\uff0c\u5931\u8d25\u518d\u6309\u6574\u6570
                try:
                    cmds.setAttr(rn + "." + key, bool(val))
                except Exception:
                    cmds.setAttr(rn + "." + key, 1 if val else 0)
            else:
                cmds.setAttr(rn + "." + key, val)
        except Exception:
            continue
    # \u5bf9\u79f0\u76f8\u5173\u5c5e\u6027\uff08useVirtualSymmetry / sx / sy / sz / sw / symmetryTolerance\uff09
    # \u4e0d\u5728\u672c\u6e05\u5355\u91cc\uff0c\u7edf\u4e00\u7531 _opt_apply_node_extras \u5199\u5230\u8282\u70b9\u4e0a\u3002


def _opt_object_span(shape):
    """\u7269\u4f53\u7a7a\u95f4\u5305\u56f4\u76d2\u7684\u6700\u5927\u8fb9\u957f\u3002

    polyMergeVertex \u7684 distance \u6309\u7269\u4f53\u7a7a\u95f4\u7b97\uff08\u4e0e\u53d8\u6362\u8282\u70b9\u4e0a\u7684\u7f29\u653e\u65e0\u5173\uff09\uff0c
    \u9608\u503c\u5fc5\u987b\u6362\u7b97\u5230\u540c\u4e00\u7a7a\u95f4\uff1b\u62ff\u4e16\u754c\u5305\u56f4\u76d2\u6362\u7b97\u7684\u8bdd\uff0c\u7f29\u653e\u8fc7\uff08\u975e\u5355\u4f4d\u7f29\u653e\uff09
    \u7684\u6a21\u578b\u9608\u503c\u4f1a\u8ddf\u7740\u7f29\u653e\u504f\u6389\u3002
    shape \u4e0a\u7684 boundingBoxMin/Max \u5c31\u662f\u7269\u4f53\u7a7a\u95f4\uff1bboundingBox \u662f\u590d\u5408\u7c7b\u578b\uff0c
    getAttr \u5728 Maya 2018 \u4e0a\u8bfb\u4e0d\u51fa\u6765\u3002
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
    """\u9876\u70b9\u9608\u503c\u767e\u5206\u6bd4 \u2192 \u7269\u4f53\u7a7a\u95f4\u7edd\u5bf9\u8ddd\u79bb\u3002

    0 \u2192 \u5305\u56f4\u76d2\u6700\u5927\u8fb9\u7684 0.0001%\uff0c100 \u2192 5%\uff1b\u7ed9\u4e00\u4e2a\u6781\u5c0f\u6b63\u6570\uff0c
    \u907f\u514d 0 \u8ddd\u79bb\u5b8c\u5168\u4e0d\u5408\u5e76\u3002
    """
    span = _opt_object_span(shape)
    if span <= 0.0:
        span = 1.0
    tol = max(0.0, min(100.0, float(tol)))
    return span * (0.000001 + tol / 100.0 * 0.05)


def _opt_find_merge_nodes(shape):
    """\u8fd4\u56de\u5386\u53f2\u91cc\u672c\u5de5\u5177\u5efa\u7684\u5408\u5e76\u9876\u70b9\u8282\u70b9\u4e0e\u5408\u9762\u8282\u70b9\u5217\u8868\u3002

    polyMergeVertex \u547d\u4ee4\u5efa\u51fa\u6765\u7684\u8282\u70b9\u7c7b\u578b\u662f polyMergeVert\uff1b
    \u5408\u9762\u8d70 polyDelEdge\uff08\u5220\u4e24\u5f20\u9762\u4e4b\u95f4\u7684\u516c\u5171\u8fb9\uff09\uff0c\u6bcf\u5408\u4e00\u6b21\u591a\u4e00\u4e2a\u8282\u70b9\u3002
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
    """\u5220\u6389\u672c\u5de5\u5177\u52a0\u7684\u5168\u90e8\u5386\u53f2\u8282\u70b9\uff0c\u628a\u7f51\u683c\u9000\u56de\u4f18\u5316\u524d\u7684\u72b6\u6001\u3002

    \u5408\u5e76\u9876\u70b9/\u9762\u7684\u8282\u70b9\u5fc5\u987b\u5f85\u5728\u4e09\u89d2\u5316\u4e4b\u524d\uff0c\u800c Maya \u7684\u5efa\u6a21\u547d\u4ee4\u53ea\u80fd\u63d2\u5230\u5386\u53f2\u94fe
    \u672b\u7aef\uff0c\u5df2\u7ecf\u5efa\u597d\u7684\u94fe\u4e2d\u95f4\u63d2\u4e0d\u8fdb\u53bb\u2014\u2014\u6240\u4ee5\u5408\u5e76\u7684\u52fe\u9009\u72b6\u6001\u53d8\u4e86\u5c31\u6574\u6761\u91cd\u5efa\u3002
    \u53ea\u5220\u6253\u4e86\u672c\u5de5\u5177\u6807\u8bb0\u7684\u8282\u70b9\uff0c\u7528\u6237\u81ea\u5df1\u7684\u5386\u53f2\u8282\u70b9\u4e0d\u52a8\u3002
    """
    for n in reversed(_opt_marked_nodes(shape)):
        try:
            if cmds.objExists(n):
                cmds.delete(n)
        except Exception:
            pass


def _opt_set_node_float(node, attr, val):
    """\u7ed9\u8282\u70b9\u5199\u4e00\u4e2a float \u5c5e\u6027\uff1b\u5c5e\u6027\u4e0d\u5b58\u5728\u65f6\u9759\u9ed8\u8df3\u8fc7\u3002"""
    try:
        if cmds.attributeQuery(attr, node=node, exists=True):
            cmds.setAttr(node + "." + attr, float(val))
            return True
    except Exception:
        pass
    return False


def _opt_face_count(shape):
    """\u5f53\u524d\u9762\u6570\uff1b\u8bfb\u4e0d\u5230\u8fd4\u56de 0\u3002"""
    try:
        return int(cmds.polyEvaluate(shape, face=True))
    except Exception:
        return 0


def _opt_all_verts(shape):
    """\u6574\u7f51\u683c\u7684\u9876\u70b9\u7ec4\u4ef6\u4e32\u3002

    polyMergeVertex \u5fc5\u987b\u7ed9\u9876\u70b9\u5217\u8868\uff0c\u4e0d\u7ed9\u4f1a\u8f6c\u5165\u9f20\u6807\u70b9\u9009\u7684\u4ea4\u4e92\u7b49\u5f85\u72b6\u6001\u3002
    """
    try:
        n = _fn_of(shape)[0].numVertices()
    except Exception:
        n = 0
    if n <= 0:
        return shape
    return shape + ".vtx[0:%d]" % (n - 1)


def _opt_edge_vertex_ids(shape):
    """\u9876\u70b9\u5bf9 -> \u8fb9\u53f7\uff08\u7ec4\u4ef6\u7f16\u53f7\uff09\u3002

    \u8fb9\u53f7\u5fc5\u987b\u4e0e\u7ec4\u4ef6 e[N] \u5bf9\u5f97\u4e0a\uff0c\u5220\u8fb9\u624d\u5220\u5f97\u51c6\u3002API 1.0 \u7684 getEdgeVertices
    \u8981 int2 \u53c2\u6570\u3001Python \u4fa7\u6ca1\u6709\u5bf9\u5e94\u7c7b\u578b\uff1bMItMeshPolygon.getConnectedEdges
    \u7ed9\u7684\u662f\u7f51\u683c\u5185\u90e8\u8fb9\u53f7\uff0c\u4e0e\u7ec4\u4ef6\u7f16\u53f7\u5bf9\u4e0d\u4e0a\uff08\u5b9e\u6d4b\u7acb\u65b9\u4f53\u4f1a\u628a\u76f8\u90bb\u9762\u914d\u9519\uff09\u3002
    polyInfo \u7684\u8fb9\u8868\u7528\u7684\u5c31\u662f\u7ec4\u4ef6\u7f16\u53f7\uff0c\u9760\u5b83\u5efa\u6620\u5c04\u6700\u7a33\u3002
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
    """\u76f8\u90bb\u9762\u8868\uff1a[(\u8fb9\u53f7, \u9762A, \u9762B, \u5939\u89d2\u5ea6)]\uff0c\u53ea\u542b\u4e24\u8fb9\u90fd\u6709\u9762\u7684\u8fb9\u3002

    \u9762\u7684\u9876\u70b9\u5e8f\u5217\u91cc\u76f8\u90bb\u4e24\u4e2a\u9876\u70b9\u5c31\u662f\u5b83\u7684\u4e00\u6761\u8fb9\uff0c\u7528 (\u5c0f\u9876\u70b9\u53f7, \u5927\u9876\u70b9\u53f7)
    \u5f53\u8fb9\u7684\u552f\u4e00\u952e\uff1b\u540c\u4e00\u6761\u8fb9\u51fa\u73b0\u5728\u4e24\u5f20\u9762\u4e0a\u5373\u8fd9\u4e24\u9762\u76f8\u90bb\u3002
    \u5939\u89d2\u53d6\u7269\u4f53\u7a7a\u95f4\u4e24\u4e2a\u9762\u6cd5\u7ebf\u7684\u5939\u89d2\uff0c0 \u5ea6\u5373\u5171\u9762\u300190 \u5ea6\u5373\u4e92\u76f8\u5782\u76f4\u3002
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
    """\u5728\u8282\u70b9\u4e0a\u8bb0\u4e0b\u8fd9\u6b21\u7528\u7684\u5939\u89d2\u9608\u503c\uff0c\u7528\u6765\u5224\u65ad\u9608\u503c\u6709\u6ca1\u6709\u53d8\u3002"""
    try:
        if not cmds.attributeQuery(_OPT_MERGE_ANGLE, node=node, exists=True):
            cmds.addAttr(node, longName=_OPT_MERGE_ANGLE, attributeType="double")
        cmds.setAttr(node + "." + _OPT_MERGE_ANGLE, float(val))
    except Exception:
        pass


def _opt_merge_angle_of(node):
    """\u53d6\u8282\u70b9\u4e0a\u8bb0\u5f55\u7684\u5939\u89d2\u9608\u503c\uff1b\u6ca1\u8bb0\u5f55\u8fd4\u56de None\u3002"""
    try:
        if cmds.attributeQuery(_OPT_MERGE_ANGLE, node=node, exists=True):
            return float(cmds.getAttr(node + "." + _OPT_MERGE_ANGLE))
    except Exception:
        pass
    return None


def _opt_merge_faces_by_angle(shape, angle_deg, limit=200):
    """\u628a\u5939\u89d2\u5c0f\u4e8e\u9608\u503c\u7684\u76f8\u90bb\u9762\u5408\u6210\u4e00\u5f20 n-gon\uff0c\u8fd4\u56de\u5efa\u51fa\u7684\u8282\u70b9\u5217\u8868\u3002

    Maya \u6ca1\u6709\u300c\u6309\u89d2\u5ea6\u5408\u5e76\u9762\u300d\u7684\u547d\u4ee4\uff1apolyMergeFacet \u662f Make Hole
    \uff08\u628a\u7b2c\u4e8c\u5f20\u9762\u505a\u6210\u7b2c\u4e00\u5f20\u9762\u4e0a\u7684\u6d1e\uff09\uff0cpolyCollapseFacet \u662f\u584c\u9677\u9762\uff0c
    \u4e24\u8005\u90fd\u4e0d\u662f\u5408\u9762\u3002\u53ef\u7528\u7684\u539f\u751f\u505a\u6cd5\u662f\u5220\u6389\u4e24\u5f20\u9762\u4e4b\u95f4\u7684\u516c\u5171\u8fb9\u2014\u2014\u4e24\u5f20\u9762\u968f\u5373
    \u5408\u6210\u4e00\u5f20 n-gon\uff0cUV \u5b8c\u6574\u4fdd\u7559\u3002
    \u6027\u80fd\uff1a\u5220\u4e00\u6761\u8fb9\u4f1a\u8ba9\u540e\u9762\u7684\u9762\u53f7\u4e0e\u8fb9\u53f7\u5168\u90e8\u91cd\u6392\uff0c\u7ec4\u4ef6\u53f7\u5fc5\u987b\u91cd\u53d6\u3002
    \u9010\u8fb9\u91cd\u53d6\u610f\u5473\u7740\u6bcf\u5408\u4e00\u6b21\u5c31\u8981\u91cd\u5efa\u6574\u5f20\u8fb9\u8868\uff0c1.4 \u4e07\u9762\u7684\u7f51\u683c\u8981\u51e0\u5341\u79d2\u3002
    \u8fd9\u91cc\u6309\u6279\u63a8\u8fdb\uff1a\u4e00\u6279\u91cc\u6311\u7684\u8fb9\u4e92\u4e0d\u5171\u7528\u9762\u2014\u2014\u6bcf\u6761\u8fb9\u6d89\u53ca\u7684\u4e24\u5f20\u9762\u5728\u6279\u5185\u5f52\u5b83
    \u81ea\u5df1\uff0c\u522b\u5904\u7684\u5408\u5e76\u52a8\u4e0d\u5230\u5b83\u7684\u9762\uff0c\u5939\u89d2\u5224\u5b9a\u4ecd\u6309\u5408\u9762\u524d\u7684\u771f\u5b9e\u503c\u3002
    \u4e00\u6279\u7684\u8fb9\u5728\u540c\u4e00\u6b21 polyDelEdge \u91cc\u4e00\u8d77\u5220\uff1aMaya \u6309\u547d\u4ee4\u6267\u884c\u524d\u7684\u7f51\u683c\u89e3\u6790\u6574\u4efd
    \u7ec4\u4ef6\u6e05\u5355\uff0c\u5220\u6389\u7684\u6b63\u662f\u8bf7\u6c42\u7684\u90a3\u51e0\u6761\uff08\u5b9e\u6d4b\u5347\u5e8f\u964d\u5e8f\u7ed3\u679c\u4e00\u81f4\uff09\u3002
    \u5220\u5b8c\u9762\u6570\u6ca1\u51cf\u5c11\u5c31\u64a4\u6389\u8fd9\u4e00\u6b65\u6362\u4e0b\u4e00\u6279\u3002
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
            # \u4e00\u6279\u4e0d\u8d85\u8fc7\u6279\u6b21\u4e0a\u9650\uff0c\u4e5f\u4e0d\u80fd\u8d85\u8fc7\u5269\u4e0b\u7684\u989d\u5ea6
            if len(batch) >= _OPT_MERGE_BATCH or len(batch) >= left:
                break
        if not batch:
            break
        before = _opt_face_count(shape)
        made = None
        try:
            # polyInfo \u7684\u8fb9\u53f7\u5c31\u662f\u7ec4\u4ef6\u7f16\u53f7\uff0ceid \u76f4\u63a5\u5f53\u7ec4\u4ef6\u53f7\u7528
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
        # \u8fd9\u4e00\u6279\u4e00\u6761\u90fd\u6ca1\u5408\u4e0a\uff1a\u8fd9\u4e9b\u8fb9\u5927\u6982\u5408\u4e0d\u4e86\uff0c\u8bb0\u4e0b\u6765\u6362\u4e0b\u4e00\u6279
        failed.update(batch)
    return nodes


def _opt_merge_state(shape):
    """\u8bfb\u57fa\u7ebf\u8282\u70b9\u4e0a\u8bb0\u7684\u5408\u9762\u8bbe\u7f6e\uff1a(\u5f00\u5408\u9762, \u5939\u89d2)\uff1b\u6ca1\u6709\u8bb0\u5f55\u8fd4\u56de None\u3002"""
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
    """\u628a\u672c\u6b21\u7684\u5408\u9762\u8bbe\u7f6e\u8bb0\u5230\u57fa\u7ebf\u8282\u70b9\u4e0a\u3002

    \u5f00\u4e86\u5408\u9762\u4f46\u4e00\u7ec4\u5408\u5e76\u90fd\u4e0d\u6210\u7acb\u65f6\uff0c\u94fe\u4e0a\u6ca1\u6709\u5408\u9762\u8282\u70b9\uff0c\u9760\u8fd9\u6761\u8bb0\u5f55\u5206\u8fa8
    \u300c\u5408\u9762\u5f00\u7740\u4f46\u6ca1\u5f97\u5408\u300d\u4e0e\u300c\u5408\u9762\u6ca1\u5f00\u300d\uff0c\u514d\u5f97\u6bcf\u6b21\u70b9\u8ba1\u7b97\u90fd\u91cd\u5efa\u6574\u6761\u94fe\u3002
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
    """\u6309\u5f53\u524d\u52fe\u9009\u72b6\u6001\u51c6\u5907\u5408\u5e76\u9876\u70b9/\u5408\u9762\u8282\u70b9\u3002

    \u52fe\u9009\u72b6\u6001\u6216\u9762\u9608\u503c\u53d8\u5316\u65f6\u91cd\u5efa\u6574\u6761\u4f18\u5316\u94fe\uff08\u5408\u5e76\u8282\u70b9\u53ea\u80fd\u5f85\u5728\u4e09\u89d2\u5316\u4e4b\u524d\uff1b
    \u5408\u9762\u662f\u5220\u8fb9\u5199\u6b7b\u5728\u5386\u53f2\u91cc\u7684\u64cd\u4f5c\uff0c\u6539\u9608\u503c\u53ea\u80fd\u91cd\u5efa\uff09\uff1b\u9876\u70b9\u9608\u503c\u53d8\u5316\u5219\u76f4\u63a5
    \u6539\u8282\u70b9\u4e0a\u7684 distance\uff0cMaya \u4f1a\u7acb\u5373\u91cd\u7b97\u3002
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
    """\u5199\u4e13\u4e1a\u4f18\u5316\u7684\u7ed3\u679c\u6846\uff0c\u907f\u514d\u5b57\u6bb5\u672a\u5efa\u65f6\u62a5\u9519\u3002"""
    fld = OPT_FIELDS.get("result")
    if fld:
        try:
            cmds.scrollField(fld, edit=True, text=text)
        except Exception:
            pass


def _opt_run(kind):
    """\u8ba1\u7b97 / \u4f18\u5316\u5171\u7528\u7684\u6267\u884c\u4f53\uff1a\u53cd\u590d\u6539\u53c2\u6570\u90fd\u4ece\u4e09\u89d2\u5316\u57fa\u7ebf\u91cd\u7b97\uff0c\u4e0d\u7d2f\u79ef\u7834\u574f\u3002

    kind: "calc" \u663e\u793a\u7edf\u8ba1\u4fe1\u606f\uff1b"apply" \u663e\u793a\u4f18\u5316\u5b8c\u6210\u3002\u4e24\u8005\u884c\u4e3a\u4e00\u81f4\u2014\u2014\u90fd\u5728\u539f\u7f51\u683c\u4e0a
    \u7ef4\u62a4\u4e00\u6761\u300c\u4e09\u89d2\u5316 \u2192 polyReduce\u300d\u5386\u53f2\u94fe\uff08\u53ef\u64a4\u9500\uff09\uff0c\u53ea\u6539\u94fe\u4e0a\u8282\u70b9\u7684\u5c5e\u6027\u3002\u8fd9\u6837
    \u5c31\u50cf Max ProOptimizer\uff1a\u8c03\u767e\u5206\u6bd4/\u9876\u70b9\u6570\u6c38\u8fdc\u76f8\u5bf9\u539f\u59cb\u7f51\u683c\uff0c\u4e0d\u4f1a 10% \u518d 10% \u53d8 1%\u3002
    """
    meshes = _opt_selected_meshes()
    if not meshes:
        _opt_result(u"\u672a\u9009\u7f51\u683c")
        return
    p = _opt_read_ui()
    kw = _opt_reduce_kwargs(p)
    # \u9501\u5b9a\u70b9\u5728\u52a8\u624b\u4e4b\u524d\u5148\u8bb0\u4e0b\u5750\u6807\uff1a\u4f18\u5316\u8fc7\u7a0b\u4f1a\u91cd\u5efa\u5386\u53f2\u94fe\uff0c
    # \u4e8b\u540e\u518d\u6309\u9009\u62e9\u53d6\u5750\u6807\u4f1a\u62ff\u5230\u5df2\u7ecf\u88ab\u5408\u5e76\u6389\u7684\u70b9\u3002
    lock_by_shape = _opt_locked_positions_by_shape() if p.get("lock_vertex") else {}
    lock_positions = []
    for _key, _pts in lock_by_shape.items():
        lock_positions.extend(_pts)
    locked_verts = 0
    locked_faces = 0
    issues = []
    prefix = u"\u7edf\u8ba1\u4fe1\u606f(\u524d / \u540e)" if kind == "calc" else u"\u4f18\u5316\u5b8c\u6210 \u00b7 \u53ef\u64a4\u9500"
    v0 = f0 = 0
    try:
        # \u5408\u5e76\u9876\u70b9/\u9762\u662f\u4f18\u5316\u524d\u7684\u9884\u5904\u7406\uff0c\u5fc5\u987b\u5728\u5efa\u57fa\u7ebf\u94fe\u4e4b\u524d\u51c6\u5907\u597d\uff1b
        # \u52fe\u9009\u72b6\u6001\u53d8\u5316\u4f1a\u91cd\u5efa\u6574\u6761\u94fe\uff0c\u6240\u4ee5\u5148\u505a\u8fd9\u4e00\u6b65\u518d\u7edf\u8ba1\u539f\u59cb\u70b9\u6570\u3002
        compact = bool(p.get("favor_compact"))
        for s in meshes:
            # \u6536\u85cf\u7cbe\u7b80\u9762\u5207\u6362\u65f6\u57fa\u7ebf\u94fe\u5f62\u6001\u8981\u8ddf\u7740\u6362\uff08\u4e09\u89d2\u5316 \u2194 \u76f4\u8fde\u539f\u7f51\u683c\uff09\uff0c
            # \u5148\u91cd\u5efa\u6574\u6761\u94fe\uff0c\u518d\u51c6\u5907\u5408\u5e76\u8282\u70b9\u3002
            was = _opt_chain_compact_state(s)
            if was is not None and was != compact:
                _opt_rebuild_chain(s)
            _opt_prepare_merge(s, p)
        # \u5148\u6536\u96c6\u6bcf\u4e2a\u6a21\u578b\u7684\u539f\u59cb\u9876\u70b9/\u9762\u6570\uff08\u57fa\u7ebf\u8bb0\u5f55\u4f18\u5148\uff09\uff0c\u7528\u4e8e\u9876\u70b9\u6570\u6309\u6bd4\u4f8b\u5206\u914d\u548c\u300c\u524d\u300d\u663e\u793a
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
                    # \u539f\u59cb\u771f\u5b9e\u9762\u6570\uff1a\u8001\u94fe\u6ca1\u6709\u8fd9\u4e2a\u5c5e\u6027\u65f6\u7528\u4e09\u89d2\u9762\u6570\u9876\u4e0a
                    if cmds.attributeQuery(_OPT_ORIG_FACE, node=rn0, exists=True):
                        off = int(cmds.getAttr(rn0 + "." + _OPT_ORIG_FACE))
                    else:
                        off = of
            except Exception:
                pass
            if ov is None:
                # \u9996\u8f6e\u8fd8\u6ca1\u6709\u57fa\u7ebf\u8282\u70b9\uff1a\u7edf\u8ba1\u53e3\u5f84\u8981\u548c\u57fa\u7ebf\u4e00\u81f4\u2014\u2014
                # \u9ed8\u8ba4\u5148\u4e09\u89d2\u5316\u518d\u7edf\u8ba1\uff0c\u6536\u85cf\u7cbe\u7b80\u9762\u4e0d\u4e09\u89d2\u5316\uff0c
                # \u5426\u5219\u300c\u524d\u300d\u662f\u56db\u8fb9\u5f62\u9762\u6570\u3001\u300c\u540e\u300d\u662f\u4e09\u89d2\u9762\u6570\uff0c
                # \u56db\u8fb9\u5f62\u6a21\u578b\u4f1a\u663e\u793a\u300c\u524d 6 / \u540e 12\u300d\u8fd9\u79cd\u5047\u6da8\u3002
                if not compact:
                    _opt_ensure_triangulated(s)
                ov, of = _opt_mesh_stats([s], triangles=True)
                # \u57fa\u7ebf\u8f93\u5165\u7684\u771f\u5b9e\u9762\u6570\uff1a\u9ed8\u8ba4\u8def\u5f84\u4e0b\u57fa\u7ebf\u8f93\u5165\u5df2\u7ecf\u4e09\u89d2\u5316\uff0c
                # \u771f\u5b9e\u9762\u6570\u5c31\u662f\u4e09\u89d2\u9762\u6570\uff1b\u6536\u85cf\u7cbe\u7b80\u9762\u4e0b\u57fa\u7ebf\u8f93\u5165\u6ca1\u4e09\u89d2\u5316\uff0c
                # \u771f\u5b9e\u9762\u6570\u662f\u56db\u8fb9\u5f62\u9762\u6570\u3002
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

        # \u9876\u70b9\u6570\u6a21\u5f0f\uff1a\u8f93\u5165\u503c\u662f\u300c\u6240\u6709\u9009\u4e2d\u6a21\u578b\u5408\u8ba1\u300d\u7684\u76ee\u6807\u9876\u70b9\u6570\u3002
        # \u6309\u5404\u6a21\u578b\u539f\u59cb\u9876\u70b9\u6570\u6bd4\u4f8b\u5206\u914d\uff0c\u5e76 clamp \u5230 [3, \u539f\u59cb\u6570]\u2014\u2014\u8fd9\u6837\u4e00\u6b21\u9009\u591a\u4e2a\u6a21\u578b
        # \u7528\u540c\u4e00\u4e2a\u6570\u5c31\u80fd\u5408\u7406\u51cf\u9762\uff0c\u4e0d\u7528\u9010\u4e2a\u6a21\u578b\u5355\u9009\u6765\u56de\u5207\uff1b\u4e5f\u675c\u7edd\u76ee\u6807\u8d85\u8fc7\u539f\u59cb\u6570\u65f6
        # polyReduce \u4e0d\u51cf\u9762\u53cd\u800c\u56e0\u4e09\u89d2\u5316\u628a\u9762\u6570\u7ffb\u500d\uff08\u622a\u56fe 747/747 \u9762\u6570 1254\u21921490 \u7684\u6210\u56e0\uff09\u3002
        per_count = None
        no_reduce = False
        if p.get("level_mode") == 1:
            goal = int(p.get("vertex_count", 0))
            if goal > 0 and total_v > 0 and goal >= total_v:
                # \u76ee\u6807\u4e0d\u4f4e\u4e8e\u539f\u59cb\u5408\u8ba1\uff1a\u7b49\u4e8e\u300c\u4fdd\u7559 100%\u300d\uff0c\u4ece\u57fa\u7ebf\u91cd\u7b97\u56de\u539f\u59cb\u7f51\u683c\u3002
                # \u7528 termination=0 + percentage=0\uff08\u4e0d\u51cf\uff09\uff0c\u800c\u4e0d\u662f\u5199 vertexCount=goal
                # \u2014\u2014\u540e\u8005\u8d85\u8fc7\u539f\u59cb\u6570\u4f1a\u8ba9 polyReduce \u4e0d\u51cf\u53cd\u589e\u9762\u3002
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
                # \u4ece\u57fa\u7ebf\u91cd\u7b97\u56de\u539f\u59cb\uff1a\u4e0d\u51cf\u9762
                mkw["termination"] = 0
                mkw["percentage"] = 0.0
            elif per_count is not None:
                mkw["termination"] = 1
                mkw["vertexCount"] = per_count[i]
            rn = _opt_prepare_baseline(s, mkw, compact=compact)
            _opt_write_params(rn, mkw)
            # \u6536\u85cf\u7cbe\u7b80\u9762\u5f00\u542f\u65f6\u5b98\u65b9\u4f1a\u5ffd\u7565\u5bf9\u79f0\u8bbe\u7f6e\uff0c\u8fd9\u91cc\u76f4\u63a5\u628a\u8282\u70b9\u7684\u5bf9\u79f0\u5173\u6389\uff0c
            # \u514d\u5f97\u9762\u677f\u4e0a\u770b\u7740\u5bf9\u79f0\u751f\u6548\u3001\u5b9e\u9645\u7ed3\u679c\u4e0d\u5bf9\u79f0\u3002
            np = p
            if p.get("favor_compact"):
                np = dict(p)
                np["symmetry"] = 0
                np["sym_tol"] = 0.0
            _opt_apply_node_extras(rn, np)
            _opt_store_merge_state(s, p)
            # \u6bcf\u4e2a\u6a21\u578b\u53ea\u9501\u81ea\u5df1\u8eab\u4e0a\u7684\u70b9
            mesh_positions = lock_by_shape.get(_opt_transform_key(s), [])
            if mesh_positions:
                lv, lf = _opt_apply_locked_region(rn, mesh_positions)
                locked_verts += lv
                locked_faces += lf
            else:
                _opt_reset_locked_region(rn)
            # \u56de\u8bfb\u6821\u9a8c\uff1aAPI 1.0 \u6ca1\u6709 MStatus\uff0c\u53ea\u80fd\u9760\u8282\u70b9\u81ea\u5df1\u7b97\u51fa\u7684\u5b9e\u9645\u6570
            # \u5224\u65ad\u7cbe\u7b80\u6709\u6ca1\u6709\u751f\u6548\uff08\u8981\u6c42\u7cbe\u7b80\u5374\u4e00\u4e2a\u70b9\u6ca1\u51cf = \u53c2\u6570\u6ca1\u8d77\u4f5c\u7528\uff09
            ach = _opt_reduce_achieved(rn)
            vin = ach.get("vin") or 0
            vout = ach.get("vout") or 0
            want_m = (mkw.get("termination") == 1
                      or float(mkw.get("percentage", 0.0)) > 0.0)
            if want_m and vin > 0 and vout >= vin:
                issues.append(u"\u6ce8\u610f\uff1a%s \u7cbe\u7b80\u672a\u751f\u6548\uff08\u8282\u70b9\u56de\u8bfb \u8f93\u5165 %d / \u5b9e\u9645 %d\uff09"
                              % (_opt_transform_key(s), vin, vout))
        v1, f1_face, f1_tri = _opt_mesh_stats_full(meshes)
        text = u"%s\n\u9876\u70b9: %d / %d\n\u9762\u6570: %d / %d\n\u4e09\u89d2: %d / %d" % (
            prefix, v0, v1, sum(orig_face), f1_face, f0, f1_tri)
        if p.get("lock_vertex"):
            if lock_positions:
                text += u"\n\u9501\u5b9a %d \u4e2a\u9876\u70b9\uff08%d \u4e2a\u9762\u4e0d\u53c2\u4e0e\u7cbe\u7b80\uff09" % (locked_verts, locked_faces)
            else:
                text += u"\n\u672a\u9009\u4e2d\u7ec4\u4ef6\uff0c\u6ca1\u6709\u53ef\u9501\u5b9a\u7684\u9876\u70b9"
        if issues:
            text += u"\n" + u"\n".join(issues[:3])
        _opt_result(text)
    except Exception as e:
        _opt_result(u"%s\u5931\u8d25: %s" % (u"\u9884\u6f14" if kind == "calc" else u"\u4f18\u5316", _safe_text(e)[:24]))


def _opt_calc(*_args):
    """\u8ba1\u7b97\uff08Max \u7684 Calculate\uff09\uff1a\u5efa\u4e09\u89d2\u5316\u57fa\u7ebf + \u5199\u53c2\u6570 + \u663e\u793a\u524d\u540e\u7edf\u8ba1\uff0c\u53ef\u53cd\u590d\u6539\u3002"""
    _opt_run("calc")


def _opt_marked_nodes(shape):
    """\u8fd4\u56de\u8be5 shape \u5386\u53f2\u91cc\u6240\u6709\u7531\u672c\u5de5\u5177\u6dfb\u52a0\u7684\u8282\u70b9\uff08\u5408\u5e76/\u4e09\u89d2\u5316/polyReduce\uff09\uff0c
    \u6309\u5386\u53f2\u987a\u5e8f\u4ece\u65e9\u5230\u665a\u3002\u7528\u4e09\u4e2a\u81ea\u5b9a\u4e49\u5c5e\u6027\u6807\u8bb0\u8bc6\u522b\uff0c\u7edd\u4e0d\u78b0\u7528\u6237\u81ea\u5df1\u7684\u5386\u53f2\u8282\u70b9\u3002"""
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
    """\u8fd8\u539f\uff1a\u5220\u9664\u672c\u5de5\u5177\u6dfb\u52a0\u7684\u5386\u53f2\u8282\u70b9\uff08\u5408\u5e76/\u4e09\u89d2\u5316/polyReduce\uff09\uff0c
    \u628a\u9009\u4e2d\u7f51\u683c\u6062\u590d\u5230\u4f18\u5316\u524d\u3001\u672a\u4e09\u89d2\u5316\u7684\u6700\u521d\u72b6\u6001\u3002\u7528\u6237\u81ea\u5df1\u7684\u5386\u53f2\u8282\u70b9\u4e0d\u52a8\u3002"""
    meshes = _meshes()
    if not meshes:
        _opt_result(u"\u672a\u9009\u7f51\u683c")
        return
    restored = 0
    for s in meshes:
        nodes = _opt_marked_nodes(s)
        if not nodes:
            continue
        # \u4ece\u6700\u665a\uff08\u53f6\u5b50\uff09\u5f80\u6700\u65e9\u5220\uff1a\u6bcf\u6b21\u53ea\u5220\u5f53\u524d\u94fe\u5c3e\u7684\u6807\u8bb0\u8282\u70b9\uff0c
        # \u4e0d\u4f1a\u8fde\u5e26\u5220\u6389\u5939\u5728\u4e2d\u95f4\u7684\u7528\u6237\u5386\u53f2\u8282\u70b9\u3002
        for n in reversed(nodes):
            try:
                if cmds.objExists(n):
                    cmds.delete(n)
            except Exception:
                pass
        restored += 1
    if restored:
        _opt_result(u"\u5df2\u8fd8\u539f %d \u4e2a\u7f51\u683c\n\u56de\u5230\u4f18\u5316\u524d\u672a\u4e09\u89d2\u5316\u72b6\u6001" % restored)
        # \u6a21\u5f0f/\u8054\u52a8\u6846\u590d\u4f4d\u5230\u521d\u59cb\uff0c\u907f\u514d\u4e0b\u6b21\u8ba1\u7b97\u6cbf\u7528\u65e7\u503c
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
        _opt_result(u"\u6240\u9009\u7f51\u683c\u672a\u4f18\u5316\u8fc7\uff0c\u65e0\u9700\u8fd8\u539f")


# \u8054\u52a8\u6362\u7b97\u7684\u9632\u9012\u5f52\u5b88\u536b\uff1a\u7a0b\u5e8f\u5316 edit \u53e6\u4e00\u4e2a\u8f93\u5165\u6846\u65f6\u4e0d\u89e6\u53d1\u5b83\u7684 changeCommand\uff0c
# \u4f46\u4e2a\u522b Maya \u7248\u672c/\u811a\u672c\u7f16\u8f91\u5668\u7c98\u8d34\u4f1a\u7ed5\u8fc7\uff0c\u8fd9\u91cc\u7528\u663e\u5f0f\u6807\u5fd7\u515c\u5e95\uff0c\u907f\u514d\u6765\u56de\u89e6\u53d1\u3002
_OPT_SYNCING = [False]


def _opt_current_vertex_total():
    """\u9009\u4e2d\u7f51\u683c\u7684\u539f\u59cb\u9876\u70b9\u603b\u6570\uff0c\u4f9b\u300c\u9876\u70b9 % \u2194 \u9876\u70b9\u6570\u300d\u8054\u52a8\u6362\u7b97\u3002

    \u4f18\u5148\u53d6\u57fa\u7ebf\u8bb0\u5f55\u7684\u539f\u59cb\u9876\u70b9\u6570\uff08\u51cf\u9762\u540e\u5f53\u524d\u9876\u70b9\u6570\u4f1a\u53d8\u5c0f\uff0c\u4e0d\u80fd\u62ff\u5b83\u5f53\u6362\u7b97\u57fa\u51c6\uff0c
    \u5426\u5219\u8d8a\u8c03\u8d8a\u504f\uff09\uff1b\u6ca1\u6709\u57fa\u7ebf\u65f6\u624d\u9000\u56de\u5f53\u524d\u9876\u70b9\u6570\u3002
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
    """\u9876\u70b9 % \u6846\u8f93\u5165\u786e\u8ba4\uff1a\u4ee5\u9876\u70b9%\u4e3a\u5f53\u524d\u6a21\u5f0f\uff0c\u8054\u52a8\u6362\u7b97\u9876\u70b9\u6570\uff0c\u5e76\u5b9e\u65f6\u9884\u6f14\u3002

    \u6539\u54ea\u4e2a\u6846\u5c31\u4ee5\u54ea\u4e2a\u4e3a\u51c6\uff08Max \u884c\u4e3a\uff09\u2014\u2014\u4e0d\u4f9d\u8d56 radio\u3002\u6362\u7b97\u57fa\u4e8e\u9009\u4e2d\u7f51\u683c
    \u539f\u59cb\u9876\u70b9\u603b\u6570\uff1a\u9876\u70b9\u6570 = \u603b\u6570 \u00d7 \u4fdd\u7559\u6bd4\u4f8b\u3002\u7a0b\u5e8f\u5316 edit \u4e0d\u56de\u89e6\u53d1\u672c\u56de\u8c03\u3002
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
    """\u9876\u70b9\u6570\u6846\u8f93\u5165\u786e\u8ba4\uff1a\u4ee5\u9876\u70b9\u6570\u4e3a\u5f53\u524d\u6a21\u5f0f\uff0c\u8054\u52a8\u6362\u7b97\u9876\u70b9 %\uff0c\u5e76\u5b9e\u65f6\u9884\u6f14\u3002"""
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
    """\u5728\u7236 columnLayout \u91cc\u5efa\u4e00\u884c\u53ef\u62c9\u4f38\u7684\u6309\u94ae\u3002

    pairs: [(label, command), ...]\uff1b\u6309\u94ae\u7b49\u5206\u5bbd\u5ea6\u3001\u95f4\u8ddd 4px\uff0c\u968f\u7a97\u53e3\u5de6\u53f3\u62c9\u4f38\u3002
    \u8fd4\u56de\u6309\u94ae\u63a7\u4ef6\u540d\u5217\u8868\uff08\u4f9b\u9700\u8981\u5237\u65b0\u6587\u5b57\u7684\u6309\u94ae\u4fdd\u5b58\u5f15\u7528\uff09\u3002

    """
    if not pairs:
        return []
    form = cmds.formLayout()
    # \u5fc5\u987b\u8bbe width=1\u3002Maya \u7684 button \u82e5\u4e0d\u8bbe width\uff0c\u4f1a\u6309 label \u6587\u5b57\u7b97\u4e00\u4e2a
    # \u6700\u5c0f\u5bbd\u5ea6\uff08"\u6ce8\u5c04\u75ab\u82d7\u00b7\u5df2\u63a5\u79cd"\u8fd9\u79cd\u957f\u6587\u5b57\u5c24\u5176\u5927\uff09\uff0c\u628a formLayout \u8fde\u540c
    # columnLayout \u4e00\u8d77\u6491\u5bbd\uff0c\u5c55\u5f00\u75c5\u6bd2\u9632\u62a4\u5206\u7ec4\u65f6\u6574\u4e2a\u7a97\u53e3\u88ab\u6491\u5927\u4e14\u62d6\u4e0d\u56de\u53bb\u3002
    # formLayout \u7684 attachForm/attachPosition \u4f1a\u8986\u76d6\u8fd9\u4e2a 1px\uff0c\u8ba9\u6309\u94ae\u7b49\u5206\u586b\u5145\u683c\u5b50\uff0c
    # \u8fc7\u957f\u6587\u5b57\u81ea\u52a8\u7701\u7565\uff0c\u4e0d\u4f1a\u518d\u6491\u5bbd\u7a97\u53e3\u3002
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
            # \u53f3\u8fb9\u754c\u9501\u5728 (i+1)/n \u5904\uff08\u5199\u6210 i/n \u4f1a\u8ba9\u7b2c0\u4e2a=0%\uff0c\u9996\u4e2a\u6309\u94ae\u88ab\u6324\u7a84\uff09
            ap.append((b, "right", 2, (i + 1) * 100 // n))
    cmds.formLayout(form, edit=True, attachForm=af, attachPosition=ap)
    cmds.setParent("..")
    return btns


def _opt_row(label, ctrl_width=96):
    """\u9762\u677f\u5185\u4e00\u884c\uff1a\u5de6\u4fa7\u6807\u7b7e + \u53f3\u4fa7\u63a7\u4ef6\uff0c\u8fd4\u56de rowLayout \u4fbf\u4e8e\u586b\u63a7\u4ef6\u3002"""
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                   columnWidth2=(88, ctrl_width),
                   columnAttach=[(1, "left", 0), (2, "left", 3)])


def _opt_option(label, items, change=None):
    """\u4e0b\u62c9\u9009\u62e9\u884c\uff0c\u8fd4\u56de optionMenu \u63a7\u4ef6\u540d\u3002"""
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
    """radio \u7ec4\uff08\u4e09\u9009\u4e00\uff09\uff0c\u8fd4\u56de (radioCollection, [radioButton...])\u3002"""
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
    """\u52fe\u9009\u884c\uff0c\u8fd4\u56de checkBox \u63a7\u4ef6\u540d\u3002"""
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
    """\u6570\u503c\u8f93\u5165\u884c\uff0c\u8fd4\u56de field \u63a7\u4ef6\u540d\u3002"""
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
    """\u6309\u5f53\u524d\u52fe\u9009/\u5355\u9009\u72b6\u6001\u5237\u65b0\u5b50\u63a7\u4ef6\u7684\u53ef\u7528\u72b6\u6001\u3002

    \u88ab\u7236\u5f00\u5173\u6321\u6389\u7684\u53c2\u6570\u5728 Maya \u91cc\u4e0d\u53c2\u4e0e\u8ba1\u7b97\uff0c\u63a7\u4ef6\u82e5\u8fd8\u663e\u793a\u6210\u53ef\u7f16\u8f91\uff0c
    \u7528\u6237\u6539\u4e86\u6ca1\u53cd\u5e94\u4f1a\u4ee5\u4e3a\u529f\u80fd\u574f\u4e86\uff1b\u8fd9\u91cc\u8ba9\u7236\u5f00\u5173\u5173\u6389\u65f6\u5b50\u63a7\u4ef6\u76f4\u63a5\u7f6e\u7070\u3002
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
    # \u5b98\u65b9\u8bf4\u660e keepQuadsWeight=1.0 \u7684\u56db\u8fb9\u5f62\u4e13\u7528\u7b97\u6cd5\u4f1a\u5ffd\u7565\u5bf9\u79f0\u8bbe\u7f6e\uff0c
    # \u8fd9\u91cc\u7167\u5b98\u65b9 AE \u7684\u505a\u6cd5\u628a\u5bf9\u79f0\u63a7\u4ef6\u7f6e\u7070\uff0c\u907f\u514d\u7528\u6237\u4ee5\u4e3a\u5bf9\u79f0\u751f\u6548\u4e86\u3002
    compact = checked("favor_compact")
    en_field("sym_tol", sym_on and not compact)
    symm = OPT_FIELDS.get("symmetry")
    if symm:
        try:
            cmds.optionMenu(symm, edit=True, enable=bool(not compact))
        except Exception:
            pass


def _optimize_section(title):
    """\u4e13\u4e1a\u4f18\u5316\uff1a\u5c01\u88c5 Maya polyReduce\uff0c\u590d\u523b Max ProOptimizer \u7684\u4e3b\u8981\u9009\u9879\u3002"""
    OPT_FIELDS.clear()
    cmds.frameLayout(label=title, collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=2)

    def subgroup(label, collapsed=True):
        """\u53ef\u6298\u53e0\u7684\u529f\u80fd\u5b50\u5206\u7ec4\uff0c\u5185\u90e8\u662f columnLayout\u3002"""
        cmds.frameLayout(label=label, collapsable=True, collapse=collapsed,
                         marginWidth=4, marginHeight=2)
        cmds.columnLayout(adjustableColumn=True, rowSpacing=2)

    # \u4f18\u5316\u7ea7\u522b\uff1a\u5bf9\u9f50 Max \u7684\u300c\u8f93\u5165\u6846 + \u6807\u7b7e\u300d\u4e24\u884c\u5e03\u5c40\uff08\u65e0 radio\uff09\u3002
    # \u4e24\u4e2a\u6846\u90fd\u5e38\u9a7b\u53ef\u7f16\u8f91\uff0c\u6539\u54ea\u4e2a\u5c31\u4ee5\u54ea\u4e2a\u4e3a\u51c6\u2014\u2014\u907f\u514d radio \u9009\u4e2d\u6001\u4e0e\u6846\u542f\u7528\u6001\u9519\u4f4d\uff0c
    # \u4e5f\u4e0d\u7528\u4e3a\u4e86\u5207\u6a21\u5f0f\u6765\u56de\u70b9 radio\u3002
    subgroup(u"\u4f18\u5316\u7ea7\u522b", collapsed=False)
    _OPT_LEVEL_MODE[0] = 0
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=1,
                   columnWidth2=(120, 64),
                   columnAttach=[(1, "left", 0), (2, "left", 6)])
    OPT_FIELDS["percent"] = cmds.floatField(
        value=OPT_DEFAULTS["percent"], precision=1, width=120,
        changeCommand=_opt_percent_typed,
        annotation=u"\u4fdd\u7559\u6bd4\u4f8b\uff1a100=\u4e0d\u51cf\uff0c20=\u4fdd\u755920%\uff1b\u8f93\u5165\u5373\u5b9e\u65f6\u9884\u6f14")
    cmds.text(label=u"\u9876\u70b9 %", align="left", width=64)
    cmds.setParent("..")
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=1,
                   columnWidth2=(120, 64),
                   columnAttach=[(1, "left", 0), (2, "left", 6)])
    OPT_FIELDS["vertex_count"] = cmds.intField(
        value=OPT_DEFAULTS["vertex_count"], width=120,
        changeCommand=_opt_count_typed,
        annotation=u"\u76ee\u6807\u9876\u70b9\u6570\uff1b\u8f93\u5165\u5373\u5b9e\u65f6\u9884\u6f14")
    cmds.text(label=u"\u9876\u70b9\u6570", align="left", width=64)
    cmds.setParent("..")
    _ui_btn_row([(u"\u8ba1\u7b97", _opt_calc), (u"\u8fd8\u539f", _opt_restore)])
    OPT_FIELDS["result"] = cmds.scrollField(
        editable=False, wordWrap=True, text=u"\u9009\u4e2d\u6a21\u578b\u540e\u70b9\u300c\u8ba1\u7b97\u300d\u9884\u6f14\uff08\u4f1a\u5b9e\u65f6\u6539\u6a21\u578b\uff0cCtrl+Z \u53ef\u64a4\u9500\uff09",
        height=52, width=1)
    cmds.setParent("..")
    cmds.setParent("..")

    # \u4f18\u5316\u6a21\u5f0f\uff1aradio \u4e09\u9009\u4e00\uff0c\u9ed8\u8ba4\u4fdd\u62a4\u8fb9\u754c\uff08\u5b98\u65b9\u9ed8\u8ba4\uff09
    subgroup(u"\u4f18\u5316\u6a21\u5f0f")
    OPT_FIELDS["border_radio"], OPT_FIELDS["border_btns"] = _opt_radio(
        u"\u8fb9\u754c\u5904\u7406", [u"\u538b\u7f29\u8fb9\u754c", u"\u4fdd\u62a4\u8fb9\u754c", u"\u6392\u9664\u8fb9\u754c"],
        default=OPT_DEFAULTS["border_mode"])
    cmds.setParent("..")
    cmds.setParent("..")

    # \u6750\u8d28\u548c UV\uff1a\u9ed8\u8ba4\u503c\u5bf9\u9f50\u5b98\u65b9\uff08\u4fdd\u6301\u6750\u8d28 on\u3001\u4fdd\u6301\u7eb9\u7406 off\uff09
    subgroup(u"\u6750\u8d28\u548c UV")
    OPT_FIELDS["keep_mat"] = _opt_check(u"\u4fdd\u6301\u6750\u8d28\u8fb9\u754c", OPT_DEFAULTS["keep_mat"])
    OPT_FIELDS["keep_tex"] = _opt_check(
        u"\u4fdd\u6301\u7eb9\u7406", OPT_DEFAULTS["keep_tex"], change=_opt_refresh_enabled,
        annotation=u"\u4fdd\u7559 UV \u8fb9\u754c\uff08\u5b98\u65b9 keepMapBorder\uff09")
    OPT_FIELDS["uv_weight"] = _opt_number(
        u"UV \u6743\u91cd", OPT_DEFAULTS["uv_weight"], "float", precision=2,
        annotation=u"UV \u8fb9\u754c\u7684\u4fdd\u62a4\u5f3a\u5ea6\uff1a0=\u4e0d\u4fdd\u62a4\uff0c1=\u5b8c\u5168\u4fdd\u7559\uff08\u5b98\u65b9 keepMapBorderWeight\uff09")
    cmds.setParent("..")
    cmds.setParent("..")

    # \u9876\u70b9\u989c\u8272
    subgroup(u"\u9876\u70b9\u989c\u8272")
    OPT_FIELDS["keep_vcolor"] = _opt_check(
        u"\u4fdd\u6301\u9876\u70b9\u989c\u8272", OPT_DEFAULTS["keep_vcolor"], change=_opt_refresh_enabled,
        annotation=u"\u4fdd\u7559\u9876\u70b9\u989c\u8272\u8fb9\u754c\uff08\u5b98\u65b9 keepColorBorder\uff09")
    OPT_FIELDS["color_weight"] = _opt_number(
        u"\u989c\u8272\u6743\u91cd", OPT_DEFAULTS["color_weight"], "float", precision=2,
        annotation=u"\u989c\u8272\u8fb9\u754c\u7684\u4fdd\u62a4\u5f3a\u5ea6\uff1a0=\u4e0d\u4fdd\u62a4\uff0c1=\u5b8c\u5168\u4fdd\u7559\uff08\u5b98\u65b9 keepColorBorderWeight\uff09")
    cmds.setParent("..")
    cmds.setParent("..")

    # \u6cd5\u7ebf\u9009\u9879\uff08\u6539\u540d\u907f\u514d\u4e0e\u9876\u5c42\u300c\u6cd5\u7ebf\u300d\u5206\u7ec4\u540c\u540d\uff09
    subgroup(u"\u6cd5\u7ebf\u9009\u9879")
    OPT_FIELDS["keep_normal"] = _opt_check(
        u"\u4fdd\u7559\u6cd5\u7ebf", OPT_DEFAULTS["keep_normal"], change=_opt_refresh_enabled,
        annotation=u"\u5b98\u65b9\u9ed8\u8ba4\u5173\u95ed\uff1b\u5f00\u542f\u540e\u4fdd\u62a4\u7f51\u683c\u91cc\u5df2\u6807\u4e3a\u786c\u8fb9/\u6298\u75d5\u7684\u8fb9")
    OPT_FIELDS["normal_radio"], OPT_FIELDS["normal_btns"] = _opt_radio(
        u"\u6cd5\u7ebf\u5904\u7406", [u"\u538b\u7f29\u6cd5\u7ebf", u"\u4fdd\u62a4\u6cd5\u7ebf", u"\u6392\u9664\u6cd5\u7ebf"],
        default=OPT_DEFAULTS["normal_mode"], change=_opt_refresh_enabled)
    OPT_FIELDS["normal_weight"] = _opt_number(
        u"\u786c\u8fb9\u6743\u91cd", OPT_DEFAULTS["normal_weight"], "float", precision=2,
        annotation=u"\u786c\u8fb9/\u6298\u75d5\u7684\u4fdd\u62a4\u5f3a\u5ea6\uff1a0=\u4e0d\u4fdd\u62a4\uff0c1=\u5b8c\u5168\u4fdd\u7559\uff08\u6392\u9664\u6cd5\u7ebf\u65f6\u56fa\u5b9a 1\uff09")
    cmds.setParent("..")
    cmds.setParent("..")

    # \u5408\u5e76\u5de5\u5177
    subgroup(u"\u5408\u5e76\u5de5\u5177")
    OPT_FIELDS["merge_vert"] = _opt_check(
        u"\u5408\u5e76\u9876\u70b9", OPT_DEFAULTS["merge_vert"], change=_opt_refresh_enabled,
        annotation=u"\u4f18\u5316\u524d\u5408\u5e76\u8ddd\u79bb\u5c0f\u4e8e\u9608\u503c\u7684\u9876\u70b9\uff1b\u52fe\u9009\u72b6\u6001\u53d8\u5316\u4f1a\u91cd\u5efa\u4f18\u5316\u94fe")
    OPT_FIELDS["merge_vert_tol"] = _opt_number(
        u"\u9876\u70b9\u9608\u503c", OPT_DEFAULTS["merge_vert_tol"], "float",
        annotation=u"\u7269\u4f53\u7a7a\u95f4\u5305\u56f4\u76d2\u6700\u5927\u8fb9\u7684\u767e\u5206\u6bd4\uff1a0=\u6781\u4e25\uff0c100=5%")
    OPT_FIELDS["merge_face"] = _opt_check(
        u"\u5408\u5e76\u9762", OPT_DEFAULTS["merge_face"], change=_opt_refresh_enabled,
        annotation=u"\u4f18\u5316\u524d\u628a\u5939\u89d2\u5c0f\u4e8e\u9608\u503c\u7684\u76f8\u90bb\u9762\u5408\u6210\u4e00\u5f20 n-gon\uff1b\u6539\u9608\u503c\u4f1a\u91cd\u5efa\u4f18\u5316\u94fe")
    OPT_FIELDS["merge_face_tol"] = _opt_number(
        u"\u9762\u9608\u503c\u89d2\u5ea6", OPT_DEFAULTS["merge_face_tol"], "float",
        annotation=u"\u76f8\u90bb\u9762\u5939\u89d2\u9608\u503c\uff08\u5ea6\uff09\uff1a\u5939\u89d2\u5c0f\u4e8e\u8be5\u503c\u7684\u76f8\u90bb\u9762\u4f1a\u88ab\u5408\u6210\u4e00\u5f20")
    cmds.setParent("..")
    cmds.setParent("..")

    # \u5bf9\u79f0\u9009\u9879
    subgroup(u"\u5bf9\u79f0\u9009\u9879")
    OPT_FIELDS["symmetry"] = _opt_option(
        u"\u5bf9\u79f0\u5e73\u9762", [u"\u65e0\u5bf9\u79f0", u"XY \u5bf9\u79f0", u"YZ \u5bf9\u79f0", u"XZ \u5bf9\u79f0"],
        change=_opt_refresh_enabled)
    OPT_FIELDS["sym_tol"] = _opt_number(
        u"\u5bf9\u79f0\u516c\u5dee", OPT_DEFAULTS["sym_tol"], "float", precision=3,
        annotation=u"\u7269\u4f53\u7a7a\u95f4\u8ddd\u79bb\uff1a\u8d8a\u5927\u8d8a\u5bb9\u6613\u627e\u5230\u5bf9\u79f0\u70b9\uff0c\u8d8a\u5c0f\u8d8a\u4e25\u683c")
    cmds.setParent("..")
    cmds.setParent("..")

    # \u9ad8\u7ea7\u9009\u9879
    subgroup(u"\u9ad8\u7ea7\u9009\u9879")
    OPT_FIELDS["favor_compact"] = _opt_check(
        u"\u6536\u85cf\u7cbe\u7b80\u9762", OPT_DEFAULTS["favor_compact"], change=_opt_refresh_enabled,
        annotation=u"\u5b98\u65b9 keepQuadsWeight=1.0\uff1a\u4f18\u5148\u4fdd\u7559\u89c4\u6574\u56db\u8fb9\u5f62\u9762\uff1b"
                   u"\u5b98\u65b9\u9650\u5236\uff1a\u8be5\u7b97\u6cd5\u4f1a\u5ffd\u7565\u5bf9\u79f0\u8bbe\u7f6e")
    OPT_FIELDS["prevent_flip"] = _opt_check(
        u"\u9632\u6b62\u7ffb\u8f6c\u7684\u6cd5\u7ebf", OPT_DEFAULTS["prevent_flip"],
        annotation=u"\u5b98\u65b9 preserveTopology\uff1a\u4fdd\u6301\u6d41\u5f62\u62d3\u6251\u3001\u907f\u514d\u7834\u6d1e\u88ab\u5c01")
    OPT_FIELDS["lock_vertex"] = _opt_check(
        u"\u9501\u5b9a\u9876\u70b9\u4f4d\u7f6e", OPT_DEFAULTS["lock_vertex"], change=_opt_refresh_enabled,
        annotation=u"\u4fdd\u62a4\u5f53\u524d\u9009\u4e2d\u7684\u70b9/\u8fb9/\u9762\uff1a\u8fd9\u4e9b\u9876\u70b9\u6240\u5728\u7684\u9762\u4e0d\u53c2\u4e0e\u7cbe\u7b80\uff0c"
                   u"\u4f4d\u7f6e\u5206\u6beb\u4e0d\u52a8\uff08\u9700\u5148\u5728\u89c6\u53e3\u91cc\u9009\u4e2d\u7ec4\u4ef6\uff09")
    OPT_FIELDS["sharpness"] = _opt_number(
        u"\u7ec6\u8282\u9510\u5ea6", OPT_DEFAULTS["sharpness"], "float", precision=2,
        annotation=u"\u5b98\u65b9 sharpness\uff1a\u5c0f\u7ec6\u8282\u7684\u4fdd\u7559\u529b\u5ea6\uff0c\u8d8a\u5927\u8d8a\u4fdd\u7559\u9510\u5229\u7ed3\u6784")
    cmds.setParent("..")
    cmds.setParent("..")

    cmds.setParent("..")
    cmds.setParent("..")
    # \u9762\u677f\u5efa\u597d\u540e\u6309\u521d\u59cb\u52fe\u9009\u72b6\u6001\u5237\u65b0\u5b50\u63a7\u4ef6\u7684\u53ef\u7528\u72b6\u6001
    _opt_refresh_enabled()


def _virus_section(title):
    """\u75c5\u6bd2\u9632\u62a4\u5206\u7ec4\uff1a\u6ce8\u5c04/\u4f53\u68c0/\u5378\u8f7d \u4e09\u6309\u94ae + \u591a\u884c\u62a5\u544a\uff0c\u9ed8\u8ba4\u6298\u53e0\u3002"""
    VIRUS_FIELDS.clear()
    cmds.frameLayout(label=title, collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4,
                     collapseCommand=lambda *_: _virus_refresh())
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    installed0, status0, color0, state0 = _virus_status()
    btns = _ui_btn_row([
        (u"\u6ce8\u5c04\u75ab\u82d7", _virus_install),  # \u72b6\u6001\u5728\u7eff\u6846+\u5e95\u8272\u663e\u793a\uff0c\u6309\u94ae\u4fdd\u6301\u77ed\u6587\u5b57\u907f\u514d\u6491\u5bbd
        (u"\u4ec5\u4f53\u68c0", _virus_scan),
        (u"\u5378\u8f7d", _virus_uninstall)])
    VIRUS_FIELDS["install_btn"] = btns[0]
    # width=1 \u8ba9 adjustableColumn \u62c9\u4f38\u586b\u6ee1\uff0c\u907f\u514d scrollField/text \u7684
    # \u81ea\u7136\u6587\u5b57\u5bbd\u5ea6\u6491\u5bbd\u5217\uff08\u5c55\u5f00\u75c5\u6bd2\u9632\u62a4\u65f6\u7a97\u53e3\u88ab\u6491\u5927\u4e14\u62d6\u4e0d\u56de\u53bb\u7684\u6839\u56e0\u4e4b\u4e00\uff09\u3002
    try:
        VIRUS_FIELDS["result"] = cmds.scrollField(
            editable=False, wordWrap=True, text=status0, height=36, width=1,
            backgroundColor=COLORS.get(color0, COLORS["info"]))
    except Exception:
        VIRUS_FIELDS["result"] = cmds.scrollField(
            editable=False, wordWrap=True, text=status0, height=36, width=1)
    # \u62c6\u4e24\u884c\u77ed\u6587\u672c\uff08\u957f\u6587\u672c\u5728\u7a84\u5217\u91cc\u4f1a\u88ab\u622a\u65ad\uff0c\u4e14\u662f\u53f3\u5217\u6f5c\u5728\u6491\u5bbd\u6e90\uff09
    cmds.text(label=u"\u6ce8\u5c04\u540e\u672c\u63d2\u4ef6\u53ef\u5220\u9664", align="left", width=1,
              font="smallPlainLabelFont")
    cmds.text(label=u"2018~2024 \u5168\u7248\u672c\u751f\u6548", align="left", width=1,
              font="smallPlainLabelFont")
    cmds.setParent("..")
    cmds.setParent("..")


def _system_section(title):
    """\u7cfb\u7edf\u5c5e\u6027\u5206\u7ec4\uff1a\u4e24\u4e2a\u68c0\u67e5\u6309\u94ae + \u7ed3\u679c\u6846\uff0c\u9ed8\u8ba4\u6298\u53e0\u3002"""
    SYSTEM_FIELDS.clear()
    cmds.frameLayout(label=title, collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    _ui_btn_row([(u"\u5355\u4f4d\u68c0\u67e5", _check_units), (u"\u81ea\u52a8\u4fdd\u5b58", _check_autosave)])
    SYSTEM_FIELDS["result"] = cmds.textField(
        text=u"\u2014", editable=False, width=188, backgroundColor=COLORS["info"])
    cmds.setParent("..")
    cmds.setParent("..")


def _section(title, items, extra_button=None, gap_control=False):
    """\u68c0\u6d4b\u5206\u7ec4\uff1a\u4e00\u4e2a frameLayout\uff0c\u5185\u542b\u5404\u68c0\u6d4b\u9879\u884c\uff1bextra_button \u4e3a\u53ef\u9009\u7684
    (label, command) \u5143\u7ec4\uff0c\u6216\u82e5\u5e72\u4e2a\u8fd9\u6837\u7684\u5143\u7ec4\u7ec4\u6210\u7684\u5217\u8868\u3002

    \u5b64\u7acb2U\u91cd\u53e0/\u5b64\u7acb\u53e0\u52a0\u9762\u5206\u522b\u5e76\u5165 UV/\u6a21\u578b\u7f51\u683c\u5206\u7ec4\uff0c\u4e0d\u5355\u72ec\u5f00 frame\u3002
    extra_button \u652f\u6301\u4f20\u5217\u8868\uff0c\u4fbf\u4e8e\u5b64\u7acb\u6309\u94ae\u65c1\u5e76\u5217\u300c\u6062\u590d\u663e\u793a\u300d\u6309\u94ae\u3002
    \u989d\u5916\u6309\u94ae\u6bcf\u4e24\u4e2a\u4e00\u884c\u5de6\u53f3\u5e76\u6392\uff0c\u8282\u7701\u4e0a\u4e0b\u7a7a\u95f4\u3002
    gap_control=True \u65f6\u5728 UV \u5206\u7ec4\u63d2\u5165\u300c\u95f4\u8ddd\u50cf\u7d20\u300d\u4e0b\u62c9\uff0c\u5207\u6362\u5373\u65f6\u6362\u7b97\u3002"""
    cmds.frameLayout(label=title, collapsable=True, collapse=False, marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=2)
    for key, label, kind, func, _grp in items:
        if kind == "axis":
            # \u6a21\u578b\u8f74\u5c5e\u6027\uff1a\u6807\u9898\u6309\u94ae + X/Y/Z \u4e09\u7ec4\u5e76\u6392\u4e00\u6392\uff08\u539f\u4e09\u884c\u6539\u4e00\u6392\u7701\u5782\u76f4\u7a7a\u95f4\uff09
            cmds.button(label=label, width=64, align="left",
                        command=lambda x: _run_axis())
            # 3 \u4e2a X/Y/Z \u683c\u5b50\u7528 formLayout \u767e\u5206\u6bd4\u4e09\u7b49\u5206\u3002
            # \u7528 rowLayout(3\u5217, adjustableColumn=3) \u4f1a\u8ba9\u7b2c 3 \u5217\u5403\u6389\u5168\u90e8\u591a\u4f59\u5bbd\u5ea6\uff0c
            # \u7a97\u53e3\u62c9\u5bbd\u540e Z \u503c\u6846\u88ab\u62c9\u6210 X/Y \u7684\u4e09\u500d\u5bbd\u3002
            # \u6bcf\u683c\u9501 33/67 \u8fb9\u754c\u3001\u968f\u7a97\u53e3\u7b49\u6bd4\u7f29\u653e\u3001\u4e09\u6846\u59cb\u7ec8\u7b49\u5bbd\u3002
            axis_form = cmds.formLayout()
            axis_cells = []
            for axis in ("x", "y", "z"):
                # \u6bcf\u683c\u5185\u5d4c 2 \u5217\uff08\u6807\u7b7e+\u503c\uff09\uff0cadjustableColumn=2 \u8ba9\u503c\u6846\u586b\u6ee1\u683c\u5b50\u3002
                cell = cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                                      columnWidth2=(20, 42),
                                      columnAttach=[(1, "left", 0), (2, "left", 2)])
                cmds.text(label=axis.upper(), backgroundColor=AXIS_COLORS[axis],
                          width=20, align="center")
                AXIS_FIELDS[axis] = cmds.textField(
                    text=u"\u2014", editable=False, width=42,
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
        RESULT_FIELDS[key] = cmds.textField(text=u"\u2014", editable=False, width=122,
                                           backgroundColor=COLORS["info"])
        cmds.setParent("..")
    if gap_control:
        # \u5206\u8fa8\u7387\u4e0b\u62c9 + \u9608\u503c\u6d6e\u70b9\u6846 + \u8ddf\u968f\u9884\u8bbe\u5f00\u5173
        default_idx = UV_GAP_TEX_OPTIONS.index(int(UV_GAP_TEX_DEFAULT))
        cmds.rowLayout(numberOfColumns=2, adjustableColumn=2, columnWidth2=(64, 122),
                       columnAttach=[(1, "left", 0), (2, "left", 2)])
        cmds.text(label=u"  \u8d34\u56fe\u5206\u8fa8\u7387:", align="left", width=64)
        GAP_FIELDS["tex_px"] = cmds.optionMenu(
            width=122, changeCommand=_gap_tex_changed)
        for px in UV_GAP_TEX_OPTIONS:
            cmds.menuItem(label=u"%d" % px)
        cmds.optionMenu(GAP_FIELDS["tex_px"], edit=True, select=default_idx + 1)
        cmds.setParent("..")
        # \u9608\u503c\u884c\uff1a\u624b\u586b\u9608\u503c + \u8ddf\u968f\u9884\u8bbe\u52fe\u9009\uff08\u624b\u52a8\u6539\u9608\u503c\u4f1a\u81ea\u52a8\u53d6\u6d88\u8ddf\u968f\uff09
        cmds.rowLayout(numberOfColumns=3, adjustableColumn=2,
                       columnWidth3=(64, 56, 62),
                       columnAttach=[(1, "left", 0), (2, "left", 2), (3, "left", 2)])
        cmds.text(label=u"  \u9608\u503c\u50cf\u7d20:", align="left", width=64)
        GAP_FIELDS["px_thr"] = cmds.floatField(
            value=UV_GAP_PX_VALUE, minValue=0.0, maxValue=64.0, precision=1,
            width=56, changeCommand=_gap_thr_changed)
        GAP_FIELDS["follow"] = cmds.checkBox(
            label=u"\u8ddf\u968f\u9884\u8bbe", value=UV_GAP_FOLLOW,
            changeCommand=_gap_follow_toggle)
        cmds.setParent("..")
    if extra_button:
        btns = [extra_button] if isinstance(extra_button, tuple) and len(extra_button) == 2 \
            and callable(extra_button[1]) else list(extra_button)
        # \u989d\u5916\u6309\u94ae\u6bcf\u4e24\u4e2a\u4e00\u884c\u5de6\u53f3\u5e76\u6392\uff1bcolumnWidth2 \u5fc5\u987b\u6070\u597d\u4e24\u4e2a int\uff0c
        # \u5426\u5219 Maya2018 rowLayout \u62a5 TypeError\u3002
        for row_start in range(0, len(btns), 2):
            pair = btns[row_start:row_start + 2]
            _ui_btn_row(pair)
    cmds.setParent("..")
    cmds.setParent("..")


def _tool_section(title):
    """\u5e38\u7528\u5de5\u5177\u5206\u7ec4\uff1a2 \u5217\u6309\u94ae\uff0c\u5947\u6570\u65f6\u672b\u884c\u5355\u5217\uff1b\u6bcf\u4e2a\u6309\u94ae\u76f4\u63a5\u8c03\u7528\u5bf9\u5e94\u5de5\u5177\uff0c\u65e0\u7ed3\u679c\u6846\u3002
    \u9ed8\u8ba4\u6298\u53e0\uff0c\u5c55\u5f00\u540e\u529f\u80fd\u4e0d\u53d8\u3002\u5b64\u7acb\u53e0\u52a0\u9762/\u5b64\u7acb2U\u91cd\u53e0\u5df2\u79fb\u51fa\u672c\u7ec4\u3002
    \u8bb0\u5f55\u6309\u94ae\u540d\u4f9b toggle \u5de5\u5177\u5237\u65b0\u6587\u5b57\uff1b\u521d\u59cb\u5316\u65f6\u6309 Maya \u771f\u5b9e\u72b6\u6001\u8bbe\u300c\u663e\u793a/\u9690\u85cf\u9876\u70b9\u6cd5\u7ebf\u300d\u3002"""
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
                label = (u"\u9690\u85cf\u9876\u70b9\u6cd5\u7ebf" if _VERTEX_NORMALS_SHOWN else u"\u663e\u793a\u9876\u70b9\u6cd5\u7ebf")
            specs.append((label, lambda x, k=idx: _run_tool(k)))
        btns = _ui_btn_row(specs)
        for i, btn in enumerate(btns):
            TOOL_BUTTONS[row_start + i] = btn
    cmds.setParent("..")
    cmds.setParent("..")


def _fwn_capture_toggle(*_args):
    """\u6355\u6349\u6700\u5927\u9762\u5f00 \u2192 \u4e3b\u5bfc\u9762\u79ef\u6bd4\u7981\u7528\uff1b\u5173 \u2192 \u6309\u4e3b\u5bfc\u5f00\u5173\u51b3\u5b9a\u3002"""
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
    """IFW_HN \u786c\u5316\u5f00 \u2192 \u542f\u7528 hn \u53c2\u6570\u3001\u7981\u7528\u539f\u53e3\u5f84\u53c2\u6570\uff08\u4e8c\u8005\u4e92\u65a5\uff09\uff1b
    \u5173 \u2192 \u53cd\u4e4b\u3002\u907f\u514d\u4e24\u5957\u53e3\u5f84\u6df7\u6dc6\u3002"""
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
    # \u539f\u53e3\u5f84\u53c2\u6570\u5728 hn \u6a21\u5f0f\u4e0b\u7981\u7528
    for k in ("use_area", "use_angle", "capture", "dominant", "auto_smooth"):
        if k in field:
            cmds.checkBox(field[k], edit=True, enable=not on)
    for k in ("ratio", "smooth_angle"):
        if k in field:
            cmds.floatField(field[k], edit=True, enable=not on)


def _fwn_apply_preset(*_args):
    """\u6309 optionMenu \u5f53\u524d\u9009\u4e2d\u9879\u628a\u53c2\u6570\u4e00\u952e\u5957\u7528\u5230\u5404\u63a7\u4ef6\uff0c\u5e76\u5237\u65b0 enable \u8054\u52a8\u3002
    \u9009\u62e9\u300cIFW\u6807\u51c6(\u63a8\u8350)\u300d\u5373\u5957\u7528\u5bf9\u9f50 IFW \u7684\u9ed8\u8ba4\u53c2\u6570\u7ec4\u5408\u3002
    \u652f\u6301\u300cIFW_HN\u786c\u5316\u300d\u9884\u8bbe\u7684 hn_* \u5b57\u6bb5\uff08\u5176\u4f59\u9884\u8bbe .get \u9ed8\u8ba4\u5173\u95ed\uff09\u3002"""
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
    # hn_* \u5b57\u6bb5\uff08\u4ec5 IFW_HN \u9884\u8bbe\u5e26\uff09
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
    # \u5237\u65b0\u4e92\u65a5/\u8054\u52a8 enable\uff08hn \u6a21\u5f0f\u4e0e\u539f\u53e3\u5f84\u4e92\u65a5\uff1b\u6355\u6349\u2192\u4e3b\u5bfc\u7981\u7528\uff1b\u81ea\u52a8\u8f6f\u8fb9\u2192\u89d2\u5ea6\u7981\u7528\uff09
    _fwn_hn_toggle()
    _fwn_capture_toggle()
    _fwn_auto_toggle()


def _normal_section(title):
    """\u6cd5\u7ebf\u5206\u7ec4\uff1a\u7ef4\u514b\u6258\u53e3\u5f84\u7684\u52a0\u6743\u53c2\u6570 + \u751f\u6210/\u6e05\u9664\u6309\u94ae + \u7ed3\u679c\u53cd\u9988\u3002\u9ed8\u8ba4\u6298\u53e0\u3002"""
    cmds.frameLayout(label=title, collapsable=True, collapse=True, marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    # \u53c2\u6570\u9884\u8bbe\u4e0b\u62c9\uff1a\u4e00\u952e\u5957\u7528 IFW\u6807\u51c6/\u6e29\u548c/\u5f3a\u529b \u4e09\u7ec4\u5df2\u9a8c\u8bc1\u53c2\u6570\u7ec4\u5408
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                   columnWidth2=(64, 122),
                   columnAttach=[(1, "left", 0), (2, "left", 2)])
    cmds.text(label=u"  \u53c2\u6570\u9884\u8bbe:", align="left", width=64)
    NORMAL_FIELDS["preset"] = cmds.optionMenu(
        width=122, changeCommand=_fwn_apply_preset)
    for _label, _cfg in FWN_PRESETS:
        cmds.menuItem(label=_label)
    cmds.setParent("..")
    NORMAL_FIELDS["use_area"] = cmds.checkBox(
        label=u"\u6309\u9762\u79ef\u52a0\u6743", value=True, align="left")
    NORMAL_FIELDS["use_angle"] = cmds.checkBox(
        label=u"\u6309\u9876\u70b9\u5904\u5939\u89d2\u52a0\u6743", value=False, align="left")
    # \u957f\u6807\u7b7e\u7f29\u77ed + annotation \u4fdd\u7559\u8bf4\u660e\uff1bMaya checkBox \u65e0 wordWrap\uff0c
    # \u957f label \u4f1a\u6491\u5bbd columnLayout \u5bfc\u81f4\u53f3\u5217\u5c55\u5f00\u65f6\u6574\u7a97\u53f3\u6269\u3002
    NORMAL_FIELDS["capture"] = cmds.checkBox(
        label=u"\u6355\u6349\u6700\u5927\u9762", annotation=u"\u6355\u6349\u6700\u5927\u9762(\u5f7b\u5e95\u6d88\u9664\u5927\u5e73\u9762\u5f27\u5ea6)",
        value=False, align="left", changeCommand=_fwn_capture_toggle)
    NORMAL_FIELDS["dominant"] = cmds.checkBox(
        label=u"\u4e3b\u5bfc\u9762\u79ef\u6bd4", annotation=u"\u4e3b\u5bfc\u9762\u79ef\u6bd4(\u6e29\u548c\u6a21\u5f0f)",
        value=False, align="left", enable=True, changeCommand=_fwn_dominant_toggle)
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                   columnWidth2=(94, 94),
                   columnAttach=[(1, "left", 0), (2, "left", 2)])
    cmds.text(label=u"  \u4e3b\u5bfc\u9762\u79ef\u6bd4\u9608\u503c:", align="left")
    NORMAL_FIELDS["ratio"] = cmds.floatField(
        value=FWN_DOMINANT_RATIO_DEFAULT, minValue=0.1, precision=1, enable=False, width=94)
    cmds.setParent("..")
    NORMAL_FIELDS["auto_smooth"] = cmds.checkBox(
        label=u"\u81ea\u52a8\u8f6f\u8fb9", annotation=u"\u81ea\u52a8\u8f6f\u8fb9(\u76f8\u90bb\u9762\u5939\u89d2\u2264\u9608\u503c\u89c6\u4e3a\u5e73\u6ed1)",
        value=FWN_AUTO_SMOOTH_DEFAULT, align="left", changeCommand=_fwn_auto_toggle)
    cmds.rowLayout(numberOfColumns=2, adjustableColumn=2,
                   columnWidth2=(94, 94),
                   columnAttach=[(1, "left", 0), (2, "left", 2)])
    cmds.text(label=u"  \u81ea\u52a8\u8f6f\u8fb9\u89d2\u5ea6\u9608\u503c:", align="left")
    NORMAL_FIELDS["smooth_angle"] = cmds.floatField(
        value=FWN_SMOOTH_ANGLE_DEFAULT, minValue=0.0, maxValue=180.0,
        precision=1, width=94)
    cmds.setParent("..")
    # IFW_HN \u786c\u5316\u53c2\u6570\u533a\uff08\u9ed8\u8ba4\u5173\u95ed\uff0c\u4e0e\u539f\u53e3\u5f84\u4e92\u65a5\uff09
    NORMAL_FIELDS["hn_mode"] = cmds.checkBox(
        label=u"IFW_HN\u786c\u5316", annotation=u"IFW_HN\u786c\u5316(\u8fd1\u4f3c\u5b9e\u73b0,\u9700\u9ed1\u76d2\u9a8c\u8bc1)",
        value=False, align="left", changeCommand=_fwn_hn_toggle)
    _hn_specs = (
        (u"  \u9762\u79ef\u6743\u91cd(\u6307\u6570):", "hn_area_power", FWN_HN_AREA_POWER_DEFAULT, 1, 0.0, None),
        (u"  \u4e3b\u5bfc\u500d\u6570:", "hn_dominant_mult", FWN_HN_DOMINANT_MULT_DEFAULT, 2, 0.0, None),
        (u"  \u9762\u79ef\u500d\u6570:", "hn_area_mult", FWN_HN_AREA_MULT_DEFAULT, 2, 1.0, None),
        (u"  \u786c\u8fb9\u89d2\u5ea6:", "hn_follow_angle", FWN_HN_FOLLOW_ANGLE_DEFAULT, 1, 0.0, 180.0),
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
        label=u"\u5c0f\u5012\u89d2\u8ddf\u76f8\u90bb\u5927\u9762", value=FWN_HN_FOLLOW_DEFAULT, align="left", enable=False)
    _ui_btn_row([(u"\u751f\u6210\u52a0\u6743\u6cd5\u7ebf", lambda x: _run_normal("generate")),
                 (u"\u6e05\u9664\u7528\u6237\u6cd5\u7ebf", lambda x: _run_normal("clear"))])
    # IFW_HN \u5269\u4f59\u4e09\u9879\u529f\u80fd\uff08\u6bcf\u4e2a\u72ec\u7acb\u6298\u53e0\uff0c\u9ed8\u8ba4\u6536\u8d77\uff0c\u4e0d\u6491\u9ad8\u7a97\u53e3\uff09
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

    # \u6cd5\u7ebf\u4f20\u9012
    cmds.frameLayout(label=u"\u6cd5\u7ebf\u4f20\u9012", collapsable=True, collapse=True,
                     marginWidth=6, marginHeight=4)
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    NORMAL_FIELDS["transfer_src"] = []
    cmds.button(label=u"\u62fe\u53d6\u6e90\u6a21\u578b", command=_fwn_pick_source)
    NORMAL_FIELDS["transfer_local"] = cmds.checkBox(
        label=u"\u6309\u5404\u81ea\u5750\u6807\u8f74\u5bf9\u9f50", value=True, align="left")
    NORMAL_FIELDS["transfer_smooth"] = cmds.checkBox(
        label=u"\u540c\u65f6\u4f20\u9012\u5149\u6ed1\u7ec4", annotation=u"\u540c\u65f6\u4f20\u9012\u5149\u6ed1\u7ec4(\u9700\u62d3\u6251\u4e00\u81f4)",
        value=False, align="left")
    _field_row(u"  \u641c\u7d22\u534a\u5f84:", "transfer_radius", 0.0, 2, 0.0)
    _field_row(u"  \u6df7\u5408 %:", "transfer_blend", 100.0, 1, 0.0, 100.0)
    cmds.button(label=u"\u4f20\u9012\u6cd5\u7ebf",
                command=lambda x: _run_normal("transfer"))
    cmds.setParent("..")
    cmds.setParent("..")
    NORMAL_FIELDS["result"] = cmds.textField(
        text=u"\u2014", editable=False, width=188, backgroundColor=COLORS["info"])
    cmds.setParent("..")
    cmds.setParent("..")


def _clear_all_fields():
    """\u96c6\u4e2d\u6e05\u7406\u5168\u90e8 UI \u63a7\u4ef6\u5f15\u7528\u5b57\u5178\uff0c\u907f\u514d\u65b0\u589e\u5206\u7ec4\u65f6\u6f0f clear\u3002"""
    for d in (RESULT_FIELDS, GAP_FIELDS, SYSTEM_FIELDS, VIRUS_FIELDS,
              AXIS_FIELDS, TOOL_BUTTONS, NORMAL_FIELDS, OPT_FIELDS):
        d.clear()


def build_ui():
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW)
    _clear_all_fields()
    # \u5de6\u53f3\u5404\u81ea\u72ec\u7acb\u4e00\u5217\uff0c\u4e00\u8fb9\u6298\u53e0\u4e0d\u5f71\u54cd\u53e6\u4e00\u8fb9\uff1b\u4e24\u5217\u5404\u5360 50% \u968f\u7a97\u53e3\u7b49\u6bd4\u7f29\u653e\u3002
    # \u9876\u90e8\u4e09\u6309\u94ae\u5355\u72ec\u4e00\u4e2a form\uff0cattachPosition 33/67 \u4e09\u7b49\u5206\uff0c\u968f\u7a97\u53e3\u7b49\u8ddd\u3002
    cmds.window(WINDOW, title=TITLE, widthHeight=(400, 760), sizeable=True)
    main = cmds.formLayout()

    # ---- \u9876\u90e8\u6309\u94ae\u884c\uff1a\u4e09\u7b49\u5206\u7b49\u8ddd ----
    btn_form = cmds.formLayout()
    b1 = cmds.button(label=u"UV\u68c0\u67e5", command=lambda x: _run_uv())
    b2 = cmds.button(label=u"\u68c0\u67e5\u6a21\u578b", command=lambda x: _run_all())
    b3 = cmds.button(label=u"\u6e05\u7a7a\u7ed3\u679c", command=lambda x: _clear())
    cmds.formLayout(btn_form, edit=True,
                    attachForm=[(b1, "top", 0), (b1, "left", 0), (b1, "bottom", 0),
                                (b2, "top", 0), (b2, "bottom", 0),
                                (b3, "top", 0), (b3, "right", 0), (b3, "bottom", 0)],
                    attachPosition=[(b1, "right", 2, 33), (b2, "left", 2, 33),
                                    (b2, "right", 2, 67), (b3, "left", 2, 67)])
    cmds.setParent("..")

    # ---- \u5de6\u5217\uff1aUV / \u5750\u6807 / \u5e38\u7528\u5de5\u5177 / \u7cfb\u7edf\u5c5e\u6027 ----
    # \u4e24\u5217\u7b49\u6bd4\u7f29\u653e\uff08adjustableColumn=True\uff09\u2014\u2014\u56fa\u5b9a\u5217\u5bbd\u4f1a\u5bfc\u81f4\u4e24\u5217\u94fa\u4e0d\u6ee1\u7a97\u53e3\u3001
    # \u53f3\u4fa7\u7559\u767d\uff0c\u89c2\u611f\u66f4\u5dee\u3002\u6491\u5bbd\u5143\u51f6\u662f\u957f\u6309\u94ae\u6587\u5b57\uff0c\u5df2\u901a\u8fc7\u7f29\u77ed\u6309\u94ae\u6587\u5b57\u89e3\u51b3\uff0c
    # \u65e0\u9700\u727a\u7272\u5e03\u5c40\u3002
    left_col = cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    _section(u"UV", _items_of_group("uv"), gap_control=True,
             extra_button=[(u"\u5b64\u7acb2U\u91cd\u53e0", lambda x: _run_isolate("uv2")),
                           (u"\u6062\u590d\u663e\u793a",   lambda x: _run_restore())])
    _section(u"\u5750\u6807", _items_of_group("coord"))
    _tool_section(u"\u5e38\u7528\u5de5\u5177")
    _system_section(u"\u7cfb\u7edf\u5c5e\u6027")
    _optimize_section(u"\u4e13\u4e1a\u4f18\u5316")
    cmds.setParent("..")

    # ---- \u53f3\u5217\uff1a\u6a21\u578b\u7f51\u683c / \u6750\u8d28 / \u6cd5\u7ebf / \u75c5\u6bd2\u9632\u62a4 ----
    right_col = cmds.columnLayout(adjustableColumn=True, rowSpacing=3)  # \u4e24\u5217\u7b49\u6bd4\u7f29\u653e
    _section(u"\u6a21\u578b\u7f51\u683c", _items_of_group("mesh"),
             extra_button=[(u"\u5b64\u7acb\u53e0\u52a0\u9762", lambda x: _run_isolate("face")),
                           (u"\u6062\u590d\u663e\u793a",   lambda x: _run_restore())])
    _section(u"\u6750\u8d28", _items_of_group("mat"))  # \u672a\u7528\u6750\u8d28\u7403/\u6750\u8d28\u8d34\u56fe/\u6750\u8d28\u7c7b\u578b
    _normal_section(u"\u6cd5\u7ebf")
    _virus_section(u"\u75c5\u6bd2\u9632\u62a4")  # \u6700\u672b\uff0c\u9ed8\u8ba4\u6298\u53e0
    cmds.setParent("..")

    # \u4e24\u5217\u90fd\u7528 attachPosition \u5bf9\u79f0\u9501 50%\uff0c\u4e2d\u95f4\u95f4\u8ddd 12px\uff08\u5de6\u5217\u53f3\u8fb9\u754c -6 / \u53f3\u5217\u5de6\u8fb9\u754c +6\uff09\u3002
    # \u7528 attachControl left + attachForm right \u5199\u53f3\u5217\u4f1a\u8ba9\u53f3\u8fb9\u8ddd\u88ab\u5403\u6389\u3001
    # \u7ed3\u679c\u6846\u8d34\u5230\u7a97\u53e3\u8fb9\u7f18\u3002
    # \u4e24\u5217\u9ad8\u5ea6\u72ec\u7acb\uff1a\u4e00\u8fb9\u6298\u53e0\u53ea\u6539\u81ea\u5df1\u8fd9\u5217\uff0c\u53e6\u4e00\u8fb9\u4e0d\u52a8\u3002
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
    """\u5e38\u89c4\u7248 shelf \u6309\u94ae\u5165\u53e3\u3002\u7a97\u53e3\u5df2\u5f00\u5219\u524d\u7f6e/\u6062\u590d\uff0c\u672a\u5f00\u5219\u91cd\u5efa\u3002\u4f9b install \u7248\u8c03\u7528\u3002"""
    try:
        if cmds.window(WINDOW, exists=True):
            cmds.showWindow(WINDOW)   # \u5df2\u5b58\u5728\u5219\u663e\u793a\uff08Maya \u4f1a\u81ea\u52a8\u524d\u7f6e\uff09
            return
    except Exception:
        pass
    build_ui()


def onMayaDroppedPythonFile(*args):
    # \u53ea\u6709 pyc \u91cc\u8bb0\u5f55\u7684\u6e90\u7801 mtime \u4e0e\u5f53\u524d .py \u4e0d\u4e00\u81f4\u65f6\u624d\u63d0\u793a\u3002
    # \u6bd4\u8f83 pyc \u6587\u4ef6\u81ea\u8eab mtime \u4f1a\u8bef\u62a5\u2014\u2014\u65b0\u751f\u6210\u7684 pyc \u6c38\u8fdc\u8f83\u65b0\uff0c\u6bcf\u6b21\u62d6\u5165\u90fd\u63d0\u793a\u3002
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
                    cmds.warning(u"\u63d0\u793a: BeginnerTool.pyc \u4e0e\u5f53\u524d\u6e90\u7801\u4e0d\u5339\u914d,\u8bf7\u5220\u9664\u540e\u91cd\u65b0\u62d6\u5165")
    except Exception:
        pass
    build_ui()
    # \u63d2\u4ef6\u665a\u4e8e\u75c5\u6bd2\u8fdb\u573a\uff0c\u62d6\u5165\u8fd9\u4e00\u523b\u5148\u505a\u4e00\u6b21\u5e94\u6025\u6e05\u573a
    try:
        _virus_emergency()
    except Exception:
        pass
