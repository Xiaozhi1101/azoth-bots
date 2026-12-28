"""Copy the license texts of everything the package contains into one folder."""
import shutil, sys
from importlib.metadata import distribution
from pathlib import Path

target = Path(sys.argv[1])
target.mkdir(parents=True, exist_ok=True)
for name in ('hidapi', 'pillow', 'pywin32', 'pyinstaller'):
    found = [f for f in distribution(name).files or []
             if any(word in f.name.upper() for word in ('LICENSE', 'LICENCE', 'COPYING')) and f.suffix != '.py']
    if not found:
        sys.exit('No license file found for ' + name)
    for n, file in enumerate(found):
        shutil.copyfile(file.locate(), target / ('%s-%d-%s.txt' % (name, n, file.stem)))
shutil.copyfile(Path(sys.base_prefix) / 'LICENSE.txt' if (Path(sys.base_prefix) / 'LICENSE.txt').exists()
                else Path(sys.base_prefix) / 'LICENSE_PYTHON.txt', target / 'python-LICENSE.txt')
