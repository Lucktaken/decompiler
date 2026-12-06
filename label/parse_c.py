"""Locate target definitions without counting braces in strings or comments."""

import re
import threading

import tree_sitter_c
from tree_sitter import Language, Parser

LANGUAGE = Language(tree_sitter_c.language())
LOCAL = threading.local()


def parse(code):
    if not hasattr(LOCAL, "parser"):
        LOCAL.parser = Parser(LANGUAGE)
    return LOCAL.parser.parse(code)


def nodes(node):
    stack = [node]
    while stack:
        current = stack.pop()
        yield current
        stack.extend(reversed(current.children))


def declarator_name(node):
    while node is not None and node.type != "identifier":
        node = node.child_by_field_name("declarator")
    return node


def function_declarator(node):
    while node is not None and node.type != "function_declarator":
        node = node.child_by_field_name("declarator")
    return node


def function_parameters(declarator):
    params = declarator.child_by_field_name("parameters")
    entries = [child for child in params.named_children if child.type != "comment"]
    return [] if len(entries) == 1 and entries[0].text == b"void" else entries


def definitions(code):
    for node in nodes(parse(code).root_node):
        if node.type == "function_definition":
            name = declarator_name(node.child_by_field_name("declarator"))
            body = node.child_by_field_name("body")
            if name and body:
                yield node, name, body


def build_source(record):
    code = record.source.encode()
    matches = [(node, body) for node, name, body in definitions(code) if name.text.decode() == record.name]
    if len(matches) != 1:
        raise ValueError("target definition is absent or ambiguous")
    node, body = matches[0]
    header = code[node.start_byte:body.start_byte]
    for child in reversed(node.children):
        if child.type in {"storage_class_specifier", "type_qualifier"} and child.text in {
            b"static", b"inline", b"__inline", b"__inline__",
        }:
            start = child.start_byte - node.start_byte
            stop = child.end_byte - node.start_byte
            header = header[:start] + header[stop:]
    # The externally linked definition is retained under -O3. A visibility
    # override in source is rejected later if it leaks into the stripped twin.
    src = code[:node.start_byte] + header + code[body.start_byte:]
    return record.defines + "\n" + src.decode() + "\n"


def ghidra_body(output):
    marker = re.search(r"(?m)^/\*FUNC [^\n]*?\*/\s*\n", output)
    return output[marker.end():].strip() + "\n" if marker else None


def retdec_body(output, address):
    pattern = r"(?im)^//\s*Address range:\s*(0x[0-9a-f]+)\s*-\s*0x[0-9a-f]+[^\n]*\n"
    marks = list(re.finditer(pattern, output))
    for index, marker in enumerate(marks):
        if int(marker[1], 16) != address:
            continue
        stop = marks[index + 1].start() if index + 1 < len(marks) else len(output)
        block = output[marker.end():stop].encode()
        found = list(definitions(block))
        if len(found) == 1:
            node, _, _ = found[0]
            return block[node.start_byte:node.end_byte].decode() + "\n"
    return None
