/// ATGC 操作码定义（64 条，rc 对偶重排 v2）
///
/// 来源：SPECS.md v1.1 §11
/// rc = reverse + complement: rc(b5b4b3b2b1b0) = ~b0~b1~b2~b3~b4~b5
///
/// 64 操作码分三类：
///   - 13 强互逆对（26 码）：rc(op) 语义严格互逆，MODE_A 保证 rc(L)=逆程序
///   - 8 自逆操作：rc(op)=op，做两次恢复
///   - 15 非互逆配对（30 码）：仅码空间对称，MODE_A 不保证语义互逆

///|
/// 操作码类别
pub enum OpCategory {
  StrongInverse // 强互逆对：rc(op) 严格互逆，MODE_A 保证
  SelfInverse // 自逆：rc(op)=op
  NonInverse // 非互逆：rc 仅码空间对称，不保证语义互逆
}

/// 6 位操作码（代码段）

///|
/// 操作码类别查询
pub fn category(op : Int32) -> OpCategory {
  let c = op
  // 8 自逆槽
  if c == 0b000111 ||
    c == 0b001011 ||
    c == 0b010101 ||
    c == 0b011001 ||
    c == 0b100110 ||
    c == 0b101010 ||
    c == 0b110100 ||
    c == 0b111000 {
    return SelfInverse
  }
  // 13 强互逆对（26 码）
  if c == 0b000000 ||
    c == 0b111111 || // PUSH/POP
    c == 0b000011 ||
    c == 0b001111 || // LOAD_MEM/STORE_MEM
    c == 0b000100 ||
    c == 0b110111 || // COPY/DELETE
    c == 0b000101 ||
    c == 0b010111 || // CLEAR/FILL
    c == 0b000110 ||
    c == 0b100111 || // ADD/SUB
    c == 0b001000 ||
    c == 0b111011 || // MUL/DIV
    c == 0b001001 ||
    c == 0b011011 || // INC/DEC
    c == 0b001101 ||
    c == 0b010011 || // SHL/SHR
    c == 0b001110 ||
    c == 0b100011 || // ROL/ROR
    c == 0b011000 ||
    c == 0b111001 || // READ/WRITE
    c == 0b011110 ||
    c == 0b100001 || // FUTURE_CREATE/FUTURE_CANCEL
    c == 0b101000 ||
    c == 0b111010 || // ALLOC/FREE
    c == 0b101100 ||
    c == 0b110010 { // SNAPSHOT/ROLLBACK
    return StrongInverse
  }
  NonInverse
}

// ===== 强互逆对（13 对，MODE_A 保证）=====

///|
pub const PUSH : Int32 = 0b000000 // 压栈

///|
pub const POP : Int32 = 0b111111 // 出栈

///|
pub const LOAD_MEM : Int32 = 0b000011 // 读内存

///|
pub const STORE_MEM : Int32 = 0b001111 // 写内存

///|
pub const COPY : Int32 = 0b000100 // 复制块

///|
pub const DELETE : Int32 = 0b110111 // 删除块

///|
pub const CLEAR : Int32 = 0b000101 // 清零

///|
pub const FILL : Int32 = 0b010111 // 填充

///|
pub const ADD : Int32 = 0b000110 // 加法

///|
pub const SUB : Int32 = 0b100111 // 减法

///|
pub const MUL : Int32 = 0b001000 // 乘法

///|
pub const DIV : Int32 = 0b111011 // 除法

///|
pub const INC : Int32 = 0b001001 // 自增

///|
pub const DEC : Int32 = 0b011011 // 自减

///|
pub const SHL : Int32 = 0b001101 // 左移

///|
pub const SHR : Int32 = 0b010011 // 右移

///|
pub const ROL : Int32 = 0b001110 // 循环左移

///|
pub const ROR : Int32 = 0b100011 // 循环右移

///|
pub const READ : Int32 = 0b011000 // 读生成物

///|
pub const WRITE : Int32 = 0b111001 // 写生成物

///|
pub const FUTURE_CREATE : Int32 = 0b011110 // 创建 future

///|
pub const FUTURE_CANCEL : Int32 = 0b100001 // 取消 future

///|
pub const ALLOC : Int32 = 0b101000 // 分配

///|
pub const FREE : Int32 = 0b111010 // 释放

///|
pub const SNAPSHOT : Int32 = 0b101100 // 快照

///|
pub const ROLLBACK : Int32 = 0b110010 // 回滚

// ===== 自逆操作（8 个，rc(op)=op）=====

///|
pub const NOT : Int32 = 0b000111 // 按位取反

///|
pub const SWAP : Int32 = 0b001011 // 交换栈顶

///|
pub const NOP : Int32 = 0b010101 // 空操作

///|
pub const XOR : Int32 = 0b011001 // 栈顶 ^= 立即数（自逆）

///|
pub const CMP4 : Int32 = 0b100110 // 四路比较（幂等）

///|
pub const NEG : Int32 = 0b101010 // 取负

///|
pub const CAST : Int32 = 0b110100 // 类型转换

///|
pub const JOIN : Int32 = 0b111000 // 等待多 future

// ===== 非互逆配对（15 对，仅码空间对称，MODE_A 不保证）=====

///|
pub const DUP : Int32 = 0b000001 // 复制栈顶

///|
pub const DROP : Int32 = 0b011111 // 丢弃栈顶

///|
pub const LOAD_IMM : Int32 = 0b000010 // 压立即数

///|
pub const DISCARD : Int32 = 0b101111 // 丢弃生成物

///|
pub const MOD : Int32 = 0b001010 // 取模

///|
pub const OVER : Int32 = 0b101011 // 复制次栈顶

