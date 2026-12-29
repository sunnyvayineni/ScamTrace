"""The machine learning part: learns wording from examples.

TF-IDF turns a message into numbers (which words and letter groups it uses), and logistic
regression learns how much each one points to a scam. It is small, fast and explainable.
The model only supports the rules. On its own it can say "be careful", never "this is a scam".

Train and measure:  python -m app.engine.model
"""
import csv
import json
import re
from pathlib import Path

import joblib
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import FeatureUnion, Pipeline

from .links import find
from .text import clean

DATA = Path(__file__).resolve().parents[2] / "data"
MODEL_FILE = DATA / "model.joblib"
METRICS_FILE = DATA / "model_metrics.json"


def mask(message: str) -> str:
    """Replace links, numbers and amounts with a marker so the model learns wording, not one phone number."""
    text = clean(message).text
    found = find(text)
    spans = [(x.start, x.end, " officiallink " if x.official else " linktoken ") for x in found.links]
    spans += [(s, e, " tollfreetoken " if value.startswith("1800") else " phonetoken ") for value, s, e in found.phones]
    spans += [(s, e, " upitoken ") for _, s, e in found.upis]
    spans += [(s, e, " emailtoken ") for _, s, e in found.emails]
    out, position = [], 0
    for start, end, token in sorted(spans):
        if start >= position:
            out += [text[position:start], token]
            position = end
    out.append(text[position:])
    text = "".join(out)
    text = re.sub(r"(?:₹|rs\.?|inr|£|\$)\s?[\d,.]+", " moneytoken ", text)
    return re.sub(r"\d[\d,.:]*", " numtoken ", text)


def build() -> Pipeline:
    return Pipeline([
        ("features", FeatureUnion([
            ("words", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, token_pattern=r"(?u)\b\w+\b")),
            ("letters", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, sublinear_tf=True, max_features=60000)),
        ])),
        ("classifier", LogisticRegression(C=8, class_weight="balanced", max_iter=2000)),
    ])


def load_data() -> tuple[list[str], list[int], list[str], list[float]]:
    from data.make_india_messages import rows

    texts, labels, groups, weights = [], [], [], []
    seen = set()
    with open(DATA / "uci_sms.tsv", encoding="utf-8") as handle:
        for label, message in csv.reader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            masked = mask(message)
            if masked in seen:      # the public set has many copies; keep one of each
                continue
            seen.add(masked)
            texts.append(masked)
            labels.append(int(label == "spam"))
            groups.append(f"uci-{len(texts)}")
            weights.append(1.0)
    for message, label, group in rows():
        texts.append(mask(message))
        labels.append(label)
        groups.append(group)
        weights.append(2.5)         # Indian messages matter more here than old British ones
    # Messages first used to test the engine. Once we have fixed something because of a test
    # message it is no longer a fair test, so it joins the training data and new ones are written.
    for name in ("messages_dev", "messages_dev2", "messages_dev3", "messages_dev4"):
        for number, line in enumerate((DATA / f"{name}.tsv").read_text(encoding="utf-8").splitlines()):
            label, message = line.split("\t", 1)
            texts.append(mask(message))
            labels.append(int(label == "scam"))
            groups.append(f"india-{name}-{number}")
            weights.append(8.0)
    return texts, labels, groups, weights


def train() -> dict:
    texts, labels, groups, weights = load_data()
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=7)
    # No sample weights while measuring, so this is a slightly cautious estimate.
    probabilities = cross_val_predict(build(), texts, labels, groups=groups, cv=folds, method="predict_proba")[:, 1]

    def score(keep) -> dict:
        y = [labels[i] for i in keep]
        p = [probabilities[i] for i in keep]
        guess = [int(v >= 0.5) for v in p]
        precision, recall, f1, _ = precision_recall_fscore_support(y, guess, average="binary", zero_division=0)
        tn, fp, fn, tp = confusion_matrix(y, guess).ravel()
        return {"messages": len(y), "precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3),
                "average_precision": round(average_precision_score(y, p), 3),
                "false_alarms": int(fp), "missed": int(fn), "caught": int(tp), "correctly_cleared": int(tn)}

    metrics = {
        "method": "5-fold cross-validation; variations of one pattern never appear in both training and testing",
        "all": score(range(len(labels))),
        "uci_public_set": score([i for i, g in enumerate(groups) if g.startswith("uci")]),
        "indian_patterns": score([i for i, g in enumerate(groups) if g.startswith("india")]),
        "sklearn": sklearn.__version__,
    }
    model = build().fit(texts, labels, classifier__sample_weight=weights)
    joblib.dump({"sklearn": sklearn.__version__, "model": model}, MODEL_FILE, compress=3)
    METRICS_FILE.write_text(json.dumps(metrics, indent=2))
    return metrics


_model: Pipeline | None = None


def load() -> Pipeline:
    global _model
    if _model is None:
        saved = joblib.load(MODEL_FILE) if MODEL_FILE.exists() else None
        if not saved or saved["sklearn"] != sklearn.__version__:
            train()
            saved = joblib.load(MODEL_FILE)
        _model = saved["model"]
    return _model


def probability(message: str) -> float:
    return float(load().predict_proba([mask(message)])[0, 1])


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
