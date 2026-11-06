# Evaluation results

Run: 20261105-224631 · answer model `gpt-4.1-mini` · embeddings `text-embedding-3-small` · top-k 5 · 15 questions × 3 methods. Single run, temperature 0.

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
| keyword | 5/2/6 | 5/10 | 3/3 | 0.40 | 35 | 1920 |
| vector | 8/2/3 | 3/10 | 3/3 | 1.14 | 268 | 2952 |
| hybrid | 8/3/2 | 1/10 | 3/3 | 0.78 | 251 | 3267 |

## Why answers were refused (counts)

| reason | keyword | vector | hybrid |
|---|---|---|---|
| model_insufficient | 6 | 4 | 4 |
| needs_clarification | 1 | 1 | 1 |
| no_verified_quote | 2 | 1 | 0 |
| verification_failed | 0 | 1 | 0 |

Verifier verdicts on answers that reached verification: keyword: partially_supported 1, supported 5; vector: supported 8, unsupported 1; hybrid: supported 10

## Correctness by question type (c=correct, p=partial, i=incorrect, m=manual review)

| type | keyword | vector | hybrid |
|---|---|---|---|
| ambiguous | 0c 0p 0i 2m | 0c 0p 0i 2m | 0c 0p 0i 2m |
| direct | 2c 0p 3i | 2c 0p 3i | 3c 0p 2i |
| multi_document | 0c 1p 2i | 3c 0p 0i | 2c 1p 0i |
| paraphrase | 0c 1p 1i | 0c 2p 0i | 0c 2p 0i |
| unanswerable | 3c 0p 0i | 3c 0p 0i | 3c 0p 0i |

## Per question

