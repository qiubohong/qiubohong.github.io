# 个人网站重构设计（脱离 Hexo）

- 日期：2026-12-20
- 状态：待用户审阅
- 范围：用 Astro 重建 www.qborfy.com 的主页与博客部分，替换 Hexo 6.3 + yilia-plus 主题

## 1. 背景与目标

### 现状

- Hexo 6.3 + yilia-plus，源码位于 `source/`，`public_dir: ../` 直接生成到仓库根目录。
- 文章：`source/source/_posts/**/*.md` 共 413 篇（ailearn 265、today 45、finlearn 28、study 16 等），permalink 为 `:title.html`（即 `_posts/` 下相对路径）。
- Markdown 扩展：mermaid（110 篇）、`{% diagramsnet %}`（16 处）、`{% pullquote %}`（4 处）、`$$` 公式（2 篇），frontmatter 字段 `title/date/tags/toc/top`，`hide` 标签用于从首页隐藏。
- 部署：`depoly1.sh`（hexo g → git push GitHub Pages → rsync 到 1.13.188.124 → 百度推送）。
- 根目录还有不归 Hexo 管理的独立子站：`fedlearn/`、`code/`、`clock/`、`remotion-videos/` 等。
- `_config.yml` 与 `depoly1.sh` 中明文存放 GitHub token 和百度 token。

### 目标

1. 定位从“博客”转为**个人品牌主页 + 博客**：首页先介绍“我”，博客是其中一个模块。
2. 网站要有鲜明的个人特点：四种视觉风格**按场景固定分配**，再加 7 个标志性元素（见第 4 节）。
3. **旧 URL 100% 保持不变**，SEO 和百度收录不受影响。
4. 写作方式不变：继续在 `source/source/_posts/` 写 Markdown。

### 非目标

- 不重构 `fedlearn/`、`code/`、`clock/`、`remotion-videos/` 等独立子站。
- 不提供全站主题切换（Konami 彩蛋的临时终端模式除外）。
- 不保留评论（Gitalk）、Google Analytics、activate-power-mode、Live2D。
- 不改造为数字花园（双链、知识图谱）。

## 2. 技术选型

**Astro（静态输出）**，`build.format: 'file'`。

理由：内容型站点原生支持 Content Collections；页面默认零 JS，交互组件以 islands 方式按需加载；产出 `.html` 文件，能直接保持旧 URL；remark/rehype 生态可覆盖现有扩展语法；官方提供 View Transitions、RSS、sitemap 集成。

主要依赖：`astro`、`@astrojs/rss`、`@astrojs/sitemap`、`shiki`（Astro 内置）、`mermaid`（客户端按需加载）、`remark-math` + `rehype-katex`、`pagefind`、`animejs`（全站动效，见 4.5）、`vitest`、`@playwright/test`。包管理器使用 pnpm。

## 3. 架构

### 3.1 目录结构

```
qiubohong.github.io/
├── source/source/_posts/      # 文章源（原地不动，唯一内容源）
├── site/                      # 新 Astro 项目
│   ├── astro.config.mjs
│   ├── package.json
│   ├── src/
│   │   ├── config/            # profile.ts / projects.ts / series.ts / theme.ts / now.md
│   │   ├── content.config.ts  # 读取 ../source/source/_posts
│   │   ├── lib/               # 纯函数：路径映射、统计、命令解析等（可单测）
│   │   ├── plugins/           # remark/rehype 插件：diagramsnet、mindmap、mermaid、未知标签
│   │   ├── styles/            # tokens.css + 四个场景主题 theme-{tech,minimal,journal,terminal}.css
│   │   ├── components/        # IssueCover、SeriesIndex、Heatmap、CommandPalette、SeriesProgress、TimeCapsule、Mascot …
│   │   ├── layouts/           # BaseLayout + 四个场景 Layout
│   │   └── pages/             # 路由（见 3.3）
│   └── tests/                 # unit / e2e / url-parity
├── scripts/
│   ├── sync.mjs               # dist → 仓库根目录（manifest 白名单）
│   └── deploy.sh              # 构建 → 测试 → 同步 → push → rsync → 百度推送
└── .site-manifest.json        # 上次同步产出的文件清单
```

### 3.2 构建与部署流程

```
_posts/**/*.md → site (Astro) → site/dist/ → pagefind 索引 → scripts/sync.mjs → 仓库根目录 → git push + rsync + 百度推送
```

**同步规则（sync.mjs）**

- 读取 `.site-manifest.json`（上次产出的文件），与本次 `dist/` 的文件做比较：新增或变更的文件写入根目录；只删除“上次 manifest 里有、这次 dist 里没有”的文件；最后写入新的 manifest。
- **保护目录列表**：`fedlearn/ code/ clock/ remotion-videos/ source/ site/ docs/ scripts/ assets/ node_modules/ .git/` 以及其他非新站产物。如果 dist 中出现要写入保护目录的路径，**同步立即中断并报错**。
- 例外：`assets/` 的同步方式见 5.1。
- 第一次同步时 manifest 不存在，只写不删；旧 Hexo 产物的清理在第 7 节第 4 步单独完成。

