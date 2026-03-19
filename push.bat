@echo off
git init > deploy.log 2>&1
git add . >> deploy.log 2>&1
git commit -m "Initial commit of Deep Forensics AI Detector" >> deploy.log 2>&1
git branch -M main >> deploy.log 2>&1
git remote remove origin >> deploy.log 2>&1
git remote add origin https://github.com/AtlaNagamanideepreddy/AI-DETECTION.git >> deploy.log 2>&1
git push -u origin main --force >> deploy.log 2>&1
echo Done >> deploy.log 2>&1
