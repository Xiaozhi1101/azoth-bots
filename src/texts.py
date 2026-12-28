"""Words for the tray menu and dialogs, in Chinese on a Chinese Windows, otherwise English."""
import ctypes

CHINESE = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff == 4

EN = {
    'waiting': 'waiting for keyboard', 'retrying': 'reconnecting',
    'redraw': 'Redraw the screen', 'connect': 'Claude Code connected', 'login': 'Start at login',
    'folder': 'Open the log folder', 'quit_restore': 'Quit, back to the built-in animation',
    'quit_keep': 'Quit, keep this picture', 'uninstall': 'Uninstall...',
    'ask_uninstall': 'Uninstall Azoth Bots?\n\nThis removes its Claude Code hooks, its startup shortcut and its records, '
                     'and switches the keyboard back to the built-in animation. '
                     'You can then delete the program folder.',
    'welcome': 'Azoth Bots shows the status of ChatGPT, Codex and Claude Code on the screen of your ROG Azoth.\n\n'
               'It replaces the custom picture or animation now stored for that screen, which cannot be read back. '
               'Keep the original file if you want to use it again.\n\nContinue?',
    'ask_claude': 'Connect Claude Code?\n\nThis adds hooks to your Claude Code settings so it can report when it is '
                  'working, done or waiting for you. Other settings are kept, and a backup is made. '
                  'Only the state is recorded, on this computer; prompts and replies are not.\n\n'
                  'You can disconnect at any time from the tray menu.',
    'claude_on': 'Claude Code is connected. Sessions that are already open may need a restart.',
    'claude_off': 'Claude Code is disconnected. Its hooks were removed from your settings.',
    'claude_failed': 'Your Claude Code settings were not changed:\n\n%s',
}
ZH = {
    'waiting': '等待键盘', 'retrying': '重连中',
    'redraw': '重新显示画面', 'connect': '已连接 Claude Code', 'login': '登录时启动',
    'folder': '打开日志文件夹', 'quit_restore': '退出并恢复内置动画', 'quit_keep': '退出并保留画面', 'uninstall': '卸载…',
    'ask_uninstall': '要卸载 Azoth Bots 吗？\n\n这会移除它加入 Claude Code 的 hooks、开机启动项和本机记录，'
                     '并把键盘切回内置动画。之后就可以删除程序文件夹。',
    'welcome': 'Azoth Bots 会在 ROG 夜魔的小屏上显示 ChatGPT、Codex 和 Claude Code 的状态。\n\n'
               '它会替换小屏现在的自定义图片或动画，而且原内容无法读回。如果以后还想用，请保留原文件。\n\n继续吗？',
    'ask_claude': '要连接 Claude Code 吗？\n\n这会在你的 Claude Code 设置里加入 hooks，用来报告它正在工作、已完成或在等你。'
                  '其他设置会保留，并会先备份。只在本机记录状态，不记录提问和回复。\n\n以后可以随时从托盘菜单断开。',
    'claude_on': '已连接 Claude Code。已经打开的会话可能需要重新打开。',
    'claude_off': '已断开 Claude Code，相关 hooks 已从设置中移除。',
    'claude_failed': 'Claude Code 设置没有改动：\n\n%s',
}
LABELS_EN = {'idle': 'idle', 'work': 'working', 'wait': 'needs a reply', 'approve': 'needs approval',
             'done': 'done', 'error': 'error', 'unknown': 'offline', 'stop': 'stopped'}
LABELS_ZH = {'idle': '空闲', 'work': '工作中', 'wait': '等你回复', 'approve': '待授权',
             'done': '已完成', 'error': '异常', 'unknown': '未连接', 'stop': '已停止'}
T, LABELS = (ZH, LABELS_ZH) if CHINESE else (EN, LABELS_EN)