**部署（deploy.sh）**

- `pnpm build && pnpm test && node scripts/sync.mjs && git add/commit/push && rsync && 百度推送`
- 百度 token 从环境变量 `BAIDU_PUSH_TOKEN` 读取；rsync 目标从 `DEPLOY_HOST` 读取，排除列表与现有脚本一致。
- 仓库中已明文提交过的 GitHub token 和百度 token **必须轮换**，并从 `_config.yml` 中删除（随第 7 节第 4 步的清理一起做）。

### 3.3 路由、场景风格与 URL

| 路径 | 页面 | 场景风格 |
|---|---|---|
| `/index.html` | 首页：期刊式 8 个区块（见 4.4） | C 期刊为主，近况区块用 D 手账风 |
| `/{相对路径}.html` | 文章详情（**旧 URL 原样**） | A 极简 |
| `/page/{n}/index.html` | 文章分页列表（保留旧路径，每页 10 篇） | A |
| `/archives/index.html`、`/archives/page/{n}/`、`/archives/{yyyy}/…` | 归档（保留旧路径结构，每页 8 篇） | A |
| `/tags/{tag}/index.html`、`/tags/{tag}/page/{n}/` | 标签页（保留旧路径，每页 8 篇） | A |
| `/posts.json` | 全部文章的元数据清单（对比测试与 ⌘K 降级使用） | — |
| `/series/{key}/index.html` | 专栏页（新增） | A |
| `/about/index.html` | 关于我 | D 手账 |
| `/now/index.html` | 近况 / 目标（新增） | D |
| `/404.html` | 可交互终端 404 | B 终端 |
| ⌘K 面板 | 全站覆盖层 | B |
| `/atom.xml`、`/sitemap.xml`、`/baidusitemap.xml` | 订阅与 SEO（保留路径） | — |

- `search.xml`、`content.json` **不再生成**，搜索全部由 Pagefind 接管（`/pagefind/`）。
- 文章 URL 规则：`_posts/` 下相对路径去掉 `.md` 再加 `.html`，例如 `_posts/ailearn/harness/01.md` 对应 `/ailearn/harness/01.html`。如果 frontmatter 里有 `permalink`，以它为准，兼容 Hexo 的行为。
- 归档和分页路径以当前根目录 `archives/`、`page/`、`tags/` 下的实际文件结构为准，由第 6 节的 URL 对比测试保证一致。

## 4. 视觉与个人特点

### 4.1 设计令牌（`src/config/theme.ts` + `styles/tokens.css`）

- 品牌强调色 `--accent`：**从选定的吉祥物身上取色**，不用 Tailwind 预设的 `#8b5cf6`（taste-skill 规则：颜色取自品牌素材，避免预设紫和霓虹色）。取色方法：对选定吉祥物 SVG 的主体色在 OKLCH 中降低彩度，保证与 A 极简的米白底对比度 ≥ 4.5:1，最终值写入 `src/config/theme.ts`。已选定 B2 松鼠，主体色是赤橙（约 `#e98b3e`），它在米白底上对比度不够，所以要压暗。计划 2 实际取色之前，开发阶段临时使用焦橙 `#a4521b`，取色后只改这一处。
- 字体：
  - 中文正文用霞鹜文楷（LXGW WenKai，按需子集化或从 CDN 加载）。taste-skill 要求衬线类字体须由用户明确要求，你选 A 极简时已满足。
  - 界面中的西文和数字用 Figtree（taste-skill 自带，OFL 许可，本地加载并保留 `OFL.txt`），中文界面文字用系统 sans。
  - 代码用 JetBrains Mono。
- 间距、圆角、字号阶梯四种风格共用，每种风格只覆盖颜色、背景和字体族变量。
- 品牌标志：**IP 吉祥物，已选定 B2 松鼠**（`docs/brand/ip-logo-candidates/B2.png`）。它由 ip-as-logo Skill 生成：胖脸颊、眯眼，大尾巴绕在背后，主体是赤橙和奶油两色，背景为灰紫。计划 2 中转成 SVG：
  - 只描边转换，不改造型；候选图右下角生图工具加的“AI生成 WORKBUDDY”水印不带入。
  - 尾巴、身体、脸、耳朵分成独立图层，导航中悬停探头的动效只动这些图层。
  - 产出 favicon（32×32 下检查还能认出来）、浅色和深色两个版本。
  - 正式上线前，建议用 Skill 推荐的模型（如 GPT Image 2）按同样的提示词重新生成一张高清版，作为 SVG 的描边底稿。

### 4.2 四种场景风格

| 风格 | 特征 | 用在 |
|---|---|---|
| A 极简排版 | 米白底 `#fafaf7`，衬线/楷体正文，正文宽度约 68ch，大量留白 | 文章、列表、归档、标签、专栏 |
| B 极客终端 | `#0d1117` 底，等宽字体，绿色提示符，光标闪烁 | 404、⌘K 面板、Konami 模式 |
| C 期刊（edition） | 杂志封面式排版：“本期”封面占主导，旁边一列窄的专栏索引，往期沿基线排开；大字号标题配实拍或文章配图，无渐变、无玻璃、无发光 | 首页 |
| D 温暖手账 | `#f5efe3` 纸感底、圆角白卡、下沉阴影 | 关于、Now、首页近况区块、时间胶囊便签 |

