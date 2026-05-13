# Shiori Auto-Tagger

Automatically tags untagged bookmarks in [Shiori](https://github.com/go-shiori/shiori) using OpenAI's GPT-4o-mini.

This script logs into a local Shiori instance, finds all bookmarks that have no tags, generates relevant tags via the OpenAI API, and updates each bookmark with the suggested tags.

---

## Prerequisites

- Python 3.8+
- A running [Shiori](https://github.com/go-shiori/shiori) instance (default: `http://localhost:8080`)
- An [OpenAI API key](https://platform.openai.com/api-keys)

### Python Dependencies

- `openai` – for calling the GPT model
- `requests` – for communicating with the Shiori API

Install them with:

```bash
pip install openai requests
```

---

## Configuration

Open `shiori_autotagger.py` and set these variables near the top of the file:

| Variable | Default | Description |
|---|---|---|
| `SHIORI_URL` | `http://localhost:8080` | Base URL of your Shiori instance |
| `SHIORI_USER` | `shiori` | Shiori login username |
| `SHIORI_PASS` | `gopher` | Shiori login password |
| `OPENAI_API_KEY` | — | Your OpenAI API key |


Example:

```python
SHIORI_URL = "http://192.168.1.100:8080"
SHIORI_USER = "admin"
SHIORI_PASS = "my-secret-password"
OPENAI_API_KEY = "sk-..."
```

## Usage

Run the script directly:

```bash
python shiori_autotagger.py
```

### What happens

1. **Login** – Authenticates with the Shiori API and obtains a session token.
2. **Fetch** – Iterates through every page of bookmarks, collecting those whose `tags` list is empty.
3. **Tag** – For each untagged bookmark, sends its title, URL, and excerpt to GPT-4o-mini with a prompt that asks for 3–5 relevant tags (in lowercase kebab-case, e.g. `machine-learning`, `web-development`).
4. **Update** – Writes the generated tags back to the bookmark via Shiori's legacy PUT endpoint.
5. **Report** – Prints per-bookmark progress and a final summary.

### Output

```
✅ Logged in, token: sk-abc123def...
🔍 Fetching untagged bookmarks...
Page 1/3: 30 bookmarks, 5 untagged
Page 2/3: 30 bookmarks, 3 untagged
Page 3/3: 10 bookmarks, 1 untagged
Total untagged: 9
🏷️  Tagging 9 bookmarks...
  → How to learn Rust
     Tags: ['rust', 'programming', 'tutorial']
     ✅ Updated
  → ...
```

---

## How Tag Generation Works

The script constructs a prompt for GPT-4o-mini that includes the bookmark's **title**, **URL**, and **excerpt**. The model is instructed to:

- Return 3–5 lowercase, hyphen-separated tags (e.g. `machine-learning`)
- Include broad categories *and* specific keywords
- Skip tags for error pages (404, 403, blocked, etc.)
- Skip boilerplate content (cookie consent, login walls)
- Return an empty array if no good tags exist

The model responds in JSON, which is parsed and applied to the bookmark.

---

## Customization Ideas

- **Change the model** – Replace `"gpt-4o-mini"` with another OpenAI model (e.g. `"gpt-4o"`, `"gpt-3.5-turbo"`).
- **Adjust tag count** – Edit the "Aim for 3-5 tags" line in the prompt.
- **Add exclusions** – Extend the "Do NOT generate tags related to" list with your own patterns.
- **Re-tag all bookmarks** – Remove the `if not b.get("tags")` filter in `get_untagged_bookmarks()` to process every bookmark.

---

## Notes

- The script uses the **legacy PUT** (`/api/bookmarks`) endpoint, which is the same one Shiori's own web UI uses. Verify compatibility if you upgrade your Shiori version.
- Tagging is sequential (one API call per bookmark) to avoid rate-limit issues. For large libraries, consider adding a small delay between calls.
- Each bookmark update sets `"createArchive": False` and `"createEbook": False` to avoid unnecessary processing.

---

## License

MIT — use freely, modify freely.