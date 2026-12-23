# Contributing to `clay2final`

Contributions, bug reports, new shot templates, and Blender/Three.js shader passes are welcome!

## Local Setup
1. Ensure Node.js `>=20` is installed (no `npm install` required).
2. Run `node cli/clay2final.mjs doctor` to check optional runtimes (Blender 5.2+, Chrome/Chromium, FFmpeg/FFprobe, Python 3).
3. Test changes locally:
   ```bash
   node --check cli/clay2final.mjs
   node --check studio/app.js
   node cli/clay2final.mjs render examples/showcase-reel/project.json --mode previs --preview
   ```

## Guidelines
- Keep **CLI zero-dependency** (Node built-ins only) and **Web Studio static with relative paths** so GitHub Pages and Vercel deploys keep working without a bundler.
- Only commit **CC0 or original procedural assets** to public demo folders.
- Respect the Blender 5.2 Compositor API notes in `AGENTS.md` (`compositing_node_group`, `NodeGroupOutput`, `of.format.media_type = 'IMAGE'`).
- Do not commit large rendered media (`.mp4`, `.wav`, `.blend`, frame sequences).
