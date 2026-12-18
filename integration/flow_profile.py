"""Compile one explicit BOSTA 70 data source for both inline entry points."""
import hashlib
import json
from pathlib import Path


def load_profile(path: Path):
    def read(name):
        return json.loads((path.parent / name).read_text(encoding="utf-8"))

    config = json.loads(path.read_text(encoding="utf-8"))
    if config["system"] != "BOSTA 70":
        raise ValueError("Forventede BOSTA 70")
    catalog = read(config.pop("catalogFile"))
    catalog["bracing"] = catalog.pop("companyBracingChoices", {})
    documents = read(config.pop("documentsFile")) if "documentsFile" in config else {"sources": []}
    items = catalog["items"]
    ids = {i["id"] for i in items}
    if not items or len(ids) != len(items) or config["initial"] not in ids:
        raise ValueError("Ugyldige eller manglende del-ID'er")
    # Identity of the actual build input, not a claimed manufacturer revision.
    data = json.dumps([config, catalog], sort_keys=True, ensure_ascii=False).encode()
    revision = "sha256:" + hashlib.sha256(data).hexdigest()
    for item in items:
        dims = item["dimensions"]
        lengths = [dims[k]["length"]["valueMm"] for k in ("effective", "physical", "designation")]
        # Keep flow-14 copy behaviour. This fallback is NOT an effective dimension.
        item["deckLength"] = (lengths[0] or lengths[1] or lengths[2]) if item["group"] == config["deckGroup"] else None
        item["braceLengths"] = [int(mm) for mm, labels in catalog["bracing"].items()
                                if item["label"] in labels]
    return {**config, **catalog, "revision": revision}, documents


def inline(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
