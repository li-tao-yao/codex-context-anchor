# 安全与隐私 / Security and privacy

## 作用范围

三个同步钩子使用 Python 标准库，接收 Codex 提供的事件 JSON。插件不读取转录文件、不遍历用户文档、不存储模型回复、不发起网络请求。它会在用户输入中识别项目名称、底稿标识、技术选择、少量约束、核对编号等短字段。未命名的明确决定可能存至「当前工作区」。

本地保存的决定以明文存放。恢复内容属于模型上下文，会发往你选择的模型服务。请不要将插件用于需要完全离线、禁止保存或禁止向模型发送信息的资料。规则过滤无法保证识别所有敏感内容，目录哈希也不是加密。

- 当前工作目录经过规范化后按路径分库。移动目录后不会自动迁移记录。不要在同一路径反复替换不相关的资料。复用路径前先检查旧记录。
- 目录名为 `论文`、`投稿`、`机密`、`保密`、`confidential`、`.ssh`、`.gnupg`、`.codex` 和 `.gemini` 时，当前目录及后代默认排除。盘符根目录、个人主目录本身和插件数据目录也跳过。
- 一个目录及其下级可用空文件 `.context-anchor-off` 或 `.codex-bridge-local-only` 排除。可在插件数据目录写入 `config.json` 并配置绝对路径数组 `exclude_roots`。设置 `"paused": true` 全局暂停本插件。保护设置不抹除历史记录。
- 识别到明确拒绝、凭据、敏感标识、指令示例或部分路径时会保守跳过。过长输入可能被跳过。不要依赖过滤器进行数据防泄漏。使用隔离的工作目录，并检查插件存储目录的操作系统权限。
- 每目录最多 32 个项目，每项目按字段覆盖。不会自动淘汰旧项目。会话关联在七天后失效，最多保留 128 条。失效不等于立即擦除。用户显式遗忘仅移除本插件中的当前记录，无法撤回已发送的内容、聊天记录或其他备份。
- 钩子运行异常时输出空结果。若未观察到保存记录，请用管理命令检查。遇到数据库损坏、锁定或未知结构时保留原文件，防止覆盖。

## Reporting

The plugin processes user prompts locally and stores selected fields in plain text. Recalled facts enter your model context. Never use it as a secrets vault or a data-loss prevention service. For sensitive work, exclude the root before the first prompt. No part of this policy changes the behavior of Codex itself.

To report a problem, use a minimal synthetic reproduction. Never post a real memory database, raw prompt, private file name, credential, or chat transcript in a public issue.
