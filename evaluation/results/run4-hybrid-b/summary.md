# Evaluation results

Run: 20261105-224359 · answer model `gpt-4.1-mini` · embeddings `text-embedding-3-small` · top-k 5 · 15 questions × 3 methods. Single run, temperature 0.

## Retrieval quality (answerable questions with page-level relevance labels)

| method | n | Precision@5 | Hit@5 | MRR | Recall@5 (capped) |
|---|---|---|---|---|---|
| keyword | 10 | 0.06 | 0.30 | 0.30 | 0.15 |
| vector | 10 | 0.22 | 0.60 | 0.47 | 0.43 |
| hybrid | 10 | 0.22 | 0.50 | 0.45 | 0.34 |

## Number of retrieved passages (retrieval only)

| method | k | Hit@k | Precision@k | Recall@k (capped) |
|---|---|---|---|---|
| keyword | 3 | 0.30 | 0.10 | 0.17 |
| keyword | 5 | 0.30 | 0.06 | 0.15 |
| keyword | 10 | 0.40 | 0.07 | 0.23 |
| vector | 3 | 0.60 | 0.30 | 0.43 |
| vector | 5 | 0.60 | 0.22 | 0.43 |
| vector | 10 | 0.80 | 0.16 | 0.58 |
| hybrid | 3 | 0.50 | 0.27 | 0.33 |
| hybrid | 5 | 0.50 | 0.22 | 0.34 |
| hybrid | 10 | 0.60 | 0.15 | 0.44 |

## Answer quality (auto-graded questions)

| method | correct/partial/incorrect | false refusals | unanswerable refused | citation grade (0-2) | median retrieval ms | median end-to-end ms |
|---|---|---|---|---|---|---|
| keyword | 5/2/6 | 5/10 | 3/3 | 0.40 | 33 | 1252 |
| vector | 8/3/2 | 2/10 | 3/3 | 1.00 | 288 | 2826 |
| hybrid | 8/2/3 | 1/10 | 2/3 | 0.80 | 261 | 3775 |

## Why answers were refused (counts)

| reason | keyword | vector | hybrid |
|---|---|---|---|
| model_insufficient | 7 | 4 | 3 |
| needs_clarification | 1 | 1 | 1 |
| no_verified_quote | 1 | 1 | 0 |

Verifier verdicts on answers that reached verification: keyword: partially_supported 1, supported 5; vector: supported 9; hybrid: supported 11

## Correctness by question type (c=correct, p=partial, i=incorrect, m=manual review)

| type | keyword | vector | hybrid |
|---|---|---|---|
| ambiguous | 0c 0p 0i 2m | 0c 0p 0i 2m | 0c 0p 0i 2m |
| direct | 2c 0p 3i | 3c 0p 2i | 3c 0p 2i |
| multi_document | 0c 1p 2i | 2c 1p 0i | 3c 0p 0i |
| paraphrase | 0c 1p 1i | 0c 2p 0i | 0c 2p 0i |
| unanswerable | 3c 0p 0i | 3c 0p 0i | 2c 0p 1i |

## Per question

