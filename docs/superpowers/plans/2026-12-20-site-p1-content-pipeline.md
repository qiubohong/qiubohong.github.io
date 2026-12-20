# 计划 1：内容管线与 URL 一致性 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal：** 在 `site/` 下搭建 Astro 5 项目。它直接读取 `source/source/_posts/**/*.md`，规范化 frontmatter，处理 Hexo 扩展语法，生成朴素的（无样式）文章页、标签页、归档页和分页页，并用 URL 对比测试证明旧链接一个都不少。

**Architecture：** Astro Content Layer 用 glob loader 读取文章目录，不移动任何文件。所有业务规则（日期、标题、标签、URL、归档分组）放在 `src/lib/` 下的纯函数里，用 Vitest 做单元测试。Hexo 标签语法用自定义 remark 插件处理。警告通过 `globalThis` 上的共享存储收集，构建结束时写入 `site/build-report.txt`。旧站的 URL **以及每篇文章的标题、日期、标签**先从已发布的 Hexo 页面冻结成基线 `tests/fixtures/legacy-urls.json`，再和 `dist/` 及 `dist/posts.json` 逐条对比。日期、标签、slug 这些规则不靠猜测，由 353 篇真实结果兜底；有意的差异必须登记在 `meta-exceptions.json` 里并写明原因。

**Tech Stack：** Astro 5.18.2、TypeScript、Vitest 3、unified/remark/rehype（remark-breaks、remark-math、rehype-katex、rehype-external-links）、pnpm、Node 20.19。

**设计文档：** `docs/superpowers/specs/2026-12-20-personal-site-redesign-design.md`（第 3、5、6 节）

**本计划不包含：** 视觉样式、anime.js 动效模块、首页设计、专栏页、关于页、Now 页、RSS/sitemap（计划 2）；⌘K、热力图、mermaid/markmap 的客户端渲染（计划 3）；sync 与部署（计划 4）。本计划**不会修改仓库根目录下的任何站点文件**。

---

## 文件结构

```
site/
├── package.json
├── astro.config.mjs
├── tsconfig.json
├── vitest.config.ts
├── scripts/
│   ├── lib/walk.mjs                 # 递归遍历文件
│   ├── lib/legacy.mjs               # 由旧站文件清单生成基线（纯函数）
│   ├── lib/links.mjs                # 提取、判定内链（纯函数）
│   ├── snapshot-legacy-urls.mjs     # 生成 tests/fixtures/legacy-urls.json
│   └── check-links.mjs              # 构建后检查失效内链，追加到 build-report.txt
├── src/
│   ├── content.config.ts            # posts 集合
│   ├── lib/
│   │   ├── paths.ts                 # 仓库、源文件路径常量，displayPath
│   │   ├── report.ts                # 警告收集（globalThis 共享）
│   │   ├── slugize.ts               # 与 hexo-util slugize 一致
│   │   ├── tags.ts                  # 按标签分组，生成标签链接
│   │   ├── dates.ts                 # 日期解析，Asia/Shanghai 处理
│   │   ├── git-dates.ts             # git 首次提交时间
│   │   ├── permalink.ts             # 生成 URL、检查冲突、生成 href
│   │   ├── frontmatter.ts           # 规范化单篇文章元数据
│   │   ├── archive.ts               # 按月分组、分页
│   │   └── posts.ts                 # 依赖 astro:content，汇总全部文章
│   ├── plugins/
│   │   ├── html.ts                  # escapeHtml
│   │   ├── hexo-tag.ts              # 解析 {% name args %}
│   │   ├── remark-mermaid.ts
│   │   ├── remark-diagramsnet.ts
│   │   ├── remark-mindmap.ts
│   │   └── remark-unknown-tags.ts
│   ├── integrations/
│   │   ├── build-report.ts          # 构建结束时写入 build-report.txt
│   │   └── legacy-assets.ts         # 开发环境下提供 /assets/*
│   ├── components/PlainPostList.astro
│   ├── layouts/PlainLayout.astro
│   └── pages/
│       ├── index.astro
│       ├── [...slug].astro
│       ├── page/[n]/index.astro
│       ├── posts.json.ts             # 文章元数据清单（对比测试 + ⌘K 降级）
│       ├── tags/[tag]/index.astro, tags/[tag]/page/[n]/index.astro
│       └── archives/index.astro, archives/page/[n]/index.astro, archives/[year]/index.astro, archives/[year]/[month]/index.astro
└── tests/
    ├── fixtures/legacy-urls.json     # 旧站 URL + 每篇元数据基线（切换前冻结）
    ├── fixtures/meta-exceptions.json # 经确认的有意差异
    ├── helpers/md.ts
    ├── unit/*.test.ts
    └── url-parity.test.ts
```

约定：
- 所有命令都在 `site/` 目录下执行（`cd site`），除非另有说明。`src/lib/paths.ts` 依赖 `process.cwd()` 就是 `site/`。
- 提交时**只 add 明确列出的路径**。工作区里本来就有用户未提交的改动（如 `source/db.json`），不要用 `git add -A` 或 `git add .`。
- **暂存区里有用户自己暂存的文件**（2026-12-20 时约 7096 个：新文章、Skill 安装文件、`skills-lock.json`）。所以每次提交都要写成 `git commit -m "…" -- <路径>`，只提交列出的路径，其余暂存内容保持原样。提交后用 `git --no-pager show --stat HEAD` 核对，只能包含本任务的文件；多出任何文件，立即 `git reset --soft HEAD~1`，再按路径重新提交。

## 执行分组（子代理模式）

任务仍按 TDD 粒度编写、逐个提交，但派发子代理时按下表合并成 9 批，评审轮次从 19 次减少到 9 次。每批结束后由主代理检查：测试通过、提交只包含列出的文件、没有违反设计文档。

| 批次 | 任务 | 内容 | 批末检查 |
|---|---|---|---|
| 1 | 0、1 | 建分支、搭建项目、验证输出路径 | Task 1 Step 7 的 6 个文件存在且文件名是中文 |
| 2 | 2 | 冻结旧站基线（URL + 元数据） | 基线数量与 Step 7 的预期一致 |
| 3 | 3、4 | 路径、警告收集、slug、标签分组 | slug 对旧站 91 个标签名幂等 |
| 4 | 5、6 | 日期解析、git 首次提交时间 | 全部单元测试通过 |
| 5 | 7、8、9 | URL、元数据规范化、归档分页 | 全部单元测试通过 |
| 6 | 10–14 | Hexo 标签与 4 个 remark 插件 | 全部单元测试通过 |
| 7 | 15 | 内容集合与 Astro 配置 | `astro sync` 能解析全部文件 |
| 8 | 16、17 | 页面、失效链接检查 | Task 16 Step 10 的抽查全部通过 |
| 9 | 18 | URL 与元数据对比、全量验收 | 对比测试全部通过，例外清单已汇报 |

---

### Task 0：建分支

- [ ] **Step 1：从当前分支切出新分支**

在仓库根目录执行：

```bash
git checkout -b feat/site-redesign
git --no-pager log --oneline -1
```

Expected：输出切换成功，并显示最新提交（设计文档与本计划的提交）。

---

### Task 1：搭建 Astro 项目，验证输出路径格式

**Files：**
- Create: `site/package.json`, `site/astro.config.mjs`, `site/tsconfig.json`, `site/vitest.config.ts`
- Create（临时冒烟测试用，Task 16 中删除或替换）: `site/src/pages/index.astro`, `site/src/pages/[...slug].astro`, `site/src/pages/tags/[tag]/index.astro`
- Modify: `.gitignore`

- [ ] **Step 1：创建 `site/package.json`**

```json
{
  "name": "qborfy-site",
  "private": true,
  "type": "module",
  "engines": {
    "node": ">=20.19"
  },
  "scripts": {
    "dev": "astro dev",
    "build": "rm -rf node_modules/.astro .astro && astro build",
    "preview": "astro preview",
    "check": "astro check",
    "snapshot:legacy": "node scripts/snapshot-legacy-urls.mjs",
    "test": "vitest run tests/unit",
    "test:parity": "vitest run tests/url-parity.test.ts"
  }
}
```

`build` 先删除内容缓存，确保每次构建都会重新跑 remark 插件，警告才不会因为缓存而漏掉。

- [ ] **Step 2：安装依赖**

```bash
cd site
pnpm add astro@5.18.2 remark-breaks@^4 remark-math@^6 rehype-katex@^7 rehype-external-links@^3 unist-util-visit@^5 mdast-util-to-string@^4
pnpm add -D vitest@^3.2 typescript@^5 @astrojs/check@^0.9 @types/node@^20 @types/mdast@^4 vfile@^6 unified@^11 remark-parse@^11 remark-rehype@^11 rehype-stringify@^10
```

Expected：生成 `site/pnpm-lock.yaml` 和 `site/node_modules/`，没有报错。

- [ ] **Step 3：创建 `site/tsconfig.json`**

```json
{
  "extends": "astro/tsconfigs/strict",
  "include": [".astro/types.d.ts", "**/*"],
  "exclude": ["dist", "node_modules"]
}
```

- [ ] **Step 4：创建 `site/vitest.config.ts`**

```ts
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    environment: 'node',
    include: ['tests/**/*.test.ts'],
  },
});
```

- [ ] **Step 5：创建最小的 `site/astro.config.mjs`**

```js
import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://www.qborfy.com',
  outDir: './dist',
  trailingSlash: 'ignore',
  build: {
    format: 'preserve',
  },
});
```

- [ ] **Step 6：创建三个冒烟测试路由**

`site/src/pages/index.astro`：

```astro
---
---
<html lang="zh-CN"><body><h1>smoke</h1></body></html>
```

`site/src/pages/[...slug].astro`：

```astro
---
export function getStaticPaths() {
  return [
    { params: { slug: 'demo/hello' } },
    { params: { slug: 'lowcode/index' } },
    { params: { slug: 'ailearn/AI从零开始-大纲评审报告' } },
  ];
}
const { slug } = Astro.params;
---
<html lang="zh-CN"><body><h1>{slug}</h1></body></html>
```

`site/src/pages/tags/[tag]/index.astro`：

```astro
---
export function getStaticPaths() {
  return [{ params: { tag: '中文标签' } }, { params: { tag: 'AI-Agent' } }];
}
const { tag } = Astro.params;
---
<html lang="zh-CN"><body><h1>{tag}</h1></body></html>
```

- [ ] **Step 7：构建并验证输出路径**

```bash
pnpm build
ls dist/index.html dist/demo/hello.html dist/lowcode/index.html "dist/ailearn/AI从零开始-大纲评审报告.html" "dist/tags/中文标签/index.html" dist/tags/AI-Agent/index.html
```

Expected：6 个文件全部存在，文件名是**未转义的中文**。如果 `[...slug]` 生成的是 `demo/hello/index.html`，或者中文变成了 `%E4...` 这样的转义形式，**停下来**，向用户报告实际产物结构。后续所有 URL 设计都依赖这个结果。

- [ ] **Step 8：更新 `.gitignore`（仓库根目录）**

在现有的 `site/build-report.txt` 那一行后面追加：

```
site/.astro
```

（`**/dist` 和 `**/node_modules` 已经忽略了 `site/dist`、`site/node_modules`。）

- [ ] **Step 9：提交**

```bash
cd ..
git add .gitignore site/package.json site/pnpm-lock.yaml site/tsconfig.json site/vitest.config.ts site/astro.config.mjs site/src/pages
git commit -m "feat(site): 初始化 Astro 项目并验证 preserve 输出格式" -- .gitignore site/package.json site/pnpm-lock.yaml site/tsconfig.json site/vitest.config.ts site/astro.config.mjs site/src/pages
```

---

### Task 2：冻结旧站 URL 基线

**Files：**
- Create: `site/scripts/lib/walk.mjs`, `site/scripts/lib/legacy.mjs`, `site/scripts/snapshot-legacy-urls.mjs`
- Create: `site/tests/unit/legacy.test.ts`
- Create（由脚本生成）: `site/tests/fixtures/legacy-urls.json`

- [ ] **Step 1：编写失败的测试 `site/tests/unit/legacy.test.ts`**

```ts
import { describe, expect, it } from 'vitest';
import { buildLegacySnapshot, extractPostMeta } from '../../scripts/lib/legacy.mjs';

const baiduXml = `<?xml version="1.0"?><urlset>
<url><loc>https://www.qborfy.com/ailearn/jev/01.html</loc></url>
<url><loc>https://www.qborfy.com/ailearn/AI%E4%BB%8E%E9%9B%B6.html</loc></url>
<url><loc>https://www.qborfy.com/</loc></url>
</urlset>`;

describe('buildLegacySnapshot', () => {
  const snapshot = buildLegacySnapshot({
    sourceIds: ['ailearn/jev/01.md', 'ailearn/AI从零.md', 'test.md', 'new/unpublished.md'],
    postDirHtml: ['ailearn/jev/01.html', 'ailearn/AI从零.html', 'study/promise-face.html'],
    rootLevelHtml: ['index.html', '404.html', 'test.html'],
    tagsHtml: ['tags/AI-Agent/index.html', 'tags/AI-Agent/page/2/index.html'],
    archivesHtml: ['archives/index.html', 'archives/2026/index.html'],
    pagesHtml: ['page/2/index.html'],
    baiduXml,
  });

  it('只把有 md 源文件的旧 html 记为文章', () => {
    expect(snapshot.posts).toEqual(['ailearn/AI从零.html', 'ailearn/jev/01.html', 'test.html']);
  });

  it('文章目录里没有源文件的 html 记为孤立页面', () => {
    expect(snapshot.orphans).toEqual(['study/promise-face.html']);
  });

  it('标签首页与标签分页分开收录', () => {
    expect(snapshot.tags).toEqual(['tags/AI-Agent/index.html']);
    expect(snapshot.tagPages).toEqual(['tags/AI-Agent/page/2/index.html']);
  });

  it('解码百度 sitemap 中的 URL，并把目录 URL 映射为 index.html', () => {
    expect(snapshot.baidu).toEqual(['ailearn/AI从零.html', 'ailearn/jev/01.html', 'index.html']);
  });

  it('归档和分页原样保留', () => {
    expect(snapshot.archives).toEqual(['archives/2026/index.html', 'archives/index.html']);
    expect(snapshot.pages).toEqual(['page/2/index.html']);
  });
});

describe('extractPostMeta（从已发布的 Hexo 文章页提取元数据，作为对比基准）', () => {
  const html = `<html><head><title>A &amp; B：测试 | Qborfy知识库</title></head><body>
