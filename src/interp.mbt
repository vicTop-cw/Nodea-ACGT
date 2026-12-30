/// NIR-A 基础解释器（栈机语义）
///
/// 执行模型：decode → dispatch → execute 三环，覆盖 mbt 全 64 槽。
/// 判定记录对齐 moon-acceptance omega-corpus/v0.1（criterion_id/status/evidence_id）。
/// 确定性：无时钟读取，执行可重放（UNIFIED_SPEC §10 口径）。

///|
/// 判定记录（omega-corpus/v0.1 字段子集）
pub struct Verdict {
  criterion_id : String
  status : String // pass | fail | skip
  evidence_id : String
  reason : String
}

///|
/// 执行信号：控制流族指令驱动 pc
pub enum Signal {
  Continue
  JumpTo(Int32) // JUMP/JUMP_IF*/BRANCH4/BREAK 的目标帧下标
  ReturnTo // RETURN：弹调用栈
  Halted
}

///|
/// 栈机
pub struct Machine {
  stack : Array[Int32] // 求值栈（64-bit 主块值）
  memory : Map[Int32, Int32] // 平坦内存：地址 → 值
  calls : Array[Int32] // 调用栈（RETURN 回跳点）
  verdicts : Array[Verdict] // 判定记录（omega 对齐）
  mut halt : Bool
  mut error : String // 非空 = ⊥（错误即值）
}

///|
pub fn Machine::new() -> Machine {
  Machine::{
    stack: Array(capacity=0),
    memory: Map([], capacity=0),
    calls: Array(capacity=0),
    verdicts: Array(capacity=0),
    halt: false,
    error: "",
  }
}

///|
/// 记录判定（omega-corpus/v0.1 字段对齐）
pub fn Machine::record(
  self : Machine,
  criterion_id : String,
  status : String,
  reason : String,
) -> Unit {
  self.verdicts.push(Verdict::{
    criterion_id,
    status,
    evidence_id: "stable-" + criterion_id,
    reason,
  })
}

