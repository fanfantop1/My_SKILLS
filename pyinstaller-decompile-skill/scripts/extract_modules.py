# -*- coding: utf-8 -*-
"""从 PyInstaller 打包的 Python 应用中提取「应用自己的模块」为 .pyc 文件。

通用化的解包提取脚本，复用 PyInstaller 自带的 CArchiveReader 解析归档
（不重写归档解析），提取入口脚本 + PYZ 中的目标模块，补齐 16 字节 .pyc 头后写出。

运行方式（需含 PyInstaller 的 Python 环境，本机为 conda 环境 ``Decompile``）：
    python extract_modules.py <exe> [-o OUTDIR] [--modules a,b,c | --all] [--magic 6f0d0d0a] [--entry name]

示例：
    # 显式指定模块（最稳，推荐）
    python extract_modules.py app.exe -o src --modules main_app,index_calculation,spectral_unmixing

    # 启发式：提取全部「非第三方」应用模块
    python extract_modules.py app.exe -o src --all

要点（实测 PyInstaller 6.x）：
- ``CArchiveReader(exe).toc`` 是 dict: {name: (dpos, dlen, ulen, flag, typecode)}
  typecode: 's'=脚本, 'm'=模块, 'z'=PYZ 归档。
- ``arch.extract(name)`` 返回已解压字节；对 's' 入口脚本是裸 marshal code 对象，
  ``marshal.loads(...)`` 即得 ``<module>`` code 对象。
- PYZ 入口名固定 ``PYZ-00.pyz``；其 TOC 是 ``[(name, (typecode, offset, length)), ...]``，
  typecode 0=模块 / 1=包，数据均为 zlib 压缩的 marshal code。
"""
import argparse
import io
import marshal
import os
import struct
import sys
import zlib

from PyInstaller.archive.readers import CArchiveReader

# Python 版本 <-> pyc/PYZ magic（前 4 字节）
MAGIC_BY_VERSION = {
    (3, 8): bytes.fromhex("550d0d0a"),
    (3, 9): bytes.fromhex("610d0d0a"),
    (3, 10): bytes.fromhex("6f0d0d0a"),
    (3, 11): bytes.fromhex("a70d0d0a"),
}
VERSION_BY_MAGIC = {v.hex(): k for k, v in MAGIC_BY_VERSION.items()}

PYZ_ITEM_MODULE = 0
PYZ_ITEM_PKG = 1

# PyInstaller 运行时/引导模块前缀，一律排除（它们不是应用代码）
PYI_PREFIXES = ("pyi_", "pyimod", "pyiboot")


def build_known_top_level():
    """收集当前环境已安装/内建的顶层模块名，用于启发式排除第三方库。

    启发式依据：应用自己的模块没被 pip 安装、也不会出现在内建/标准库集合里；
    而 numpy/PyQt5/osgeo 这类第三方顶层包都在环境里。因此
    「单段名(不含 .) 且 不在 known 集合」≈ 应用模块。
    """
    known = set()
    try:
        import pkgutil
        known.update(m.name for m in pkgutil.iter_modules())
    except Exception:
        pass
    try:  # Python 3.10+
        known.update(sys.stdlib_module_names)
    except AttributeError:
        pass
    known.update(sys.builtin_module_names)
    return known


def looks_like_app_module(name, known):
    """启发式判断 PYZ 中的名字是否为应用模块。"""
    if name.startswith(PYI_PREFIXES):
        return False
    # 应用模块通常是顶层单段名；带点的多是第三方包内部模块
    if "." in name:
        return False
    return name not in known


def find_entry_scripts(arch):
    """在 CArchive TOC 中定位入口脚本（typecode 's' 且非 pyi_* 引导/hook）。"""
    names = []
    toc = getattr(arch, "toc", {})
    for name, entry in toc.items():
        typecode = entry[4] if isinstance(entry, (tuple, list)) else None
        if typecode == "s" and not name.startswith(PYI_PREFIXES):
            names.append(name)
    return names


def find_pyz_name(arch):
    """在 CArchive TOC 中定位 PYZ 归档条目名（typecode 'z'，通常是 PYZ-00.pyz）。"""
    toc = getattr(arch, "toc", {})
    for name, entry in toc.items():
        typecode = entry[4] if isinstance(entry, (tuple, list)) else None
        if typecode == "z":
            return name
    return "PYZ-00.pyz"


