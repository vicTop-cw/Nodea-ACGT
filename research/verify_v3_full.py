"""v3.0 完整指令表验证 + 简并一致性检查
三维语义:
  碱基1 = 中心法则阶段: A=复制 T=转录 G=翻译 C=调控
  碱基2 = 分子类型:     A=DNA  T=RNA  G=蛋白质 C=代谢物
  碱基3 = 互补对偶+简并: A=主   T=逆   G=主简并 C=逆简并
简并规则: G(10) 同义指向 A(00), C(11) 同义指向 T(01)
  => 64 码点 = 32 独立语义 (16 主 + 16 逆), 每语义 2 码点 (主+简并别名)
"""

BASE = {0: "A", 1: "T", 2: "G", 3: "C"}
STAGE = {0: "复制", 1: "转录", 2: "翻译", 3: "调控"}
MOLEC = {0: "DNA", 1: "RNA", 2: "蛋白质", 3: "代谢物"}

def base_complement(b):
    return b ^ 0b01

def codon(b1, b2, b3):
    return (b1 << 4) | (b2 << 2) | b3

def codon_inverse(c):
    b1 = (c >> 4) & 0b11
    b2 = (c >> 2) & 0b11
    b3 = c & 0b11
    return codon(b1, b2, base_complement(b3))

# 16 格指令分配: (主指令, 逆指令, 生物隐喻)
# 每格 = 阶段×分子, 主/逆为语义对偶 (碱基互补配对)
TABLE = {
    # A 类 (复制) = 栈 + 算术 (复制=数据操作)
    (0, 0): ("DUP",   "DROP",  "DNA双链解旋/重旋"),
    (0, 1): ("SWAP",  "ID",    "RNA链交换/恒等"),
    (0, 2): ("ADD",   "SUB",   "蛋白质折叠加合/解合"),
    (0, 3): ("MUL",   "DIV",   "代谢物合成/分解"),
    # T 类 (转录) = 内存 + IO (转录=信息传递)
    (1, 0): ("LOAD",  "STORE", "DNA读取/写入"),
    (1, 1): ("ALLOC", "FREE",  "RNA分配/降解"),
    (1, 2): ("READ",  "WRITE", "蛋白质输入/输出"),
    (1, 3): ("SEND",  "RECV",  "代谢物分泌/吸收"),
    # G 类 (翻译) = 控制流 + 逻辑 (翻译=执行流)
    (2, 0): ("JUMP",  "BRANCH","DNA密码子跳转/分支"),
    (2, 1): ("CALL",  "RET",   "RNA调用/返回"),
    (2, 2): ("AND",   "OR",    "蛋白质结合/释放"),
    (2, 3): ("XOR",   "NOT",   "代谢物开关/翻转"),
    # C 类 (调控) = 常量 + 系统 (调控=元操作)
    (3, 0): ("PUSH",  "POP",   "DNA甲基化/去甲基"),
    (3, 1): ("IMM",   "LABEL", "RNA沉默/激活"),
    (3, 2): ("HALT",  "NOP",   "蛋白质停机/空转"),
    (3, 3): ("SYSCALL","DEBUG","代谢物反馈/前馈"),
}

# 构建完整 64 码点表
full = {}  # codon -> (mnemonic, is_primary, is_degenerate)
for (b1, b2), (primary, inverse, bio) in TABLE.items():
    # A 变体 (00) = 主
    full[codon(b1, b2, 0)] = (primary,  True,  False, bio)
    # T 变体 (01) = 逆
    full[codon(b1, b2, 1)] = (inverse,  True,  False, bio)
    # G 变体 (10) = 主简并
    full[codon(b1, b2, 2)] = (primary,  False, True,  bio)
    # C 变体 (11) = 逆简并
    full[codon(b1, b2, 3)] = (inverse,  False, True,  bio)

# === 验证 ===
print("=" * 70)
print("v3.0 完整指令表验证")
print("=" * 70)

# 1. 全覆盖
assert len(full) == 64 and set(full.keys()) == set(range(64))
print("[1] 64 码点全覆盖: OK")

