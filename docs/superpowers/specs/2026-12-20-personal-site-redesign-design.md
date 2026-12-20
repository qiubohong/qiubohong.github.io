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

主要依赖：`astro`、`@astrojs/rss`、`@astrojs/sitemap`、`shiki`（Astro 内置）、`mermaid`（客户端按需加载）、`remark-math` + `rehype-katex`、`pagefind`、`vitest`、`@playwright/test`。包管理器使用 pnpm。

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
│   │   ├── plugins/           # remark/rehype 插件：diagramsnet、pullquote、mermaid 标记
│   │   ├── styles/            # tokens.css + 四个场景主题 theme-{tech,minimal,journal,terminal}.css
│   │   ├── components/        # Hero、ProjectCard、Heatmap、CommandPalette、SeriesProgress、TimeCapsule …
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
| `/index.html` | 首页：Hero、项目（2 个）、写作热力图与数据、精选文章、最新文章、Now 卡片 | C 科技感为主，Now/数据卡片用 D 手账风 |
| `/{相对路径}.html` | 文章详情（**旧 URL 原样**） | A 极简 |
| `/page/{n}/index.html` | 文章分页列表（保留旧路径，每页 10 篇） | A |
| `/archives/index.html`、`/archives/{yyyy}/…` | 归档（保留旧路径结构） | A |
| `/tags/{tag}/index.html` | 标签页（保留旧路径） | A |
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

- 品牌强调色：`--accent: #8b5cf6`（紫），四种风格共用。
- 字体：中文正文用霞鹜文楷（LXGW WenKai，按需子集化或从 CDN 加载），代码用 JetBrains Mono，界面字体用系统 sans。
- 间距、圆角、字号阶梯四种风格共用，每种风格只覆盖颜色、背景和字体族变量。
- 品牌标志：Q 字 Logo（SVG），四种风格下自动适配颜色。

### 4.2 四种场景风格

| 风格 | 特征 | 用在 |
|---|---|---|
| A 极简排版 | 米白底 `#fafaf7`，衬线/楷体正文，正文宽度约 68ch，大量留白 | 文章、列表、归档、标签、专栏 |
| B 极客终端 | `#0d1117` 底，等宽字体，绿色提示符，光标闪烁 | 404、⌘K 面板、Konami 模式 |
| C 现代科技 | 深色径向渐变、玻璃卡片、渐变标题、轻微视差 | 首页 Hero、项目区 |
| D 温暖手账 | `#f5efe3` 纸感底、圆角白卡、下沉阴影、表情符号小标题 | 关于、Now、首页数据卡片、时间胶囊便签 |

所有风格都要支持 `prefers-reduced-motion`，文字对比度满足 WCAG AA。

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
7. **统一品牌元素**：见 4.1。

### 4.4 页面内容

- **首页**依次为：
  - Hero：姓名、一句话定位、社交链接
  - 项目区：「AI 从零开始」链接到 `/series/ailearn/`；「全栈学习手册」链接到 `/fedlearn/`，只改展示名称和描述，子站本身不动
  - 写作热力图与数据
  - 精选文章：frontmatter 中有 `top` 的文章，按 `top` 值降序排列，最多 6 篇
  - 最新文章：最近 6 篇，排除 `hide`
  - Now 卡片：取 `now.md` 的摘要
- **文章页**依次为：时间胶囊（满足条件时）→ 标题与元信息（日期、标签、字数、阅读时长）→ 专栏进度（满足条件时）→ 正文 → 目录（`toc: true` 时显示在侧边栏并跟随滚动高亮）→ 打赏二维码 → 上一篇/下一篇。
- **关于页**：读取 `profile.ts` 和一段 Markdown 自述，D 手账风。
- **Now 页**：渲染 `src/config/now.md`。

## 5. 内容处理

### 5.1 内容集合

- `content.config.ts` 使用 glob loader，读取 `../source/source/_posts/**/*.md`。**收录范围与 Hexo 完全一致**：跳过 `_` 开头的文件和目录，以及 Hexo 的 `skip_render` 规则；最终以 URL 对比测试为准。
- frontmatter schema（zod，宽松模式）：
  - `title`：string，必填
  - `date`：日期，必填，解析失败时**中断构建**并报出文件路径
  - `tags`：string 或 string[]，统一转成数组，可选
  - `toc`：boolean，可选
  - `top`：number，可选
  - `permalink`：string，可选
  - `capsule`：boolean 或 string，可选
  - 其他字段原样透传