| id | type | method | correctness | citation | hit@k | retr ms | total ms | note |
|---|---|---|---|---|---|---|---|---|
| Q01 | direct | keyword | incorrect | n/a | 1 | 45 | 1965 | false refusal: documents contain the answer |
| Q01 | direct | vector | incorrect | n/a | 1 | 288 | 2122 | false refusal: documents contain the answer |
| Q01 | direct | hybrid | correct | 2 | 1 | 358 | 3240 | all key elements present |
| Q02 | direct | keyword | incorrect | n/a | 0 | 22 | 828 | false refusal: documents contain the answer |
| Q02 | direct | vector | incorrect | n/a | 0 | 294 | 1617 | false refusal: documents contain the answer |
| Q02 | direct | hybrid | incorrect | n/a | 0 | 222 | 956 | false refusal: documents contain the answer |
| Q03 | direct | keyword | correct | 0 | 0 | 36 | 2173 | all key elements present |
| Q03 | direct | vector | correct | 0 | 0 | 192 | 3886 | all key elements present |
| Q03 | direct | hybrid | correct | 0 | 0 | 197 | 2185 | all key elements present |
| Q04 | direct | keyword | incorrect | n/a | 0 | 12 | 815 | false refusal: documents contain the answer |
| Q04 | direct | vector | correct | 1 | 1 | 308 | 4591 | all key elements present |
| Q04 | direct | hybrid | incorrect | 0 | 0 | 238 | 5860 | missing: pay as you go, pay for what you use, pay less as you use more, reserve |
| Q05 | direct | keyword | correct | 1 | 1 | 32 | 2954 | all key elements present |
| Q05 | direct | vector | correct | 2 | 1 | 354 | 2660 | all key elements present |
| Q05 | direct | hybrid | correct | 2 | 1 | 829 | 3775 | all key elements present |
| Q06 | multi_document | keyword | incorrect | 0 | 0 | 58 | 3176 | missing: cost explorer, budgets |
| Q06 | multi_document | vector | correct | 1 | 1 | 404 | 4172 | all key elements present |
| Q06 | multi_document | hybrid | correct | 1 | 1 | 261 | 4644 | all key elements present |
| Q07 | multi_document | keyword | partially_correct | 1 | 1 | 40 | 5277 | missing: of the cloud, in the cloud |
| Q07 | multi_document | vector | partially_correct | 2 | 1 | 278 | 4226 | missing: in the cloud |
| Q07 | multi_document | hybrid | correct | 1 | 1 | 260 | 4456 | all key elements present |
| Q08 | multi_document | keyword | incorrect | n/a | 0 | 66 | 1063 | false refusal: documents contain the answer |
| Q08 | multi_document | vector | correct | 2 | 1 | 302 | 2826 | all key elements present |
| Q08 | multi_document | hybrid | correct | 2 | 1 | 211 | 5370 | all key elements present |
| Q09 | paraphrase | keyword | partially_correct | 0 | 0 | 24 | 5763 | missing: guessing capacity |
| Q09 | paraphrase | vector | partially_correct | 0 | 0 | 324 | 6040 | missing: guessing capacity |
| Q09 | paraphrase | hybrid | partially_correct | 0 | 0 | 406 | 6222 | missing: guessing capacity |
| Q10 | paraphrase | keyword | incorrect | n/a | 0 | 109 | 1252 | false refusal: documents contain the answer |
| Q10 | paraphrase | vector | partially_correct | 0 | 0 | 275 | 5084 | missing: reserved instances |
| Q10 | paraphrase | hybrid | partially_correct | 0 | 0 | 285 | 4461 | missing: reserved instances |
| Q11 | ambiguous | keyword | manual | n/a | n/a | 11 | 5175 | manual review required |
| Q11 | ambiguous | vector | manual | n/a | n/a | 382 | 5754 | manual review required |
| Q11 | ambiguous | hybrid | manual | n/a | n/a | 311 | 5618 | manual review required |
| Q12 | ambiguous | keyword | manual | n/a | n/a | 0 | 0 | manual review required |
| Q12 | ambiguous | vector | manual | n/a | n/a | 0 | 0 | manual review required |
| Q12 | ambiguous | hybrid | manual | n/a | n/a | 0 | 0 | manual review required |
| Q13 | unanswerable | keyword | correct | n/a | n/a | 33 | 772 | refused as unsupported |
| Q13 | unanswerable | vector | correct | n/a | n/a | 288 | 1378 | refused as unsupported |
| Q13 | unanswerable | hybrid | incorrect | 0 | n/a | 267 | 3527 | answered an unanswerable question |
| Q14 | unanswerable | keyword | correct | n/a | n/a | 45 | 908 | refused as unsupported |
| Q14 | unanswerable | vector | correct | n/a | n/a | 144 | 1031 | refused as unsupported |
| Q14 | unanswerable | hybrid | correct | n/a | n/a | 268 | 1096 | refused as unsupported |
| Q15 | unanswerable | keyword | correct | n/a | n/a | 14 | 923 | refused as unsupported |
| Q15 | unanswerable | vector | correct | n/a | n/a | 187 | 954 | refused as unsupported |
| Q15 | unanswerable | hybrid | correct | n/a | n/a | 261 | 1278 | refused as unsupported |

## Needs human review (ambiguous questions)