# 2. 互逆对偶对合
assert all(codon_inverse(codon_inverse(c)) == c for c in range(64))
print("[2] 互逆对偶对合: OK")

# 3. 简并一致性: G 变体语义 == A 变体语义, C 变体语义 == T 变体语义
for c in range(64):
    b3 = c & 0b11
    if b3 == 0b10:  # G 简并指向 A
        a_codon = c & ~0b11 | 0b00
        assert full[c][0] == full[a_codon][0], f"简并不一致: {c} vs {a_codon}"
    elif b3 == 0b11:  # C 简并指向 T
        t_codon = c & ~0b11 | 0b01
        assert full[c][0] == full[t_codon][0], f"简并不一致: {c} vs {t_codon}"
print("[3] 简并一致性 (G→A, C→T): OK")

# 4. 互逆对语义对偶: codon_inverse(c) 的 mnemonic == 同格的逆指令
for c in range(64):
    inv = codon_inverse(c)
    b1 = (c >> 4) & 0b11
    b2 = (c >> 2) & 0b11
    primary, inverse, _ = TABLE[(b1, b2)]
    c_mnem = full[c][0]
    inv_mnem = full[inv][0]
    if c_mnem == primary:
        assert inv_mnem == inverse, f"对偶不一致: {c}({c_mnem}) inv={inv}({inv_mnem})"
    elif c_mnem == inverse:
        assert inv_mnem == primary, f"对偶不一致: {c}({c_mnem}) inv={inv}({inv_mnem})"
print("[4] 互逆对语义对偶: OK")

# 5. 32 独立语义 (16 主 + 16 逆), 无重名
primaries = [TABLE[k][0] for k in TABLE]
inverses = [TABLE[k][1] for k in TABLE]
all_mnemonics = primaries + inverses
assert len(set(all_mnemonics)) == 32, f"指令名重复: {len(set(all_mnemonics))}"
print(f"[5] 32 独立指令语义无重名: OK ({len(primaries)} 主 + {len(inverses)} 逆)")

# 6. 简并后 64 码点 -> 32 语义, 每语义 2 码点
semantic_to_codons = {}
for c in range(64):
    m = full[c][0]
    semantic_to_codons.setdefault(m, []).append(c)
assert all(len(v) == 2 for v in semantic_to_codons.values())
assert len(semantic_to_codons) == 32
print(f"[6] 简并映射: 64 码点 -> 32 语义, 每语义恰好 2 码点: OK")

# === 打印完整表 ===
print("\n" + "=" * 70)
print("完整 64 密码子指令表 (三联体 + 中心法则 + 简并)")
print("=" * 70)
print(f"{'密码子':>8} {'碱基':>6} {'助记符':>8} {'类型':>6} {'生物隐喻':>20}")
print("-" * 70)
for c in range(64):
    b1 = (c >> 4) & 0b11
    b2 = (c >> 2) & 0b11
    b3 = c & 0b11
    mnem, is_prim, is_degen, bio = full[c]
    btype = "主" if (is_prim and not is_degen) else ("逆" if (is_prim and not is_degen) else "简并")
    # 修正类型标注
    if b3 == 0b00:
        btype = "主"
    elif b3 == 0b01:
        btype = "逆"
    elif b3 == 0b10:
        btype = "主*"
    else:
        btype = "逆*"
    bases = f"{BASE[b1]}.{BASE[b2]}.{BASE[b3]}"
    print(f"{c:08b}({c:2d}) {bases:>6} {mnem:>8} {btype:>6} {bio:>20}")

print("\n" + "=" * 70)
print("16 格语义总览 (阶段 × 分子)")
print("=" * 70)
print(f"{'格':>6} {'阶段':>4} {'分子':>6} {'主指令':>8} {'逆指令':>8} {'生物隐喻':>24}")
print("-" * 70)
for (b1, b2), (p, i, bio) in sorted(TABLE.items()):
    cell = f"{BASE[b1]}.{BASE[b2]}"
    print(f"{cell:>6} {STAGE[b1]:>4} {MOLEC[b2]:>6} {p:>8} {i:>8} {bio:>24}")

print("\n=== v3.0 完整指令表验证全部通过 ===")
