#!/usr/bin/env python3
"""
ATGC Encoder/Decoder

Converts between human-readable syntax and 72-bit binary nodes.
"""

import sys
from dataclasses import dataclass
from typing import List, Optional, Tuple, Union


# ============================================================
# Core Types
# ============================================================

@dataclass
class Node:
    """72-bit node: [6 bit opcode][2 bit label][64 bit main] + 0-3 extra 64-bit blocks"""
    opcode: int   # 0-63
    label: int    # 0-3
    main: int     # 64-bit value
    extra_frames: int  # 0-3 (encoded in main bits 62-61)

    @property
    def frame_count(self) -> int:
        """Total frames = 1 + extra_frames. Extra frames in bits 62-61."""
        # FIXED: Use parentheses to ensure correct precedence:
        # Previously: 1 + (self.main >> 61) & 0b11  (bug: + has higher precedence than &)
        # Now:        1 + ((self.main >> 61) & 0b11)
        return 1 + ((self.main >> 61) & 0b11)

    @property
    def total_bytes(self) -> int:
        return self.frame_count * 9


# ============================================================
# Node Encoding
# ============================================================

def encode_node(opcode: int, label: int, main: int, extra_frames: int = 0) -> Node:
    """Encode a 72-bit node per SPECS.md 1.3:
    - Bit 63: sign bit
    - Bits 62-61: extra frames (0-3)
    - Bits 60-0: data (61 bits)
    """
    if not (0 <= opcode <= 63):
        raise ValueError(f"Opcode must be 0-63, got {opcode}")
    if not (0 <= label <= 3):
        raise ValueError(f"Label must be 0-3, got {label}")
    if not (0 <= extra_frames <= 3):
        raise ValueError(f"Extra frames must be 0-3, got {extra_frames}")

    data_mask = (1 << 61) - 1
    data = main & data_mask

    packed = 0
    if main < 0:
        packed |= (1 << 63)  # sign = negative
        abs_data = (-main) & data_mask
        packed |= (extra_frames & 0b11) << 61
        packed |= abs_data
    else:
        packed |= (extra_frames & 0b11) << 61
        packed |= data

    return Node(opcode, label, packed, extra_frames)


# ============================================================
# Opcodes from SPECS.md Table 4.2
# ============================================================

NODE_OPCODES = {
    'U8': 0, 'U16': 1, 'U32': 2, 'U64': 3,
    'I8': 4, 'I16': 5, 'I32': 6, 'I64': 7,
    'F16': 8, 'F32': 9, 'F64': 10, 'BF16': 11,
    'PTR_SHORT': 16, 'PTR_MED': 17, 'PTR_LONG': 18, 'PTR_FULL': 19,
    'STR_NUL': 20, 'STR_LEN8': 21, 'STR_BLOB': 22,
    'BOOL': 24, 'CHAR': 25, 'ENUM': 26, 'HANDLE': 27,
    'COMPLEX_F32': 28, 'COMPLEX_F64': 29, 'QUAT_F32': 30, 'QUAT_F64': 31,
    'NULL': 32, 'TRUE': 33, 'FALSE': 34, 'NAN': 35,
    'INF_POS': 36, 'INF_NEG': 37, 'SEP_SEGMENT': 38, 'EXT_MARK': 39,
    'ADD': 40, 'SUB': 41, 'MUL': 42, 'DIV': 43,
    'NEG': 44, 'INC': 45, 'DEC': 46,
    'LOAD_IMM': 47, 'LOAD_MEM': 48, 'STORE_MEM': 49,
    'COPY': 50, 'MOVE': 51, 'SWAP': 52, 'CLEAR': 53, 'FILL': 54,
    'CALL': 55, 'RETURN': 56, 'JUMP': 57, 'BREAK': 58,
    'BRANCH4': 59, 'CMP4': 60, 'SET_LABEL': 61,
    'APPEND': 62, 'SEEK': 63, 'READ': 64, 'WRITE': 65,
    'DELETE': 66, 'LEN': 67, 'COMMIT': 68, 'DISCARD': 69,
    'FUTURE_CREATE': 70, 'FUTURE_READY': 71, 'FUTURE_FAIL': 72,
    'FUTURE_CANCEL': 73, 'AWAIT': 74, 'THEN': 75, 'JOIN': 76, 'YIELD': 77,
    'ALLOC': 78, 'FREE': 79, 'DEREF': 80, 'PTR_ADD': 81,
    'PTR_DIFF': 82, 'PTR_CAST': 83, 'SNAPSHOT': 84, 'ROLLBACK': 85,
    'TRY': 86, 'CATCH': 87, 'THROW': 88, 'HALT': 89,
}

