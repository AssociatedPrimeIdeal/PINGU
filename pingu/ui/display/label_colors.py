from pingu.config import DEFAULT_SKELETON_LABEL_MAP


_VESSEL_COLORS = {
    "AAO": "#D84F4F",
    "MPA": "#4692CA",
    "ARCH": "#C57850",
    "DAO": "#E7AF36",
    "RPA": "#68BBD4",
    "LPA": "#3656A3",
    "HA": "#D79233",
    "SMA": "#8349A0",
    "LRA": "#1D9B80",
    "RRA": "#C65827",
    "PV": "#4774BA",
    "SMV": "#AC4576",
    "SV": "#75A536",
    "LVA": "#539352",
    "RVA": "#B0A043",
    "RICA": "#DC7257",
    "BA": "#179AA2",
    "SSS": "#476AA7",
    "StrS": "#546C85",
    "LPCA": "#71B8B4",
    "RPCA": "#54804B",
    "LMCA": "#D88F27",
    "RMCA": "#B74F4F",
    "ACA": "#E0AB60",
    "BCT": "#8D71BA",
    "LCarotid": "#CB4A88",
    "LSA": "#67963F",
    "LVenousOutflow": "#78579D",
    "RVenousOutflow": "#AA719D"
}

_ALIASES = {"RBCT": "BCT", "CCA": "LCarotid", "LBCT": "LSA"}
_NAMES_BY_ID = {label: name for name, label in DEFAULT_SKELETON_LABEL_MAP.items()}
_COLORS_BY_NAME = {name.casefold(): color for name, color in _VESSEL_COLORS.items()}
_COLORS_BY_NAME.update({old.casefold(): _VESSEL_COLORS[new] for old, new in _ALIASES.items()})
_OTHER_COLORS = (
    "#ff6b6b", "#4dabf7", "#51cf66", "#ffd43b", "#f783ac",
    "#74c0fc", "#63e6be", "#ffa94d", "#b197fc", "#a9e34b",
)


def default_label_color(label_id, name=""):
    index = int(label_id)
    named = _COLORS_BY_NAME.get(str(name).strip().casefold())
    if named:
        return named
    key = _NAMES_BY_ID.get(index, "").casefold()
    return _COLORS_BY_NAME.get(key, _OTHER_COLORS[(max(1, index) - 1) % len(_OTHER_COLORS)])


def label_color(segmentation, label_id):
    key = str(int(label_id))
    return segmentation.label_colors.get(key) or default_label_color(label_id, segmentation.label_names.get(key))
