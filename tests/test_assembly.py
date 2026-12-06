import pytest

from features.extract import asm_features, instructions


def test_objdump_strips_prefixes_and_comments():
    assert instructions("""
fixture.so:     file format elf64-x86-64
  1000: notrack jmp rax # indirect target
  1004: lock add DWORD PTR [rdi], 0x1
""") == [
        (0x1000, "jmp", "rax"),
        (0x1004, "add", "DWORD PTR [rdi], 0x1"),
    ]


def test_cfg_counts_reachable_edges_and_a_loop():
    features = asm_features("""
  1000: sub rsp, 0x20
  1004: test eax, eax
  1006: je 1010 <end>
  1008: call rax
  100a: jmp 1004 <loop>
  1010: ret
  1011: mov DWORD PTR [rdi], eax
  1014: ret
""", size=21)
    assert features["cfg_instructions"] == 8
    assert features["cfg_blocks"] == 4
    assert features["cfg_edges"] == 5
    assert features["cfg_cyclomatic"] == 2
    assert features["cfg_backward_jumps"] == 1
    assert features["cfg_indirect_calls"] == 1
    assert features["cfg_stack_bytes"] == 32


@pytest.mark.parametrize(("op", "stores"), [("bt", 0), ("btc", 1), ("btr", 1), ("bts", 1)])
def test_memory_bit_operations_distinguish_reads_and_writes(op, stores):
    features = asm_features(f"  1000: {op} DWORD PTR [rax], 0x1\n  1004: ret\n", size=5)
    assert features["asm_load"] == 1
    assert features["asm_store"] == stores
