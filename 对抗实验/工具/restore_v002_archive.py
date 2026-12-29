"""校验 V-002 分卷并合并源码压缩包；不解压、不执行产品。"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import tarfile


def check_archive():
    root = Path(__file__).resolve().parents[1] / '对方版本'
    meta = json.loads((root / 'V002-source-manifest.json').read_text(encoding='utf-8'))
    chunks = []
    for part in meta['parts']:
        data = (root / part['path']).read_bytes()
        if len(data) != part['bytes'] or hashlib.sha256(data).hexdigest() != part['sha256']:
            raise ValueError('分卷摘要不符：' + part['path'])
        chunks.append(data)
    data = b''.join(chunks)
    if hashlib.sha256(data).hexdigest() != meta['archive_sha256']:
        raise ValueError('完整归档摘要不符')
    expected = {x['path']: x for x in meta['files']}
    actual = set()
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:xz') as archive:
        for item in archive.getmembers():
            if not item.isfile():
                continue
            name = item.name.removeprefix('opponent-V002/')
            raw = archive.extractfile(item).read()
            if name not in expected or hashlib.sha256(raw).hexdigest() != expected[name]['sha256']:
                raise ValueError('源码摘要不符：' + name)
            actual.add(name)
    if actual != set(expected):
        raise ValueError('源码集合不符')
    return data, len(actual)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='新输出路径；省略则仅检查')
    args = parser.parse_args()
    data, count = check_archive()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('xb') as target:
            target.write(data)
    print(f'V-002 分卷及 {count} 项源码校验通过。')
