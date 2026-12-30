# NIR-A 指令集详表（快照版）

> **权威声明（2026-12-29，二次修订）**：
> ① 本文件为 Nodea-IR 指令集的**快照真源**，逐字来自 Nodea 语法侧
> `E:\IDEProjects\AI\Nodea\SYNTAX\29-NIR-A指令集详表.md`（54 个操作码全族）；
> 本仓原 `SPECS_v1.1_archive.md` / `UNIFIED_SPEC.md` 的操作码面（仅 13 个）与此不一致，
> **以 Nodea 侧为准**。
> ② **29-NIR-A 也非终态**：owner 指出 Nodea 语法已更新，**新增了形式化验证的语法**——
> 语法活文档以 `Nodea/SYNTAX/SYNTAX.md`（语法单一真源，RUNTIME_SPEC.md 口径）及其章节为准，
> NIR-A 指令集的后续完善须跟踪该增量的映射（形式化验证语法 → NIR-A 指令）。
> ③ 本仓 IR 指令实现前，先对照 SYNTAX.md 增量补齐指令面，再落 MoonBit。

# 29. NIR-A 指令集详表

> 64 opcode 逐条语义（6 bit，对齐 64 槽位）。详见 [26](26-IR与后端.md) §4。
>
> **帧格式**：`[6 bit opcode][2 bit tag][64 bit 主块]` + 0-3 扩展块（64 bit）= 9-33 字节。
> **tag**：00 裸值 `◉` / 01 引值 `◎` / 10 未来·普通 `⟲` / 11 未来·异步 `⟳`。
> **记号**：`pop()` / `push(v)` 值栈操作；`eval(child[i])` 子节点求值；`panic(msg)` 不可恢复错误；`⊥` 错误值；`flags.wrap` 算术回绕标志。
> **⊥ 短路规则**：对值消费型 opcode（算术/比较/类型/节点操作），若任一操作数为 `⊥`，直接产出 `⊥`，不执行运算。`FAIL` 构造 `⊥`，`CONST` 不消费值，控制流 opcode 经 `eval()` 求值（⊥ 经模式匹配可捕获）。

## 1. 控制族

| opcode | 指令 | 语义 |
|---|---|---|
| 0x00 | `NOP` | 空操作（对齐/保留） |

#### `NOP` (0x00)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`→`（无效果）
- **伪代码**：`/* no-op */`
- **错误**：无
- **类型**：无

## 2. 值与类型族（0x01-0x0F）

| opcode | 指令 | 语义 | 子节点名 |
|---|---|---|---|
| 0x01 | `CONST` | 材料化常量（主块内联值） | — |
| 0x02 | `LOAD_FIELD` | 投影字段/子节点 | `get` |
| 0x03 | `BUILD_REC` | 构造记录/节点（连续子节点数组） | — |
| 0x04 | `EQ` | 相等 | `eq` |
| 0x05 | `CMP` | 总序比较 | `cmp` |
| 0x06 | `ADD` | 加（rc 对偶 SUB） | `add` |
| 0x07 | `SUB` | 减（rc 对偶 ADD） | `sub` |
| 0x08 | `MUL` | 乘（rc 对偶 DIV） | `mul` |
| 0x09 | `DIV` | 除（rc 对偶 MUL） | `div` |
| 0x0A | `REM` | 取余 | `rem` |
| 0x0B | `POW` | 幂 | `pow` |
| 0x0C | `CAST` | 强转（失败 panic） | `cast` |
| 0x0D | `TRY_CAST` | 可失败强转（返回 Result） | `try_cast` |
| 0x0E | `TYPECHECK` | 类型检查（schema 守门） | — |

#### `CONST` (0x01)

- **帧**：`main = 内联值(64bit)`，`ext = [typeref?]`
- **栈**：`→ v`
- **伪代码**：`push(decode(tag, main))`
- **错误**：无
- **类型**：tag=00 → `i64`/`u64`/`f64`（按 ext typeref）；tag=01 → typeref 指向类型

#### `LOAD_FIELD` (0x02)

- **帧**：`main = 字段名ID(u64)`，`ext = [typeref?]`
- **栈**：`rec → v`
- **伪代码**：`rec := pop(); v := rec[field_id]; push(v)`
- **错误**：`field_id ∉ rec` → panic `"field not found"`
- **类型**：`rec : {f: T, ...} ⟹ v : T`

