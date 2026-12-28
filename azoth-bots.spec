# PyInstaller: one folder with the tray program and the small Claude Code hook program.
app = Analysis(['src/app.pyw'], pathex=['src'], hiddenimports=['win32com.client'],
               binaries=[('build/Controls.exe', '.')], datas=[('assets/bots.ico', '.')],
               excludes=['tkinter', 'numpy', 'unittest', 'pydoc', 'ssl', '_ssl'])
hook = Analysis(['src/claude_hook.py'], pathex=['src'], excludes=['ssl', '_ssl'])
app_exe = EXE(PYZ(app.pure), app.scripts, exclude_binaries=True, name='AzothBots', console=False,
              icon='assets/bots.ico', upx=False)
hook_exe = EXE(PYZ(hook.pure), hook.scripts, exclude_binaries=True, name='AzothBotsHook', console=False,
               icon='assets/bots.ico', upx=False)
COLLECT(app_exe, app.binaries, app.datas, hook_exe, hook.binaries, hook.datas, upx=False, name='AzothBots')
