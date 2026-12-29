"""Read a .tar.gz release artefact and compare two artefacts field by field.

Used by inspect_artifact.py and verify_repro.py. Standard library only.
"""
import datetime
import gzip
import hashlib
import io
import json
import struct
import tarfile

FIELDS = ("mode", "uid", "gid", "uname", "gname", "mtime", "size", "sha256")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def gzip_header(data):
    """Decode the fixed part of a gzip header (RFC 1952)."""
    if data[:2] != b"\x1f\x8b":
        return None
    flags = data[3]
    header = {
        "mtime": struct.unpack("<I", data[4:8])[0],
        "extra_flags": data[8],
        "os": data[9],
        "filename": None,
    }
    pos = 10
    if flags & 0x04:  # FEXTRA
        xlen = struct.unpack("<H", data[pos:pos + 2])[0]
        pos += 2 + xlen
    if flags & 0x08:  # FNAME
        end = data.index(b"\x00", pos)
        header["filename"] = data[pos:end].decode("latin-1")
    return header


def read_artifact(path):
    with open(path, "rb") as f:
        data = f.read()
    header = gzip_header(data)
    raw = gzip.decompress(data) if header is not None else data
    members = []
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as tar:
        for m in tar.getmembers():
            content = tar.extractfile(m).read() if m.isfile() else b""
            members.append({
                "name": m.name,
                "type": "file" if m.isfile() else ("dir" if m.isdir() else "other"),
                "mode": oct(m.mode),
                "uid": m.uid,
                "gid": m.gid,
                "uname": m.uname,
                "gname": m.gname,
                "mtime": m.mtime,
                "size": m.size,
                "sha256": sha256_bytes(content),
                "pax": dict(m.pax_headers),
                "content": content,
            })
    return {
        "path": str(path),
        "sha256": sha256_bytes(data),
        "size": len(data),
        "gzip": header,
        "tar_sha256": sha256_bytes(raw),
        "members": members,
    }


def fmt_time(value):
    try:
        return datetime.datetime.fromtimestamp(float(value), datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    except (TypeError, ValueError, OverflowError, OSError):
        return str(value)


def strip_prefix(name):
    """'kathavan-api-2.15.0/kathavan_api/app.py' -> 'kathavan_api/app.py'."""
    return name.split("/", 1)[1] if "/" in name else name


def _content_hint(a, b):
    crlf = b"\r\n"
    if a.replace(crlf, b"\n") == b.replace(crlf, b"\n"):
        return (f"only line endings differ (CRLF line breaks: {a.count(crlf)} vs "
                f"{b.count(crlf)})")
    try:
        ja, jb = json.loads(a), json.loads(b)
        if isinstance(ja, dict) and isinstance(jb, dict):
            keys = sorted(k for k in set(ja) | set(jb) if ja.get(k) != jb.get(k))
            if keys:
                return "JSON keys with different values: " + ", ".join(keys)
            if list(ja) != list(jb):
                return "same JSON keys and values, but in a different order"
            return "same JSON data, different formatting"
    except (ValueError, UnicodeDecodeError):
        pass
    try:
        la = a.decode("utf-8").splitlines()
        lb = b.decode("utf-8").splitlines()
    except UnicodeDecodeError:
        return "binary content differs"
    for i, (x, y) in enumerate(zip(la, lb), start=1):
        if x != y:
            return f"first different line {i}: {x[:60]!r} vs {y[:60]!r}"
    return f"line count differs: {len(la)} vs {len(lb)}"


def compare(a, b, max_examples=3):
    """Return a list of human-readable difference lines (empty if identical)."""
    out = []
    if a["sha256"] == b["sha256"]:
        return out
    ga, gb = a["gzip"], b["gzip"]
    if (ga is None) != (gb is None):
        out.append("compression: one artefact is gzip, the other is not")
    elif ga is not None:
        for key in ("mtime", "filename", "os", "extra_flags"):
            if ga[key] != gb[key]:
                va, vb = ga[key], gb[key]
                if key == "mtime":
                    va, vb = f"{va} ({fmt_time(va)})", f"{vb} ({fmt_time(vb)})"
                out.append(f"gzip header {key}: {va} vs {vb}")
    if a["tar_sha256"] == b["tar_sha256"]:
        out.append("the uncompressed tar streams are IDENTICAL; only the gzip layer differs")
        return out

    names_a = [m["name"] for m in a["members"]]
    names_b = [m["name"] for m in b["members"]]
    only_a = sorted(set(names_a) - set(names_b))
    only_b = sorted(set(names_b) - set(names_a))
    if only_a:
        out.append(f"{len(only_a)} member(s) only in A, e.g. " + ", ".join(only_a[:max_examples]))
    if only_b:
        out.append(f"{len(only_b)} member(s) only in B, e.g. " + ", ".join(only_b[:max_examples]))
    common = [n for n in names_a if n in set(names_b)]
    order_b = [n for n in names_b if n in set(names_a)]
    if common != order_b:
        pos = next(i for i, (x, y) in enumerate(zip(common, order_b)) if x != y)
        out.append(f"member order differs: position {pos + 1} is {common[pos]} in A but {order_b[pos]} in B")

    by_a = {m["name"]: m for m in a["members"]}
    by_b = {m["name"]: m for m in b["members"]}
    def pax_without_mtime(member):
        return {k: v for k, v in member["pax"].items() if k != "mtime"}

    for field in FIELDS + ("pax",):
        if field == "pax":
            diffs = [n for n in common if pax_without_mtime(by_a[n]) != pax_without_mtime(by_b[n])]
        else:
            diffs = [n for n in common if by_a[n][field] != by_b[n][field]]
        if not diffs:
            continue
        n = diffs[0]
        va, vb = by_a[n][field], by_b[n][field]
        if field == "mtime":
            note = ""
            if "mtime" in by_a[n]["pax"] or "mtime" in by_b[n]["pax"]:
                note = " (fractional seconds are also stored in PAX 'mtime' records)"
            out.append(f"mtime differs in {len(diffs)} of {len(common)} common members, "
                       f"e.g. {n}: {fmt_time(va)} vs {fmt_time(vb)}{note}")
            continue
        if field == "sha256":
            out.append(f"content differs in {len(diffs)} of {len(common)} common members:")
            shown = sorted(diffs, key=lambda x: (x.endswith(".pyc"), x))[:12]
            for name in shown:
                out.append(f"    {name}: {_content_hint(by_a[name]['content'], by_b[name]['content'])}")
            if len(diffs) > len(shown):
                out.append(f"    ... and {len(diffs) - len(shown)} more")
            continue
        if field == "pax":
            va = ",".join(sorted(va)) or "(none)"
            vb = ",".join(sorted(vb)) or "(none)"
            out.append(f"PAX extended headers differ in {len(diffs)} of {len(common)} common members, "
                       f"e.g. {n}: [{va}] vs [{vb}]")
            continue
        out.append(f"{field} differs in {len(diffs)} of {len(common)} common members, "
                   f"e.g. {n}: {va!r} vs {vb!r}")
    return out
