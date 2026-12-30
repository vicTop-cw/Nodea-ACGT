/// VERIFY 子码族白盒测试面
test "omega 映射：五态 → status/severity 规则" {
  assert_true(omega_status(Proved) == "pass")
  assert_true(omega_status(Violated) == "fail")
  assert_true(omega_status(Bounded) == "skip")
  assert_true(omega_severity(Violated) == "blocker")
  assert_true(omega_severity(Bounded) == "major")
  assert_true(omega_severity(Unknown) == "minor")
}

test "⊢ 前置断言：holds=proved / !holds=violated" {
  let m = Machine::new()
  m.assert_pre("oblig-1", true, "deps non-empty")
  m.assert_pre("oblig-2", false, "deps empty")
  assert_true(m.verdicts.length() == 2)
  assert_true(m.verdicts[0].status == "pass")
  assert_true(m.verdicts[1].status == "fail")
}

test "⊭ 反驳：结论成立即 violated" {
  let m = Machine::new()
  m.refute("oblig-3", true, "conclusion unexpectedly holds")
  assert_true(m.verdicts[0].status == "fail")
}

test "∀/∃：全称反例即停、存在搜索 witness" {
  let m = Machine::new()
  m.forall("oblig-4", [true, true, false], "forall ready(d)")
  m.exists("oblig-5", [false, true], "exists witness")
  assert_true(m.verdicts[0].status == "fail")
  assert_true(m.verdicts[1].status == "pass")
}

test "预算计量：耗尽降级 $bounded" {
  let m = Machine::new()
  m.budget_check("oblig-6", 3, 5, "within budget")
  m.budget_check("oblig-7", 9, 5, "over budget")
  assert_true(m.verdicts[0].status == "pass")
  assert_true(m.verdicts[1].status == "skip")
}
