#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 9 篇公众号封面（2.35:1 与 1:1 两种规格）的 HTML 模板，再用 playwright 截图。"""
import os
import subprocess

OUT = "/Users/borfyqiu/Desktop/self/qiubohong.github.io/source/source/_wechat/aisdlc/cover"

INK = "#1e1f23"
TITLE = "#23251d"
BODY = "#4d4f46"
MUTED = "#65675e"
FAINT = "#9ea096"
LINE = "#bfc1b7"
PAPER = "#fdfdf8"
OLIVE = "#eeefe9"
ORANGE = "#ed7b2f"

EPS = [
    ("00", "代码不再是瓶颈", "AI 时代下研发的真实瓶颈", "2026.09.01"),
    ("01", "七层骨架", "AI 研发平台的 7 层能力", "2026.09.03"),
    ("02", "从 Intent 到 Evidence", "可版本化的产物链路", "2026.09.05"),
    ("03", "让 Agent 少猜", "上下文工程落地", "2026.09.07"),
    ("04", "一个任务的一生", "Agent 运行时的执行机制", "2026.09.10"),
    ("05", "假绿色", "Test、Eval 与 Evidence 的分工", "2026.09.12"),
    ("06", "最小权限", "Agent 治理与行动边界", "2026.09.15"),
    ("07", "回流闭环", "线上数据如何回到研发", "2026.09.18"),
    ("08", "先跑通，再建平台", "四周单仓库试点方案", "2026.09.17"),
]