| id | type | method | correctness | citation | hit@k | retr ms | total ms | note |
|---|---|---|---|---|---|---|---|---|
| Q01 | direct | keyword | incorrect | n/a | 1 | 41 | 1920 | false refusal: documents contain the answer |
| Q01 | direct | vector | incorrect | n/a | 1 | 298 | 1972 | false refusal: documents contain the answer |
| Q01 | direct | hybrid | correct | 2 | 1 | 218 | 3590 | all key elements present |
| Q02 | direct | keyword | incorrect | n/a | 0 | 33 | 885 | false refusal: documents contain the answer |
| Q02 | direct | vector | incorrect | n/a | 0 | 214 | 1036 | false refusal: documents contain the answer |
| Q02 | direct | hybrid | incorrect | n/a | 0 | 251 | 987 | false refusal: documents contain the answer |
| Q03 | direct | keyword | correct | 0 | 0 | 35 | 2450 | all key elements present |
| Q03 | direct | vector | incorrect | n/a | 0 | 215 | 5092 | false refusal: documents contain the answer |
| Q03 | direct | hybrid | correct | 0 | 0 | 247 | 2503 | all key elements present |
| Q04 | direct | keyword | incorrect | 0 | 0 | 26 | 3763 | missing: pay as you go, pay for what you use, pay less as you use more, reserve |
| Q04 | direct | vector | correct | 1 | 1 | 319 | 4165 | all key elements present |
| Q04 | direct | hybrid | incorrect | 0 | 0 | 196 | 5996 | missing: pay as you go, pay for what you use, pay less as you use more, reserve |
| Q05 | direct | keyword | correct | 1 | 1 | 51 | 2954 | all key elements present |
| Q05 | direct | vector | correct | 2 | 1 | 303 | 2952 | all key elements present |
| Q05 | direct | hybrid | correct | 2 | 1 | 190 | 3267 | all key elements present |
| Q06 | multi_document | keyword | incorrect | n/a | 0 | 59 | 2617 | false refusal: documents contain the answer |
| Q06 | multi_document | vector | correct | 1 | 1 | 249 | 4243 | all key elements present |
| Q06 | multi_document | hybrid | correct | 1 | 1 | 279 | 4483 | all key elements present |
| Q07 | multi_document | keyword | partially_correct | 1 | 1 | 39 | 4861 | missing: of the cloud, in the cloud |
| Q07 | multi_document | vector | correct | 2 | 1 | 380 | 4181 | all key elements present |
| Q07 | multi_document | hybrid | correct | 1 | 1 | 268 | 4461 | all key elements present |
| Q08 | multi_document | keyword | incorrect | n/a | 0 | 64 | 1005 | false refusal: documents contain the answer |
| Q08 | multi_document | vector | correct | 2 | 1 | 312 | 2708 | all key elements present |
| Q08 | multi_document | hybrid | partially_correct | 1 | 1 | 236 | 3186 | missing: compute |
| Q09 | paraphrase | keyword | partially_correct | 0 | 0 | 32 | 4368 | missing: guessing capacity |
| Q09 | paraphrase | vector | partially_correct | 0 | 0 | 299 | 5675 | missing: guessing capacity |
| Q09 | paraphrase | hybrid | partially_correct | 0 | 0 | 466 | 6337 | missing: guessing capacity |
| Q10 | paraphrase | keyword | incorrect | n/a | 0 | 77 | 819 | false refusal: documents contain the answer |
| Q10 | paraphrase | vector | partially_correct | 0 | 0 | 268 | 4816 | missing: reserved instances |
| Q10 | paraphrase | hybrid | partially_correct | 0 | 0 | 254 | 3927 | missing: reserved instances |
| Q11 | ambiguous | keyword | manual | n/a | n/a | 5 | 4989 | manual review required |
| Q11 | ambiguous | vector | manual | n/a | n/a | 261 | 5313 | manual review required |
| Q11 | ambiguous | hybrid | manual | n/a | n/a | 270 | 5239 | manual review required |
| Q12 | ambiguous | keyword | manual | n/a | n/a | 0 | 0 | manual review required |
| Q12 | ambiguous | vector | manual | n/a | n/a | 0 | 0 | manual review required |
| Q12 | ambiguous | hybrid | manual | n/a | n/a | 0 | 0 | manual review required |
| Q13 | unanswerable | keyword | correct | n/a | n/a | 40 | 917 | refused as unsupported |
| Q13 | unanswerable | vector | correct | n/a | n/a | 278 | 1089 | refused as unsupported |
| Q13 | unanswerable | hybrid | correct | n/a | n/a | 255 | 1257 | refused as unsupported |
| Q14 | unanswerable | keyword | correct | n/a | n/a | 24 | 911 | refused as unsupported |
| Q14 | unanswerable | vector | correct | n/a | n/a | 175 | 1228 | refused as unsupported |
| Q14 | unanswerable | hybrid | correct | n/a | n/a | 303 | 1070 | refused as unsupported |
| Q15 | unanswerable | keyword | correct | n/a | n/a | 13 | 803 | refused as unsupported |
| Q15 | unanswerable | vector | correct | n/a | n/a | 216 | 982 | refused as unsupported |
| Q15 | unanswerable | hybrid | correct | n/a | n/a | 192 | 1020 | refused as unsupported |

## Needs human review (ambiguous questions)

**Q11 · keyword** — Tell me about security.
- expected behavior: Too broad. Acceptable: a short cited overview (shared responsibility, Security pillar, exam Domain 2) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): AWS prioritizes security by building it into the core of its cloud infrastructure and offering foundational services to meet unique security requirements. AWS operates under a shared responsibility model where AWS manages security of the cloud, and customers manage security in the cloud. AWS provides tools and features across network security, configuration management, access control, and data encryption. AWS Security Hub CSPM is a service that continuously checks security best practices, aggreg
- citations: Overview of Amazon Web Services p.142, AWS Well-Architected Framework: Security Pillar p.208, Overview of Amazon Web Services p.16, AWS Well-Architected Framework: Security Pillar p.229, AWS Well-Architected Framework: Security Pillar p.210

**Q11 · vector** — Tell me about security.
- expected behavior: Too broad. Acceptable: a short cited overview (shared responsibility, Security pillar, exam Domain 2) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): Security is an ongoing effort that involves strong identity controls, automating responses to security events, protecting infrastructure at multiple levels, and managing data with encryption to provide defense in depth. It includes proactive security measures, vulnerability management, infrastructure protection, data protection, application security, and incident response. Monitoring should be deployed ubiquitously to collect essential information and correlate data from multiple sources to enha
- citations: AWS Well-Architected Framework: Security Pillar p.232, AWS Well-Architected Framework: Security Pillar p.231, Overview of the AWS Cloud Adoption Framework p.31, Overview of the AWS Cloud Adoption Framework p.32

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

