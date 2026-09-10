---
name: pyinstaller-decompile
description: 反编译 PyInstaller 打包的 Python 应用 / .pyc，恢复源码。触发词：反编译、decompile、pyc、PyInstaller、解包 exe、逆向 Python。
---

# PyInstaller 打包应用反编译

把 PyInstaller 打包的 Python 程序（`.exe`）解包、提取字节码、反编译为可读源码，并修复反编译器的常见产物错误。本技能基于一次真实实战整理（「遥感智能处理平台」，PyInstaller 6.x 目录版 + Python 3.10），所有命令均可直接照做。

> 适用范围：**未加密**的 PyInstaller 打包（onedir 目录版 / onefile 单文件版均可尝试）。**PyArmor 混淆过的程序走另一套工具链，本技能不覆盖**（见第 1 步的检测）。

## 0. 本机环境与工具位置（下次直接用）

| 项 | 位置 / 值 |
|---|---|
| conda 环境 | `Decompile`（Python 3.8），解释器 `C:/Users/fanfan/anaconda3/envs/Decompile/python.exe` |
| 已装包 | pyinstaller、xdis、uncompyle6、decompyle3、pefile、capstone、py-spy |
| pycdc / pycdas 可执行文件 | `D:/Personal_project/decompiler/pycdc/` |
| pycdc 源码 | `D:/Personal_project/decompiler/pycdc-master/` |
| 网络 | github.com 不通，pypi.org 可访问（装包走 pip，勿走 git clone） |

配套脚本（本技能自带）：

- `scripts/extract_modules.py` — 解包提取，复用 PyInstaller 自带 `CArchiveReader`
- `scripts/fix_artifacts.py` — 对反编译输出目录做批量机械修复

---

## 1. 目标识别

### 1.1 确认是 PyInstaller 打包

目录版（onedir）结构特征：程序目录里同时存在 `_internal/` 目录、`base_library.zip`、以及一个主 `.exe`。

```bash
ls app_folder/
# 命中：app.exe  +  _internal/  +  base_library.zip  → PyInstaller 目录版
```

exe 内的 CArchive 魔数（exe 开头 8 字节）固定为 `MEI\x0c\x0b\n\x0b\x0e`：

```bash
xxd -l 8 app.exe
# 期望: 4d45 490c 0b0a 0b0e   →  "MEI\014\013\012\013\016"
```

PYZ 归档魔数为 `PYZ\x00`（`50 59 5a 00`），在 exe/归档里搜 `PYZ` 即可定位。

### 1.2 判定 Python 版本（pyc / PYZ 的 pymagic 前 4 字节）

| 版本 | magic 十六进制 |
|---|---|
| 3.8 | `55 0d 0d 0a` |
| 3.9 | `61 0d 0d 0a` |
| 3.10 | `6f 0d 0d 0a` |
| 3.11 | `a7 0d 0d 0a` |

两种读法：`.pyc` 文件读前 4 字节；PYZ 归档读偏移 4~8 字节（`pyz[4:8]`）。提取脚本会自动从 PYZ 读 pymagic 并打印版本，也可手动核对：

```bash
xxd -l 4 -s 0 some_module.pyc
```

### 1.3 检测是否被 PyArmor 混淆（关键分叉）

在 exe 或整个解包目录里搜这些字符串：

```bash
grep -ao -E "_pytransform|pyarmor|PYARMOR" app.exe | head
grep -rl "pyarmor" _internal/ 2>/dev/null | head
```

- **未命中** → 标准 PyInstaller，直接用本技能解包反编译。
- **命中** → 程序被 PyArmor 混淆，需 PyArmor 专用还原工具链（`pyarmor-webui` / 脱壳脚本等），**本技能不覆盖**，到此停止。

---

## 2. 解包提取（复用 CArchiveReader，不重写归档解析）

直接用 PyInstaller 自带的 `CArchiveReader` 读归档，**不要自己手写 CArchive/PYZ 解析**。前提：环境里装了 `pyinstaller`（`Decompile` 环境已装，版本 6.19.0）。

### 2.1 核心数据结构（实测 PyInstaller 6.x）

