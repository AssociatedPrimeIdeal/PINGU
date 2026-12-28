handbook.cli({
  "topic": "pwv",
  "cli": "measure case.h5 --with pwv --output-dir results/pwv --no-cache-write",
  "note": [
    "读取 `configs/pwv.json` 中的血管组。病例输出包括 `pwv.json` 和 `pwv_*.png`。",
    "Read the vessel groups from `configs/pwv.json`. Case outputs include `pwv.json` and `pwv_*.png`."
  ]
});
