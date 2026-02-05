# Supplier Risk Profile (simple)

Simple UI to search the internet for **recent financial news** about a supplier and display results as a **scrollable list**.

## Run locally

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
streamlit run test.py
```

## Notes

- This uses a public **Google News RSS** search feed (no API key).
- Results depend on what Google News returns for the query.