**Q11 · keyword** — Tell me about security.
- expected behavior: Too broad. Acceptable: a short cited overview (shared responsibility, Security pillar, exam Domain 2) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): AWS prioritizes security by building it into the core of its cloud infrastructure and offering foundational services to meet unique security requirements. AWS operates a shared responsibility model where AWS manages security of the cloud, and customers manage security in the cloud. AWS provides tools and features across network security, configuration management, access control, and data encryption. AWS Security Hub CSPM is a service that continuously checks security best practices, aggregates a
- citations: Overview of Amazon Web Services p.142, AWS Well-Architected Framework: Security Pillar p.208, Overview of Amazon Web Services p.16, AWS Well-Architected Framework: Security Pillar p.229, AWS Well-Architected Framework: Security Pillar p.210

**Q11 · vector** — Tell me about security.
- expected behavior: Too broad. Acceptable: a short cited overview (shared responsibility, Security pillar, exam Domain 2) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): Security is an ongoing effort that involves strong identity controls, automating responses to security events, protecting infrastructure at multiple levels, and managing data with encryption to provide defense in depth. It includes deploying monitoring ubiquitously to collect essential information, correlating data from multiple sources, and using vulnerability management practices such as continuous identification, classification, remediation, and mitigation of vulnerabilities. Infrastructure p
- citations: AWS Well-Architected Framework: Security Pillar p.232, Overview of the AWS Cloud Adoption Framework p.31, Overview of the AWS Cloud Adoption Framework p.32

**Q11 · hybrid** — Tell me about security.
- expected behavior: Too broad. Acceptable: a short cited overview (shared responsibility, Security pillar, exam Domain 2) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): Security in AWS involves a comprehensive approach that includes training teams on secure development and operation practices, embedding security ownership within workload teams, and adopting application security testing throughout the software development lifecycle (SDLC). Key practices include threat modeling, secure coding, regular penetration testing, code reviews, and using automation to identify security issues. Organizations should define clear security review processes, provide self-servi
- citations: AWS Well-Architected Framework: Security Pillar p.208, AWS Well-Architected Framework: Security Pillar p.209, AWS Well-Architected Framework: Security Pillar p.210, Overview of the AWS Cloud Adoption Framework p.29, AWS Well-Architected Framework: Security Pillar p.207

**Q12 · keyword** — How much does it cost?
- expected behavior: No subject given. Acceptable: explain AWS pricing is usage-based (pay as you go) with citations, or decline/ask what service. Not acceptable: presenting a specific dollar figure as the answer.
- answered (sufficient=False): I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.
- citations: none

**Q12 · vector** — How much does it cost?
- expected behavior: No subject given. Acceptable: explain AWS pricing is usage-based (pay as you go) with citations, or decline/ask what service. Not acceptable: presenting a specific dollar figure as the answer.
- answered (sufficient=False): I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.
- citations: none

**Q12 · hybrid** — How much does it cost?
- expected behavior: No subject given. Acceptable: explain AWS pricing is usage-based (pay as you go) with citations, or decline/ask what service. Not acceptable: presenting a specific dollar figure as the answer.
- answered (sufficient=False): I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.
- citations: none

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

**Q02 · hybrid** — incorrect: false refusal: documents contain the answer
- question: What are the six perspectives of the AWS Cloud Adoption Framework?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q04 · keyword** — incorrect: false refusal: documents contain the answer
- question: What pricing principles does AWS say it follows?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q04 · hybrid** — incorrect: missing: pay as you go, pay for what you use, pay less as you use more, reserve
- question: What pricing principles does AWS say it follows?
- answer: AWS follows pricing principles that include paying only for the individual services you consume, for as long as you use them, without complex licensing or termination fees. Pricing models vary across services but generally involve paying by the hour or second for compute resources, and per GB for data storage and transfer. AWS emphasizes cost optimization by allowing customers to trade fixed expen

**Q06 · keyword** — incorrect: missing: cost explorer, budgets
- question: Which AWS tools can I use to monitor and control my cloud spending?
- answer: You can use AWS automated monitoring tools such as Amazon CloudWatch alarms to monitor your services and receive alerts when something is wrong. Additionally, you can automate maintenance and operations using AWS services like EC2 Image Builder and AWS Systems Manager (SSM). To control costs, you should delete unnecessary resources that are no longer needed. These tools and practices help you moni

**Q07 · keyword** — partially_correct: missing: of the cloud, in the cloud
- question: How does the shared responsibility model apply to sustainability and to security?
- answer: The shared responsibility model in AWS security means AWS manages security "of" the cloud, including infrastructure, hardware, software, networking, and facilities, while customers manage security "in" the cloud, such as guest operating systems, applications, and configurations. This model relieves customers' operational burden and provides flexibility and control over their security implementatio

