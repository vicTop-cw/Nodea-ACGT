"""Nodea-ATGC v2.0 四类编译设计验证
64 密码子 = [高2bit类别][低4bit类内编号]
  00=A 传统指令(低4bit complement 8对互逆)
  01=T 转录(独立指令集,逆转录表)
  10=G 生成物自举(回滚逆)
  11=C 值类型(精简16+EXT扩展)
"""

def comp4(x):  # 低4bit complement
    return x ^ 0b1111

# ===== A 类 (00xxxx, 16码, 8对 complement 互逆) =====
A = {
    0b000000: "PUSH",      0b001111: "POP",
    0b000001: "LOAD_MEM",  0b001110: "STORE_MEM",
    0b000010: "ADD",       0b001101: "SUB",
    0b000011: "MUL",       0b001100: "DIV",
    0b000100: "SHL",       0b001011: "SHR",
    0b000101: "ROL",       0b001010: "ROR",
    0b000110: "ALLOC",     0b001001: "FREE",
    0b000111: "COPY",      0b001000: "DELETE",
}

# ===== T 类 (01xxxx, 16码, 转录独立指令集) =====
T = {
    0b010000: "TXC_START",   # 转录起始 atg→tac
    0b010001: "READ",        # 读模板
    0b010010: "SEEK",        # 移动游标(自逆)
    0b010011: "LEN",         # 取长度
    0b010100: "APPEND",      # 追加产物
    0b010101: "WRITE",       # 写产物
    0b010110: "POLYMERASE",  # 聚合酶批量转录
    0b010111: "SPLICE",      # 剪接(切除内含子)
    0b011000: "LIGATE",      # 连接(拼接外显子)
    0b011001: "CMP4",        # 四路比较(自逆)
    0b011010: "BRANCH4",     # 四路分支
    0b011011: "SET_LABEL",   # 设标签
    0b011100: "JUMP",        # 跳转
    0b011101: "COMMIT",      # 冻结产物
    0b011110: "DISCARD",     # 丢弃产物
    0b011111: "TXC_END",     # 转录终止
}

# T 类逆转录逆表 (不靠complement,显式定义)
T_INVERSE = {
    "READ": "WRITE", "WRITE": "READ",
    "APPEND": "DISCARD", "DISCARD": "APPEND",
    "SPLICE": "LIGATE", "LIGATE": "SPLICE",
    "COMMIT": "TXC_START", "TXC_START": "COMMIT",  # 冻结↔解冻(用TXC_START代)
    "SEEK": "SEEK", "CMP4": "CMP4",  # 自逆
    # 无严格逆: LEN, POLYMERASE, BRANCH4, SET_LABEL, JUMP, TXC_END
}

# ===== G 类 (10xxxx, 16码, 生成物自举,回滚逆) =====
G = {
    0b100000: "BOOTSTRAP",    # 生成物→新指令序列(触发自举)
    0b100001: "EXEC_GEN",     # 执行生成物
    0b100010: "FREEZE",       # 冻结生成物
    0b100011: "THAW",         # 解冻
    0b100100: "LINK",         # 链接生成物
    0b100101: "UNLINK",       # 取消链接
    0b100110: "SEG_START",    # 段开始
    0b100111: "SEG_END",      # 段结束
    0b101000: "OVERLAP",      # 重叠基因(多读框)
    0b101001: "FUTURE_CREATE", # 创建future
    0b101010: "FUTURE_READY", # future就绪
    0b101011: "AWAIT",        # 等待future
    0b101100: "JOIN",         # 等待多future(自逆)
    0b101101: "CANCEL",       # 取消future
    0b101110: "SNAPSHOT",     # 快照
    0b101111: "ROLLBACK",     # 回滚
}