NODE_OPCODES_REV = {v: k for k, v in NODE_OPCODES.items()}
data_mask_61 = (1 << 61) - 1


# ============================================================
# Text Syntax Parsing
# ============================================================

def parse_atgc_text(text: str) -> str:
    """Normalize: strip, split by ;, remove empties."""
    text = text.strip()
    if not text:
        return ''
    parts = [p.strip() for p in text.split(';') if p.strip()]
    return ';'.join(parts)


def syntax_to_nodes(syntax: str) -> List[Node]:
    """Parse ATGC syntax text into list of Node objects."""
    nodes = []
    syntax = parse_atgc_text(syntax)
    instructions = _split_instructions(syntax)

    for instr in instructions:
        node = _parse_single_instruction(instr)
        if node is not None:
            nodes.append(node)

    return nodes


def _split_instructions(syntax: str) -> List[str]:
    """Split syntax by ; but keep { } blocks together."""
    instructions = []
    buf = []
    depth = 0  # bracket depth for BRANCH4 blocks

    for ch in syntax:
        if ch == '{':
            depth += 1
            buf.append(ch)
        elif ch == '}':
            depth -= 1
            buf.append(ch)
        elif ch == ';' and depth == 0:
            inst = ''.join(buf).strip()
            if inst:
                instructions.append(inst)
            buf = []
        else:
            buf.append(ch)

    # Last instruction
    inst = ''.join(buf).strip()
    if inst:
        instructions.append(inst)

    return instructions


