# Same-origin via CloudFront path routing

Serve static from S3 and forward `/api/*` to the FastAPI service behind an ALB.
No CORS; the browser hits the CloudFront domain for both.

## Steps (summary)

1. Build & push the Docker image to ECR.
2. Create an ECS Fargate Service with a public **ALB**:
   - ALB listener 80 → target group (IP) → health check `/healthz`
   - Task: 0.25 vCPU / 0.5 GB, port 8080
3. CloudFront with **two origins**:
   - Origin A: S3 bucket (OAC-enabled)
   - Origin B: ALB DNS (custom origin)
   - Behaviors:
     - Default → S3
     - `/api/*` → ALB (CachingDisabled)
   - Default root object: `static.html`
4. Upload `frontend/static.html` to S3 and invalidate `/*`.

Open `https://<your-dist>.cloudfront.net/` and test a prompt.
