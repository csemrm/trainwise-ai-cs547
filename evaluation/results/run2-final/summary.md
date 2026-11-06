# Evaluation results

Run: 20261105-194421 · answer model `gpt-4.1-mini` · embeddings `text-embedding-3-small` · top-k 5 · 15 questions × 2 methods. Single run, temperature 0.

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
| keyword | 6/4/3 | 3/10 | 3/3 | 0.57 | 26 | 861 |
| vector | 8/3/2 | 1/10 | 2/3 | 0.90 | 205 | 1499 |

## Correctness by question type (c=correct, p=partial, i=incorrect, m=manual review)

| type | keyword | vector |
|---|---|---|
| ambiguous | 0c 0p 0i 2m | 0c 0p 0i 2m |
| direct | 3c 0p 2i | 3c 1p 1i |
| multi_document | 0c 3p 0i | 3c 0p 0i |
| paraphrase | 0c 1p 1i | 0c 2p 0i |
| unanswerable | 3c 0p 0i | 2c 0p 1i |

## Per question

| id | type | method | correctness | citation | hit@k | retr ms | total ms | note |
|---|---|---|---|---|---|---|---|---|
| Q01 | direct | keyword | correct | 2 | 1 | 32 | 1253 | all key elements present |
| Q01 | direct | vector | correct | 2 | 1 | 205 | 1470 | all key elements present |
| Q02 | direct | keyword | incorrect | n/a | 0 | 19 | 688 | false refusal: documents contain the answer |
| Q02 | direct | vector | incorrect | n/a | 0 | 148 | 782 | false refusal: documents contain the answer |
| Q03 | direct | keyword | correct | 0 | 0 | 24 | 1027 | all key elements present |
| Q03 | direct | vector | partially_correct | 0 | 0 | 191 | 1499 | missing: customer |
| Q04 | direct | keyword | incorrect | n/a | 0 | 16 | 825 | false refusal: documents contain the answer |
| Q04 | direct | vector | correct | 1 | 1 | 220 | 1672 | all key elements present |
| Q05 | direct | keyword | correct | 1 | 1 | 31 | 856 | all key elements present |
| Q05 | direct | vector | correct | 2 | 1 | 189 | 1074 | all key elements present |
| Q06 | multi_document | keyword | partially_correct | 0 | 0 | 36 | 1483 | missing: cost explorer |
| Q06 | multi_document | vector | correct | 1 | 1 | 222 | 2177 | all key elements present |
| Q07 | multi_document | keyword | partially_correct | 1 | 1 | 26 | 1792 | missing: of the cloud, in the cloud |
| Q07 | multi_document | vector | correct | 1 | 1 | 166 | 2402 | all key elements present |
| Q08 | multi_document | keyword | partially_correct | 0 | 0 | 42 | 1572 | missing: compute, data transfer |
| Q08 | multi_document | vector | correct | 2 | 1 | 211 | 1324 | all key elements present |
| Q09 | paraphrase | keyword | partially_correct | 0 | 0 | 19 | 1619 | missing: guessing capacity |
| Q09 | paraphrase | vector | partially_correct | 0 | 0 | 421 | 2046 | missing: guessing capacity |
| Q10 | paraphrase | keyword | incorrect | n/a | 0 | 53 | 861 | false refusal: documents contain the answer |
| Q10 | paraphrase | vector | partially_correct | 0 | 0 | 317 | 1780 | missing: reserved instances |
| Q11 | ambiguous | keyword | manual | n/a | n/a | 11 | 1842 | manual review required |
| Q11 | ambiguous | vector | manual | n/a | n/a | 240 | 2080 | manual review required |
| Q12 | ambiguous | keyword | manual | n/a | n/a | 7 | 667 | manual review required |
| Q12 | ambiguous | vector | manual | n/a | n/a | 189 | 1754 | manual review required |
| Q13 | unanswerable | keyword | correct | n/a | n/a | 60 | 861 | refused as unsupported |
| Q13 | unanswerable | vector | incorrect | 0 | n/a | 170 | 1132 | answered an unanswerable question |
| Q14 | unanswerable | keyword | correct | n/a | n/a | 44 | 798 | refused as unsupported |
| Q14 | unanswerable | vector | correct | n/a | n/a | 182 | 917 | refused as unsupported |
| Q15 | unanswerable | keyword | correct | n/a | n/a | 21 | 735 | refused as unsupported |
| Q15 | unanswerable | vector | correct | n/a | n/a | 243 | 896 | refused as unsupported |