#### `BUILD_REC` (0x03)

- **帧**：`main = n(子节点数)`，`ext = [typeref, field_id₁..field_idₙ]`
- **栈**：`v₁..vₙ → rec`
- **伪代码**：`vals := pop_n(n); rec := Record{field_ids ← vals}; push(rec)`
- **错误**：无
- **类型**：`vᵢ : Tᵢ ⟹ rec : Record{f₁:T₁..fₙ:Tₙ}`

#### `EQ` (0x04)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`a b → bool`
- **伪代码**：`b := pop(); a := pop(); push(a == b)`
- **错误**：`typeof(a) ≠ typeof(b)` → panic `"type mismatch"`
- **类型**：`a:T, b:T ⟹ bool`

#### `CMP` (0x05)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`a b → i64`
- **伪代码**：`b := pop(); a := pop(); push(signum(a, b))`
- **错误**：`T ⊑ Ord` 不成立 → panic `"not ordered"`
- **类型**：`a:T, b:T, T⊑Ord ⟹ i64 ∈ {-1, 0, 1}`

#### `ADD` (0x06)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`a b → a+b`
- **伪代码**：`b := pop(); a := pop(); push(a + b)`
- **错误**：溢出且 `¬flags.wrap` → panic `"overflow"`
- **类型**：`a:T, b:T, T⊑Num ⟹ T`

#### `SUB` (0x07)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`a b → a-b`
- **伪代码**：`b := pop(); a := pop(); push(a - b)`
- **错误**：溢出且 `¬flags.wrap` → panic `"overflow"`
- **类型**：`a:T, b:T, T⊑Num ⟹ T`

#### `MUL` (0x08)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`a b → a×b`
- **伪代码**：`b := pop(); a := pop(); push(a * b)`
- **错误**：溢出且 `¬flags.wrap` → panic `"overflow"`
- **类型**：`a:T, b:T, T⊑Num ⟹ T`

#### `DIV` (0x09)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`a b → a÷b`
- **伪代码**：`b := pop(); a := pop(); if b == 0 { panic("division by zero") }; push(a / b)`
- **错误**：`b == 0` → panic `"division by zero"`；`i64::MIN ÷ -1` 溢出 → panic
- **类型**：`a:T, b:T, T⊑Num ⟹ T`

#### `REM` (0x0A)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`a b → a%b`
- **伪代码**：`b := pop(); a := pop(); if b == 0 { panic("division by zero") }; push(a % b)`
- **错误**：`b == 0` → panic `"division by zero"`
- **类型**：`a:T, b:T, T⊑Int ⟹ T`

#### `POW` (0x0B)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`base exp → base^exp`
- **伪代码**：`exp := pop(); base := pop(); push(base ^ exp)`
- **错误**：`exp < 0 ∧ base == 0` → panic `"zero to negative"`；溢出 → panic `"overflow"`
- **类型**：`base:T, exp:u64, T⊑Num ⟹ T`

#### `CAST` (0x0C)

- **帧**：`main = 目标typeref(u16)`，`ext = []`
- **栈**：`v → v'`
- **伪代码**：`v := pop(); v' := cast(v, target_type); push(v')`
- **错误**：无合法强转 `S ↪ T` → panic `"cast failed"`
- **类型**：`v:S ⟹ v':T`（`S ↪ T` 必须存在）

#### `TRY_CAST` (0x0D)

- **帧**：`main = 目标typeref(u16)`，`ext = []`
- **栈**：`v → Result<T, Error>`
- **伪代码**：`v := pop(); match cast(v, target_type) { Ok(v') => push(Ok(v')), Err(e) => push(Err(e)) }`
- **错误**：无（失败返回 `Err`）
- **类型**：`v:S ⟹ Result<T, Error>`

#### `TYPECHECK` (0x0E)

- **帧**：`main = 目标typeref(u16)`，`ext = []`
- **栈**：`v → v`
- **伪代码**：`v := pop(); if !subtype(typeof(v), target_type) { panic("type check failed") }; push(v)`
- **错误**：`typeof(v) ⊑ target_type` 不成立 → panic `"type check failed"`
- **类型**：`v:S, S⊑T ⟹ v:T`

## 3. 控制流族（0x10-0x1F）

