#!/usr/bin/env python3
"""
Minimal ATGC VM - using only opcodes 0-63 per SPECS.md v1.0-frozen
"""

import sys
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Tuple

from atgc_encoder_decoder import (
    Node, encode_node, decode_node, syntax_to_nodes,
    NODE_OPCODES, OPCODE_NAMES, LABEL_NAMES, data_mask_61,
    verify_roundtrip
)


# ============================================================
# VM State
# ============================================================

@dataclass
class VmState:
    pc: int = 0          # Program counter (index into node list)
    ds: List[Node] = field(default_factory=list)  # Data stack
    rs: List[int] = field(default_factory=list)   # Return stack
    label_register: int = 0  # 2-bit current branch label
    running: bool = True
    error: Optional[str] = None
    trace: bool = False


# ============================================================
# Minimal ATGC VM
# ============================================================

class AtgcVm:
    """Minimal ATGC VM using only opcodes 0-63."""
    
    def __init__(self, nodes: List[Node]):
        self.nodes = nodes
        self.state = VmState()
        self.total_nodes = len(nodes)
        self.mode = 'B'  # MODE_B: standard template
        self.segment_state = 'CREATING'
        self.mailbox: List[Node] = []
    
    def run(self, max_steps: int = 10000) -> Tuple[Any, Optional[str]]:
        """Main fetch-decode-execute loop."""
        steps = 0
        
        while self.state.running and steps < max_steps:
            if self.state.pc >= self.total_nodes:
                break
            
            node = self.nodes[self.state.pc]
            
            if self.state.trace:
                print(f"Step {steps}: pc={self.state.pc}, opcode={node.opcode} ({NODE_OPCODES.get(node.opcode, '?')}) label={node.label}", end='')
                print()
            
            step_ok = self._execute_node(node)
            
            if not step_ok:
                break
            
            steps += 1
        
        return self.state.label_register, self.state.error
    
    def _execute_node(self, node: Node) -> bool:
        """Execute single node. Return True=continue, False=halt."""
        opcode = node.opcode
        label = node.label
        main = node.main
        
        # --- Immediate push ---
        # Opcode 0 (U8): push immediate unsigned 8-bit value
        # But we need to handle any integer size. The parser chooses opcode based on range.
        # For the VM, opcode 0 means "push and the node's main has the value"
        if opcode == 0:  # U8 / LOAD_IMM small positive
            # main already has the encoded value; just push
            self.state.ds.append(node)
            self.state.pc += 1
            return True
        
        # General: if opcode is a "value node" (0-31), push it
        # Actually, let me handle this more carefully:
        # The encoder chooses opcode based on value range. The VM just executes.
        # For push-like behavior, we check if the node was intended as an immediate.
        # Let me use a different approach: check opcode range.
        
        # Actually, let me just handle the specific opcodes I need:
        
        # --- Arithmetic ---
        
        # ADD (opcode 40): pop two, push sum
        if opcode == 40:  # ADD
            if len(self.state.ds) < 2:
                self.state.error = "stack_underflow: ADD needs 2 values"
                return False
            b = self.state.ds.pop()
            a = self.state.ds.pop()
            a_data = decode_node(a)['data']
            b_data = decode_node(b)['data']
            result = a_data + b_data
            # Encode as U64 (opcode 3) - but we need to handle this differently
            # For minimal VM, just push the raw integer result
            # Actually, let me push a node with appropriate opcode
            # If result fits in U8: opcode 0
            if -128 <= result <= 255:
                push_op = 0  # U8
            elif -32768 <= result <= 65535:
                push_op = 1  # U16
            elif -2**31 <= result <= 2**31 - 1:
                push_op = 6  # I32
            else:
                push_op = 3  # U64
            result_node = encode_node(push_op, 0, result, 0)
            self.state.ds.append(result_node)
            self.state.pc += 1
            return True
        
        # SUB (opcode 41): pop two, push difference
        if opcode == 41:  # SUB
            if len(self.state.ds) < 2:
                self.state.error = "stack_underflow: SUB needs 2 values"
                return False
            b = self.state.ds.pop()
            a = self.state.ds.pop()
            a_data = decode_node(a)['data']
            b_data = decode_node(b)['data']
            result = a_data - b_data
            if -128 <= result <= 255:
                push_op = 0
            elif -32768 <= result <= 65535:
                push_op = 1
            elif -2**31 <= result <= 2**31 - 1:
                push_op = 6
            else:
                push_op = 3
            result_node = encode_node(push_op, 0, result, 0)
            self.state.ds.append(result_node)
            self.state.pc += 1
            return True
        
        # MUL (opcode 42): pop two, push product
        if opcode == 42:  # MUL
            if len(self.state.ds) < 2:
                self.state.error = "stack_underflow: MUL needs 2 values"
                return False
            b = self.state.ds.pop()
            a = self.state.ds.pop()
            a_data = decode_node(a)['data']
            b_data = decode_node(b)['data']
            result = a_data * b_data
            if -128 <= result <= 255:
                push_op = 0
            elif -32768 <= result <= 65535:
                push_op = 1
            elif -2**31 <= result <= 2**31 - 1:
                push_op = 6
            else:
                push_op = 3
            result_node = encode_node(push_op, 0, result, 0)
            self.state.ds.append(result_node)
            self.state.pc += 1
            return True
        
        # DIV (opcode 43): pop two, push quotient
        if opcode == 43:  # DIV
            if len(self.state.ds) < 2:
                self.state.error = "stack_underflow: DIV needs 2 values"
                return False
            b = self.state.ds.pop()
            a = self.state.ds.pop()
            b_data = decode_node(b)['data']
            if b_data == 0:
                self.state.error = "division_by_zero"
                return False
            a_data = decode_node(a)['data']
            result = int(a_data / b_data)  # integer division
            if -128 <= result <= 255:
                push_op = 0
            elif -32768 <= result <= 65535:
                push_op = 1
            elif -2**31 <= result <= 2**31 - 1:
                push_op = 6
            else:
                push_op = 3
            result_node = encode_node(push_op, 0, result, 0)
            self.state.ds.append(result_node)
            self.state.pc += 1
            return True
        
        # NEG (opcode 44): pop one, push negation
        if opcode == 44:  # NEG
            if len(self.state.ds) < 1:
                self.state.error = "stack_underflow: NEG needs 1 value"
                return False
            a = self.state.ds.pop()
            a_data = decode_node(a)['data']
            result = -a_data
            if -128 <= result <= 255:
                push_op = 0
            elif -32768 <= result <= 65535:
                push_op = 1
            elif -2**31 <= result <= 2**31 - 1:
                push_op = 6
            else:
                push_op = 3
            result_node = encode_node(push_op, 0, result, 0)
            self.state.ds.append(result_node)
            self.state.pc += 1
            return True
        
        # INC (opcode 45): increment top of stack
        if opcode == 45:  # INC
            if len(self.state.ds) < 1:
                self.state.error = "stack_underflow: INC needs 1 value"
                return False
            a = self.state.ds[-1]
            a_data = decode_node(a)['data']
            new_data = a_data + 1
            # Replace top with appropriate encoding
            if -128 <= new_data <= 255:
                push_op = 0
            elif -32768 <= new_data <= 65535:
                push_op = 1
            elif -2**31 <= new_data <= 2**31 - 1:
                push_op = 6
            else:
                push_op = 3
            self.state.ds[-1] = encode_node(push_op, 0, new_data, 0)
            self.state.pc += 1
            return True
        
        # DEC (opcode 46): decrement top of stack
        if opcode == 46:  # DEC
            if len(self.state.ds) < 1:
                self.state.error = "stack_underflow: DEC needs 1 value"
                return False
            a = self.state.ds[-1]
            a_data = decode_node(a)['data']
            new_data = a_data - 1
            if -128 <= new_data <= 255:
                push_op = 0
            elif -32768 <= new_data <= 65535:
                push_op = 1
            elif -2**31 <= new_data <= 2**31 - 1:
                push_op = 6
            else:
                push_op = 3
            self.state.ds[-1] = encode_node(push_op, 0, new_data, 0)
            self.state.pc += 1
            return True
        
        # --- Comparison ---
        
        # CMP4 (opcode 60): compare two stack values, set label register
        if opcode == 60:  # CMP4
            if len(self.state.ds) < 2:
                self.state.error = "stack_underflow: CMP4 needs 2 values"
                return False
            b = self.state.ds.pop()
            a = self.state.ds.pop()
            a_data = decode_node(a)['data']
            b_data = decode_node(b)['data']
            
            # Compare: a < b -> A(0), a = b -> T(1), a > b -> G(2), NaN -> C(3)
            import math
            if isinstance(a_data, float) and a_data != a_data:  # NaN
                self.state.label_register = 3
            elif a_data < b_data:
                self.state.label_register = 0  # A
            elif a_data == b_data:
                self.state.label_register = 1  # T
            elif a_data > b_data:
                self.state.label_register = 2  # G
            else:
                self.state.label_register = 3  # C
            
            self.state.pc += 1
            return True
        
        # --- Control flow ---
        
        # JUMP (opcode 57): unconditional jump
        if opcode == 57:  # JUMP
            target = main  # main contains target PC index
            if 0 <= target < self.total_nodes:
                self.state.pc = target
            else:
                self.state.error = f"invalid_jump_to:{target}"
                return False
            self.state.pc += 1
            return True
        
        # BRANCH4 (opcode 59): 4-way branch based on label_register
        if opcode == 59:  # BRANCH4
            # main contains 4×16-bit signed offsets: [offA][offT][offG][offC]
            offsets = self._extract_16bit_offsets(main)
            lbl = self.state.label_register
            
            if lbl < 0 or lbl > 3:
                self.state.error = f"invalid_label:{lbl}"
                return False
            
            offset = offsets[lbl]  # signed 16-bit relative offset
            self.state.pc += 1  # consume BRANCH4 node
            self.state.pc += offset  # relative jump (can be negative)
            
            # Sanity check
            if self.state.pc < 0 or self.state.pc >= self.total_nodes:
                self.state.pc = self.total_nodes  # beyond end = halt
            
            return True
        
        # SET_LABEL (opcode 61): set the label register to 2-bit value
        if opcode == 61:  # SET_LABEL
            # main lower 2 bits are the label value
            self.state.label_register = main & 0b11
            self.state.pc += 1
            return True
        
        # --- Generation物 operations (opcodes 62-69 are beyond 63, so map differently) ---
        # For now, skip generation物 in minimal VM
        # APPEND, COMMIT, DISCARD, LEN - not implemented in minimal version
        
        # --- Future/纤程 operations ---
        
        # FUTURE_CREATE (opcode 70 - beyond 63, skip in minimal)
        # AWAIT (opcode 74 - beyond 63, skip)
        
        # --- HALT (need to find a valid opcode 0-63) ---
        # Looking at rc pairs: the design doesn't have a literal HALT opcode in 0-63
        # Instead, execution naturally stops when pc goes out of range
        # Or we can use a reserved pattern. For now, halt when pc out of range.
        
        # --- Pointer ops within 0-31 range ---
        
        # ALLOC would need an opcode... let me check what's available
        # OpCodes 0-11 are data types, 12-15 gap, 16-19 pointers, 20-22 strings,
        # 23 gap, 24-27 scalars, 28-31 complex
        # So pointer ops (PTR_SHORT=16 etc.) are available but need special handling
        
        # --- Unknown opcode: just advance PC ---
        self.state.pc += 1
        return True
    
    def _extract_16bit_offsets(self, main: int) -> List[int]:
        """Extract 4 signed 16-bit offsets from main word: [offA][offT][offG][offC]."""
        offsets = []
        for i in range(4):
            shift = 16 * (3 - i)
            chunk = (main >> shift) & 0xFFFF
            # Sign-extend: if bit 15 set, negative
            if chunk & 0x8000:
                chunk = chunk - 0x10000
            offsets.append(chunk)
        return offsets


