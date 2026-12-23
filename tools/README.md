# README generator

Builds every animated SVG in `/assets` and the profile `README.md`.

```bash
pip install fonttools brotli
python tools/gen.py .
```

Fonts (Anton, Instrument Serif, Inter) are SIL Open Font License; each SVG embeds only the glyphs it uses.
