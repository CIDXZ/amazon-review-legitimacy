# Amazon review legitimacy checker

Paste in an Amazon product link and it pulls every review, gives each one a legitimacy score, and shows the lot in a
desktop window with some quick stats on top.

I built this as part of my research on spotting fake reviews. The idea is simple: a real review usually talks about
the thing you bought. A review that reads like it could be about anything is more suspicious.

## How the score works

1. It opens the product page in Chrome with Selenium and reads the product title.
2. Every word in the title gets expanded with WordNet synonyms, so a "kettle" listing also matches "boiler", "pot"
   and so on.
3. For each review:
   - if it has Amazon's **Verified Purchase** badge, it gets 100
   - if not, the review and each keyword are run through `bert-base-uncased`, and the score is the average cosine
     similarity between them. A review that stays on topic scores high, a generic or off-topic one scores low.
4. It follows the "next page" link until it runs out of reviews.

The window then shows the total reviews, how many are verified, the average legitimacy and star rating, the five most
common words, and a table of every review. Double-click a row to read the full text.

## Running it

```
pip install -r requirements.txt
python review_legitimacy.py
```

It asks for the product URL in a small dialog, scrapes, then opens the results window. You need Chrome installed;
`webdriver-manager` fetches the matching driver for you. The first run also downloads the BERT model and two NLTK word
lists.

## Honest limits

- The "fake" count in the stats is really the number of reviews **without** a Verified Purchase badge. Unverified
  isn't the same as fake, it just means it's worth a closer look. The per-review legitimacy score is the more useful
  number.
- Similarity is measured on BERT's first token embedding, which is a rough signal. A proper version would use a
  sentence embedding model and be trained on labelled fake and real reviews.
- Amazon changes its page layout often, so the CSS selectors may need updating. Scraping Amazon is also against its
  terms of use, so treat this as a research tool and keep it to small, personal runs.
