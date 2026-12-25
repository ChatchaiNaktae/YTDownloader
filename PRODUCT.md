# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Primary (confirmed): people looking at Chai's work, who open the page to judge what was built and how well. Secondary: people who want to download and use the app.

## Product Purpose
Universal Downloader Pro is a free Windows desktop app that saves video (MP4), audio (MP3) and YouTube thumbnails from a pasted link. The website shows the work and gives access to the download and source code.

## Positioning
A finished desktop product around yt-dlp: it bundles everything it needs and updates its own download engine without a new app release.

## Capabilities and Constraints
- Windows 10 and 11. Installer (no admin rights) and portable exe, from GitHub Releases.
- MP4 in the resolutions the source has; MP3 at 128, 192 or 320 kbps; thumbnails from YouTube only.
- Preview, one-at-a-time queue with cancel and retry, history, clipboard detection, dark/light/system themes.
- Checks for a newer yt-dlp at startup and installs it. Bundles FFmpeg and QuickJS.
- Built with Python, CustomTkinter and yt-dlp. GitHub Actions builds releases from a version tag.
- Not code-signed, so SmartScreen may warn on first run.
- The website is static HTML/CSS/JS in `website/public`, in Thai and English with a switch (confirmed).

## Brand Commitments
Name: Universal Downloader Pro, made by Chai. Nothing in the first website's look has to be kept (confirmed).

## Evidence on Hand
Real screenshots in `docs/screenshots/`, source code and releases on GitHub. No testimonials, user counts or awards exist; do not invent any.

## Product Principles
- Show the work itself rather than describing it.
- Be plain about limits, including the unsigned installer.
- Only encourage downloading content people have the right to save.
