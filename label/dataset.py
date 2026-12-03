"""ExeBench archive loading, stable IDs, and interface eligibility."""

import hashlib
import io
import json
import re
import tarfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import zstandard

SPLITS = {"test_real": 2134, "valid_real": 2133}
SHA256 = {"test_real": "39f63f236a869eb853e2704d6be7c062d35d1e47df7d9b8c777fb30c63c70632",
          "valid_real": "c06049a4e17193958cb9b67129cfbcf028fb12b1b24133333b174bcbc1cad3a7"}
URL = "https://huggingface.co/datasets/jordiae/exebench/resolve/main/"
SCALAR = re.compile(r"(?:u?int(?:8|16|32|64)|float(?:32|64)|bool|string)")
ARRAY = re.compile(r"array\((.+)#(\d+)\)")
IDENTIFIER = re.compile(r"[A-Za-z_]\w*", re.ASCII)


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@dataclass(frozen=True)
class Record:
    split: str
    index: int
    data: dict

    @property
    def id(self):
        return f"{self.split}_{self.index:04}"

    @property
    def name(self):
        return self.data["fname"]

    @property
    def repo(self):
        return "/".join(self.data["path"].split("/")[:2])

    @property
    def source(self):
        return self.data["func_def"]

    @property
    def defines(self):
        return self.data["real_deps"] or ""

    @property
    def body_hash(self):
        body = re.sub(r"^\s*#.*$", "", self.source, flags=re.M)
        normalized = re.sub(r"\s+", " ", body).strip()
        return hashlib.sha256(normalized.encode()).hexdigest()

    @property
    def spec(self):
        return self.data["real_iospec"]

    @property
    def args(self):
        return self.spec["funargs"]

    @property
    def types(self):
        return self.spec["typemap"]

    @property
    def pairs(self):
        return self.data["real_io_pairs"]


def load_split(directory, split, download=False):
    if split not in SPLITS:
        raise ValueError(f"unknown ExeBench split: {split}")
    path = Path(directory) / f"{split}.tar.gz"
    if download and not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".part")
        urllib.request.urlretrieve(URL + path.name, temporary)
        if digest(temporary) != SHA256[split]:
            raise ValueError(f"download did not match the audited ExeBench v1.01 archive: {path.name}")
        temporary.replace(path)
    if digest(path) != SHA256[split]:
        raise ValueError(f"{path} does not match the audited ExeBench v1.01 archive")
    with tarfile.open(path, "r:gz") as archive:
        members = [member for member in archive if member.isfile() and member.name.endswith(".jsonl.zst")]
        if not members:
            raise ValueError(f"no records in {path}")
        records = []
        for member in sorted(members, key=lambda member: member.name):
            with archive.extractfile(member) as compressed:
                with zstandard.ZstdDecompressor().stream_reader(compressed) as stream:
                    for line in io.TextIOWrapper(stream, encoding="utf-8"):
                        records.append(Record(split, len(records), json.loads(line)["text"]))
    if len(records) != SPLITS[split]:
        raise ValueError(f"{path}: expected {SPLITS[split]} records, found {len(records)}")
    return records


def interface_reasons(record):
    spec = record.spec
    reasons = ["globals"] if spec.get("globals") else []
    for tag in sorted(set(record.types.values())):
        array = ARRAY.fullmatch(tag)
        if not SCALAR.fullmatch(tag) and not (array and SCALAR.fullmatch(array[1]) and int(array[2]) > 0):
            reasons.append(f"type:{tag}")
    if len(record.data["signature"]) != 1 + len(record.args):
        reasons.append("signature_arity")
    if not all(IDENTIFIER.fullmatch(name) for name in [record.name, *record.args]):
        reasons.append("invalid_identifier")
    returns = spec.get("returnvarname", [])
    if len(returns) > 1:
        reasons.append("multiple_returns")
    expected_inputs = set(record.args)
    expected_outputs = set(spec["liveout"]) | set(returns)
    if not (expected_inputs | expected_outputs) <= record.types.keys():
        reasons.append("missing_typemap_entry")
    if len(record.pairs) != 10 or any(
        set(pair["input"]) != expected_inputs or set(pair["output"]) != expected_outputs
        for pair in record.pairs
    ):
        reasons.append("io_shape")
    return reasons


def paired_sample(records, n, seed):
    """Allocate proportionally to length quartile and declared return type."""
    import random
    from collections import defaultdict

    groups = defaultdict(list)
    ordered = sorted(records, key=lambda r: (len(r.source.splitlines()), r.id))
    n = min(n, len(ordered))
    for rank, record in enumerate(ordered):
        groups[rank * 4 // len(ordered), record.data["signature"][0]].append(record)
    target = {key: n * len(group) / len(ordered) for key, group in groups.items()}
    counts = {key: int(value) for key, value in target.items()}
    for key in sorted(groups, key=lambda k: (-(target[k] - counts[k]), k))[:n - sum(counts.values())]:
        counts[key] += 1
    rng = random.Random(seed)
    return {r.id for key, group in sorted(groups.items()) for r in rng.sample(group, counts[key])}
