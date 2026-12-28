import argparse
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tests.support.regression_phantoms import generate_regression_matrix
def main():
    parser = argparse.ArgumentParser(description="Generate the 24 rigid-tube inputs and the moving-lumen benchmark.")
    parser.add_argument('--output', type=Path, default=ROOT/'data/phantoms')
    args = parser.parse_args()
    rows = generate_regression_matrix(args.output, include_dynamic=True)
    print(f'Generated {len(rows)} inputs: {args.output}')
if __name__ == '__main__':
    main()
