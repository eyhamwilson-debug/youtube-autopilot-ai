# YouTube AI Autopilot

A starter project for researching YouTube trends with GitHub Actions.

## Current stage
- Fetches popular public YouTube videos for a chosen country/category.
- Saves a JSON research report and a CSV summary as workflow artifacts.
- Runs manually or on a daily schedule.

This starter does **not** upload videos or publish anything. Automated publishing will be added only after OAuth is configured and the content-generation stage has been tested.

## Setup
1. Create a Google Cloud project.
2. Enable **YouTube Data API v3**.
3. Create an API key restricted to YouTube Data API v3.
4. In this GitHub repository, open **Settings → Secrets and variables → Actions**.
5. Add a repository secret named `YOUTUBE_API_KEY`.
6. Open **Actions → Daily YouTube trend research → Run workflow**.

## Configuration
Default country: `TR` (Türkiye). Change `REGION_CODE` in the workflow if needed.
Default category: `0` (all categories).

## Safety
Never commit API keys, OAuth client secrets, refresh tokens, or passwords.
