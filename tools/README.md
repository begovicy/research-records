# Figure and animation tools

These scripts render archived numeric measurements. Install Pillow and FFmpeg as required by the individual script. Run from the repository root, for example:

    python tools/tools_render_r016.py

Generated PNG, GIF and MP4 files are stored in docs/. The scripts use the sibling studies/ records and never invent experimental results.

Run python tools/check_layout.py to check local links, JSON records, Python syntax and the banner without additional dependencies.