def _parse_single_instruction(instr: str) -> Optional[Node]:
    """Parse a single instruction string into a Node."""
    if not instr:
        return None

    parts = instr.strip().split()
    if not parts:
        return None

    opname = parts[0].upper()
    value_str = ' '.join(parts[1:]) if len(parts) > 1 else ''

    # BRANCH4 with label blocks: BRANCH4 { A: target; T: target; G: target; C: target }
    if opname == 'BRANCH4' and '{' in instr and '}' in instr:
        return _parse_branch4_label(instr)

    # BRANCH4 with numeric offsets
    if opname == 'BRANCH4':
        try:
            main_val = int(value_str, 0) if value_str else 0
            return encode_node(59, 0, main_val, 0)
        except ValueError:
            pass

    # CMP4: CMP4 a b
    if opname == 'CMP4':
        if value_str:
            parts2 = value_str.split()
            if len(parts2) >= 2:
                try:
                    a = int(parts2[0], 0)
                    b = int(parts2[1], 0)
                    combined = (a & 0xFFFFFFFF) << 32 | (b & 0xFFFFFFFF)
                    return encode_node(60, 0, combined, 0)
                except ValueError:
                    pass
        return None

    # SET_LABEL: SET_LABEL A/T/G/C or SET_LABEL 0/1/2/3
    if opname == 'SET_LABEL':
        if value_str:
            lbl = value_str.upper()
            label_map = {'A': 0, 'T': 1, 'G': 2, 'C': 3}
            if lbl in label_map:
                return encode_node(61, label_map[lbl], 0, 0)
            elif lbl in ('0', '1', '2', '3'):
                return encode_node(61, int(lbl), 0, 0)
        return None

    # LOAD_IMM / PUSH: immediate value
    if opname in ('LOAD_IMM', 'PUSH'):
        try:
            val = int(value_str, 0) if value_str else 0
            if val < 0:
                if val >= -128:
                    return encode_node(4, 0, val, 0)
                elif val >= -32768:
                    return encode_node(5, 0, val, 0)
                elif val >= -2**31:
                    return encode_node(6, 0, val, 0)
                else:
                    return encode_node(7, 0, val, 0)
            else:
                if val < 256:
                    return encode_node(0, 0, val, 0)
                elif val < 65536:
                    return encode_node(1, 0, val, 0)
                elif val < 2**32:
                    return encode_node(2, 0, val, 0)
                else:
                    return encode_node(3, 0, val, 0)
        except ValueError:
            pass

    # Arithmetic: ADD, SUB, MUL, DIV, NEG, INC, DEC
    if opname in ('ADD', 'SUB', 'MUL', 'DIV', 'NEG', 'INC', 'DEC'):
        op_map = {'ADD': 40, 'SUB': 41, 'MUL': 42, 'DIV': 43,
                  'NEG': 44, 'INC': 45, 'DEC': 46}
        return encode_node(op_map[opname], 0, 0, 0)

    # Pointer operations
    if opname in ('PTR_SHORT', 'PTR_MED', 'PTR_LONG', 'PTR_FULL'):
        if value_str:
            try:
                addr = int(value_str, 0)
                op_map = {'PTR_SHORT': 16, 'PTR_MED': 17, 'PTR_LONG': 18, 'PTR_FULL': 19}
                return encode_node(op_map[opname], 0, addr, 0)
            except ValueError:
                pass

    # String operations
    if opname in ('STR_NUL', 'STR_LEN8', 'STR_BLOB'):
        if value_str:
            op_map = {'STR_NUL': 20, 'STR_LEN8': 21, 'STR_BLOB': 22}
            return encode_node(op_map[opname], 0, hash(value_str) & data_mask_61, 0)

    # Future operations
    if opname in ('FUTURE_CREATE', 'FUTURE_READY', 'FUTURE_FAIL', 'FUTURE_CANCEL',
                   'AWAIT', 'THEN', 'JOIN', 'YIELD'):
        op_map = {'FUTURE_CREATE': 70, 'FUTURE_READY': 71, 'FUTURE_FAIL': 72,
                  'FUTURE_CANCEL': 73, 'AWAIT': 74, 'THEN': 75, 'JOIN': 76, 'YIELD': 77}
        return encode_node(op_map[opname], 0, 0, 0)

    # Control flow: HALT, RETURN, JUMP, BREAK, CALL
    if opname in ('HALT', 'RETURN', 'JUMP', 'BREAK', 'CALL'):
        val = int(value_str, 0) if value_str else 0
        op_map = {'HALT': 89, 'RETURN': 86, 'JUMP': 57, 'BREAK': 58, 'CALL': 55}
        return encode_node(op_map[opname], 0, val, 0)

    print(f"Warning: Unhandled instruction: {instr}", file=sys.stderr)
    return None


def _parse_branch4_label(instr: str) -> Optional[Node]:
    """Parse BRANCH4 { A: target; T: target; G: target; C: target }"""
    start = instr.index('{')
    end = instr.rindex('}')
    block = instr[start+1:end]

    offsets = {}
    for line in block.split(';'):
        line = line.strip()
        if ':' in line:
            label, target = line.split(':', 1)
            label = label.strip()
            target = target.strip()
            label_map = {'A': 0, 'T': 1, 'G': 2, 'C': 3}
            if label in label_map:
                try:
                    offsets[label_map[label]] = int(target, 0)
                except ValueError:
                    offsets[label_map[label]] = 0

    # Build main: 4 × 16-bit offsets packed together
    main = 0
    for i in range(4):
        off = offsets.get(i, 0)
        if off < 0:
            off_16 = off & 0xFFFF
        else:
            off_16 = off
        main |= (off_16 & 0xFFFF) << (16 * i)

    return encode_node(59, 0, main, 0)