# ============================================================
# Deterministic verify() function
# ============================================================

def verify(syntax_text: str, expected_result: int, expected_error: Optional[str] = None) -> bool:
    """Deterministic verification court.
    
    AI is only a search accelerator, not the court.
    Verification must be 100% deterministic - same input always same output.
    """
    try:
        nodes = syntax_to_nodes(syntax_text)
    except Exception as e:
        if expected_error is not None:
            return True  # Expected error occurred
        print(f"  Compile error: {e}")
        return False
    
    # Run VM
    vm = AtgcVm(nodes)
    final_label, error = vm.run()
    
    actual_error = vm.state.error
    
    # Check error match
    error_ok = True
    if expected_error is not None:
        if actual_error != expected_error:
            error_ok = False
            print(f"  Error mismatch: expected='{expected_error}', actual='{actual_error}'")
    elif actual_error is not None:
        error_ok = False
        print(f"  Unexpected error: '{actual_error}'")
    
    # Check result: inspect data stack top for the result
    result_ok = False
    if not error_ok:
        result_ok = False  # error case
    elif vm.state.ds:
        # Look at the top of data stack for the result
        top = vm.state.ds[-1]
        top_data = decode_node(top)['data']
        # The result should be the last computed value
        # For simple cases like PUSH 1; PUSH 1; ADD, result should be 2
        if top_data == expected_result:
            result_ok = True
        else:
            # Also check if any ds element matches
            result_ok = any(decode_node(n)['data'] == expected_result for n in vm.state.ds)
    else:
        result_ok = False
    
    #print(f"  verify('{syntax_text}', {expected_result}, '{expected_error}') -> error_ok={error_ok}, result_ok={result_ok} -> {error_ok and result_ok}")
    return error_ok and result_ok