def write_pyc(name, code, out_dir, magic):
    """code: marshal 可序列化的 code 对象；补齐 16 字节头后写为 <name>.pyc"""
    header = magic + b"\x00" * 12  # flags(4) + timestamp(4) + size(4) 全 0
    payload = marshal.dumps(code)
    path = os.path.join(out_dir, name + ".pyc")
    with open(path, "wb") as f:
        f.write(header + payload)
    return path, len(payload)


def main(argv=None):
    ap = argparse.ArgumentParser(description="PyInstaller 应用模块提取（复用 CArchiveReader）")
    ap.add_argument("exe", help="PyInstaller 打包的可执行文件路径")
    ap.add_argument("-o", "--outdir", default="decompiled_src", help="输出目录（默认 decompiled_src）")
    ap.add_argument("--modules", help="逗号分隔的模块名列表；不填则配合 --all 使用启发式")
    ap.add_argument("--all", action="store_true", help="启发式提取全部「非第三方」应用模块")
    ap.add_argument("--magic", help="pyc magic 十六进制（如 6f0d0d0a），缺省自动从 PYZ pymagic 读取")
    ap.add_argument("--entry", help="显式指定入口脚本名（缺省自动定位 CArchive 中非 pyi_* 的 's' 条目）")
    args = ap.parse_args(argv)

    os.makedirs(args.outdir, exist_ok=True)
    arch = CArchiveReader(args.exe)

    # 1) 读取 PYZ，确定 magic 与 PYZ TOC
    pyz_name = find_pyz_name(arch)
    pyz = arch.extract(pyz_name)
    if pyz[:4] != b"PYZ\x00":
        raise SystemExit(f"未找到 PYZ 归档（{pyz_name} 前 4 字节 {pyz[:4]!r} != b'PYZ\\x00'）")
    pymagic = pyz[4:8]
    magic = bytes.fromhex(args.magic) if args.magic else pymagic
    version = VERSION_BY_MAGIC.get(magic.hex())
    print(f"[info] PYZ pymagic = {pymagic.hex()}  ->  Python {version if version else '?'}")

    toc_offset = struct.unpack("!i", pyz[8:12])[0]
    fp = io.BytesIO(pyz)
    fp.seek(toc_offset)
    pyz_toc = marshal.load(fp)  # [(name, (typecode, offset, length)), ...]
    pyz_map = {x[0]: x[1] for x in pyz_toc}
    print(f"[info] PYZ 共 {len(pyz_map)} 个模块")

    # 2) 确定要提取的模块名集合
    entry_scripts = args.entry.split(",") if args.entry else find_entry_scripts(arch)

    if args.modules:
        targets = [m.strip() for m in args.modules.split(",") if m.strip()]
    elif args.all:
        known = build_known_top_level()
        targets = [n for n in pyz_map if looks_like_app_module(n, known)]
        targets.sort()
        print(f"[info] 启发式命中 {len(targets)} 个候选应用模块：")
        for t in targets:
            print("        " + t)
    else:
        raise SystemExit("请用 --modules 指定模块名，或加 --all 用启发式提取")

    written = []

    # 3) 入口脚本（CArchive 中 typecode 's'）
    for name in entry_scripts:
        if name not in targets and args.modules:
            continue  # 显式指定模块时，仅提取列表内的入口
        try:
            code = marshal.loads(arch.extract(name))
        except Exception as e:
            print(f"[SKIP] 入口 {name} 读取失败：{e}")
            continue
        path, size = write_pyc(name, code, args.outdir, magic)
        written.append(name)
        print(f"[entry] {name:38s} {size:6d} bytes  (CArchive)")

    # 4) PYZ 中的目标模块
    for name in targets:
        if name in entry_scripts:
            continue  # 已作为入口提取
        if name not in pyz_map:
            print(f"[MISS] {name} 未在 PYZ 中找到")
            continue
        typecode, off, ln = pyz_map[name]
        raw = pyz[off : off + ln]
        try:
            raw = zlib.decompress(raw)  # 标准情况：zlib 压缩的 marshal code
        except zlib.error:
            pass  # 个别条目未压缩，直接用原字节
        try:
            code = marshal.loads(raw)
        except Exception as e:
            print(f"[SKIP] {name} 不是 code 对象（typecode={typecode}）：{e}")
            continue
        path, size = write_pyc(name, code, args.outdir, magic)
        written.append(name)
        kind = "PKG" if typecode == PYZ_ITEM_PKG else "MOD"
        print(f"[pyz ] {name:38s} {size:6d} bytes  (PYZ {kind})")

    print(f"\n完成：共写出 {len(written)} 个 .pyc 到 {os.path.abspath(args.outdir)}")


if __name__ == "__main__":
    main()