<time datetime="2023-01-22T13:51:01.000Z" itemprop="datePublished">2023-01-22</time>
<a class="article-tag-list-link color3">置顶</a>
<a class="article-tag-list-link color5">技术分享</a>
<a class="article-tag-list-link color4">低代码</a>
<time datetime="2024-01-01T00:00:00.000Z">更新</time>
</body></html>`;

  it('提取标题（去掉站点后缀并解码实体）、第一个 datetime、标签（去掉主题注入的“置顶”）', () => {
    expect(extractPostMeta(html)).toEqual({
      title: 'A & B：测试',
      date: '2023-01-22T13:51:01.000Z',
      tags: ['技术分享', '低代码'],
    });
  });

  it('缺少字段时返回 null 或空数组', () => {
    expect(extractPostMeta('<title>Qborfy知识库</title>')).toEqual({ title: null, date: null, tags: [] });
  });
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- legacy
```

Expected：FAIL，提示找不到模块 `../../scripts/lib/legacy.mjs`。

- [ ] **Step 3：创建 `site/scripts/lib/walk.mjs`**

```js
import { readdirSync } from 'node:fs';
import path from 'node:path';

/**
 * 递归遍历 dir 下的所有文件，返回绝对路径。
 * @param {string} dir
 * @param {(file: string) => boolean} [filter]
 * @returns {Generator<string>}
 */
export function* walkFiles(dir, filter = () => true) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) yield* walkFiles(full, filter);
    else if (entry.isFile() && filter(full)) yield full;
  }
}
```

- [ ] **Step 4：创建 `site/scripts/lib/legacy.mjs`**

```js
/**
 * @param {{
 *   sourceIds: string[],      // _posts 下 md 的相对路径，如 'ailearn/a.md'
 *   postDirHtml: string[],    // 仓库根目录下“文章目录”中的 html 相对路径
 *   rootLevelHtml: string[],  // 仓库根目录第一层的 html 文件名
 *   tagsHtml: string[],
 *   archivesHtml: string[],
 *   pagesHtml: string[],
 *   baiduXml: string,
 * }} input
 */
export function buildLegacySnapshot(input) {
  const expected = new Set(input.sourceIds.map((id) => id.replace(/\.md$/, '.html')));
  const posts = [];
  const orphans = [];
  for (const file of input.postDirHtml) (expected.has(file) ? posts : orphans).push(file);
  for (const file of input.rootLevelHtml) if (expected.has(file)) posts.push(file);

  const tags = input.tagsHtml.filter((file) => /^tags\/[^/]+\/index\.html$/.test(file));
  const tagPages = input.tagsHtml.filter((file) => /^tags\/[^/]+\/page\/\d+\/index\.html$/.test(file));

  const baidu = [...input.baiduXml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((match) => {
    let rel = decodeURIComponent(new URL(match[1].trim()).pathname).replace(/^\/+/, '');
    if (rel === '' || rel.endsWith('/')) rel += 'index.html';
    return rel;
  });

  const uniqSorted = (list) => [...new Set(list)].sort();
  return {
    posts: uniqSorted(posts),
    orphans: uniqSorted(orphans),
    tags: uniqSorted(tags),
    tagPages: uniqSorted(tagPages),
    baidu: uniqSorted(baidu),
    archives: uniqSorted(input.archivesHtml),
    pages: uniqSorted(input.pagesHtml),
  };
}

const SITE_SUFFIX = ' | Qborfy知识库';
const THEME_INJECTED_TAGS = new Set(['置顶']);

/** @param {string} s */
function decodeEntities(s) {
  return s
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
    .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(Number(d)))
    .replace(/&amp;/g, '&');
}

/**
 * 从 Hexo（yilia-plus 主题）生成的文章页中提取元数据，作为新管线的对比基准。
 * @param {string} html
 * @returns {{ title: string | null, date: string | null, tags: string[] }}
 */
export function extractPostMeta(html) {
  const rawTitle = /<title>([^<]*)<\/title>/.exec(html)?.[1] ?? '';
  const title = rawTitle.endsWith(SITE_SUFFIX) ? decodeEntities(rawTitle.slice(0, -SITE_SUFFIX.length)).trim() : null;
  const date = /<time[^>]*\sdatetime="([^"]+)"/.exec(html)?.[1] ?? null;
  const tags = [...html.matchAll(/class="article-tag-list-link[^"]*"[^>]*>([^<]+)</g)]
    .map((m) => decodeEntities(m[1]).trim())
    .filter((t) => t && !THEME_INJECTED_TAGS.has(t));
  return { title: title || null, date, tags: [...new Set(tags)] };
}
```

- [ ] **Step 5：运行测试，确认通过**

```bash
pnpm test -- legacy
```

Expected：7 个测试全部 PASS。

- [ ] **Step 6：创建 `site/scripts/snapshot-legacy-urls.mjs`**

```js
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { buildLegacySnapshot, extractPostMeta } from './lib/legacy.mjs';
import { walkFiles } from './lib/walk.mjs';

const SITE = process.cwd();
const REPO = path.resolve(SITE, '..');
const POSTS = path.join(REPO, 'source', 'source', '_posts');
const OUT = path.join(SITE, 'tests', 'fixtures', 'legacy-urls.json');

const toRel = (base, file) => path.relative(base, file).split(path.sep).join('/');
const isDotPath = (rel) => rel.split('/').some((seg) => seg.startsWith('.'));
const htmlUnder = (dir) =>
  existsSync(path.join(REPO, dir))
    ? [...walkFiles(path.join(REPO, dir), (f) => f.endsWith('.html'))].map((f) => toRel(REPO, f))
    : [];

const sourceIds = [...walkFiles(POSTS, (f) => f.endsWith('.md'))]
  .map((f) => toRel(POSTS, f))
  .filter((rel) => !isDotPath(rel));

const topDirs = readdirSync(POSTS, { withFileTypes: true })
  .filter((e) => e.isDirectory() && !e.name.startsWith('.'))
  .map((e) => e.name);

const postDirHtml = topDirs.flatMap((dir) => htmlUnder(dir));
const rootLevelHtml = readdirSync(REPO, { withFileTypes: true })
  .filter((e) => e.isFile() && e.name.endsWith('.html'))
  .map((e) => e.name);

const snapshot = buildLegacySnapshot({
  sourceIds,
  postDirHtml,
  rootLevelHtml,
  tagsHtml: htmlUnder('tags'),
  archivesHtml: htmlUnder('archives'),
  pagesHtml: htmlUnder('page'),
  baiduXml: readFileSync(path.join(REPO, 'baidusitemap.xml'), 'utf8'),
});

/** 每篇旧文章的标题、日期、标签，作为计划 1 Task 18 元数据对比测试的基准 */
const meta = Object.fromEntries(
  snapshot.posts.map((rel) => [rel, extractPostMeta(readFileSync(path.join(REPO, rel), 'utf8'))]),
);

mkdirSync(path.dirname(OUT), { recursive: true });
writeFileSync(OUT, `${JSON.stringify({ generatedAt: new Date().toISOString(), ...snapshot, meta }, null, 2)}\n`);
console.log(
  `[snapshot] posts=${snapshot.posts.length} orphans=${snapshot.orphans.length} tags=${snapshot.tags.length} ` +
    `tagPages=${snapshot.tagPages.length} baidu=${snapshot.baidu.length} archives=${snapshot.archives.length} ` +
    `pages=${snapshot.pages.length} metaWithDate=${Object.values(meta).filter((m) => m.date).length}`,
);
```

- [ ] **Step 7：生成基线**

```bash
pnpm snapshot:legacy
```

Expected（基于 2026-12-20 的实测数据）：`posts` 约 353（352 篇目录内文章加上根目录的 `test.html`），`orphans=1`（`study/promise-face.html`），`tags=91`，`tagPages=98`，`baidu=353`，`archives=160`，`pages=35`，`metaWithDate` 等于 `posts`。如果数字偏差很大，先检查根目录是否被其他操作改过，确认后再继续。

**这份基线是切换前唯一的机会。** 切换后根目录会被新站覆盖，基线无法重新生成，所以 Step 1 的单元测试必须保留，它保证生成逻辑本身是对的。

- [ ] **Step 8：提交**

```bash
cd ..
git add site/scripts/lib/walk.mjs site/scripts/lib/legacy.mjs site/scripts/snapshot-legacy-urls.mjs site/tests/unit/legacy.test.ts site/tests/fixtures/legacy-urls.json
git commit -m "test(site): 冻结旧站 URL 基线 legacy-urls.json" -- site/scripts/lib/walk.mjs site/scripts/lib/legacy.mjs site/scripts/snapshot-legacy-urls.mjs site/tests/unit/legacy.test.ts site/tests/fixtures/legacy-urls.json
```

---

### Task 3：路径常量与警告收集

**Files：**
- Create: `site/src/lib/paths.ts`, `site/src/lib/report.ts`
- Test: `site/tests/unit/report.test.ts`, `site/tests/unit/paths.test.ts`

- [ ] **Step 1：编写失败的测试 `site/tests/unit/report.test.ts`**

```ts
import { beforeEach, describe, expect, it } from 'vitest';
import { clearReport, formatReport, getEntries, warn } from '../../src/lib/report';

describe('report', () => {
  beforeEach(() => clearReport());

  it('按顺序收集警告', () => {
    warn('a', 'x.md', 'm1');
    warn('b', 'y.md', 'm2');
    expect(getEntries()).toEqual([
      { kind: 'a', file: 'x.md', message: 'm1' },
      { kind: 'b', file: 'y.md', message: 'm2' },
    ]);
  });

  it('状态存放在 globalThis 上，供不同的模块实例共享', () => {
    warn('a', 'x.md', 'm');
    const store = (globalThis as unknown as Record<symbol, { entries: unknown[] }>)[Symbol.for('qborfy.site.report')];
    expect(store.entries).toHaveLength(1);
  });

  it('按 kind 分组并排序输出', () => {
    const text = formatReport([
      { kind: 'b', file: '2.md', message: 'y' },
      { kind: 'a', file: '1.md', message: 'x' },
    ]);
    expect(text).toContain('共 2 条警告');
    expect(text.indexOf('## a (1)')).toBeLessThan(text.indexOf('## b (1)'));
    expect(text).toContain('- 1.md: x');
  });

  it('没有警告时输出“无警告”', () => {
    expect(formatReport([])).toContain('无警告');
  });
});
```

- [ ] **Step 2：编写失败的测试 `site/tests/unit/paths.test.ts`**

```ts
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { POSTS_DIR, REPO_ROOT, displayPath } from '../../src/lib/paths';

describe('paths', () => {
  it('仓库根目录是 site 的上一级', () => {
    expect(REPO_ROOT).toBe(path.resolve(process.cwd(), '..'));
    expect(POSTS_DIR).toBe(path.join(REPO_ROOT, 'source', 'source', '_posts'));
  });

  it('文章路径显示为相对 _posts 的 posix 路径', () => {
    expect(displayPath(path.join(POSTS_DIR, 'ailearn', 'a.md'))).toBe('ailearn/a.md');
  });

  it('其他路径原样返回，undefined 返回 unknown', () => {
    expect(displayPath('/tmp/x.md')).toBe('/tmp/x.md');
    expect(displayPath(undefined)).toBe('unknown');
  });
});
```

- [ ] **Step 3：运行测试，确认失败**

```bash
pnpm test -- report paths
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 4：创建 `site/src/lib/paths.ts`**

```ts
import path from 'node:path';

export const SITE_ROOT = process.cwd();
export const REPO_ROOT = path.resolve(SITE_ROOT, '..');
export const SOURCE_ROOT = path.join(REPO_ROOT, 'source', 'source');
export const POSTS_DIR = path.join(SOURCE_ROOT, '_posts');
export const POSTS_DIR_FROM_REPO = 'source/source/_posts';

export function displayPath(file: string | undefined): string {
  if (!file) return 'unknown';
  if (file.startsWith(POSTS_DIR + path.sep)) {
    return path.relative(POSTS_DIR, file).split(path.sep).join('/');
  }
  return file;
}
```

- [ ] **Step 5：创建 `site/src/lib/report.ts`**

```ts
export interface ReportEntry {
  kind: string;
  file: string;
  message: string;
}

interface Store {
  entries: ReportEntry[];
}

const KEY = Symbol.for('qborfy.site.report');

function store(): Store {
  const g = globalThis as unknown as Record<symbol, Store | undefined>;
  g[KEY] ??= { entries: [] };
  return g[KEY];
}

export function warn(kind: string, file: string, message: string): void {
  store().entries.push({ kind, file, message });
}

export function getEntries(): ReportEntry[] {
  return [...store().entries];
}

export function clearReport(): void {
  store().entries = [];
}

export function formatReport(entries: ReportEntry[]): string {
  if (entries.length === 0) return '# build report\n\n无警告\n';
  const byKind = new Map<string, ReportEntry[]>();
  for (const entry of entries) {
    const list = byKind.get(entry.kind) ?? [];
    list.push(entry);
    byKind.set(entry.kind, list);
  }
  const lines = ['# build report', '', `共 ${entries.length} 条警告`, ''];
  for (const [kind, list] of [...byKind].sort(([a], [b]) => a.localeCompare(b))) {
    lines.push(`## ${kind} (${list.length})`);
    for (const entry of list) lines.push(`- ${entry.file}: ${entry.message}`);
    lines.push('');
  }
  return lines.join('\n');
}
```

- [ ] **Step 6：运行测试，确认通过**

```bash
pnpm test -- report paths
```

Expected：7 个测试全部 PASS。

- [ ] **Step 7：提交**

```bash
cd ..
git add site/src/lib/paths.ts site/src/lib/report.ts site/tests/unit/report.test.ts site/tests/unit/paths.test.ts
git commit -m "feat(site): 增加路径常量与构建警告收集" -- site/src/lib/paths.ts site/src/lib/report.ts site/tests/unit/report.test.ts site/tests/unit/paths.test.ts
```

---

### Task 4：标签 slug 与分组

**Files：**
- Create: `site/src/lib/slugize.ts`, `site/src/lib/tags.ts`
- Test: `site/tests/unit/slugize.test.ts`, `site/tests/unit/tags.test.ts`

- [ ] **Step 1：编写失败的测试 `site/tests/unit/slugize.test.ts`**

```ts
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { slugize } from '../../src/lib/slugize';

describe('slugize（与 hexo-util 一致）', () => {
  it.each([
    ['5分钟AI', '5分钟AI'],
    ['AI-Agent', 'AI-Agent'],
    ['Claude Code', 'Claude-Code'],
    ['reading time 18 分钟', 'reading-time-18-分钟'],
    ['[object Object]', 'object-Object'],
    ['today_2024', 'today-2024'],
    ['  a -- b  ', 'a-b'],
    ['C++', 'C'],
    ['中文', '中文'],
  ])('%s → %s', (input, expected) => {
    expect(slugize(input)).toBe(expected);
  });

  it('对旧站所有标签目录名幂等', () => {
    const fixture = JSON.parse(
      readFileSync(path.resolve('tests/fixtures/legacy-urls.json'), 'utf8'),
    ) as { tags: string[] };
    const names = fixture.tags.map((p) => p.split('/')[1]);
    expect(names.length).toBeGreaterThan(0);
    expect(names.filter((n) => slugize(n) !== n)).toEqual([]);
  });
});
```

- [ ] **Step 2：编写失败的测试 `site/tests/unit/tags.test.ts`**

```ts
import { describe, expect, it } from 'vitest';
import { groupByTag, tagHref } from '../../src/lib/tags';

