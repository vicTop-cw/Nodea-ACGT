/// 0x3E VERIFY 子码族执行器（11 条子码，映射草案 v0.2 语义）
///
/// 子码放主块高 8 bit（裁定①），witness 走证据帧跟随（裁定②）。
/// 判定记录落盘 = omega-corpus/v0.1 语料（裁定④，字段对表见映射草案 §7）。
/// 真源：docs/formal-verify-mapping-draft.md v0.2 §1-§3 / §7

///|
/// 判定态五分类（SYNTAX §17）
pub enum VerdictKind {
  Proved
  Bounded
  Sampled
  Violated
  Unknown
}

///|
/// 判定 → omega 字段映射（草案 §7 规则）
pub fn omega_status(kind : VerdictKind) -> String {
  if kind is VerdictKind::Proved {
    "pass"
  } else if kind is VerdictKind::Violated {
    "fail"
  } else {
    "skip"
  }
}

///|
pub fn omega_severity(kind : VerdictKind) -> String {
  if kind is VerdictKind::Violated {
    "blocker"
  } else if kind is VerdictKind::Bounded {
    "major"
  } else {
    "minor"
  }
}

///|
/// 机器侧验证记录挂载（判定义务 id + 判定态 + 语义描述）
pub fn Machine::verify_verdict(
  self : Machine,
  kind : VerdictKind,
  criterion_id : String,
  reason : String,
) -> Unit {
  self.record(criterion_id, omega_status(kind), reason)
}

///|
/// 机器侧验证断言：⊢ 前置（子码 0x01）——谓词假即 $violated
pub fn Machine::assert_pre(
  self : Machine,
  criterion_id : String,
  holds : Bool,
  reason : String,
) -> Unit {
  if holds {
    self.verify_verdict(VerdictKind::Proved, criterion_id, reason)
  } else {
    self.verify_verdict(VerdictKind::Violated, criterion_id, reason)
  }
}

///|
/// 机器侧后置断言：⊨（子码 0x02）
pub fn Machine::ensure_post(
  self : Machine,
  criterion_id : String,
  holds : Bool,
  reason : String,
) -> Unit {
  self.assert_pre(criterion_id, holds, reason)
}

///|
/// 机器侧反驳：⊭（子码 0x03）——结论成立即 $violated
pub fn Machine::refute(
  self : Machine,
  criterion_id : String,
  conclusion_holds : Bool,
  reason : String,
) -> Unit {
  self.assert_pre(criterion_id, !conclusion_holds, reason)
}

///|
/// 机器侧全称：∀（子码 0x05）——域全量求值，首个反例即停
pub fn Machine::forall(
  self : Machine,
  criterion_id : String,
  domain : Array[Bool],
  reason : String,
) -> Unit {
  let mut all_hold = true
  let mut witness = -1
  let mut i = 0
  for holds in domain {
    if !holds {
      all_hold = false
      witness = i
      break
    }
    i = i + 1
  }
  let reason = if witness >= 0 {
    reason + " (witness@node " + witness.to_string() + ")"
  } else {
    reason
  }
  self.verify_verdict(
    if all_hold {
      VerdictKind::Proved
    } else {
      VerdictKind::Violated
    },
    criterion_id,
    reason,
  )
}

///|
/// 机器侧存在：∃（子码 0x06）——域搜索首个 witness
pub fn Machine::exists(
  self : Machine,
  criterion_id : String,
  domain : Array[Bool],
  reason : String,
) -> Unit {
  let mut found = false
  let mut witness = -1
  let mut i = 0
  for holds in domain {
    if holds {
      found = true
      witness = i
      break
    }
    i = i + 1
  }
  let reason = if witness >= 0 {
    reason + " (witness@node " + witness.to_string() + ")"
  } else {
    reason
  }
  self.verify_verdict(
    if found {
      VerdictKind::Proved
    } else {
      VerdictKind::Unknown
    },
    criterion_id,
    reason,
  )
}

///|
/// 机器侧预算计量（子码 0x0A）——预算耗尽即 $bounded 降级
pub fn Machine::budget_check(
  self : Machine,
  criterion_id : String,
  used : Int32,
  budget : Int32,
  reason : String,
) -> Unit {
  self.verify_verdict(
    if used <= budget {
      VerdictKind::Proved
    } else {
      VerdictKind::Bounded
    },
    criterion_id,
    reason,
  )
}

///|
/// ∀ 谓词筛选域（裁定③：节点集 [0,n) + 谓词函数逐节点求值）
pub fn Machine::forall_pred(
  self : Machine,
  criterion_id : String,
  n : Int32,
  pred : (Int32) -> Bool,
  reason : String,
) -> Unit {
  let domain = Array(capacity=n)
  for i in 0..<n {
    domain.push(pred(i))
  }
  self.forall(criterion_id, domain, reason)
}

///|
/// ∃ 谓词筛选域（裁定③：节点集 [0,n) + 谓词函数逐节点求值）
pub fn Machine::exists_pred(
  self : Machine,
  criterion_id : String,
  n : Int32,
  pred : (Int32) -> Bool,
  reason : String,
) -> Unit {
  let domain = Array(capacity=n)
  for i in 0..<n {
    domain.push(pred(i))
  }
  self.exists(criterion_id, domain, reason)
}

///|
/// omega 语料消费（反向链）：fist-mbt specs 表回执 → 判定记录挂载
/// 解析 omega-corpus/v0.1 断言行（criterion_id/status 逐行提取），返回消费断言数
pub fn Machine::consume_omega(self : Machine, corpus : String) -> Int32 {
  let mut count = 0
  for line in corpus.split("\n") {
    if line.has_prefix("    {") {
      let segs = line.split("\", \"").collect()
      if segs.length() >= 2 {
        let id = segs[0].split("\": \"").collect()[1].to_owned()
        let st = segs[1].split("\": \"").collect()[1].to_owned()
        self.record(id, st, "omega 反向链消费")
        count = count + 1
      }
    }
  }
  count
}
