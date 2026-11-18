#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 _posts/ailearn/aisdlc/*.md 转成「橄榄手记」主题的公众号正文片段。

组件 HTML 全部取自：
  ~/.workbuddy/skills/gzh-design/references/theme-olive-journal.md
  ~/.workbuddy/skills/gzh-design/references/common-components.md
"""
import re
import os
import sys

SRC = "/Users/borfyqiu/Desktop/self/qiubohong.github.io/source/source/_posts/ailearn/aisdlc"
OUT = "/Users/borfyqiu/Desktop/self/qiubohong.github.io/source/source/_wechat/aisdlc"

FONT = "'IBM Plex Sans',-apple-system,system-ui,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"
MONO = "'SF Mono',Consolas,Monaco,monospace"

# ---------------------------------------------------------------- 设计变量
INK = "#1e1f23"
TITLE = "#23251d"
BODY = "#4d4f46"
MUTED = "#65675e"
FAINT = "#9ea096"
LINE = "#bfc1b7"
PAPER = "#fdfdf8"
OLIVE = "#eeefe9"
TAGBG = "#e5e7e0"
ORANGE = "#ed7b2f"
CLAY = "#d4c9b8"
CLAY_LINE = "#b17816"

UNDERLINE = f"border-bottom:2px solid {ORANGE};font-weight:600;color:{TITLE};"


# ---------------------------------------------------------------- 每篇配置
ARTICLES = {
    "00": dict(
        no="00", date="2026.09.01", subtitle="AI 时代下研发的瓶颈",
        summary="编码提速 75%，交付周期只缩短 30%——瓶颈从来不在代码。",
        tag1="瓶颈诊断", tag2="七层能力",
        takeaway="先找到真正的瓶颈，再决定建设什么。",
    ),
    "01": dict(
        no="01", date="2026.09.03", subtitle="7 层架构：AI 研发平台的骨架",
        summary="每层解决什么问题、输入输出是什么、哪些已有工具能覆盖。",
        tag1="能力地图", tag2="跨层协作",
        takeaway="七层各司其职，缺口比工具选型更值得先看。",
    ),
    "02": dict(
        no="02", date="2026.09.05", subtitle="产物链路：从 Intent 到 Evidence",
        summary="把研发交接从聊天记录，变成可版本化的工程对象。",
        tag1="Artifact Chain", tag2="字段设计",
        takeaway="交接靠文件，不靠记忆，也不靠聊天记录。",
    ),
    "03": dict(
        no="03", date="2026.09.07", subtitle="上下文工程落地：让 Agent 少猜、敢改、不越界",
        summary="找错入口、漏掉依赖、读到过期知识，整条链路都会失效。",
        tag1="Context Pack", tag2="仓库地图",
        takeaway="上下文不是越多越好，而是取得到、信得过、过期能被发现。",
    ),
    "04": dict(
        no="04", date="2026.09.10", subtitle="Agent 运行时：一个任务怎么被完整执行",
        summary="执行状态机、工具协议、失败返工、预算限额与并行策略。",
        tag1="Runtime", tag2="execution-run",
        takeaway="可恢复、可取消、可限额，才配叫运行时。",
    ),
    "05": dict(
        no="05", date="2026.09.12", subtitle="持续验证：从 Test 到 Eval 到 Evidence",
        summary="测试通过，不等于任务完成。",
        tag1="Evidence", tag2="假绿色",
        takeaway="没有版本绑定证据的「通过」，只是假绿色。",
    ),
    "06": dict(
        no="06", date="2026.09.15", subtitle="治理与边界：Agent 能做什么，不能做什么",
        summary="验证通过，不等于行动授权。",
        tag1="Least Agency", tag2="外部审批",
        takeaway="权限给到最小，审批绑到具体动作。",
    ),
    "07": dict(
        no="07", date="2026.09.18", subtitle="生产闭环：线上数据怎么反馈回研发",
        summary="发布不是终点，线上异常要能回到 Intent 和 Eval。",
        tag1="Observability", tag2="Incident 回流",
        takeaway="生产反馈只有回流成资产，闭环才算闭上。",
    ),
    "08": dict(
        no="08", date="2026.09.17", subtitle="落地方案：从 0 到 1 搭建 AI Native 研发平台",
        summary="先跑通一类任务，再决定是否建设平台。",
        tag1="试点验收", tag2="最小系统",
        takeaway="能暂停、能回滚的试点，才算真的跑通。",
    ),
}

# ---------------------------------------------------------------- 英文小标签
EN_MAP = [
    (("参考", "附录", "系列导航"), "APPENDIX"),
    (("反模式", "陷阱", "坑"), "ANTI-PATTERNS"),
    (("小结", "结语", "总结", "结论"), "SUMMARY"),
    (("瓶颈", "诊断"), "BOTTLENECK"),
    (("架构", "骨架", "全景"), "ARCHITECTURE"),
    (("产物", "链路", "交接"), "ARTIFACTS"),
    (("上下文",), "CONTEXT"),
    (("运行时", "执行状态", "执行"), "RUNTIME"),
    (("验证", "评估", "度量", "指标"), "VALIDATION"),
    (("治理", "权限", "边界", "安全"), "GOVERNANCE"),
    (("生产", "线上", "监控", "反馈"), "PRODUCTION"),
    (("落地", "实施", "试点", "路线"), "ROLLOUT"),
    (("记忆", "持久"), "MEMORY"),
    (("检索", "语义"), "RETRIEVAL"),
    (("图谱", "结构"), "GRAPH"),
    (("对比", "对照", "差异"), "COMPARISON"),
    (("案例", "示例"), "CASE"),
    (("命令",), "COMMANDS"),
    (("约定", "规范"), "CONVENTIONS"),
    (("问题",), "PROBLEM"),
    (("原则", "改造"), "PRINCIPLES"),
    (("任务", "拆分"), "TASK"),
    (("规格", "需求"), "SPEC"),
    (("计划", "方案"), "PLAN"),
    (("实现", "搭建", "建设"), "IMPLEMENTATION"),
    (("成本",), "COST"),
    (("协同", "协作"), "COLLABORATION"),
    (("流程",), "FLOW"),
    (("导论", "导读", "开场", "起点"), "INTRO"),
]


def en_label(title):
    for keys, lab in EN_MAP:
        for k in keys:
            if k in title:
                return lab
    return "SECTION"


# ---------------------------------------------------------------- HTML 转义
def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def leaf(s):
    return f'<span leaf="">{s}</span>'


# ---------------------------------------------------------------- 行内渲染
TOKEN_RE = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\([^)\s]+\))")


def underline_pass(text, kws):
    """text 已转义。挑最多 2 个最长关键词做橙色下划线。"""
    cand = []
    for kw in kws:
        if len(kw) < 4:
            continue
        idx = text.find(kw)
        if idx != -1:
            cand.append((idx, kw))
    cand.sort(key=lambda x: (x[0], -len(x[1])))
    chosen = []
    for idx, kw in cand:
        if len(chosen) >= 2:
            break
        if any(not (idx + len(kw) <= c or idx >= c + len(ck)) for c, ck in chosen):
            continue
        chosen.append((idx, kw))
    if not chosen:
        return leaf(text) if text else ""
    chosen.sort()
    out, pos = [], 0
    for idx, kw in chosen:
        if idx > pos:
            out.append(leaf(text[pos:idx]))
        out.append(f'<span style="{UNDERLINE}">{leaf(kw)}</span>')
        pos = idx + len(kw)
    if pos < len(text):
        out.append(leaf(text[pos:]))
    return "".join(out)


def render_inline(s, kws, allow_underline=True):
    parts, pos = [], 0
    for m in TOKEN_RE.finditer(s):
        if m.start() > pos:
            parts.append(("text", s[pos:m.start()]))
        tok = m.group(0)
        if tok.startswith("`"):
            parts.append(("code", tok[1:-1]))
        elif tok.startswith("**"):
            parts.append(("bold", tok[2:-2]))
        else:
            mm = re.match(r"\[([^\]]+)\]\(([^)\s]+)\)", tok)
            parts.append(("link", (mm.group(1), mm.group(2))))
        pos = m.end()
    if pos < len(s):
        parts.append(("text", s[pos:]))

    out = []
    for kind, val in parts:
        if kind == "text":
            t = esc(val)
            out.append(underline_pass(t, kws) if allow_underline else (leaf(t) if t else ""))
        elif kind == "code":
            out.append(
                f'<span style="background:{OLIVE};color:{TITLE};padding:2px 6px;border-radius:4px;'
                f'font-family:ui-monospace,Menlo,Monaco,Consolas,monospace;font-size:13px;'
                f'border:1px solid #b6b7af;">{leaf(esc(val))}</span>'
            )
        elif kind == "bold":
            inner = esc(val)
            # 加粗内部若含行内代码，简单拆分
            if "`" in val:
                segs = re.split(r"(`[^`]+`)", val)
                buf = []
                for sg in segs:
                    if sg.startswith("`") and sg.endswith("`") and len(sg) > 1:
                        buf.append(
                            f'<span style="background:{OLIVE};color:{TITLE};padding:2px 6px;border-radius:4px;'
                            f'font-family:ui-monospace,Menlo,Monaco,Consolas,monospace;font-size:13px;'
                            f'border:1px solid #b6b7af;">{leaf(esc(sg[1:-1]))}</span>'
                        )
                    elif sg:
                        buf.append(leaf(esc(sg)))
                out.append(f'<strong style="color:{TITLE};">{"".join(buf)}</strong>')
            else:
                out.append(f'<strong style="color:{TITLE};">{leaf(inner)}</strong>')
        else:  # link
            txt, url = val
            out.append(
                f'<span style="color:{ORANGE};border-bottom:1px solid {ORANGE};font-weight:600;">'
                f'{leaf(esc(txt))}</span>'
            )
    return "".join(out)


# ---------------------------------------------------------------- 组件
def hero(cfg):
    return f'''<section style="background:{PAPER};border:1px solid {LINE};border-radius:6px;overflow:hidden;font-family:{FONT};">
  <section style="padding:28px 24px 22px;">
    <section style="display:flex;align-items:center;gap:8px;margin-bottom:22px;">
      <span style="width:8px;height:8px;background:{INK};border-radius:50%;display:inline-block;overflow:hidden;vertical-align:middle;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
      <span style="font-size:10px;font-weight:700;letter-spacing:3px;color:{MUTED};">{leaf("AI NATIVE SDLC · 特辑")}</span>
      <span style="flex:1;height:1px;background:{LINE};display:inline-block;overflow:hidden;vertical-align:middle;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
      <span style="font-size:10px;color:{FAINT};font-weight:500;font-variant-numeric:tabular-nums;">{leaf(cfg["date"])}</span>
    </section>
    <section style="display:flex;align-items:stretch;gap:18px;">
      <section style="flex:1;min-width:0;">
        <p style="font-size:24px;font-weight:800;color:{TITLE};margin:0 0 10px;line-height:1.15;letter-spacing:-0.75px;">
          {leaf("重构 AI 研发流程")}<span style="color:{BODY};">{leaf("&nbsp;·&nbsp;")}</span><span style="border-bottom:3px solid {TAGBG};">{leaf("第 " + cfg["no"] + " 篇")}</span>
        </p>
        <section style="display:flex;align-items:center;gap:4px;margin-bottom:12px;">
          <span style="width:22px;height:3px;background:{INK};border-radius:2px;display:inline-block;overflow:hidden;vertical-align:middle;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
          <span style="width:8px;height:3px;background:{LINE};border-radius:2px;display:inline-block;overflow:hidden;vertical-align:middle;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
        </section>
        <p style="font-size:13px;color:{MUTED};margin:0;line-height:1.7;">{leaf(cfg["subtitle"])}</p>
      </section>
      <section style="flex-shrink:0;width:96px;display:flex;flex-direction:column;align-items:center;justify-content:center;background:{OLIVE};border:1px dashed {LINE};border-radius:6px;padding:8px;">
        <p style="margin:0;font-size:34px;font-weight:800;color:{TITLE};line-height:1;letter-spacing:-2px;">{leaf(cfg["no"])}</p>
        <span style="font-size:8px;font-weight:700;color:{FAINT};letter-spacing:1.5px;margin-top:6px;">{leaf("EPISODE")}</span>
      </section>
    </section>
  </section>
  <section style="background:{INK};padding:11px 24px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;">
    <p style="font-size:12px;color:rgba(255,255,255,0.92);margin:0;font-weight:600;">{leaf(cfg["summary"])}</p>
    <section style="display:flex;gap:6px;flex-wrap:wrap;">
      <span style="background:{TAGBG};color:{TITLE};padding:3px 8px;border-radius:4px;font-size:8px;font-weight:700;border:1px solid {LINE};">{leaf(cfg["tag1"])}</span>
      <span style="background:{TAGBG};color:{TITLE};padding:3px 8px;border-radius:4px;font-size:8px;font-weight:700;border:1px solid {LINE};">{leaf(cfg["tag2"])}</span>
    </section>
  </section>
</section>'''


def editors_note(body_html, no):
    return f'''<section style="margin-top:24px;">
  <section style="background:{PAPER};border:1px solid {LINE};border-radius:6px;overflow:hidden;font-family:{FONT};">
    <section style="padding:10px 16px;background:{INK};display:flex;align-items:center;justify-content:space-between;gap:10px;">
      <p style="margin:0;font-size:10px;font-weight:800;letter-spacing:2px;color:#ffffff;">{leaf("导读 / PREFACE")}</p>
      <span style="font-size:10px;color:rgba(255,255,255,0.65);">{leaf("第 " + no + " 篇 · 共 9 篇")}</span>
    </section>
    <section style="padding:16px 18px 18px;background:{OLIVE};">
      {body_html}
    </section>
  </section>
</section>'''


def section_title(num, title, sub):
    return f'''<section style="margin-top:24px;">
  <section style="font-family:{FONT};">
    <section style="display:flex;align-items:center;gap:14px;">
      <section style="text-align:center;flex-shrink:0;">
        <p style="margin:0;font-size:24px;font-weight:800;color:{TITLE};line-height:1;letter-spacing:-2px;">{leaf(num)}</p>
        <p style="margin:0;font-size:8px;font-weight:700;color:{FAINT};letter-spacing:2px;">{leaf("PART")}</p>
      </section>
      <span style="width:1px;height:36px;background:{LINE};flex-shrink:0;display:inline-block;overflow:hidden;vertical-align:middle;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
      <section>
        <p style="margin:0 0 1px;font-size:17px;font-weight:800;color:{TITLE};letter-spacing:0.2px;">{leaf(title)}</p>
        <p style="margin:0;font-size:11px;font-weight:600;color:{MUTED};letter-spacing:1.2px;">{leaf(sub)}</p>
      </section>
    </section>
  </section>
</section>'''


def h3_title(text_html):
    return f'''<p style="margin:26px 0 12px;font-size:15px;font-weight:800;color:{TITLE};line-height:1.5;border-left:4px solid {INK};padding-left:12px;">
  <span leaf="">{text_html}</span>
</p>'''


def para(html, margin="24px"):
    return f'''<section style="margin-top:{margin};">
  <section style="font-family:{FONT};">
    <p style="margin:0;font-size:14px;line-height:1.9;text-align:justify;color:{BODY};">
      {html}
    </p>
  </section>
</section>'''


def quote_block(html):
    return f'''<section style="margin-top:24px;">
  <section style="font-family:{FONT};">
    <section style="background:{OLIVE};border-radius:0 6px 6px 0;border-left:4px solid {ORANGE};padding:14px 18px;">
      {html}
    </section>
  </section>
</section>'''


def key_point(html):
    return f'''<section style="margin-top:24px;">
  <section style="font-family:{FONT};">
    <section style="background:{PAPER};border-radius:6px;padding:16px 18px;border:1px solid {LINE};">
      <p style="font-size:14px;color:{BODY};margin:0;line-height:1.85;text-align:justify;">{html}</p>
    </section>
  </section>
</section>'''


def divider():
    return f'''<section style="margin-top:24px;">
  <hr style="border:none;height:2px;background:{LINE};margin:0;">
</section>'''


def code_block(code, lang):
    lines = code.rstrip("\n").split("\n")
    dark = lang.lower() not in ("mermaid",)
    if dark:
        rows = []
        for ln in lines:
            txt = esc(ln) if ln.strip() else "&nbsp;"
            rows.append(
                f'<p style="margin:0;font-family:{MONO};font-size:12.5px;line-height:1.6;color:#E2E8F0;">{leaf(txt)}</p>'
            )
        return f'''<section style="margin-top:24px;">
  <section style="border-radius:6px;overflow:hidden;background:#1E293B;">
    <section style="display:flex;align-items:center;padding:9px 14px;background:#0F172A;">
      <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#FF5F56;margin-right:7px;font-size:0;line-height:0;overflow:hidden;">.</span>
      <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#FFBD2E;margin-right:7px;font-size:0;line-height:0;overflow:hidden;">.</span>
      <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#27C93F;font-size:0;line-height:0;overflow:hidden;">.</span>
      <span style="margin-left:12px;font-size:11px;color:#64748B;font-family:{MONO};letter-spacing:1px;">{leaf(lang or "text")}</span>
    </section>
    <section style="padding:11px 14px;">
      {"".join(rows)}
    </section>
  </section>
</section>'''
    # mermaid：浅色块，避免公众号渲染失败
    rows = []
    for ln in lines:
        txt = esc(ln) if ln.strip() else "&nbsp;"
        rows.append(
            f'<p style="margin:0;font-family:{MONO};font-size:12px;line-height:1.65;color:#24292F;">{leaf(txt)}</p>'
        )
    return f'''<section style="margin-top:24px;">
  <section style="border-radius:6px;overflow:hidden;background:#F6F8FA;border:1px solid #E5E7EB;border-left:3px solid {ORANGE};">
    <section style="padding:7px 14px;border-bottom:1px solid #E5E7EB;">
      <span style="font-size:11px;color:#9CA3AF;font-family:{MONO};letter-spacing:1px;">{leaf("mermaid · 结构示意源码")}</span>
    </section>
    <section style="padding:11px 14px;">
      {"".join(rows)}
    </section>
  </section>
</section>'''


WIDTHS = {
    2: ["38%", "62%"],
    3: ["30%", "35%", "35%"],
    4: ["28%", "24%", "24%", "24%"],
}


def table_cards(rows, kws):
    """列数 ≥5 时改卡片式，避免手机上挤成一团。"""
    head, body = rows[0], rows[1:]
    cards = []
    for r in body:
        rows_html = []
        for i in range(1, len(head)):
            lab = head[i] if i < len(head) else ""
            val = r[i] if i < len(r) else ""
            rows_html.append(
                f'<section style="display:flex;gap:10px;margin-bottom:6px;">'
                f'<section style="width:32%;flex-shrink:0;font-size:11px;line-height:1.7;color:{MUTED};font-weight:700;">{leaf(esc(lab))}</section>'
                f'<section style="flex:1;min-width:0;font-size:13px;line-height:1.7;color:{BODY};text-align:justify;">'
                f'{render_inline(val, kws) if val.strip() else leaf("")}</section>'
                f"</section>"
            )
        cards.append(
            f'<section style="background:{PAPER};border:1px solid {LINE};border-radius:6px;padding:14px 16px;margin-bottom:10px;">'
            f'<p style="margin:0 0 10px;font-size:13px;font-weight:800;color:{TITLE};line-height:1.6;">'
            f'{render_inline(r[0], kws) if r and r[0].strip() else leaf("")}</p>'
            f'<section style="border-top:1px solid {TAGBG};padding-top:10px;">{"".join(rows_html)}</section>'
            f"</section>"
        )
    return f'''<section style="margin-top:24px;">
  <section style="font-family:{FONT};">
    {"".join(cards)}
  </section>
</section>'''


def table_block(rows, kws):
    n = max(len(r) for r in rows)
    if n >= 5:
        return table_cards(rows, kws)
    w = WIDTHS.get(n, [f"{100/n:.1f}%"] * n)
    fs = 13 if n <= 3 else 12.5
    pad = "10px 12px" if n <= 3 else "9px 10px"

    def cell(txt, i, head=False, last=False):
        style = f"width:{w[i]};padding:{pad};font-size:{fs}px;box-sizing:border-box;"
        if head:
            style += f"color:{TITLE};font-weight:800;line-height:1.55;"
        else:
            style += f"color:{BODY};line-height:1.65;"
        if i > 0:
            style += f"border-left:1px solid {LINE};"
        inner = render_inline(txt, kws) if txt.strip() else leaf("")
        return f'<section style="{style}">{inner}</section>'

    head, body = rows[0], rows[1:]
    out = [f'''<section style="margin-top:24px;">
  <section style="border-radius:6px;overflow:hidden;border:1px solid {LINE};background:{PAPER};font-family:{FONT};">
    <section style="display:flex;background:{OLIVE};border-bottom:1px solid {LINE};">''']
    for i in range(n):
        out.append(cell(head[i] if i < len(head) else "", i, head=True))
    out.append("</section>")
    for r_i, r in enumerate(body):
        last = r_i == len(body) - 1
        border = "" if last else f"border-bottom:1px solid {LINE};"
        bg = "" if r_i % 2 == 0 else f"background:#fafaf4;"
        out.append(f'<section style="display:flex;{border}{bg}">')
        for i in range(n):
            out.append(cell(r[i] if i < len(r) else "", i))
        out.append("</section>")
    out.append("</section>\n</section>")
    return "".join(out)


def ul_block(items, kws):
    """items: [(level, ordered, text)]"""
    out = [f'''<section style="margin-top:24px;">
  <section style="font-family:{FONT};">
    <ul style="margin:0;padding-left:22px;line-height:1.8;list-style-position:outside;">''']
    depth = 0
    for lvl, ordered, txt in items:
        while depth < lvl:
            out.append('<ul style="margin:6px 0 0;padding-left:20px;line-height:1.75;list-style-position:outside;">')
            depth += 1
        while depth > lvl:
            out.append("</li></ul>")
            depth -= 1
        if out[-1].startswith('<ul style="margin:6px'):
            pass
        marker = "decimal" if ordered else "disc"
        out.append(
            f'<li style="margin-bottom:7px;font-size:14px;color:{BODY};list-style-type:{marker};text-align:justify;line-height:1.85;">'
            f'<section>{render_inline(txt, kws)}</section></li>'
        )
    while depth > 0:
        out.append("</ul>")
        depth -= 1
    out.append("</ul>\n  </section>\n</section>")
    return "".join(out)


def ending(cfg):
    return f'''<section style="margin-top:24px;">
  <section style="background:{OLIVE};border:1px solid {LINE};border-radius:6px;overflow:hidden;font-family:{FONT};">
    <section style="padding:12px 16px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;">
      <p style="margin:0;font-size:13px;line-height:1.7;color:{TITLE};font-weight:700;">{leaf(cfg["takeaway"])}</p>
      <span style="font-size:10px;color:{MUTED};font-weight:800;letter-spacing:2px;">{leaf("TAKEAWAY")}</span>
    </section>
  </section>
</section>'''


SIGN = f'''<section style="margin-top:24px;">
  <section style="font-family:{FONT};">
    <p style="margin:0;font-size:14px;line-height:1.9;text-align:justify;color:{BODY};">
      {leaf("我是 QBorfy，热衷于分享 AI 工程实践与落地干货。如果这篇对你有帮助，欢迎关注这个系列，我们从第 0 篇一路拆到第 8 篇。")}
    </p>
  </section>
</section>'''


def ending_actions():
    return f'''<section style="margin-top:24px;">
  <section style="background:{PAPER};border:1px solid {LINE};border-radius:6px;padding:22px 16px;text-align:center;font-family:{FONT};">
    <p style="font-size:13px;font-weight:700;color:{TITLE};line-height:1.6;margin:0 0 14px;">{leaf("如果你觉得今天这篇有收获，欢迎点赞、在看、转发三连，我们下篇见")}</p>
    <section style="display:flex;justify-content:center;gap:18px;margin-bottom:14px;flex-wrap:wrap;">
      <section style="text-align:center;color:{BODY};">
        <section style="width:40px;height:40px;display:flex;align-items:center;justify-content:center;margin:0 auto 6px;background:{OLIVE};border-radius:6px;border:1px solid {LINE};">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"></path></svg>
        </section>
        <span style="font-size:11px;font-weight:600;">{leaf("赞")}</span>
      </section>
      <section style="text-align:center;color:{BODY};">
        <section style="width:40px;height:40px;display:flex;align-items:center;justify-content:center;margin:0 auto 6px;background:{OLIVE};border-radius:6px;border:1px solid {LINE};">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="3"></circle><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path></svg>
        </section>
        <span style="font-size:11px;font-weight:600;">{leaf("在看")}</span>
      </section>
      <section style="text-align:center;color:{TITLE};">
        <section style="width:40px;height:40px;display:flex;align-items:center;justify-content:center;margin:0 auto 6px;background:{CLAY};border-radius:6px;border:1px solid {CLAY_LINE};">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#23251d" stroke-width="1.8" aria-hidden="true"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg>
        </section>
        <span style="font-size:11px;font-weight:700;">{leaf("收藏")}</span>
      </section>
    </section>
    <p style="line-height:1.6;font-size:10px;color:{FAINT};letter-spacing:2px;margin:0;font-weight:500;">{leaf("QBORFY · AI NATIVE SDLC")}</p>
  </section>
</section>'''


# ---------------------------------------------------------------- 解析
def parse_frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    fm = m.group(1)
    body = text[m.end():]
    meta = {}
    tm = re.search(r"^title:\s*(.+)$", fm, re.M)
    if tm:
        meta["title"] = tm.group(1).strip().strip('"')
    km = re.search(r"keywords:\s*\[(.*?)\]", fm, re.S)
    kws = []
    if km:
        kws = [x.strip().strip('"').strip("'") for x in km.group(1).split(",")]
        kws = [k for k in kws if k and len(k) >= 4]
    meta["keywords"] = kws
    return meta, body


def split_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    # 保护行内代码里的竖线
    hold = []

    def keep(m):
        hold.append(m.group(0))
        return f"\x00{len(hold)-1}\x00"

    s = re.sub(r"`[^`]*`", keep, s)
    cells = [c.strip() for c in s.split("|")]
    cells = [re.sub(r"\x00(\d+)\x00", lambda m: hold[int(m.group(1))], c) for c in cells]
    return cells


def join_lines(lines):
    out = ""
    for l in lines:
        l = l.strip()
        if not out:
            out = l
            continue
        if re.search(r"[一-龥）】」』，。：；！？、]$", out) or re.match(r"[一-龥（【「『]", l):
            out += l
        else:
            out += " " + l
    return out


CJK_RE = re.compile(r"[一-龥]")
HALF2FULL = {",": "，", ";": "；", "!": "！", "?": "？", ":": "："}


def fix_text_punct(t):
    """中文语境下的半角标点/直引号 → 全角/弯引号（代码段不参与）。"""
    if not CJK_RE.search(t):
        return t
    t = re.sub(r"(?<=[一-龥])[,;!?]", lambda m: HALF2FULL[m.group(0)], t)
    if '"' in t:
        out, open_q = [], True
        for ch in t:
            if ch == '"':
                out.append("“" if open_q else "”")
                open_q = not open_q
            else:
                out.append(ch)
        t = "".join(out)
    t = re.sub(r"(?<=[一-龥])'", "’", t)
    t = re.sub(r"'(?=[一-龥])", "‘", t)
    return t


def fix_para(s):
    """保护行内代码，其余部分做标点归一化。"""
    segs = re.split(r"(`[^`]+`)", s)
    out = []
    for sg in segs:
        if len(sg) > 1 and sg.startswith("`") and sg.endswith("`"):
            out.append(sg)
        else:
            out.append(fix_text_punct(sg))
    return "".join(out)


def convert(key, meta, body):
    cfg = ARTICLES[key]
    kws = meta["keywords"]
    lines = body.split("\n")

    blocks = []          # (kind, payload)
    i = 0
    n = len(lines)
    saw_first_h2 = False
    pending_open_note = None

    while i < n:
        line = lines[i]
        s = line.strip()

        if not s:
            i += 1
            continue
        if s.startswith("<!--"):
            i += 1
            continue

        # 代码块
        if s.startswith("```"):
            lang = s[3:].strip()
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            blocks.append(("code", (lang, "\n".join(buf))))
            continue

        # 表格
        if s.startswith("|"):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                cells = split_row(lines[i])
                if not all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) or c == "" for c in cells):
                    rows.append(cells)
                i += 1
            if rows:
                blocks.append(("table", rows))
            continue

        # 标题
        m = re.match(r"^(#{2,4})\s+(.*)$", s)
        if m:
            lvl = len(m.group(1))
            txt = m.group(2).strip()
            if lvl == 2:
                saw_first_h2 = True
                blocks.append(("h2", txt))
            else:
                blocks.append(("h3", txt))
            i += 1
            continue

        # 引用
        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            segs, cur = [], []

            def flush():
                if cur:
                    segs.append(("p", join_lines(cur)))
                    cur.clear()

            for ln in buf:
                ls = ln.strip()
                if ls.startswith("- ") or ls.startswith("* "):
                    flush()
                    segs.append(("li", ls[2:].strip()))
                elif ls.startswith("**") and cur:
                    flush()
                    cur.append(ln)
                else:
                    cur.append(ln)
            flush()
            blocks.append(("quote", [x for x in segs if x[1].strip()]))
            continue

        # 分割线
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", s):
            i += 1
            continue

        # 列表
        if re.match(r"^(\s*)([-*+]|\d+[.)])\s+", line):
            items = []
            while i < n and re.match(r"^(\s*)([-*+]|\d+[.)])\s+", lines[i]):
                mm = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", lines[i])
                indent = len(mm.group(1).replace("\t", "  "))
                lvl = indent // 2
                ordered = bool(re.match(r"\d", mm.group(2)))
                items.append((lvl, ordered, mm.group(3).strip()))
                i += 1
            blocks.append(("list", items))
            continue

        # 段落
        buf = []
        while i < n and lines[i].strip() and not re.match(
            r"^\s*(#{2,4}\s|[-*+]\s|\d+[.)]\s|\||```|>)", lines[i].strip()
        ) and not re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", lines[i].strip()):
            buf.append(lines[i])
            i += 1
        if buf:
            blocks.append(("p", join_lines(buf)))

    # ---- 装配
    def ri(t):
        return render_inline(fix_para(t), kws)

    parts = [hero(cfg)]
    h2_count = 0
    first_quote_done = False

    for kind, payload in blocks:
        if kind == "h2":
            h2_count += 1
            raw = payload
            raw = re.sub(r"^\d+(\.\d+)*[.、]?\s*", "", raw).strip()
            sub = en_label(raw)
            parts.append(section_title(f"{h2_count:02d}", fix_para(raw), sub))
        elif kind == "h3":
            title = re.sub(r"^\d+(\.\d+)*[.、]?\s*", "", payload).strip()
            parts.append(h3_title(ri(title)))
        elif kind == "p":
            parts.append(para(ri(payload)))
        elif kind == "quote":
            ps = []
            for pi, (skind, ptxt) in enumerate(payload):
                last = pi == len(payload) - 1
                if skind == "li":
                    ps.append(
                        f'<p style="margin:0 0 {"0" if last else "5"}px;padding-left:15px;'
                        f'text-indent:-9px;font-size:13.5px;line-height:1.85;'
                        f'color:{BODY};text-align:justify;">'
                        f'<span style="color:{ORANGE};font-weight:800;">{leaf("·")}</span>'
                        f'{render_inline(fix_para(ptxt), kws, allow_underline=False)}</p>'
                    )
                else:
                    ps.append(
                        f'<p style="margin:0 0 {"0" if last else "12"}px;font-size:14px;'
                        f'line-height:1.9;color:{BODY};text-align:justify;">{ri(ptxt)}</p>'
                    )
            html = "".join(ps)
            if not first_quote_done and h2_count == 0:
                first_quote_done = True
                parts.append(editors_note(html, cfg["no"]))
            else:
                parts.append(quote_block(html))
        elif kind == "code":
            lang, code = payload
            parts.append(code_block(code, lang))
        elif kind == "table":
            parts.append(table_block([[fix_para(c) for c in row] for row in payload], kws))
        elif kind == "list":
            parts.append(ul_block([(l, o, fix_para(t)) for l, o, t in payload], kws))

    parts.append(ending(cfg))
    parts.append(SIGN)
    parts.append(ending_actions())

    joined = "\n\n".join(parts)
    html = f'''<section style="max-width:677px;margin:0 auto;padding:8px;box-sizing:border-box;background:{PAPER};color:{BODY};font-family:{FONT};line-height:1.75;">

{joined}

</section>

<p style="display:none;">
  <mp-style-type data-value="3"></mp-style-type>
</p>
'''
    return html


def main():
    files = sorted(f for f in os.listdir(SRC) if re.fullmatch(r"0\d\.md", f))
    for f in files:
        key = f[:2]
        with open(os.path.join(SRC, f), encoding="utf-8") as fh:
            text = fh.read()
        meta, body = parse_frontmatter(text)
        html = convert(key, meta, body)
        out = os.path.join(OUT, f"{key}_排版_橄榄手记(olive-journal).html")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(html)
        print(f"{f} -> {os.path.basename(out)}  {len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
