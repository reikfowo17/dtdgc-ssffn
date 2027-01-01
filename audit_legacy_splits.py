"""Read-only leakage probes for the author and chronological paper protocols.

Run from the project root with the local CHB summaries and personal dataset.
No fitting, network access or cache writes. Counts include augmented draws.
"""
from collections import Counter
from dataclasses import replace
from pathlib import Path

from src.original.reproduction import author_protocol as author
from src.original.reproduction import paper_protocol as paper


def author_probe(case, spans):
    events = author.episodes(spans)
    labels = {s.filename: author.label_file(s, events) for s in spans}
    lead = author.choose_lead(spans, labels, events)
    train, test, _ = author.split_files(spans, events, case, seed=7, lead=lead)

    # Keep the original partition and training episode fixed. Only erase
    # annotations from test files. Recompute categories and sample again.
    masked = author.episodes([
        replace(s, seizures=()) if s.filename in test else s for s in spans
    ])
    blind = {s.filename: author.label_file(s, masked) for s in spans}

    def draw(categories):
        pools, _ = author.training_pools(spans, categories, train, events[lead].onset)
        return author.draw_training(pools, seed=7)[0]

    rows = draw(labels)
    changed = sum(blind[f][start // author.FS] != cat for f, start, cat, _ in rows)
    # Binary targets collapse preictal and interictal. Check actual sample
    # coordinates, including multiplicities, independently of target changes.
    def coordinates(draws):
        return Counter((f, start) for f, start, _, _ in draws)

    removed = sum((coordinates(rows) - coordinates(draw(blind))).values())
    if changed or removed:
        print(case, "changed categories", changed, "removed draws", removed, "test", test)


def chronology_probe(text, paths):
    order = [r.split("/")[1] for r in Path("data/personal/RECORDS").read_text().splitlines()
             if r.startswith("chb24/")]
    listed = {s.filename for s in paper.parse_timeline(text)}
    # Mirror paper_run.main's append step across local storage directories.
    for name in sorted(set(order) - listed):
        text += f"\nFile Name: {name}\nNumber of Seizures in File: 0\n"
    seconds = {}
    for name in order:
        with paths[name].open("rb") as stream:
            header = stream.read(256)
        seconds[name] = int(int(header[236:244]) * float(header[244:252]))
    labels = paper.label_case(paper.parse_timeline(text, seconds))
    train, test = paper.split_case(labels)
    starts, _ = paper.sample_training(labels, train, seed=7)
    test = paper.exclude_training(test, starts)
    last = max(order.index(labels.files[i].filename) for rows in starts.values() for i, _ in rows)
    early = Counter(labels.files[i].filename for rows in test.values() for i, _ in rows
                    if order.index(labels.files[i].filename) < last)
    print("last training file", order[last], "earlier test seconds", dict(early))


if __name__ == "__main__":
    data = Path("data")
    for path in sorted(data.rglob("chb*-summary.txt"), key=lambda p: p.name):
        text = path.read_text()
        try:
            author_probe(path.name[:5], paper.parse_timeline(text))
        except ValueError as exc:
            print(path.name, "author split unavailable", exc)
        if path.name == "chb24-summary.txt":
            chronology_probe(text, {p.name: p for p in data.rglob("chb24_*.edf")})
