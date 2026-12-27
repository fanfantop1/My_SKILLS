# Obsidian 关系图谱归档

## 7.1 Vault 目录结构

建议在 Obsidian Vault 中建：

```text
00_MOC/
10_Papers/
20_Concepts/
30_Methods/
40_Topics/
50_Relations/
90_Templates/
```

- `00_MOC/`：总览笔记、主题地图、方法地图
- `10_Papers/`：每篇论文一篇笔记
- `20_Concepts/`：概念节点，如水头、非均质含水层、定水头边界
- `30_Methods/`：方法节点，如 U-Net、Attention U-Net、FNO、PINN
- `40_Topics/`：主题节点，如代理模型、参数反演、不确定性分析
- `50_Relations/`：可选，用于“关系节点”，让关系类型在图谱中可见
- `90_Templates/`：模板

命名规范：

```text
论文：年份_第一作者_方法_主题.md
概念：概念名.md
方法：方法名.md
主题：主题名.md
MOC：MOC_主题名.md
```

示例：

```text
10_Papers/2022_Taccari_AttentionUNet_Groundwater.md
30_Methods/Attention U-Net.md
30_Methods/U-Net.md
20_Concepts/水力传导系数场.md
40_Topics/代理模型.md
00_MOC/MOC_地下水AI.md
```

---

## 7.2 每篇论文的 Obsidian 笔记模板

每读完一篇论文，AI 输出以下 Markdown，用户直接保存到 `10_Papers/`。

```markdown
---
type: paper
title: "Attention U-Net as a surrogate model for groundwater prediction"
authors: ["Taccari", "Nuttall", "Chen", "Wang", "Minnema", "Jimack"]
year: 2022
venue: "Advances in Water Resources"
status: read
topics: ["[[代理模型]]", "[[地下水前向预测]]"]
methods: ["[[Attention U-Net]]", "[[U-Net]]"]
concepts: ["[[水力传导系数场]]", "[[定水头边界]]", "[[测压水头]]"]
applications: ["[[地下水水头预测]]"]
baselines: ["[[MODFLOW]]"]
---
# 2022_Taccari_AttentionUNet_Groundwater
## 一句话贡献
提出 Attention U-Net 作为二维稳态高度非均质地下水系统的前向代理模型，快速预测整个区域水头场。
## 研究问题
用神经网络近似地下水数值模拟的输入—输出映射，减少重复前向模拟成本。
## 方法类型
前向代理模型 / image-to-image regression。不是参数反演。
## 物理设定
- 稳态
- 二维
- 高度非均质
- 定水头边界/井条件
- 最多 3 口井
## 输入
3 通道：
1. 边界/井处测压水头值
2. 边界/井位置掩膜
3. 水力传导系数场
## 输出
1 通道，64×64 水头场。
## 数据
数值模拟生成；训练/测试约 8:2。
## 网络
Attention U-Net；跳跃连接加 Attention Gate。
## 损失与指标
MSE 损失；RMSE、R²、运行时间。
## 主要结果
比普通 U-Net 收敛更快、精度更高；比数值求解器显著更快。
## 主要局限
固定 64×64 分辨率、二维稳态、最多 3 口井、依赖模拟样本、跨条件泛化未充分验证。
## 关系
- 方法基础：[[2015_Ronneberger_U-Net]] — 普通 U-Net 基线
- 方法来源：[[2018_Oktay_Attention-U-Net]] — Attention Gate
- 数值基线：[[MODFLOW]] — 对比数值求解器
- 主题归属：[[代理模型]]、[[地下水前向预测]]
- 概念关联：[[水力传导系数场]]、[[定水头边界]]、[[测压水头]]
```

（以上为已填写的示例；通用空白模板见 `assets/obsidian-templates/paper.md`。）

---

## 7.3 概念/方法/主题节点模板

### 方法节点

```markdown
---
type: method
name: "Attention U-Net"
category: "代理模型"
---
# Attention U-Net
## 定义
在 U-Net 跳跃连接中加入 Attention Gate 的编码器—解码器网络。
## 作用
抑制不相关区域，突出对目标重要的空间区域。
## 代表论文
- [[2022_Taccari_AttentionUNet_Groundwater]]
- [[2018_Oktay_Attention-U-Net]]
## 相关方法
- [[U-Net]]
- [[FNO]]
- [[DeepONet]]
```

### 概念节点

