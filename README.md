# lx-music-source
洛雪音乐源，内容源于网络

---

## ⭐ 融合源 aggregator（本仓库自研，推荐直接用这个）

一个轻量**委托式**融合源：不内置第三方网关，不执行混淆代码；运行时按优先级拉取本仓库内其他音源（`*/latest.js`），在内存里委托给它们取链，哪个先返回可用 URL 就用哪个。

- 支持平台：`kw` / `kg` / `tx` / `wy` / `mg`（以被委托源实际支持为准）
- 策略：按源优先级尝试；命中源内按请求音质→可用音质降级重试；源脚本拉取失败自动跳过
- 纯净：本脚本源码可读，无 `eval`/混淆；仅用 LX 提供的 `request/on/send` API
- 缓存：已加载的上游源内存缓存 10 分钟，减少重复拉取
- 自动跟随：仓库内各源 `latest.js` 更新后，融合源无需改代码、不需要发新版本；重新加载后自动使用最新内容

### 在线导入

```
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/aggregator/latest.js
```

国内加速（任选其一，内容相同）：

```
https://ghfast.top/https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/aggregator/latest.js
```

```
https://gh-proxy.com/https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/aggregator/latest.js
```

```
https://ghproxy.net/https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/aggregator/latest.js
```

> 洛雪：设置 → 音源设置 → 自定义源 → 导入上面的 URL。
> 拉取失败换镜像重试；地址里的 `https://` 不要漏掉。已知 `ghproxy.cn` 失效，不要用。

### 开发说明

- 入口文件：`aggregator/latest.js`（版本文件同名复制，如 `aggregator/2.0.0.js`）
- 工作方式：`loadSource(name)` 通过 `lx.request` 拉取 `<mirror>/<name>/latest.js` → 在隔离的 `fakeLx` 沙箱里 `new Function` 运行 → 捕获该源注册的 `request` handler 与 `inited.sources` → 按平台/音质委托调用
- 融合顺序：`SOURCE_ORDER`（当前：huibq, jiexiang, doubao, qdy, xinghai, helloworld, fish, hyw, juhe, changqing, suyin, huanyin, yuningxi, qingliang, feichangdao, xinglan, flower, grass）；只会委托声明支持该平台 `musicUrl` 的源
- 新增/调整上游源：同步源目录与 `latest.js` 后，按需调整 `SOURCE_ORDER`；无需改网关逻辑
- 版本发布：改 `@version`/头部描述 → 复制为 `aggregator/<version>.js` → 更新 `CreateLatest.py` 的 `aggregator` 版本 → 运行 `python CreateLatest.py`
- 本地自检：`node --check aggregator/latest.js`（语法）

## 🩺 音源体检：坏的自动降权，修好自动复位

更新器每次运行都会顺手体检已安装的所有自定义源，装载期有问题的源会被**自动降权**
（挪到列表末尾），生效中的源坏了会把 `config_v2.json` 里的
`common.apiSource` 切到下一个健康的源；等它修好了，下次体检又自动挪回首位。

```bash
python UpdateInstalled.py --dry-run   # 只体检、只报告，一个字节都不改
python UpdateInstalled.py             # 体检 + 修正（要改才停/启洛雪）
python UpdateInstalled.py --probe     # 额外对生效中的源跑一次实网深测（慢）
```

体检查三样（都来自洛雪 2.12 的真实判定规则）：

| 检查项 | 不通过的后果 |
|---|---|
| 脚本能不能解压（`gz_` + zlib） | 源直接加载不出来 |
| 开头有没有 `/*! … */` 头部注释块 | 洛雪抛「无效的自定义源文件」 |
| JS 语法（用 `node --check`） | **最阴险**：洛雪静默卡死，见下 |
| 装载体检（`tools/probe_init.js`，只警告不降权） | 洛雪会提示「初始化失败」并自动退回官方源，它自己能处理 |

> ⚠️ 为什么必须有外部兜底：洛雪加载自定义源只有一条路 —— 主进程开隐藏窗口，
> preload 把脚本 `executeJavaScript` 一把梭。脚本抛运行时错误时它会报错并自动退回
> 官方源（酷我优先）；但**语法错误**时 `executeJavaScript` 直接 reject，而洛雪的代码是
> `executeJavaScript(script).catch(e => e)` —— 错误被静默吞掉，既不提示也不回退，
> 界面永远卡在「音源初始化中」，播放永远等不到链接。
> 既然客户端不会自愈，就由更新器每 6 小时（计划任务里已包含）体检并自动降级/复位。