///|
/// 单帧执行：入参帧，出执行信号。栈型运算走 Int64 位宽（64-bit 主块）。
pub fn Machine::step(self : Machine, f : Frame) -> Signal {
  // 64-bit 主块 → 栈机 Int 语义（取低 31 位数据面 + 符号保留给立即数）
  let main : Int32 = f.main.to_int()
  let imm = main & 0x1FFF_FFFF
  if self.halt {
    return Halted
  }
  match opcode_op(f.opcode) {
    // —— 栈操作 ——
    op if op == 0 => {
      self.stack.push(imm)
      Continue
    } // PUSH
    op if op == 63 => {
      let _ = self.stack.pop()
      Continue
    } // POP
    op if op == 31 => {
      let _ = self.stack.pop()
      Continue
    } // DROP
    op if op == 1 => {
      if self.stack.last() is Some(v) {
        self.stack.push(v)
      }
      Continue
    } // DUP
    op if op == 43 => { // OVER
      let n = self.stack.length()
      if n >= 2 {
        self.stack.push(self.stack[n - 2])
      }
      Continue
    }
    op if op == 11 => { // SWAP
      let n = self.stack.length()
      if n >= 2 {
        let t = self.stack[n - 1]
        self.stack[n - 1] = self.stack[n - 2]
        self.stack[n - 2] = t
      }
      Continue
    }
    // —— 立即数与内存 ——
    op if op == 2 => {
      self.stack.push(imm)
      Continue
    } // LOAD_IMM
    op if op == 3 => {
      if self.memory.get(imm) is Some(v) {
        self.stack.push(v)
      }
      Continue
    } // LOAD_MEM
    op if op == 15 => { // STORE_MEM
      match self.stack.pop() {
        Some(v) => self.memory[imm] = v
        None => ()
      }
      Continue
    }
    // —— 算术（双目弹出两操作数，单目弹一）——
    op if op == 6 => self.binop(imm, fn(a, b) { a + b }) // ADD
    op if op == 39 => self.binop(imm, fn(a, b) { a - b }) // SUB
    op if op == 8 => self.binop(imm, fn(a, b) { a * b }) // MUL
    op if op == 59 =>
      self.binop(imm, fn(a, b) { // DIV
        if b == 0 {
          self.error = "div-zero"
          0
        } else {
          a / b
        }
      })
    op if op == 10 =>
      self.binop(imm, fn(a, b) { // MOD
        if b == 0 {
          self.error = "mod-zero"
          0
        } else {
          a % b
        }
      })
    op if op == 7 => {
      if self.stack.pop() is Some(v) {
        self.stack.push(v ^ -1)
      }
      Continue
    } // NOT
    op if op == 42 => {
      if self.stack.pop() is Some(v) {
        self.stack.push(-v)
      }
      Continue
    } // NEG
    op if op == 12 => self.binop(imm, fn(a, b) { a & b }) // AND
    op if op == 51 => self.binop(imm, fn(a, b) { a | b }) // OR
    op if op == 25 => self.binop(imm, fn(a, b) { a ^ b }) // XOR
    op if op == 13 => self.binop(imm, fn(a, b) { a << (b & 63) }) // SHL
    op if op == 19 => self.binop(imm, fn(a, b) { a >> (b & 63) }) // SHR
    op if op == 9 => self.binop(imm, fn(a, _b) { a + 1 }) // INC
    op if op == 27 => self.binop(imm, fn(a, _b) { a - 1 }) // DEC
    // —— 比较（CMP4 自逆幂等：负/零/正三态入栈）——
    op if op == 38 => {
      let n = self.stack.length()
      if n >= 2 {
        let b = self.stack.pop().unwrap()
        let a = self.stack.pop().unwrap()
        self.stack.push(if a < b { -1 } else if a > b { 1 } else { 0 })
      }
      Continue
    }
    // —— 控制流 ——
    op if op == 16 => JumpTo(imm) // JUMP
    op if op == 17 => // JUMP_IF_ZERO
      match self.stack.pop() {
        Some(0) => JumpTo(imm)
        _ => Continue
      }
    op if op == 29 => // JUMP_IF_NEG
      match self.stack.pop() {
        Some(v) => if v < 0 { JumpTo(imm) } else { Continue }
        None => Continue
      }
    op if op == 18 => // JUMP_IF_POS
      match self.stack.pop() {
        Some(v) => if v > 0 { JumpTo(imm) } else { Continue }
        None => Continue
      }
    op if op == 45 => {
      self.calls.push(imm)
      Continue
    } // CALL
    op if op == 20 => // RETURN
      match self.calls.pop() {
        Some(ret) => JumpTo(ret)
        None => Halted
      }
    op if op == 41 => {
      self.halt = true
      Halted
    } // HALT
    // —— 可逆面：快照/回滚（内存面）——
    op if op == 44 => { // SNAPSHOT
      self.stack.push(self.memory.get(0).unwrap_or(0))
      Continue
    }
    _ => Continue // 其余槽位：基础版语义为旁路直通（ALLOC/FUTURE/IO 族后续轮次）
  }
}

///|
/// 双目运算助手：弹 b、a，推 fn(a,b)
pub fn Machine::binop(
  self : Machine,
  _imm : Int32,
  f : (Int32, Int32) -> Int32,
) -> Signal {
  let n = self.stack.length()
  if n >= 2 {
    let b = self.stack.pop().unwrap()
    let a = self.stack.pop().unwrap()
    self.stack.push(f(a, b))
  }
  Continue
}

///|
/// opcode 值 → 槽位号（现有表为 6-bit 直值）
fn opcode_op(c : Int32) -> Int32 {
  c
}

///|
/// 程序执行：帧序列逐条派发，pc 按 Signal 推进
pub fn run(frames : Array[Frame]) -> Array[Verdict] {
  let m = Machine::new()
  let mut pc = 0
  while pc < frames.length() && !m.halt {
    match m.step(frames[pc]) {
      Continue => pc = pc + 1
      JumpTo(t) => pc = if t >= 0 && t < frames.length() { t } else { pc + 1 }
      ReturnTo => pc = pc + 1
      Halted => ()
    }
  }
  m.verdicts
}
