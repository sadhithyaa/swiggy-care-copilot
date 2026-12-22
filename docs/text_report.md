# Part C · Synthetic support ticket classification

## Data and split

900 tickets, 673 distinct raw strings, six classes of 150.
A stratified 80/20 split (seed 42) gives 720 training and 180 test rows,
120 and 30 per category respectively. Both classifiers share these exact rows.
Only ticket text enters the estimators. Class indices follow the table order below.

## Processing

Lowercase and discard links, mentions, hashtags and ORD references. Extract English
letter runs, discarding numbers and punctuation. The lexical model removes
scikit-learn English stop words then uses NLTK English Snowball stemming.
This requires no corpus download. MiniLM keeps stop words and inflections.

| ticket_id | ticket_text | Clean tokens | After stop words and stemming |
| --- | --- | --- | --- |
| T0545 | I was promised a refund but nothing has come back to my account, very disappointed!!! | i was promised a refund but nothing has come back to my account very disappointed | promis refund come account disappoint |
| T0161 | GOT PANEER INSTEAD OF CHICKEN, WRONG ITEM DELIVERED, THIS IS URGENT | got paneer instead of chicken wrong item delivered this is urgent | got paneer instead chicken wrong item deliv urgent |
| T0439 | CARD WAS CHARGED AND THE APP SAYS PAYMENT PENDING, THIS IS URGENT | card was charged and the app says payment pending this is urgent | card charg app say payment pend urgent |
| T0261 | incomplete order delivered, the raita is absent https://help.example.com/t/6474 | incomplete order delivered the raita is absent | incomplet order deliv raita absent |
| T0033 | order delayed by almost an hour, nobody is updating me, thanks | order delayed by almost an hour nobody is updating me thanks | order delay hour updat thank |

Delayed becomes delay, connecting tense variants. Charged becomes charg, matching
charging but losing dictionary spelling. Delivered becomes deliv, combining verb
forms while leaving the related noun delivery distinct. Stop word removal can
discard negation. The encoder retains words such as not.

## Document-term matrices

Both sparse matrices use the same 170 unigrams fitted on the 720 training
rows. All-row exports preserve raw CSV order. Sparsity is the percentage of zero cells.

| Type | Rows | Shape | Nonzero | Sparse % | Top by full column sum |
| --- | --- | --- | --- | --- | --- |
| bow | training | (720, 170) | 4724 | 96.1405 | order, refund, payment, item, money, arriv, receiv, deliveri |
| bow | all | (900, 170) | 5928 | 96.1255 | order, refund, payment, item, money, arriv, receiv, deliveri |
| tfidf | training | (720, 170) | 4724 | 96.1405 | order, refund, payment, item, money, receiv, wait, cancel |
| tfidf | all | (900, 170) | 5928 | 96.1255 | order, refund, payment, item, money, receiv, wait, cancel |

### Manual calculation for T0545

Use all 900 processed documents for this illustration only. For come,
TF = 1/5, IDF = ln(900/25) = 3.583519.
The product is 0.716704. These are the five highest scores.

| Stem | TF × IDF |
| --- | --- |
| come | 0.7167 |
| promis | 0.5627 |
| account | 0.5225 |
| disappoint | 0.5079 |
| refund | 0.3885 |

The trained vectorizer instead uses raw counts, smoothed IDF
(1 + ln((1+N)/(1+df))) and L2 normalization on the training vocabulary.

## Training

- TF-IDF with multinomial Logistic Regression, lbfgs, L2, C=1, seed 42 and up to 1,000 iterations.
- Frozen [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41)
  from revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41. Run `python -m src.minilm` once to cache official files
  in models/minilm. Weight SHA-256 is `53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db`. Inference uses local files only.
  Mean pooling, normalized float32 output, batch size 32 on CPU, shape (900, 384).
- PyTorch Linear 384 → 128, ReLU, dropout 0.25, Linear 128 → 6.
  CrossEntropyLoss on raw logits and integer targets. AdamW with learning rate
  0.002 and weight decay 0.01, batch size 32, shuffled training rows, seed 42,
  two CPU threads, 100 epochs. Dropout is disabled at evaluation. Loss below is
  the sample-weighted training epoch mean.

| Epoch | Loss |
| --- | --- |
| 10 | 0.0676 |
| 20 | 0.023 |
| 30 | 0.0174 |
| 40 | 0.0083 |
| 50 | 0.0051 |
| 60 | 0.0031 |
| 70 | 0.0032 |
| 80 | 0.0022 |
| 90 | 0.0012 |
| 100 | 0.0013 |

## Held-out results

| Model | Accuracy | Macro P | Macro R | Macro F1 | Bytes |
| --- | --- | --- | --- | --- | --- |
| tfidf | 0.95 | 0.9519 | 0.95 | 0.95 | 13084 |
| mlp | 0.9778 | 0.9783 | 0.9778 | 0.9779 | 203097 |


### tfidf

| Category | precision | recall | f1-score | support |
| --- | --- | --- | --- | --- |
| app_or_account | 0.9032 | 0.9333 | 0.918 | 30.0 |
| food_quality | 1.0 | 0.9333 | 0.9655 | 30.0 |
| late_delivery | 0.9355 | 0.9667 | 0.9508 | 30.0 |
| payment_failure | 0.9375 | 1.0 | 0.9677 | 30.0 |
| refund_status | 1.0 | 0.9 | 0.9474 | 30.0 |
| wrong_or_missing_item | 0.9355 | 0.9667 | 0.9508 | 30.0 |

Rows are true labels. Columns are predictions.

