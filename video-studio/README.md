# SpaceSV Video Studio

This folder contains the original motion-graphics renderer used by the SpaceSV project.

## How rendering works

- A video brief is added as a JSON file in `video-jobs/`.
- The `.github/workflows/spacesv-video-render.yml` workflow starts on that push.
- A standard GitHub-hosted runner renders a vertical 1080x1920 MP4 with FFmpeg.
- The MP4, caption text, and video metadata are uploaded as a short-lived workflow artifact.

The renderer creates original starfields, orbital/planet graphics, motion typography, and an original procedural ambient soundtrack. It does not call a paid AI/video API and does not use third-party copyrighted clips or commercial music.

## Brief fields

- `slug`: output filename, lowercase letters/numbers/hyphens.
- `hook`: opening headline.
- `opening_line`: supporting opening line.
- `caption_title`: post caption title.

Official destinations are embedded in the end card:
- https://spacesv.pages.dev
- https://spacesvai.pages.dev
