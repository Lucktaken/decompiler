"""Measure the dataset and build facts that the M1/M2 design depends on.

Usage:  python feasibility/check_build_risks.py

Checks
  1. Dataset (test_real): how many target functions are `static` / `inline`,
     which interface types fall outside the planned harness, how many records
     use globals or floating point, and exact duplicate function bodies.
  2. Toolchain (WSL gcc): whether a function survives `-O0`/`-O3` in a shared
     object depending on its linkage, whether `-s` hides an exported name, and
     whether the proposed build convention (`-fvisibility=hidden`, then
     `strip` on a copy) keeps the code and removes every name.

Writes feasibility/build_risks.json. Requires WSL2 with gcc and the cached
dataset (run check_exebench.py first).
"""

import collections
import io
import json
import re
import subprocess
import tarfile
from datetime import date
from pathlib import Path

import zstandard

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "data" / "test_real.tar.gz"
MEMBER = "real_test/data_0_time1678114487_default.jsonl.zst"
WSL = ["wsl", "-d", "Ubuntu-22.04", "--", "bash", "-s"]

SCALAR = r"(u?int(8|16|32|64)|float(32|64)|bool)"
SUPPORTED = re.compile(rf"^({SCALAR}|string|array\({SCALAR}#\d+\))$")


def records():
    archive = tarfile.open(ARCHIVE, "r:gz")
    handle = archive.extractfile(MEMBER)
    with zstandard.ZstdDecompressor().stream_reader(handle) as reader:
        for line in io.TextIOWrapper(reader, encoding="utf-8"):
            yield json.loads(line)["text"]


def strip_cpp(text):
    return re.sub(r"^#.*$", "", text, flags=re.M)


def header_words(rec):
    head = strip_cpp(rec["func_def"]).split("(", 1)[0]
    return set(head.split())


def dataset_check():
    recs = list(records())
    linkage = collections.Counter()
    for r in recs:
        w = header_words(r)
        linkage[("static" if "static" in w else "extern")
                + ("+inline" if "inline" in w else "")] += 1

    unsupported, globals_, floats, bool_only = set(), set(), 0, 0
    bad_types = collections.Counter()
    for i, r in enumerate(recs):
        spec = r["real_iospec"]
        types = list(spec["typemap"].values())
        bad = [t for t in types if not SUPPORTED.match(t)]
        if bad:
            unsupported.add(i)
            bad_types.update(bad)
        if any(t == "bool" for t in types) and not bad:
            bool_only += 1
        if spec.get("globals"):
            globals_.add(i)
        floats += int(any("float" in t for t in types))

    bodies = collections.defaultdict(list)
    for r in recs:
        bodies[re.sub(r"\s+", " ", strip_cpp(r["func_def"])).strip()].append(
            "/".join(r["path"].split("/")[:2]))
    dup_groups = [v for v in bodies.values() if len(v) > 1]

    return {
        "records": len(recs),
        "target_linkage": dict(linkage),
        "static_or_inline": sum(v for k, v in linkage.items() if k != "extern"),
        "records_using_bool_only_as_extra_type": bool_only,
        "unsupported_interface_records": len(unsupported),
        "unsupported_types_top": bad_types.most_common(10),
        "records_with_globals": len(globals_),
        "globals_and_unsupported_overlap": len(unsupported & globals_),
        "excluded_by_interface_or_globals": len(unsupported | globals_),
        "records_with_float_types": floats,
        "duplicate_body_groups": len(dup_groups),
        "functions_in_duplicate_groups": sum(len(v) for v in dup_groups),
        "duplicate_groups_spanning_repos": sum(1 for v in dup_groups if len(set(v)) > 1),
    }


TOOLCHAIN_SCRIPT = r"""
set -e
D=$(mktemp -d)
cd "$D"
printf 'static long st(long a, long b) { return a * 2 + b; }\n' > st.c
printf 'inline int inl(int x) { return x + 1; }\n' > inl.c
printf 'int pub(int x) { return x * 3 + 1; }\n' > pub.c
printf 'int pub(int x) { return x * 3 + 1; }\n' > hid.c
has() { nm "$1" 2>/dev/null | grep -qE " [tT] $2$" && echo 1 || echo 0; }
dyn() { nm -D "$1" 2>/dev/null | grep -qE " T $2$" && echo 1 || echo 0; }
for O in O0 O3; do
  gcc -$O -shared -fPIC st.c -o st.so
  gcc -$O -shared -fPIC inl.c -o inl.so
  gcc -$O -shared -fPIC -s pub.c -o pub_s.so
  gcc -$O -shared -fPIC -fvisibility=hidden -fno-stack-protector hid.c -o hid.so
  cp hid.so hid_stripped.so && strip --strip-all hid_stripped.so
  same_text=$(cmp -s <(objcopy -O binary -j .text hid.so /dev/stdout) \
                     <(objcopy -O binary -j .text hid_stripped.so /dev/stdout) && echo 1 || echo 0)
  echo "$O static_in_symtab=$(has st.so st) inline_in_symtab=$(has inl.so inl)" \
       "exported_name_after_-s=$(dyn pub_s.so pub)" \
       "hidden_in_symtab=$(has hid.so pub) hidden_symtab_after_strip=$(has hid_stripped.so pub) hidden_dynsym_after_strip=$(dyn hid_stripped.so pub)" \
       "hidden_text_identical_after_strip=$same_text"
done
echo "mem_total_gb=$(free -g | awk '/^Mem:/{print $2}') cores=$(nproc)"
rm -rf "$D"
"""


def toolchain_check():
    # The script goes in on stdin as bytes: passing it as an argument mangles
    # quotes, and text mode on Windows would turn \n into \r\n.
    proc = subprocess.run(WSL, input=TOOLCHAIN_SCRIPT.encode(), capture_output=True)
    stdout = proc.stdout.decode(errors="replace")
    stderr = proc.stderr.decode(errors="replace")
    out = {"raw": stdout.strip().splitlines(), "stderr": stderr.strip()[:500]}
    for line in out["raw"]:
        parts = line.split()
        key = parts[0] if not parts[0].startswith("mem_") else "host"
        out[key] = dict(p.split("=") for p in parts if "=" in p)
    return out


def main():
    report = {
        "generated": str(date.today()),
        "dataset": dataset_check(),
        "toolchain": toolchain_check(),
    }
    (ROOT / "build_risks.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