describe('groupByTag', () => {
  it('slug 相同的标签合并，名称取第一次出现的', () => {
    const groups = groupByTag([
      { id: 'a', tags: ['Claude Code'] },
      { id: 'b', tags: ['Claude-Code', 'X'] },
    ]);
    expect(groups[0]).toMatchObject({ slug: 'Claude-Code', name: 'Claude Code' });
    expect(groups[0].items.map((i) => i.id)).toEqual(['a', 'b']);
  });

  it('同一篇文章里的重复标签只计一次', () => {
    const groups = groupByTag([{ id: 'a', tags: ['X', 'X'] }]);
    expect(groups[0].items).toHaveLength(1);
  });

  it('按文章数降序排列，数量相同按 slug 排序', () => {
    const groups = groupByTag([
      { id: 'a', tags: ['B', 'A'] },
      { id: 'b', tags: ['C'] },
      { id: 'c', tags: ['C'] },
    ]);
    expect(groups.map((g) => g.slug)).toEqual(['C', 'A', 'B']);
  });

  it('跳过 slug 为空的标签', () => {
    expect(groupByTag([{ id: 'a', tags: ['++'] }])).toEqual([]);
  });

  it('tagHref 对 slug 做 URL 编码', () => {
    expect(tagHref('AI 学习')).toBe(`/tags/${encodeURIComponent('AI-学习')}/`);
  });
});
```

- [ ] **Step 3：运行测试，确认失败**

```bash
pnpm test -- slugize tags
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 4：创建 `site/src/lib/slugize.ts`**

```ts
const CONTROL = /[\u0000-\u001f]/g;
const SPECIAL = /[\s~`!@#$%^&*()\-_+=[\]{}|\\;:"'<>,.?/]+/g;

/** 与 hexo-util slugize 的默认行为一致（不做大小写转换、不处理变音符号）。 */
export function slugize(input: string): string {
  return input
    .replace(CONTROL, '')
    .replace(SPECIAL, '-')
    .replace(/-{2,}/g, '-')
    .replace(/^-+|-+$/g, '');
}
```

- [ ] **Step 5：创建 `site/src/lib/tags.ts`**

```ts
import { slugize } from './slugize';

export interface TagGroup<T> {
  slug: string;
  name: string;
  items: T[];
}

export function groupByTag<T extends { tags: string[] }>(items: T[]): TagGroup<T>[] {
  const map = new Map<string, TagGroup<T>>();
  for (const item of items) {
    const seen = new Set<string>();
    for (const name of item.tags) {
      const slug = slugize(name);
      if (!slug || seen.has(slug)) continue;
      seen.add(slug);
      const group = map.get(slug) ?? { slug, name, items: [] };
      group.items.push(item);
      map.set(slug, group);
    }
  }
  return [...map.values()].sort((a, b) => b.items.length - a.items.length || a.slug.localeCompare(b.slug));
}

export function tagHref(name: string): string {
  return `/tags/${encodeURIComponent(slugize(name))}/`;
}
```

- [ ] **Step 6：运行测试，确认通过**

```bash
pnpm test -- slugize tags
```

Expected：全部 PASS。如果“幂等”测试失败，说明旧站存在当前规则无法复现的 slug。把失败的名称列表报告给用户，不要擅自修改规则去迎合。

- [ ] **Step 7：提交**

```bash
cd ..
git add site/src/lib/slugize.ts site/src/lib/tags.ts site/tests/unit/slugize.test.ts site/tests/unit/tags.test.ts
git commit -m "feat(site): 标签 slug（兼容 hexo-util）与分组" -- site/src/lib/slugize.ts site/src/lib/tags.ts site/tests/unit/slugize.test.ts site/tests/unit/tags.test.ts
```

---

### Task 5：日期解析

**Files：**
- Create: `site/src/lib/dates.ts`
- Test: `site/tests/unit/dates.test.ts`

规则（见设计文档 5.1）：frontmatter 日期不含时区，一律按 `Asia/Shanghai` 解释。js-yaml 会把 `2024-04-06 15:00:00` 解析成 UTC 15:00 的 `Date`，需要减 8 小时校正。实测仓库中没有带时区的 date。

- [ ] **Step 1：编写失败的测试 `site/tests/unit/dates.test.ts`**

```ts
import { describe, expect, it } from 'vitest';
import { formatDate, parseFrontmatterDate, resolvePostDate, shanghaiParts } from '../../src/lib/dates';

const iso = (d: Date | undefined) => d?.toISOString();

describe('parseFrontmatterDate', () => {
  it('YAML 解析出的 Date（UTC 分量）按上海时间校正', () => {
    const r = parseFrontmatterDate(new Date(Date.UTC(2024, 3, 6, 15, 0, 0)));
    expect(iso(r?.date)).toBe('2024-04-06T07:00:00.000Z');
    expect(r?.source).toBe('frontmatter');
  });

  it('只有日期的 YAML Date → 上海时间当天 0 点', () => {
    expect(iso(parseFrontmatterDate(new Date(Date.UTC(2024, 3, 6)))?.date)).toBe('2024-04-05T16:00:00.000Z');
  });

  it('带引号的日期时间字符串', () => {
    expect(iso(parseFrontmatterDate('2026-12-20 10:00:00')?.date)).toBe('2026-12-20T02:00:00.000Z');
    expect(iso(parseFrontmatterDate('2026-1-5')?.date)).toBe('2026-01-04T16:00:00.000Z');
  });

  it('只写年份（数字或字符串）→ 当年 1 月 1 日', () => {
    expect(parseFrontmatterDate(2025)).toEqual({ date: new Date('2024-12-31T16:00:00.000Z'), source: 'year' });
    expect(parseFrontmatterDate('2025')?.source).toBe('year');
  });

  it.each([
    ['占位符', '2026-12-{日期} 10:00:00'],
    ['月份越界', '2026-13-01'],
    ['小时越界', '2026-01-01 24:00:00'],
    ['非法 Date', new Date('x')],
    ['年份数字过小', 12],
    ['undefined', undefined],
    ['对象', { a: 1 }],
  ])('%s → null', (_label, raw) => {
    expect(parseFrontmatterDate(raw)).toBeNull();
  });
});

describe('resolvePostDate', () => {
  const git = new Date('2025-01-01T00:00:00Z');
  const mtime = new Date('2025-06-01T00:00:00Z');

  it('frontmatter 优先', () => {
    expect(resolvePostDate('2024-01-01', { git, mtime }).source).toBe('frontmatter');
  });

  it('其次是 git 首次提交时间', () => {
    expect(resolvePostDate(undefined, { git, mtime })).toEqual({ date: git, source: 'git' });
  });

  it('再次是文件修改时间', () => {
    expect(resolvePostDate('bad', { mtime })).toEqual({ date: mtime, source: 'mtime' });
  });

  it('全部拿不到时抛错', () => {
    expect(() => resolvePostDate('bad', {})).toThrow(/无法确定日期/);
  });
});

describe('shanghaiParts / formatDate', () => {
  it('按上海时区取年月日', () => {
    const d = new Date('2024-03-31T16:30:00Z');
    expect(shanghaiParts(d)).toEqual({ year: 2024, month: 4, day: 1 });
    expect(formatDate(d)).toBe('2024-04-01');
  });
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- dates
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 3：创建 `site/src/lib/dates.ts`**

```ts
const SHANGHAI_OFFSET_MS = 8 * 60 * 60 * 1000;
const DATE_RE = /^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?$/;
const YEAR_RE = /^\d{4}$/;

export type DateSource = 'frontmatter' | 'year' | 'git' | 'mtime';

export interface ResolvedDate {
  date: Date;
  source: DateSource;
}

export function pad2(n: number): string {
  return String(n).padStart(2, '0');
}

export function fromShanghai(year: number, month: number, day: number, hour = 0, minute = 0, second = 0): Date {
  return new Date(Date.UTC(year, month - 1, day, hour, minute, second) - SHANGHAI_OFFSET_MS);
}

export function shanghaiParts(date: Date): { year: number; month: number; day: number } {
  const shifted = new Date(date.getTime() + SHANGHAI_OFFSET_MS);
  return { year: shifted.getUTCFullYear(), month: shifted.getUTCMonth() + 1, day: shifted.getUTCDate() };
}

export function formatDate(date: Date): string {
  const { year, month, day } = shanghaiParts(date);
  return `${year}-${pad2(month)}-${pad2(day)}`;
}

function isValidYear(year: number): boolean {
  return Number.isInteger(year) && year >= 1990 && year <= 2100;
}

function yearStart(year: number): ResolvedDate | null {
  return isValidYear(year) ? { date: fromShanghai(year, 1, 1), source: 'year' } : null;
}

export function parseFrontmatterDate(raw: unknown): ResolvedDate | null {
  if (raw instanceof Date) {
    if (Number.isNaN(raw.getTime())) return null;
    return { date: new Date(raw.getTime() - SHANGHAI_OFFSET_MS), source: 'frontmatter' };
  }
  if (typeof raw === 'number') return yearStart(raw);
  if (typeof raw !== 'string') return null;

  const text = raw.trim();
  if (YEAR_RE.test(text)) return yearStart(Number(text));
  const match = DATE_RE.exec(text);
  if (!match) return null;
  const [year, month, day, hour, minute, second] = match.slice(1).map((v) => (v === undefined ? 0 : Number(v)));
  if (!isValidYear(year) || month < 1 || month > 12 || day < 1 || day > 31 || hour > 23 || minute > 59 || second > 59) {
    return null;
  }
  return { date: fromShanghai(year, month, day, hour, minute, second), source: 'frontmatter' };
}

export function resolvePostDate(raw: unknown, fallback: { git?: Date; mtime?: Date }): ResolvedDate {
  const parsed = parseFrontmatterDate(raw);
  if (parsed) return parsed;
  if (fallback.git) return { date: fallback.git, source: 'git' };
  if (fallback.mtime) return { date: fallback.mtime, source: 'mtime' };
  throw new Error(`无法确定日期：frontmatter date=${JSON.stringify(raw ?? null)}，且没有 git 提交时间和文件修改时间`);
}
```

- [ ] **Step 4：运行测试，确认通过**

```bash
pnpm test -- dates
```

Expected：全部 PASS。

- [ ] **Step 5：提交**

```bash
cd ..
git add site/src/lib/dates.ts site/tests/unit/dates.test.ts
git commit -m "feat(site): frontmatter 日期解析与兜底链（Asia/Shanghai）" -- site/src/lib/dates.ts site/tests/unit/dates.test.ts
```

---

### Task 6：git 首次提交时间

**Files：**
- Create: `site/src/lib/git-dates.ts`
- Test: `site/tests/unit/git-dates.test.ts`

- [ ] **Step 1：编写失败的测试 `site/tests/unit/git-dates.test.ts`**

```ts
import { mkdtempSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { parseGitAddedLog, readGitAddedDates } from '../../src/lib/git-dates';
import { POSTS_DIR_FROM_REPO, REPO_ROOT } from '../../src/lib/paths';

describe('parseGitAddedLog', () => {
  const output = [
    '',
    '1700000000\n\nsource/source/_posts/a.md\nsource/source/_posts/dir/中文.md\nother/x.md\n',
    '1600000000\n\nsource/source/_posts/a.md\n',
  ].join('\0');

  it('日志从新到旧排列，取最早的一次添加', () => {
    const map = parseGitAddedLog(output, 'source/source/_posts');
    expect(map.get('a.md')?.getTime()).toBe(1600000000 * 1000);
    expect(map.get('dir/中文.md')?.getTime()).toBe(1700000000 * 1000);
  });

  it('忽略前缀之外的文件', () => {
    const map = parseGitAddedLog(output, 'source/source/_posts/');
    expect(map.has('other/x.md')).toBe(false);
    expect(map.size).toBe(2);
  });

  it('空输出返回空 Map', () => {
    expect(parseGitAddedLog('', 'x').size).toBe(0);
  });
});

describe('readGitAddedDates', () => {
  it('不在 git 仓库中时返回空 Map', () => {
    const dir = mkdtempSync(path.join(os.tmpdir(), 'no-git-'));
    expect(readGitAddedDates(dir, 'x').size).toBe(0);
  });

  it('能读到本仓库文章的提交时间', () => {
    expect(readGitAddedDates(REPO_ROOT, POSTS_DIR_FROM_REPO).size).toBeGreaterThan(300);
  });
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- git-dates
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 3：创建 `site/src/lib/git-dates.ts`**

```ts
import { execFileSync } from 'node:child_process';

/**
 * 解析 `git log --diff-filter=A --format=%x00%at --name-only` 的输出。
 * 返回的 key 是去掉 prefix 后的相对路径，value 是最早一次添加的时间。
 */
export function parseGitAddedLog(output: string, prefix: string): Map<string, Date> {
  const result = new Map<string, Date>();
  const normalizedPrefix = `${prefix.replace(/\/+$/, '')}/`;
  for (const chunk of output.split('\0')) {
    const lines = chunk.split('\n').map((l) => l.trim()).filter(Boolean);
    if (lines.length === 0) continue;
    const seconds = Number(lines[0]);
    if (!Number.isFinite(seconds)) continue;
    const date = new Date(seconds * 1000);
    for (const file of lines.slice(1)) {
      if (file.startsWith(normalizedPrefix)) result.set(file.slice(normalizedPrefix.length), date);
    }
  }
  return result;
}

export function readGitAddedDates(repoRoot: string, prefix: string): Map<string, Date> {
  try {
    const output = execFileSync(
      'git',
      // --no-renames：git 默认开启改名检测，被移动过的文章会显示为 R 而不是 A，导致拿不到时间；
      // 关闭后移动操作会记为新路径的一次添加，至少能拿到移动时的时间，而不是退回到文件修改时间
      ['-c', 'core.quotePath=false', 'log', '--no-renames', '--diff-filter=A', '--format=%x00%at', '--name-only', '--', prefix],
      { cwd: repoRoot, encoding: 'utf8', maxBuffer: 256 * 1024 * 1024, stdio: ['ignore', 'pipe', 'ignore'] },
    );
    return parseGitAddedLog(output, prefix);
  } catch {
    return new Map();
  }
}
```

- [ ] **Step 4：运行测试，确认通过**

```bash
pnpm test -- git-dates
```

Expected：5 个测试全部 PASS。

- [ ] **Step 5：提交**

```bash
cd ..
git add site/src/lib/git-dates.ts site/tests/unit/git-dates.test.ts
git commit -m "feat(site): 读取文章的 git 首次提交时间" -- site/src/lib/git-dates.ts site/tests/unit/git-dates.test.ts
```

---

### Task 7：URL 生成与冲突检查

**Files：**
- Create: `site/src/lib/permalink.ts`
- Test: `site/tests/unit/permalink.test.ts`

- [ ] **Step 1：编写失败的测试 `site/tests/unit/permalink.test.ts`**

```ts
import { describe, expect, it } from 'vitest';
import { assertUniquePermalinks, postHref, slugFromPermalink, toPermalink } from '../../src/lib/permalink';

describe('toPermalink', () => {
  it('默认规则：相对路径加 .html', () => {
    expect(toPermalink('ailearn/ai-learn00')).toBe('ailearn/ai-learn00.html');
    expect(toPermalink('ailearn/AI从零开始-大纲评审报告')).toBe('ailearn/AI从零开始-大纲评审报告.html');
    expect(toPermalink('lowcode/index')).toBe('lowcode/index.html');
  });

  it('frontmatter permalink 覆盖默认规则', () => {
    expect(toPermalink('x', '/custom/path/')).toBe('custom/path/index.html');
    expect(toPermalink('x', 'foo')).toBe('foo.html');
    expect(toPermalink('x', '/foo.html')).toBe('foo.html');
  });

  it('permalink 为空或不是字符串时，使用默认规则', () => {
    expect(toPermalink('a/b', '')).toBe('a/b.html');
    expect(toPermalink('a/b', 123)).toBe('a/b.html');
  });
});

describe('slugFromPermalink / postHref', () => {
  it('去掉 .html 作为路由参数', () => {
    expect(slugFromPermalink('ailearn/a.html')).toBe('ailearn/a');
  });

  it('href 按路径段编码', () => {
    expect(postHref('ailearn/AI从零.html')).toBe(`/ailearn/${encodeURIComponent('AI从零.html')}`);
  });
});

describe('assertUniquePermalinks', () => {
  it('没有冲突时不抛错', () => {
    expect(() => assertUniquePermalinks([{ id: 'a', permalink: 'a.html' }, { id: 'b', permalink: 'b.html' }])).not.toThrow();
  });

  it('URL 重复时抛错，并列出两个来源', () => {
    expect(() =>
      assertUniquePermalinks([{ id: 'a', permalink: 'x.html' }, { id: 'b', permalink: 'x.html' }]),
    ).toThrow(/a 与 b 生成了相同的 URL：x\.html/);
  });

  it.each(['index.html', '404.html', 'tags/x.html', 'archives/a.html', 'page/2.html', 'series/a.html'])(
    '与保留路径 %s 冲突时抛错',
    (permalink) => {
      expect(() => assertUniquePermalinks([{ id: 'p', permalink }])).toThrow(/保留路径/);
    },
  );
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- permalink
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 3：创建 `site/src/lib/permalink.ts`**

```ts
const RESERVED_PREFIXES = ['tags/', 'archives/', 'page/', 'series/', 'about/', 'now/', 'pagefind/', '_astro/'];
const RESERVED_FILES = new Set(['index.html', '404.html', 'atom.xml', 'sitemap.xml', 'baidusitemap.xml']);

export function toPermalink(id: string, override?: unknown): string {
  if (typeof override === 'string' && override.trim() !== '') {
    let p = override.trim().replace(/^\/+/, '');
    if (p.endsWith('/')) p += 'index';
    return `${p.replace(/\.html$/, '')}.html`;
  }
  return `${id}.html`;
}

export function slugFromPermalink(permalink: string): string {
  return permalink.replace(/\.html$/, '');
}

export function postHref(permalink: string): string {
  return `/${permalink.split('/').map(encodeURIComponent).join('/')}`;
}

export function assertUniquePermalinks(items: { id: string; permalink: string }[]): void {
  const seen = new Map<string, string>();
  const problems: string[] = [];
  for (const { id, permalink } of items) {
    if (RESERVED_FILES.has(permalink) || RESERVED_PREFIXES.some((p) => permalink.startsWith(p))) {
      problems.push(`${id} → ${permalink} 与站点保留路径冲突`);
    }
    const previous = seen.get(permalink);
    if (previous) problems.push(`${previous} 与 ${id} 生成了相同的 URL：${permalink}`);
    else seen.set(permalink, id);
  }
  if (problems.length > 0) throw new Error(`文章 URL 冲突：\n${problems.join('\n')}`);
}
```

- [ ] **Step 4：运行测试，确认通过**

```bash
pnpm test -- permalink
```

Expected：全部 PASS。

- [ ] **Step 5：提交**

```bash
cd ..
git add site/src/lib/permalink.ts site/tests/unit/permalink.test.ts
git commit -m "feat(site): 文章 URL 生成与冲突检查" -- site/src/lib/permalink.ts site/tests/unit/permalink.test.ts
```

---

### Task 8：文章元数据规范化

**Files：**
- Create: `site/src/lib/frontmatter.ts`
- Test: `site/tests/unit/frontmatter.test.ts`

- [ ] **Step 1：编写失败的测试 `site/tests/unit/frontmatter.test.ts`**

```ts
import { describe, expect, it } from 'vitest';
import { normalizePost, normalizeTags, resolveTitle } from '../../src/lib/frontmatter';

const git = new Date('2025-05-01T00:00:00Z');

describe('normalizeTags', () => {
  it.each([
    [undefined, []],
    [null, []],
    ['单个', ['单个']],
    [['a', 1, { x: 1 }, null, '  ', ' b '], ['a', '1', '[object Object]', 'b']],
  ])('%j → %j', (raw, expected) => {
    expect(normalizeTags(raw)).toEqual(expected);
  });
});

describe('resolveTitle', () => {
  it('优先使用 frontmatter（数字也转成字符串）', () => {
    expect(resolveTitle({ title: ' T ' }, '', 'a/b')).toEqual({ title: 'T', source: 'frontmatter' });
    expect(resolveTitle({ title: 2024 }, '', 'a/b').title).toBe('2024');
  });

  it('其次使用正文的第一个一级标题，跳过代码块中的 #', () => {
    const body = '```bash\n# install\n```\n\n# 真正的标题 #\n\n## 二级';
    expect(resolveTitle({}, body, 'a/b')).toEqual({ title: '真正的标题', source: 'heading' });
  });

  it('标题末尾紧贴文字的 # 不是闭合符号', () => {
    expect(resolveTitle({}, '# C#', 'a/b').title).toBe('C#');
    expect(resolveTitle({}, '# F# 入门 ##', 'a/b').title).toBe('F# 入门');
  });

  it('最后使用文件名', () => {
    expect(resolveTitle({}, '正文', 'ailearn/loop/DESIGN')).toEqual({ title: 'DESIGN', source: 'filename' });
  });
});

