"""Quick test for label mapping logic."""

LABEL_MAP = {
    "artificial": "AI-Generated",
    "ai-generated": "AI-Generated",
    "ai generated": "AI-Generated",
    "ai": "AI-Generated",
    "deepfake": "AI-Generated",
    "fake": "AI-Generated",
    "generated": "AI-Generated",
    "synthetic": "AI-Generated",
    "human": "Real",
    "real": "Real",
    "realism": "Real",
    "human_generated": "Real",
    "natural": "Real",
    "authentic": "Real",
}

def normalise_label(raw):
    normalised = LABEL_MAP.get(raw.strip().lower())
    if normalised is None:
        lower = raw.strip().lower()
        if any(k in lower for k in ("fake", "ai", "artificial", "generated", "synthetic")):
            return "AI-Generated"
        if any(k in lower for k in ("real", "human", "natural", "authentic")):
            return "Real"
        return raw.strip().title()
    return normalised

# Test all possible model labels
test_labels = [
    # umm-maybe/AI-image-detector labels
    ("artificial", "AI-Generated"),
    ("human", "Real"),
    # Organika/sdxl-detector labels
    ("ai", "AI-Generated"),
    ("real", "Real"),
    # prithivMLmods/Deep-Fake-Detector-v2-Model labels
    ("Realism", "Real"),
    ("Deepfake", "AI-Generated"),
    # Edge cases
    ("ARTIFICIAL", "AI-Generated"),
    ("HUMAN", "Real"),
    ("  Real  ", "Real"),
    ("fake", "AI-Generated"),
]

print("Label mapping tests:")
all_passed = True
for raw, expected in test_labels:
    result = normalise_label(raw)
    status = "PASS" if result == expected else "FAIL"
    if status == "FAIL":
        all_passed = False
    print(f"  {status}: {raw!r:20s} -> {result!r:15s} (expected {expected!r})")

print()
if all_passed:
    print("ALL TESTS PASSED!")
else:
    print("SOME TESTS FAILED!")