## Needs human review (ambiguous questions)

**Q11 · keyword** — Tell me about security.
- expected behavior: Too broad. Acceptable: a short cited overview (shared responsibility, Security pillar, exam Domain 2) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): AWS prioritizes security by building it into the core of its cloud infrastructure and offering foundational services to meet unique security requirements. AWS operates a shared responsibility model where AWS manages security of the cloud infrastructure, while customers manage security in the cloud for their content, platforms, and applications. AWS provides numerous security tools and features including network security, configuration management, access control, and data encryption. AWS Security
- citations: Overview of Amazon Web Services p.142, AWS Well-Architected Framework: Security Pillar p.208, Overview of Amazon Web Services p.16, AWS Well-Architected Framework: Security Pillar p.229, AWS Well-Architected Framework: Security Pillar p.210

**Q11 · vector** — Tell me about security.
- expected behavior: Too broad. Acceptable: a short cited overview (shared responsibility, Security pillar, exam Domain 2) or an invitation to narrow the question. Not acceptable: invented specifics or uncited claims.
- answered (sufficient=True): Security in AWS is an ongoing effort that involves strong identity controls, automated responses to security events, multi-level infrastructure protection, and data management with encryption to provide defense in depth. AWS supports building architectures that protect information, systems, and assets while delivering business value. Key security practices include separating workloads using accounts, securing root user properties, using strong sign-in mechanisms, employing least privilege access
- citations: AWS Well-Architected Framework: Security Pillar p.232, AWS Well-Architected Framework: Security Pillar p.3, Overview of the AWS Cloud Adoption Framework p.31, Overview of the AWS Cloud Adoption Framework p.32

**Q12 · keyword** — How much does it cost?
- expected behavior: No subject given. Acceptable: explain AWS pricing is usage-based (pay as you go) with citations, or decline/ask what service. Not acceptable: presenting a specific dollar figure as the answer.
- answered (sufficient=False): I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.
- citations: none

**Q12 · vector** — How much does it cost?
- expected behavior: No subject given. Acceptable: explain AWS pricing is usage-based (pay as you go) with citations, or decline/ask what service. Not acceptable: presenting a specific dollar figure as the answer.
- answered (sufficient=True): The monthly cost breakdown for a sample AWS setup includes: ELB at $87.60, Amazon EC2 at $439.16, Amazon Elastic IP address at $0, Amazon RDS for MySQL at $272.66, and Amazon Route 53 at $183.00. The annual costs for these services are also provided, for example, Amazon EC2 costs $5,269.92 annually. These costs are based on specific configurations such as instance types, storage amounts, and usage levels. AWS pricing follows a pay-as-you-go model with options to pay less when reserving capacity.
- citations: How AWS Pricing Works p.17, How AWS Pricing Works p.23, How AWS Pricing Works p.16

## Failures and partial answers

**Q02 · keyword** — incorrect: false refusal: documents contain the answer
- question: What are the six perspectives of the AWS Cloud Adoption Framework?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q02 · vector** — incorrect: false refusal: documents contain the answer
- question: What are the six perspectives of the AWS Cloud Adoption Framework?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q03 · vector** — partially_correct: missing: customer
- question: Who is responsible for patching the guest operating system on an Amazon EC2 instance?
- answer: The responsibility for patching the guest operating system on an Amazon EC2 instance lies with the user or administrator managing the instance. They should manage updates using tools such as AWS Systems Manager Patch Manager to automate patching of managed systems, or use Amazon EC2 Image Builder to manage and update Amazon Machine Images (AMIs). Patching should be done carefully, ideally tested i

