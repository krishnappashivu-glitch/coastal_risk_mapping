import gzip
import json
from pathlib import Path

import joblib


ROOT = Path(__file__).resolve().parents[1]


def export_model():
    model = joblib.load(ROOT / "ml" / "saved_model.pkl")
    forest = {
        "features": model.feature_names_in_.tolist(),
        "classes": model.classes_.tolist(),
        "importance": model.feature_importances_.tolist(),
        "trees": [],
    }
    for estimator in model.estimators_:
        tree = estimator.tree_
        nodes = []
        for index, left in enumerate(tree.children_left):
            if left == -1:
                weights = tree.value[index, 0]
                nodes.append((weights / weights.sum()).tolist())
            else:
                nodes.append([
                    int(tree.feature[index]), float(tree.threshold[index]),
                    int(left), int(tree.children_right[index]),
                ])
        forest["trees"].append(nodes)

    payload = json.dumps(forest, separators=(",", ":"), allow_nan=False)
    (ROOT / "netlify" / "server" / "forest.json.gz").write_bytes(
        gzip.compress(payload.encode(), mtime=0)
    )


if __name__ == "__main__":
    export_model()