C 期刊替代了原来的“现代科技感”（深色渐变、玻璃卡片、渐变标题），后者属于 taste-skill 要避免的通用 AI 风格。所有风格都要支持 `prefers-reduced-motion`，文字对比度满足 WCAG AA。动效统一按 4.5 节实现，界面规则见 4.6 节。

### 4.3 标志性元素（全部在本期实现）

1. **⌘K 终端命令面板**：在任意页面按 `⌘K`/`Ctrl+K` 或 `/` 打开。默认输入即全文搜索（Pagefind），支持以下命令：
   - `cd <专栏key>` 跳到专栏页
   - `random` 随机打开一篇文章
   - `whoami` 跳到关于页
   - `now` 跳到近况页
   - `ls` 列出专栏
   - `help` 显示帮助
   - `theme terminal` 等同于 Konami 模式
   
   支持键盘上下选择、回车打开、Esc 关闭。命令解析放在 `lib/command.ts`，是纯函数。
2. **写作热力图与数据**：构建时根据全部文章的 `date` 生成最近 12 个月的 GitHub 式热力图（静态 SVG，不需要运行时 JS），旁边显示“写作第 N 年 · 共 X 篇 · 约 Y 万字”。N 从最早一篇文章的年份算起；字数按去掉代码块后的中文字符数加英文单词数统计。
3. **场景切换转场**：使用 Astro View Transitions。文章卡片的标题通过 `transition:name` 与文章页标题关联，页面背景色在两种风格之间过渡。不支持的浏览器或开启了 reduced-motion 时直接切换页面。
4. **专栏进度与课程化阅读**：属于 `series.ts` 中专栏的文章，顶部显示“第 i / n 篇”的进度轨道，底部有上一篇、下一篇。排序方式由专栏配置决定（`filename` 或 `date`）。
5. **时间胶囊**：发布超过 2 年的文章，在顶部显示 D 手账风便签：“这篇写于 N 年前（YYYY），内容可能已过时”。可以在 frontmatter 中用 `capsule: false` 关闭，也可以用 `capsule: "自定义文案"` 覆盖。
6. **终端彩蛋**：
   - 404 页是可交互终端，显示 `command not found: <path>`，支持 `ls`、`cd`、`search <kw>`、`home`，并基于路径相似度推荐最接近的 3 篇文章。
   - 浏览器控制台打印 ASCII 签名和招呼语。
   - 输入 Konami 秘籍（↑↑↓↓←→←→BA）会在当前会话中把全站临时切成 B 终端风，存在 `sessionStorage` 中。
7. **统一品牌元素**：IP 吉祥物与取自吉祥物的强调色，见 4.1。

### 4.4 页面内容

- **首页**按 taste-skill 生成的 edition 叙事顺序，共 8 个区块（导航和页脚不计）：
  1. **本期封面**：最新一篇（排除 `hide`）作为“本期”，标题和一句话说明放在一起，主操作只有一个：“阅读本期”。左侧是吉祥物，右侧是窄的专栏索引（各专栏名称加最新一篇的链接）；手机上索引折叠到封面下方，保留当前链接。三秒内要让访客知道这是谁的站、可以做什么。
  2. **AI 从零开始**：整屏展示这个专栏，放课程大纲和最新一讲，链接到 `/series/ailearn/`。
  3. **全栈学习手册**：换一种距离和版式（比如目录式长列表），链接到 `/fedlearn/`。只改展示名称和描述，子站本身不动。
  4. **一直在写**：写作热力图与数据（4.3 第 2 条），作为持续记录的证据。
  5. **精选**：frontmatter 中有 `top` 的文章，按 `top` 值降序，最多 6 篇。只有一篇文章被放大展示，配一段说明为什么值得读。
  6. **全部文章**：往期可以按封面（配图）或按标题浏览，默认最近 12 篇，下方链接到 `/archives/`。
  7. **近况**：取 `now.md` 的摘要，D 手账风。
  8. **联系**：社交链接与订阅（RSS），最后一个标题留足空间，操作紧挨着标题。
  
  每个区块回答一个新问题，避免整页重复同一种分栏结构；第 3 个区块起换一次尺度。
- **文章页**依次为：时间胶囊（满足条件时）→ 标题与元信息（日期、标签、字数、阅读时长）→ 专栏进度（满足条件时）→ 正文 → 目录（`toc: true` 时显示在侧边栏并跟随滚动高亮）→ 打赏二维码 → 上一篇/下一篇。
- **关于页**：读取 `profile.ts` 和一段 Markdown 自述，D 手账风。
- **Now 页**：渲染 `src/config/now.md`。

### 4.5 动效系统（anime.js，参考 animejs.com）

**参考对象**：animejs.com 首页的动效语言，包括滚动同步（onScroll）、交错（stagger）、SVG 描线（createDrawable）、可拖拽带弹性回弹的元素（createDraggable + spring）、布局重排过渡（Layout）。

