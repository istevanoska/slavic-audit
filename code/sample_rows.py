"""T-32: random rows from a dataset, the same rows for the same seed.

Run: python code/sample_rows.py REPO --revision SHA [--subset NAME] [--rows 20] [--seed 20261224]
Method and limits: notes/T-32.md
"""
import argparse, csv, io, json, os, random
from collections import Counter

import fsspec
import pyarrow as pa
import pyarrow.parquet as pq
from datasets import load_dataset_builder

SEED = 20261224
DRAWS = 5                 # files per dataset, and row groups per parquet file
START = 20_000_000        # bytes read from a small, compressed or Arrow file
TEXT = (".jsonl", ".ndjson", ".json", ".csv", ".tsv", ".txt")
PACKED = (".gz", ".zst", ".xz", ".bz2")
NOT_DATA = {"dataset_infos.json", "dataset_info.json", "dataset_dict.json", "state.json"}
csv.field_size_limit(START)


def kind(path):
    name = os.path.basename(path).lower()
    if name in NOT_DATA:
        return None
    for ending in PACKED:
        name = name.removesuffix(ending)
    return next((e for e in (".parquet", ".arrow") + TEXT if name.endswith(e)), None)


def list_files(repo, subset, revision):
    root = repo if os.path.isdir(repo) else f"hf://datasets/{repo}@{revision}"
    try:
        builder = load_dataset_builder(repo, subset, revision=revision)
        files = [str(f) for split in (builder.config.data_files or {}).values() for f in split]
    except RuntimeError:                   # a loading script, which `datasets` no longer runs
        files = []
    if not any(kind(f) for f in files):
        fs, path = fsspec.core.url_to_fs(root)
        files = [fs.unstrip_protocol(f) for f in fs.find(path)]
        if subset and any(kind(f) for f in files):
            files = [f for f in files if subset in f]
            if not files:
                raise ValueError(f"no file name contains the subset {subset}")
    readable = sorted(f for f in files if kind(f))
    if not readable:
        endings = Counter(os.path.splitext(f)[1] or "no extension" for f in files)
        raise ValueError(f"no readable files: {dict(endings.most_common(3))}")
    return readable


def is_binary(t):
    if pa.types.is_struct(t):
        return any(is_binary(t.field(i).type) for i in range(t.num_fields))
    if pa.types.is_list(t) or pa.types.is_large_list(t):
        return is_binary(t.value_type)
    return pa.types.is_binary(t) or pa.types.is_large_binary(t)


def from_parquet(path, n, rng):
    """n rows from DRAWS random row groups; reading them all would mean the whole file."""
    with fsspec.open(path, "rb") as f:
        table = pq.ParquetFile(f, buffer_size=1_000_000)
        sizes = [table.metadata.row_group(i).num_rows for i in range(table.num_row_groups)]
        if not sum(sizes):
            return []
        groups = set(rng.choices(range(len(sizes)), sizes, k=DRAWS))
        if sum(sizes[g] for g in groups) < n:
            groups = range(len(sizes))
        places = [sum(sizes[:g]) + i for g in sorted(groups) for i in range(sizes[g])]
        wanted = sorted(rng.sample(range(len(places)), min(n, len(places))))
        columns = [c.name for c in table.schema_arrow if not is_binary(c.type)]
        rows, start = [], 0
        for batch in table.iter_batches(1000, row_groups=sorted(groups), columns=columns):
            rows += [(places[i], batch.slice(i - start, 1).to_pylist()[0]) for i in wanted if start <= i < start + len(batch)]
            start += len(batch)
            if start > wanted[-1]:
                break
        return rows


def from_arrow(path, n, rng):
    """n rows of the first START bytes; an Arrow stream can only be read from the beginning."""
    with fsspec.open(path, "rb") as f:
        is_file = f.read(6) == b"ARROW1"
        f.seek(0)
        reader = pa.ipc.open_file(f) if is_file else pa.ipc.open_stream(f)
        batches, size = [], 0
        for batch in (map(reader.get_batch, range(reader.num_record_batches)) if is_file else reader):
            batches.append(batch)
            size += batch.nbytes
            if size > START:
                break
        table = pa.Table.from_batches(batches, reader.schema)
    table = table.select([c.name for c in table.schema if not is_binary(c.type)])
    return [(i, table.slice(i, 1).to_pylist()[0]) for i in sorted(rng.sample(range(len(table)), min(n, len(table))))]