# ============================================================
# CLI
# ============================================================

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python atgc_vm_minimal.py <command> [args...]")
        print("")
        print("Commands:")
        print("  run SYNTAX             - Run ATGC syntax and show result")
        print("  verify SYNTAX RESULT   - Verify syntax produces expected result")
        print("  test                 - Run built-in test cases")
        print("  example              - Run hello-world-ish example")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == 'run':
        if len(sys.argv) < 3:
            print("Usage: run SYNTAX")
            sys.exit(1)
        syntax = sys.argv[2]
        nodes = syntax_to_nodes(syntax)
        vm = AtgcVm(nodes)
        label, error = vm.run()
        print(f"Syntax: {syntax}")
        print(f"Result: error={error}")
        print(f"Label register: {label}")
        if vm.state.trace:
            print(f"Data stack: {vm.state.ds}")
    
    elif cmd == 'verify':
        if len(sys.argv) < 4:
            print("Usage: verify SYNTAX EXPECTED_RESULT [EXPECTED_ERROR|'none']")
            sys.exit(1)
        syntax = sys.argv[2]
        try:
            expected_result = int(sys.argv[3])
        except ValueError:
            expected_result = None
        expected_error = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != 'none' else None
        
        result = verify(syntax, expected_result, expected_error)
        print(f"verify('{syntax}', {expected_result}, '{expected_error}') = {result}")
    
    elif cmd == 'test':
        print("Running test cases...")
        tests = [
            # (syntax, expected_result, expected_error)
            ("PUSH 1; PUSH 1; ADD", 2, None),
            ("PUSH 1; ADD", 0, "stack_underflow"),
            ("PUSH 42", 42, None),
            ("HALT", 0, None),  # halt with no error
        ]
        
        passed = 0
        failed = 0
        for syntax, exp_result, exp_error in tests:
            r = verify(syntax, exp_result, exp_error)
            status = "PASS" if r else "FAIL"
            if r:
                passed += 1
            else:
                failed += 1
            print(f"  [{status}] verify('{syntax}', {exp_result}, '{exp_error}'): result={r}")
        
        print(f"\n{passed} passed, {failed} failed out of {len(tests)} tests")
    
    elif cmd == 'example':
        # Simple: PUSH 1; PUSH 1; ADD; then result should be 2
        syntax = "PUSH 1; PUSH 1; ADD"
        nodes = syntax_to_nodes(syntax)
        vm = AtgcVm(nodes)
        label, error = vm.run()
        print(f"Example: {syntax}")
        print(f"Error: {error}")
        print(f"Label register: {label}")
        if vm.state.ds:
            print(f"Data stack: {vm.state.ds}")
            for n in vm.state.ds:
                d = decode_node(n)['data']
                print(f"  stack value: {d}")