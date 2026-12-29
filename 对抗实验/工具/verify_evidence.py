"""只读校验课程材料、当前证据与固定源码归档；不运行对方业务。"""

from pathlib import Path
import hashlib
import json
import sys
import tarfile


def main():
    sys.dont_write_bytecode = True
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    materials = Path(__file__).resolve().parents[1]
    root = materials / "支撑证据" / "运行20261216"
    errors = []
    manifest = root / "SHA256SUMS.txt"
    names = set()
    for row in manifest.read_text(encoding="utf-8").splitlines():
        digest, name = row.split("  ", 1)
        target = (root / name).resolve()
        if root.resolve() not in target.parents or name in names:
            errors.append("重复或越界路径：" + name)
            continue
        names.add(name)
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            errors.append("证据缺失/摘要不符：" + name)
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p != manifest}
    if names != actual:
        errors.append("运行证据文件集与清单不一致")

    version = materials / "对方版本"
    source = json.loads((version / "V001-source-manifest.json").read_text(encoding="utf-8"))
    archive = version / source["archive"]
    if hashlib.sha256(archive.read_bytes()).hexdigest() != source["archive_sha256"]:
        errors.append("源码压缩包摘要不符")
    expected = {row["path"]: row for row in source["files"]}
    found = set()
    with tarfile.open(archive, "r:xz") as bundle:
        for member in bundle.getmembers():
            if not member.isfile():
                continue
            name = member.name.removeprefix("opponent-V001/")
            data = bundle.extractfile(member).read()
            found.add(name)
            if name not in expected or hashlib.sha256(data).hexdigest() != expected[name]["sha256"]:
                errors.append("归档内容不符：" + name)
    if found != set(expected) or len(found) != 605:
        errors.append("源码文件集非预期 605 项")

    old_root = materials / "支撑证据" / "运行20261212"
    old_manifest = old_root / "已恢复图片SHA256SUMS.txt"
    old_count = 0
    for row in old_manifest.read_text(encoding="utf-8").splitlines():
        digest, name = row.split("  ", 1)
        target = old_root / name
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            errors.append("历史图片摘要不符：" + name)
        old_count += 1
    for folder in (materials, materials.parent / "评分材料"):
        for path in folder.rglob("*.md"):
            raw = path.read_bytes()
            raw.decode("utf-8", errors="strict")
            if raw.startswith(b"\xef\xbb\xbf") or b"\r" in raw:
                errors.append("文档编码/换行错误：" + path.name)
    for error in errors:
        print("FAIL " + error)
    from restore_v002_archive import check_archive
    _, v2_count = check_archive()
    new_root = materials / '支撑证据' / '复测20261227'
    new_names = set()
    for row in (new_root / 'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        digest, name = row.split('  ', 1)
        new_names.add(name)
        target = new_root / name
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            errors.append('修复复测证据摘要不符：' + name)
    actual_new = {p.name for p in new_root.iterdir() if p.is_file() and p.name != 'SHA256SUMS.txt'}
    if new_names != actual_new:
        errors.append('修复复测证据文件集不一致')
    feedback_root = materials / '支撑证据' / '对方修复反馈'
    feedback = json.loads((feedback_root / '来源与范围.json').read_text(encoding='utf-8'))
    if hashlib.sha256((feedback_root / feedback['source_file']).read_bytes()).hexdigest() != feedback['source_sha256']:
        errors.append('对方反馈原件摘要不符')
    print(f'新增修复证据 {len(new_names)} 项、V-002 源码 {v2_count} 项及对方原件已核验。')
    print(f"本轮证据 {len(names)} 项；源码 {len(found)} 项；历史图 {old_count} 项；错误 {len(errors)}")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
