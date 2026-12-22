# Part D · Grounded policy answers

## Objective and architecture

Find relevant sections of the synthetic Care Policy Handbook and show a verifiable
source. The path is local CPU embedding → cosine ranking → common threshold →
structured prompt → deterministic Python extractive mock. No generative model,
paid service or API key participates. Expected IDs exist only in evaluation.

## Source and indexing

The original Markdown has 3,013 characters including CRLF line endings.
The section parser excludes the handbook title and keeps each complete heading,
body and trailing whitespace. It validates exactly one of each ID P01–P12.
There are 12 section chunks and 16 fixed chunks. The latter
cover the entire source without overlap in blocks of 200 characters, ending in
13 characters. Zero-based offsets exclude the end.
Examples of exact word splits follow. The slash marks a boundary, not source text.

- Offset 400 splits origina / l
- Offset 1000 splits r / eceive
- Offset 1200 splits co / nfirmed,
- Offset 1400 splits Del / ivery
- Offset 1600 splits O / rder
- Offset 2000 splits checko / ut.
- Offset 2400 splits sc / reens,
- Offset 2600 splits Benef / its

Fixed chunks record every overlapping policy and its character count.
The primary ID owns the most characters, with earlier sections winning ties.
Hit@3 considers three chunks, without deduplicating repeated IDs. A partial
passage can therefore receive credit even when it lacks the answer.

## Vectors and persistence

