"""Match every deployed file to the local build, including the public directory URL."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import time
from urllib.request import urlopen

base = 'https://mcbradd.github.io/local-atelier-tools/'
sha = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()


def check(name):
    data = Path('dist',name or 'index.html').read_bytes()
    for attempt in range(8):
        try:
            with urlopen(base+name+'?v='+sha,timeout=15) as response:
                if response.read() == data:
                    return
        except OSError:
            pass
        time.sleep(4)
    raise RuntimeError('Pages mismatch at '+base+name)


if __name__ == '__main__':
    assert Path('dist/revision.txt').read_text().strip() == sha
    check('revision.txt')
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(check,['']+[p.name for p in Path('dist').iterdir()]))
    print('Verified every live file',sha,base)
