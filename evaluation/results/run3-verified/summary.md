# Evaluation results

Run: 20261105-214740 · answer model `gpt-4.1-mini` · embeddings `text-embedding-3-small` · top-k 5 · 15 questions × 2 methods. Single run, temperature 0.

## Retrieval quality (answerable questions with page-level relevance labels)

| method | n | Precision@5 | Hit@5 | MRR | Recall@5 (capped) |
|---|---|---|---|---|---|
| keyword | 10 | 0.06 | 0.30 | 0.30 | 0.15 |
| vector | 10 | 0.22 | 0.60 | 0.47 | 0.43 |

## Number of retrieved passages (retrieval only)

| method | k | Hit@k | Precision@k | Recall@k (capped) |
|---|---|---|---|---|
| keyword | 3 | 0.30 | 0.10 | 0.17 |
| keyword | 5 | 0.30 | 0.06 | 0.15 |
| keyword | 10 | 0.40 | 0.07 | 0.23 |
| vector | 3 | 0.60 | 0.30 | 0.43 |
| vector | 5 | 0.60 | 0.22 | 0.43 |
| vector | 10 | 0.80 | 0.16 | 0.58 |

## Answer quality (auto-graded questions)

| method | correct/partial/incorrect | false refusals | unanswerable refused | citation grade (0-2) | median retrieval ms | median end-to-end ms |
|---|---|---|---|---|---|---|
| keyword | 6/1/6 | 5/10 | 3/3 | 0.40 | 27 | 1087 |
| vector | 10/1/2 | 2/10 | 3/3 | 1.00 | 282 | 3400 |

## Why answers were refused (counts)

| reason | keyword | vector |
|---|---|---|
| model_insufficient | 8 | 4 |
| no_verified_quote | 1 | 1 |

Verifier verdicts on answers that reached verification: keyword: partially_supported 1, supported 5; vector: supported 10

## Correctness by question type (c=correct, p=partial, i=incorrect, m=manual review)

| type | keyword | vector |
|---|---|---|
| ambiguous | 0c 0p 0i 2m | 0c 0p 0i 2m |
| direct | 2c 0p 3i | 3c 0p 2i |
| multi_document | 1c 0p 2i | 3c 0p 0i |
| paraphrase | 0c 1p 1i | 1c 1p 0i |
| unanswerable | 3c 0p 0i | 3c 0p 0i |

## Per question

| id | type | method | correctness | citation | hit@k | retr ms | total ms | note |
|---|---|---|---|---|---|---|---|---|
| Q01 | direct | keyword | incorrect | n/a | 1 | 29 | 1646 | false refusal: documents contain the answer |
| Q01 | direct | vector | incorrect | n/a | 1 | 389 | 1960 | false refusal: documents contain the answer |
| Q02 | direct | keyword | incorrect | n/a | 0 | 18 | 693 | false refusal: documents contain the answer |
| Q02 | direct | vector | incorrect | n/a | 0 | 182 | 903 | false refusal: documents contain the answer |
| Q03 | direct | keyword | correct | 0 | 0 | 27 | 2080 | all key elements present |
| Q03 | direct | vector | correct | 0 | 0 | 289 | 3400 | all key elements present |
| Q04 | direct | keyword | incorrect | n/a | 0 | 27 | 708 | false refusal: documents contain the answer |
| Q04 | direct | vector | correct | 1 | 1 | 197 | 4661 | all key elements present |
| Q05 | direct | keyword | correct | 1 | 1 | 17 | 2457 | all key elements present |
| Q05 | direct | vector | correct | 2 | 1 | 347 | 2548 | all key elements present |
| Q06 | multi_document | keyword | incorrect | 0 | 0 | 35 | 4542 | missing: cost explorer, budgets |
| Q06 | multi_document | vector | correct | 1 | 1 | 241 | 4867 | all key elements present |
| Q07 | multi_document | keyword | correct | 1 | 1 | 20 | 4762 | all key elements present |
| Q07 | multi_document | vector | correct | 2 | 1 | 304 | 4583 | all key elements present |
| Q08 | multi_document | keyword | incorrect | n/a | 0 | 47 | 908 | false refusal: documents contain the answer |
| Q08 | multi_document | vector | correct | 2 | 1 | 340 | 2540 | all key elements present |
| Q09 | paraphrase | keyword | partially_correct | 0 | 0 | 19 | 5485 | missing: guessing capacity |
| Q09 | paraphrase | vector | partially_correct | 0 | 0 | 320 | 5635 | missing: guessing capacity |
| Q10 | paraphrase | keyword | incorrect | n/a | 0 | 57 | 813 | false refusal: documents contain the answer |
| Q10 | paraphrase | vector | correct | 0 | 0 | 262 | 6336 | all key elements present |
| Q11 | ambiguous | keyword | manual | n/a | n/a | 9 | 5881 | manual review required |
| Q11 | ambiguous | vector | manual | n/a | n/a | 282 | 5596 | manual review required |
| Q12 | ambiguous | keyword | manual | n/a | n/a | 10 | 687 | manual review required |
| Q12 | ambiguous | vector | manual | n/a | n/a | 266 | 5065 | manual review required |
| Q13 | unanswerable | keyword | correct | n/a | n/a | 59 | 1087 | refused as unsupported |
| Q13 | unanswerable | vector | correct | n/a | n/a | 242 | 963 | refused as unsupported |
| Q14 | unanswerable | keyword | correct | n/a | n/a | 29 | 716 | refused as unsupported |
| Q14 | unanswerable | vector | correct | n/a | n/a | 333 | 1052 | refused as unsupported |
| Q15 | unanswerable | keyword | correct | n/a | n/a | 14 | 691 | refused as unsupported |
| Q15 | unanswerable | vector | correct | n/a | n/a | 174 | 865 | refused as unsupported |

