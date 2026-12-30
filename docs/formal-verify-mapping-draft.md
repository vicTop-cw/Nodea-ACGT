# 形式化验证语法 → NIR-A 指令映射草案

> **版本**：v0.2（2026-12-29 · owner 四条裁定全按建议采纳，Omega 对齐先行）
> **真源**：`Nodea/SYNTAX/SYNTAX.md` §14 契约符号 / §15 效应符号 / §16 量标注与量词 / §17 判定与标识
> **对照**：`docs/NIR-A指令集详表.md`（54 操作码快照）；0x00-0x3F 槽位占用实测后空闲槽为
> 0x0E / 0x0F / 0x1C-0x1F / 0x29-0x2F / **0x3E**。
> **设计决策**：6-bit 操作码空间已用满 54/64，为保 UNIFIED_SPEC 冻结帧格式，
> **验证族走 0x3E 扩展位 + 8-bit 子码**（Nodea 自身字节码后端 EXT_* sub-code 先例，CHANGELOG T0r89），
> 子码空间 256 条，本期占 13 条。

## 1. 契约符号映射（SYNTAX §14）

| 语法符号 | 名称 | NIR-A 指令 | 子码 | 语义（执行侧） |
|---|---|---|---|---|
| `⊢` | contract_pre | `0x3E ASSERT_PRE` | 0x01 | 求值前置谓词；假 ⇒ 判定记 `$violated`，证据入链 |
| `⊨` | contract_post | `0x3E ENSURE_POST` | 0x02 | 后置谓词在作用域退出点求值；假 ⇒ `$violated` |
| `⊭` | contract_neg | `0x3E REFUTE` | 0x03 | 断言结论不成立；求值为真 ⇒ `$violated` |
| `⊩` | contract_fact | `0x3E ESTABLISH` | 0x04 | 登记已立事实（进事实池，供后续契约引用） |

## 2. 量词与量标注映射（SYNTAX §16）

| 语法符号 | 名称 | NIR-A 指令 | 子码 | 语义（执行侧） |
|---|---|---|---|---|
| `∀` | quant_forall | `0x3E FORALL` | 0x05 | 遍历域全量求值；首个反例即停并记 `$violated` |
| `∃` | quant_exists | `0x3E EXISTS` | 0x06 | 存在性搜索；首个 witness 即停并记 `$proved` |
| `-` | quant_erased | `0x3E QUANT_ANNOT` | 0x07 | 量标注入节点元数据（擦除量：运行时零开销） |
| `+` | quant_reusable | `0x3E QUANT_ANNOT` | 0x07 | 同上（可用量：复用性进 coverage 口径） |

## 3. 判定与标识映射（SYNTAX §17）

| 语法符号 | 名称 | NIR-A 指令 | 子码 | 语义（执行侧） |
|---|---|---|---|---|
| `$proved` | verdict_proved | `0x3E VERDICT` | 0x08 | 写判定记录（操作数携带义务 id）|
| `$bounded` | verdict_bounded | `0x3E VERDICT` | 0x08 | 同上（kind=bounded，配预算槽）|
| `$sampled` | verdict_sampled | `0x3E VERDICT` | 0x08 | 同上（kind=sampled）|
| `$violated` | verdict_violated | `0x3E VERDICT` | 0x08 | 同上（kind=violated，携带反例 witness）|
| `$unknown` | verdict_unknown | `0x3E VERDICT` | 0x08 | 同上（kind=unknown）|
| `$<hex16>` | stable_id | `0x3E STABLE_ID` | 0x09 | 结构哈希前 64 bit 入帧主块（判定回查锚点）|
| （预算耗尽） | — | `0x3E BUDGET` | 0x0A | 预算/深度/状态数计量；耗尽 ⇒ 判定降级 `$bounded` |
| （抽样决策） | — | `0x3E SAMPLE` | 0x0B | 抽样策略执行（种子入证据链）|

## 4. 效应符号映射（SYNTAX §15）——零新增指令

效应符号**不新增指令**：效应面已由既有 0x30-0x35 族承载
（`FORK_EFFECT`/`AWAIT_EFFECT`/`FAIL`/`CHECKPOINT`/`REVERT`/`COMPENSATE`）。
效应**标注**（`↯ ⇌ ⧗ ⊞`）是编译期元数据，进节点标签位/元数据帧，
运行时由确定性验证器（UNIFIED_SPEC §10）核对「声明的效应 ⊑ 实际发生的效应」。

## 5. 槽位账目

| 槽位 | 状态 |
|---|---|
| 0x3E | **本草案启用**：VERIFY 扩展位（子码 0x01-0x0B，占 11 条）|
| 0x0E / 0x0F / 0x1C-0x1F / 0x29-0x2F | 保留（后续增量）|

## 6. 待定项裁定（2026-12-29 owner：四条全按建议采纳）

| # | 待定项 | 裁定 |
|---|---|---|
| 1 | VERIFY 子码帧布局 | **子码放主块高 8 bit**，复用既有 Frame 1 承载操作数 |
| 2 | `$violated` 反例 witness 传递 | **证据帧跟随**——witness 不走寄存器槽，随判定记录进证据链 |
| 3 | `∀`/`∃` 遍历域形式 | **节点集/谓词筛选**双形式（对表 §16 语法示例后定稿）|
| 4 | 判定记录持久化形态 | **对齐 moon-acceptance to_omega_json 语料**（omega-corpus/v0.1）——判定即 Omega 证据 |

## 7. Omega 对齐：VERDICT 记录 ↔ omega-corpus/v0.1 字段对表

moon-acceptance `to_omega_json` 语料格式实测自 `report/report.mbt:382`（schema=omega-corpus/v0.1）。
NIR-A 判定记录（VERDICT sub=0x08 + STABLE_ID）落盘即按此语料对齐——**解释器产出 = Omega 可直接导入的证据**：

| NIR-A 判定记录字段 | omega-corpus 字段 | 映射规则 |
|---|---|---|
| 义务 id（操作数） | `assertions[].criterion_id` | 直传 |
| 判定 kind（proved/violated/…） | `assertions[].status` | proved→`pass`；violated→`fail`；bounded/sampled/unknown→`skip`（severity 区分）|
| 判定 kind | `assertions[].severity` | violated→`blocker`；bounded→`major`；sampled/unknown→`minor` |
| `$<hex16>` stable_id | `assertions[].evidence_id` | 结构哈希前 64 bit 即证据锚点 |
| witness（反例） | `assertions[].reason` | 证据帧跟随文本化 |
| 契约名（模块 ∇ 上下文） | `trace.contract` / 顶层 `contract` | 直传 |
| — | `assertions[].kind` | 判据类型标注（command/file/…；验证类 = 新增 `formal`）|
| summary 计数 | `summary.passed/failed/...` | VERDICT 执行统计直通 |
| BUDGET/SAMPLE 计量 | `coverage.judged/total` | 预算与抽样口径进 coverage 扩展位 |

**闭环意义**：Nodea 程序的形式化验证判定 → NIR-A 解释器执行 → omega-corpus 语料落盘 →
fist-mbt `omega_spec_create` 可导入 → moon-acceptance 可回查——四项目生态全链贯通，
这条链本身就是参赛的集成演示主线。
