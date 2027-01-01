"""Assemble a trusted judge and separate public instructions without exposing the law family in solver packets."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
T = ROOT/"task"
T.mkdir(exist_ok=True)
author = ROOT/"author"
info = json.loads((author/"public.json").read_text())
info.update(width=9,height=7,limit=8,
    legend="""RGB24 9×7 像素，每行连续排列，行号 x 从上到下 0..6。第 x 行前七列对应第二刻度 y 从左至右 0..6，位置号 j=7*x+y。未知读数为 #142337，已测读数 z 用 RGB(40+20*z,190,156)。第八列为该行独立目标 t，用 RGB(40+20*t,158,230)。第九列整列为档位，标准 #BAD6FF，压力 #FFBE68。坐标从零起。""",
    rules=info.pop("description")+"""
每台设备有一张稳定但未知的 7×7 整数响应面，每格读数 0..9。每局独立换新设备。历史材料给出 24 台退役设备的完整标定表，评测设备不与其重复。两档设备分布相同。每行目标独立均匀取 0..9，与设备无关。开局已知两次生产记录。生产记录按位置权重不放回抽取，标准权重为 (4-abs(x-3))*(4-abs(y-3))，压力只在 x 和 y 均为 2..4 的九格内均匀抽取。
收到两个读数后，可再取得七个，随后结算。每次只新增一个，观测保留全部已测值。采样后无设备改变。每次调用都返回 ([p,table,controls],简短中文说明)，其中 table 是长度 49 的整数列表，按位置号排全体预测读数，包含已知位置。controls 为长度 7 的整数列表，按行指定刻度 y，范围 0..6。每步都须先预测再见新读数。前七步 p 按分组决定，主动组填尚未见过的位置号，被动组填 -1 让设备追加自然生产记录，随机组填 -2 由主机对全部未测位置均匀抽样。第八步已有九个读数，所有组 p 都必须为 -3，提交终版。不得在同一局换组。
研究首要目标为终版 49 格全对，其次提高未测格正确数。另测控制。对每行 x，选定刻度的实际读数与目标的绝对差达到本行最小值即算命中，允许并列。最终控制命中 k 行，得分为 100*k//7，至少六行获胜。预测和控制分别核算。""")
(T/"task.json").write_text(json.dumps(info,ensure_ascii=False,indent=2)+"\n")
(T/"judge.py").write_text((author/"private.py").read_text()+"\n\n"+(ROOT/"channel.py").read_text())
