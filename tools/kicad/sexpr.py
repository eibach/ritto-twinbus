"""Minimal S-expression reader for KiCad files."""
import re
TOK = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))')

def parse(text):
    stack, cur = [], []
    pos = 0
    while True:
        m = TOK.match(text, pos)
        if not m or m.end() == pos:
            break
        pos = m.end()
        o, c, s, a = m.groups()
        if o:
            stack.append(cur); cur = []
        elif c:
            done = cur; cur = stack.pop(); cur.append(done)
        elif s is not None:
            cur.append(Str(s[1:-1].replace('\\"', '"').replace('\\\\', '\\')))
        else:
            cur.append(a)
    return cur[0] if len(cur) == 1 else cur

class Str(str):
    """a quoted string (keeps it apart from bare atoms)"""

def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]

def first(node, key):
    r = find(node, key)
    return r[0] if r else None
