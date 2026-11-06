# Evaluation results

Run: 20261105-224923 · answer model `gpt-4.1-mini` · embeddings `text-embedding-3-small` · top-k 5 · 10 questions × 3 methods. Single run, temperature 0.

## Retrieval quality (answerable questions with page-level relevance labels)

| method | n | Precision@5 | Hit@5 | MRR | Recall@5 (capped) |
|---|---|---|---|---|---|
| keyword | 7 | 0.17 | 0.86 | 0.76 | 0.65 |
| vector | 7 | 0.26 | 1.00 | 0.89 | 0.72 |
| hybrid | 7 | 0.17 | 0.86 | 0.69 | 0.65 |

## Number of retrieved passages (retrieval only)

| method | k | Hit@k | Precision@k | Recall@k (capped) |
|---|---|---|---|---|
| keyword | 3 | 0.86 | 0.29 | 0.67 |
| keyword | 5 | 0.86 | 0.17 | 0.65 |
| keyword | 10 | 0.86 | 0.10 | 0.70 |
| vector | 3 | 0.86 | 0.29 | 0.57 |
| vector | 5 | 1.00 | 0.26 | 0.72 |
| vector | 10 | 1.00 | 0.14 | 0.75 |
| hybrid | 3 | 0.86 | 0.29 | 0.67 |
| hybrid | 5 | 0.86 | 0.17 | 0.65 |
| hybrid | 10 | 1.00 | 0.10 | 0.70 |

## Answer quality (auto-graded questions)

| method | correct/partial/incorrect | false refusals | unanswerable refused | citation grade (0-2) | median retrieval ms | median end-to-end ms |
|---|---|---|---|---|---|---|
| keyword | 7/1/1 | 1/7 | 2/2 | 1.67 | 34 | 2452 |
| vector | 8/1/0 | 0/7 | 2/2 | 1.29 | 296 | 3236 |
| hybrid | 8/1/0 | 0/7 | 2/2 | 1.43 | 244 | 3346 |

## Why answers were refused (counts)

| reason | keyword | vector | hybrid |
|---|---|---|---|
| model_insufficient | 2 | 2 | 2 |
| no_verified_quote | 1 | 0 | 0 |

Verifier verdicts on answers that reached verification: keyword: supported 7; vector: supported 8; hybrid: supported 8

## Correctness by question type (c=correct, p=partial, i=incorrect, m=manual review)

| type | keyword | vector | hybrid |
|---|---|---|---|
| ambiguous | 0c 0p 0i 1m | 0c 0p 0i 1m | 0c 0p 0i 1m |
| direct | 4c 0p 0i | 4c 0p 0i | 4c 0p 0i |
| multi_document | 1c 1p 0i | 1c 1p 0i | 1c 1p 0i |
| paraphrase | 0c 0p 1i | 1c 0p 0i | 1c 0p 0i |
| unanswerable | 2c 0p 0i | 2c 0p 0i | 2c 0p 0i |

## Per question

| id | type | method | correctness | citation | hit@k | retr ms | total ms | note |
|---|---|---|---|---|---|---|---|---|
| H01 | direct | keyword | correct | 2 | 1 | 21 | 2105 | all key elements present |
| H01 | direct | vector | correct | 1 | 1 | 269 | 2853 | all key elements present |
| H01 | direct | hybrid | correct | 2 | 1 | 233 | 2158 | all key elements present |
| H02 | direct | keyword | correct | 2 | 1 | 22 | 2500 | all key elements present |
| H02 | direct | vector | correct | 2 | 1 | 204 | 2591 | all key elements present |
| H02 | direct | hybrid | correct | 2 | 1 | 219 | 2663 | all key elements present |
| H03 | direct | keyword | correct | 2 | 1 | 34 | 2404 | all key elements present |
| H03 | direct | vector | correct | 2 | 1 | 217 | 2687 | all key elements present |
| H03 | direct | hybrid | correct | 2 | 1 | 231 | 2531 | all key elements present |
| H04 | direct | keyword | correct | 2 | 1 | 21 | 4072 | all key elements present |
| H04 | direct | vector | correct | 1 | 1 | 295 | 4979 | all key elements present |
| H04 | direct | hybrid | correct | 1 | 1 | 269 | 4265 | all key elements present |
| H05 | multi_document | keyword | correct | 1 | 1 | 60 | 8031 | all key elements present |
| H05 | multi_document | vector | correct | 1 | 1 | 297 | 4036 | all key elements present |
| H05 | multi_document | hybrid | correct | 2 | 1 | 272 | 4491 | all key elements present |
| H06 | multi_document | keyword | partially_correct | 1 | 1 | 40 | 3439 | missing: identity |
| H06 | multi_document | vector | partially_correct | 1 | 1 | 306 | 3620 | missing: security and compliance |
| H06 | multi_document | hybrid | partially_correct | 1 | 1 | 278 | 4028 | missing: security and compliance |
| H07 | paraphrase | keyword | incorrect | n/a | 0 | 35 | 2336 | false refusal: documents contain the answer |
| H07 | paraphrase | vector | correct | 1 | 1 | 315 | 4296 | all key elements present |
| H07 | paraphrase | hybrid | correct | 0 | 0 | 265 | 5214 | all key elements present |
| H08 | ambiguous | keyword | manual | n/a | n/a | 6 | 4289 | manual review required |
| H08 | ambiguous | vector | manual | n/a | n/a | 322 | 5035 | manual review required |
| H08 | ambiguous | hybrid | manual | n/a | n/a | 183 | 5971 | manual review required |
| H09 | unanswerable | keyword | correct | n/a | n/a | 37 | 890 | refused as unsupported |
| H09 | unanswerable | vector | correct | n/a | n/a | 326 | 1005 | refused as unsupported |
| H09 | unanswerable | hybrid | correct | n/a | n/a | 248 | 1545 | refused as unsupported |
| H10 | unanswerable | keyword | correct | n/a | n/a | 39 | 1122 | refused as unsupported |
| H10 | unanswerable | vector | correct | n/a | n/a | 219 | 1291 | refused as unsupported |
| H10 | unanswerable | hybrid | correct | n/a | n/a | 240 | 1267 | refused as unsupported |

