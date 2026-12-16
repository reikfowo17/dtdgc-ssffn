import torch

CHANNELS = (
    "FP1-F7", "FP1-F3", "FP2-F4", "FP2-F8", "F7-T7", "F3-C3", "FZ-CZ",
    "F4-C4", "F8-T8", "T7-P7", "C3-P3", "CZ-PZ", "C4-P4", "T8-P8",
    "P7-O1", "P3-O1", "P4-O2", "P8-O2",
)

# Explicit reconstruction assumption: nearest lateral neighbors at matched rows;
# longitudinal neighbors along the standard bipolar chains. See README.
HORIZONTAL_ROWS = (
    ("FP1-F7", "FP1-F3", "FP2-F4", "FP2-F8"),
    ("F7-T7", "F3-C3", "FZ-CZ", "F4-C4", "F8-T8"),
    ("T7-P7", "C3-P3", "CZ-PZ", "C4-P4", "T8-P8"),
    ("P7-O1", "P3-O1", "P4-O2", "P8-O2"),
)
VERTICAL_CHAINS = (
    ("FP1-F7", "F7-T7", "T7-P7", "P7-O1"),
    ("FP1-F3", "F3-C3", "C3-P3", "P3-O1"),
    ("FZ-CZ", "CZ-PZ"),
    ("FP2-F4", "F4-C4", "C4-P4", "P4-O2"),
    ("FP2-F8", "F8-T8", "T8-P8", "P8-O2"),
)


def montage_masks():
    indices = {name: index for index, name in enumerate(CHANNELS)}
    matrices = []
    for groups in (HORIZONTAL_ROWS, VERTICAL_CHAINS):
        adj = torch.zeros(len(CHANNELS), len(CHANNELS))
        for group in groups:
            for left, right in zip(group, group[1:]):
                i, j = indices[left], indices[right]
                adj[i, j] = adj[j, i] = 1
        matrices.append(adj)
    return tuple(matrices)


def propagation_matrix(adj):
    """Paper Eq. 9–10: add identity AFTER symmetric degree normalization."""
    degree = adj.sum(-1)
    inverse = degree.clamp_min(1).rsqrt()
    return torch.eye(adj.size(0), dtype=adj.dtype, device=adj.device) + (
        inverse[:, None] * adj * inverse[None, :]
    )
