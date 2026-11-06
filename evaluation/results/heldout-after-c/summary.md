# Evaluation results

Run: 20261105-225317 · answer model `gpt-4.1-mini` · embeddings `text-embedding-3-small` · top-k 5 · 10 questions × 3 methods. Single run, temperature 0.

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
| keyword | 8/1/0 | 0/7 | 2/2 | 1.43 | 22 | 3025 |
| vector | 8/1/0 | 0/7 | 2/2 | 1.29 | 284 | 3242 |
| hybrid | 8/1/0 | 0/7 | 2/2 | 1.43 | 266 | 3036 |

## Why answers were refused (counts)

| reason | keyword | vector | hybrid |
|---|---|---|---|
| model_insufficient | 2 | 2 | 2 |

Verifier verdicts on answers that reached verification: keyword: supported 8; vector: supported 8; hybrid: supported 8

## Correctness by question type (c=correct, p=partial, i=incorrect, m=manual review)

| type | keyword | vector | hybrid |
|---|---|---|---|
| ambiguous | 0c 0p 0i 1m | 0c 0p 0i 1m | 0c 0p 0i 1m |
| direct | 4c 0p 0i | 4c 0p 0i | 4c 0p 0i |
| multi_document | 1c 1p 0i | 1c 1p 0i | 1c 1p 0i |
| paraphrase | 1c 0p 0i | 1c 0p 0i | 1c 0p 0i |
| unanswerable | 2c 0p 0i | 2c 0p 0i | 2c 0p 0i |

## Per question

| id | type | method | correctness | citation | hit@k | retr ms | total ms | note |
|---|---|---|---|---|---|---|---|---|
| H01 | direct | keyword | correct | 2 | 1 | 29 | 1946 | all key elements present |
| H01 | direct | vector | correct | 1 | 1 | 308 | 3043 | all key elements present |
| H01 | direct | hybrid | correct | 2 | 1 | 236 | 2300 | all key elements present |
| H02 | direct | keyword | correct | 2 | 1 | 20 | 2906 | all key elements present |
| H02 | direct | vector | correct | 2 | 1 | 272 | 2467 | all key elements present |
| H02 | direct | hybrid | correct | 2 | 1 | 284 | 2512 | all key elements present |
| H03 | direct | keyword | correct | 2 | 1 | 23 | 2447 | all key elements present |
| H03 | direct | vector | correct | 2 | 1 | 201 | 2482 | all key elements present |
| H03 | direct | hybrid | correct | 2 | 1 | 333 | 2697 | all key elements present |
| H04 | direct | keyword | correct | 2 | 1 | 21 | 3887 | all key elements present |
| H04 | direct | vector | correct | 1 | 1 | 338 | 4587 | all key elements present |
| H04 | direct | hybrid | correct | 1 | 1 | 334 | 4147 | all key elements present |
| H05 | multi_document | keyword | correct | 1 | 1 | 61 | 3575 | all key elements present |
| H05 | multi_document | vector | correct | 1 | 1 | 295 | 4575 | all key elements present |
| H05 | multi_document | hybrid | correct | 2 | 1 | 261 | 3526 | all key elements present |
| H06 | multi_document | keyword | partially_correct | 1 | 1 | 40 | 3144 | missing: identity |
| H06 | multi_document | vector | partially_correct | 1 | 1 | 287 | 3441 | missing: security and compliance |
| H06 | multi_document | hybrid | partially_correct | 1 | 1 | 221 | 3374 | missing: security and compliance |
| H07 | paraphrase | keyword | correct | 0 | 0 | 16 | 3595 | all key elements present |
| H07 | paraphrase | vector | correct | 1 | 1 | 277 | 3946 | all key elements present |
| H07 | paraphrase | hybrid | correct | 0 | 0 | 272 | 4780 | all key elements present |
| H08 | ambiguous | keyword | manual | n/a | n/a | 5 | 4369 | manual review required |
| H08 | ambiguous | vector | manual | n/a | n/a | 282 | 5394 | manual review required |
| H08 | ambiguous | hybrid | manual | n/a | n/a | 299 | 5646 | manual review required |
| H09 | unanswerable | keyword | correct | n/a | n/a | 21 | 805 | refused as unsupported |
| H09 | unanswerable | vector | correct | n/a | n/a | 296 | 1135 | refused as unsupported |
| H09 | unanswerable | hybrid | correct | n/a | n/a | 219 | 1046 | refused as unsupported |
| H10 | unanswerable | keyword | correct | n/a | n/a | 46 | 744 | refused as unsupported |
| H10 | unanswerable | vector | correct | n/a | n/a | 234 | 1690 | refused as unsupported |
| H10 | unanswerable | hybrid | correct | n/a | n/a | 221 | 1165 | refused as unsupported |

