import json
from pathlib import Path

from tests.support.analytic_phantoms import RESOLUTIONS, SHAPES, create_analytic_phantom, save_analytic_phantom
from tests.support.dynamic_lumen_phantom import create_dynamic_lumen_phantom


_CASES = {
    f'{spec.name}_{"x".join(f"{v:g}" for v in spacing)}mm': (spec, spacing)
    for spec in SHAPES for spacing in RESOLUTIONS
}
REGRESSION_CASES = tuple(_CASES)
SMOKE_CASES = (
    "circle_1x1x1mm", "circle_3x3x3mm", "circle_1x2x3mm",
    "ellipse_oblique_1x1x1mm", "annulus_1x1x1mm", "womersley_1x1x1mm",
)


class RegressionInputs:
    def __init__(self, directory):
        self.directory = Path(directory)
        self._records = {}

    def path(self, key):
        path = self.directory / (key + ".h5")
        if key not in self._records:
            if key == "dynamic-lumen":
                data = create_dynamic_lumen_phantom()
                name = key
            else:
                spec, spacing = _CASES[key]
                data = create_analytic_phantom(spec, spacing)
                name = spec.name
            save_analytic_phantom(path, data)
            params = data["parameters"]
            self._records[key] = dict(file=path.name, name=name, spacing_mm=data["resolution"].tolist(),
                                      shape=list(data["flow"].shape), truth_type=params["truth_type"],
                                      primary_reference=params["primary_reference"])
        return path

    def write_manifest(self, *, reuse=False, smoke=False, include_dynamic=False):
        cases = SMOKE_CASES if smoke else REGRESSION_CASES
        if include_dynamic:
            cases = (*cases, "dynamic-lumen")
        schema = "pingu.regression_phantoms.v5" if include_dynamic else "pingu.regression_phantoms.v4"
        manifest = self.directory / "manifest.json"
        if reuse and manifest.is_file():
            saved = json.loads(manifest.read_text())
            if (saved.get("schema") == schema
                    and [r["file"] for r in saved.get("cases", [])] == [k + ".h5" for k in cases]
                    and all((self.directory / r["file"]).is_file() for r in saved["cases"])):
                return saved["cases"]
            raise ValueError("Existing analytic matrix is incomplete or outdated. Use a new output directory.")
        for key in cases:
            self.path(key)
        records = [self._records[k] for k in cases]
        manifest.write_text(json.dumps(dict(schema=schema, data_count=len(records), cases=records), indent=2))
        return records


def generate_regression_matrix(directory, *, reuse=False, smoke=False, include_dynamic=False):
    return RegressionInputs(directory).write_manifest(reuse=reuse, smoke=smoke, include_dynamic=include_dynamic)
