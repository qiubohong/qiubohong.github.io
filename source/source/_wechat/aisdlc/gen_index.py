#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「重构 AI 研发流程」系列合集导读页（橄榄手记主题）。"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_gzh as b  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "09_系列合集_排版_橄榄手记(olive-journal).html")


def item_card(title, desc, accent=True):
    dot = b.ORANGE if accent else b.BODY
    return f'''<section style="margin-bottom:14px;">
      <p style="margin:0 0 6px;">
        <span style="display:inline-block;font-size:13px;font-weight:700;color:{b.TITLE};background:{b.TAGBG};padding:3px 10px;border-radius:999px;border:1px solid {b.LINE};">
          <span style="display:inline-block;width:6px;height:6px;background:{dot};border-radius:50%;margin-right:5px;vertical-align:middle;overflow:hidden;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span><span leaf="">&nbsp;{title}&nbsp;</span>
        </span>
      </p>
      <p style="font-size:13px;color:{b.BODY};margin:0;line-height:1.7;text-align:justify;">{b.leaf(desc)}</p>
    </section>'''


def cards_wrap(inner):
    return f'''<section style="margin-top:20px;">
  <section style="font-family:{b.FONT};">
    {inner}
  </section>
</section>'''


def list(items):
    lis = "".join(
        f'<li style="margin-bottom:7px;font-size:14px;color:{b.BODY};list-style-type:disc;text-align:justify;line-height:1.85;">'
        f'<section>{b.leaf(i)}</section></li>'
        for i in items
    )
    return f'''<section style="margin-top:20px;">
  <section style="font-family:{b.FONT};">
    <ul style="margin:0;padding-left:22px;line-height:1.75;list-style-position:outside;">{lis}</ul>
  </section>
</section>'''


def hero():
    dots = "".join(f'<i style="display:inline-block;width:9px;height:9px;background:{b.ORANGE if i==0 else b.LINE};border-radius:2px;margin-right:4px;font-size:0;line-height:0;overflow:hidden;"><span leaf="">&nbsp;</span></i>' for i in range(9))
    return f'''<section style="background:{b.PAPER};border:1px solid {b.LINE};border-radius:6px;overflow:hidden;font-family:{b.FONT};">
  <section style="padding:28px 24px 22px;">
    <section style="display:flex;align-items:center;gap:8px;margin-bottom:22px;">
      <span style="width:8px;height:8px;background:{b.INK};border-radius:50%;display:inline-block;overflow:hidden;vertical-align:middle;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
      <span style="font-size:10px;font-weight:700;letter-spacing:3px;color:{b.MUTED};">{b.leaf("AI NATIVE SDLC · 特辑")}</span>
      <span style="flex:1;height:1px;background:{b.LINE};display:inline-block;overflow:hidden;vertical-align:middle;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
      <span style="font-size:10px;color:{b.FAINT};font-weight:500;">{b.leaf("全 9 篇")}</span>
    </section>
    <p style="font-size:24px;font-weight:800;color:{b.TITLE};margin:0 0 10px;line-height:1.15;letter-spacing:-0.75px;">
      {b.leaf("重构 AI 研发流程")}<span style="color:{b.BODY};">{b.leaf("&nbsp;·&nbsp;")}</span><span style="border-bottom:3px solid {b.TAGBG};">{b.leaf("系列导读")}</span>
    </p>
    <section style="display:flex;align-items:center;gap:4px;margin-bottom:12px;">
      <span style="width:22px;height:3px;background:{b.INK};border-radius:2px;display:inline-block;overflow:hidden;vertical-align:middle;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
      <span style="width:8px;height:3px;background:{b.LINE};border-radius:2px;display:inline-block;overflow:hidden;vertical-align:middle;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
    </section>
    <p style="font-size:13px;color:{b.MUTED};margin:0 0 16px;line-height:1.75;">{b.leaf("从瓶颈诊断到单仓库试点：一条可以被设计、被验证的 AI 研发流水线。")}</p>
    <section style="margin:0;">{dots}</section>
  </section>
  <section style="background:{b.INK};padding:11px 24px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;">
    <p style="font-size:12px;color:rgba(255,255,255,0.92);margin:0;font-weight:600;">{b.leaf("代码不再是瓶颈，交付链路才是。")}</p>
    <section style="display:flex;gap:6px;flex-wrap:wrap;">
      <span style="background:{b.TAGBG};color:{b.TITLE};padding:3px 8px;border-radius:4px;font-size:8px;font-weight:700;border:1px solid {b.LINE};">{b.leaf("系列总览")}</span>
      <span style="background:{b.TAGBG};color:{b.TITLE};padding:3px 8px;border-radius:4px;font-size:8px;font-weight:700;border:1px solid {b.LINE};">{b.leaf("阅读顺序")}</span>
    </section>
  </section>
</section>'''


PRE = ("这套系列源自一个具体的追问：既然 Claude Code、Cursor 已经能写代码，"
       "为什么需求到上线的周期并没有明显缩短？九篇文章把 AI Native SDLC 一层层拆开，"
       "从瓶颈诊断、七层能力、产物链路，一直讲到运行时、验证、治理、生产反馈，"
       "最后落到一个真的能跑起来的单仓库试点。这不是工具测评，"
       "而是把「AI 参与研发」当成一条需要被设计和验证的流水线。")

