# Demo transcript (backup)

Captured 2026-11-05 23:02 with `gpt-4.1-mini` and `text-embedding-3-small`, top-k 5, verification on. Real output of the pipeline; answers vary slightly between runs.

## 1. Direct, one document

**Question:** Who is responsible for patching the guest operating system on an Amazon EC2 instance?

**Method:** vector

**Answer:** The customer is responsible for patching the guest operating system on an Amazon EC2 instance. AWS provides tools such as AWS Systems Manager Patch Manager to automate patching of managed systems, and Amazon EC2 Image Builder to manage updates to Amazon Machine Images (AMIs). However, patching should be managed by the customer, including establishing patch management processes, testing patches before production deployment, and scheduling patching activities. AWS provides automation and management tools, but the operational responsibility for patching the guest OS lies with the customer.

> “You should manage updates to Amazon Machine Images for Linux or Windows Server images using Amazon EC2 Image Builder... On AWS, you can use AWS Systems Manager Patch Manager to automate the process of patching managed systems and schedule the activity using Systems Manager Maintenance Windows.”  
> AWS Well-Architected Framework: Operational Excellence Pillar, page 109

> “By establishing a patch management process, including your criteria for patching and methodology for distribution across your environments, you can scale and report on patch levels... Implement patch management systems and automation to reduce the level of effort to deploy patches and limit errors caused by manual processes.”  
> AWS Well-Architected Framework: Operational Excellence Pillar, page 110

> “Perform patch management to gain features, address issues, and remain compliant with governance. Automate patch management to reduce errors caused by manual processes, scale, and reduce the level of effort to patch... Amazon EC2 Image Builder provides pipelines to update machine images.”  
> AWS Well-Architected Framework: Operational Excellence Pillar, page 108

> “Patch Manager — Helps you select and deploy operating system and software patches automatically across large groups of instances... These capabilities help ensure that your software is always up to date and meets your compliance policies.”  
> Overview of Amazon Web Services, page 110

**Verification:** supported

*6011 ms end to end (955 ms retrieval)*

## 2. Multi-document

**Question:** How does the shared responsibility model apply to sustainability and to security?

**Method:** vector

**Answer:** The shared responsibility model applies to sustainability by dividing responsibilities between AWS and customers: AWS optimizes the sustainability of the cloud infrastructure, including efficient power, cooling, and renewable energy sourcing, while customers optimize workloads and resource utilization to minimize total resources deployed. For security, AWS is responsible for security "of" the cloud, protecting infrastructure components like hardware, software, networking, and facilities, whereas customers are responsible for security "in" the cloud, managing guest operating systems, application software, and security configurations depending on the services used.

> “The shared responsibility model Environmental sustainability is a shared responsibility between customers and AWS. • AWS is responsible for optimizing the sustainability of the cloud – delivering efficient, shared infrastructure, water stewardship, and sourcing renewable power. • Customers are responsible for sustainability in the cloud – optimizing workloads and resource utilization, and minimizing the total resources required to be deployed for your workloads.”  
> AWS Well-Architected Framework: Sustainability Pillar, page 7

> “Security and Compliance is a shared responsibility between AWS and the customer. ... AWS responsibility “Security of the Cloud” – AWS is responsible for protecting the infrastructure that runs all of the services offered in the AWS Cloud. ... Customer responsibility “Security in the Cloud” – Customer responsibility will be determined by the AWS Cloud services that a customer selects. This determines the amount of configuration work the customer must perform as part of their security responsibilities.”  
> AWS Well-Architected Framework: Security Pillar, page 9

**Verification:** supported

*4035 ms end to end (209 ms retrieval)*

## 3. Different wording

**Question:** How can I avoid having too little or too much infrastructure when my demand is hard to predict?

**Method:** vector