MOTIF = {
    "00": '''<svg width="100%" height="100%" viewBox="0 0 200 120" fill="none">
      <rect x="8" y="26" width="34" height="82" fill="#1e1f23" opacity="0.92"/>
      <rect x="56" y="74" width="34" height="34" fill="#ed7b2f"/>
      <rect x="104" y="62" width="34" height="46" fill="#bfc1b7"/>
      <rect x="152" y="56" width="34" height="52" fill="#bfc1b7"/>
    </svg>''',
    "01": '''<svg width="100%" height="100%" viewBox="0 0 200 120" fill="none">
      <rect x="4" y="14" width="192" height="9" fill="#1e1f23"/>
      <rect x="4" y="28" width="192" height="9" fill="#bfc1b7"/>
      <rect x="4" y="42" width="192" height="9" fill="#bfc1b7"/>
      <rect x="4" y="56" width="192" height="9" fill="#ed7b2f"/>
      <rect x="4" y="70" width="192" height="9" fill="#bfc1b7"/>
      <rect x="4" y="84" width="192" height="9" fill="#bfc1b7"/>
      <rect x="4" y="98" width="192" height="9" fill="#1e1f23"/>
    </svg>''',
    "02": '''<svg width="100%" height="100%" viewBox="0 0 200 120" fill="none">
      <line x1="20" y1="60" x2="180" y2="60" stroke="#1e1f23" stroke-width="1.5"/>
      <rect x="8" y="48" width="24" height="24" fill="#1e1f23"/>
      <rect x="52" y="48" width="24" height="24" fill="#fdfdf8" stroke="#1e1f23" stroke-width="1.5"/>
      <rect x="96" y="48" width="24" height="24" fill="#ed7b2f"/>
      <rect x="140" y="48" width="24" height="24" fill="#fdfdf8" stroke="#1e1f23" stroke-width="1.5"/>
      <rect x="172" y="48" width="24" height="24" fill="#bfc1b7"/>
    </svg>''',
    "03": '''<svg width="100%" height="100%" viewBox="0 0 200 120" fill="none">
      <circle cx="24" cy="26" r="4" fill="#bfc1b7"/><circle cx="62" cy="14" r="4" fill="#bfc1b7"/>
      <circle cx="104" cy="30" r="4" fill="#bfc1b7"/><circle cx="150" cy="18" r="4" fill="#bfc1b7"/>
      <circle cx="30" cy="72" r="4" fill="#bfc1b7"/><circle cx="78" cy="84" r="4" fill="#bfc1b7"/>
      <circle cx="128" cy="70" r="4" fill="#bfc1b7"/><circle cx="172" cy="86" r="4" fill="#bfc1b7"/>
      <circle cx="104" cy="54" r="11" fill="#ed7b2f"/>
      <line x1="24" y1="26" x2="104" y2="54" stroke="#1e1f23" stroke-width="1"/><line x1="62" y1="14" x2="104" y2="54" stroke="#1e1f23" stroke-width="1"/>
      <line x1="150" y1="18" x2="104" y2="54" stroke="#1e1f23" stroke-width="1"/><line x1="128" y1="70" x2="104" y2="54" stroke="#1e1f23" stroke-width="1"/>
      <line x1="78" y1="84" x2="104" y2="54" stroke="#1e1f23" stroke-width="1"/>
    </svg>''',
    "04": '''<svg width="100%" height="100%" viewBox="0 0 200 120" fill="none">
      <circle cx="36" cy="60" r="13" fill="#1e1f23"/>
      <circle cx="86" cy="60" r="13" fill="#fdfdf8" stroke="#1e1f23" stroke-width="1.5"/>
      <circle cx="136" cy="60" r="13" fill="#ed7b2f"/>
      <circle cx="182" cy="60" r="9" fill="#fdfdf8" stroke="#1e1f23" stroke-width="1.5"/>
      <line x1="49" y1="60" x2="73" y2="60" stroke="#1e1f23" stroke-width="1.5"/>
      <line x1="99" y1="60" x2="123" y2="60" stroke="#1e1f23" stroke-width="1.5"/>
      <line x1="149" y1="60" x2="173" y2="60" stroke="#1e1f23" stroke-width="1.5"/>
      <path d="M136 88 Q136 108 86 108 Q36 108 36 88" stroke="#ed7b2f" stroke-width="1.5" fill="none" stroke-dasharray="4 4"/>
    </svg>''',
    "05": '''<svg width="100%" height="100%" viewBox="0 0 200 120" fill="none">
      <circle cx="64" cy="60" r="34" fill="none" stroke="#bfc1b7" stroke-width="2"/>
      <path d="M46 60 L60 74 L92 38" stroke="#1e1f23" stroke-width="5" fill="none" stroke-linecap="square"/>
      <line x1="112" y1="34" x2="186" y2="34" stroke="#ed7b2f" stroke-width="5"/>
      <line x1="112" y1="60" x2="160" y2="60" stroke="#bfc1b7" stroke-width="5"/>
      <line x1="112" y1="86" x2="176" y2="86" stroke="#bfc1b7" stroke-width="5"/>
    </svg>''',
    "06": '''<svg width="100%" height="100%" viewBox="0 0 200 120" fill="none">
      <rect x="16" y="26" width="168" height="70" fill="none" stroke="#1e1f23" stroke-width="1.5"/>
      <line x1="76" y1="26" x2="76" y2="96" stroke="#bfc1b7" stroke-width="1.5"/>
      <line x1="128" y1="26" x2="128" y2="96" stroke="#bfc1b7" stroke-width="1.5"/>
      <rect x="80" y="42" width="44" height="38" fill="#ed7b2f"/>
      <circle cx="102" cy="58" r="6" fill="#fdfdf8"/>
      <rect x="99" y="58" width="6" height="12" fill="#fdfdf8"/>
    </svg>''',
    "07": '''<svg width="100%" height="100%" viewBox="0 0 200 120" fill="none">
      <path d="M20 40 L170 40" stroke="#1e1f23" stroke-width="2"/>
      <path d="M164 32 L176 40 L164 48" stroke="#1e1f23" stroke-width="2" fill="none"/>
      <path d="M176 78 L26 78" stroke="#ed7b2f" stroke-width="2"/>
      <path d="M32 70 L20 78 L32 86" stroke="#ed7b2f" stroke-width="2" fill="none"/>
      <circle cx="20" cy="40" r="5" fill="#1e1f23"/>
      <circle cx="176" cy="78" r="5" fill="#ed7b2f"/>
      <line x1="98" y1="52" x2="98" y2="66" stroke="#bfc1b7" stroke-width="1.5"/>
    </svg>''',
    "08": '''<svg width="100%" height="100%" viewBox="0 0 200 120" fill="none">
      <rect x="10" y="90" width="36" height="20" fill="#1e1f23"/>
      <rect x="54" y="68" width="36" height="42" fill="#bfc1b7"/>
      <rect x="98" y="46" width="36" height="64" fill="#bfc1b7"/>
      <rect x="142" y="22" width="36" height="88" fill="#ed7b2f"/>
    </svg>''',
}