| opcode | 指令 | 语义 |
|---|---|---|
| 0x10 | `SEQ` | 顺序激活（因果序 `⇴`） |
| 0x11 | `BRANCH` | 条件分支（`⇉` match） |
| 0x12 | `SWITCH` | 跳转表 |
| 0x13 | `LOOP` | 循环 |
| 0x14 | `YIELD` | 生成器产出 |
| 0x15 | `NEXT` | 迭代器取下一 |
| 0x16 | `ITER` | 转迭代器 |
| 0x17 | `REDUCE` | 纯子图归约（汇点物化） |
| 0x18 | `CALL` | 调用 |
| 0x19 | `RETURN` | 返回（rc 对偶 CALL） |
| 0x1A | `JUMP` | 跳转 |
| 0x1B | `TCO` | 尾调用跳转（不压栈） |

#### `SEQ` (0x10)

- **帧**：`main = n(子节点数)`，`ext = []`
- **栈**：`→ vₙ`
- **伪代码**：`v := (); for i in 0..n { v := eval(child[i]) }; push(v)`
- **错误**：子节点错误传播
- **类型**：`childₙ : T ⟹ T`

#### `BRANCH` (0x11)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`→ v`
- **伪代码**：`cond := eval(child[0]); if cond { push(eval(child[1])) } else { push(eval(child[2])) }`
- **错误**：`typeof(cond) ≠ bool` → panic `"not boolean"`
- **类型**：`cond:bool, child[1]:T, child[2]:T ⟹ T`

#### `SWITCH` (0x12)

- **帧**：`main = k(case数)`，`ext = [case_val₁..case_valₖ, default_idx]`
- **栈**：`→ v`
- **伪代码**：`key := eval(child[0]); idx := lookup(key, case_table); if idx found { push(eval(child[idx+1])) } else { push(eval(child[default_idx])) }`
- **错误**：无匹配且无 default → panic `"no match"`
- **类型**：`key:T, branches:U... ⟹ U`

#### `LOOP` (0x13)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`→ v`
- **伪代码**：`while eval(child[0]) { eval(child[1]) }; push(eval(child[2]))`
- **错误**：子节点错误传播
- **类型**：`child[2] : T ⟹ T`

#### `YIELD` (0x14)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`v →`
- **伪代码**：`v := pop(); fiber.suspend(v)`
- **错误**：无
- **类型**：`v:T ⟹ 生成器产出 T`

#### `NEXT` (0x15)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`iter → Option<T>`
- **伪代码**：`iter := pop(); match iter.next() { Some(v) => push(Some(v)), None => push(None) }`
- **错误**：无
- **类型**：`iter:Iterator<T> ⟹ Option<T>`

#### `ITER` (0x16)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`coll → Iterator<T>`
- **伪代码**：`coll := pop(); push(coll.into_iter())`
- **错误**：`coll` 不可迭代 → panic `"not iterable"`
- **类型**：`coll:Iterable<T> ⟹ Iterator<T>`

#### `REDUCE` (0x17)

- **帧**：`main = 汇点ID`，`ext = []`
- **栈**：`→ v`
- **伪代码**：`v := materialize(sink_id); push(v)`
- **错误**：循环依赖 → panic `"cycle detected"`；依赖未就绪 → 挂起纤程等待
- **类型**：汇点类型 `T ⟹ T`

#### `CALL` (0x18)

- **帧**：`main = 函数ID`，`ext = [n(参数数)]`
- **栈**：`arg₁..argₙ → ret`
- **伪代码**：`args := pop_n(n); ret := invoke(func_id, args); push(ret)`
- **错误**：`func_id` 不存在 → panic `"function not found"`；参数类型不匹配 → panic `"arg type mismatch"`
- **类型**：`f:(T₁..Tₙ)→U ⟹ U`

#### `RETURN` (0x19)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`v →`
- **伪代码**：`v := pop(); return_to_caller(v)`
- **错误**：无
- **类型**：`v:T ⟹ 调用者收 T`

#### `JUMP` (0x1A)

- **帧**：`main = 目标节点ID`，`ext = []`
- **栈**：`→`
- **伪代码**：`pc := target_node_id`
- **错误**：目标不存在 → panic `"jump target not found"`
- **类型**：无

#### `TCO` (0x1B)

