"""Demonstrate exact-span evaluation for one sentence with strict BIO tags."""

def spans(tags):
    """Return a set of (entity_type, start, exclusive_end) triples."""
    result = set()
    active_type = None
    start = None
    for pos, tag in enumerate([*tags, "O"]):
        if tag == "O":
            prefix, label = "O", None
        else:
            prefix, sep, label = tag.partition("-")
            if not sep or not label or prefix not in {"B", "I"}:
                raise ValueError(f"invalid BIO tag at position {pos}: {tag!r}")
        if prefix == "I":
            if active_type != label:
                raise ValueError(f"unexpected continuation at position {pos}: {tag!r}")
            continue
        if active_type is not None:
            result.add((active_type, start, pos))
        active_type = label
        start = pos if label is not None else None
    return result


def compare(gold, predicted):
    if len(gold) != len(predicted):
        raise ValueError("gold and prediction must label the same number of tokens")
    actual = spans(gold)
    found = spans(predicted)
    hits = len(actual & found)
    return {
        "token_accuracy": sum(a == b for a, b in zip(gold, predicted)) / len(gold) if gold else None,
        "precision": hits / len(found) if found else None,
        "recall": hits / len(actual) if actual else None,
        "f1": 2 * hits / (len(found) + len(actual)) if found or actual else None,
    }


if __name__ == "__main__":
    gold = "B-PER I-PER O O O O B-ORG I-ORG O".split()
    predicted = "B-PER O O O O O B-ORG I-ORG O".split()
    print("Aster Vale presented a concept at Lantern Lab .")
    for metric, score in compare(gold, predicted).items():
        print(f"{metric}: {score:.4f}")