def parse(text, ending):
    if ending in (".csv", ".tsv"):
        return list(csv.DictReader(io.StringIO(text), delimiter="\t" if ending == ".tsv" else ","))
    lines = [l for l in text.split("\n") if l.strip()]
    if ending == ".txt":
        return [{"text": l} for l in lines]
    try:
        data = [json.loads(l) for l in lines]
    except json.JSONDecodeError:
        data = json.loads(text)
        lines = [text]
    if ending == ".json" and len(lines) == 1:      # one document for the whole file
        data = data[0] if len(data) == 1 else data
        if isinstance(data, dict):
            data = next((v for v in data.values() if isinstance(v, list)), [data])
    return [r if isinstance(r, dict) else {"text": r} for r in data]


def from_start(path, n, rng):
    """n rows of the first START bytes: all of a small file, the beginning of a compressed one."""
    zst = path.lower().endswith(".zst")        # fsspec would need one more package for it
    with fsspec.open(path, "rb", compression=None if zst else "infer") as f:
        f = pa.CompressedInputStream(f, "zstd") if zst else f
        data = f.read(START)
        if f.read(1):
            data = data[:data.rfind(b"\n") + 1]
    rows = parse(data.decode("utf-8-sig", errors="replace"), kind(path))
    return [(i, rows[i]) for i in sorted(rng.sample(range(len(rows)), min(n, len(rows))))]


def from_offsets(path, size, n, rng):
    """The line after each of n random places in a large file."""
    ending, rows = kind(path), {}
    with fsspec.open(path, "rb", block_size=1_000_000) as f:
        header = f.readline().decode("utf-8-sig") if ending in (".csv", ".tsv") else ""
        for _ in range(5 * n):
            f.seek(rng.randrange(size))
            f.readline()
            place, line = f.tell(), f.readline().decode("utf-8", errors="replace")
            try:
                row = parse(header + line, ending)[0]
            except (json.JSONDecodeError, IndexError):
                continue
            if header and (None in row or None in row.values()):     # not a whole CSV row
                continue
            rows[place] = row
            if len(rows) == n:
                break
    if not rows:
        raise ValueError("no complete row found in a large file")
    return sorted(rows.items())


def sample_rows(repo, subset=None, revision=None, n=20, seed=SEED):
    """[{"file", "place", "row"}]; place is a row number, or a byte in a large text file."""
    rng = random.Random(f"{seed}|{repo}|{subset}")
    files = list_files(repo, subset, revision)
    files = sorted(rng.sample(files, min(50, len(files))))
    sizes = {f: fsspec.core.url_to_fs(f)[0].info(f)["size"] for f in files}
    draws = Counter(rng.choices(files, [sizes[f] + 1 for f in files], k=DRAWS))
    rest = [f for f in files if f not in draws]
    rng.shuffle(rest)
    out = []
    for f in [*draws, *rest]:
        want = min(n - len(out), -(-n * draws[f] // DRAWS) or n)
        if not want:
            break
        if kind(f) == ".parquet":
            rows = from_parquet(f, want, rng)
        elif kind(f) == ".arrow":
            rows = from_arrow(f, want, rng)
        elif f.lower().endswith(PACKED) or sizes[f] <= START:
            rows = from_start(f, want, rng)
        else:
            rows = from_offsets(f, sizes[f], want, rng)
        out += [{"file": f, "place": p, "row": r} for p, r in rows]
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--subset")
    ap.add_argument("--revision")
    ap.add_argument("--rows", type=int, default=20)
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args()
    for r in sample_rows(a.repo, a.subset, a.revision, a.rows, a.seed):
        print(json.dumps(r, ensure_ascii=False, default=str))