- **帧**：`main = 函数ID`，`ext = [n(参数数)]`
- **栈**：`arg₁..argₙ →`
- **伪代码**：`args := pop_n(n); replace_frame(func_id, args)`
- **错误**：`func_id` 不存在 → panic `"function not found"`
- **类型**：`f:(T₁..Tₙ)→U ⟹ U`（尾位置，不压栈）

## 4. 并发族（0x20-0x2F）

| opcode | 指令 | 语义 |
|---|---|---|
| 0x20 | `SPAWN` | 派生未来节点（`⟳`，rc 对偶 CANCEL） |
| 0x21 | `WAIT` | 等待未来归约（`⇄`） |
| 0x22 | `JOIN` | 汇合多未来（`⋈`） |
| 0x23 | `CANCEL` | 协作取消（rc 对偶 SPAWN） |
| 0x24 | `TIMEOUT` | 超时竞争 |
| 0x25 | `SUPERVISE` | 监督（重启/停止/升级） |
| 0x26 | `SEND` | Actor 邮箱发送（`※`） |
| 0x27 | `RECV` | Actor 邮箱接收（`✦`） |
| 0x28 | `REGISTER` | 纤程注册名 |

#### `SPAWN` (0x20)

- **帧**：`main = 子节点ID`，`ext = [typeref]`
- **栈**：`→ Future<T>`
- **伪代码**：`h := spawn_fiber({ eval(child[0]) }); push(Future(h))`
- **错误**：纤程资源耗尽 → panic `"resource exhausted"`
- **类型**：`child:T ⟹ Future<T>`

#### `WAIT` (0x21)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`Future<T> → T`
- **伪代码**：`f := pop(); v := await(f); push(v)`
- **错误**：future 已取消 → 传播 `Cancelled`；future panic → 传播 panic
- **类型**：`Future<T> ⟹ T`

#### `JOIN` (0x22)

- **帧**：`main = n(未来数)`，`ext = []`
- **栈**：`f₁..fₙ → [v₁..vₙ]`
- **伪代码**：`fs := pop_n(n); vs := await_all(fs); push(vs)`
- **错误**：任一 future 失败 → 传播首个错误
- **类型**：`Future<T₁>..Future<Tₙ> ⟹ [T₁..Tₙ]`

#### `CANCEL` (0x23)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`Future<T> → ()`
- **伪代码**：`f := pop(); f.cancel()`
- **错误**：无
- **类型**：`Future<T> ⟹ ()`

#### `TIMEOUT` (0x24)

- **帧**：`main = 超时ms`，`ext = []`
- **栈**：`Future<T> → Result<T, Timeout>`
- **伪代码**：`f := pop(); match race(f, timer(ms)) { Left(v) => push(Ok(v)), Right(_) => push(Err(Timeout)) }`
- **错误**：无（超时返回 `Err(Timeout)`）
- **类型**：`Future<T> ⟹ Result<T, Timeout>`

#### `SUPERVISE` (0x25)

- **帧**：`main = 策略(0=restart,1=stop,2=escalate)`，`ext = []`
- **栈**：`Future<T> → Future<T>`
- **伪代码**：`f := pop(); push(supervise(f, strategy))`
- **错误**：无（策略内部处理失败）
- **类型**：`Future<T> ⟹ Future<T>`

#### `SEND` (0x26)

- **帧**：`main = ActorID`，`ext = []`
- **栈**：`msg → ()`
- **伪代码**：`msg := pop(); mailbox(actor_id).send(msg)`
- **错误**：actor 不存在 → panic `"actor not found"`；邮箱满 → 阻塞等待
- **类型**：`msg:T ⟹ ()`

#### `RECV` (0x27)

- **帧**：`main = ActorID`，`ext = []`
- **栈**：`→ T`
- **伪代码**：`msg := mailbox(actor_id).recv(); push(msg)`
- **错误**：actor 不存在 → panic `"actor not found"`；邮箱空 → 阻塞等待
- **类型**：`⟹ T`（Actor 消息类型）

#### `REGISTER` (0x28)

- **帧**：`main = 名称ID`，`ext = []`
- **栈**：`Future<T> → Future<T>`
- **伪代码**：`f := pop(); register(name_id, f); push(f)`
- **错误**：名称已占用 → panic `"name already bound"`
- **类型**：`Future<T> ⟹ Future<T>`

## 5. 效应/可逆/模块/节点操作族（0x30-0x3F）