- 带 `hide` 标签的文章：仍然生成文章页，但不出现在首页、分页列表、归档、RSS、热力图统计中；可以被 sitemap 收录；不建立搜索索引。
- `_posts/` 下的非 Markdown 资源（图片、pptx 等）按 Hexo 现在的行为原样复制到对应路径，由对比测试保证一致。
- 文章中引用的 `/assets/...` 路径不变。`source/source/assets/` 的同步方式改为：新站只把其中的文件**新增或覆盖**到根目录 `assets/`，从不删除；构建时检查文章引用的 `/assets/` 文件是否存在。

### 5.2 Markdown 扩展

| 语法 | 实现 | 降级 |
|---|---|---|
| 代码块 | Shiki 在构建时高亮，有行号和复制按钮 | 复制失败时提示用户手动选择复制 |
| ` ```mermaid ` | 自定义 remark 插件把它标记为 `<pre class="mermaid">`，只在用到它的页面动态加载 mermaid，配色跟随当前场景风格 | 渲染失败时保留原始代码块 |
| `{% diagramsnet path %}` | 自定义 remark 插件，参数格式与 hexo-diagrams-net 保持一致，转换为 draw.io viewer 嵌入，同时保留指向 `.drawio` 文件的链接 | 参数解析失败时报警告，并输出原始文本 |
| `{% pullquote %}…{% endpullquote %}` | 自定义 remark 插件，转换为 `<blockquote class="pullquote">` | — |
| `$…$` / `$$…$$` | `remark-math` + `rehype-katex`，只在用到公式的页面引入 KaTeX CSS | — |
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

## 6. 出错处理与测试

### 6.1 出错策略

| 类型 | 示例 | 行为 |
|---|---|---|
| 致命错误（中断构建或同步） | frontmatter 日期无法解析；两篇文章生成相同 URL；sync 要写入保护目录；URL 对比测试发现旧链接缺失 | 退出码非 0，输出文件路径和原因 |
| 警告（写入 `site/build-report.txt`，位于 dist 之外，不会被同步） | 内链或图片失效（包括 49 处 `/posts/...` 和 45 处 `/2026/...` 形式的历史链接）；不认识的 `{% %}` 标签；diagramsnet 参数异常 | 继续构建，最后汇总条数 |
| 运行时降级 | mermaid 渲染失败；Pagefind 索引加载失败；不支持 View Transitions；开启了 reduced-motion | 见 5.2 和 4.3：⌘K 退回到标题匹配（基于构建时内联的标题清单），动画关闭 |

### 6.2 测试

- **单元测试（Vitest）**，放在 `site/tests/unit/`：
  - `lib/permalink`：普通路径、子目录、frontmatter `permalink` 覆盖、中文文件名
  - `lib/frontmatter`：`tags` 为字符串或数组、缺少日期、日期格式非法
  - `plugins/diagramsnet`、`plugins/pullquote`、`plugins/mermaid`：输入 Markdown 片段，对比输出 HTML 快照
  - `lib/stats`：热力图分桶、字数统计（排除代码块）、写作年数
  - `lib/command`：每个命令解析正确、未知命令的处理、空输入
  - `lib/series`：排序、上一篇/下一篇的边界情况
  - `lib/capsule`：刚好 2 年的边界、`capsule` 为 false 或字符串
  - `scripts/sync`：保护目录拦截、按 manifest 计算增删、首次同步不删除任何文件
- **URL 对比测试**（`site/tests/url-parity.test.ts`）：新站 `dist/` 中的文章 URL 集合必须**包含**现有 `baidusitemap.xml` 的 353 条 URL，以及当前根目录下所有 Hexo 生成的文章 html 路径（用 `content.json` 和文件扫描交叉确认），并检查 `page/`、`tags/`、`archives/` 的路径结构。只要缺一条，测试就失败。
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
4. **清理（观察一周后，单独提交）**：删除 `source/` 下的 Hexo 配置、`themes/yilia-plus`、`db.json`，以及根目录的旧主题产物（`main.*.js/css`、`mobile.*.js`、`slider.*.js`、`css/`、`js/`、`fonts/`、`fancybox/`、`live2d_models/`、`plugins/`、`lib/`、`gitment/`、`search/`、`search.xml`、`content.json`、`test.html`、`2017/`、`2019/` 等）。删除前逐个确认不被子站或文章引用。同时轮换泄露的 token，删除 `depoly1.sh`。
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
- **非 Markdown 资源的复制行为**：需要先确认 Hexo 对 `_posts/` 下 pptx、png 等文件的实际产出，新站对齐，由 URL 对比测试兜底。