```markdown
---
type: concept
name: "水力传导系数场"
---
# 水力传导系数场
## 定义
描述含水层空间非均质性的参数场。
## 出现论文
- [[2022_Taccari_AttentionUNet_Groundwater]]
## 相关主题
- [[非均质含水层]]
- [[代理模型]]
```

### 主题/MOC 节点

```markdown
---
type: MOC
topic: "代理模型"
---
# MOC_代理模型
## 核心问题
用低成本模型近似高成本数值模拟。
## 方法谱系
- [[U-Net]]
- [[Attention U-Net]]
- [[FNO]]
- [[DeepONet]]
## 论文
- [[2022_Taccari_AttentionUNet_Groundwater]]
## 待补
- FNO 在地下水中的应用
- DeepONet 与 U-Net 的对比
```

### 主题节点（`40_Topics/`）

主题节点用于把论文归属到主题域并形成主题地图，与 `00_MOC/` 下的 `MOC_主题名.md` 配合使用：

```markdown
---
type: topic
name: "代理模型"
---
# 代理模型
## 核心问题
用低成本模型近似高成本数值模拟。
## 方法谱系
- [[U-Net]]
- [[Attention U-Net]]
- [[FNO]]
- [[DeepONet]]
## 论文
- [[2022_Taccari_AttentionUNet_Groundwater]]
## 待补
- FNO 在地下水中的应用
```

（通用空白模板见 `assets/obsidian-templates/` 下的 `method.md`、`concept.md`、`topic.md`、`moc.md`。）

---

## 7.4 论文关系链接规则

每篇新论文必须至少写以下几类关系：

```markdown
## 关系
- 方法基础：[[旧论文或方法]]
- 对比基线：[[基线方法或论文]]
- 改进/被改进：[[相关论文]]
- 同主题：[[同主题论文]]
- 应用场景：[[应用主题]]
- 数据/求解器来源：[[MODFLOW]] 或 [[数值模拟]]
```

规则：

1. **论文—论文直接链接**：用于“对比、改进、基线、同主题、后续工作”。
2. **论文—方法链接**：用于形成方法聚类。
3. **论文—概念链接**：用于形成概念聚类。
4. **论文—主题链接**：用于形成主题地图。
5. 不要把所有论文都只链接到 MOC，否则图谱会变成“星形毛球”；要直接链接相关论文和方法节点。
6. 只链接有明确关系的对象，不要乱链。

---

## 7.5 关系类型如何在图谱中显示

Obsidian 原生关系图谱的边**不显示关系类型文字**。有两种做法：

### 简单做法：直接论文互链

```markdown
- 对比基线：[[2020_某论文_MODFLOW对比]]
- 方法改进：[[2018_Oktay_Attention-U-Net]]
```

图谱中会显示论文—论文、论文—方法节点之间的连线；关系类型写在正文里。

### 增强做法：关系节点

如果希望图谱中看出“对比/改进/基线”，在 `50_Relations/` 建关系笔记：

```markdown
---
type: relation
relation: "对比基线"
---
# 关系_对比_2022Taccari_vs_MODFLOW
- 论文A：[[2022_Taccari_AttentionUNet_Groundwater]]
- 论文B：[[MODFLOW]]
- 关系：代理模型 vs 数值求解器
```

然后论文笔记中链接该关系节点。图谱会显示：

```text
论文A — 关系节点 — 论文B
```

但关系节点太多会让图谱变乱，建议只对关键关系使用。

（通用空白模板见 `assets/obsidian-templates/relation.md`。）

---

## 7.6 Obsidian Graph 设置建议

在 Obsidian Graph View 中设置：

- **Filters**：
  - 排除模板：`-path:90_Templates`
  - 排除附件：`-path:attachments`
- **Groups**：
  - `path:10_Papers` → 红色
  - `path:20_Concepts` → 蓝色
  - `path:30_Methods` → 绿色
  - `path:40_Topics` → 黄色
  - `path:00_MOC` → 紫色
- **Display**：
  - 打开 arrows，显示链接方向
  - 打开 text fade
  - 调整 link force / repel force，避免毛球
- 建议用 MOC 做总入口，但论文之间要直接互链。

---

## 7.9 调用指令

以后你只需发：

> 用“读论文 Skill”读这篇论文，一次只问一个问题；读完后输出论文卡、理解诊断、知识库增量、当前知识库摘要，并生成 Obsidian 关系图谱归档块。

AI 就按本 Skill 执行（并自动写入 Vault，见 7.10）。