| opcode | 指令 | 语义 |
|---|---|---|
| 0x30 | `FORK_EFFECT` | 异步外部效应（rc 对偶 COMPENSATE） |
| 0x31 | `AWAIT_EFFECT` | 等待效应结果 |
| 0x32 | `FAIL` | 构造失败（错误即值 `⊥`） |
| 0x33 | `CHECKPOINT` | 快照（rc 对偶 REVERT） |
| 0x34 | `REVERT` | 回卷（rc 对偶 CHECKPOINT） |
| 0x35 | `COMPENSATE` | 业务补偿（rc 对偶 FORK_EFFECT） |
| 0x36 | `MODULE` | 模块声明（`∇`） |
| 0x37 | `BIND_NAME` | 绑定名称 |
| 0x38 | `CALL_GRAPH` | 特化/链接调用 |
| 0x39 | `ATTACH` | 挂载子节点（`↪`，rc 对偶 DETACH） |
| 0x3A | `DETACH` | 抽取子节点（`↤`，rc 对偶 ATTACH） |
| 0x3B | `CLONE` | 深拷贝（`⧉`） |
| 0x3C | `FREEZE` | 冻结（`!!`） |
| 0x3D | `HALT` | 进程级中止 |
| 0x3F | `EXTENSION` | 扩展（未知必需=拒绝） |

#### `FORK_EFFECT` (0x30)

- **帧**：`main = 效应函数ID`，`ext = [n(参数数)]`
- **栈**：`arg₁..argₙ → Future<Result<T, E>>`
- **伪代码**：`args := pop_n(n); h := spawn_effect(effect_fn, args); push(Future(h))`
- **错误**：安全策略拒绝 → panic `"effect not allowed"`
- **类型**：`effect:(A₁..Aₙ)→Result<T,E> ⟹ Future<Result<T,E>>`

#### `AWAIT_EFFECT` (0x31)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`Future<Result<T, E>> → Result<T, E>`
- **伪代码**：`f := pop(); r := await(f); push(r)`
- **错误**：future 已取消 → `Err(Cancelled)`
- **类型**：`Future<Result<T,E>> ⟹ Result<T,E>`

#### `FAIL` (0x32)

- **帧**：`main = 错误码`，`ext = [消息ID?]`
- **栈**：`→ ⊥`
- **伪代码**：`push(Error{code: main, msg: ext_msg})`
- **错误**：无（错误即值）
- **类型**：`⟹ Error`

#### `CHECKPOINT` (0x33)

- **帧**：`main = 快照ID`，`ext = []`
- **栈**：`v → v`
- **伪代码**：`v := pop(); snapshot(main, current_state); push(v)`
- **错误**：快照存储失败 → panic `"checkpoint failed"`
- **类型**：`v:T ⟹ v:T`

#### `REVERT` (0x34)

- **帧**：`main = 快照ID`，`ext = []`
- **栈**：`→`
- **伪代码**：`restore(main)`
- **错误**：快照不存在 → panic `"checkpoint not found"`
- **类型**：无

#### `COMPENSATE` (0x35)

- **帧**：`main = 补偿函数ID`，`ext = []`
- **栈**：`Error → Result<T, Error>`
- **伪代码**：`e := pop(); r := invoke(compensate_fn, [e]); push(r)`
- **错误**：补偿函数 panic → 传播
- **类型**：`Error ⟹ Result<T, Error>`

#### `MODULE` (0x36)

- **帧**：`main = 模块名ID`，`ext = [导出表]`
- **栈**：`→ Module`
- **伪代码**：`push(Module{name: main, exports: ext_table})`
- **错误**：模块名冲突 → panic `"module conflict"`
- **类型**：`⟹ Module`

#### `BIND_NAME` (0x37)

- **帧**：`main = 名称ID`，`ext = []`
- **栈**：`v → ()`
- **伪代码**：`v := pop(); env[name_id] := v`
- **错误**：名称已绑定且不可变 → panic `"name already bound"`
- **类型**：`v:T ⟹ ()`

#### `CALL_GRAPH` (0x38)

- **帧**：`main = 调用图ID`，`ext = [n(参数数), 特化参数...]`
- **栈**：`arg₁..argₙ → ret`
- **伪代码**：`args := pop_n(n); ret := invoke_graph(graph_id, args, spec); push(ret)`
- **错误**：调用图不存在 → panic `"call graph not found"`
- **类型**：特化后签名 `⟹ U`