**取舍原则（taste-skill）**：动效只用来说明内容本身的变化，比如进度、筛选、状态切换；文字、控件和关键信息不放在动画层里。因此**不做**：首页标题逐字入场、简介乱码揭示、背景点阵波纹、列表和卡片的滚动入场、数字从 0 滚动、装饰性描线。乱码揭示只保留在 B 终端场景（404、Konami），因为那里是彩蛋，不承担阅读。

**技术约束**
- 依赖 `animejs`，版本**精确锁定**（写计划时为 5.1.0）。计划 2 第一步先写冒烟测试，确认要用的具名导出（`animate`、`createTimeline`、`stagger`、`onScroll`、`scrambleText`、`createDrawable`、`createDraggable`、`createAnimatable`、`createScope`、`spring` 等）都存在，名称以实际版本为准。
- **只有 `src/motion/` 能 import animejs**。对外只暴露按场景封装好的预设（`motion/presets/*.ts`），页面和组件只调用预设，不直接写动画参数。以后升级 anime.js 只需要改这一个目录。
- **生命周期**：用 Astro ClientRouter。在 `astro:page-load` 时为当前页创建一个 `createScope({ root, mediaQueries: { reduce: '(prefers-reduced-motion: reduce)' } })`，在 `astro:before-swap` 时调用 `scope.revert()`，防止换页后动画和滚动监听泄漏。
- **分工**：跨页面的元素过渡（卡片标题飞入文章标题、背景色过渡）交给 View Transitions（CSS）。anime.js 只负责页面内的动效，**不能操作带 `transition:name` 的元素**，避免两段动画叠在一起。
- **不伤害首屏和阅读**：
  - 内容不能用 CSS 预先隐藏，没有 JS 时必须完整可见。
  - 首屏没有入场动画，静止状态就是完整的最终状态。
  - 文章正文（Markdown 渲染区）不加任何动效。
- **无障碍**：用户开启了 reduced-motion 时，所有预设直接显示最终状态，View Transitions 也通过 CSS 媒体查询关闭。每个动效都要同时检查静止状态和 reduced-motion 下的表现。
- **性能预算**：文章页 anime.js 相关 JS ≤ 15KB（gzip），首页 ≤ 20KB；Lighthouse 目标不变（Performance、Accessibility ≥ 90）。

**场景与动效对应**（只保留说明变化的动效和彩蛋）

| 场景 | 动效 | 说明了什么变化 | anime.js 能力 |
|---|---|---|---|
| C 首页本期封面 | 悬停或聚焦专栏索引的某一项时，封面切换成该专栏的最新一篇，旧封面沿基线滑出 | “本期”内容换了 | `createTimeline` |
| C 首页“一直在写” | 热力图进入视口时，格子按日期顺序点亮一次；数字始终是静态文本 | 时间推移中的写作量 | `onScroll` + `stagger` |
| A 文章页 | 顶部阅读进度条与滚动同步；目录高亮项平滑滑到当前章节；代码复制按钮的“已复制”反馈 | 读到哪里、复制是否成功 | `onScroll` sync、`createAnimatable` |
| A 专栏、标签、归档 | 按标签筛选时列表重排有过渡，被移除的条目淡出，留下的条目移到新位置 | 筛选结果变了 | Layout API |
| D 关于、Now | 手账贴纸可以拖拽，松手带弹性回弹 | 可操作的物件 | `createDraggable`、`spring` |
| B 404、⌘K、Konami | 404 标题乱码揭示后打出命令提示；⌘K 面板展开、结果随输入更新；Konami 触发时全站色块按网格翻转切成终端风 | 彩蛋与命令反馈 | `scrambleText`、`createTimeline`、`stagger({ grid })` |
| 全局 | 吉祥物在导航中悬停时轻微探头（只动吉祥物 SVG 的分层，不动文字） | 可点击回首页 | `animate`、`spring` |

不再给每个场景单独配一个主题色，全站只用 4.1 中取自吉祥物的一个强调色。

### 4.6 界面规则与上线检查（taste-skill）

`design-taste-frontend`（Leonxlnx/taste-skill v2.6，MIT）已按项目级安装到 `.codebuddy/skills/` 和 `.agents/skills/`。计划 2 实现页面时按它的规则做，并用它的浏览器检查工具验收。

**设计方向的来源**：用 `style.mjs portfolio` 对网站简介抽取方向，候选为 imprint、library、edition、manifest、instrument，最终抽中 **edition**（种子 3775574458），首页叙事顺序见 4.4。

**采纳的规则**
- 首屏三秒内说清楚“这是谁的站、可以做什么”，只有一个主操作，最多一段短说明。
- 首页至少 8 个不同区块，每个区块回答一个新问题。
- 标题、标签、控件都用真实文字，不做成图片。跳转用带真实地址的链接，执行命令用按钮，禁用状态要说明原因。
- 手机导航要短。导航菜单字号接近 16px，用默认字距。
- **不用**：装饰性分割线、自造的标记、例行箭头、重复的巨大名字、强调用斜体、`01/02` 编号、栏目上方的小眉标、全大写等宽标签（只在 B 终端场景使用）、三卡并排、徽章、发光、玻璃效果、表情符号小标题。专栏进度“第 i / n 篇”是真实信息，不受此限制。
- 图标只用单色。素材只用原创或已授权的；没有素材时标注为“示意”。不编造任何数据、功能或成果。

