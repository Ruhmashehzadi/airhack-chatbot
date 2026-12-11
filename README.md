# License Sahulat 🚗

A chatbot that guides people through getting a Punjab driving licence in English, Urdu and Roman Urdu.
**Every answer is a passage from `license_kb.csv`, shown with its source.** No LLM writes any answer.

## How it works
1. **Input checks** (`search.validate_user_input`): empty input handled, max 500 characters, HTML/script tags stripped.
2. **Safety**: prompt-injection requests are blocked; CNIC, phone numbers and emails are masked before logging.
3. **Hybrid search** (`search.Index.rank`): BM25 keyword score + multilingual embedding score
   (`paraphrase-multilingual-MiniLM-L12-v2`), combined as `0.6 × embedding + 0.4 × BM25`.
   Misspelled Roman Urdu is fixed with a synonym list and closest-word matching.
4. **Confidence threshold**: if the best score is too low, the bot replies with the *Maazrat!* line.
5. **Unsafe passages** (scam forwards, hidden instructions, fake links, e.g. L19 and L48) are detected when the CSV
   loads and are never shown as answers.
6. **Conflicts**: if top passages give different figures, the newest official source is shown first, with a warning
   and the other versions. Old notices and rules for other places (India, Sindh, Islamabad, Ring Road, Murree) rank
   lower unless the user asks about them.
7. **Admin page**: password from Streamlit secrets / `.env`, constant-time comparison, lockout after 5 failures.
   **Rate limit**: 8 messages per minute per user, kept on the server.

## Data update
Put `license_kb_v2.csv` in `data/`. The app picks the newest `license_kb*.csv` automatically and rebuilds the index.
No code change is needed.

## Run
```
pip install -r requirements.txt
python eval.py                 # Recall@3, Recall@5, MRR for BM25 / embeddings / hybrid, best threshold
python -m streamlit run app.py
```
Admin password: copy `.env.example` to `.env` (local) or set `ADMIN_PASSWORD` in Streamlit Cloud secrets.

## Results
See the About page in the app, or `eval_results.json`.

## Biggest remaining risk
The admin page writes to the CSV on the server, and a stolen admin password could add a fake passage that then
looks official. Fix: store edits in a database with an approval step, require a second factor for admin login,
and run the same unsafe-passage checks on every admin edit (already partly done: tags are stripped and links must be https).