def wide(ep):
    no, head, sub, date = ep
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
  *{{margin:0;padding:0;box-sizing:border-box}}
  body{{width:900px;height:383px;overflow:hidden;font-family:'IBM Plex Sans','PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;background:{PAPER};}}
  .wrap{{position:relative;width:900px;height:383px;border:1px solid {LINE};background:{PAPER};overflow:hidden}}
  .padv{{padding:40px 44px 0}}
  .kicker{{display:flex;align-items:center;gap:9px}}
  .dot{{width:8px;height:8px;border-radius:50%;background:{INK}}}
  .kicker span{{font-size:12px;font-weight:800;letter-spacing:3px;color:{MUTED}}}
  .hr{{flex:1;height:1px;background:{LINE};margin:0 14px}}
  .date{{font-size:12px;color:{FAINT};font-variant-numeric:tabular-nums;letter-spacing:1px}}
  h1{{margin-top:30px;font-size:52px;line-height:1.1;letter-spacing:-2px;color:{TITLE};font-weight:800;max-width:540px}}
  .bars{{display:flex;align-items:center;gap:5px;margin-top:20px}}
  .bars i{{display:block;height:3px;border-radius:2px}}
  .sub{{margin-top:16px;font-size:17px;color:{BODY};letter-spacing:0.5px}}
  .prog{{display:flex;align-items:center;gap:6px;margin-top:34px}}
  .prog i{{display:block;width:13px;height:13px;background:#dcded5}}
  .prog i.on{{background:{ORANGE}}}
  .prog span{{margin-left:8px;font-size:11px;color:{FAINT};letter-spacing:1.5px;font-weight:600}}
  .foot{{position:absolute;left:0;right:0;bottom:0;height:58px;background:{INK};display:flex;align-items:center;justify-content:space-between;padding:0 44px}}
  .foot b{{color:#fff;font-size:12px;font-weight:700;letter-spacing:2px}}
  .foot em{{color:{ORANGE};font-style:normal;font-size:12px;font-weight:800;letter-spacing:2px}}
  .motif{{position:absolute;right:40px;top:104px;width:290px;height:170px}}
  .ep{{position:absolute;right:40px;top:20px;text-align:right}}
  .ep b{{font-size:13px;color:{FAINT};letter-spacing:4px;font-weight:800}}
</style></head><body><div class="wrap">
  <div class="padv">
    <div class="kicker"><div class="dot"></div><span>AI NATIVE SDLC · 重构 AI 研发流程</span><div class="hr"></div><div class="date">{date}</div></div>
    <h1>{head}</h1>
    <div class="bars"><i style="width:26px;background:{INK}"></i><i style="width:9px;background:{LINE}"></i><i style="width:9px;background:{LINE}"></i></div>
    <div class="sub">{sub}</div>
    <div class="prog">{"".join('<i class="on"></i>' if j==int(no) else '<i></i>' for j in range(9))}<span>全 9 篇 · 每篇一层能力</span></div>
  </div>
  <div class="ep"><b>EPISODE {no} / 08</b></div>
  <div class="motif">{MOTIF[no]}</div>
  <div class="foot"><b>第 {no} 篇 · 共 9 篇</b><em>QBORFY</em></div>
</div></body></html>'''


def square(ep):
    no, head, sub, date = ep
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
  *{{margin:0;padding:0;box-sizing:border-box}}
  body{{width:500px;height:500px;overflow:hidden;font-family:'IBM Plex Sans','PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif}}
  .wrap{{position:relative;width:500px;height:500px;border:1px solid {LINE};background:{PAPER};overflow:hidden;padding:34px}}
  .kicker{{display:flex;align-items:center;gap:8px}}
  .dot{{width:7px;height:7px;border-radius:50%;background:{INK}}}
  .kicker span{{font-size:10px;font-weight:800;letter-spacing:2px;color:{MUTED}}}
  h1{{margin-top:26px;font-size:44px;line-height:1.12;letter-spacing:-1.6px;color:{TITLE};font-weight:800}}
  .bars{{display:flex;align-items:center;gap:5px;margin-top:16px}}
  .bars i{{display:block;height:3px;border-radius:2px}}
  .sub{{margin-top:12px;font-size:14px;color:{BODY}}}
  .prog{{display:flex;align-items:center;gap:5px;margin-top:22px}}
  .prog i{{display:block;width:11px;height:11px;background:#dcded5}}
  .prog i.on{{background:{ORANGE}}}
  .motif{{position:absolute;left:34px;right:34px;bottom:92px;height:150px}}
  .foot{{position:absolute;left:0;right:0;bottom:0;height:48px;background:{INK};display:flex;align-items:center;justify-content:space-between;padding:0 34px}}
  .foot b{{color:#fff;font-size:10px;font-weight:700;letter-spacing:2px}}
  .foot em{{color:{ORANGE};font-style:normal;font-size:10px;font-weight:800;letter-spacing:2px}}
</style></head><body><div class="wrap">
  <div class="kicker"><div class="dot"></div><span>AI NATIVE SDLC · {no} / 08</span></div>
  <h1>{head}</h1>
  <div class="bars"><i style="width:22px;background:{INK}"></i><i style="width:8px;background:{LINE}"></i><i style="width:8px;background:{LINE}"></i></div>
  <div class="sub">{sub}</div>
  <div class="prog">{"".join('<i class="on"></i>' if j==int(no) else '<i></i>' for j in range(9))}</div>
  <div class="motif">{MOTIF[no]}</div>
  <div class="foot"><b>重构 AI 研发流程</b><em>QBORFY</em></div>
</div></body></html>'''


def main():
    os.makedirs(OUT, exist_ok=True)
    for ep in EPS:
        no = ep[0]
        for kind, fn, w, h in (("wide", wide, 900, 383), ("sq", square, 500, 500)):
            hp = os.path.join(OUT, f"_tmp_{kind}_{no}.html")
            with open(hp, "w", encoding="utf-8") as f:
                f.write(fn(ep))
            png = os.path.join(OUT, f"cover_{no}_{kind}.png")
            subprocess.run(
                ["npx", "playwright", "screenshot",
                 f"--viewport-size={w},{h}", "--wait-for-timeout=300",
                 f"file://{hp}", png],
                check=True, capture_output=True,
            )
            os.remove(hp)
        print(f"cover {no} ok")


if __name__ == "__main__":
    main()
