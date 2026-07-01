# Recommendation Engine

Computes product similarity recommendations using CLIP visual embeddings stored in Pinecone.

## Strategy Types

| Strategy | Method | Description |
|---|---|---|
| `VISUAL_SIMILARITY` | Cosine similarity on CLIP embeddings | "Looks like this" recommendations |
| `STYLE_MATCH` | Filter by style + embedding similarity | Same aesthetic style suggestions |
| `FREQUENTLY_BOUGHT_TOGETHER` | Collaborative filtering on order_items | "Customers also bought" |
| `PRICE_RANGE` | Embedding + price band filter | "Similar at this price point" |

## Batch Refresh Job

Recommendations are pre-computed nightly (not real-time) and stored in the `recommendations` table.

```
recommendation/
├── engine.py            # Main similarity computation engine
├── collaborative.py     # Collaborative filtering (bought together)
├── refresh_job.py       # Nightly batch refresh script
└── README.md
```

## Running the Refresh

```bash
cd recommendation
python refresh_job.py --strategy all --limit 1000000
```