#### `ATTACH` (0x39)

- **帧**：`main = 字段名ID`，`ext = []`
- **栈**：`parent child → parent'`
- **伪代码**：`child := pop(); parent := pop(); parent[field_id] := child; push(parent)`
- **错误**：字段不存在 → panic `"field not found"`
- **类型**：`parent:Rec, child:T ⟹ parent':Rec{f:T}`

#### `DETACH` (0x3A)

- **帧**：`main = 字段名ID`，`ext = []`
- **栈**：`parent → child parent'`
- **伪代码**：`parent := pop(); child := parent[field_id]; parent' := parent \ field_id; push(child); push(parent')`
- **错误**：字段不存在 → panic `"field not found"`
- **类型**：`parent:Rec{f:T} ⟹ T, Rec`

#### `CLONE` (0x3B)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`v → v'`
- **伪代码**：`v := pop(); push(deep_copy(v))`
- **错误**：`v` 含 `Future`/`Actor` → panic `"not cloneable"`
- **类型**：`v:T, T⊑Clone ⟹ v':T`

#### `FREEZE` (0x3C)

- **帧**：`main = 未用`，`ext = []`
- **栈**：`v → v'`
- **伪代码**：`v := pop(); push(freeze(v))`
- **错误**：`v` 含可变引用 → panic `"not freezable"`
- **类型**：`v:T ⟹ v':T`（immutable）

#### `HALT` (0x3D)

- **帧**：`main = 退出码`，`ext = []`
- **栈**：`→`
- **伪代码**：`exit(main)`
- **错误**：无（进程直接终止）
- **类型**：无

#### `EXTENSION` (0x3F)

- **帧**：`main = payload kind`，`ext = [payload...]`
- **栈**：取决于扩展指令
- **伪代码**：`dispatch_extension(payload_kind, payload)`
- **错误**：未知必需扩展 → panic `"unsupported extension"`；未知可选扩展 → skip
- **类型**：取决于扩展

## 6. rc 对偶对称总表

| 正向 | 逆 | 语义对 |
|---|---|---|
| `ADD` 0x06 | `SUB` 0x07 | 加/减 |
| `MUL` 0x08 | `DIV` 0x09 | 乘/除 |
| `SPAWN` 0x20 | `CANCEL` 0x23 | 创建/取消未来 |
| `ATTACH` 0x39 | `DETACH` 0x3A | 挂载/抽取 |
| `CHECKPOINT` 0x33 | `REVERT` 0x34 | 快照/回卷 |
| `FORK_EFFECT` 0x30 | `COMPENSATE` 0x35 | 效应/补偿 |
| `CALL` 0x18 | `RETURN` 0x19 | 调用/返回 |

## 7. 与 Nodea 语法映射

| Nodea 语法 | NIR-A 指令 |
|---|---|
| 字面量 `1` `'a'` | `CONST` |
| `add(2, 3)` 调用 | `CALL_GRAPH` |
| `a + b` | `ADD` |
| `a ⇝ T` 强转 | `CAST` |
| `a ⇸ T` try_cast | `TRY_CAST` |
| `a ⇉ {...}` match | `BRANCH`/`SWITCH` |
| `⟳(expr)` 异步 | `SPAWN` |
| `⇄ future` 同步 | `WAIT` |
| `⋈ f1 f2` 汇合 | `JOIN` |
| `cancel h` | `CANCEL` |
| `⟦x\|x←xs⟧` 推导式 | `LOOP + YIELD + REDUCE` |
| `↪` 挂载 | `ATTACH` |
| `↤` 抽取 | `DETACH` |
| `⧉` 克隆 | `CLONE` |
| `!!` 冻结 | `FREEZE` |
| `⊥` 错误 | `FAIL` |
| `⇴` 因果序 | `SEQ` |
| TCO 尾递归 | `TCO` |
| `※` 发送 | `SEND` |
| `✦` 接收 | `RECV` |
| `⫽` | `HALT` |

## 8. 物化与洪水规则形式化

> 本节将节点图求值中的"物化"（materialization）与"洪水传播"（flood propagation）从散文定义升为可判定形式规则。VM 实现者可直接编码为状态机。

### 8.1 物化状态机

每个节点 `N` 在运行时持有状态 `σ(N) ∈ {Unmat, Pending, Mat(v), Failed(e)}`：