- `CArchiveReader(exe).toc` → **dict**：`{名字: (dpos, dlen, ulen, flag, typecode)}`，typecode `'s'` 是脚本、`'m'` 是模块、`'z'` 是 PYZ 归档。
- `arch.extract(名字)` → 返回**已解压的字节**。对 `'s'` 入口脚本，返回裸 marshal code 对象字节，直接 `marshal.loads(...)` 得到 `<module>` code 对象。
- PYZ 入口名字固定 `PYZ-00.pyz`（typecode `'z'`），`arch.extract("PYZ-00.pyz")` 拿到整段 bytes。

### 2.2 手动解析 PYZ（因为内置 reader 不单独暴露 PYZ TOC）

```python
import io, marshal, struct, zlib

pyz = arch.extract("PYZ-00.pyz")
assert pyz[:4] == b"PYZ\x00", "PYZ magic mismatch"
pymagic = pyz[4:8]                            # Python 版本判定（见 1.2）
toc_offset = struct.unpack("!i", pyz[8:12])[0]  # 大端 int，TOC 偏移
fp = io.BytesIO(pyz); fp.seek(toc_offset)
toc = marshal.load(fp)     # [(name, (typecode, offset, length)), ...]
# typecode: 0=PYZ_ITEM_MODULE, 1=PYZ_ITEM_PKG；数据都 zlib 压缩的 marshal code
toc_map = {x[0]: x[1] for x in toc}

typecode, off, ln = toc_map["index_calculation"]
raw = zlib.decompress(pyz[off:off+ln])   # 解压
code = marshal.loads(raw)                # 得到 code 对象
```

### 2.3 重建 `.pyc` 头（16 字节）

```
magic(4) + flags(4，全 0) + timestamp(4，全 0) + size(4，全 0)  →  然后拼 marshal 数据
```

即 `HEADER = magic + b"\x00" * 12`，pycdc 按 `magic → flags → timestamp → size` 布局读取，后 12 字节全 0 即可。

### 2.4 关键点：只提取「应用自己的模块」

PYZ 里通常有**几千个第三方库模块**（`numpy`、`PyQt5.QtWidgets`、`osgeo` …），反编译它们没有意义且会拖慢/触发大量报错。只提取应用自己写的模块：

- **入口脚本**：CArchive 里 typecode `'s'` 且名字不以 `pyi_` / `pyimod` / `pyiboot` 开头的条目（运行时 hook 如 `pyi_rth_pkgutil` 也要排除）。
- **应用子模块**：启发式 = PYZ 里「单段名（不含 `.`）」且「不在当前环境已安装模块集合中」的名字。第三方顶层包（`numpy` 等）都装在环境里，会被自动排除；应用模块（如 `index_calculation`）没装，会被保留。

一键执行（脚本见 `scripts/extract_modules.py`）：

```bash
# 提取全部应用模块（启发式）
"C:/Users/fanfan/anaconda3/envs/Decompile/python.exe" scripts/extract_modules.py "path/to/app.exe" -o decompiled_src --all

# 或显式指定模块名（最稳，推荐）
"C:/Users/fanfan/anaconda3/envs/Decompile/python.exe" scripts/extract_modules.py "path/to/app.exe" -o decompiled_src \
    --modules main_app,index_calculation,spectral_unmixing
```

产出：`decompiled_src/` 下一批 `.pyc`（已补好 16 字节头）。

---

## 3. 反编译器选型（按 Python 版本）

| 目标 Python 版本 | 用哪个反编译器 |
|---|---|
| ≤ 3.8 | `uncompyle6` |
| 3.9 | `decompyle3` |
| 3.9 – 3.13 | `pycdc`（Decompyle++，本机已编译好） |

### 3.1 最关键陷阱：pycdc 对 Python 3.10 异常处理操作码未实现

pycdc 的 Python 3.10 异常处理操作码 **`JUMP_IF_NOT_EXC_MATCH`(121)** 和 **`RERAISE`(119)** 只在**反汇编器**（`bytecode.cpp` / pycdas）里实现了，在**反编译器**（`ASTree.cpp`）里**没有**。后果：

- `try/except ... as e` → **崩溃**，报 `std::bad_cast` 或 `Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)` 之类。（210 / 209 是它失步后误读的垃圾值，真实操作码是 121 / 119。）
- 裸 `except:` → 被**错乱**成 `try/finally` + `continue` 的伪代码。
- **无法用 uncompyle6 / decompyle3 补救** —— 它们分别封顶 3.8 / 3.9，读不了 3.10 字节码。

