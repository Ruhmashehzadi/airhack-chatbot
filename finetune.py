"""Fine-tune the embedding model on the licence data (optional).

Training pairs come only from the knowledge base: each passage's title is paired with its own text,
so the model learns which questions-like titles belong to which passages. test_queries.csv is NEVER used
for training, so the evaluation stays honest. Unsafe passages (scams, hidden instructions) are skipped.

Run:  python finetune.py            -> saves the model in models/sahulat-minilm
Then: set MODEL_NAME=models/sahulat-minilm and run eval.py to compare with the base model.
"""
import os
import time

from datasets import Dataset
from sentence_transformers import SentenceTransformer, SentenceTransformerTrainer, SentenceTransformerTrainingArguments
from sentence_transformers.losses import MultipleNegativesRankingLoss

import config
import search

OUT = "models/sahulat-minilm"


def training_pairs(df):
    pairs = []
    for row in df[~df["unsafe"]].itertuples():
        pairs.append((row.title, row.text))                      # title -> passage
        first = row.text.split(". ")[0]
        if len(first) > 20 and first != row.text:
            pairs.append((first, row.title + " " + row.text))    # first sentence -> full passage
    return pairs


def main():
    paths = sorted({os.path.join("data", f) for f in os.listdir("data") if f.startswith("license_kb") and f.endswith(".csv")})
    frames = [search.load_kb(p) for p in paths]                   # both data sets; duplicate ids keep the newest
    import pandas as pd
    df = pd.concat(frames).drop_duplicates("id", keep="last").reset_index(drop=True)
    pairs = training_pairs(df)
    print(f"Training on {len(pairs)} pairs from {len(df)} passages ({', '.join(os.path.basename(p) for p in paths)})")
    model = SentenceTransformer(config.MODEL_NAME, device="cpu")
    args = SentenceTransformerTrainingArguments(
        output_dir="models/checkpoints", num_train_epochs=4, learning_rate=3e-5, per_device_train_batch_size=16,
        batch_sampler="no_duplicates", report_to="none", save_strategy="no", logging_steps=10, seed=42)
    data = Dataset.from_dict({"anchor": [a for a, _ in pairs], "positive": [p for _, p in pairs]})
    start = time.time()
    SentenceTransformerTrainer(model=model, args=args, train_dataset=data,
                               loss=MultipleNegativesRankingLoss(model)).train()
    model.save_pretrained(OUT)
    print(f"Saved to {OUT} in {(time.time() - start) / 60:.1f} minutes")


if __name__ == "__main__":
    main()
