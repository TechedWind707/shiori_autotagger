import requests
from openai import OpenAI

SHIORI_URL = "http://localhost:8080"  # Change if your Shiori instance is at a different URL or port
SHIORI_USER = "shiori"  #Default username for Shiori, change if you use a different one
SHIORI_PASS = "gopher"  #Default password for Shiori, change if you use a different one
OPENAI_API_KEY = "your-openai-api-key"

client = OpenAI(api_key=OPENAI_API_KEY)
token = None

def login():
    global token
    resp = requests.post(
        f"{SHIORI_URL}/api/v1/auth/login",
        json={"username": SHIORI_USER, "password": SHIORI_PASS},
        headers={"Content-Type": "application/json"}
    )
    data = resp.json()
    token = data.get("message", {}).get("token")
    print(f"✅ Logged in, token: {token[:10]}...")

def auth_headers():
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

def get_untagged_bookmarks():
    all_untagged = []
    page = 1
    while True:
        resp = requests.get(
            f"{SHIORI_URL}/api/bookmarks",
            headers=auth_headers(),
            params={"page": page}
        )
        data = resp.json()
        message = data.get("message", data)  # unwrap {"ok":true,"message":{...}}
        bookmarks = message.get("bookmarks", [])
        max_page = message.get("maxPage", 1)

        untagged = [b for b in bookmarks if not b.get("tags")]
        all_untagged.extend(untagged)
        print(f"Page {page}/{max_page}: {len(bookmarks)} bookmarks, {len(untagged)} untagged")

        if page >= max_page:
            break
        page += 1

    print(f"Total untagged: {len(all_untagged)}")
    return all_untagged

def generate_tags(bookmark):
    title = bookmark.get("title", "")
    url = bookmark.get("url", "")
    excerpt = bookmark.get("excerpt", "")

    prompt = f"""You are an expert whose responsibility is to help with automatic tagging for a bookmarking app.
Analyze the content below and suggest relevant tags. The rules are:
- Aim for a variety of tags, including broad categories, specific keywords, and potential sub-genres.
- The tags must be in english.
- If the tag is not generic enough, don't include it.
- Do NOT generate tags related to:
    - An error page (404, 403, blocked, not found)
    - Boilerplate content (cookie consent, login walls)
- Aim for 3-5 tags.
- If there are no good tags, leave the array empty.
- Use lowercase with hyphens (e.g., 'machine-learning', 'web-development')

Title: {title}
URL: {url}
Excerpt: {excerpt}

You must respond in JSON with the key "tags" and the value is an array of string tags.
Example: {{"tags": ["python", "web-development", "tutorial"]}}"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )
    
    import json
    result = json.loads(response.choices[0].message.content)
    return result.get("tags", [])

def update_bookmark_tags(bookmark, tags):
    # Use legacy PUT endpoint — same one the web UI uses
    payload = {
        "id": bookmark["id"],
        "url": bookmark["url"],
        "title": bookmark["title"],
        "excerpt": bookmark.get("excerpt", ""),
        "author": bookmark.get("author", ""),
        "public": bookmark.get("public", 0),
        "tags": [{"name": t} for t in tags],
        "createArchive": False,
        "createEbook": False
    }
    resp = requests.put(
        f"{SHIORI_URL}/api/bookmarks",
        headers=auth_headers(),
        json=payload
    )
    print(f"     Update status: {resp.status_code} | {resp.text[:100]}")
    return resp.ok

def run():
    login()
    print("🔍 Fetching untagged bookmarks...")
    untagged = get_untagged_bookmarks()
    if not untagged:
        print("✅ Nothing to tag.")
        return
    print(f"🏷️  Tagging {len(untagged)} bookmarks...")
    for b in untagged:
        print(f"  → {b.get('title') or b.get('url')}")
        tags = generate_tags(b)
        print(f"     Tags: {tags}")
        ok = update_bookmark_tags(b, tags)
        print(f"     {'✅ Updated' if ok else '❌ Failed'}")

if __name__ == "__main__":
    run()