# G 类回滚逆表
G_INVERSE = {
    "FREEZE": "THAW", "THAW": "FREEZE",
    "LINK": "UNLINK", "UNLINK": "LINK",
    "SNAPSHOT": "ROLLBACK", "ROLLBACK": "SNAPSHOT",
    "FUTURE_CREATE": "CANCEL", "CANCEL": "FUTURE_CREATE",
    "JOIN": "JOIN",  # 自逆
    # 无严格逆: BOOTSTRAP(自举单向), EXEC_GEN, SEG_START, SEG_END, OVERLAP, FUTURE_READY, AWAIT
}

# ===== C 类 (11xxxx, 16码, 值类型,不参与执行) =====
C = {
    0b110000: "U8",
    0b110001: "U32",
    0b110010: "I32",
    0b110011: "I64",
    0b110100: "F32",
    0b110101: "F64",
    0b110110: "BOOL",
    0b110111: "CHAR",
    0b111000: "PTR_SHORT",
    0b111001: "PTR_LONG",
    0b111010: "STR",
    0b111011: "COMPLEX",
    0b111100: "NULL",
    0b111101: "UNIT",
    0b111110: "FUTURE",
    0b111111: "EXT",  # 扩展类型,主块携带类型ID
}

# ===== 验证 =====
ALL = {**A, **T, **G, **C}

# 1. 64码全覆盖无重复
assert len(ALL) == 64 and set(ALL.keys()) == set(range(64)), "coverage fail"
print("[1] 64 codes full coverage, no duplicate: OK")

# 2. 高2bit分类正确
for c, name in A.items(): assert (c >> 4) == 0b00, f"{name} not A class"
for c, name in T.items(): assert (c >> 4) == 0b01, f"{name} not T class"
for c, name in G.items(): assert (c >> 4) == 0b10, f"{name} not G class"
for c, name in C.items(): assert (c >> 4) == 0b11, f"{name} not C class"
print("[2] high 2-bit class partition (A=00/T=01/G=10/C=11): OK")

# 3. A类低4bit complement 8对互逆
a_pairs = []
for c in A:
    r = 0b000000 | comp4(c & 0b1111)
    if c < r:
        a_pairs.append((A[c], A[r]))
        assert A[r] is not None
print(f"[3] A class low-4-bit complement: {len(a_pairs)} pairs")
for a, b in a_pairs:
    print(f"      {a} <-> {b}")

# 4. A类每对的complement映射正确
A_INV = {"PUSH":"POP","POP":"PUSH","LOAD_MEM":"STORE_MEM","STORE_MEM":"LOAD_MEM",
    "ADD":"SUB","SUB":"ADD","MUL":"DIV","DIV":"MUL","SHL":"SHR","SHR":"SHL",
    "ROL":"ROR","ROR":"ROL","ALLOC":"FREE","FREE":"ALLOC","COPY":"DELETE","DELETE":"COPY"}
for c, name in A.items():
    r = 0b000000 | comp4(c & 0b1111)
    assert A[r] == A_INV[name], f"A complement mismatch: {name}"
print("[4] A class complement = inverse table: OK")

# 5. T/G逆表自洽(逆的逆=自身)
for inv in [T_INVERSE, G_INVERSE]:
    for k, v in inv.items():
        if v in inv:
            assert inv[v] == k, f"inverse not symmetric: {k}->{v}->{inv.get(v)}"
print("[5] T/G inverse tables symmetric: OK")

# 6. C类16值类型含EXT
assert "EXT" in C.values()
print(f"[6] C class {len(C)} value types with EXT extension: OK")

print("\n=== v2.0 四类编译设计验证通过 ===")
print(f"A类(传统指令): {len(A)}码 = {len(a_pairs)}对complement互逆")
print(f"T类(转录):     {len(T)}码, 逆转录逆表{len(T_INVERSE)}项")
print(f"G类(生成物):   {len(G)}码, 回滚逆表{len(G_INVERSE)}项")
print(f"C类(值类型):   {len(C)}码(含EXT扩展)")
