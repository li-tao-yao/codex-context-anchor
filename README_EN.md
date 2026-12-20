# Context Anchor Lite

An optional, local Codex plugin for short user-confirmed decisions, selective recall across chats, and recovery after context compaction. The [Antigravity plugin](https://github.com/li-tao-yao/context-anchor) has its own storage. This plugin does not open its data or any Engramory index.

[中文](README.md) · [Security and privacy](SECURITY.md) · [Verification](docs/verification.md)

## Install

Use Codex with plugin hooks and Python 3.10+ (`py -3` on Windows, `python3` on Linux or macOS). Review the [commands](plugins/context-anchor-lite/hooks/hooks.json) and [source](plugins/context-anchor-lite/scripts) first. Installation allows local hook processes to receive prompts.

```shell
codex plugin marketplace add li-tao-yao/codex-context-anchor
codex plugin add context-anchor-lite@codex-context-anchor
```

For a local checkout, use `codex plugin marketplace add .` in the repository root before the second command. Keep the checkout if you registered a local source. Review the three hooks in `/hooks` or in the desktop app's hook settings. Open a new thread after installation. [Codex hook guide](https://learn.chatgpt.com/docs/hooks)

## Try it

Start in a disposable directory and write

> Project: Summer. Baseline: deck_v2.pptx. Color: green. Next: check page 7.

Then, in a new chat with the exact same working directory

> Resume the Summer project.

This is a local grammar for short assignments, with richer coverage for Chinese. It cannot interpret arbitrary discussions. For reliable updates use `Project: Summer. Color: blue.` or `继续上次的青岫样册，配色改为深蓝。` An explicit choice is a user record. The plugin does not inspect the baseline on disk. Verify artifacts before editing.

- A new project may be named with `Project: Name`. A bare continuation with several candidates will not guess. Generic unnamed decisions are scoped to the working directory.
- `Do not use project memory.` suppresses recall for that request. `Forget project: Summer` removes the selected project's current fields. Prefer the management CLI when you need confirmation.
- A normal question receives no plugin message. A mid-turn automatic compaction can restore a short record once. Manual compaction and compaction before a new prompt defer recall until the request arrives. This allows topic changes and privacy opt-outs to take effect. There is no tool-output listener, Stop loop, static skill instruction, extra model call or network request from this code.
- Review flags such as `paused`, `exclude_roots` and `max_chars` in the plugin's data folder. See the [privacy guide](SECURITY.md) before enabling global capture.

## Inspect a single working directory

```shell
python plugins/context-anchor-lite/scripts/manage.py --workspace "/path/to/project" status
python plugins/context-anchor-lite/scripts/manage.py --workspace "/path/to/project" list
python plugins/context-anchor-lite/scripts/manage.py --workspace "/path/to/project" show Summer
python plugins/context-anchor-lite/scripts/manage.py --workspace "/path/to/project" forget Summer
```

Use `--data` before the subcommand to specify a nonstandard plugin data directory. Disable in Codex or run `codex plugin remove context-anchor-lite@codex-context-anchor`. Check your data separately before uninstalling. Run the offline test suite with `python -I -B -m unittest discover -s tests -v`.

[MIT](LICENSE)