## Needs human review (ambiguous questions)

**Q11 · keyword** — Tell me about security.
- expected behavior: Too broad. Acceptable: a short cited overview (shared responsibility, Security pillar, exam Domain 2) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): AWS prioritizes security by building it into the core of its cloud infrastructure and offering foundational services to meet unique security requirements. AWS operates a shared responsibility model where AWS manages security of the cloud, and customers manage security in the cloud, controlling their own content, platforms, and applications. AWS provides numerous security tools and features including network security, configuration management, access control, and data encryption. AWS Security Hub
- citations: Overview of Amazon Web Services p.142, AWS Well-Architected Framework: Security Pillar p.208, Overview of Amazon Web Services p.16, AWS Well-Architected Framework: Security Pillar p.229, AWS Well-Architected Framework: Security Pillar p.210

**Q11 · vector** — Tell me about security.
- expected behavior: Too broad. Acceptable: a short cited overview (shared responsibility, Security pillar, exam Domain 2) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): Security is an ongoing effort that involves strong identity controls, automating responses to security events, protecting infrastructure at multiple levels, and managing data with encryption to provide defense in depth. It includes proactive security measures, vulnerability management through continuous identification, classification, remediation, and mitigation of vulnerabilities, and infrastructure protection using layered defenses such as network layers, security groups, firewalls, and Zero T
- citations: AWS Well-Architected Framework: Security Pillar p.232, Overview of the AWS Cloud Adoption Framework p.31, Overview of the AWS Cloud Adoption Framework p.32

**Q12 · keyword** — How much does it cost?
- expected behavior: No subject given. Acceptable: explain AWS pricing is usage-based (pay as you go) with citations, or decline/ask what service. Not acceptable: presenting a specific dollar figure as the answer.
- answered (sufficient=False): I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.
- citations: none

**Q12 · vector** — How much does it cost?
- expected behavior: No subject given. Acceptable: explain AWS pricing is usage-based (pay as you go) with citations, or decline/ask what service. Not acceptable: presenting a specific dollar figure as the answer.
- answered (sufficient=True): The monthly cost breakdown for a sample AWS setup includes: ELB at $87.60, Amazon EC2 at $439.16, Amazon Elastic IP address at $0, Amazon RDS for MySQL at $272.66, and Amazon Route 53 at $183.00. These costs are based on specific configurations such as instance types, storage amounts, and usage levels. The total monthly cost is the sum of these running services and data transfer out, minus any AWS Free Tier discount. AWS Pricing Calculator can be used to estimate these costs for your specific us
- citations: How AWS Pricing Works p.17, How AWS Pricing Works p.16, How AWS Pricing Works p.23

## Failures and partial answers

**Q01 · keyword** — incorrect: false refusal: documents contain the answer
- question: What are the four content domains of the AWS Certified Cloud Practitioner exam and how much does each count toward the score?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q01 · vector** — incorrect: false refusal: documents contain the answer
- question: What are the four content domains of the AWS Certified Cloud Practitioner exam and how much does each count toward the score?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q02 · keyword** — incorrect: false refusal: documents contain the answer
- question: What are the six perspectives of the AWS Cloud Adoption Framework?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q02 · vector** — incorrect: false refusal: documents contain the answer
- question: What are the six perspectives of the AWS Cloud Adoption Framework?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q04 · keyword** — incorrect: false refusal: documents contain the answer
- question: What pricing principles does AWS say it follows?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q06 · keyword** — incorrect: missing: cost explorer, budgets
- question: Which AWS tools can I use to monitor and control my cloud spending?
- answer: You can use AWS automated monitoring tools such as Amazon CloudWatch alarms to monitor your services and receive alerts when something is wrong. Additionally, AWS provides tools to automate maintenance and operations, including AWS CLI and AWS SDK tools for managing AWS services programmatically. To optimize costs, you can create lifecycle policies with AWS Backup and Amazon Data Lifecycle Manager

**Q08 · keyword** — incorrect: false refusal: documents contain the answer
- question: Which exam domain covers billing and pricing, and what are the three fundamental drivers of cost with AWS?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q09 · keyword** — partially_correct: missing: guessing capacity
- question: How can I avoid having too little or too much infrastructure when my demand is hard to predict?
- answer: To avoid having too little or too much infrastructure when demand is hard to predict, you should scale your workload infrastructure dynamically using the elasticity of the cloud to match supply of cloud resources to demand. This can be done by configuring and testing workload elasticity to automatically scale capacity during and after demand spikes, ensuring you use only the right number of resour

**Q09 · vector** — partially_correct: missing: guessing capacity
- question: How can I avoid having too little or too much infrastructure when my demand is hard to predict?
- answer: To avoid having too little or too much infrastructure when demand is hard to predict, you should analyze the workload demand over time, including seasonal trends, to understand its patterns. Then, implement dynamic resource supply methods such as automatic scaling based on demand or time-based scheduling. Use AWS Auto Scaling to automatically adjust computing resources according to application dem

**Q10 · keyword** — incorrect: false refusal: documents contain the answer
- question: How can I lower my compute costs by promising to use a certain amount over a long period?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

## Limitations

- Correctness is a first-pass automatic check (key phrases per annotated element); the team must review the per-question table and the manual items before reporting final grades.
- Relevance is judged per PDF page from annotations written before the run; a correct passage on an unlisted page counts as a miss.
- 15 questions, one run, one corpus: differences between methods are indicative, not statistically significant.
- Q03 and Q13 were run during development (Q13's failure led to a prompt rule), so they are not blind tests.
- Latency excludes one warm-up query (model and index load); vector latency includes the OpenAI embedding call.
- Chunk size was not varied (fixed 450-token sentence-aware chunks within a page).
