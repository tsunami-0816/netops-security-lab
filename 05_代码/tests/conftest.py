# -*- coding: utf-8 -*-
"""pytest 公共配置：定位项目目录与产物。"""
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
PROJECT = CODE.parent
DATA = PROJECT / "data"
EVID = PROJECT / "evidence"
if str(CODE) not in sys.path:
    sys.path.insert(0, str(CODE))