describe('normalizePost', () => {
  it('完整 frontmatter', () => {
    const post = normalizePost(
      {
        id: 'ailearn/a',
        data: { title: 'A', date: '2024-04-06 15:00:00', tags: ['AI学习'], toc: true, top: 10, capsule: '自定义' },
        body: '',
      },
      { git },
    );
    expect(post).toMatchObject({
      id: 'ailearn/a',
      permalink: 'ailearn/a.html',
      title: 'A',
      dateSource: 'frontmatter',
      tags: ['AI学习'],
      toc: true,
      top: 10,
      capsule: '自定义',
      hasFrontmatter: true,
      listed: true,
      warnings: [],
    });
    expect(post.date.toISOString()).toBe('2024-04-06T07:00:00.000Z');
  });

  it('没有 frontmatter：不进入列表，并对日期和标题记警告', () => {
    const post = normalizePost({ id: 'ailearn/loop/DESIGN', data: {}, body: '# 设计\n' }, { git });
    expect(post.listed).toBe(false);
    expect(post.hasFrontmatter).toBe(false);
    expect(post.title).toBe('设计');
    expect(post.date).toEqual(git);
    expect(post.warnings).toHaveLength(2);
    expect(post.warnings[0]).toMatch(/git 首次提交时间/);
    expect(post.warnings[1]).toMatch(/正文一级标题/);
  });

  it('带 hide 标签：不进入列表', () => {
    const post = normalizePost({ id: 'x', data: { title: 'x', date: '2020-01-01', tags: ['翻译文章', 'hide'] } }, {});
    expect(post.listed).toBe(false);
  });

  it('字段类型不对时忽略该字段', () => {
    const post = normalizePost({ id: 'x', data: { title: 'x', date: '2020-01-01', toc: 'yes', top: '1', capsule: 3 } }, {});
    expect(post.toc).toBe(false);
    expect(post.top).toBeUndefined();
    expect(post.capsule).toBeUndefined();
  });

  it('支持 permalink 覆盖', () => {
    expect(normalizePost({ id: 'x', data: { title: 'x', date: '2020-01-01', permalink: '/y/' } }, {}).permalink).toBe('y/index.html');
  });

  it('只写了年份的日期不记警告', () => {
    const post = normalizePost({ id: 'x', data: { title: 'x', date: 2025 } }, {});
    expect(post.dateSource).toBe('year');
    expect(post.warnings).toEqual([]);
  });
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- frontmatter
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 3：创建 `site/src/lib/frontmatter.ts`**

```ts
import { resolvePostDate, type DateSource } from './dates';
import { toPermalink } from './permalink';

export interface RawPostEntry {
  id: string;
  data: Record<string, unknown>;
  body?: string;
}

export interface PostMeta {
  id: string;
  permalink: string;
  title: string;
  date: Date;
  dateSource: DateSource;
  tags: string[];
  toc: boolean;
  top?: number;
  capsule?: boolean | string;
  hasFrontmatter: boolean;
  listed: boolean;
  warnings: string[];
}

const FENCE_RE = /^(`{3,}|~{3,})[^\n]*\n[\s\S]*?^\1[ \t]*$/gm;
// CommonMark：闭合的 # 序列前必须有空格，所以 `# C#` 的标题是 `C#`
const HEADING_RE = /^#[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$/m;

export function normalizeTags(raw: unknown): string[] {
  if (raw == null) return [];
  const list = Array.isArray(raw) ? raw : [raw];
  return list
    .filter((v) => v != null)
    .map((v) => (typeof v === 'string' ? v : String(v)).trim())
    .filter((v) => v !== '');
}

export function resolveTitle(
  data: Record<string, unknown>,
  body: string | undefined,
  id: string,
): { title: string; source: 'frontmatter' | 'heading' | 'filename' } {
  if (data.title != null && String(data.title).trim() !== '') {
    return { title: String(data.title).trim(), source: 'frontmatter' };
  }
  const match = HEADING_RE.exec((body ?? '').replace(FENCE_RE, ''));
  if (match) return { title: match[1], source: 'heading' };
  return { title: id.split('/').pop() ?? id, source: 'filename' };
}

export function normalizePost(entry: RawPostEntry, fallback: { git?: Date; mtime?: Date }): PostMeta {
  const data = entry.data ?? {};
  const hasFrontmatter = Object.keys(data).length > 0;
  const warnings: string[] = [];

  const { date, source: dateSource } = resolvePostDate(data.date, fallback);
  if (dateSource === 'git' || dateSource === 'mtime') {
    const used = dateSource === 'git' ? 'git 首次提交时间' : '文件修改时间';
    warnings.push(`date 缺失或无法解析（${JSON.stringify(data.date ?? null)}），使用${used}`);
  }

  const { title, source: titleSource } = resolveTitle(data, entry.body, entry.id);
  if (titleSource !== 'frontmatter') {
    warnings.push(`title 缺失，使用${titleSource === 'heading' ? '正文一级标题' : '文件名'}`);
  }

  const tags = normalizeTags(data.tags);
  const capsule = typeof data.capsule === 'boolean' || typeof data.capsule === 'string' ? data.capsule : undefined;

  return {
    id: entry.id,
    permalink: toPermalink(entry.id, data.permalink),
    title,
    date,
    dateSource,
    tags,
    toc: data.toc === true,
    top: typeof data.top === 'number' ? data.top : undefined,
    capsule,
    hasFrontmatter,
    listed: hasFrontmatter && !tags.includes('hide'),
    warnings,
  };
}
```

- [ ] **Step 4：运行测试，确认通过**

```bash
pnpm test -- frontmatter
```

Expected：全部 PASS。

- [ ] **Step 5：提交**

```bash
cd ..
git add site/src/lib/frontmatter.ts site/tests/unit/frontmatter.test.ts
git commit -m "feat(site): 文章元数据规范化（标题、标签兜底，listed 判定）" -- site/src/lib/frontmatter.ts site/tests/unit/frontmatter.test.ts
```

---

### Task 9：归档分组与分页

**Files：**
- Create: `site/src/lib/archive.ts`
- Test: `site/tests/unit/archive.test.ts`

- [ ] **Step 1：编写失败的测试 `site/tests/unit/archive.test.ts`**

```ts
import { describe, expect, it } from 'vitest';
import { INDEX_PER_PAGE, LIST_PER_PAGE, groupByMonth, paginate } from '../../src/lib/archive';

const item = (id: string, iso: string) => ({ id, date: new Date(iso) });

describe('groupByMonth', () => {
  it('按上海时区分月，月份和组内文章都按时间倒序', () => {
    const groups = groupByMonth([
      item('a', '2024-03-31T16:30:00Z'), // 上海时间 2024-04-01
      item('b', '2024-03-15T00:00:00Z'),
      item('c', '2024-04-20T00:00:00Z'),
    ]);
    expect(groups.map((g) => `${g.year}-${g.month}`)).toEqual(['2024-04', '2024-03']);
    expect(groups[0].items.map((i) => i.id)).toEqual(['c', 'a']);
  });

  it('空数组返回空', () => {
    expect(groupByMonth([])).toEqual([]);
  });
});

describe('paginate', () => {
  it('按每页数量切分', () => {
    const pages = paginate(Array.from({ length: 25 }, (_, i) => i), 10);
    expect(pages.map((p) => p.length)).toEqual([10, 10, 5]);
  });

  it('空列表返回一个空页', () => {
    expect(paginate([], 10)).toEqual([[]]);
  });

  it('每页数量不大于 0 时抛错', () => {
    expect(() => paginate([1], 0)).toThrow();
  });

  it('首页每页 10 篇（index_generator.per_page），标签和归档每页 8 篇（全局 per_page），与 Hexo 一致', () => {
    expect(INDEX_PER_PAGE).toBe(10);
    expect(LIST_PER_PAGE).toBe(8);
  });
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- archive
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 3：创建 `site/src/lib/archive.ts`**

```ts
import { pad2, shanghaiParts } from './dates';

/** 首页与 /page/n/：Hexo `index_generator.per_page` */
export const INDEX_PER_PAGE = 10;
/** 标签页与归档页的分页：Hexo 全局 `per_page` */
export const LIST_PER_PAGE = 8;

export interface MonthGroup<T> {
  year: string;
  month: string;
  items: T[];
}

export function groupByMonth<T extends { date: Date }>(items: T[]): MonthGroup<T>[] {
  const map = new Map<string, MonthGroup<T>>();
  for (const item of items) {
    const { year, month } = shanghaiParts(item.date);
    const key = `${year}-${pad2(month)}`;
    const group = map.get(key) ?? { year: String(year), month: pad2(month), items: [] };
    group.items.push(item);
    map.set(key, group);
  }
  return [...map.entries()]
    .sort(([a], [b]) => b.localeCompare(a))
    .map(([, group]) => ({ ...group, items: [...group.items].sort((x, y) => y.date.getTime() - x.date.getTime()) }));
}

export function paginate<T>(items: T[], perPage: number): T[][] {
  if (perPage <= 0) throw new Error('perPage 必须大于 0');
  const pages: T[][] = [];
  for (let i = 0; i < items.length; i += perPage) pages.push(items.slice(i, i + perPage));
  return pages.length > 0 ? pages : [[]];
}
```

- [ ] **Step 4：运行测试，确认通过**

```bash
pnpm test -- archive
```

Expected：全部 PASS。

- [ ] **Step 5：提交**

```bash
cd ..
git add site/src/lib/archive.ts site/tests/unit/archive.test.ts
git commit -m "feat(site): 归档按月分组与分页" -- site/src/lib/archive.ts site/tests/unit/archive.test.ts
```

---

### Task 10：Hexo 标签解析与测试辅助函数

**Files：**
- Create: `site/src/plugins/html.ts`, `site/src/plugins/hexo-tag.ts`, `site/tests/helpers/md.ts`
- Test: `site/tests/unit/hexo-tag.test.ts`

- [ ] **Step 1：编写失败的测试 `site/tests/unit/hexo-tag.test.ts`**

```ts
import { describe, expect, it } from 'vitest';
import { escapeHtml } from '../../src/plugins/html';
import { parseHexoTag } from '../../src/plugins/hexo-tag';

describe('parseHexoTag', () => {
  it('解析带引号的参数', () => {
    expect(parseHexoTag('{% diagramsnet "/assets/a b.drawio" %}')).toEqual({
      name: 'diagramsnet',
      args: ['/assets/a b.drawio'],
    });
  });

  it('解析多个裸参数', () => {
    expect(parseHexoTag('{% pullquote mindmap mindmap-md %}')).toEqual({
      name: 'pullquote',
      args: ['mindmap', 'mindmap-md'],
    });
  });

  it('解析没有空格、没有参数的写法', () => {
    expect(parseHexoTag('{%endpullquote%}')).toEqual({ name: 'endpullquote', args: [] });
  });

  it('整段文本不是一个标签时返回 null', () => {
    expect(parseHexoTag('hello')).toBeNull();
    expect(parseHexoTag('x {% a %}')).toBeNull();
  });
});

describe('escapeHtml', () => {
  it('转义 5 个特殊字符', () => {
    expect(escapeHtml(`<a href="x">'&'</a>`)).toBe('&lt;a href=&quot;x&quot;&gt;&#39;&amp;&#39;&lt;/a&gt;');
  });
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- hexo-tag
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 3：创建 `site/src/plugins/html.ts`**

```ts
export function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
```

- [ ] **Step 4：创建 `site/src/plugins/hexo-tag.ts`**

```ts
export interface HexoTag {
  name: string;
  args: string[];
}

const TAG_RE = /^\{%\s*([A-Za-z_][\w-]*)\s*([\s\S]*?)\s*%\}$/;
const ARG_RE = /"([^"]*)"|'([^']*)'|(\S+)/g;

/** 用于在文本中查找所有 `{% name ... %}`。 */
export const INLINE_TAG_RE = /\{%\s*([A-Za-z_][\w-]*)[^%]*%\}/g;

/** 只有整段文本恰好是一个标签时才返回结果。 */
export function parseHexoTag(text: string): HexoTag | null {
  const match = TAG_RE.exec(text.trim());
  if (!match) return null;
  const args: string[] = [];
  for (const arg of match[2].matchAll(ARG_RE)) args.push(arg[1] ?? arg[2] ?? arg[3]);
  return { name: match[1], args };
}
```

- [ ] **Step 5：创建测试辅助函数 `site/tests/helpers/md.ts`**

```ts
import rehypeStringify from 'rehype-stringify';
import remarkParse from 'remark-parse';
import remarkRehype from 'remark-rehype';
import { unified, type PluggableList } from 'unified';

export const VIRTUAL_PATH = '/virtual/post.md';

/** 用与 Astro 相同的 remark → rehype 链路把 Markdown 渲染成 HTML，保留原始 HTML。 */
export async function renderMarkdown(input: string, plugins: PluggableList): Promise<string> {
  const file = await unified()
    .use(remarkParse)
    .use(plugins)
    .use(remarkRehype, { allowDangerousHtml: true })
    .use(rehypeStringify, { allowDangerousHtml: true })
    .process({ value: input, path: VIRTUAL_PATH });
  return String(file);
}
```

- [ ] **Step 6：运行测试，确认通过**

```bash
pnpm test -- hexo-tag
```

Expected：全部 PASS。

- [ ] **Step 7：提交**

```bash
cd ..
git add site/src/plugins/html.ts site/src/plugins/hexo-tag.ts site/tests/helpers/md.ts site/tests/unit/hexo-tag.test.ts
git commit -m "feat(site): Hexo 标签解析与 Markdown 测试辅助函数" -- site/src/plugins/html.ts site/src/plugins/hexo-tag.ts site/tests/helpers/md.ts site/tests/unit/hexo-tag.test.ts
```

---

### Task 11：mermaid 插件

**Files：**
- Create: `site/src/plugins/remark-mermaid.ts`
- Test: `site/tests/unit/remark-mermaid.test.ts`

- [ ] **Step 1：编写失败的测试 `site/tests/unit/remark-mermaid.test.ts`**

```ts
import { describe, expect, it } from 'vitest';
import { remarkMermaid } from '../../src/plugins/remark-mermaid';
import { renderMarkdown } from '../helpers/md';

describe('remarkMermaid', () => {
  it('把 mermaid 代码块转成 <pre class="mermaid">，并转义内容', async () => {
    const html = await renderMarkdown('```mermaid\ngraph TD\nA-->B\n```', [remarkMermaid]);
    expect(html).toContain('<pre class="mermaid">graph TD\nA--&gt;B</pre>');
    expect(html).not.toContain('language-mermaid');
  });

  it('其他语言的代码块不受影响', async () => {
    const html = await renderMarkdown('```js\nconst a = 1;\n```', [remarkMermaid]);
    expect(html).toContain('<code class="language-js">');
  });
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- remark-mermaid
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 3：创建 `site/src/plugins/remark-mermaid.ts`**

```ts
import type { Code, Html, Root, RootContent } from 'mdast';
import { visit } from 'unist-util-visit';
import { escapeHtml } from './html';

/** 在 remark 阶段转成原始 HTML，从而绕过 Shiki 高亮；客户端渲染在计划 3 中实现。 */
export function remarkMermaid() {
  return (tree: Root) => {
    visit(tree, 'code', (node: Code, index, parent) => {
      if (node.lang !== 'mermaid' || !parent || index === undefined) return;
      const html: Html = { type: 'html', value: `<pre class="mermaid">${escapeHtml(node.value)}</pre>` };
      (parent.children as RootContent[]).splice(index, 1, html);
    });
  };
}
```

- [ ] **Step 4：运行测试，确认通过**

```bash
pnpm test -- remark-mermaid
```

Expected：2 个测试 PASS。

- [ ] **Step 5：提交**

```bash
cd ..
git add site/src/plugins/remark-mermaid.ts site/tests/unit/remark-mermaid.test.ts
git commit -m "feat(site): mermaid 代码块 remark 插件" -- site/src/plugins/remark-mermaid.ts site/tests/unit/remark-mermaid.test.ts
```

---

### Task 12：diagramsnet 插件

**Files：**
- Create: `site/src/plugins/remark-diagramsnet.ts`
- Test: `site/tests/unit/remark-diagramsnet.test.ts`

旧站的输出格式（来自 `face100/3-event-bus.html`）：`<div class="mxgraph" style="max-width:100%;border:1px solid transparent;" data-mxgraph="{...xml...}">`，再加上 `https://viewer.diagrams.net/js/viewer-static.min.js`。路径参数相对于 `source/source/`，例如 `/assets/drawio/event-bus.drawio`。

- [ ] **Step 1：编写失败的测试 `site/tests/unit/remark-diagramsnet.test.ts`**

```ts
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { beforeEach, describe, expect, it } from 'vitest';
import { clearReport, getEntries } from '../../src/lib/report';
import { DRAWIO_VIEWER, remarkDiagramsnet } from '../../src/plugins/remark-diagramsnet';
import { renderMarkdown } from '../helpers/md';

const sourceRoot = mkdtempSync(path.join(os.tmpdir(), 'drawio-'));
mkdirSync(path.join(sourceRoot, 'assets', 'drawio'), { recursive: true });
writeFileSync(path.join(sourceRoot, 'assets', 'drawio', 'x.drawio'), '<mxfile>a&b</mxfile>');

const render = (md: string) => renderMarkdown(md, [[remarkDiagramsnet, { sourceRoot }]]);
const unescape = (s: string) =>
  s.replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&#39;/g, "'").replace(/&amp;/g, '&');

describe('remarkDiagramsnet', () => {
  beforeEach(() => clearReport());

  it('读取 .drawio 文件并内嵌到 data-mxgraph，只注入一次 viewer 脚本', async () => {
    const html = await render('{% diagramsnet "/assets/drawio/x.drawio" %}\n\n{% diagramsnet /assets/drawio/x.drawio %}');
    const attr = /data-mxgraph="([^"]*)"/.exec(html);
    expect(attr).not.toBeNull();
    expect(JSON.parse(unescape(attr![1])).xml).toBe('<mxfile>a&b</mxfile>');
    expect(html.split(DRAWIO_VIEWER)).toHaveLength(2);
    expect(html).toContain('href="/assets/drawio/x.drawio"');
    expect(getEntries()).toEqual([]);
  });

  it('文件不存在时只输出链接，并记警告', async () => {
    const html = await render('{% diagramsnet "/assets/drawio/missing.drawio" %}');
    expect(html).not.toContain('class="mxgraph"');
    expect(html).not.toContain(DRAWIO_VIEWER);
    expect(html).toContain('href="/assets/drawio/missing.drawio"');
    expect(getEntries()).toMatchObject([{ kind: 'diagramsnet', message: expect.stringContaining('missing.drawio') }]);
  });

  it('缺少参数时保留原文，并记警告', async () => {
    const html = await render('{% diagramsnet %}');
    expect(html).toContain('{% diagramsnet %}');
    expect(getEntries()[0]?.kind).toBe('diagramsnet');
  });

  it('不处理代码块里的标签', async () => {
    const html = await render('```\n{% diagramsnet "/assets/drawio/x.drawio" %}\n```');
    expect(html).not.toContain('class="mxgraph"');
  });
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- remark-diagramsnet
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 3：创建 `site/src/plugins/remark-diagramsnet.ts`**

```ts
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import type { Html, Paragraph, Root, RootContent } from 'mdast';
import { toString } from 'mdast-util-to-string';
import { SKIP, visit } from 'unist-util-visit';
import type { VFile } from 'vfile';
import { displayPath } from '../lib/paths';
import { warn } from '../lib/report';
import { parseHexoTag } from './hexo-tag';
import { escapeHtml } from './html';

export const DRAWIO_VIEWER = 'https://viewer.diagrams.net/js/viewer-static.min.js';

export interface DiagramsnetOptions {
  /** `{% diagramsnet "/assets/x.drawio" %}` 中的路径相对于此目录，即 source/source。 */
  sourceRoot: string;
}

export function remarkDiagramsnet(options: DiagramsnetOptions) {
  return (tree: Root, file: VFile) => {
    const where = displayPath(file.path);
    let embedded = false;

    visit(tree, 'paragraph', (node: Paragraph, index, parent) => {
      if (!parent || index === undefined) return;
      const tag = parseHexoTag(toString(node));
      if (!tag || tag.name !== 'diagramsnet') return;

      const src = tag.args[0];
      if (!src) {
        warn('diagramsnet', where, '缺少 .drawio 文件路径参数，保留原文');
        return;
      }

      const link = `<p class="mxgraph-source"><a href="${escapeHtml(src)}">查看 draw.io 源文件</a></p>`;
      const abs = path.join(options.sourceRoot, src.replace(/^\/+/, ''));
      let value = link;
      if (existsSync(abs)) {
        const config = {
          highlight: '#0000ff',
          lightbox: false,
          nav: true,
          resize: true,
          toolbar: 'zoom layers',
          xml: readFileSync(abs, 'utf8'),
        };
        value = `<div class="mxgraph" style="max-width:100%;border:1px solid transparent;" data-mxgraph="${escapeHtml(JSON.stringify(config))}"></div>\n${link}`;
        embedded = true;
      } else {
        warn('diagramsnet', where, `找不到文件 ${src}`);
      }

      const html: Html = { type: 'html', value };
      (parent.children as RootContent[]).splice(index, 1, html);
      return [SKIP, index + 1];
    });

    if (embedded) tree.children.push({ type: 'html', value: `<script src="${DRAWIO_VIEWER}" defer></script>` });
  };
}
```

- [ ] **Step 4：运行测试，确认通过**

```bash
pnpm test -- remark-diagramsnet
```

Expected：4 个测试 PASS。

- [ ] **Step 5：提交**

```bash
cd ..
git add site/src/plugins/remark-diagramsnet.ts site/tests/unit/remark-diagramsnet.test.ts
git commit -m "feat(site): diagramsnet 标签 remark 插件" -- site/src/plugins/remark-diagramsnet.ts site/tests/unit/remark-diagramsnet.test.ts
```

---

### Task 13：mindmap（pullquote）插件

**Files：**
- Create: `site/src/plugins/remark-mindmap.ts`
- Test: `site/tests/unit/remark-mindmap.test.ts`

背景：仓库里 4 处 `{% pullquote mindmap mindmap-md %}`，结束标签 `{% endpullquote %}` 都紧跟在列表最后一项后面，中间没有空行。按 CommonMark 规则，它会成为列表最后一项段落的“懒续行”，也就是被并进那一项的文本里。所以插件必须到兄弟节点的子树里去找结束标签，并把它删掉。**这个插件必须在 remark-breaks 之前运行**，否则换行会先被转成 `break` 节点。

- [ ] **Step 1：编写失败的测试 `site/tests/unit/remark-mindmap.test.ts`**

```ts
import remarkBreaks from 'remark-breaks';
import { beforeEach, describe, expect, it } from 'vitest';
import { clearReport, getEntries } from '../../src/lib/report';
import { remarkMindmap } from '../../src/plugins/remark-mindmap';
import { renderMarkdown } from '../helpers/md';

const render = (md: string) => renderMarkdown(md, [remarkMindmap]);

describe('remarkMindmap', () => {
  beforeEach(() => clearReport());

  it('结束标签是列表最后一项的懒续行时，也能正确识别', async () => {
    const html = await render(
      '{% pullquote mindmap mindmap-md %}\n- 根\n  - 子\n    - 孙\n{% endpullquote %}\n\n后文',
    );
    expect(html).toMatch(/<div class="mindmap">\s*<ul>/);
    expect(html).toContain('<li>孙</li>');
    expect(html).not.toContain('pullquote');
    expect(html).toContain('<p>后文</p>');
  });

  it('结束标签单独成段时，不留下空段落', async () => {
    const html = await render('{% pullquote mindmap mindmap-md %}\n- 根\n\n{% endpullquote %}\n');
    expect(html).toMatch(/<div class="mindmap">\s*<ul>/);
    expect(html).not.toContain('pullquote');
    expect(html).not.toContain('<p></p>');
  });

  it('找不到结束标签时保持原样，并记警告', async () => {
    const html = await render('{% pullquote mindmap mindmap-md %}\n- 根\n');
    expect(html).toContain('pullquote');
    expect(html).not.toContain('class="mindmap"');
    expect(getEntries()[0]?.kind).toBe('mindmap');
  });

  it('与 remark-breaks 串联（与 astro.config 中的顺序一致）时仍能识别懒续行里的结束标签', async () => {
    const html = await renderMarkdown(
      '{% pullquote mindmap mindmap-md %}\n- 根\n  - 子\n{% endpullquote %}\n',
      [remarkMindmap, remarkBreaks],
    );
    expect(html).toMatch(/<div class="mindmap">\s*<ul>/);
    expect(html).not.toContain('pullquote');
  });
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- remark-mindmap
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 3：创建 `site/src/plugins/remark-mindmap.ts`**

```ts
import type { Paragraph, Root, RootContent } from 'mdast';
import { toString } from 'mdast-util-to-string';
import { visit } from 'unist-util-visit';
import type { VFile } from 'vfile';
import { displayPath } from '../lib/paths';
import { warn } from '../lib/report';
import { parseHexoTag } from './hexo-tag';

const END_RE = /\n?[ \t]*\{%\s*endpullquote\s*%\}/;

interface AnyNode {
  type: string;
  value?: string;
  children?: AnyNode[];
}

/** 从子树末尾开始找第一个包含结束标签的 text 节点，删除标签，并清理留下的空节点。 */
function stripEndTag(node: AnyNode): boolean {
  if (node.type === 'text' && typeof node.value === 'string') {
    if (!END_RE.test(node.value)) return false;
    node.value = node.value.replace(END_RE, '').replace(/\s+$/, '');
    return true;
  }
  if (!node.children) return false;
  for (let i = node.children.length - 1; i >= 0; i--) {
    const child = node.children[i];
    if (!stripEndTag(child)) continue;
    const emptyText = child.type === 'text' && child.value === '';
    const emptyParagraph = child.type === 'paragraph' && (child.children?.length ?? 0) === 0;
    if (emptyText || emptyParagraph) node.children.splice(i, 1);
    return true;
  }
  return false;
}

function isEmptyParagraph(node: RootContent): boolean {
  return node.type === 'paragraph' && toString(node).trim() === '';
}

export function remarkMindmap() {
  return (tree: Root, file: VFile) => {
    visit(tree, 'paragraph', (node: Paragraph, index, parent) => {
      if (!parent || index === undefined) return;
      const tag = parseHexoTag(toString(node));
      if (!tag || tag.name !== 'pullquote') return;

      const siblings = parent.children as RootContent[];
      let endIndex = -1;
      for (let i = index + 1; i < siblings.length; i++) {
        if (END_RE.test(toString(siblings[i]))) {
          endIndex = i;
          break;
        }
      }
      if (endIndex === -1) {
        warn('mindmap', displayPath(file.path), '找不到 {% endpullquote %}，保持原样');
        return;
      }

      stripEndTag(siblings[endIndex] as unknown as AnyNode);
      const body = siblings.slice(index + 1, endIndex + 1).filter((n) => !isEmptyParagraph(n));
      const container = {
        type: 'mindmap',
        data: { hName: 'div', hProperties: { className: ['mindmap'] } },
        children: body,
      } as unknown as RootContent;
      siblings.splice(index, endIndex - index + 1, container);
      return index + 1;
    });
  };
}
```

- [ ] **Step 4：运行测试，确认通过**

```bash
pnpm test -- remark-mindmap
```

Expected：4 个测试 PASS。

- [ ] **Step 5：提交**

```bash
cd ..
git add site/src/plugins/remark-mindmap.ts site/tests/unit/remark-mindmap.test.ts
git commit -m "feat(site): pullquote mindmap 标签 remark 插件" -- site/src/plugins/remark-mindmap.ts site/tests/unit/remark-mindmap.test.ts
```

---

### Task 14：未知标签警告插件

**Files：**
- Create: `site/src/plugins/remark-unknown-tags.ts`
- Test: `site/tests/unit/remark-unknown-tags.test.ts`

- [ ] **Step 1：编写失败的测试 `site/tests/unit/remark-unknown-tags.test.ts`**

```ts
import { beforeEach, describe, expect, it } from 'vitest';
import { clearReport, getEntries } from '../../src/lib/report';
import { remarkUnknownTags } from '../../src/plugins/remark-unknown-tags';
import { VIRTUAL_PATH, renderMarkdown } from '../helpers/md';

const render = (md: string) => renderMarkdown(md, [remarkUnknownTags]);

describe('remarkUnknownTags', () => {
  beforeEach(() => clearReport());

  it('未知标签原样输出，并记警告', async () => {
    const html = await render('前 {% youtube abc %} 后');
    expect(html).toContain('{% youtube abc %}');
    expect(getEntries()).toEqual([
      { kind: 'unknown-tag', file: VIRTUAL_PATH, message: '未识别的标签 {% youtube abc %}，已原样输出' },
    ]);
  });

  it('已知标签不报警', async () => {
    await render('{% diagramsnet x %}\n\n{% pullquote mindmap %}\n\n{% endpullquote %}');
    expect(getEntries()).toEqual([]);
  });

  it('代码块和行内代码里的标签不报警', async () => {
    await render('```\n{% foo %}\n```\n\n`{% bar %}`');
    expect(getEntries()).toEqual([]);
  });
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- remark-unknown-tags
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 3：创建 `site/src/plugins/remark-unknown-tags.ts`**

```ts
import type { Root, Text } from 'mdast';
import { visit } from 'unist-util-visit';
import type { VFile } from 'vfile';
import { displayPath } from '../lib/paths';
import { warn } from '../lib/report';
import { INLINE_TAG_RE } from './hexo-tag';

const KNOWN = new Set(['diagramsnet', 'pullquote', 'endpullquote']);

export function remarkUnknownTags() {
  return (tree: Root, file: VFile) => {
    const where = displayPath(file.path);
    visit(tree, 'text', (node: Text) => {
      for (const match of node.value.matchAll(INLINE_TAG_RE)) {
        if (!KNOWN.has(match[1])) warn('unknown-tag', where, `未识别的标签 ${match[0]}，已原样输出`);
      }
    });
  };
}
```

- [ ] **Step 4：运行测试，确认通过**

```bash
pnpm test -- remark-unknown-tags
```

Expected：3 个测试 PASS。

- [ ] **Step 5：运行全部单元测试**

```bash
pnpm test
```

Expected：全部 PASS。

- [ ] **Step 6：提交**

```bash
cd ..
git add site/src/plugins/remark-unknown-tags.ts site/tests/unit/remark-unknown-tags.test.ts
git commit -m "feat(site): 未知 Hexo 标签警告插件" -- site/src/plugins/remark-unknown-tags.ts site/tests/unit/remark-unknown-tags.test.ts
```

---

### Task 15：内容集合、文章汇总与 Astro 配置

**Files：**
- Create: `site/src/content.config.ts`, `site/src/lib/posts.ts`, `site/src/integrations/build-report.ts`, `site/src/integrations/legacy-assets.ts`
- Modify: `site/astro.config.mjs`（整个文件替换）

`posts.ts` 依赖 `astro:content`，不做单元测试；它的正确性由 Task 16 的构建结果和 Task 18 的 URL 对比测试来保证。它只是把前面已经测试过的纯函数组合起来。

- [ ] **Step 1：创建 `site/src/content.config.ts`**

```ts
import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';

export const collections = {
  posts: defineCollection({
    // tinyglobby 默认不匹配以 . 开头的文件和目录，例如 ailearn/.workbuddy
    loader: glob({
      pattern: '**/*.md',
      base: '../source/source/_posts',
      generateId: ({ entry }) => entry.replace(/\.md$/, ''),
    }),
  }),
};
```

不设置 `schema`，因为 frontmatter 的规范化统一交给 `lib/frontmatter.ts` 处理。

- [ ] **Step 2：创建 `site/src/lib/posts.ts`**

```ts
import { statSync } from 'node:fs';
import path from 'node:path';
import { getCollection, type CollectionEntry } from 'astro:content';
import { normalizePost, type PostMeta } from './frontmatter';
import { readGitAddedDates } from './git-dates';
import { POSTS_DIR, POSTS_DIR_FROM_REPO, REPO_ROOT, SITE_ROOT } from './paths';
import { assertUniquePermalinks } from './permalink';
import { warn } from './report';

export type Post = PostMeta & { entry: CollectionEntry<'posts'> };

let cache: Promise<Post[]> | undefined;

/** 全部文章（包括 listed=false 的），按日期倒序排列，结果会被缓存。 */
export function getAllPosts(): Promise<Post[]> {
  cache ??= load();
  return cache;
}

export async function getListedPosts(): Promise<Post[]> {
  return (await getAllPosts()).filter((post) => post.listed);
}

async function load(): Promise<Post[]> {
  const entries = await getCollection('posts');
  const gitDates = readGitAddedDates(REPO_ROOT, POSTS_DIR_FROM_REPO);

  const posts = entries.map((entry): Post => {
    const abs = path.resolve(SITE_ROOT, entry.filePath ?? '');
    const rel = path.relative(POSTS_DIR, abs).split(path.sep).join('/');
    let mtime: Date | undefined;
    try {
      mtime = statSync(abs).mtime;
    } catch {
      mtime = undefined;
    }

    let meta: PostMeta;
    try {
      meta = normalizePost(
        { id: entry.id, data: entry.data as Record<string, unknown>, body: entry.body },
        { git: gitDates.get(rel), mtime },
      );
    } catch (error) {
      throw new Error(`[posts] ${rel}: ${(error as Error).message}`);
    }
    for (const message of meta.warnings) warn('frontmatter', rel, message);
    return { ...meta, entry };
  });

  assertUniquePermalinks(posts);
  return posts.sort((a, b) => b.date.getTime() - a.date.getTime() || a.id.localeCompare(b.id));
}
```

- [ ] **Step 3：创建 `site/src/integrations/build-report.ts`**

```ts
import { writeFileSync } from 'node:fs';
import path from 'node:path';
import type { AstroIntegration } from 'astro';
import { clearReport, formatReport, getEntries } from '../lib/report';

export const REPORT_PATH = path.resolve(process.cwd(), 'build-report.txt');

export default function buildReport(): AstroIntegration {
  return {
    name: 'qborfy:build-report',
    hooks: {
      'astro:config:setup': () => {
        clearReport();
      },
      'astro:build:done': ({ logger }) => {
        const entries = getEntries();
        writeFileSync(REPORT_PATH, formatReport(entries), 'utf8');
        logger.info(`build-report.txt 已生成，共 ${entries.length} 条警告`);
      },
    },
  };
}
```

- [ ] **Step 4：创建 `site/src/integrations/legacy-assets.ts`**

只在 `astro dev` 时生效，让本地预览能显示 `/assets/...` 下的图片。构建产物不包含 assets，assets 的同步放在计划 4。

```ts
import { createReadStream, existsSync, statSync } from 'node:fs';
import path from 'node:path';
import type { AstroIntegration } from 'astro';
import { SOURCE_ROOT } from '../lib/paths';

const MIME: Record<string, string> = {
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.svg': 'image/svg+xml',
  '.webp': 'image/webp',
  '.drawio': 'application/xml',
  '.pdf': 'application/pdf',
  '.mp4': 'video/mp4',
};

export default function legacyAssets(): AstroIntegration {
  const root = path.join(SOURCE_ROOT, 'assets');
  return {
    name: 'qborfy:legacy-assets',
    hooks: {
      'astro:server:setup': ({ server }) => {
        server.middlewares.use((req, res, next) => {
          let url: string;
          try {
            url = decodeURIComponent((req.url ?? '').split('?')[0]);
          } catch {
            return next();
          }
          if (!url.startsWith('/assets/')) return next();
          const file = path.join(root, url.slice('/assets/'.length));
          if (!file.startsWith(root + path.sep) || !existsSync(file) || !statSync(file).isFile()) return next();
          res.setHeader('Content-Type', MIME[path.extname(file).toLowerCase()] ?? 'application/octet-stream');
          createReadStream(file).pipe(res);
        });
      },
    },
  };
}
```

- [ ] **Step 5：替换 `site/astro.config.mjs`**

```js
import path from 'node:path';
import rehypeExternalLinks from 'rehype-external-links';
import rehypeKatex from 'rehype-katex';
import remarkBreaks from 'remark-breaks';
import remarkMath from 'remark-math';
import { defineConfig } from 'astro/config';
import buildReport from './src/integrations/build-report.ts';
import legacyAssets from './src/integrations/legacy-assets.ts';
import { remarkDiagramsnet } from './src/plugins/remark-diagramsnet.ts';
import { remarkMermaid } from './src/plugins/remark-mermaid.ts';
import { remarkMindmap } from './src/plugins/remark-mindmap.ts';
import { remarkUnknownTags } from './src/plugins/remark-unknown-tags.ts';

const sourceRoot = path.resolve(process.cwd(), '../source/source');

export default defineConfig({
  site: 'https://www.qborfy.com',
  outDir: './dist',
  trailingSlash: 'ignore',
  build: {
    format: 'preserve',
  },
  integrations: [buildReport(), legacyAssets()],
  markdown: {
    smartypants: false,
    // 顺序很重要：mindmap 必须在 remark-breaks 之前运行
    remarkPlugins: [
      remarkMindmap,
      [remarkDiagramsnet, { sourceRoot }],
      remarkUnknownTags,
      remarkMermaid,
      [remarkMath, { singleDollarTextMath: false }],
      remarkBreaks,
    ],
    rehypePlugins: [rehypeKatex, [rehypeExternalLinks, { target: '_blank', rel: ['noopener'] }]],
  },
});
```

- [ ] **Step 6：同步内容集合，确认 413 个文件都能解析**

```bash
rm -rf node_modules/.astro .astro && pnpm astro sync
```

Expected：输出 `Synced content` 或类似提示，退出码为 0。

如果出现 YAML 解析错误（报错中带有 md 文件路径），**停下来，把文件路径和错误内容报告给用户**。不要擅自修改文章内容。

- [ ] **Step 7：构建（此时页面还是冒烟测试路由），确认配置能加载**

```bash
pnpm build
cat build-report.txt | head -20
```

Expected：构建成功，`build-report.txt` 已生成。由于冒烟测试页面还没有调用 `getAllPosts`，警告数为 0，或者只有 remark 插件产生的警告。

- [ ] **Step 8：提交**

```bash
cd ..
git add site/src/content.config.ts site/src/lib/posts.ts site/src/integrations site/astro.config.mjs
git commit -m "feat(site): 接入 posts 内容集合、Markdown 插件链与构建报告" -- site/src/content.config.ts site/src/lib/posts.ts site/src/integrations site/astro.config.mjs
```

---

### Task 16：朴素页面

**Files：**
- Create: `site/src/layouts/PlainLayout.astro`, `site/src/components/PlainPostList.astro`
- Replace: `site/src/pages/index.astro`, `site/src/pages/[...slug].astro`, `site/src/pages/tags/[tag]/index.astro`
- Create: `site/src/pages/page/[n]/index.astro`, `site/src/pages/tags/[tag]/page/[n]/index.astro`, `site/src/pages/archives/index.astro`, `site/src/pages/archives/page/[n]/index.astro`, `site/src/pages/archives/[year]/index.astro`, `site/src/pages/archives/[year]/[month]/index.astro`

这些页面只验证数据和路由，不加样式。计划 2 会替换布局，但保留路由和数据接口。

分页规则与 Hexo 一致：首页和 `/page/n/` 每页 10 篇；标签页和 `/archives/` 每页 8 篇，第 2 页起为 `.../page/n/`（旧站有 98 个标签分页和 `archives/page/2…45`）。年、月归档页不分页，因为旧站的年月分页不在 sitemap 中，Task 18 只报告这部分差异。

- [ ] **Step 1：创建 `site/src/layouts/PlainLayout.astro`**

```astro
---
interface Props {
  title: string;
}
const { title } = Astro.props;
---
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{title} | Qborfy知识库</title>
  </head>
  <body>
    <nav><a href="/">首页</a> · <a href="/archives/">归档</a></nav>
    <main><slot /></main>
  </body>
</html>
```

- [ ] **Step 2：创建 `site/src/components/PlainPostList.astro`**

```astro
---
import { formatDate } from '../lib/dates';
import { postHref } from '../lib/permalink';
import type { Post } from '../lib/posts';

interface Props {
  posts: Post[];
}
const { posts } = Astro.props;
---
<ul>
  {posts.map((post) => (
    <li>
      <time datetime={post.date.toISOString()}>{formatDate(post.date)}</time>
      <a href={postHref(post.permalink)}>{post.title}</a>
    </li>
  ))}
</ul>
```

- [ ] **Step 3：替换 `site/src/pages/[...slug].astro`（文章页）**

```astro
---
import { render } from 'astro:content';
import PlainLayout from '../layouts/PlainLayout.astro';
import { formatDate } from '../lib/dates';
import { slugFromPermalink } from '../lib/permalink';
import { getAllPosts, type Post } from '../lib/posts';
import { tagHref } from '../lib/tags';

export async function getStaticPaths() {
  const posts = await getAllPosts();
  return posts.map((post) => ({ params: { slug: slugFromPermalink(post.permalink) }, props: { post } }));
}

interface Props {
  post: Post;
}
const { post } = Astro.props;
const { Content } = await render(post.entry);
---
<PlainLayout title={post.title}>
  <article>
    <h1>{post.title}</h1>
    <p>
      <time datetime={post.date.toISOString()}>{formatDate(post.date)}</time>
      {post.tags.map((tag) => <a href={tagHref(tag)}>#{tag}</a>)}
    </p>
    <Content />
  </article>
</PlainLayout>
```

- [ ] **Step 4：替换 `site/src/pages/index.astro`**

```astro
---
import PlainPostList from '../components/PlainPostList.astro';
import PlainLayout from '../layouts/PlainLayout.astro';
import { INDEX_PER_PAGE, paginate } from '../lib/archive';
import { getListedPosts } from '../lib/posts';

const pages = paginate(await getListedPosts(), INDEX_PER_PAGE);
---
<PlainLayout title="首页">
  <h1>最新文章</h1>
  <PlainPostList posts={pages[0]} />
  {pages.length > 1 && <a href="/page/2/">下一页</a>}
</PlainLayout>
```

- [ ] **Step 5：创建 `site/src/pages/page/[n]/index.astro`**

```astro
---
import PlainPostList from '../../../components/PlainPostList.astro';
import PlainLayout from '../../../layouts/PlainLayout.astro';
import { INDEX_PER_PAGE, paginate } from '../../../lib/archive';
import { getListedPosts, type Post } from '../../../lib/posts';

export async function getStaticPaths() {
  const pages = paginate(await getListedPosts(), INDEX_PER_PAGE);
  return pages.slice(1).map((posts, i) => ({
    params: { n: String(i + 2) },
    props: { posts, n: i + 2, total: pages.length },
  }));
}

interface Props {
  posts: Post[];
  n: number;
  total: number;
}
const { posts, n, total } = Astro.props;
---
<PlainLayout title={`第 ${n} 页`}>
  <h1>第 {n} / {total} 页</h1>
  <PlainPostList posts={posts} />
  <a href={n === 2 ? '/' : `/page/${n - 1}/`}>上一页</a>
  {n < total && <a href={`/page/${n + 1}/`}>下一页</a>}
</PlainLayout>
```

- [ ] **Step 6：替换 `site/src/pages/tags/[tag]/index.astro`**

```astro
---
import PlainPostList from '../../../components/PlainPostList.astro';
import PlainLayout from '../../../layouts/PlainLayout.astro';
import { LIST_PER_PAGE, paginate } from '../../../lib/archive';
import { getAllPosts, type Post } from '../../../lib/posts';
import { groupByTag, type TagGroup } from '../../../lib/tags';

export async function getStaticPaths() {
  return groupByTag(await getAllPosts()).map((group) => ({ params: { tag: group.slug }, props: { group } }));
}

interface Props {
  group: TagGroup<Post>;
}
const { group } = Astro.props;
const pages = paginate(group.items, LIST_PER_PAGE);
---
<PlainLayout title={`标签：${group.name}`}>
  <h1>#{group.name}（{group.items.length}）</h1>
  <PlainPostList posts={pages[0]} />
  {pages.length > 1 && <a href={`/tags/${encodeURIComponent(group.slug)}/page/2/`}>下一页</a>}
</PlainLayout>
```

再创建 `site/src/pages/tags/[tag]/page/[n]/index.astro`：

```astro
---
import PlainPostList from '../../../../../components/PlainPostList.astro';
import PlainLayout from '../../../../../layouts/PlainLayout.astro';
import { LIST_PER_PAGE, paginate } from '../../../../../lib/archive';
import { getAllPosts, type Post } from '../../../../../lib/posts';
import { groupByTag } from '../../../../../lib/tags';

export async function getStaticPaths() {
  return groupByTag(await getAllPosts()).flatMap((group) => {
    const pages = paginate(group.items, LIST_PER_PAGE);
    return pages.slice(1).map((posts, i) => ({
      params: { tag: group.slug, n: String(i + 2) },
      props: { name: group.name, slug: group.slug, posts, n: i + 2, total: pages.length },
    }));
  });
}

interface Props {
  name: string;
  slug: string;
  posts: Post[];
  n: number;
  total: number;
}
const { name, slug, posts, n, total } = Astro.props;
const base = `/tags/${encodeURIComponent(slug)}/`;
---
<PlainLayout title={`标签：${name} · 第 ${n} 页`}>
  <h1>#{name} 第 {n} / {total} 页</h1>
  <PlainPostList posts={posts} />
  <a href={n === 2 ? base : `${base}page/${n - 1}/`}>上一页</a>
  {n < total && <a href={`${base}page/${n + 1}/`}>下一页</a>}
</PlainLayout>
```

- [ ] **Step 7：创建 `site/src/pages/archives/index.astro` 与 `site/src/pages/archives/page/[n]/index.astro`**

`site/src/pages/archives/index.astro`：

```astro
---
import PlainPostList from '../../components/PlainPostList.astro';
import PlainLayout from '../../layouts/PlainLayout.astro';
import { LIST_PER_PAGE, groupByMonth, paginate } from '../../lib/archive';
import { getListedPosts } from '../../lib/posts';

const pages = paginate(await getListedPosts(), LIST_PER_PAGE);
const groups = groupByMonth(pages[0]);
---
<PlainLayout title="归档">
  <h1>归档</h1>
  {groups.map((g) => (
    <section>
      <h2><a href={`/archives/${g.year}/${g.month}/`}>{g.year}-{g.month}</a></h2>
      <PlainPostList posts={g.items} />
    </section>
  ))}
  {pages.length > 1 && <a href="/archives/page/2/">下一页</a>}
</PlainLayout>
```

`site/src/pages/archives/page/[n]/index.astro`：

```astro
---
import PlainPostList from '../../../../components/PlainPostList.astro';
import PlainLayout from '../../../../layouts/PlainLayout.astro';
import { LIST_PER_PAGE, groupByMonth, paginate } from '../../../../lib/archive';
import { getListedPosts, type Post } from '../../../../lib/posts';

export async function getStaticPaths() {
  const pages = paginate(await getListedPosts(), LIST_PER_PAGE);
  return pages.slice(1).map((posts, i) => ({
    params: { n: String(i + 2) },
    props: { posts, n: i + 2, total: pages.length },
  }));
}

interface Props {
  posts: Post[];
  n: number;
  total: number;
}
const { posts, n, total } = Astro.props;
---
<PlainLayout title={`归档 · 第 ${n} 页`}>
  <h1>归档 第 {n} / {total} 页</h1>
  {groupByMonth(posts).map((g) => (
    <section>
      <h2>{g.year}-{g.month}</h2>
      <PlainPostList posts={g.items} />
    </section>
  ))}
  <a href={n === 2 ? '/archives/' : `/archives/page/${n - 1}/`}>上一页</a>
  {n < total && <a href={`/archives/page/${n + 1}/`}>下一页</a>}
</PlainLayout>
```

注意：`archives/page/[n]` 与 `archives/[year]` 是同级路由。Astro 中静态段 `page` 的优先级高于动态段 `[year]`，而且 `groupByMonth` 只产生四位数字年份，所以两者不会冲突。

- [ ] **Step 8：创建 `site/src/pages/archives/[year]/index.astro`**

```astro
---
import PlainPostList from '../../../components/PlainPostList.astro';
import PlainLayout from '../../../layouts/PlainLayout.astro';
import { groupByMonth } from '../../../lib/archive';
import { getListedPosts, type Post } from '../../../lib/posts';

export async function getStaticPaths() {
  const byYear = new Map<string, Post[]>();
  for (const group of groupByMonth(await getListedPosts())) {
    byYear.set(group.year, [...(byYear.get(group.year) ?? []), ...group.items]);
  }
  return [...byYear].map(([year, posts]) => ({ params: { year }, props: { year, posts } }));
}

interface Props {
  year: string;
  posts: Post[];
}
const { year, posts } = Astro.props;
---
<PlainLayout title={`${year} 年归档`}>
  <h1>{year}（{posts.length}）</h1>
  <PlainPostList posts={posts} />
</PlainLayout>
```

- [ ] **Step 9：创建 `site/src/pages/archives/[year]/[month]/index.astro`**

```astro
---
import PlainPostList from '../../../../components/PlainPostList.astro';
import PlainLayout from '../../../../layouts/PlainLayout.astro';
import { groupByMonth, type MonthGroup } from '../../../../lib/archive';
import { getListedPosts, type Post } from '../../../../lib/posts';

export async function getStaticPaths() {
  return groupByMonth(await getListedPosts()).map((group) => ({
    params: { year: group.year, month: group.month },
    props: { group },
  }));
}

interface Props {
  group: MonthGroup<Post>;
}
const { group } = Astro.props;
---
<PlainLayout title={`${group.year}-${group.month} 归档`}>
  <h1>{group.year}-{group.month}（{group.items.length}）</h1>
  <PlainPostList posts={group.items} />
</PlainLayout>
```

- [ ] **Step 10：构建并抽查产物**

```bash
pnpm build
ls dist/ailearn/ai-learn00.html dist/lowcode/index.html dist/face100/3-event-bus.html dist/study/front-stack.html dist/tags/AI-Agent/index.html dist/tags/AI-Agent/page/2/index.html dist/archives/index.html dist/archives/page/2/index.html dist/page/2/index.html
grep -c 'class="mxgraph"' dist/face100/3-event-bus.html
grep -c 'class="mindmap"' dist/study/front-stack.html
grep -c 'class="mermaid"' dist/ainews/20260828.html
test ! -e dist/ailearn/.workbuddy && echo "dot-dir excluded"
head -30 build-report.txt
```

Expected：
- 所有 `ls` 的文件都存在
- `mxgraph` ≥ 1，`mindmap` ≥ 1，`mermaid` ≥ 1
- 输出 `dot-dir excluded`
- `build-report.txt` 中 `frontmatter` 类警告约 110 条：缺日期约 58 条、缺标题约 54 条，同一个文件两者都缺时会记两条

在浏览器打开 `pnpm preview` 的地址，人工抽查 `/face100/3-event-bus.html`（draw.io 图）和 `/ailearn/ai-learn00.html`（图片要等 assets 同步后才能在 preview 中显示，这里只确认正文结构正确）。

- [ ] **Step 11：提交**

```bash
cd ..
git add site/src/layouts site/src/components site/src/pages
git commit -m "feat(site): 朴素的文章、标签、归档、分页页面" -- site/src/layouts site/src/components site/src/pages
```

---

### Task 17：失效内链检查

**Files：**
- Create: `site/scripts/lib/links.mjs`, `site/scripts/check-links.mjs`
- Test: `site/tests/unit/links.test.ts`
- Modify: `site/package.json`（`build` 脚本）

- [ ] **Step 1：编写失败的测试 `site/tests/unit/links.test.ts`**

```ts
import { describe, expect, it } from 'vitest';
import { extractInternalLinks, findBrokenLinks, urlToCandidates } from '../../scripts/lib/links.mjs';

describe('extractInternalLinks', () => {
  it('提取以 / 开头的 href 和 src，去掉 hash 和 query 并解码', () => {
    const html = `<a href="/a/b.html#x">1</a><img src="/assets/%E5%9B%BE.png?v=1"><a href="https://x.com/">2</a><script src="//cdn.x/y.js"></script><a href="#top">3</a>`;
    expect(extractInternalLinks(html)).toEqual(['/a/b.html', '/assets/图.png']);
  });

  it('去重', () => {
    expect(extractInternalLinks('<a href="/a"></a><a href="/a"></a>')).toEqual(['/a']);
  });
});

describe('urlToCandidates', () => {
  it.each([
    ['/', ['index.html']],
    ['/tags/x/', ['tags/x/index.html']],
    ['/a.html', ['a.html', 'a.html/index.html', 'a.html.html']],
    ['/fedlearn', ['fedlearn', 'fedlearn/index.html', 'fedlearn.html']],
  ])('%s', (url, expected) => {
    expect(urlToCandidates(url)).toEqual(expected);
  });
});

describe('findBrokenLinks', () => {
  it('只返回所有候选路径都不存在的链接', () => {
    const exists = (rel: string) => rel === 'ok.html' || rel === 'dir/index.html';
    const html = '<a href="/ok.html"></a><a href="/dir/"></a><a href="/posts/missing.html"></a>';
    expect(findBrokenLinks(html, exists)).toEqual(['/posts/missing.html']);
  });
});
```

- [ ] **Step 2：运行测试，确认失败**

```bash
pnpm test -- links
```

Expected：FAIL，提示找不到模块。

- [ ] **Step 3：创建 `site/scripts/lib/links.mjs`**

```js
const ATTR_RE = /\s(?:href|src)="(\/[^"]*)"/g;

/** @param {string} html @returns {string[]} */
export function extractInternalLinks(html) {
  const out = new Set();
  for (const match of html.matchAll(ATTR_RE)) {
    let url = match[1];
    if (url.startsWith('//')) continue;
    url = url.split('#')[0].split('?')[0];
    if (!url) continue;
    try {
      url = decodeURIComponent(url);
    } catch {
      // 保留原始值
    }
    out.add(url);
  }
  return [...out];
}

/** @param {string} url @returns {string[]} 相对站点根目录的候选文件路径 */
export function urlToCandidates(url) {
  const rel = url.replace(/^\/+/, '');
  if (rel === '') return ['index.html'];
  if (url.endsWith('/')) return [`${rel}index.html`];
  return [rel, `${rel}/index.html`, `${rel}.html`];
}

/**
 * @param {string} html
 * @param {(rel: string) => boolean} exists
 * @returns {string[]}
 */
export function findBrokenLinks(html, exists) {
  return extractInternalLinks(html).filter((url) => !urlToCandidates(url).some(exists));
}
```

- [ ] **Step 4：运行测试，确认通过**

```bash
pnpm test -- links
```

Expected：全部 PASS。

- [ ] **Step 5：创建 `site/scripts/check-links.mjs`**

链接是否存在，按以下顺序查找：`dist/`（新站产物）→ 仓库根目录（子站和旧文件，如 `/fedlearn/`）→ `source/source/`（如 `/assets/`）。只报告，不让构建失败。

```js
import { appendFileSync, existsSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { findBrokenLinks } from './lib/links.mjs';
import { walkFiles } from './lib/walk.mjs';

const SITE = process.cwd();
const DIST = path.join(SITE, 'dist');
const REPO = path.resolve(SITE, '..');
const SOURCE = path.join(REPO, 'source', 'source');
const REPORT = path.join(SITE, 'build-report.txt');

if (!existsSync(DIST)) {
  console.error('[check-links] dist/ 不存在，请先运行 astro build');
  process.exit(1);
}

const exists = (rel) =>
  [DIST, REPO, SOURCE].some((base) => {
    const file = path.join(base, rel);
    return existsSync(file) && statSync(file).isFile();
  });

const lines = [];
let total = 0;
for (const file of walkFiles(DIST, (f) => f.endsWith('.html'))) {
  const broken = findBrokenLinks(readFileSync(file, 'utf8'), exists);
  if (broken.length === 0) continue;
  total += broken.length;
  lines.push(`- ${path.relative(DIST, file).split(path.sep).join('/')}: ${broken.join(' , ')}`);
}

appendFileSync(REPORT, `\n## broken-links (${total})\n${lines.join('\n')}\n`, 'utf8');
console.log(`[check-links] 失效内链 ${total} 处，详见 build-report.txt`);
```

- [ ] **Step 6：修改 `site/package.json` 的 `build` 脚本**

把：

```json
"build": "rm -rf node_modules/.astro .astro && astro build",
```

改为：

```json
"build": "rm -rf node_modules/.astro .astro && astro build && node scripts/check-links.mjs",
```

- [ ] **Step 7：构建并查看报告**

```bash
pnpm build
grep -A5 "## broken-links" build-report.txt
```

Expected：最后一行输出 `[check-links] 失效内链 N 处`。报告中应能看到 `/posts/...` 这类历史失效链接（设计文档提到约 49 处）。

- [ ] **Step 8：提交**

```bash
cd ..
git add site/scripts/lib/links.mjs site/scripts/check-links.mjs site/tests/unit/links.test.ts site/package.json
git commit -m "feat(site): 构建后检查失效内链并写入报告" -- site/scripts/lib/links.mjs site/scripts/check-links.mjs site/tests/unit/links.test.ts site/package.json
```

---

### Task 18：URL 与元数据对比测试，全量验收

**Files：**
- Create: `site/src/pages/posts.json.ts`（文章元数据清单；计划 3 的 ⌘K 在搜索索引加载失败时也用它按标题匹配）
- Create: `site/tests/fixtures/meta-exceptions.json`
- Create: `site/tests/url-parity.test.ts`

- [ ] **Step 1：创建 `site/src/pages/posts.json.ts`**

```ts
import type { APIRoute } from 'astro';
import { getAllPosts } from '../lib/posts';

export interface PostsJsonItem {
  permalink: string;
  title: string;
  date: string;
  dateSource: string;
  tags: string[];
  listed: boolean;
}

export const GET: APIRoute = async () => {
  const items: PostsJsonItem[] = (await getAllPosts()).map((p) => ({
    permalink: p.permalink,
    title: p.title,
    date: p.date.toISOString(),
    dateSource: p.dateSource,
    tags: p.tags,
    listed: p.listed,
  }));
  return new Response(JSON.stringify(items), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
};
```

同时在 `site/src/lib/permalink.ts` 的 `RESERVED_FILES` 中加入 `'posts.json'`。

- [ ] **Step 2：创建 `site/tests/fixtures/meta-exceptions.json`**

有意与 Hexo 不同、经确认可以接受的单篇差异写在这里，每条都要写明原因。初始为空：

```json
{}
```

格式：`{ "ailearn/x.html": { "field": "title" | "date" | "tags", "reason": "……" } }`。

- [ ] **Step 3：创建 `site/tests/url-parity.test.ts`**

```ts
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { walkFiles } from '../scripts/lib/walk.mjs';

interface LegacyMeta {
  title: string | null;
  date: string | null;
  tags: string[];
}

interface LegacyFixture {
  posts: string[];
  orphans: string[];
  tags: string[];
  tagPages: string[];
  baidu: string[];
  archives: string[];
  pages: string[];
  meta: Record<string, LegacyMeta>;
}

interface NewMeta {
  permalink: string;
  title: string;
  date: string;
  dateSource: 'frontmatter' | 'year' | 'git' | 'mtime';
  tags: string[];
}

type Exceptions = Record<string, { field: 'title' | 'date' | 'tags'; reason: string }>;

const DIST = path.resolve('dist');
const fixture = JSON.parse(readFileSync(path.resolve('tests/fixtures/legacy-urls.json'), 'utf8')) as LegacyFixture;
const inDist = (rel: string) => existsSync(path.join(DIST, rel));

describe('与旧 Hexo 站点的 URL 一致性', () => {
  it('dist 已构建', () => {
    expect(existsSync(DIST), '请先运行 pnpm build').toBe(true);
  });

  it('所有旧文章 URL 都存在', () => {
    expect(fixture.posts.filter((p) => !inDist(p))).toEqual([]);
  });

  it('百度 sitemap 中的 URL 都存在（孤立页面除外，由 sync 保留）', () => {
    const orphans = new Set(fixture.orphans);
    expect(fixture.baidu.filter((p) => !orphans.has(p) && !inDist(p))).toEqual([]);
  });

  it('所有旧标签页都存在', () => {
    expect(fixture.tags.filter((p) => !inDist(p))).toEqual([]);
  });

  it('不输出以 . 开头的路径', () => {
    const bad = [...walkFiles(DIST)]
      .map((f) => path.relative(DIST, f).split(path.sep))
      .filter((segments) => segments.some((s) => s.startsWith('.')))
      .map((segments) => segments.join('/'));
    expect(bad).toEqual([]);
  });

  it('归档、分页、标签分页覆盖情况（只报告，不失败）', () => {
    const missing = [...fixture.archives, ...fixture.pages, ...fixture.tagPages].filter((p) => !inDist(p));
    console.info(`[parity] archives/page/tagPages 缺失 ${missing.length} 条（只报告）\n${missing.slice(0, 50).join('\n')}`);
    console.info(`[parity] 孤立旧页面 ${fixture.orphans.length} 条，由 sync 保留：${fixture.orphans.join(', ')}`);
  });
});

describe('与旧 Hexo 站点的元数据一致性（以已发布页面为基准）', () => {
  const items = JSON.parse(readFileSync(path.join(DIST, 'posts.json'), 'utf8')) as NewMeta[];
  const byPermalink = new Map(items.map((m) => [m.permalink, m]));
  const exceptions = JSON.parse(
    readFileSync(path.resolve('tests/fixtures/meta-exceptions.json'), 'utf8'),
  ) as Exceptions;
  const isExcepted = (rel: string, field: string) => exceptions[rel]?.field === field;

  it('标题一致（Hexo 标题为空的文章跳过：新站按规则兜底）', () => {
    const diffs = Object.entries(fixture.meta)
      .filter(([rel, old]) => old.title !== null && !isExcepted(rel, 'title'))
      .filter(([rel, old]) => byPermalink.get(rel)?.title !== old.title)
      .map(([rel, old]) => `${rel}: hexo=${JSON.stringify(old.title)} new=${JSON.stringify(byPermalink.get(rel)?.title)}`);
    expect(diffs).toEqual([]);
  });

  it('日期一致（只比较 frontmatter 中写了完整日期的文章；只写年份、缺日期属于有意差异）', () => {
    const diffs = Object.entries(fixture.meta)
      .filter(([rel, old]) => old.date !== null && !isExcepted(rel, 'date'))
      .filter(([rel]) => byPermalink.get(rel)?.dateSource === 'frontmatter')
      .filter(([rel, old]) => byPermalink.get(rel)?.date !== old.date)
      .map(([rel, old]) => `${rel}: hexo=${old.date} new=${byPermalink.get(rel)?.date}`);
    expect(diffs).toEqual([]);
  });

  it('标签集合一致', () => {
    const key = (tags: string[]) => [...new Set(tags)].sort().join('|');
    const diffs = Object.entries(fixture.meta)
      .filter(([rel]) => !isExcepted(rel, 'tags'))
      .filter(([rel, old]) => key(byPermalink.get(rel)?.tags ?? []) !== key(old.tags))
      .map(([rel, old]) => `${rel}: hexo=${key(old.tags)} new=${key(byPermalink.get(rel)?.tags ?? [])}`);
    expect(diffs).toEqual([]);
  });

  it('有意差异统计（只报告）', () => {
    const count = (s: NewMeta['dateSource']) => items.filter((m) => m.dateSource === s).length;
    console.info(`[meta] dateSource: frontmatter=${count('frontmatter')} year=${count('year')} git=${count('git')} mtime=${count('mtime')}`);
    console.info(`[meta] 例外清单 ${Object.keys(exceptions).length} 条`);
  });
});
```

- [ ] **Step 4：完整构建并运行对比测试**

```bash
pnpm build && pnpm test:parity
```

Expected：URL 的 5 个检查和元数据的 3 个检查 PASS，2 个报告项输出统计。`dateSource` 中 `mtime` 应为 0 或个位数；如果很多，说明 git 历史不完整（比如浅克隆），先排查再继续。

元数据检查失败时：
- **日期差 8 小时的整数倍**：时区处理有误，修 `lib/dates.ts`，**不要**加例外。
- **标题或标签不一致**：先看原始 md 的写法。如果是新站的 bug，修代码并补单元测试；如果是新站有意的改进（例如 Hexo 的错误行为），把这篇加进 `meta-exceptions.json` 并写明原因，在汇报中列出来让用户确认。

如果失败，按以下方式排查（**不要**为了让测试通过而修改基线文件）：
- **文章 URL 缺失**：执行 `ls "dist/<缺失路径>"` 确认，再到 `../source/source/_posts/<对应 md>` 查看。常见原因是 frontmatter 里有 `permalink`，或者文件名中有 Astro 会转义的字符。修复 `lib/permalink.ts` 并补充单元测试。
- **标签页缺失**：用 `grep -rn "<标签名>" ../source/source/_posts --include=*.md` 找到原始写法，对比 `slugize` 的结果。修复 `lib/slugize.ts` 并补充单元测试。
- 如果无法判断该不该保留某个旧 URL，**停下来询问用户**。

- [ ] **Step 5：运行全部单元测试和类型检查**

```bash
pnpm test && pnpm check
```

Expected：单元测试全部 PASS；`astro check` 报告 0 errors。warnings 可以接受，但要记录下来。

- [ ] **Step 6：确认没有改动仓库根目录的站点文件**

在仓库根目录执行：

```bash
git status --short | grep -v '^?? site/' | grep -v '^ M source/db.json' | grep -v '^ M source/source/_posts/'
```

Expected：没有输出。也就是说，除了 `site/` 和用户原有的未提交改动，没有任何其他变化。

- [ ] **Step 7：提交**

```bash
git add site/src/pages/posts.json.ts site/src/lib/permalink.ts site/tests/fixtures/meta-exceptions.json site/tests/url-parity.test.ts
git commit -m "test(site): 与旧站的 URL 和元数据对比测试" -- site/src/pages/posts.json.ts site/src/lib/permalink.ts site/tests/fixtures/meta-exceptions.json site/tests/url-parity.test.ts
```

- [ ] **Step 8：向用户汇报**

汇报内容：
- 单元测试数量和通过情况；URL 与元数据对比测试结果；`meta-exceptions.json` 中的每一条及原因
- `build-report.txt` 中各类警告的数量，特别是 `frontmatter`、`broken-links`、`unknown-tag`
- archives/page 缺失多少条（只报告的项）
- 下一步是计划 2（视觉与页面）