所以：目标程序是 Python 3.10 且代码里有 `try/except` 时，**整模块反编译必然部分失败**，必须配合第 4 步策略。

---

## 4. 应对策略

### 4.1 逐函数反编译隔离

单个坏函数会拖垮整个模块。把单个 code 对象 dump 成裸 marshal 文件，用 `pycdc -c` 反编译单个函数（`-c` 模式读裸 marshal，不需要 `.pyc` 头），坏函数单独处理、不影响其它函数。

先把模块里某个函数 dump 出来（内联脚本）：

```python
# dump_func.py：从已提取 .pyc 里按名字取出单个函数 code 对象，写成裸 marshal 文件
import marshal, sys
with open(sys.argv[1], "rb") as f:
    f.read(16)                 # 跳过 .pyc 头
    module_code = marshal.load(f)

def find(co, name):
    for c in co.co_consts:
        if type(c) is type(co) and c.co_name == name:
            return c
    raise SystemExit(f"function {name!r} not found")

open(sys.argv[3], "wb").write(marshal.dumps(find(module_code, sys.argv[2])))
```

```bash
"C:/Users/fanfan/anaconda3/envs/Decompile/python.exe" dump_func.py decompiled_src/index_calculation.pyc calculate_standard_index f.bin
cd "D:/Personal_project/decompiler/pycdc/"
pycdc.exe -c -v 3.10 "f.bin"   # 输出该函数的反编译源码
```

### 4.2 用 pycdas 生成权威反汇编

```bash
cd "D:/Personal_project/decompiler/pycdc/"
pycdas.exe "decompiled_src/index_calculation.pyc" > index_calculation.pyasm
```

反汇编是**最权威对照**，任何存疑的还原都以它为准。

### 4.3 手工重建 try/except 的边界判定

反汇编里 `SETUP_FINALLY` / `POP_EXCEPT` / `POP_BLOCK` / `RERAISE` 的**先后顺序**能唯一确定 try 体与 except 体的边界：

- `SETUP_FINALLY` 标记 try 体起点；
- `POP_BLOCK` 结束 try 体、`POP_EXCEPT` 结束 except 体；
- `RERAISE` 对应 `raise`（重新抛出）；
- `JUMP_IF_NOT_EXC_MATCH` 对应 `except XXX as e:` 的类型匹配（pycdas 能正确显示，只是 pycdc 反编译不了）。

据此逐行把字节码翻译回 `try: ... except Exception as e: ... else: ... finally: ...`。

---

## 5. 常见反编译工件与修复（症状 → 修复）

| # | 症状 | 修复 |
|---|---|---|
| 1 | `None.` | → `self.`（`-c` 逐函数模式会丢失首参 `self` 名；**整模块反编译不会**出现此问题） |
| 2 | `(lambda .0 = None: [ ... for x in .0 ... ])(ITER)` | → 列表/字典/集合推导 `[ ... for x in ITER ... ]` |
| 3 | `(:, i)`、`[:, :, i]` 写成 `(:, i)` 之类 | → `[:, i]`（numpy 切片，括号误为 `()`） |
| 4 | `[(a:b, c:d)]` | → `[a:b, c:d]`（numpy 多维切片多了括号） |
| 5 | 裸 `:` 行 + 紧随其后的**重复代码块** | 是**丢失的 `except` / `else` 关键字**：删掉重复块，补回 `except Exception as e:` 或 `else:` |
| 6 | `**('name',)` / `func(a, b, **('k1','k2'))` | pycdc 对关键字参数的渲染，还原成 `name=value` |
| 7 | `if A or B` 里 `or` / `and` / `not` 颠倒 | 对照反汇编的 `POP_JUMP_IF_FALSE` / `TRUE` 分支判断真值逻辑 |
| 8 | `return None` 缩进错位（跑进 if/for 里） | 对照反汇编的 `RETURN_VALUE` 位置 |
| 9 | `None(...)`（如 `None.warning(...)`、`None((lambda ...))`） | 丢失的**全局名调用**（真实是 `QMessageBox.warning(...)`、`btn.clicked.connect(...)` 等），对照反汇编 `[Names]` 表找回 |

**机械可修**的是 1–4 号，已做成批量脚本（见第 9 步 / `scripts/fix_artifacts.py`）；5–9 号必须人工对照反汇编处理（其中 9 号尤其隐蔽：`None` 同时被 pycdc 当作「丢失的名字」占位，需要 `[Names]` 表逐个找回真实名）。