The Part C cached all-MiniLM-L6-v2 revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` runs on CPU.
Complete Markdown passages and unstemmed questions are encoded directly.
Batch size is 16. Validated finite unit vectors have dimensions
12 × 384 and 16 × 384.
data/processed/policy_sections.json and policy_fixed.json store readable
numeric arrays alongside chunk ID, policy ID, title, source text, offsets,
revision and strategy. Loading checks source alignment, revision, dimensions
and norms without re-encoding. Refresh with `python -m src.policy_store`
after a handbook change. Retrieval returns text and scores without vector payloads.

Custom cosine divides the dot product by both Euclidean lengths, using
rescaling for numerical stability. A zero vector scores zero. Across all
66 unique section pairs the maximum absolute deviation from scikit-learn's
cosine_similarity was 5.551115e-16, within 1e-6.

## Assignment evaluation · 12 original questions

The baseline uses Jaccard similarity on distinct lowercase English words after
stop-word removal. It uses complete sections. Rankings break ties in source order,
including zero-overlap ties. Jaccard and cosine scores have different meanings.
Hit@k counts questions whose expected ID appears in the first k results.

| Method | Hit@1 | Hit@3 |
|---|---:|---:|
| section | 10/12 (83.33%) | 11/12 (91.67%) |
| fixed | 8/12 (66.67%) | 11/12 (91.67%) |
| keyword | 5/12 (41.67%) | 9/12 (75.00%) |

Top IDs and scores before thresholding. The final column describes the section mock.

| Question | Expected | Section | Fixed | Keyword | Outcome |
|---|---|---|---|---|---|
| My food reached after an hour, do I get anything for the wait? | P01 | P04 0.445999 | P04 0.407905 | P04 0.086957 | wrong policy |
| How long until the money is back in my bank account after cancelling? | P02 | P02 0.533959 | P05 0.510406 | P05 0.047619 | correct ID |
| They forgot to include my raita. | P03 | P03 0.303836 | P03 0.314793 | P01 0.000000 | correct ID |
| The biryani was stone cold and soggy when it arrived. | P04 | P04 0.276930 | P04 0.233781 | P04 0.040000 | correct ID |
| Amount debited from my UPI but the order did not go through. | P05 | P05 0.528164 | P05 0.498504 | P02 0.105263 | correct ID |
| Can I pay by cash for a 3000 rupee order? | P06 | P06 0.550656 | P06 0.533360 | P06 0.055556 | correct ID |
| I changed my mind right after placing the order, any charge? | P07 | P07 0.408788 | P04 0.372788 | P07 0.157895 | correct ID |
| Can I use two coupons together? | P08 | P08 0.424650 | P08 0.381694 | P01 0.000000 | correct ID |
| I got a new SIM and need to update my registered number. | P09 | P09 0.499953 | P09 0.321682 | P10 0.076923 | correct ID |
| The app freezes whenever I open the cart. | P10 | P10 0.539832 | P10 0.487184 | P10 0.041667 | correct ID |
| Do Gold members get free delivery on small orders? | P11 | P11 0.732860 | P11 0.715732 | P11 0.294118 | correct ID |
| Nobody solved my issue for three days, who do I talk to? | P12 | P03 0.332236 | P10 0.301531 | P11 0.052632 | wrong policy |

## Common threshold and refusals

Use section rank one for answers. MIN_SCORE = 0.25 was chosen after
examining this small evaluation set. The minimum in-scope score was
0.276930 and maximum local negative score
was 0.073020. Scores at the cutoff are accepted.
In-scope refusals were 0/12 (none).
Correct citations were 10/12. Passing the cutoff cannot establish relevance.

## Local out-of-scope evaluation cases

These three local probes are separate from the assignment questions.
3/3 returned the exact refusal.

| Local question | Nearest ID | Cosine | Actual output |
|---|---|---:|---|
| Explain the process of photosynthesis. | P07 | 0.036165 | No policy found for this question. |
| What is the capital of Japan? | P01 | 0.012489 | No policy found for this question. |
| Write a Python program to sort a list of integers. | P11 | 0.073020 | No policy found for this question. |

## Failure analysis

- The wait question retrieved food quality first. The words food and hour also occur
  in that policy. Compensation came second. Arrival after an hour does not by itself
  establish minutes past the promised ETA.
- The unresolved issue question omitted ticket, escalation and senior executive.
  P12 missed all three top-three rankings. The section mock returned missing-item
  guidance. Both wrong answers quote authentic text that fails to address the issue.
- Fixed windows also missed the refund and cancellation questions at rank one.
  Boundary fragments mix topics or separate conditions and headings.
- The lexical baseline missed coupons versus promo codes and forgot versus missing.
  A zero-score tie happened to place P03 third for raita. Such hits are weak evidence.

## Prompt and exact mock outputs

The runtime template labels Goal, Context, Constraint, Format and Example.
[MEMORY] cannot supply policy evidence. Only the first qualifying section is
quoted after verifying the original ID and text. The examples below include failures.

**1. My food reached after an hour, do I get anything for the wait?**

> Complaints about cold, stale, spilled or unhygienic food must be raised within 1 hour of delivery. Verified complaints receive a refund of up to 100 percent of the affected item value and the restaurant is flagged for review. [P04]

**2. How long until the money is back in my bank account after cancelling?**

> Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02]

**3. They forgot to include my raita.**

> A missing or incorrect item must be reported within 2 hours of delivery. Care will either refund the value of the affected item or arrange a replacement delivery, whichever the customer prefers. [P03]

**4. The biryani was stone cold and soggy when it arrived.**

> Complaints about cold, stale, spilled or unhygienic food must be raised within 1 hour of delivery. Verified complaints receive a refund of up to 100 percent of the affected item value and the restaurant is flagged for review. [P04]

**5. Amount debited from my UPI but the order did not go through.**

> If money is deducted but the order is not confirmed, the amount is reversed automatically within 48 hours. If the reversal has not appeared after 48 hours, the customer should contact care with the transaction reference. [P05]

**6. Can I pay by cash for a 3000 rupee order?**

> Cash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option. [P06]

**7. I changed my mind right after placing the order, any charge?**

> An order can be cancelled free of charge within 60 seconds of placing it. After the restaurant accepts the order, a cancellation fee equal to 50 percent of the order value applies. Once the order is picked up it cannot be cancelled. [P07]

**8. Can I use two coupons together?**

> Only one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers. [P08]

**9. I got a new SIM and need to update my registered number.**

> The registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification. [P09]

**10. The app freezes whenever I open the cart.**

> For crashes, freezing or blank screens, customers should update the app to the latest version and clear its cache. If the problem continues, care logs a technical ticket and shares the ticket number. [P10]

**11. Do Gold members get free delivery on small orders?**

> Gold members get free delivery on orders above 199 INR and priority handling of care tickets. Membership is granted to customers with 12 or more orders in the last 90 days. [P11]

**12. Nobody solved my issue for three days, who do I talk to?**

> A missing or incorrect item must be reported within 2 hours of delivery. Care will either refund the value of the affected item or arrange a replacement delivery, whichever the customer prefers. [P03]

## Retrieval versus fine-tuning

- Rebuilding an index updates policy knowledge without touching model weights.
- Fine-tuning typically requires revised examples and another optimization run.
- Retrieval exposes passages and stable IDs that reviewers can check.
- Fine-tuning alone gives no guarantee that a citation exists or is current.
- Extractive responses constrain invented provisions but can quote an irrelevant source.
- Fine-tuning may improve style and routing, with additional training and evaluation cost.
- A small CPU index is practical for frequent policy changes and simple audits.
- Retrieval adds query-time embedding work and needs ongoing ranking evaluation.

## Limitations and next steps

Only twelve positive and three unrelated negative cases were evaluated. These are
development results, not independent estimates. Try difficult near-domain negatives,
paraphrases and multilingual queries on a new split. Compare hybrid ranking and
reranking, and ask for clarification on ambiguous requests. No customer action
is taken by this simulation.
