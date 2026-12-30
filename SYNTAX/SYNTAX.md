# Nodea-IR (NIR-A) 文本语法规范

> **版本**：v0.1（2026-12-29 · owner 裁定：语法形态选 **LLVM-IR 风格文本**）
> **层级定位**：Nodea 符号语法（`Nodea/SYNTAX`，人类书写层）→ **NIR-A 文本（本 spec，IR 层）** → 72-bit 二进制帧（执行层）
> **为什么是 LLVM-IR 风格**：IR 是汇编层产物，mnemonic + 操作数 + 标签/段是编译器生态的通用形态——
> 指令集本就有助记符（ATTACH/FORK_EFFECT/…），文本形态与之零阻抗；YAML/JSON 是配置格式不是 IR 形态
> （JSON 仅作工具间交换序列化，对齐 omega-corpus/v0.1，见 §7）。
> **真源绑定**：语义真源 = `docs/NIR-A指令集详表.md`（54 操作码快照）+ `docs/formal-verify-mapping-draft.md`（0x3E 验证族）。

## 1. 文件形态与词法

- 扩展名 **`.nir`**，UTF-8，无 BOM。
- 注释 `;` 起至行尾（LLVM 惯例）。
- 标识符：局部 `%name` / `%<hex16>`，全局 `@name`，标签 `label:` 形式。
- 一符一义（铁律⑨）在 IR 层表现为：**一个助记符只对应一个操作码**，别名禁止。

## 2. 顶层结构（三大段）

```text
@<module-name> {                    ; 模块声明（0x36 MODULE）
  data  { ... }                     ; 数据段：值节点（0x01-0x0F 族）
  code  { ... }                     ; 代码段：指令节点（0x10-0x3F 族）
  meta  { ... }                     ; 元数据段：效应标注/量标注/stable_id
}
```

段序固定 data → code → meta；段可省略（省 data 的纯计算模块、省 meta 的非验证模块）。

## 3. 数据段：值节点

文本形态 = 助记符 + 字面量，编译器负责填帧（帧数/主块布局按指令集详表 §2 值节点枚举）：

```text
data {
  %answer   = const.i64   42            ; 整数（1 帧）
  %pi       = const.f64   3.14159       ; 浮点
  %msg      = const.str   "洪水即执行"   ; 字符串（多帧续体）
  %table    = pair(%msg, %answer)       ; 复合（指针描述符）
  %frozen   = freeze(%table)            ; §21 节点特征：冻结
}
```

## 4. 代码段：指令与控制流

控制流**无关键字**——标签 + 符号跳转（对齐铁律①，语法侧控制流全符号）：

```text
code {
entry:
  %deps   = dependencies(%N)          ; 0x38 CALL_GRAPH
  %v0     = attach(%head, %deps)      ; 0x39 ATTACH
  fork_effect io { read_config }      ; 0x30 FORK_EFFECT（⇢ 外部效应）
  cmp     %v0, %expect
  br.eq   %ok, %fail                  ; 0x1x 控制流族（条件分支）
ok:
  checkpoint                          ; 0x33 CHECKPOINT
  ret     %v0
fail:
  fail    "mismatch"                  ; 0x32 FAIL（错误即值 ⊥）
}
```

- `%v = mnemonic operands` 赋值形态对应「节点求值结果入槽」；
- `br`/`ret`/`panic` 全部走助记符（控制流族 0x10-0x1F），不引入 `if`/`while` 文本；
- `;` 后允许语义注记（物化状态 σ(N)、rc 对偶说明），不进帧。

## 5. 验证族：0x3E VERIFY 扩展语法（映射草案 v0.2 落地）

子码放主块高 8 bit（裁定①），文本侧用专属助记符族，前缀 `v.`：

```text
meta  { effect: ⇯io ⧗time  quant: ∀(nodes) +reusable  id: $a3f1...c9 }

code {
  v.assert_pre    ⊢ %deps.len > 0          ; 0x3E.01 前置条件
  v.establish     ⊩ sorted(%deps)          ; 0x3E.04 已立事实
  v.forall        ∀ d ∈ %deps: ready(d)    ; 0x3E.05 全称
  v.exists        ∃ w ∈ %graph: cycle(w)   ; 0x3E.06 存在（witness → 证据帧）
  v.verdict       $proved  %obligation_1   ; 0x3E.08 判定记录
  v.verdict       $bounded %obligation_2   ;   （预算耗尽降级，BUDGET 计量）
  v.stable_id     $<hex16> %obligation_1   ; 0x3E.09 结构哈希锚点
}
```

- 判定记录落盘即 omega-corpus/v0.1 语料（裁定④）：`criterion_id = 义务 id`、
  `status = proved→pass / violated→fail / bounded,sampled,unknown→skip`、
  `severity = violated→blocker / bounded→major / 其余 minor`、`evidence_id = stable_id`；
- 反例 witness 走**证据帧跟随**（裁定②），文本形态为 verdict 行下的缩进 `witness:` 块；
- `∀`/`∃` 域 = 节点集或谓词筛选（裁定③）。

## 6. rc 对偶文本侧

对偶指令同行列出对偶助记符增强可读（不进帧）：`attach ↔ detach`、
`checkpoint ↔ revert`、`fork_effect ↔ compensate`——以 `;⇄` 注记。

## 7. 交换序列化（非书写形态）

工具间（解释器 ↔ fist-mbt omega_spec_create ↔ moon-acceptance 回查）用 JSON：
`check --emit-omega` 通道已有；`.nir` ↔ JSON 的双向转换属装配器职责，不做手写目标。

## 8. 本 spec 未冻结项（v0.2 前裁定）

1. `%<hex16>` 匿名节点与 `@` 全局名的命名空间规则（跨模块链接语义）
2. meta 段效应标注的完备性校验归属（编译期 vs 确定性验证器运行时）
3. 多帧续体（字符串/大整数）在文本侧是否允许折行（建议：允许，`…` 续行符）
