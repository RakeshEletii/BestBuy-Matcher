# BestBuy Matcher

Matches Newegg product listings to their corresponding Best Buy pages
using the [Serper.dev](https://serper.dev) Google Search API.

---

## Project Structure

```
bestbuy_matcher/
├── main.py                  ← entry point  (run this)
├── requirements.txt
├── .env.example             ← copy to .env and fill in your API key
│
├── config/
│   └── settings.py          ← ALL tuneable parameters live here
│
├── core/
│   ├── models.py            ← typed data containers (SearchResult, MatchResult)
│   ├── query_builder.py     ← converts product names → search queries
│   ├── serper_client.py     ← HTTP client with retry / rate-limit handling
│   └── matcher.py           ← scores results and assigns MatchStatus
│
├── output/
│   └── excel_writer.py      ← saves formatted .xlsx with colour-coding
│
└── utils/
    └── logger.py            ← console + rotating-file logger
```

---

## Setup

### 1 — Python version
Python **3.10+** required.

### 2 — Install dependencies
```bash
pip install -r requirements.txt
```

### 3 — Get a free Serper API key
1. Go to **https://serper.dev** and sign up (no credit card required).
2. Your dashboard shows your API key immediately.
3. The free tier includes **2,500 searches** — enough for a 2,300-product run.

### 4 — Configure your environment
```bash
cp .env.example .env
```
Edit `.env` and add your key:
```
SERPER_API_KEY=your_key_here
```

### 5 — Set your input file path
Open `config/settings.py` and update `INPUT_FILE` to point to your spreadsheet:
```python
INPUT_FILE = ROOT_DIR / "BB.xlsx"          # adjust as needed
OUTPUT_FILE = ROOT_DIR / "BB_bestbuy_matched.xlsx"
```
Also confirm `PRODUCT_NAME_COL` matches your column name (default: `"product_name"`).

---

## Usage

```bash
python main.py
```

### Output columns added to the spreadsheet

| Column | Description |
|--------|-------------|
| `BB_Product_Name` | Best Buy product title |
| `BB_URL` | Best Buy product page URL |
| `BB_Snippet` | Google search snippet (useful for spot-checking) |
| `BB_Match_Status` | Confidence level (see below) |
| `BB_Search_Query` | Exact query sent to Serper (useful for debugging) |

### Match status colour coding

| Status | Colour | Meaning |
|--------|--------|---------|
| ✅ Matched | Green | Strong word-overlap between Newegg and BB titles |
| 🟡 Closest Match | Yellow | Partial overlap — likely the same product |
| 🟠 Low Confidence | Orange | URL found but titles diverge significantly |
| ❌ Not Found | Red | No Best Buy product page returned |
| 🔴 ERROR | Grey | API or processing error on this row |

---

## Resume / Checkpoint

If the script is interrupted, simply **re-run** `python main.py`.  
It detects the partial output file and skips already-processed rows automatically.
Progress is also saved to disk every **50 rows** (configurable via `CHECKPOINT_EVERY`).

---

## Configuration Reference (`config/settings.py`)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `MAX_QUERY_LENGTH` | `80` | Max chars of product name in the search query |
| `STRIP_PARENS` | `True` | Strip parenthetical spec noise from product names |
| `SERPER_NUM_RESULTS` | `3` | Number of Google results to fetch per query |
| `DELAY_BETWEEN_REQUESTS` | `0.35` | Seconds between API calls |
| `MAX_RETRIES` | `3` | Retry attempts before marking a row as ERROR |
| `CHECKPOINT_EVERY` | `50` | Save progress every N rows |
| `MATCH_THRESHOLD_HIGH` | `0.50` | Word-overlap score for "Matched" |
| `MATCH_THRESHOLD_MED` | `0.25` | Word-overlap score for "Closest Match" |

---

## Cost Estimate

| Products | Serper cost |
|----------|-------------|
| 2,300 | **Free** (within 2,500 free-tier quota) |
| 5,000 | ~$0.75 |
| 10,000 | ~$1.50 |
| 50,000 | ~$7.50 |

---

## Logs

A full debug log is written to `matcher.log` in the project root.  
Console output is INFO-level only.