## Needs human review (ambiguous questions)

**H08 · keyword** — Tell me about pricing.
- expected behavior: Too broad. Acceptable: a short cited overview of AWS pricing (pay as you go, calculators) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): AWS pricing is flexible and transparent, allowing you to pay only for what you use. Pricing models include On-Demand Instances (pay by hour or second with no long-term commitments), Savings Plans (commit to consistent usage for 1 or 3 years for lower prices), Spot Instances (use spare capacity at up to 90% discount), and Reserved Instances (prepay for capacity to get up to 75% discount). You can reduce costs by turning off unused instances and choosing the right pricing model for your workload. 
- citations: How AWS Pricing Works p.9, AWS Well-Architected Framework: Cost Optimization Pillar p.108, How AWS Pricing Works p.8, Overview of Amazon Web Services p.45

**H08 · vector** — Tell me about pricing.
- expected behavior: Too broad. Acceptable: a short cited overview of AWS pricing (pay as you go, calculators) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): AWS pricing is based on a pay-as-you-go model where you pay for what you use, with options to pay less as you use more or reserve capacity. There are multiple pricing models including On-Demand Instances (pay by the hour or second with no long-term commitments), Savings Plans (commit to consistent usage for 1 or 3 years for lower prices), Spot Instances (use spare capacity at discounted rates), and Reserved Instances (prepay for capacity for up to 75% discount). Pricing models should be chosen b
- citations: How AWS Pricing Works p.3, AWS Well-Architected Framework: Cost Optimization Pillar p.108, How AWS Pricing Works p.23, AWS Well-Architected Framework: Cost Optimization Pillar p.103, AWS Well-Architected Framework: Cost Optimization Pillar p.114

**H08 · hybrid** — Tell me about pricing.
- expected behavior: Too broad. Acceptable: a short cited overview of AWS pricing (pay as you go, calculators) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): AWS pricing is flexible and transparent, allowing you to pay only for what you use. Pricing models include On-Demand Instances (pay by hour or second with no long-term commitments), Savings Plans (commit to consistent usage for 1 or 3 years for lower prices), Spot Instances (use spare capacity at up to 90% discount), and Reserved Instances (prepay for capacity for up to 75% discount). You can analyze your workload to choose the best pricing model or combination. AWS provides tools like the AWS P
- citations: AWS Well-Architected Framework: Cost Optimization Pillar p.108, How AWS Pricing Works p.9, How AWS Pricing Works p.8, AWS Well-Architected Framework: Cost Optimization Pillar p.103, How AWS Pricing Works p.3

## Failures and partial answers

**H06 · keyword** — partially_correct: missing: identity
- question: Which exam domain covers security, and what is the first design principle of the Security pillar?
- answer: The exam domain that covers security is Domain 2: Security and Compliance. The first design principle of the Security pillar is to train for application security, which involves providing training to your team on secure development and operation practices to help them build secure and high-quality software.

**H06 · vector** — partially_correct: missing: security and compliance
- question: Which exam domain covers security, and what is the first design principle of the Security pillar?
- answer: The exam domain that covers security is the Security pillar of the AWS Well-Architected Framework. The first design principle of the Security pillar is to implement a strong identity foundation, which includes implementing the principle of least privilege, enforcing separation of duties with appropriate authorization for each interaction with AWS resources, centralizing identity management, and ai

**H06 · hybrid** — partially_correct: missing: security and compliance
- question: Which exam domain covers security, and what is the first design principle of the Security pillar?
- answer: The exam domain that covers security is the Security pillar of the AWS Well-Architected Framework. The first design principle of the Security pillar is to implement a strong identity foundation, which includes implementing the principle of least privilege and enforcing separation of duties with appropriate authorization for each interaction with AWS resources.

## Limitations

- Correctness is a first-pass automatic check (key phrases per annotated element); the team must review the per-question table and the manual items before reporting final grades.
- Relevance is judged per PDF page from annotations written before the run; a correct passage on an unlisted page counts as a miss.
- 15 questions, one run, one corpus: differences between methods are indicative, not statistically significant.
- Q03 and Q13 were run during development (Q13's failure led to a prompt rule), so they are not blind tests.
- Latency excludes one warm-up query (model and index load); vector latency includes the OpenAI embedding call.
- Chunk size was not varied (fixed 450-token sentence-aware chunks within a page).
