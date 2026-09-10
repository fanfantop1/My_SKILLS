# -*- coding: utf-8 -*-
"""批量修复 pycdc 反编译产物的「机械可修」工件。

对目录下所有 .py 应用四类正则修复（对应 SKILL.md 第 5 点中 1-4 号工件）：

  1. none-dot       None.          -> self.          （-c 逐函数模式丢失首参 self 名）
  2. lambda-comp    (lambda .0 = None: [..for x in .0..])(ITER)  -> 列表/字典/集合推导
  3. slice-paren    (:, i)         -> [:, i]         （numpy 切片括号误为 ()）
  4. slice-bracket  [(a:b, c:d)]   -> [a:b, c:d]     （numpy 多维切片多了括号）

用法：
    python fix_artifacts.py <dir> [--dry-run] [--suffix .py] [--no-fix none-dot ...]

注意：仅覆盖「机械可修」的工件；丢失的 except/else、**('name',)、逻辑颠倒、
return None 缩进错位、None(...) 全局名丢失等必须人工对照反汇编修复（见 SKILL.md）。
"""
import argparse
import difflib
import glob
import os
import re
import sys

# ---------------------------------------------------------------------------
# 四类修复
# ---------------------------------------------------------------------------

# 1) None. -> self.
#    仅当 None 后面紧跟 . 时才替换（None 本身无属性，合法 Python 里不存在 None.xxx，
#    所以安全；而 `= None` / `is None` / `return None` 都不会被误伤）。
NONE_DOT_RE = re.compile(r"\bNone\.")

# 2) lambda 推导还原：(lambda .0 = None: <comprehension>)(ITER)
#    只匹配 body 以 [ 或 { 开头的列表/字典/集合推导（生成器推导 (..) 极少见，留给人工）。
#    非贪婪匹配到第一个 ] / }，ITER 不允许含括号（复杂迭代器请人工核对）。
LAMBDA_COMP_RE = re.compile(
    r"\(lambda\s+\.0\s*=\s*None\s*:\s*(?P<body>[\[\{].*?[\]\}])\s*\)\s*\(\s*(?P<iter>[^()]*)\s*\)",
    re.DOTALL,
)

# 3) numpy 切片括号误为 ()：( : ... ) -> [ : ... ]
#    仅匹配以 : 开头（可带前导空白）的括号内容，避免误伤 (lambda x: ...)。
SLICE_PAREN_RE = re.compile(r"\((\s*:[^()]*)\)")

# 4) numpy 多维切片多了括号：[(a:b, c:d)] -> [a:b, c:d]
SLICE_BRACKET_RE = re.compile(r"\[\(([^\[\]]*:[^\[\]]*)\)\]")


def _lambda_repl(m):
    return m.group("body").replace(".0", m.group("iter"))


FIXES = [
    ("none-dot", NONE_DOT_RE, "self."),
    ("lambda-comp", LAMBDA_COMP_RE, _lambda_repl),
    ("slice-bracket", SLICE_BRACKET_RE, r"[\1]"),
    ("slice-paren", SLICE_PAREN_RE, r"[\1]"),
]

# ---------------------------------------------------------------------------


def apply_fixes(text, enabled):
    """对一段源码文本依次应用启用的修复，返回 (新文本, {fix_name: 命中次数})。"""
    counts = {}
    for name, pattern, repl in FIXES:
        if name not in enabled:
            continue
        new_text, n = pattern.subn(repl, text)
        counts[name] = n
        text = new_text
    return text, counts


def iter_py_files(directory, suffix):
    pattern = os.path.join(directory, "*" + suffix)
    return sorted(glob.glob(pattern))


def main(argv=None):
    ap = argparse.ArgumentParser(description="批量修复 pycdc 反编译产物工件")
    ap.add_argument("dir", help="反编译输出目录")
    ap.add_argument("--dry-run", action="store_true", help="只打印差异，不写盘")
    ap.add_argument("--suffix", default=".py", help="要处理的文件后缀（默认 .py）")
    ap.add_argument(
        "--no-fix",
        nargs="*",
        default=[],
        choices=[n for n, _, _ in FIXES],
        help="跳过的修复（键名：%s）" % ", ".join(n for n, _, _ in FIXES),
    )
    args = ap.parse_args(argv)

    enabled = [name for name, _, _ in FIXES if name not in args.no_fix]
    files = iter_py_files(args.dir, args.suffix)
    if not files:
        print(f"[warn] 未在 {args.dir} 找到 *{args.suffix} 文件")
        return 1

    total = {name: 0 for name in enabled}
    changed_files = 0
    for path in files:
        with open(path, encoding="utf-8") as f:
            original = f.read()
        new_text, counts = apply_fixes(original, enabled)
        hits = sum(counts.values())
        if hits == 0:
            continue
        for name, n in counts.items():
            total[name] += n
        changed_files += 1
        print(f"[fix] {os.path.basename(path)} 命中 {hits} 处 { {k: v for k, v in counts.items() if v} }")
        if args.dry_run:
            diff = difflib.unified_diff(
                original.splitlines(),
                new_text.splitlines(),
                fromfile=path,
                tofile=path + " (fixed)",
                lineterm="",
            )
            for line in diff:
                print("      " + line)
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new_text)

    print("\n汇总（按修复类型）：")
    for name, n in total.items():
        print(f"  {name:14s} {n} 处")
    print(f"共修改 {changed_files} 个文件" + ("（--dry-run 预览，未落盘）" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