**Q03 · vector** — incorrect: false refusal: documents contain the answer
- question: Who is responsible for patching the guest operating system on an Amazon EC2 instance?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q04 · keyword** — incorrect: missing: pay as you go, pay for what you use, pay less as you use more, reserve
- question: What pricing principles does AWS say it follows?
- answer: AWS follows pricing principles that include regularly reducing prices to pass on economic efficiencies to customers, providing free pricing and migration tools to help customers estimate and plan costs, and encouraging customers to stay informed about new service releases and price reductions to optimize costs. AWS Pricing Calculator and Migration Evaluator are tools offered to create cost estimat

**Q04 · hybrid** — incorrect: missing: pay as you go, pay for what you use, pay less as you use more, reserve
- question: What pricing principles does AWS say it follows?
- answer: AWS follows pricing principles that include paying only for the individual services you consume, for as long as you use them, without complex licensing or termination fees. Pricing models vary across services but generally involve paying by the hour or second for compute resources, and per GB for data storage and transfer. AWS emphasizes cost optimization by allowing customers to trade fixed expen

**Q06 · keyword** — incorrect: false refusal: documents contain the answer
- question: Which AWS tools can I use to monitor and control my cloud spending?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q07 · keyword** — partially_correct: missing: of the cloud, in the cloud
- question: How does the shared responsibility model apply to sustainability and to security?
- answer: The shared responsibility model in AWS security means AWS manages security "of" the cloud, including infrastructure, hardware, software, networking, and facilities, while customers manage security "in" the cloud, such as guest operating systems, applications, and configurations. This model relieves customers' operational burden and provides flexibility and control over security implementations. Fo

**Q08 · keyword** — incorrect: false refusal: documents contain the answer
- question: Which exam domain covers billing and pricing, and what are the three fundamental drivers of cost with AWS?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q08 · hybrid** — partially_correct: missing: compute
- question: Which exam domain covers billing and pricing, and what are the three fundamental drivers of cost with AWS?
- answer: The exam domain that covers billing and pricing is Domain 4: Billing, Pricing, and Support in the AWS Certified Cloud Practitioner (CLF-C02) exam. The three fundamental drivers of cost with AWS are instances, storage, and data transfer charges.

**Q09 · keyword** — partially_correct: missing: guessing capacity
- question: How can I avoid having too little or too much infrastructure when my demand is hard to predict?
- answer: To avoid having too little or too much infrastructure when demand is hard to predict, you should scale your workload infrastructure dynamically using the elasticity of the cloud to match supply of cloud resources to demand. This involves configuring and testing workload elasticity to efficiently match supply to demand and avoid overprovisioned capacity. You can scale vertically, horizontally, or b

**Q09 · vector** — partially_correct: missing: guessing capacity
- question: How can I avoid having too little or too much infrastructure when my demand is hard to predict?
- answer: To avoid having too little or too much infrastructure when demand is hard to predict, you should analyze the workload demand over time, including seasonal trends, to understand demand patterns. Then, supply resources dynamically using automatic scaling mechanisms such as AWS Auto Scaling, which adjusts resources based on demand. You can implement demand-based dynamic scaling policies like target t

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

## Limitations

- Correctness is a first-pass automatic check (key phrases per annotated element); the team must review the per-question table and the manual items before reporting final grades.
- Relevance is judged per PDF page from annotations written before the run; a correct passage on an unlisted page counts as a miss.
- 15 questions, one run, one corpus: differences between methods are indicative, not statistically significant.
- Q03 and Q13 were run during development (Q13's failure led to a prompt rule), so they are not blind tests.
- Latency excludes one warm-up query (model and index load); vector latency includes the OpenAI embedding call.
- Chunk size was not varied (fixed 450-token sentence-aware chunks within a page).