## Needs human review (ambiguous questions)

**H08 · keyword** — Tell me about pricing.
- expected behavior: Too broad. Acceptable: a short cited overview of AWS pricing (pay as you go, calculators) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): AWS pricing is flexible and transparent, allowing you to pay only for what you use. Pricing models include On-Demand Instances (pay by hour or second with no long-term commitments), Savings Plans (commit to consistent usage for 1 or 3 years for lower prices), Spot Instances (use spare capacity at up to 90% discount), and Reserved Instances (prepay for capacity to get up to 75% discount). You can reduce costs by turning off unused instances and choosing the right pricing model for your workload. 
- citations: How AWS Pricing Works p.9, AWS Well-Architected Framework: Cost Optimization Pillar p.108, How AWS Pricing Works p.8, Overview of Amazon Web Services p.45

**H08 · vector** — Tell me about pricing.
- expected behavior: Too broad. Acceptable: a short cited overview of AWS pricing (pay as you go, calculators) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): AWS pricing is based on a pay-as-you-go model where you pay for what you use, with options to pay less as you use more or reserve capacity. There are multiple pricing models including On-Demand Instances (pay by the hour or second with no long-term commitments), Savings Plans (commit to consistent usage for one or three years for lower prices), Spot Instances (use spare capacity at discounted rates), and Reserved Instances (prepay for capacity for up to 75% discount). Pricing can vary by region 
- citations: How AWS Pricing Works p.3, AWS Well-Architected Framework: Cost Optimization Pillar p.108, How AWS Pricing Works p.23, AWS Well-Architected Framework: Cost Optimization Pillar p.103, AWS Well-Architected Framework: Cost Optimization Pillar p.114

**H08 · hybrid** — Tell me about pricing.
- expected behavior: Too broad. Acceptable: a short cited overview of AWS pricing (pay as you go, calculators) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): AWS pricing is flexible and transparent, allowing you to pay only for what you use. There are multiple pricing models to suit different needs: On-Demand Instances let you pay by the hour or second with no long-term commitments; Savings Plans offer lower prices in exchange for a one- or three-year usage commitment; Spot Instances provide spare capacity at up to 90% discount without upfront commitment; and Reserved Instances offer up to 75% discount by prepaying for capacity. AWS Pricing Calculato
- citations: AWS Well-Architected Framework: Cost Optimization Pillar p.108, How AWS Pricing Works p.9, How AWS Pricing Works p.8, AWS Well-Architected Framework: Cost Optimization Pillar p.103

## Failures and partial answers

**H06 · keyword** — partially_correct: missing: identity
- question: Which exam domain covers security, and what is the first design principle of the Security pillar?
- answer: The exam domain that covers security is Domain 2: Security and Compliance, which accounts for 30% of scored content in the AWS Certified Cloud Practitioner (CLF-C02) exam. The first design principle of the Security pillar is to train for application security, which involves providing training to your team on secure development and operation practices to help them build secure and high-quality soft

**H06 · vector** — partially_correct: missing: security and compliance
- question: Which exam domain covers security, and what is the first design principle of the Security pillar?
- answer: The exam domain that covers security is the Security pillar of the AWS Well-Architected Framework. The first design principle of the Security pillar is to implement a strong identity foundation, which includes implementing the principle of least privilege, enforcing separation of duties with appropriate authorization for each interaction with AWS resources, centralizing identity management, and ai

**H06 · hybrid** — partially_correct: missing: security and compliance
- question: Which exam domain covers security, and what is the first design principle of the Security pillar?
- answer: The exam domain that covers security is the Security pillar of the AWS Well-Architected Framework. The first design principle of the Security pillar is to implement a strong identity foundation, which includes implementing the principle of least privilege and enforcing separation of duties with appropriate authorization for each interaction with AWS resources.

**H07 · keyword** — incorrect: false refusal: documents contain the answer
- question: How can I get an alert when my spending is about to go over a limit I set?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

## Limitations

- Correctness is a first-pass automatic check (key phrases per annotated element); the team must review the per-question table and the manual items before reporting final grades.
- Relevance is judged per PDF page from annotations written before the run; a correct passage on an unlisted page counts as a miss.
- 15 questions, one run, one corpus: differences between methods are indicative, not statistically significant.
- Q03 and Q13 were run during development (Q13's failure led to a prompt rule), so they are not blind tests.
- Latency excludes one warm-up query (model and index load); vector latency includes the OpenAI embedding call.
- Chunk size was not varied (fixed 450-token sentence-aware chunks within a page).
