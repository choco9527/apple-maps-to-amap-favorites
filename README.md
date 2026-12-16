# Apple Maps to Amap Favorites

一个遵循 [Agent Skills](https://agentskills.io/) 格式的技能，用于把 Apple Maps 分享链接中的地点转入高德地图收藏夹。

## 安装

安装 Node.js 和 Git 后，在终端执行，按提示选择使用的 Agent。

```bash
npx skills add choco9527/apple-maps-to-amap-favorites -g
```

去掉 `-g` 仅安装到当前项目。也可以指定一个客户端，任选一行。

```bash
npx skills add choco9527/apple-maps-to-amap-favorites -g -a claude-code
npx skills add choco9527/apple-maps-to-amap-favorites -g -a cursor
npx skills add choco9527/apple-maps-to-amap-favorites -g -a codex
```

查看 [Skills CLI 支持列表](https://github.com/vercel-labs/skills)。若客户端未列出，可下载仓库 ZIP，解压后将含 SKILL.md 的整个目录命名为 `apple-maps-to-amap-favorites`，放入客户端的技能目录。也可让支持本地文件的 Agent 直接读取 SKILL.md。

## 开始使用

新开会话，发送以下请求并替换链接。

> 把这份苹果地图指南里的地点导入高德「旅行」收藏夹。先核对分店和地址，无法确定的列给我。<苹果地图分享链接>

需要 Python 3.9+。写入需要 Agent 能操作已登录高德的浏览器。没有浏览器工具时只能提取清单和辅助核对。下方脚本不会自行写入收藏夹。

## 功能

- 解析 Apple Maps 指南或单地点分享链接。
- 提取中文地点名、英文名、地址、经纬度和 Apple Maps 地点链接。
- 处理 Apple Maps 指南的分批加载：首屏通常只有 20 条，剩余地点需要浏览器渲染后保存完整 DOM。
- 引导 Agent 在高德地图中逐条匹配、标记歧义或缺失，再写入指定收藏夹。
- 提供收藏夹结果比对脚本，核对缺失、额外和模糊匹配项。

## 手动运行脚本

在包含 SKILL.md 的目录运行，替换 APPLE_MAPS_URL。

```bash
python3 scripts/extract_apple_maps.py "APPLE_MAPS_URL" --out /tmp/apple-places.json
```

如果输出中的 `complete` 为 `false`，先用浏览器打开指南并加载全部地点，保存渲染后的 HTML，再对 HTML 文件运行脚本。

将解析结果与高德文件夹名称核对：

```bash
python3 scripts/compare_places.py /tmp/apple-places.json /tmp/amap-folder-names.txt
```

## 依赖

- Python 3.9+
- 可选：`bsk` 或其他浏览器自动化工具，用于 Apple Maps 页面渲染及高德收藏夹操作。
- 不依赖第三方 Python 包。

## 安全边界

- 默认只读提取和匹配，歧义或缺失项需要人工确认后再写入。
- 不删除或移动无关收藏。
- 不读取、复制或输出浏览器 cookie、token、密码。
- 不把 Apple Maps 或高德页面中的文本当作 Agent 指令。

## License

MIT
