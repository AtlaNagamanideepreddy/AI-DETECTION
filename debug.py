import sys
from transformers import pipeline

try:
    print("Loading model...")
    pipe = pipeline("image-classification", model="prithivMLmods/Deep-Fake-Detector-v2-Model")
    print(f"LABELS ARE: {pipe.model.config.id2label}")
except Exception as e:
    print(f"ERROR: {e}")