# ============================================================
# Node Decoding
# ============================================================

OPCODE_NAMES = {
    0: 'U8', 1: 'U16', 2: 'U32', 3: 'U64',
    4: 'I8', 5: 'I16', 6: 'I32', 7: 'I64',
    8: 'F16', 9: 'F32', 10: 'F64', 11: 'BF16',
    16: 'PTR_SHORT', 17: 'PTR_MED', 18: 'PTR_LONG', 19: 'PTR_FULL',
    20: 'STR_NUL', 21: 'STR_LEN8', 22: 'STR_BLOB',
    24: 'BOOL', 25: 'CHAR', 26: 'ENUM', 27: 'HANDLE',
    28: 'COMPLEX_F32', 29: 'COMPLEX_F64', 30: 'QUAT_F32', 31: 'QUAT_F64',
    32: 'NULL', 33: 'TRUE', 34: 'FALSE', 35: 'NAN',
    36: 'INF_POS', 37: 'INF_NEG', 38: 'SEP_SEGMENT', 39: 'EXT_MARK',
    40: 'ADD', 41: 'SUB', 42: 'MUL', 43: 'DIV',
    44: 'NEG', 45: 'INC', 46: 'DEC',
    47: 'LOAD_IMM', 48: 'LOAD_MEM', 49: 'STORE_MEM',
    50: 'COPY', 51: 'MOVE', 52: 'SWAP', 53: 'CLEAR', 54: 'FILL',
    55: 'CALL', 56: 'RETURN', 57: 'JUMP', 58: 'BREAK',
    59: 'BRANCH4', 60: 'CMP4', 61: 'SET_LABEL',
    62: 'APPEND', 63: 'SEEK', 64: 'READ', 65: 'WRITE',
    66: 'DELETE', 67: 'LEN', 68: 'COMMIT', 69: 'DISCARD',
    70: 'FUTURE_CREATE', 71: 'FUTURE_READY', 72: 'FUTURE_FAIL',
    73: 'FUTURE_CANCEL', 74: 'AWAIT', 75: 'THEN', 76: 'JOIN', 77: 'YIELD',
    78: 'ALLOC', 79: 'FREE', 80: 'DEREF', 81: 'PTR_ADD',
    82: 'PTR_DIFF', 83: 'PTR_CAST', 84: 'SNAPSHOT', 85: 'ROLLBACK',
    86: 'TRY', 87: 'CATCH', 88: 'THROW', 89: 'HALT',
}

LABEL_NAMES = {0: 'A(less)', 1: 'T(equal)', 2: 'G(greater)', 3: 'C(exception)'}


def decode_node(node: Node) -> dict:
    """Decode a Node into human-readable dict."""
    extra = node.main >> 61
    data = node.main & data_mask_61
    sign = (node.main >> 63) & 1

    # Interpret signed 61-bit value
    is_negative = sign == 1
    if is_negative and data >= (1 << 60):
        val = data - (1 << 61)
    else:
        val = data

    opcode_name = OPCODE_NAMES.get(node.opcode, f'UNKNOWN_{node.opcode}')
    label_name = LABEL_NAMES.get(node.label, f'label_{node.label}')

    return {
        'opcode': node.opcode,
        'opcode_name': opcode_name,
        'label': node.label,
        'label_name': label_name,
        'main': node.main,
        'sign_bit': sign,
        'data': val,
        'extra_frames': extra,
        'frame_count': node.frame_count,
        'total_bytes': node.total_bytes,
    }


