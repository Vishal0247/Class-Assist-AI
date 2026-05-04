# Deployment script for AI College Assistant

# Set your project
$PROJECT_ID = "axial-paratext-495106-s6"
$REGION = "us-central1"

Write-Host "Enabling necessary Google Cloud APIs..." -ForegroundColor Cyan
& "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com --project $PROJECT_ID

# Deploy API
Write-Host "Deploying Backend API..." -ForegroundColor Green
Rename-Item -Path "Dockerfile.api" -NewName "Dockerfile"
& "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" run deploy ai-college-api `
    --source . `
    --region $REGION `
    --project $PROJECT_ID `
    --allow-unauthenticated `
    --set-env-vars "DATABASE_URL=postgresql://neondb_owner:npg_MAJXs3wlKpC1@ep-bold-bar-amkk6qb3.c-5.us-east-1.aws.neon.tech/neondb?sslmode=require"
Rename-Item -Path "Dockerfile" -NewName "Dockerfile.api"

# Get the Backend URL
$API_URL = & "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" run services describe ai-college-api --region $REGION --project $PROJECT_ID --format 'value(status.url)'
Write-Host "Backend API is at: $API_URL" -ForegroundColor Yellow

# Deploy UI (React App)
Write-Host "Deploying Frontend UI (React)..." -ForegroundColor Green
Rename-Item -Path "Dockerfile.ui" -NewName "Dockerfile"
& "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" run deploy ai-college-ui `
    --source . `
    --region $REGION `
    --project $PROJECT_ID `
    --allow-unauthenticated `
    --set-build-env-vars "VITE_API_BASE_URL=$API_URL/api"
Rename-Item -Path "Dockerfile" -NewName "Dockerfile.ui"

Write-Host "Deployment Complete!" -ForegroundColor Cyan
$UI_URL = & "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" run services describe ai-college-ui --region $REGION --project $PROJECT_ID --format 'value(status.url)'
Write-Host "Access your app at: $UI_URL" -ForegroundColor Green