**上线检查**
- 计划 2 中每个页面模板（首页、文章页、专栏页、标签页、归档页、关于页、Now 页、404）都要用 `look.mjs <页面> --kind portfolio` 检查，覆盖 1440、1024、768、390、320 五种宽度，其中 320 宽度会同时检查 reduced-motion。
- **FIX** 级问题必须修复；**REVIEW** 级问题逐条确认，并在计划的验收记录里写明处理结论。
- 检查只针对本地构建产物（`pnpm preview` 的本地地址或 `dist/` 下的文件）。截图保留在本地，不提交。
- 工具要求 Node 22 及以上和本地 Chrome，计划 2 的执行环境需要满足这一点；网站构建本身仍是 Node 20.19 即可。
- 工具产物在 `.taste-skill/` 目录，已加入 `.gitignore`。SKILL.md 中的停止钩子只对 Claude Code 生效，CodeBuddy 和 Cursor 需要手动执行 `look.mjs`。

## 5. 内容处理

### 5.1 内容集合

- `content.config.ts` 使用 glob loader，读取 `../source/source/_posts/**/*.md`，跳过 `.` 开头的文件和目录（例如 `ailearn/.workbuddy/`，与 Hexo 一致）。最终收录范围以 URL 对比测试为准。
- frontmatter 不做严格 schema 校验，原始数据交给 `lib/frontmatter.ts` 统一规范化（实测 413 篇中 59 篇没有 frontmatter、58 篇缺 `date`、54 篇缺 `title`，Hexo 对这些都是静默兜底）：
  - `date`，按顺序取值：
    1. frontmatter 中可以解析的日期。不带时区的时间一律按 `Asia/Shanghai` 解释，与 Hexo 使用系统时区的行为一致。js-yaml 会把 `2024-04-06 15:00:00` 当作 UTC 解析，这里要做校正。
    2. 只写了年份（如 `date: 2025`）时，按当年 1 月 1 日 00:00 处理。
    3. 缺失，或是无法解析的占位符（如 `2026-12-{日期}`）时，用该文件在 git 中首次提交的时间；如果文件尚未提交，用文件修改时间。这两种情况都记一条警告。
    4. 只有当以上全部拿不到时，才**中断构建**。
  - `title`：取 frontmatter 中的值；没有时取正文第一个 `# ` 标题；仍然没有时取文件名。从后两处取值时记警告。
  - `tags`：字符串转为单元素数组；数组中的非字符串元素用 `String()` 转换（与 Hexo 行为一致，会产生 `[object Object]` → `object-Object` 这类标签）。
  - `toc`：boolean；`top`：number；`permalink`：string；`capsule`：boolean 或 string。均为可选。
  - 其他字段原样透传。
- **不进入列表的文章**（`listed = false`），满足任一条件即可：带 `hide` 标签，或没有 frontmatter。这类文章仍然生成文章页、标签页，也会被 sitemap 收录；但不出现在首页、分页列表、归档、RSS、热力图统计中，也不建立搜索索引。
- `_posts/` 下的非 Markdown 文件（png、pptx、slide 等）**不输出**。实测 Hexo 也不输出这些文件。
- 文章中引用的 `/assets/...` 路径不变。`source/source/assets/` 的同步方式改为：新站只把其中的文件**新增或覆盖**到根目录 `assets/`，从不删除；构建时检查文章引用的 `/assets/` 文件是否存在。

### 5.2 Markdown 扩展