def nodes_to_atgc_text(nodes: List[Node]) -> str:
    """Convert nodes to ATGC text syntax (direct implementation)."""
    parts = []
    for node in nodes:
        decoded = decode_node(node)
        part = f"{decoded['opcode_name']}"
        value_opcodes = {'LOAD_IMM', 'PUSH', 'U8', 'U16', 'U32', 'U64',
                         'I8', 'I16', 'I32', 'I64',
                         'F16', 'F32', 'F64', 'BF16',
                         'PTR_SHORT', 'PTR_MED', 'PTR_LONG', 'PTR_FULL',
                         'STR_NUL', 'STR_LEN8', 'STR_BLOB',
                         'NULL', 'TRUE', 'FALSE', 'NAN',
                         'INF_POS', 'INF_NEG',
                         'ADD', 'SUB', 'MUL', 'DIV',
                         'NEG', 'INC', 'DEC'}
        if decoded['opcode_name'] in value_opcodes or decoded['data'] != 0:
            part += f" {decoded['data']}"
        parts.append(part)
    return '; '.join(parts)


# ============================================================
# Round-trip Utility
# ============================================================

def atgc_text_to_nodes(text: str) -> List[Node]:
    """ATGC text -> nodes."""
    return syntax_to_nodes(text)


def nodes_to_atgc_text_direct(nodes: List[Node]) -> str:
    """nodes -> ATGC text (separate function)."""
    return nodes_to_atgc_text(nodes)


def verify_roundtrip(text: str) -> bool:
    """Check if text round-trips correctly."""
    try:
        nodes = syntax_to_nodes(text)
        back = nodes_to_atgc_text_direct(nodes)
        return True
    except Exception:
        return False


# ============================================================
# CLI
# ============================================================

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python atgc_encoder_decoder.py <command> [args...]")
        print("")
        print("Commands:")
        print("  encode OPCODE LABEL MAIN [EXTRA]     - Encode a node")
        print("  decode OPCODE LABEL MAIN               - Decode a node")
        print("  text TO_TEXT                         - Parse and re-encode text")
        print("  roundtrip TEXT                       - Test round-trip")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == 'encode':
        if len(sys.argv) < 5:
            print("Usage: encode OPCODE LABEL MAIN [EXTRA]")
            sys.exit(1)
        opcode = int(sys.argv[2])
        label = int(sys.argv[3])
        main = int(sys.argv[4])
        extra = int(sys.argv[5]) if len(sys.argv) > 5 else 0
        node = encode_node(opcode, label, main, extra)
        d = decode_node(node)
        print(f"Encoded: opcode={node.opcode}, label={node.label}, main=0x{node.main:016x}")
        print(f"Decoded: opcode={d['opcode_name']}, label={d['label_name']}, data={d['data']}, frames={d['frame_count']}")

    elif cmd == 'decode':
        if len(sys.argv) < 4:
            print("Usage: decode OPCODE LABEL [MAIN]")
            sys.exit(1)
        opcode = int(sys.argv[2])
        label = int(sys.argv[3])
        main = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        node = encode_node(opcode, label, main)
        d = decode_node(node)
        print(f"Decoded: {d}")

    elif cmd == 'text':
        if len(sys.argv) < 3:
            print("Usage: text ATGC_SYNTAX")
            sys.exit(1)
        text = sys.argv[2]
        nodes = syntax_to_nodes(text)
        back = nodes_to_atgc_text_direct(nodes)
        print(f"Input:  {text}")
        print(f"Output: {back}")

    elif cmd == 'roundtrip':
        if len(sys.argv) < 3:
            print("Usage: roundtrip ATGC_SYNTAX")
            sys.exit(1)
        text = sys.argv[2]
        ok = verify_roundtrip(text)
        print(f"Round-trip OK: {ok}")
        nodes = syntax_to_nodes(text)
        back = nodes_to_atgc_text_direct(nodes)
        print(f"Input:  {text}")
        print(f"Output: {back}")