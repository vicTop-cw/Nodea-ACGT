/// ATGC 数据类型标签（数据段，独立于操作码）
///
/// 来源：SPECS.md v1.0 §2、§3
/// 通过上下文（代码段/数据段）与操作指令区分，不占用操作码空间。
/// 数据段 6 位 = 类型标签；代码段 6 位 = 操作码（见 mbt）。

///|
/// 6 位数据类型标签（数据段）

// ===== 整数类型（§2.1）=====
pub const U8 : Int32 = 0b000000

///|
pub const U16 : Int32 = 0b000001

///|
pub const U32 : Int32 = 0b000010

///|
pub const U64 : Int32 = 0b000011

///|
pub const I8 : Int32 = 0b000100

///|
pub const I16 : Int32 = 0b000101

///|
pub const I32 : Int32 = 0b000110

///|
pub const I64 : Int32 = 0b000111

// ===== 浮点类型（§2.2）=====

///|
pub const F16 : Int32 = 0b001000

///|
pub const F32 : Int32 = 0b001001

///|
pub const F64 : Int32 = 0b001010

///|
pub const BF16 : Int32 = 0b001011

// ===== 指针类型（§2.3）=====

///|
pub const PTR_SHORT : Int32 = 0b010000

///|
pub const PTR_MED : Int32 = 0b010001

///|
pub const PTR_LONG : Int32 = 0b010010

///|
pub const PTR_FULL : Int32 = 0b010011

// ===== 字符串类型（§2.4）=====

///|
pub const STR_NUL : Int32 = 0b011000

///|
pub const STR_LEN8 : Int32 = 0b011001

///|
pub const STR_BLOB : Int32 = 0b011010

// ===== 标量类型（§2.5）=====

///|
pub const BOOL : Int32 = 0b100000

///|
pub const CHAR : Int32 = 0b100001

///|
pub const ENUM : Int32 = 0b100010

///|
pub const HANDLE : Int32 = 0b100011

// ===== 复合类型（§2.6）=====

///|
pub const COMPLEX_F32 : Int32 = 0b101000

///|
pub const COMPLEX_F64 : Int32 = 0b101001

///|
pub const QUAT_F32 : Int32 = 0b101010

///|
pub const QUAT_F64 : Int32 = 0b101011

// ===== 特殊类型（§2.7）=====

///|
pub const NULL : Int32 = 0b110000

///|
pub const TRUE : Int32 = 0b110001

///|
pub const FALSE : Int32 = 0b110010

///|
pub const NAN : Int32 = 0b110011

///|
pub const INF_POS : Int32 = 0b110100

///|
pub const INF_NEG : Int32 = 0b110101

///|
pub const SEP_SEGMENT : Int32 = 0b110110

///|
pub const EXT_MARK : Int32 = 0b110111

// ===== 未来节点类型（§3.3）=====

///|
pub const FUTURE_PENDING : Int32 = 0b111000

///|
pub const FUTURE_RESOLVED : Int32 = 0b111001

///|
pub const FUTURE_FAILED : Int32 = 0b111010

///|
pub const FUTURE_CANCELLED : Int32 = 0b111011

///|
pub const FUTURE_CLOSURE : Int32 = 0b111100

///|
/// 全部数据类型标签
pub fn all_datatypes() -> Array[Int32] {
  [
    U8,
    U16,
    U32,
    U64,
    I8,
    I16,
    I32,
    I64,
    F16,
    F32,
    F64,
    BF16,
    PTR_SHORT,
    PTR_MED,
    PTR_LONG,
    PTR_FULL,
    STR_NUL,
    STR_LEN8,
    STR_BLOB,
    BOOL,
    CHAR,
    ENUM,
    HANDLE,
    COMPLEX_F32,
    COMPLEX_F64,
    QUAT_F32,
    QUAT_F64,
    NULL,
    TRUE,
    FALSE,
    NAN,
    INF_POS,
    INF_NEG,
    SEP_SEGMENT,
    EXT_MARK,
    FUTURE_PENDING,
    FUTURE_RESOLVED,
    FUTURE_FAILED,
    FUTURE_CANCELLED,
    FUTURE_CLOSURE,
  ]
}

///|
/// 验证数据类型标签无重复
pub fn verify_datatypes() -> Bool {
  let all = all_datatypes()
  let seen = Array::make(64, false)
  for dt in all {
    if seen[dt] {
      return false
    }
    seen[dt] = true
  }
  true
}
