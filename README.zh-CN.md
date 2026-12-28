# Azoth Bots

[English](README.md) · **简体中文**

在 ROG 夜魔（Azoth）键盘的 OLED 小屏上，看 ChatGPT、Codex 和 Claude Code 是在工作、已完成，还是在等你。

### [⬇ 下载 Windows 版](https://github.com/Xiaozhi1101/azoth-bots/releases)

![小屏的四种情况](docs/preview.gif)

> **测试版。** 只在一把 ROG 夜魔（有线和 2.4G）和 Windows 11 上测试过。这是非官方的个人项目，与 ASUS、OpenAI、Anthropic 没有关联，也未获其认可。

## 功能

- **跟随你正在用的应用。** 用 ChatGPT 应用时，并排显示 ChatGPT 和 Codex；用 Claude 应用时，显示 Claude Code。
- **另一个应用需要你时会提醒。** 顶部会闪烁 `CODEX!` 之类的标记。
- **支持有线和 2.4G**，自动切换。
- **10 分钟没有键盘鼠标操作就变黑**，减少烧屏。你回来时会亮起；有事需要你时会亮 5 分钟。
- **显示电量**：仅在充电中或不高于 20% 时。

| 小屏文字 | 含义 |
|---|---|
| `Working` | 正在生成回复或执行任务 |
| `Approve?` | 等你授权 |
| `Reply?` | 等你回答 |
| `Done` | 已完成，最多显示 5 分钟 |
| `Error` / `Stopped` | 出错 / 已中断 |
| `Idle` / `Ready` | 空闲 |
| `Offline` | 应用未打开，或无法读取状态 |

[查看全部状态](docs/states.png)

## 安装前请注意

- **只支持初代 ROG 夜魔**：有线 USB ID `0B05:1A83`，或 ROG Omni 接收器 `0B05:1ACE`。不支持夜魔 X、夜魔 Extreme 和其他键盘。程序不会写入无法识别的设备。不支持蓝牙。
- **会替换小屏上的自定义图片或动画。** 原内容无法从键盘读回，请保留原文件。
- 奥创中心打开 OLED 页面时可能会覆盖画面。如有冲突，请关闭该页面。

## 安装

1. 从 [Releases](https://github.com/Xiaozhi1101/azoth-bots/releases) 下载 zip，解压到一个会长期保留的文件夹。
2. 运行 `AzothBots.exe`。程序没有代码签名，Windows SmartScreen 可能会警告。请确认文件来自本仓库且 SHA-256 一致后再继续，否则可以自己编译。
3. 阅读首次提示并点“确定”。如果你用 Claude Code，程序会询问是否连接。
4. 想开机自动运行，点击托盘图标（可能在 `^` 箭头里），选择 **登录时启动**。

**更新：** 从托盘退出，再用新文件夹替换旧文件夹。

**卸载：** 请*先*在托盘菜单选择 **卸载…**，再删除文件夹。否则 Claude Code 会继续调用已经不存在的程序。

## 状态从哪里来

所有数据都留在你的电脑上。程序不联网，也没有遥测。

| 应用 | 来源 | 可靠程度 |
|---|---|---|
| Claude Code | 官方 [hooks](https://code.claude.com/docs/en/hooks)，经你同意才加入 `~/.claude/settings.json`，并会先备份 | 较好，已用 2.1.358 测试 |
| Codex | `~/.codex` 里的本地任务记录，只读打开 | 应用更新后可能失效 |
| ChatGPT 应用 | 本地数据库里的会话时间、应用日志，以及通过 Windows 辅助功能读取的按钮名称 | 应用更新后可能失效 |
| 浏览器里的 ChatGPT | 当前可见标签页的按钮名称 | 仅支持中文或英文界面 |

状态记录和日志保存在 `~/.azoth-bots`，只有状态和哈希值，没有提问或回复。日志里的错误信息可能包含文件路径，分享前请先看一眼。为了发现等你回答的问题，程序会读取 Codex 的会话文件，但只记下“是否在等你”。

## 已知限制

- Claude **聊天**没有状态信号，所以 Claude 画面只反映 Claude Code。
- 在 Claude Code 里批准后，`Approve?` 会一直显示到该步骤结束。
- `Done` 表示这一轮已结束，不代表回答正确。
- 更新画面时，小屏会短暂闪一下。
- 屏幕两侧的状态图标由键盘自己绘制，变黑时可能仍然亮着。

## 从源码编译

需要 Windows 和 64 位 Python 3.13：

```powershell
powershell -ExecutionPolicy Bypass -File tools\build.ps1
```

zip 会生成在 `dist`。运行测试（不会操作键盘，也不会改动你的真实设置）：

```powershell
.venv-build\Scripts\python.exe -m unittest discover -s tests
```

反馈问题时，请附上键盘固件版本和 `~/.azoth-bots/azoth-bots.log` 里的相关内容。

## 致谢与许可证

键盘协议来自 [OpenAzoth](https://github.com/albzO/OpenAzoth) 的文档。详见[第三方声明](THIRD_PARTY_NOTICES.md)。本项目使用 [MIT 许可证](LICENSE)。