| Actual | app_or_account | food_quality | late_delivery | payment_failure | refund_status | wrong_or_missing_item |
| --- | --- | --- | --- | --- | --- | --- |
| app_or_account | 28 | 0 | 1 | 1 | 0 | 0 |
| food_quality | 1 | 28 | 0 | 0 | 0 | 1 |
| late_delivery | 1 | 0 | 29 | 0 | 0 | 0 |
| payment_failure | 0 | 0 | 0 | 30 | 0 | 0 |
| refund_status | 1 | 0 | 0 | 1 | 27 | 1 |
| wrong_or_missing_item | 0 | 0 | 1 | 0 | 0 | 29 |

### mlp

| Category | precision | recall | f1-score | support |
| --- | --- | --- | --- | --- |
| app_or_account | 0.9355 | 0.9667 | 0.9508 | 30.0 |
| food_quality | 1.0 | 0.9667 | 0.9831 | 30.0 |
| late_delivery | 1.0 | 0.9667 | 0.9831 | 30.0 |
| payment_failure | 0.9677 | 1.0 | 0.9836 | 30.0 |
| refund_status | 0.9667 | 0.9667 | 0.9667 | 30.0 |
| wrong_or_missing_item | 1.0 | 1.0 | 1.0 | 30.0 |

Rows are true labels. Columns are predictions.

| Actual | app_or_account | food_quality | late_delivery | payment_failure | refund_status | wrong_or_missing_item |
| --- | --- | --- | --- | --- | --- | --- |
| app_or_account | 29 | 0 | 0 | 1 | 0 | 0 |
| food_quality | 0 | 29 | 0 | 0 | 1 | 0 |
| late_delivery | 1 | 0 | 29 | 0 | 0 | 0 |
| payment_failure | 0 | 0 | 0 | 30 | 0 | 0 |
| refund_status | 1 | 0 | 0 | 0 | 29 | 0 |
| wrong_or_missing_item | 0 | 0 | 0 | 0 | 0 | 30 |

## Error analysis

| Model | ID | True | Predicted | Original ticket |
| --- | --- | --- | --- | --- |
| tfidf | T0596 | refund_status | wrong_or_missing_item | Cancelled my order last week and the money has not returned, also they packed the wrong item and forgot the extra side, this is urgent!!! |
| tfidf | T0547 | refund_status | payment_failure | refund shows processed but I have not received it in my bank, also transaction declined error but balance reduced, thanks |
| tfidf | T0514 | refund_status | app_or_account | cancelled my order last week and the money has not returned, also the app crashes every time I open the cart, thanks order #ORD000755 @support #worstservice |
| tfidf | T0177 | wrong_or_missing_item | late_delivery | MY COLD COFFEE WAS NOT IN THE PACKAGE AT ALL, ALSO THE DELIVERY PARTNER IS TAKING FOREVER AND THE TRACKER IS STUCK order #ORD000288 @support #worstservice |
| tfidf | T0744 | food_quality | app_or_account | FOUND A HAIR IN MY BUTTER NAAN, THIS IS UNHYGIENIC, ALSO THE APP CRASHES EVERY TIME I OPEN THE CART |
| tfidf | T0091 | late_delivery | app_or_account | the delivery partner is taking forever and the tracker is stuck, also the promo code field does not load and the screen goes blank |
| tfidf | T0836 | app_or_account | late_delivery | kyc verification is stuck and I cannot continue, also the delivery partner is taking forever and the tracker is stuck |
| tfidf | T0685 | food_quality | wrong_or_missing_item | the masala dosa was spilled everywhere and the packing was leaking, also the item I paid for is missing in the delivery order #ORD001101 |
| tfidf | T0756 | app_or_account | payment_failure | unable to update my delivery address in the application, also the wallet payment did not go through yet money is gone order #ORD001761 |
| mlp | T0514 | refund_status | app_or_account | cancelled my order last week and the money has not returned, also the app crashes every time I open the cart, thanks order #ORD000755 @support #worstservice |
| mlp | T0646 | food_quality | refund_status | The food was cold and tasted stale when it arrived, also i was promised a refund but nothing has come back to my account, this is urgent!!! |
| mlp | T0091 | late_delivery | app_or_account | the delivery partner is taking forever and the tracker is stuck, also the promo code field does not load and the screen goes blank |
| mlp | T0756 | app_or_account | payment_failure | unable to update my delivery address in the application, also the wallet payment did not go through yet money is gone order #ORD001761 |

The table shows all model errors, including shared errors. Likely explanations
are hypotheses based on wording, not proven causal mechanisms.

- T0514 describes a missing refund without using the word refund. A direct app crash complaint competes with it.
- T0646 leads with stale food but the longer second clause explicitly asks about a promised refund.
- T0091 uses stuck for delivery tracking, then describes two specific screen failures.
- T0756 starts with an address update problem. Wallet and missing money strongly signal payment failure.
- T0596 mentions cancellation and money indirectly, followed by the precise terms wrong item. The unigram classifier cannot model clause order.

## Selection and limits

Selected **mlp** by higher held-out macro F1. The lexical baseline exceeds 0.85
and is cheaper to deploy. The neural checkpoint also needs 91,567,913 bytes of
encoder files and a transformer forward pass. Both inference paths cache models.
The required query “my order has not arrived and it is late” returned late_delivery with softmax confidence
0.999998. Inputs without meaningful tokens raise ValueError.
Scores below 0.60 prompt review. This is an uncalibrated heuristic. Multiple
complaints should allow manual rerouting even at high confidence.

55 of 180 test tickets exactly match a training message and 105
match after lexical preprocessing. Synthetic template reuse and selecting on this
holdout can inflate expected performance. Validate on unseen template families,
multilingual requests and a separate test set before operational use.