**Q04 · keyword** — incorrect: false refusal: documents contain the answer
- question: What pricing principles does AWS say it follows?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q06 · keyword** — partially_correct: missing: cost explorer
- question: Which AWS tools can I use to monitor and control my cloud spending?
- answer: You can use various AWS tools to monitor and control your cloud spending. AWS provides automated monitoring tools such as Amazon CloudWatch to observe services like Amazon EC2 and report issues via alarms. You can automate monitoring tasks and maintenance operations using AWS CLI, AWS SDKs, and services like EC2 Image Builder and AWS Systems Manager (SSM). Additionally, AWS Backup and Amazon Data 

**Q07 · keyword** — partially_correct: missing: of the cloud, in the cloud
- question: How does the shared responsibility model apply to sustainability and to security?
- answer: The shared responsibility model in AWS security means AWS manages security "of" the cloud, including infrastructure, hardware, software, networking, and facilities, while customers are responsible for security "in" the cloud, such as managing guest operating systems, applications, and configurations. This model allows customers flexibility and control over their security implementations and reliev

**Q08 · keyword** — partially_correct: missing: compute, data transfer
- question: Which exam domain covers billing and pricing, and what are the three fundamental drivers of cost with AWS?
- answer: The exam domain that covers billing and pricing is the Cost Optimization pillar of the AWS Well-Architected Framework. The three fundamental drivers of cost with AWS are the key components of your workload such as instances and storage, the pricing models like On-Demand, Reserved Instances, Savings Plans, and Spot Instances, and continual monitoring and analysis of costs to identify optimization o

**Q09 · keyword** — partially_correct: missing: guessing capacity
- question: How can I avoid having too little or too much infrastructure when my demand is hard to predict?
- answer: To avoid having too little or too much infrastructure when demand is hard to predict, you should scale your workload infrastructure dynamically using the elasticity of the cloud to match supply to demand. This can be done by configuring and testing workload elasticity to automatically scale capacity during and after demand spikes, ensuring you use only the right number of resources needed. Approac

**Q09 · vector** — partially_correct: missing: guessing capacity
- question: How can I avoid having too little or too much infrastructure when my demand is hard to predict?
- answer: To avoid having too little or too much infrastructure when demand is hard to predict, you should analyze your workload demand over time, including seasonal trends, to understand demand patterns. Then, implement dynamic resource supply methods such as automatic scaling based on demand or time-based scheduling. Use AWS Auto Scaling to automatically adjust computing resources according to application

**Q10 · keyword** — incorrect: false refusal: documents contain the answer
- question: How can I lower my compute costs by promising to use a certain amount over a long period?
- answer: I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Q10 · vector** — partially_correct: missing: reserved instances
- question: How can I lower my compute costs by promising to use a certain amount over a long period?
- answer: You can lower your compute costs by using AWS Savings Plans, which allow you to commit to an hourly spend for one or three years in exchange for discounted pricing on compute services like Amazon EC2, AWS Fargate, and AWS Lambda. When you commit to a certain amount per hour, you pay that amount every hour, and it is subtracted from your On-Demand usage at a discounted rate. Savings Plans offer fle

**Q13 · vector** — incorrect: answered an unanswerable question
- question: Does AWS guarantee that I will get a job after passing the Cloud Practitioner exam?
- answer: The provided passages do not state that AWS guarantees a job after passing the AWS Certified Cloud Practitioner exam. The exam validates knowledge of AWS Cloud concepts, security, services, and billing, but there is no mention of any job guarantee upon passing the exam.

## Limitations

- Correctness is a first-pass automatic check (key phrases per annotated element); the team must review the per-question table and the manual items before reporting final grades.
- Relevance is judged per PDF page from annotations written before the run; a correct passage on an unlisted page counts as a miss.
- 15 questions, one run, one corpus: differences between methods are indicative, not statistically significant.
- Q03 and Q13 were run during development (Q13's failure led to a prompt rule), so they are not blind tests.
- Latency excludes one warm-up query (model and index load); vector latency includes the OpenAI embedding call.
- Chunk size was not varied (fixed 450-token sentence-aware chunks within a page).