///|
pub const AND : Int32 = 0b001100 // 按位与

///|
pub const OR : Int32 = 0b110011 // 按位或

///|
pub const JUMP : Int32 = 0b010000 // 跳转

///|
pub const BREAK : Int32 = 0b111101 // 中断

///|
pub const JUMP_IF_ZERO : Int32 = 0b010001 // 零跳转

///|
pub const JUMP_IF_NEG : Int32 = 0b011101 // 负跳转

///|
pub const JUMP_IF_POS : Int32 = 0b010010 // 正跳转

///|
pub const CALL : Int32 = 0b101101 // 调用

///|
pub const RETURN : Int32 = 0b010100 // 返回

///|
pub const BRANCH4 : Int32 = 0b110101 // 四路分支

///|
pub const APPEND : Int32 = 0b010110 // 追加生成物

///|
pub const SEEK : Int32 = 0b100101 // 定位游标

///|
pub const LEN : Int32 = 0b011010 // 长度

///|
pub const HALT : Int32 = 0b101001 // 终止

///|
pub const COMMIT : Int32 = 0b011100 // 冻结生成物

///|
pub const MOVE : Int32 = 0b110001 // 块移动

///|
pub const FUTURE_READY : Int32 = 0b100000 // future 就绪

///|
pub const FUTURE_FAIL : Int32 = 0b111110 // future 失败

///|
pub const AWAIT : Int32 = 0b100010 // 等待 future

///|
pub const YIELD : Int32 = 0b101110 // 让出

///|
pub const THEN : Int32 = 0b100100 // future 变换

///|
pub const CATCH : Int32 = 0b110110 // 捕获

///|
pub const TRY : Int32 = 0b110000 // 尝试

///|
pub const THROW : Int32 = 0b111100 // 抛出

///|
/// rc 互补计算 = reverse + complement
/// rc(b5b4b3b2b1b0) = ~b0~b1~b2~b3~b4~b5
pub fn rc(op : Int32) -> Int32 {
  let c = op
  let b0 = c & 1
  let b1 = (c >> 1) & 1
  let b2 = (c >> 2) & 1
  let b3 = (c >> 3) & 1
  let b4 = (c >> 4) & 1
  let b5 = (c >> 5) & 1
  ((1 - b0) << 5) |
  ((1 - b1) << 4) |
  ((1 - b2) << 3) |
  ((1 - b3) << 2) |
  ((1 - b4) << 1) |
  (1 - b5)
}

///|
/// 全部 64 操作码（按码值升序）
pub fn all_opcodes() -> Array[Int32] {
  [
    PUSH,
    DUP,
    LOAD_IMM,
    LOAD_MEM,
    COPY,
    CLEAR,
    ADD,
    NOT,
    MUL,
    INC,
    MOD,
    SWAP,
    AND,
    SHL,
    ROL,
    STORE_MEM,
    JUMP,
    JUMP_IF_ZERO,
    JUMP_IF_POS,
    SHR,
    RETURN,
    NOP,
    APPEND,
    FILL,
    READ,
    XOR,
    LEN,
    DEC,
    COMMIT,
    JUMP_IF_NEG,
    FUTURE_CREATE,
    DROP,
    FUTURE_READY,
    FUTURE_CANCEL,
    AWAIT,
    ROR,
    THEN,
    SEEK,
    CMP4,
    SUB,
    ALLOC,
    HALT,
    NEG,
    OVER,
    SNAPSHOT,
    CALL,
    YIELD,
    DISCARD,
    TRY,
    MOVE,
    ROLLBACK,
    OR,
    CAST,
    BRANCH4,
    CATCH,
    DELETE,
    JOIN,
    WRITE,
    FREE,
    DIV,
    THROW,
    BREAK,
    FUTURE_FAIL,
    POP,
  ]
}

///|
/// 验证操作码表完整性（5 项检查）
pub fn verify_opcode_table() -> Bool {
  let all = all_opcodes()
  // 1. 64 条
  if all.length() != 64 {
    return false
  }
  // 2. 64 码全覆盖无重复
  let seen = Array::make(64, false)
  for op in all {
    if seen[op] {
      return false
    }
    seen[op] = true
  }
  for i in 0..<64 {
    if !seen[i] {
      return false
    }
  }
  // 3. rc 是对合：rc(rc(op)) == op
  for op in all {
    if rc(rc(op)) != op {
      return false
    }
  }
  // 4. 自逆操作 rc(op)==op；强互逆对的 rc 也是强互逆；非互逆对的 rc 也是非互逆
  for op in all {
    match category(op) {
      SelfInverse => if rc(op) != op { return false }
      StrongInverse =>
        match category(rc(op)) {
          StrongInverse => ()
          _ => return false
        }
      NonInverse =>
        match category(rc(op)) {
          NonInverse => ()
          _ => return false
        }
    }
  }
  true
}

///|
/// 自逆操作列表
pub fn self_inverse_ops() -> Array[Int32] {
  [NOT, SWAP, NOP, XOR, CMP4, NEG, CAST, JOIN]
}

///|
/// 强互逆对（返回 13 对，每对 (op, rc(op))）
pub fn strong_inverse_pairs() -> Array[(Int32, Int32)] {
  [
    (PUSH, POP),
    (LOAD_MEM, STORE_MEM),
    (COPY, DELETE),
    (CLEAR, FILL),
    (ADD, SUB),
    (MUL, DIV),
    (INC, DEC),
    (SHL, SHR),
    (ROL, ROR),
    (READ, WRITE),
    (FUTURE_CREATE, FUTURE_CANCEL),
    (ALLOC, FREE),
    (SNAPSHOT, ROLLBACK),
  ]
}
