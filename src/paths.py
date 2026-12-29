from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
GROUPS = {"dtdgc": "original", "dtdgc_cc": "lite", "ms_dtdgc": "lite", "dtdgc_ctx5": "lite", "dtdgc_lite": "lite",
          "dtdgc_lite_conv_embed": "lite", "eegnet": "baselines", "eegnet_mean5": "baselines",
          "eegnet_causal5": "baselines", "deepconvnet": "baselines", "tcn": "baselines"}


def run_dir(run, dataset="chb", results=RESULTS):
    return Path(results) / GROUPS[run.rsplit("_s", 1)[0]] / dataset / run