> 洛雪同一时间只启用**一个**源，所以「顺序」真正落地靠的是「谁生效」：
> `user_api.json` 的数组顺序只影响界面显示，生效源存在 `config_v2.json` 的
> `common.apiSource`，两者更新器都会改。


---

## ⚠️ 各源可用状态（2026-11-11 实测）

实测方法：`node tools/e2e.js --verify`（Range GET 跟随重定向，判 `content-type: audio/*`）。
注：LX 播放器**会**跟随重定向（只有脚本内的 `lx.request` 不跟随），所以 `.php` 网关链只要能跳到真音频就算可用。

| 源 | 版本 | 通过 | 状态 | 说明 |
|---|---|---|---|---|
| **huibq** | 1.2.0 | **10/10** | ✅ **全平台唯一可用** | 后端 `lxmusicapi.onrender.com`（上游 [Huibq/keep-alive](https://github.com/Huibq/keep-alive) 用 Actions 每 3 天保活）。**但 flac 请求实际返回的是酷我 128k `audio/mpeg`**，标注音质不可信；且**一碰就封 IP**，见下 |
| **aggregator** | 1.3.9 | 8/10 | ✅ **本仓库自研，可审计** | 不 eval 任何混淆代码；v1.3.9 接入 zddyr / zrcdy / HYWmusic / 落月QQ，wy/kw/kg 两档全过、tx 与 mg 各剩一档失败。**代价是引入了第三方后端**（见下方网关实测表） |
| **juhe** | 3 | 4/10 | ⚠️ 部分可用 | `init.conf` 现在返回 200（早前的 429 已恢复）；tx / kw 能取到链，wy / kg / mg 失败 |
| qdy | 9.3 | 0/10 | ❌ 失效 | 网关 `175.27.166.236` 全线崩：wy 404 / tx 403 / kw 410 / kg 返 JSON / mg 404 |
| changqing | 1.3.0 | 0/10 | ❌ 失效 | 全部走 `yinyue.haitangw.net`，裸 404 |
| sixyin | 1.2.1 | 0/10 | ❌ 失效 | 后端 `lx.itooi.cn` 已暂停；`mobi.kuwo.cn` 403，5 平台全失败 |
| flower | 1 | 0/10 | ❌ 失效 | 后端 `97.64.37.235/flower/v1/*` 路由已移除（404） |
| grass | 1 | 0/2 | ❌ 失效 | 后端 `97.64.37.235/grass/v1/*` 路由已移除（404） |
| huanyin | 3 | 0/10 | ❌ 失效 | `music-dl.sayqz.com` 域名已删除（DNS 无解析） |
| ikun | 22 | 0/4 | ❌ 失效 | `api.ikunshare.com` 域名已删除（DNS 无解析）；且声明了非白名单的 `git` 源被 LX 丢弃 |
| lx | 6 | 0/10 | ❌ 失效 | 不注册 `request` 处理器；依赖 `88.lxmusic.中国` 服务端，全部 `param error` |

> 📌 **现在 `huibq` 和上游带来的 `fish` 都能全平台播**（wy/kg/mg 都是跨源到酷我，音质上限 320k）。
> `huibq` 一碰就封 IP（见下条），`fish` 本次未遇到限流，两个都不是源码可审计的源；
> `aggregator` 仍是你唯一能读源码的选择，但它当前只能出酷我。
> 其余源的上游服务均已下线，无法通过修改本地脚本修复。

### 🚦 huibq 的频率封禁（重要）

后端对请求频率极敏感，**实测 20 次请求（5 平台 × 4 音质）跑到第 12 次就被封**，之后连正常的 128k 也全部失败：

```json
{"code": 1, "msg": "禁止批量下载，请规范使用！", "data": null}
```

- 所以体检时**别用 `--allq`**，也别把 `node tools/e2e.js huibq` 连着跑两遍，第一遍成功第二遍就是全红
- 被封后只能等自动解封或换 IP（移动网：开飞行模式再关）。作者原话：反复请求会封 IP
- 它声明的最高音质是 **320k**；只有 `tx/320k`、`kw/320k` 真拿到了 M800 链接，`flac` / `flac24bit` 一律退化成 `audio/mpeg`
- 上游仓库里同一个音源的镜像地址（与本仓库 `huibq/latest.js` **逐字节一致**）：
  ```any
  https://fastly.jsdelivr.net/gh/Huibq/keep-alive/render_api.js
  ```
  `Music_Free/*.js` 是 MusicFree 插件，洛雪加载不了；它们的取链后端就是同一个 `/url/<source>/<id>/<quality>` + `share-v3`，搬过来无增益。

### ⚠️ Windows 克隆必读

`grass` / `flower` 会对脚本内容做 md5 校验。仓库已加 `.gitattributes` 强制 LF 行尾，
若你手动改过行尾或用旧版检出过，请执行 `git checkout -- .` 重新检出，否则这两个源会报「服务器异常」。

---

## 在线导入 - 原始链接

> ⭐ **融合源 aggregator 已置顶到文首，见「⭐ 融合源 aggregator」一节。**
> 代理前缀（实测均可用，均指向同一文件）：
> `https://ghfast.top/` · `https://gh-proxy.com/` · `https://ghproxy.net/`

### Huibq（当前唯一全平台可用，但会频率封禁）
```
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/huibq/latest.js
```

### QDY（网易云 + 酷我，网关已崩，暂不可用）
```
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/qdy/latest.js
```

### ChangQing（QQ + 酷狗 + 酷我 + 网易云，后端 404，暂不可用）
```
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/changqing/latest.js
```

### SixYin（仅网易云，后端已暂停，暂不可用）
```
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/sixyin/latest.js
```

### 上游新增源（来自 [pdone/lx-music-source](https://github.com/pdone/lx-music-source)，每日自动同步）

```
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/allinone/latest.js
```
```
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/feichangdao/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/fish/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/helloworld/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/hyw/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/jiexiang/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/qingliang/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/suyin/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/xinghai/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/xinglan/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/yuningxi/latest.js
```

> 加速：把开头的 `https://raw.githubusercontent.com/` 换成 `https://gh-proxy.org/raw.githubusercontent.com/` 即可。

2026-11-11 逐个实测（`--verify` 验过音频的标 ✅；`*` 仅确认取到链接，未跟音频）：

| 源 | 版本 | 通过 | 可用情况 |
|---|---|---|---|
| **fish** | 1.9.0 | **10/10 ✅** | 全平台。wy/kg/mg 实际取的是酷我链，tx 是 QQ m4a；本次未遇到限流 |
| xinglan | 4.0.2 | 8/10 ✅ | wy/tx/kw/kg 可用；wy/flac 超 20s、mg/flac 失败 |
| helloworld | 260925 | 8/10 ✅ | wy/kw/kg/mg 可用；tx 两档返回 `application/octet-stream` |
| jiexiang | 2.3.0 | 6/10 ✅ | tx/kw/kg 可用；wy 返回 HTML、mg 全失败 |
| hyw | 1.2.0 | 5/10 ✅ | wy/128k、kg 两档、mg/128k、kw/128k 可用（kw 给的还是 ogg） |
| xinghai | 3.2.18 | 4/10 | 仅 kw/kg* |
| qingliang | 2.1.0 | 3/8 | 仅 tx/128k、kw 两档* |
| feichangdao | 5 | 2/10 | 仅 kw* |
| suyin | 1 | 2/8 | 仅 kw* |
| yuningxi | 1.2.5 | 0/10 | 全挂*；kw 还会限流（2 秒内只能 4 次） |
| lx | 7 | 2/10 | 仅 kw*（升到 v7 后照样挂 wy/tx/kg/mg） |

### 其他源（均失效，仅供参考）

<details>
<summary>展开查看所有失效源链接</summary>

```
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/flower/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/grass/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/huanyin/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/ikun/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/juhe/latest.js
https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/lx/latest.js
```

</details>

## 在线导入 - 加速链接

### Aggregator（自研，可审计）
```
https://ghproxy.net/raw.githubusercontent.com/BeYourDreams/lx-music-source/main/aggregator/latest.js
```

<a id="allinone"></a>
### All in One（仓库音源整合）

```
https://ghproxy.net/raw.githubusercontent.com/BeYourDreams/lx-music-source/main/allinone/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/BeYourDreams/lx-music-source/main/allinone/latest.js
```
### Huibq（当前唯一全平台）
```
https://ghproxy.net/raw.githubusercontent.com/BeYourDreams/lx-music-source/main/huibq/latest.js
```


### QDY
```
https://ghproxy.net/raw.githubusercontent.com/BeYourDreams/lx-music-source/main/qdy/latest.js
```

### DouBao
```
https://ghproxy.net/raw.githubusercontent.com/BeYourDreams/lx-music-source/main/doubao/latest.js
```

### ChangQing
```
https://ghproxy.net/raw.githubusercontent.com/BeYourDreams/lx-music-source/main/changqing/latest.js
```


https://raw.githubusercontent.com/pdone/lx-music-source/main/qingliang/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/pdone/lx-music-source/main/qingliang/latest.js
```

<a id="suyin"></a>
### SuYin

```
https://raw.githubusercontent.com/pdone/lx-music-source/main/suyin/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/pdone/lx-music-source/main/suyin/latest.js
```

<a id="xinghai"></a>
### XingHai

```
https://raw.githubusercontent.com/pdone/lx-music-source/main/xinghai/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/pdone/lx-music-source/main/xinghai/latest.js
```

<a id="xinglan"></a>
### XingLan

```
https://raw.githubusercontent.com/pdone/lx-music-source/main/xinglan/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/pdone/lx-music-source/main/xinglan/latest.js
```

<a id="yuningxi"></a>
### YuNingXi

```
https://raw.githubusercontent.com/pdone/lx-music-source/main/yuningxi/latest.js
```


```

### 其他加速站点

当以上链接无法访问时，可将链接开头的 `https://ghproxy.net/` 替换为下边任一地址，然后重试。

- https://gh.llkk.cc/
- https://github.moeyy.xyz/
- https://ghproxy.cn/
- https://gh.api.99988866.xyz/
- https://ghp.ci/
- https://gh-proxy.org/

> 加速链接仅推荐访问 GitHub 受限的用户使用，如果你的网络可以流畅访问 GitHub，建议直接使用原始链接。

---

## 本地检测（自测工具）

仓库提供了基于 Node.js 的端到端测试工具，可验证各源的加载、初始化、声明平台及取链结果：

```bash
# 安装依赖（无需，纯 Node.js 标准库）
# 运行全量测试
node tools/e2e.js

# 只测指定源
node tools/e2e.js qdy sixyin

# 只测指定平台
node tools/e2e.js qdy wy tx

# 真音频验证（Range GET 跟随重定向检查 content-type）
node tools/e2e.js --verify

# 扩到全部 4 档音质（128k/320k/flac/flac24bit）
node tools/e2e.js --verify --allq aggregator

# 防错歌回归：同名/同歌手/同时长差的陷阱用例
node tools/test_nosongmix.js

# 候选网关探测（改网关表之前先跑这个）
node tools/probe_candidates.js wy tx kw kg mg
node tools/probe_candidates.js --allq

# 检查 .php 网关链接的重定向链
node tools/probe_redirect.js "http://example.com/xxx.php?type=mp3&id=xxx"

# 调试环境变量
SHOW_NET=1 node tools/e2e.js qdy          # 打印加载期间的网络请求
SHOW_BODY=1 node tools/e2e.js --verify qdy # 打印完整响应体
SHOW_STACK=1 node tools/e2e.js qdy         # 打印错误堆栈
DEBUG_REJ=1 node tools/e2e.js juhe         # 打印未捕获的 Promise 拒绝

# 单文件探测
node tools/probe_url.js "http://example.com/a.mp3"

# 网关能力矩阵（多平台 × 多网关 × type/level）
node tools/probe_gw.js wy tx

# 搜索接口可用性横向对比
node tools/probe_search.js
```

工具文件：

| 文件 | 作用 |
|---|---|
| `tools/lx_runtime.js` | Node 复刻的 LX Music 脚本沙箱（vm + 平台/音质白名单 + 20s 超时 + 返回值校验） |
| `tools/e2e.js` | 端到端体检：加载 → 初始化 → 逐平台逐音质取链 → `--verify` 真音频验证 |
| `tools/ids.json` | 各平台真实歌曲 ID（避免拿假 ID 测试导致误判） |
| `tools/probe_url.js` | 探测单个 URL 的状态码 / content-type / Location |
| `tools/probe_redirect.js` | 跟随重定向链，验证最终是否 `audio/*` |
| `tools/probe_hash.js` | 校验 grass/flower 的 md5 签名（`md5(脚本.trim())`） |
| `tools/probe_gw.js` | 网关能力矩阵：探测各网关支持的平台/type/level 组合与返回模式（JSON / 302 / 文本） |
| `tools/test_nosongmix.js` | **防错歌回归测试**：构造同名/同歌手/同时长差的陷阱用例，验证跨源后拿到的仍是同一首歌 |
| `tools/probe_candidates.js` | **候选网关探测**：改 aggregator 的网关表之前，先逐平台逐音质验证返回模式/是否全曲/要不要鉴权 |
| `tools/probe_size.js` | 音频体积探测：给 URL 发 Range 请求读 `Content-Range` 总大小，用来校准试听片段闸门 |
| `tools/probe_kw.js` | 探测酷我旧搜索接口的字段与相关性（结论：已排除该搜索源） |
| `tools/probe_search.js` | 搜索接口**可用性矩阵**：横向跑 8 个候选接口，看哪些能用、哪些被拒 |
| `tools/probe_search_fields.js` | 搜索接口**定位质量验证**：已选定的接口能否区分「深情版 vs 原版」并提取到正确 id |

### 判定标准

| 现象 | 含义 |
|---|---|
| `音频验证 OK 206 audio/mpeg` | ✅ 真能播 |
| `音频验证 OK 206 audio/x-flac` | ✅ 真无损 |
| `跟随1次跳转` 仍 OK | ✅ 网关链可用，播放器会跟随重定向 |
| `返回值不是合法音频URL` | ❌ 脚本返回了非 http 字符串（如 HTML/JSON） |
| `audio/*` 但 403 空响应 | ❌ 网关跳到了占位页，播不出来 |

---

## 📈 音源可用性（上游每日自动检测）

<img alt="音源可用性检测结果" src="https://raw.githubusercontent.com/pdone/lx-music-source/health-status/status.svg" />

上游每天 01:00（北京时间）跑一遍 `.github/workflows/health-check.yml` + `probe.py`，结果存于 `health-status` 分支。
注意：该图只覆盖上游已有的源，**不含本仓库自研的 aggregator**；aggregator 的实测结果看上方状态表。

## 数据来源

- [SixYin](https://www.sixyin.com/)（已归档）
- [Huibq/keep-alive](https://github.com/Huibq/keep-alive/)
- [LX](https://www.lxmusic.cc/)
- [ikun](https://github.com/MeoProject/lx-music-api-server)（已归档）
- [HYWmusic 公益版](https://github.com/Macrohard0001/HYWmusic_source)
- [JieXiang](https://github.com/haonanren118/jiexiang-Music-Source)
- [DouBao](https://lxmusic.app/)（豆包定制聚合音源）
- ChangQing（长青SVIP音源 by 元力菌）
- HuanYin（幻音音源 by 竹佀）
- [HYWmusic 公益版](https://github.com/Macrohard0001/HYWmusic_source)
- [JieXiang](https://github.com/haonanren118/jiexiang-Music-Source)
- XingHai（星海音乐源 by 万去了了 / 科学大魔王）
- Fish（fish_music by 大鱼吃小鱼）
- HelloWorld（by hello world）
- YuNingXi（lx-玉宁熙-Pro by ynx）
- FeiChangDao（非常刀 by 群主要进去）
- QingLiang（轻量音源 by 本地定制）
- SuYin（溯音音源 by 竹佀）
- XingLan（星澜聚合音源 by 星澜团队）
- DouBao（豆包定制聚合音源 by 豆包定制，lxmusic.app 收录）

## 本仓库自研：`aggregator`

`aggregator/` 是本仓库唯一从零手写、不经混淆/eval 的音源。

### 核心权衡：「优先保证播放」 vs 「别播错歌」

这两个目标天然矛盾。把 tx 的 `songmid` 直接丢给 kw 网关，数字对不上，
拿回来的就是**另一首同名歌**；而一味不降级，遇到某平台没版权就彻底播不出。

v1.3.0 用两条规则同时满足：

| 规则 | 做法 |
|---|---|
| **1. 跨源只能走「搜索」，不能走「换 id」** | 用 歌名+歌手 去目标平台**搜**，拿到那边**正确的 id** 再取链。这样跨源后拿到的仍是同一首歌 |
| **2. 搜索结果必须过三重校验** | 歌名相似度 ≥0.7（去括号去标点）+ 歌手匹配 + 时长差 ≤5s，三条全过才采纳。宁可报「未找到匹配歌曲」，也不返回错歌 |
| **3. 音质失败要降级** | 高音质取不到链时，按 flac24bit → flac → 320k → 128k 逐级重试。**但只有「网关说这一档没有」（无此歌/无版权/响应里没 URL）才降级** —— 网络失败、5xx、搜索无匹配与音质无关，降级只是把同样的失败重跑一遍（v1.3.8 修，实测省下最多 9s） |

时长是最强判别器。实测：网易云搜「晴天 周杰伦」首条是
**「晴天(深情版)」- Lucky小爱 278s**，而原版是 269s —— 歌名几乎一样、
差 9s。光看歌名分不开，加了时长校验后被准确拦下，改走 QQ 拿到真正的原版。

### 洛雪「换源失败」到底是怎么抛出来的

这一节是从洛雪安装包 `app.asar` 里逆向出来的（`_dist_user-api-preload.js` +
`_dist_renderer.js`），排查报错时很有用：

1. **自定义源只提供 `musicUrl`。** 洛雪把自定义源**顶替**内置源（`apis[source]` 不与内置对象合并），
   但内置源对象长这样：
   ```js
   wy: {
     getMusicUrl: (e,t) => api("wy").getMusicUrl(e,t),  // ← 委托给自定义源
     getLyric:     e => builtinWyLyric(e.songmid),       // ← 内置实现，不委托
     getPic:       e => builtinWyPic(e.songmid),         // ← 内置实现，不委托
   }
   ```
   preload 的白名单也印证了这点：`m = { wy:["musicUrl"], tx:["musicUrl"], kw:["musicUrl"],
   kg:["musicUrl"], mg:["musicUrl"], local:["musicUrl","lyric","pic"] }`。
   **所以歌词/封面永远不会因为自定义源而失败**，只有 `musicUrl` 会。

2. **「换源失败」只有一个抛出点，且发生在脚本被调用之前。**
   ```js
   for (; u = e.shift(); )
     if (!sources.includes(u.source) && (api(u.source) && (p = t ?? b(playQuality, u), u.meta._qualitys[p]))) break
   if (!u || !p) throw new Error(t('toggle_source_failed'))
   ```
   `_qualitys` 来自**内置**搜索结果（自定义源没有 `search`，搜索永远走内置源）。
   也就是说：**这首歌在内置搜索结果里没有可用的音质时，脚本压根不会被调用**，
   这也正是报错「瞬间弹出」的原因。

3. **常见触发场景：歌曲的 `_qualitys` 是空的。** 注意这和「音质设太高」**不是一回事**——
   降级函数 `b()` 是从请求音质**往下**找的：

   ```js
   b = (e,t) => { let n = "128k"
     if (w.includes(e)) { let i = u7.value[t.source]
       let s = w.slice(w.indexOf(e)).find(e => t.meta._qualitys[e] && i?.includes(e)); s && (n = s) }
     return n }
   ```

   所以只要 `_qualitys` 里**有任意一档**，它就会自动降级到那一档并正常播放；
   **只有 `{}` 空对象才会报错**，而且此时把播放音质调到 128k 也救不了（查 `{}['128k']` 仍是 undefined）。

   什么时候会是空的？——**从搜索结果之外的途径添加的歌**（排行榜、歌单、导入），
   其 `meta` 可能不带音质信息。实测网易云搜索接口本身是正常的
   （10/10 都带完整 `privilege.plLevel/flLevel`），所以**在搜索页重新搜一次这首歌再播**即可修复，
   洛雪那句报错提示说的就是这件事。**换源在这里没用。**

4. 声明的 `qualitys` 会被洛雪用来做品质降级的候选集（上面 `b()` 里的 `u7.value`），
   所以**不要少声明**——少声明会让本来能降级成功的歌也播不了。

### 取链的三阶段

按**错歌风险由低到高**依次尝试：

1. **本平台直连网关** —— 错歌风险 0（id 天然就是本平台的）。仅 wy/kw 有
2. **跨源搜索 + 目标平台取链** —— 错歌风险低（过了三重校验）
3. **本平台降级网关** —— 错歌风险中（网关内部做了平台映射）

所以 `tx` / `kg` / `mg` 通过跨源拿到的网易云/酷我链，比它们自己网关给的
酷我链**更正确**，而耗时相当。

### 质量约束

| 原则 | 落地方式 |
|---|---|
| **不信任远端脚本** | 不 eval 任何混淆代码，只发固定形状的 HTTP 请求 |
| **不受行尾影响** | 不做 `md5(脚本内容)` 校验，Windows 的 CRLF/LF 差异不会导致失效 |
| **严格校验返回值** | 只有 `^https?`、长度 ≤2048、非空路径的字符串才算成功，避免把 JSON 错误体当 URL 返回 |
| **可播性预检** | 网关有时只把 302 目标吐在 body 里，这种链先用 Range GET 手动跟完跳转，确认 `content-type: audio/*` 才返回 |
| **有总预算** | `TOTAL_BUDGET = 8000ms`，防止多网关叠加撞上主进程 20s 硬超时；预算不足时**跳过跨源直接降级**，把时间留给还能出结果的路 |
| **搜索只搜一次** | 搜索只跟「歌名+歌手」有关、与音质无关，所以**整个降级链共用一次搜索结果**（v1.3.8 修：原先每降一档就重搜一次，QQ 搜索 2~3s × 4 轮 = 9s 纯等待） |
| **主机熔断** | 同一主机连续 2 次**传输层失败**（网络错误/超时/5xx/裸 404）就熔断 60s，期间直接跳过不再空等超时；任一成功立即恢复（v1.3.8 新增） |
| **区分失败原因** | 上游 5xx → 上游故障（换网关）；网关 404 → 无此歌；JSON 里有 msg → 无版权（换平台） |

网关实测行为（决定了代码里的 `mode` 字段）：

| 平台 | 网关 | 返回模式 | 备注 |
|---|---|---|---|
| wy | `yinyue.haitangw.net/wy/wy.php?type=flac` | **JSON** `{code,data:{url}}` | `type=flac` 才能拿直链；音质靠 `level`。唯一返回**真网易云链**的路径。支持 `hiLossless`（实测 56MB / 24bit） |
| kw | `musicapi.haitangw.net/music/kw.php?type=mp3` | **302 跳转** | 真酷我。依赖播放器跟随重定向 |
| tx | `yinyue.haitangw.net/qq/qq_kw.php?type=mp3` | 裸 URL 文本 | 降级到酷我 |
| kg | `yinyue.haitangw.net/kg/kg_song_kw.php?type=mp3` | 裸 URL 文本 | 降级到酷我 |
| mg | `yinyue.haitangw.net/mg/migu.php` | JSON 500 | **上游已死**：所有歌曲均返回「歌曲下线暂不支持播放」。靠跨源救活 |

> ⚠️ **2026-10 实测**：`yinyue.haitangw.net` 的 `wy.php` / `qq_kw.php` / `kg_kw.php` / `migu.php`
> 现在**全部返回裸 404（nginx 直接回、body 为空）= 接口下线**，
> 所以 wy/tx/kg/mg 暂时都取不到链（`musicapi.haitangw.net` 的 kw 仍正常）。
> 脚本据此做了两件事：裸 404 **不当作「这首歌没版权」**（不去换音质空降级），
> 并对该主机熔断 60s —— 失效的网关会在几十毫秒内直接跳过，而不是每首歌都等它超时。

### v1.3.9 接替的网关（2026-11-11 逐平台实测）

`node tools/probe_candidates.js` 的结果（`songs_wellknown`《晴天》周杰伦，128k / flac 两档）：

| 后端 | wy | tx | kw | kg | mg | 说明 |
|---|---|---|---|---|---|---|
| `yy.zddyr.top/lx/api/`（星海主后端） | ❌ 取址失败 | ❌ 需卡密 | ✅ | ✅ | ❌ 取流失败 | 要「歌名+歌手+时长」才稳；返回 JSON `{code:200,url}` |
| `zrcdy.dpdns.org/lx/api/api.php`（星海备后端） | ❌ | ❌ 需卡密 | ⚠️ 转出地址 404 | ✅ | ❌ | 只当 kg 的第二手 |
| `103.79.184.97/api/music/url`（HYWmusic） | ⚠️ 仅 128k | ✅ | ✅（128k 是 ogg） | ✅ | ⚠️ 时好时坏 | 公开卡密 `6C1F-53W0-GRKI-EVFG` |
| `api.vkeys.cn`（落月 QQ） | — | ✅ | — | — | — | VIP 歌会回**试听流**（`quality:"音乐试听"`, 28kbps） |
| `musicapi.haitangw.net/music/kw.php` | — | — | ✅ | — | — | 旧网关里唯一还活的 |

由此定下的策略（`DIRECT_GATEWAY` / `FALLBACK_GATEWAY`）：

- **tx / kg 升为一等公民**：它们现在都有「用本平台自己的 id 取本平台资源」的网关，错歌风险为 0，
  不再依赖跨源搜歌
- **wy 加了跨源兜底**：网易云官方外链对周杰伦这类歌一律 302 到 `/404`（实测 4 首全挂），
  所以拿不到就按歌名+歌手去 QQ 取真链
- **mg 仍只剩半条命**：官方全站失效，HYWmusic 的咪咕代理时好时坏

本次同时修掉的三个坑（都会让「能取到链但播不出来」）：

1. **落月把 VIP 歌的 128k/320k/flac 全返回同一个试听流**，URL 和 `content-type` 看着都正常。
   现在除了原有的体积闸门，还会读响应自述的 `quality`/`kbps`，发现是「音乐试听」直接判失败
2. **`pickUrlFromJson` 会把 `link` 字段（`i.y.qq.com` 播放页）当音频返回** → 现在 `url` 优先，
   `link` 只在不是网页时才考虑
3. **`media/outer/url` 这类转发入口**：实测 LX 自己再去开一次会 404，浏览器却不会。
   现在脚本先跟完 302 拿到真链再返回，把不确定性挡在播放器之外

搜索接口只选相关性可靠的两个：

| 平台 | 接口 | 耗时 | 备注 |
|---|---|---|---|
| wy | `music.163.com/api/search/get`（`limit=20`） | ~0.2~1.3s | 相关性一般，常被翻唱版占据首条，靠三重校验挡。**未登录时不返回 VIP 歌曲** —— 想让 wy 当跨源主力，请在脚本头部填自己的 `MUSIC_U` |
| tx | `c.y.qq.com/soso/fcgi-bin/client_search_cp` | ~2.2s | 相关性最好 |
| ~~kw~~ | `search.kuwo.cn/r.s` | — | **已排除**：搜「晴天 周杰伦」首条是 KTV 伴唱，且新旧 id 格式不通用 |
| ~~kg~~ | `mobilecdn.kugou.com/api/v3/search/song` | — | **已排除**：需 `kg_music` token，IP 被 Access Deny |
| ~~mg~~ | 咪咕官方域名 | — | **已排除**：DNS 无解析 |

> ⚠️ 网关本身也会抽风：实测 wy 网关对 `level=320k` 返过
> `{"code":502,"msg":"上游返回不是有效 JSON","raw":"<html>503..."}`。
> 所以 20s 硬超时下不能死磕单一网关，必须有降级与跨源。

## 项目地址

- [lx-music-desktop](https://github.com/lyswhut/lx-music-desktop)
- [lx-music-mobile](https://github.com/lyswhut/lx-music-mobile)
- [lx-music-sync-server](https://github.com/lyswhut/lx-music-sync-server)
- [any-listen](https://github.com/any-listen/any-listen)
