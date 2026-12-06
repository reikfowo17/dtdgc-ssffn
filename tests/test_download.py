import io

from src import download

SUMMARY = b"""File Name: chb01_01.edf
Number of Seizures in File: 0
File Name: chb01_03.edf
Number of Seizures in File: 1
Seizure Start Time: 2996 seconds
Seizure End Time: 3036 seconds
File Name: chb01_04.edf
Number of Seizures in File: 1
Seizure 1 Start Time: 1467 seconds
Seizure 1 End Time: 1494 seconds
File Name: chb01_05.edf
Number of Seizures in File: 0
"""


class Response(io.BytesIO):
    def __init__(self, body):
        super().__init__(body)
        self.headers = {"Content-Length": str(len(body))}


def test_download_fetches_only_p1_files_and_reuses_cache(tmp_path, monkeypatch):
    urls = []

    def fake_urlopen(url, timeout):
        urls.append(url)
        return Response(SUMMARY if url.endswith("summary.txt") else b"edf")

    monkeypatch.setattr(download, "urlopen", fake_urlopen)
    case_dir, names = download.download_case("chb01", tmp_path, workers=1)
    assert names == ["chb01_03.edf", "chb01_04.edf", "chb01_05.edf"]
    assert sorted(p.name for p in case_dir.iterdir()) == ["chb01-summary.txt", *names]
    assert len(urls) == 4
    download.download_case("chb01", tmp_path, workers=1)
    assert len(urls) == 4


def test_plus_sign_in_edf_name_is_url_encoded():
    assert download.edf_url("chb02", "chb02_16+.edf").endswith("/chb02/chb02_16%2B.edf")
    assert download.edf_url("chb01", "chb01_03.edf").endswith("/chb01/chb01_03.edf")