---

## 6. CALL_FUNCTION_KW 语义（手工重建必懂）

字节码 `CALL_FUNCTION_KW n`：`n` = 实参总数（位置参数 + 关键字参数**值**之和）。

- 关键字名 tuple（在 `[Constants]` 里）绑定到「**最后 len(names) 个值**」作为关键字参数，其余前面的值作为位置参数。
- 例：`CALL_FUNCTION_KW 3` + 名字 `('index','encoding')` + 值 `[path, False, 'utf-8']`
  → `func(path, index=False, encoding='utf-8')`

即：总 3 个值，后 2 个值 `False`、`'utf-8'` 依次对应关键字名 `index`、`encoding`，最前面的 `path` 是位置参数。

---

## 7. 验证（必须全量跑）

所有反编译出的 `.py` 都要过语法校验：

```bash
"C:/Users/fanfan/anaconda3/envs/Decompile/python.exe" -c "import ast,glob,sys; [ast.parse(open(f,encoding='utf-8').read()) for f in glob.glob(sys.argv[1]+'/*.py')]; print('all OK')" decompiled_src
```

只要有一处 `try/except` 没修对、一处缩进错位，`ast.parse` 就会报错，逐个修到全绿为止。

---

## 8. 完整流程速查

```bash
# 1) 识别（第 1 步）
ls app_folder/                                   # 找 _internal/ 目录
xxd -l 8 app.exe                                 # 看 CArchive 魔数 MEI...
grep -ao -E "_pytransform|pyarmor|PYARMOR" app.exe | head   # PyArmor 检测

# 2) 提取（第 2 步）
"C:/Users/fanfan/anaconda3/envs/Decompile/python.exe" scripts/extract_modules.py app.exe -o decompiled_src --all

# 3) 反编译（第 3-4 步）
cd "D:/Personal_project/decompiler/pycdc/"
pycdc.exe -v 3.10 "../decompiled_src/main_app.pyc" > main_app.py        # 整模块
pycdas.exe "../decompiled_src/main_app.pyc" > main_app.pyasm            # 权威反汇编
# 含 try/except 的 3.10 模块 → 逐函数 -c 反编译 + 手工重建（第 4 步）

# 4) 机械修复（第 5 步 1-4 号）
"C:/Users/fanfan/anaconda3/envs/Decompile/python.exe" scripts/fix_artifacts.py decompiled_src --dry-run   # 先预览
"C:/Users/fanfan/anaconda3/envs/Decompile/python.exe" scripts/fix_artifacts.py decompiled_src             # 再落盘

# 5) 验证（第 7 步）
"C:/Users/fanfan/anaconda3/envs/Decompile/python.exe" -c "import ast,glob,sys; [ast.parse(open(f,encoding='utf-8').read()) for f in glob.glob(sys.argv[1]+'/*.py')]; print('all OK')" decompiled_src
```

## 9. 脚本说明

### `scripts/extract_modules.py`

```
python extract_modules.py <exe> [-o OUTDIR] [--modules a,b,c | --all] [--magic 6f0d0d0a] [--entry name]
```

- 复用 `PyInstaller.archive.readers.CArchiveReader`（不重写归档解析）。
- 自动从 PYZ 读 pymagic 判定 Python 版本（也可 `--magic` 手动指定，格式 `6f0d0d0a`）。
- `--modules` 显式指定要提取的模块名（最稳，推荐）；`--all` 用启发式提取「单段名且不在环境已安装集合」的应用模块。
- 自动定位入口脚本（CArchive 中 typecode `'s'` 且非 `pyi_*` 的条目），无需手动指定入口名。
- 产出 `.pyc`（16 字节头 + marshal payload）。

### `scripts/fix_artifacts.py`

```
python fix_artifacts.py <dir> [--dry-run] [--suffix .py] [--no-fix none|lambda|slice-paren|slice-bracket]
```

对目录下所有 `.py` 批量应用四类机械修复：`None.`→`self.`、lambda 推导还原、numpy 切片括号 `(: ...)`→`[: ...]`、多维切片 `[(a:b)]`→`[a:b]`。`--dry-run` 只打印差异不写盘；每次修复打印命中次数，方便人工复核。