| 语法 | 实现 | 降级 |
|---|---|---|
| 代码块 | Shiki 在构建时高亮，有行号和复制按钮 | 复制失败时提示用户手动选择复制 |
| ` ```mermaid ` | 自定义 remark 插件把它标记为 `<pre class="mermaid">`，只在用到它的页面动态加载 mermaid，配色跟随当前场景风格。**这是图表的兜底层**，268 段全部保证可见 | 渲染失败时保留原始代码块 |
| `{% archify <id> %}` | 可交互图表与概念讲解，见 5.5 | 找不到图表数据时报警告；紧跟其后的 mermaid 代码块照常渲染 |
| `{% diagramsnet path %}` | 自定义 remark 插件，参数格式与 hexo-diagrams-net 保持一致，转换为 draw.io viewer 嵌入，同时保留指向 `.drawio` 文件的链接 | 参数解析失败时报警告，并输出原始文本 |
| `{% pullquote mindmap mindmap-md %}…{% endpullquote %}` | 实际用途是 hexo-simple-mindmap 脑图（4 处）。自定义 remark 插件把中间的列表包进 `<div class="mindmap">`，由客户端用 markmap 渲染成脑图 | 脚本未加载时显示为普通嵌套列表 |
| `$$…$$` | `remark-math`（关闭单个 `$` 的行内公式，避免金融类文章里的美元符号被误识别）+ `rehype-katex`，只在用到公式的页面引入 KaTeX CSS | — |
| 单个换行 | `remark-breaks`，与 hexo-renderer-marked 默认的 `breaks: true` 一致 | — |
| 其他不认识的 `{% %}` | 原样输出并报警告 | — |
| 外部链接 | 自动加上 `target="_blank" rel="noopener"`（与 Hexo `external_link: true` 一致） | — |

### 5.3 生成的数据

- **Pagefind**：在 `astro build` 之后执行 `pagefind --site dist`，只给文章页的正文区域（`data-pagefind-body`）建索引，需要支持中文。
- **RSS**：生成 `atom.xml`，包含最近 20 篇（排除 `hide`），只输出摘要。
- **Sitemap**：生成 `sitemap.xml`（`@astrojs/sitemap`，输出文件名调整为与旧路径一致），以及 `baidusitemap.xml`（自定义 endpoint，格式与现有文件一致）。
- **百度推送**：构建时把最新 3 篇文章的 URL 写入 `baidu_urls.txt`，与现有配置 `count: 3` 一致。

### 5.4 配置文件（`site/src/config/`）

- `profile.ts`：姓名 Qborfy、一句话定位、头像、社交链接、打赏二维码（`/assets/img/alipay.png` 等）、站点标题和描述。
- `projects.ts`：`[{ key: 'ailearn', name: 'AI 从零开始', href: '/series/ailearn/', … }, { key: 'fullstack', name: '全栈学习手册', href: '/fedlearn/', … }]`
- `series.ts`：专栏 key、显示名称、对应的目录前缀、排序方式（`filename` 或 `date`），初始包含 ailearn、finlearn、today、study、face100、lowcode、framework、ideas、share、translate、ainews、today_2024、wx、money。
- `now.md`：Now 页的 Markdown。

### 5.5 Archify 可交互图表（两层方案）

**它是什么**：Archify（tt-a1i/archify，Apache-2.0）是给 AI 助手用的作图 Skill，已按项目级安装到 `.codebuddy/skills/archify` 和 `.agents/skills/archify`（Cursor 与通用目录共用），`doctor` 检查通过。流程是：AI 助手读懂内容，写出一份带类型的图表数据（JSON），或者写一份 `.archify.md` 概念讲解稿；再由 CLI **确定性地**校验、布局、渲染，**这一步不需要 AI、不需要联网**。支持 10 种图表：`architecture`、`workflow`、`sequence`、`dataflow`、`lifecycle`、`erd`、`class`、`tree`、`timeline`、`waterfall`，以及一页式概念讲解（explainer）。交互包括点击聚焦、追踪上下游、高亮路径，支持深浅主题和中文。

**它不是什么**：不是能把 Mermaid 原样转过去的转换器，每张图都要 AI 理解后重写；也不是网站运行时的渲染库。所以采用两层方案：

| 层 | 负责 | 覆盖范围 |
|---|---|---|
| 兜底层 | mermaid 客户端渲染（5.2） | 全部 268 段 mermaid，原样保留在文章里 |
| 增强层 | Archify 可交互图表和概念讲解 | 新写的概念讲解；逐步迁移的高价值旧图，优先 `ailearn` 系列 |

**写作约定**
- 图表数据放在 `source/source/_archify/<专栏>/<名称>.<类型>.json`，概念讲解稿放在 `source/source/_archify/<专栏>/<名称>.archify.md`。`_` 开头的目录 Hexo 和新站都不会把它当文章。
- 文章中单独一段写 `{% archify ailearn/harness-loop %}`，类型由文件名后缀决定。
- 迁移旧图时，**原 mermaid 代码块保留，紧贴在标签下一段**。增强层渲染成功时，这段 mermaid 折叠成“查看 Mermaid 源”；找不到图表数据时，照常作为图表显示。
- 生成图表数据：在 AI 助手里调用 archify Skill，给它文章段落或 mermaid 源码，用 `--locale zh-CN`。生成后执行 `archify preview` 人工核对，确认无误再提交。**未经人工核对的图表数据不允许提交**，由 PR 描述清单和抽查保证，不靠工具。

**构建方式**（`site/src/integrations/archify.ts`）
- 构建开始时扫描 `_archify/`，对每份图表数据执行 `archify validate`，失败就**中断构建**。然后生成三样东西：
  - 可交互页面 `dist/diagrams/<id>.html`，用 `finalize` 命令
  - 浅色和深色两张静态海报 `dist/diagrams/<id>-light.svg`、`<id>-dark.svg`，用 `export-svg --theme both` 命令
- **缓存**：以“图表数据内容 + Archify 版本 + 风格预设”的 sha256 作为键，产物缓存在 `site/.archify-cache/`，没有变化就跳过。实测单张图渲染约 1 秒，几十张图不缓存也能接受，缓存是为了以后图多了也不变慢。
- CLI 路径固定为 `../.codebuddy/skills/archify/bin/archify.mjs`，要求 Node ≥ 18。找不到 CLI 时：已有缓存就用缓存产物并报警告；没有缓存则**中断构建**，避免线上页面引用不存在的图表。

**页面呈现**（性能是硬约束）
- 实测单个可交互页面 1.2MB（gzip 后 318KB），单张海报 218KB（gzip 后 114KB，内嵌了字体），**不能直接放进正文**。
- 正文里放一个 `<figure>`，内含 `<picture>`：根据当前浅色或深色主题选择对应海报，`loading="lazy"`，并写明宽高，避免布局跳动。下方放一个“交互查看”按钮。
- 点击按钮后打开 `<dialog>`，此时才把 `iframe src` 设为 `/diagrams/<id>.html`。关闭对话框时清空 `src`，释放内存。
- 没有 JS 时，按钮是指向 `/diagrams/<id>.html` 的普通链接，在新标签页打开。
- 打开对话框的动画用 4.5 的动效预设，iframe 内部不做任何动效。

**风格对应**：A 极简场景（文章页）默认用 `editorial` 预设，D 手账场景（关于、Now）用 `notebook` 预设。预设名以 `archify export-svg --help` 的实际输出为准，也可以在图表数据里单独指定。

**测试**
- `remark-archify` 插件的单元测试：标签解析；图表数据存在或不存在时的输出；紧跟的 mermaid 代码块被折叠；不在 `_archify/` 下的路径（如 `../`）被拒绝。
- 构建集成测试：用 Archify 自带的一份示例数据跑一次完整流程，断言 `dist/diagrams/` 下产出 HTML 和两张 SVG；修改数据后缓存失效，不修改则命中缓存。
- 端到端测试：打开一篇带 Archify 图的文章，点击“交互查看”，iframe 加载完成；首屏网络请求中**不包含** `/diagrams/*.html`。

## 6. 出错处理与测试

### 6.1 出错策略

| 类型 | 示例 | 行为 |
|---|---|---|
| 致命错误（中断构建或同步） | frontmatter YAML 语法错误；日期按 5.1 的全部兜底规则都拿不到；两篇文章生成相同 URL；sync 要写入保护目录；URL 对比测试发现旧文章或旧标签链接缺失 | 退出码非 0，输出文件路径和原因 |
| 警告（写入 `site/build-report.txt`，位于 dist 之外，不会被同步） | 日期或标题走了兜底规则；内链或图片失效（包括 49 处 `/posts/...` 和 45 处 `/2026/...` 形式的历史链接）；不认识的 `{% %}` 标签；diagramsnet 引用的文件不存在 | 继续构建，最后汇总条数 |
| 运行时降级 | mermaid 渲染失败；Pagefind 索引加载失败；不支持 View Transitions；开启了 reduced-motion | 见 5.2 和 4.3：⌘K 退回到标题匹配（基于构建时内联的标题清单），动画关闭 |

### 6.2 测试

- **单元测试（Vitest）**，放在 `site/tests/unit/`：
  - `lib/permalink`：普通路径、子目录、frontmatter `permalink` 覆盖、中文文件名
  - `lib/frontmatter`、`lib/dates`：`tags` 为字符串、数组或含对象；日期的各类格式与兜底链；标题兜底；`listed` 判定
  - `plugins/diagramsnet`、`plugins/mindmap`、`plugins/mermaid`、`plugins/unknown-tags`：输入 Markdown 片段，断言输出 HTML
  - `lib/stats`：热力图分桶、字数统计（排除代码块）、写作年数
  - `lib/command`：每个命令解析正确、未知命令的处理、空输入
  - `lib/series`：排序、上一篇/下一篇的边界情况
  - `lib/capsule`：刚好 2 年的边界、`capsule` 为 false 或字符串
  - `scripts/sync`：保护目录拦截、按 manifest 计算增删、首次同步不删除任何文件
- **URL 对比测试**（`site/tests/url-parity.test.ts`）：
  - 切换前，先用脚本把当前根目录的 Hexo 产物冻结成基线文件 `site/tests/fixtures/legacy-urls.json`。切换后根目录会被新站覆盖，因此测试只依赖这份基线。
  - **必须通过的检查**（缺一条就失败）：
    - 基线中所有“有对应 md 源文件”的文章 URL（实测 352 条）都要出现在 `dist/` 中
    - `baidusitemap.xml` 中的全部 URL 都要出现在 `dist/` 中
    - 所有标签页 `tags/{slug}/index.html` 都要出现在 `dist/` 中
  - **元数据对比**：冻结基线时同时从每篇已发布的 Hexo 文章页提取标题、日期、标签。新站构建出的 `posts.json` 与之逐篇比对，不一致就失败。以下属于有意差异，自动跳过：Hexo 标题为空的文章，以及 frontmatter 只写了年份或缺日期的文章。其他经确认可以接受的单篇差异，登记在 `site/tests/fixtures/meta-exceptions.json` 并写明原因。
  - **只报告、不失败的检查**：
    - `archives/`、`page/`、`tags/*/page/` 下的分页路径（只含隐藏文章的月份、`archives/1970/` 这类错误归档会消失，分页数也会随之变化）
    - 基线中没有 md 源文件的孤立文章页（实测 1 条：`study/promise-face.html`）。这类文件由 sync 保留，不会被删除
- 标签 slug 规则与 hexo-util `slugize` 一致：空白和特殊字符替换为 `-`，连续的 `-` 合并为一个，去掉首尾的 `-`，大小写保持不变。
- **端到端测试（Playwright）**，放在 `site/tests/e2e/`：
  - 首页、文章页（mermaid、数学公式、diagramsnet 各选一篇）、专栏页、关于页、Now 页、404 页都能正常渲染
  - ⌘K 能打开，搜索“harness”能命中并跳转，`cd ailearn` 能跳转
  - Konami 秘籍能切换到终端风
  - 404 页的终端命令可用
  - 每个页面截图留存
- **Lighthouse**：文章页和首页的 Performance、Accessibility 都要 ≥ 90（在 CI 或本地脚本中检查）。

## 7. 上线切换

1. **并行开发**：新站只构建到 `site/dist/`，Hexo 流程继续可用，两边互不影响。
2. **上线前检查**：单元测试、URL 对比测试、端到端测试全部通过，并人工抽查各场景页面。
3. **首次切换**：执行 `scripts/deploy.sh`，sync 首次只写不删，生成 manifest，然后提交（单独一个 commit）并部署。
4. **清理（观察一周后，单独提交）**：删除 `source/` 下的 Hexo 配置、`themes/yilia-plus`、`db.json`，以及根目录的旧主题产物（`main.*.js/css`、`mobile.*.js`、`slider.*.js`、`css/`、`js/`、`fonts/`、`fancybox/`、`live2d_models/`、`plugins/`、`lib/`、`gitment/`、`search/`、`search.xml`、`content.json`、`test.html` 等）。`2017/`、`2019/` 是更早的日期格式旧链接，**保留不删**。删除前逐个确认不被子站或文章引用。同时轮换泄露的 token，删除 `depoly1.sh`。
   - 文章源 `source/source/_posts/` 和 `source/source/assets/` 保留在原位，不移动。
5. **回滚**：`git revert` 掉首次切换的 commit 并重新部署，即可回到 Hexo 产物。

## 8. 写作与日常使用

- 写作：在 `source/source/_posts/<专栏>/` 下新建 `.md`，frontmatter 与现在一致。
- 本地预览：`cd site && pnpm dev`
- 发布：`pnpm deploy`（调用 `scripts/deploy.sh`）
- 修改个人信息、项目、专栏、近况：编辑 `site/src/config/` 下的对应文件。

## 9. 待定与风险

- **霞鹜文楷体积**：完整字体约 10MB+，需要按页面子集化或使用 CDN 分片版本；具体选型放在实现计划中给出。
- **Pagefind 中文分词**：Pagefind 默认支持中文，但效果需要实测；如果命中率不理想，退回到构建时生成“标题 + 摘要 + 标签”的 JSON，客户端用 fuse.js 做模糊匹配。
- **Astro 版本**：锁定 `astro@5.18.x`。目前最新的是 7.x，升级作为后续独立任务。
- **git 首次提交时间**：浅克隆（如 CI 中的 `--depth 1`）下拿到的时间不准，部署必须基于完整历史。读取 git 输出时要加 `-c core.quotePath=false`（否则中文路径会被转义）和 `--no-renames`（否则移动过的文章拿不到时间）。
- **Archify 的维护和安全**：它以 Skill 形式运行，拥有 AI 助手的全部权限。安装时 GitHub 安全评估因请求限流被跳过，所以升级前要先查看差异。构建只调用本地 CLI 的 `validate`、`finalize`、`export-svg` 三个命令，不调用任何需要联网或 AI 的子命令。版本以 `skills-lock.json` 中记录的 commit 为准。
- **anime.js 版本变动**：v4 到 v5 的 API 有变化，网上的示例很多还是旧版本写法。对策：精确锁定版本，计划 2 先写导出名称的冒烟测试，并且所有调用都收在 `src/motion/` 里。

## 10. 实现计划拆分

按以下计划依次实施，每个计划完成后都可以独立验证：

1. 内容管线与 URL 一致性：搭建 Astro、读取并规范化内容、实现 Markdown 扩展、生成朴素页面（含标签和归档分页）、URL 与元数据对比测试、失效链接检查
2. 视觉、页面与动效基础：吉祥物 SVG 与取色、设计令牌、四种场景布局、`src/motion/` 动效模块与各场景预设、期刊式首页（8 个区块）、文章页、专栏页、关于页、Now 页、RSS 与 sitemap；每个页面模板通过 taste-skill `look.mjs` 五种宽度检查（4.6）。开始前需要用户选定吉祥物
3. 标志性交互与图表：⌘K 命令面板、写作热力图、页面切换动画、专栏进度、时间胶囊、终端彩蛋、mermaid 与 markmap 的客户端渲染、Archify 构建集成与 `{% archify %}` 插件（5.5）。这些交互的动效都调用计划 2 的预设
5. 图表迁移（内容工作，可与计划 3 之后的工作并行）：用 archify Skill 把 `ailearn` 系列中结构复杂的 mermaid 图逐篇迁移为 Archify 图表，每篇单独提交，人工核对后合并。每批迁移前先列出清单给用户确认
4. 同步、部署与上线：sync 脚本、`deploy.sh`、端到端测试、Lighthouse 检查（含动效性能预算）、上线切换