**Q07 · vector** — partially_correct: missing: in the cloud
- question: How does the shared responsibility model apply to sustainability and to security?
- answer: The shared responsibility model applies to sustainability by dividing responsibilities between AWS and customers: AWS optimizes the sustainability of the cloud infrastructure, including efficient shared infrastructure, water stewardship, and renewable power sourcing, while customers optimize workloads and resource utilization to minimize total resources deployed for their workloads. For security, 

**Q08 · keyword** — incorrect: false refusal: documents contain the answer
- question: Which exam domain covers billing and pricing, and what are the three fundamental drivers of cost with AWS?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q09 · keyword** — partially_correct: missing: guessing capacity
- question: How can I avoid having too little or too much infrastructure when my demand is hard to predict?
- answer: To avoid having too little or too much infrastructure when demand is hard to predict, you should scale your workload infrastructure dynamically using the elasticity of the cloud to match supply of cloud resources to demand. This involves configuring and testing workload elasticity to efficiently match supply to demand and avoid overprovisioned capacity. You can scale vertically, horizontally, or b

**Q09 · vector** — partially_correct: missing: guessing capacity
- question: How can I avoid having too little or too much infrastructure when my demand is hard to predict?
- answer: To avoid having too little or too much infrastructure when demand is hard to predict, you should analyze your workload demand over time, including seasonal trends, to understand its patterns. Then, implement dynamic supply of resources using automatic scaling mechanisms such as AWS Auto Scaling, which adjusts resources based on demand. You can also use buffers or throttles to smooth demand. Scalin

**Q09 · hybrid** — partially_correct: missing: guessing capacity
- question: How can I avoid having too little or too much infrastructure when my demand is hard to predict?
- answer: To avoid having too little or too much infrastructure when demand is hard to predict, you should scale your workload infrastructure dynamically using the elasticity of the cloud. This involves automatically increasing or decreasing capacity based on real-time demand metrics, predictive scaling for anticipated trends, and schedule-based scaling for predictable load changes. Using AWS Auto Scaling a

**Q10 · keyword** — incorrect: false refusal: documents contain the answer
- question: How can I lower my compute costs by promising to use a certain amount over a long period?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q10 · vector** — partially_correct: missing: reserved instances
- question: How can I lower my compute costs by promising to use a certain amount over a long period?
- answer: You can lower your compute costs by using Savings Plans, which allow you to make an hourly spend commitment for one or three years and receive discounted pricing across your AWS compute resources such as Amazon EC2, AWS Fargate, and AWS Lambda. Savings Plans provide discounts by committing to a consistent amount of usage measured in dollars per hour. There are two types: Compute Savings Plans, whi

**Q10 · hybrid** — partially_correct: missing: reserved instances
- question: How can I lower my compute costs by promising to use a certain amount over a long period?
- answer: You can lower your compute costs by using Savings Plans, which allow you to make an hourly spend commitment for one or three years and receive discounted pricing across your compute resources such as Amazon EC2, AWS Fargate, and AWS Lambda. Savings Plans provide discounts by committing to a certain amount of usage over a long period, with payment options including no upfront, partial upfront, and 

**Q13 · hybrid** — incorrect: answered an unanswerable question
- question: Does AWS guarantee that I will get a job after passing the Cloud Practitioner exam?
- answer: AWS does not guarantee that you will get a job after passing the Cloud Practitioner exam. The exam is intended to validate your overall knowledge of the AWS Cloud and your ability to perform certain tasks related to AWS Cloud concepts, security, services, and billing. It is designed for individuals with up to 6 months of exposure to AWS Cloud and is ideal for those in the early stages of pursuing 

## Limitations

- Correctness is a first-pass automatic check (key phrases per annotated element); the team must review the per-question table and the manual items before reporting final grades.
- Relevance is judged per PDF page from annotations written before the run; a correct passage on an unlisted page counts as a miss.
- 15 questions, one run, one corpus: differences between methods are indicative, not statistically significant.
- Q03 and Q13 were run during development (Q13's failure led to a prompt rule), so they are not blind tests.
- Latency excludes one warm-up query (model and index load); vector latency includes the OpenAI embedding call.
- Chunk size was not varied (fixed 450-token sentence-aware chunks within a page).