GROUPS = [
    ("A", "认知与框架", [
        ("00 · 代码不再是瓶颈", "编码提速 75%、交付只快 30%。诊断需求、上下文、验证、审批、生产反馈五处的真实瓶颈。"),
        ("01 · 七层骨架", "L1 到 L7 逐层拆解：谁负责、输入输出是什么、哪些职责已有现成工具可以覆盖。"),
    ]),
    ("B", "交接与执行", [
        ("02 · 从 Intent 到 Evidence", "六类产物的字段、职责与血缘，把研发交接从聊天记录变成可版本化的工程对象。"),
        ("03 · 让 Agent 少猜", "仓库地图、结构图谱、语义检索、分层记忆与 Context Pack：上下文怎么供给才可信。"),
        ("04 · 一个任务的一生", "执行状态机、工具协议、失败分层返工、恢复与取消、预算限额，一份 execution-run 逐字段说明。"),
    ]),
    ("C", "验证与治理", [
        ("05 · 假绿色", "Test、任务 Eval、配置回归 Eval 与 Evidence 的分工，以及怎样防住「全部通过却出事」。"),
        ("06 · 最小权限", "Agent 独立身份、读写分权、沙箱与网络边界、secret 隔离，以及绑定运行的外部审批。"),
    ]),
    ("D", "生产与落地", [
        ("07 · 回流闭环", "确定性监控、只读诊断、预批准处置，让线上异常经去重归因后变成 Intent 与 Eval。"),
        ("08 · 先跑通，再建平台", "准备仓库、定任务、装上下文、受控执行、独立验证、审批发布、观察效果，四周试点方案。"),
    ]),
]


def main():
    parts = [hero()]
    parts.append(b.editors_note(
        f'<p style="margin:0;font-size:14px;line-height:1.9;color:{b.BODY};text-align:justify;">{b.leaf(PRE)}</p>',
        "0~8"))

    parts.append(b.section_title("01", "这套系列回答什么", "PROBLEM"))
    parts.append(b.para(b.leaf("整套内容围绕三个问题展开，顺序也按这三个问题推进。")))
    parts.append(cards_wrap("".join([
        item_card("为什么提效没有落到交付", "先看清瓶颈在哪，再决定建设什么，而不是先采购一套 AI 平台。"),
        item_card("Agent 参与研发需要哪些工程对象", "Intent、Spec、Plan、Task、Eval、Evidence，以及承载它们的上下文与运行时。"),
        item_card("怎么用最小代价跑通", "单仓库、一类任务、四周试点，先跑通再决定是否做平台。"),
    ])))

    parts.append(b.section_title("02", "九篇目录", "CONTENTS"))
    parts.append(b.para(b.leaf("按能力层递进排列。公众号「合集」功能已把这九篇收入同一合集，从第一篇开始读最顺。")))
    for _, gname, items in GROUPS:
        parts.append(b.h3_title(b.esc(gname)))
        parts.append(cards_wrap("".join(item_card(t, d, accent=(i == 0)) for i, (t, d) in enumerate(items))))

    parts.append(b.section_title("03", "适合谁读", "AUDIENCE"))
    parts.append(list([
        "正在让 Agent 改生产代码、但还没有评审与验证机制的技术负责人",
        "在评估「要不要自建 AI 研发平台」的架构师与平台团队",
        "被 AI 提效指标追着走，需要一套可解释度量口径的研发管理者",
        "正在做 Agent 产品、需要理解企业侧真实约束的工程师",
    ]))
    parts.append(b.para(b.leaf("如果你想要的是现成的 prompt 模板或工具排行榜，这套内容可能不合口味——它更关心流程、边界和证据。")))

    parts.append(b.section_title("04", "怎么读", "HOW TO READ"))
    parts.append(list([
        "时间有限：只读第 0、2、8 篇，先看诊断、交接物与落地方案。",
        "准备开始试点：按 0 到 8 顺序读，每篇末尾都有可直接用的清单与配置。",
        "只关心某层：第 3 篇上下文、第 4 篇运行时、第 5 篇验证、第 6 篇治理可单独抽读。",
    ]))

    parts.append(b.key_point(
        f'<strong style="color:{b.TITLE};border-bottom:3px solid {b.ORANGE};">{b.leaf("先跑通一类任务，再决定是否建设平台。")}</strong>'
        f'<span leaf="">&nbsp;九篇的终点不是一套架构图，而是一个能暂停、能回滚、能被度量的最小系统。</span>'
    ))

    parts.append(b.ending({"takeaway": "把它当成一条流水线来设计，而不是当成一个模型来使用。"}))
    parts.append(b.SIGN)
    parts.append(b.ending_actions())

    joined = "\n\n".join(parts)
    html = f'''<section style="max-width:677px;margin:0 auto;padding:8px;box-sizing:border-box;background:{b.PAPER};color:{b.BODY};font-family:{b.FONT};line-height:1.75;">

{joined}

</section>

<p style="display:none;">
  <mp-style-type data-value="3"></mp-style-type>
</p>
'''
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print("written", OUT, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
