from external_data import D, S, requests, re, np, ThreadPoolExecutor


def clock(t):
    h, m, s = map(int, re.split("[.:]", t))
    return h * 3600 + m * 60 + s


def read(url, a, b):
    r = requests.get(url, headers={"Range": f"bytes={a}-{b - 1}"}, timeout=90)
    r.raise_for_status()
    assert r.headers["Content-Range"].startswith(f"bytes {a}-{b - 1}/")
    return r.content


def fetch(p):
    pid = p.stem[-4:]
    path = D / (pid + ".edf")
    if path.exists():
        return
    text = p.read_text().split("File name:")[1]
    name = text.split()[0].replace("PNO6", "PN06").replace("PN01.edf", "PN01-1.edf")
    origin, _, a, b = map(clock, re.findall(r"\d\d[.:]\d\d[.:]\d\d", text)[:4])
    url = S + pid + "/" + name
    head = read(url, 0, 12000)
    h = int(head[184:192])
    n = int(head[252:256])
    length = int(head[236:244])
    t = clock(head[176:184].decode())
    print(pid, name, t - origin, (a - t) % 86400, b - a, flush=True)
    assert float(head[244:252]) == 1 and abs(t - origin) < 10
    size = 2 * sum(
        int(head[256 + 216 * n + 8 * i : 264 + 216 * n + 8 * i]) for i in range(n)
    )
    start = max(0, (a - t) % 86400 - 300)
    stop = min(length, (b - t) % 86400 + 300)
    assert 0 < stop - start < 1200
    data = read(url, h + size * start, h + size * stop)
    np.save(
        D / (pid + ".npy"),
        (np.arange(start, stop) >= (a - t) % 86400)
        & (np.arange(start, stop) < (b - t) % 86400),
    )
    path.write_bytes(
        head[:236] + str(stop - start).ljust(8).encode() + head[244:h] + data
    )


if __name__ == "__main__":
    files = sorted(D.glob("Seizures-list-PN*.txt"))[:8]
    assert len(files) == 8
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(fetch, files))
