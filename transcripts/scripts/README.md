# Transcript Paragraphing Pipeline (Pipeline v4)

Lossless paragraphing + speaker-turn separation for `lopp.net` transcripts.
Only changes whitespace (`\n\n` between paragraphs, single spaces inside).
Preserves 100% of non-whitespace characters, word sequence, UTF-8/UTF-16 encoding,
and CRLF/LF line endings.

Requires `VENICE_API_KEY` (or `LLM_API_KEY`) in the environment and Python 3 (stdlib only).

## Re-run

```bash
DIR=/home/jameson/code/lopp.net/transcripts/scripts
ORIG=/home/jameson/.local/share/lopp-transcript-orig-backup
REPO_T=/home/jameson/code/lopp.net/transcripts
export VENICE_API_KEY="..."   # or LLM_API_KEY

# Re-run from the pristine pre-pass snapshot (recommended) into repo transcripts/:
python3 $DIR/run.py --src $ORIG --out $REPO_T

# Verify against the pristine snapshot:
python3 $DIR/verify.py --orig $ORIG --cur $REPO_T

# Or test 5 files into a scratch folder first:
python3 $DIR/run.py --src $ORIG --limit 5 --out /tmp/test_paragraphs

# Or run in place on whatever is currently in transcripts/:
python3 $DIR/run.py
```

Cost for all 348 transcripts: ~$6 (Venice `deepseek-v4-flash`), ~35 minutes.

Note: The pristine pre-pass snapshot (`orig_backup`, 15 MB) is intentionally kept
outside the repo at `/home/jameson/.local/share/lopp-transcript-orig-backup/` so
its 348 `.txt` files don't duplicate or clutter the repo's transcript listings.