---

## 7.10 自动写入规范（自动归档）

### Vault 根目录

默认：`C:\Users\fanfan\Documents\Obsidian Vault\obsidian`

- 若用户明确指定其他 Vault，或当前工作目录位于某个 Obsidian Vault 内，以该 Vault 根目录为准。
- 首次运行时自动创建目录：`00_MOC/`、`10_Papers/`、`20_Concepts/`、`30_Methods/`、`40_Topics/`、`50_Relations/`、`90_Templates/`。
- 初始化时把 `assets/obsidian-templates/` 下的模板（`paper.md`、`method.md`、`concept.md`、`topic.md`、`moc.md`、`relation.md`）复制到 `90_Templates/`；已存在的同名文件不覆盖。

### 文件映射

- 论文笔记 → `10_Papers/{年份}_{第一作者}_{方法}_{主题}.md`
- 方法节点 → `30_Methods/{方法名}.md`
- 概念节点 → `20_Concepts/{概念名}.md`
- 主题节点 → `40_Topics/{主题名}.md`
- 主题 MOC → `00_MOC/MOC_{主题名}.md`
- 关系节点（可选，仅关键关系）→ `50_Relations/关系_{关系类型}_{论文A简称}_vs_{论文B简称}.md`
- 当前知识库 → `knowledge_base.md`（Vault 根目录）

### 每篇论文写入范围

1. **论文笔记**：1 篇，必须写全 7.2 模板全部字段与 7.4 六类关系。文件名中方法与主题用简短英文标识（如 `2022_Taccari_AttentionUNet_Groundwater`）；非法字符 `\ / : * ? " < > |` 替换为 `-`。
2. **方法节点**：论文的核心方法、关键模块与对比基线（含数值求解器，如 MODFLOW）。不存在则按 7.3 方法节点模板新建；已存在则补充“代表论文”链接和“相关方法”链接。
3. **概念节点**：论文的关键物理/数据/评价概念（如输入输出场、边界条件、水头、非均质性）。不存在则按 7.3 概念节点模板新建；已存在则补充“出现论文”和“相关主题”链接。
4. **主题节点**（`40_Topics/`）：论文所属主题域，按 7.3 主题节点模板新建/更新。
5. **主题 MOC**（`00_MOC/`）：按 7.3 主题/MOC 节点模板创建/更新论文主要主题域的 MOC；已存在则补充“方法谱系”“论文”“待补”。
6. **关系节点**（`50_Relations/`）：默认不建；仅对关键关系（如主要对比基线、直接改进来源）按 7.5 建，每篇通常不超过 2 个，并在论文笔记“关系”中链接该关系节点。非关键关系用正文直接互链即可。
7. **`knowledge_base.md`**：每次必写，结构见下。

### 链接完整性

所有 `[[...]]` 链接的目标节点都应存在：论文笔记中链接到的方法、概念、主题、基线、相关论文节点，若不存在，应在同一轮写入中创建对应节点，避免图谱出现悬空链接。

### 新建 vs 更新规则

1. 写入前先检查目标文件是否存在。
2. 不存在：用 Write 新建，内容按对应模板。
3. 已存在：先 Read 再**合并式更新**：
   - YAML frontmatter：补充缺失字段；向列表追加新链接并去重；不删除已有链接；
   - 正文：只在对应小节追加新条目或链接，不覆盖用户手写内容；
   - 同一论文再次归档时，只更新由本 Skill 生成的小节（一句话贡献、研究问题等），保留用户额外添加的内容。
4. 链接去重：同一 `[[目标]]` 不重复写。
5. 不得直接覆盖未经读取的已有文件。

### `knowledge_base.md` 结构

```markdown
# 当前知识库摘要（截至 [日期/论文]）
（D 块全部内容，含 7.8 的 Obsidian 节点统计 / 论文关系图核心路径 / 图谱缺口）

---

# 知识库增量更新记录

## [日期] [论文简称]
（C 块全部内容）
```

- 每次读完后：`# 当前知识库摘要` 部分**整段替换为最新摘要**；
- `# 知识库增量更新记录` 部分**只追加**本次 C 块（`## [日期] [论文简称]` + C 内容），不删除历史记录；
- 下次调用在阶段 0 读取该文件，即可恢复知识库状态与图谱统计。

### 写入后汇报

对话中输出 A—G 后，在 F 块末尾列出实际写入/更新的文件（完整路径）与新建节点，确保与 G 块一致。
