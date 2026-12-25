# Publish inbox

Drop a package here, then run the **mike-publish-inbox** workflow.

## Layout

```
content/publish-inbox/<slug>/
  your-video.mp4
  DESCRIPTION.md
```

Example: `content/publish-inbox/christmas-2026/`

## Steps

1. Upload video + DESCRIPTION.md into a folder under `content/publish-inbox/`
2. Actions → **mike-publish-inbox** → Run workflow → set `slug` to that folder name
3. Download the artifact / release, review
4. If good, post to socials (TikTok / YT / FB / IG). Auto-post can be wired later with Buffer secrets.

Does **not** touch production 3D/2D pipelines.
