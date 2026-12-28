# PyInstaller: one folder with the tray program and the small Claude Code hook program.
# Neither uses the network, encryption or modern photo formats, so those libraries stay out.
unused = ['ssl', '_ssl', '_hashlib', 'tkinter', 'numpy', 'unittest', 'pydoc', 'doctest', 'pdb', 'multiprocessing',
          'asyncio', 'http', 'ftplib', 'smtplib', 'xmlrpc', 'win32ui', 'pythonwin', 'setuptools',
          'PIL._avif', 'PIL._webp', 'PIL._imagingcms', 'PIL.ImageQt', 'PIL.ImageTk']
app = Analysis(['src/app.pyw'], pathex=['src'], hiddenimports=['win32com.client'],
               binaries=[('build/Controls.exe', '.')], datas=[('assets/bots.ico', '.')], excludes=unused)
hook = Analysis(['src/claude_hook.py'], pathex=['src'], excludes=unused + ['email', 'urllib', 'xml', 'sqlite3', 'decimal'])
app_exe = EXE(PYZ(app.pure), app.scripts, exclude_binaries=True, name='AzothBots', console=False,
              icon='assets/bots.ico', upx=False)
hook_exe = EXE(PYZ(hook.pure), hook.scripts, exclude_binaries=True, name='AzothBotsHook', console=False,
               icon='assets/bots.ico', upx=False)
COLLECT(app_exe, app.binaries, app.datas, hook_exe, hook.binaries, hook.datas, upx=False, name='AzothBots')
