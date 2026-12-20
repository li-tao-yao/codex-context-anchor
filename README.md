# Context Anchor Lite

让 Codex 在同一个工作目录的不同对话中找回已经确认的项目决定。普通问答不注入记忆。无需额外的模型、API 密钥、向量数据库或常驻进程。

[English](README_EN.md) · [行为与验证](docs/verification.md) · [隐私边界](SECURITY.md) · [Antigravity 版](https://github.com/li-tao-yao/context-anchor)

## 跨对话续接示例

在启用插件的项目中，用一句话确认选择

> 帮我接着做青岫样册，就用讲义_v9.pptx 那版当底稿，配色墨绿，下一步先核对第七页。

在同一工作目录新开对话后，可以直接问

> 上次青岫样册的配色是什么？

这里仅需要配色，插件就只提供项目名和相关配色记录。还可以说「帮我接着做青岫样册」「继续上次的青岫样册，不要查询历史会话」或「青岫样册上次定的底稿是哪版？」。

## 安装

需要支持插件钩子的 Codex，以及 Python 3.10 或更新版本。Windows 需要 `py -3`，macOS 和 Linux 使用 `python3`。仅使用标准库。安装会让本机 Codex 钩子接收提示，请先检查 [钩子定义](plugins/context-anchor-lite/hooks/hooks.json)、[代码](plugins/context-anchor-lite/scripts) 和 [保护范围](SECURITY.md)。

```shell
codex plugin marketplace add li-tao-yao/codex-context-anchor
codex plugin add context-anchor-lite@codex-context-anchor
```

也可以在本仓库根目录运行 `codex plugin marketplace add .`，然后运行第二条安装命令。通过本地路径安装时请保留源码目录。插件 ID 为 `context-anchor-lite@codex-context-anchor`。

1. 在 CLI 的 `/hooks` 或桌面端「设置 → Hooks」中核对并信任本插件的三个命令。安装和信任是两个步骤。脚本更新后可能需要重新核对。
2. 确认使用的是新会话。在不含私人资料的独立目录先试一个项目名和一个短决定，再在相同目录另开对话询问。
3. 如果使用过早期只读适配器，移除自己配置的旧 `anchor_lite.py` 处理器，保留其他钩子。这个版本不读取 Engramory、Antigravity 或其他项目的记录。

[官方插件说明](https://developers.openai.com/plugins/build/plugins) · [官方钩子说明](https://learn.chatgpt.com/docs/hooks)

## 哪些话会起作用

| 意图 | 可以这样说 |
|---|---|
| 指定项目 | 项目：桥面示意图。底稿：deck_v4.pptx。 |
| 确认技术选择 | 我们确定采用 SQLite。下一步先核对数据。 |
| 修正已确认的值 | 继续桥面示意图，主色改为深蓝。 |
| 记录短编号 | 核对编号为 QA-7N2K-583。 |
| 只查询，不更新字段 | 继续桥面示意图，只读检查。上次定的底稿是哪一版？ |
| 不调用插件记忆 | 本轮不要读取项目记忆。 |
| 移除活动项目的某一项 | 取消配色。 |
| 忘记指定项目 | 忘记项目：桥面示意图 |

「只说核对编号」「给我底稿和配色」可以缩小恢复范围。只读查询不修改决定。明确说「不要查询历史会话」仍可使用本地项目记录，用「不要读取项目记忆」可同时跳过本轮读取和记录。

首选明确的项目名。不同项目在同一工作目录内也会分开。未命名的明确决定可存入「当前工作区」。新会话有多个候选时，单说「继续」不会按时间猜测。省略项目名的更正应在已关联的会话中进行。新会话建议先说「继续项目名」。

插件使用本地规则，适合短而确定的字段。支持的常用字段包括底稿、版本、配色、色号、目标、方案、约束、核对编号、进度、下一步。标题最多 48 个字符，单个字段最多 96 个字符。消息过长、包含受保护内容或无法明确解析时可能跳过。只记录用户给出的底稿标识，文件的存在、版本和内容仍需实际核对。它不扫描文件树，也不从“就用这版”猜测文件。

## 何时消耗上下文

| Codex 事件 | 插件行为 |
|---|---|
| `UserPromptSubmit` | 对用户话语做本地解析，保存新决定或根据明确的续接请求返回少量字段。普通提问、首次保存和只需确认收到的更正通常返回空结果。 |
| `PostCompact` | 只标记压缩类别和是否有相关项目，不提供正文。 |
| `SessionStart`，仅 `compact` | 如果在当前任务进行中自动压缩，按需恢复一次。手动压缩、提交提示前的自动压缩和无法确认轮次的压缩都会等待用户输入，换话题时不恢复。 |

短时重复续接会去重。同一轮已给出记录，紧接着的压缩回调不会再次发送。明确复查、其他窗口更新、切换话题后再回来，都可能重新提供相关字段。

不添加常驻技能提示，不监听工具输出，不用 Stop 续跑。默认一次最多 300 个字符，超出预算就按字段省略。字符和 token 没有固定换算关系。静默轮次仍需启动一个短时 Python 进程。模型本身、Codex 的系统上下文和原生记忆独立工作。

## 本地查看和控制

使用 Codex 提供的 `PLUGIN_DATA`。常见路径为 `~/.codex/plugins/data/context-anchor-lite-codex-context-anchor/`。不同的 CODEX_HOME 或服务端可能使用不同目录。每个工作目录使用一个本地 SQLite 文件，位置按规范化的工作目录哈希区分。**明文存储**，不提交到工作仓库。工作目录迁移不会自动迁移记录。

在仓库根目录执行以下示例，将路径替换成希望管理的项目目录。命令行不会访问模型。

```shell
python plugins/context-anchor-lite/scripts/manage.py --workspace "/path/to/project" status
python plugins/context-anchor-lite/scripts/manage.py --workspace "/path/to/project" list
python plugins/context-anchor-lite/scripts/manage.py --workspace "/path/to/project" show "青岫样册"
python plugins/context-anchor-lite/scripts/manage.py --workspace "/path/to/project" forget "青岫样册"
```

启动器的 `--data` 可以指定实际的插件数据目录。全局暂停或排除特定目录时，在数据目录创建 `config.json`。示例中的目录应改为真实绝对路径。

```json
{
  "paused": false,
  "max_chars": 300,
  "exclude_roots": ["D:/private/project"]
}
```

保护一个目录及其下级的另一种方法是在该目录放置空文件 `.context-anchor-off`。兼容 `.codex-bridge-local-only`。这些设置只影响本插件，不控制 Codex 原生功能。停用插件可以用 Codex 的插件设置，或执行 `codex plugin remove context-anchor-lite@codex-context-anchor`。移除插件前可用上述管理命令检查和清除特定项目的决定。

## 开发与验证

```shell
python -I -B -m unittest discover -s tests -v
```

测试使用临时合成工作区，覆盖普通问答、自然表达、明确更正、并发修改、隔离、压缩、失效与撤销。更多细节见 [验证记录](docs/verification.md)。

[MIT License](LICENSE)