**Answer:** To avoid having too little or too much infrastructure when demand is hard to predict, you should analyze your workload demand over time, including seasonal trends, to understand demand patterns. Then, implement dynamic resource supply methods such as automatic scaling based on demand or time-based scheduling. Use elasticity features to scale infrastructure dynamically, matching resource supply to demand, and avoid overprovisioning. Approaches include target-tracking scaling, predictive scaling, and schedule-based scaling. Additionally, use buffers or throttles to smooth demand and ensure resources are provisioned just-in-time while accounting for resource failures and high availability. Automation and metrics are essential to manage scaling efficiently without manual intervention.

> “You can supply resources to match the workload demand at the time they’re needed — eliminating the need for costly and wasteful overprovisioning. You can also modify the demand using a throttle, buffer, or queue to smooth the demand and serve it with less resources. ... COST09-BP01 Perform an analysis on the workload demand Analyze the demand of the workload over time. Verify that the analysis covers seasonal trends and accurately represents operating conditions over the full workload lifetime.”  
> AWS Well-Architected Framework: Cost Optimization Pillar, page 127

> “Use elasticity of the cloud and scale your infrastructure dynamically to match supply of cloud resources to demand and avoid overprovisioned capacity in your workload. ... Configuring and testing workload elasticity help to efficiently match supply of cloud resources to demand and avoid overprovisioned capacity. ... Applications can scale vertically (up or down) by modifying the instance size, horizontally (in or out) by modifying the number of instances, or a combination of both.”  
> AWS Well-Architected Framework: Sustainability Pillar, page 25

> “Demand-based dynamic scaling policies ... Target Tracking: Thermostat-like control mechanism that automatically adds or removes instances to maintain metrics at a customer defined target. When architecting with a demand-based approach keep in mind two key considerations. First, understand how quickly you must provision new resources. Second, understand that the size of margin between supply and demand will shift.”  
> AWS Well-Architected Framework: Cost Optimization Pillar, page 136

> “Resources are provisioned in a planned manner. This can be demand-based, such as through automatic scaling, or time-based, where demand is predictable and resources are provided based on time. These methods result in the least amount of over-provisioning or under-provisioning. ... AWS Auto Scaling, which allows you to automatically scale your computing resources based on the demand of your application or service.”  
> AWS Well-Architected Framework: Cost Optimization Pillar, page 133

**Verification:** supported

*6001 ms end to end (448 ms retrieval)*

## 4. Ambiguous

**Question:** Tell me about security.

**Method:** vector

**Answer:** Security is an ongoing effort that involves strong identity controls, automating responses to security events, protecting infrastructure at multiple levels, and managing data with encryption to provide defense in depth. It includes deploying monitoring ubiquitously to collect essential information, correlating data from multiple sources, and using vulnerability management practices such as continuous identification, classification, remediation, and mitigation of vulnerabilities. Infrastructure protection involves layering defensive mechanisms, creating network layers, using security groups, firewalls, and applying Zero Trust principles. Data protection requires visibility and control over data access and usage, classifying data based on sensitivity, and defining protection and lifecycle policies. Application security focuses on detecting and addressing vulnerabilities during development, automating security tasks, and using static code analysis. Incident response involves quick, effective, and consistent responses, educating teams, developing runbooks, simulating events, and conducting post-incident analyses to improve security posture.

> “Having strong identity controls, automating responses to security events, protecting infrastructure at multiple levels, and managing well-classified data with encryption provides defense in depth that every organization should implement.”  
> AWS Well-Architected Framework: Security Pillar, page 232

> “Deploy monitoring ubiquitously within the environment to collect essential information and at ad hoc locations to track specific types of transactions... Vulnerability management – Continuously identify, classify, remediate, and mitigate security vulnerabilities... Infrastructure protection – Validate that systems and services within your workload are protected against unintended and unauthorized access and potential vulnerabilities... Leverage defense in depth to layer a series of defensive mechanisms aimed at protecting your data and systems... Use security groups, network access control lists, and network firewalls to control traffic... Apply Zero Trust to your systems and data in accordance with their value... Maintain visibility and control over data, and how it is accessed and used in your organization... classify your data based on criticality and sensitivity... Define data protection controls and lifecycle management policies.”  
> Overview of the AWS Cloud Adoption Framework, page 31

