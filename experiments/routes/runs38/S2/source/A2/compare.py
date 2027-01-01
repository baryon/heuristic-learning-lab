"""以固定公开模拟抽样复算父版。"""
import check
import runpy
import types
check.p = types.SimpleNamespace(**runpy.run_path('0/policy.py'))
check.check(64,8163)