| 状态 | 含义 | 转移条件 |
|---|---|---|
| `Unmat` | 未物化 | 收到物化请求 → `Pending` |
| `Pending` | 物化中 | 子节点全部 `Mat` → `Mat(v)`；任一 `Failed` → `Failed(e)` |
| `Mat(v)` | 已物化为值 `v` | 终态（不可逆，除非 `REVERT`） |
| `Failed(e)` | 物化失败 | 终态（错误缓存，重复请求返回同一 `e`） |

**去重规则**：`Pending` 状态下收到重复物化请求，合并为同一等待者（不重复求值）。

### 8.2 物化触发条件

节点 `N` 在以下条件之一时触发物化 `materialize(N)`：

| # | 触发源 | 规则 |
|---|---|---|
| T1 | 汇点请求 | `WAIT`/`JOIN`/`REDUCE` 操作数引用 `N` |
| T2 | 调用参数 | `CALL`/`CALL_GRAPH`/`TCO` 需要 `N` 的值作为实参 |
| T3 | 类型守门 | `CAST`/`TYPECHECK` 需要运行时值验证 |
| T4 | 输出消费 | `RETURN`/`SEND`/`YIELD`/`HALT` 需要 `N` 的值 |
| T5 | 强制物化 | `FREEZE`/`CLONE`/`ATTACH`/`DETACH` 操作数 |
| T6 | 算术运算 | `ADD`/`SUB`/`MUL`/`DIV`/`REM`/`POW`/`EQ`/`CMP` 操作数 |

### 8.3 洪水传播规则

物化请求沿**因果序 `⇴`**（依赖边）反向传播：

```
materialize(N):
  if σ(N) == Mat(v):  return v
  if σ(N) == Failed(e):  raise e
  if σ(N) == Pending:  join_waiters(N); suspend
  σ(N) := Pending
  for dep in dependencies(N):
    v_dep := materialize(dep)    // 洪水：递归物化依赖
  v := evaluate(N, [v_dep...])
  σ(N) := Mat(v)
  return v
```

**传播方向**：从汇点向源点传播（需求驱动，非数据驱动）。

**tag 与传播**：

| tag | 传播行为 |
|---|---|
| 00 裸值 `◉` | 立即物化（值已在 main 块内联） |
| 01 引值 `◎` | 按需物化（解引用后递归） |
| 10 未来·普通 `⟲` | 不立即物化；注册依赖，`WAIT` 时才触发 |
| 11 未来·异步 `⟳` | 不立即物化；`SPAWN` 派生纤程，`WAIT`/`JOIN` 时触发 |

### 8.4 惰性求值规则

| 节点 | 求值策略 | 规则 |
|---|---|---|
| `SEQ` 子节点 | 急切（eager） | 按序逐个物化 `child[0]` → `child[1]` → ... |
| `BRANCH` 未选中分支 | 惰性（lazy） | 仅物化 `child[0]`（cond）和选中分支 |
| `SWITCH` 未选中 case | 惰性 | 仅物化 `child[0]`（key）和匹配 case |
| `LOOP` 条件/体 | 急切 | 每轮先物化 cond，再物化 body |
| `SPAWN` 子节点 | 延迟 | 不立即求值，派生纤程后按需 |
| `REDUCE` 汇点 | 按需 | 仅在 `WAIT`/`JOIN` 触发时物化 |

### 8.5 循环检测

物化路径维护 `visited: Set<NodeID>`：

```
materialize(N, visited):
  if N.id ∈ visited:  panic("cycle detected")
  visited' := visited ∪ {N.id}
  for dep in dependencies(N):
    materialize(dep, visited')
  ...
```

**异步打破环**：`SPAWN` 产生的 `Future` 不加入 `visited`（异步依赖不构成同步循环）。`WAIT` 挂起当前纤程，打破同步调用栈。

### 8.6 物化与类型擦除交互

| 擦除级别 | 物化时类型检查 | 行为 |
|---|---|---|
| 0 全保留 | 惰性检查 | 汇点物化时验证 `typeof(v) ⊑ typeref`，失败 → `Failed` |
| 1 部分擦除 | 无运行时检查 | 编译期已全检查，物化仅求值 |
| 2 全擦除 | 无运行时检查 | 类型池不存，物化仅求值 |