> “Application security – Detect and address security vulnerabilities during the software development process... Scan and patch for vulnerabilities in your code and dependencies... Minimize the need for human intervention by automating security-related tasks... Use static code analysis tools to identify common security issues... Incident response – Reduce potential harm by effectively responding to security incidents... Educate your security operations and incident response teams about cloud technologies... Develop runbooks and create a library of incident response mechanisms... Simulate security events and practice your incident response... Conduct post-incident analyses to learn from security incidents.”  
> Overview of the AWS Cloud Adoption Framework, page 32

**Verification:** supported

*5796 ms end to end (294 ms retrieval)*

## 5. Unanswerable (vector)

**Question:** Does AWS guarantee that I will get a job after passing the Cloud Practitioner exam?

**Method:** vector

**Answer:** I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Withheld because:** `model_insufficient`

*1105 ms end to end (268 ms retrieval)*

## 5. Unanswerable (keyword)

**Question:** Does AWS guarantee that I will get a job after passing the Cloud Practitioner exam?

**Method:** keyword

**Answer:** I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Withheld because:** `model_insufficient`

*761 ms end to end (28 ms retrieval)*

## 5. Unanswerable (hybrid)

**Question:** Does AWS guarantee that I will get a job after passing the Cloud Practitioner exam?

**Method:** hybrid

**Answer:** I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Withheld because:** `model_insufficient`

*909 ms end to end (47 ms retrieval)*

## Bonus: vague question

**Question:** How much does it cost?

**Method:** vector

**Answer:** I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Asks back:** Which AWS service or topic do you mean?

**Withheld because:** `needs_clarification`

*0 ms end to end (0 ms retrieval)*

## Bonus: exam-style multiple choice

**Question:** A company runs its workloads on premises. The company wants to compare the cost of running its workloads on premises with the cost of running the workloads on AWS. Which AWS service will meet this requirement? A. AWS Cost Explorer B. AWS Budgets C. AWS Pricing Calculator D. AWS Trusted Advisor

**Method:** vector

**Best-supported option:** C. AWS Pricing Calculator

**Answer:** C. AWS Pricing Calculator

The passages explicitly state that AWS Pricing Calculator is a web-based service used to create cost estimates for AWS use cases and to estimate workload costs, which fits the requirement of comparing on-premises workload costs with AWS costs. Passage S2 says, "If the workload details and services to be used are identified, AWS Pricing Calculator can help with calculating the total cost of ownership." Passage S4 also mentions, "You can also use AWS Pricing Calculator to estimate workload costs." Other options like AWS Cost Explorer and AWS Budgets are mentioned for cost analysis and monitoring usage but not specifically for comparing on-premises costs with AWS costs. AWS Trusted Advisor is not mentioned in the passages as a tool for cost comparison.

> “If the workload details and services to be used are identified, AWS Pricing Calculator can help with calculating the total cost of ownership. ... AWS Pricing Calculator is a web-based service that you can use to create cost estimates to suit your AWS use cases. ... AWS Pricing Calculator allows you to explore AWS services based on your use cases and create a cost estimate.”  
> How AWS Pricing Works, page 9

> “AWS Cost Explorer and the AWS Cost and Usage Reports (CUR) can analyze the cost of a proof of concept (PoC) or running environment. You can also use AWS Pricing Calculator to estimate workload costs.”  
> AWS Well-Architected Framework: Cost Optimization Pillar, page 83

**Verification:** supported

*4900 ms end to end (1098 ms retrieval)*

## Bonus: registration fee (not in the documents)

**Question:** What is the registration fee for the Cloud Practitioner exam?

**Method:** vector

**Answer:** I could not find enough information in the indexed AWS documents to answer this question. Try rephrasing it, or check the official AWS documentation.

**Withheld because:** `model_insufficient`

*1009 ms end to end (176 ms retrieval)*
