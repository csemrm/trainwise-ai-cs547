#!/usr/bin/env bash
# Download the public AWS corpus into corpus/raw/ (git-ignored) and verify against MANIFEST.md hashes.
# AWS may republish documents; a hash mismatch means a newer version (update MANIFEST.md, reingest).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p raw

W=https://docs.aws.amazon.com/pdfs
fetch() { curl -fsSL --max-time 180 -o "raw/$1" "$2"; }

fetch aws-certified-cloud-practitioner-exam-guide.pdf https://d1.awsstatic.com/training-and-certification/docs-cloud-practitioner/AWS-Certified-Cloud-Practitioner_Exam-Guide.pdf
fetch overview-of-amazon-web-services.pdf   "$W/whitepapers/latest/aws-overview/aws-overview.pdf"
fetch how-aws-pricing-works.pdf             "$W/whitepapers/latest/how-aws-pricing-works/how-aws-pricing-works.pdf"
fetch introduction-to-aws-security.pdf      "$W/whitepapers/latest/introduction-aws-security/introduction-aws-security.pdf"
fetch aws-cloud-adoption-framework.pdf      "$W/whitepapers/latest/overview-aws-cloud-adoption-framework/overview-aws-cloud-adoption-framework.pdf"
for p in operational-excellence security reliability performance-efficiency cost-optimization sustainability; do
  fetch "well-architected-$p-pillar.pdf" "$W/wellarchitected/latest/$p-pillar/wellarchitected-$p-pillar.pdf"
done

status=0
for f in raw/*.pdf; do
  name=$(basename "$f")
  expected=$(grep -F "| $name |" MANIFEST.md | grep -oE '[0-9a-f]{64}' || true)
  actual=$(shasum -a 256 "$f" | cut -d' ' -f1)
  if [ "$expected" = "$actual" ]; then echo "OK       $name"; else echo "CHANGED  $name"; status=1; fi
done
exit $status
