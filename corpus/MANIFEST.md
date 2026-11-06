# Corpus manifest

Topic: **AWS Cloud Practitioner knowledge** (exam domains CLF-C02). 11 public AWS documents, downloaded 2026-11-05.

Raw PDFs live in `corpus/raw/` (git-ignored, not redistributed). Re-download with `corpus/download.sh` and verify against the SHA-256 values below; `documents.content_hash` stores the same hash.

## Licensing and citation

Documents are copyrighted by Amazon Web Services and freely published by AWS. They are used unmodified for non-commercial academic coursework (CS 547). Cite each by title and URL in the report and slides. Only extracted text chunks are stored locally; raw PDFs are not committed. Answers are generated from these documents, not authoritative AWS guidance.

**Excluded on purpose:** the third-party "CLF-C02 practice test" exam dump (Certify4Sure) is not used. It is copyrighted exam content and AWS prohibits such material.

## Documents

| # | file | category | pages | source URL | sha256 |
|---|---|---|---|---|---|
| 1 | aws-certified-cloud-practitioner-exam-guide.pdf | exam_guide | 22 | https://d1.awsstatic.com/training-and-certification/docs-cloud-practitioner/AWS-Certified-Cloud-Practitioner_Exam-Guide.pdf | ba81d8c415f93f348989fd1967dac1032b172d78aea60c19a266c997dcfc1e88 |
| 2 | overview-of-amazon-web-services.pdf | overview | 162 | https://docs.aws.amazon.com/pdfs/whitepapers/latest/aws-overview/aws-overview.pdf | 9c9d7444236d14ed9c23dc8cfb25b301edce53cd7c69648225a57d0fe137b39f |
| 3 | how-aws-pricing-works.pdf | pricing | 28 | https://docs.aws.amazon.com/pdfs/whitepapers/latest/how-aws-pricing-works/how-aws-pricing-works.pdf | 4927d53536c997872ced272cb3aaa21d16b1453a492c96c1cbf704aa9e8b9fe4 |
| 4 | introduction-to-aws-security.pdf | security | 17 | https://docs.aws.amazon.com/pdfs/whitepapers/latest/introduction-aws-security/introduction-aws-security.pdf | 15373e5872217cc6a3a67c835eab3be27e03f02a2a91fcac7906ccff75194635 |
| 5 | aws-cloud-adoption-framework.pdf | adoption | 42 | https://docs.aws.amazon.com/pdfs/whitepapers/latest/overview-aws-cloud-adoption-framework/overview-aws-cloud-adoption-framework.pdf | db887929c7a9444cf23b36d5f1a16faddf12b5016c3019714a24dfda06992385 |
| 6 | well-architected-operational-excellence-pillar.pdf | well_architected | 226 | https://docs.aws.amazon.com/pdfs/wellarchitected/latest/operational-excellence-pillar/wellarchitected-operational-excellence-pillar.pdf | 1909031dfe562d9f8139de7d65209206dac9e15f1d19b9c5aab8e06aadf5b238 |
| 7 | well-architected-security-pillar.pdf | well_architected | 240 | https://docs.aws.amazon.com/pdfs/wellarchitected/latest/security-pillar/wellarchitected-security-pillar.pdf | fbef6c00b9bd16e8059c794265b76c87a1d277214428a608ef3e69bb98dd22f5 |
| 8 | well-architected-reliability-pillar.pdf | well_architected | 274 | https://docs.aws.amazon.com/pdfs/wellarchitected/latest/reliability-pillar/wellarchitected-reliability-pillar.pdf | b1ae054efd7f324b0c1998f227d7c76e16745fd66da7500ca7e1bba5f79588c7 |
| 9 | well-architected-performance-efficiency-pillar.pdf | well_architected | 124 | https://docs.aws.amazon.com/pdfs/wellarchitected/latest/performance-efficiency-pillar/wellarchitected-performance-efficiency-pillar.pdf | 723ff666e526bbdd203f2f9448da04147aa9cac774d1677a2ef3c0bef59bed87 |
| 10 | well-architected-cost-optimization-pillar.pdf | well_architected | 155 | https://docs.aws.amazon.com/pdfs/wellarchitected/latest/cost-optimization-pillar/wellarchitected-cost-optimization-pillar.pdf | a68160dd4fd9bbbddae11f0f0808459cebdc2f1152d2ccb092bbca3121004b92 |
| 11 | well-architected-sustainability-pillar.pdf | well_architected | 97 | https://docs.aws.amazon.com/pdfs/wellarchitected/latest/sustainability-pillar/wellarchitected-sustainability-pillar.pdf | 7de4507b9cdb628d0bf2febe63c8980f5d8904934eb02c8b301634004c8d8785 |

## Topics (seed for `topics` table)

CLF-C02 exam domains, per document #1: D1 Cloud Concepts, D2 Security and Compliance, D3 Cloud Technology and Services, D4 Billing, Pricing, and Support.
