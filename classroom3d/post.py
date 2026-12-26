"""Post the finished video to YouTube (direct) and TikTok / Instagram / Facebook (through Buffer).
python post.py --video-url URL [--slot 8]   (slot = UTC hour to publish at; empty = now)"""
import argparse, datetime as dt, glob, json, os, sys, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
BUFFER = "https://api.buffer.com"
CHANNELS = {"tiktok": "6a9b6f3f065799be468f596b", "instagram": "6aa31c1dcd8b9c702c467a38", "facebook": "6aa31cd2cd8b9c702c468b52"}
UA = "classroom3d/1.0"

def env(name):
    return os.environ.get(name, "").strip()

def when(slot):
    """The wanted publish time, or a few minutes from now when there is none or it has passed."""
    now = dt.datetime.now(dt.timezone.utc)
    if slot:
        t = now.replace(hour=int(slot), minute=0, second=0, microsecond=0)
        if t > now + dt.timedelta(minutes=10):
            return t, True
    return now + dt.timedelta(minutes=3), False

def stamp(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S.000Z")

def call(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **(headers or {})}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return r.read(), r.headers
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:400]}")

# ---------------------------------------------------------------- YouTube
def youtube(video, meta, at, scheduled, kids):
    form = urllib.parse.urlencode({"client_id": env("YOUTUBE_CLIENT_ID"), "client_secret": env("YOUTUBE_CLIENT_SECRET"),
                                   "refresh_token": env("YOUTUBE_REFRESH_TOKEN"), "grant_type": "refresh_token"}).encode()
    token = json.loads(call("https://oauth2.googleapis.com/token", form)[0])["access_token"]
    privacy = env("YOUTUBE_PRIVACY").lower() or "public"
    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": kids}
    if scheduled and privacy == "public":
        status.update(privacyStatus="private", publishAt=stamp(at))
    y = meta["youtube"]
    body = {"snippet": {"title": y["title"][:100], "description": y["description"][:4800], "tags": y["tags"], "categoryId": "27"}, "status": status}
    data = open(video, "rb").read()
    auth = {"Authorization": "Bearer " + token}
    _, h = call("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", json.dumps(body).encode(),
                {**auth, "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4",
                 "X-Upload-Content-Length": str(len(data))})
    out, _ = call(h["Location"], data, {**auth, "Content-Type": "video/mp4"}, "PUT")
    return "https://youtu.be/" + json.loads(out)["id"]

# ---------------------------------------------------------------- Buffer
def gql(query, variables=None):
    out, _ = call(BUFFER, json.dumps({"query": query, "variables": variables or {}}).encode(),
                  {"Authorization": "Bearer " + env("BUFFER_API_KEY"), "Content-Type": "application/json"})
    j = json.loads(out)
    if j.get("errors"):
        raise RuntimeError(json.dumps(j["errors"])[:400])
    return j["data"]

def channels():
    try:
        orgs = [env("BUFFER_ORG_ID")] if env("BUFFER_ORG_ID") else [o["id"] for o in gql("query { account { organizations { id } } }")["account"]["organizations"]]
        found = {}
        for o in orgs:
            for c in gql("query { channels(input: {organizationId: %s}) { id service } }" % json.dumps(o))["channels"]:
                if c["service"] in CHANNELS:
                    found.setdefault(c["service"], c["id"])
        return found or CHANNELS
    except Exception as e:
        print("could not list Buffer channels, using the saved ones:", str(e)[:150])
        return CHANNELS

def buffer_post(service, channel, meta, url, at):
    extra = {"tiktok": {"isAiGenerated": True},
             "instagram": {"type": "reel", "shouldShareToFeed": True, "isAiGenerated": True},
             "facebook": {"type": "reel"}}[service]
    inp = {"channelId": channel, "text": meta[service][:2100], "schedulingType": "automatic", "mode": "customScheduled",
           "dueAt": stamp(at), "needsApproval": False, "assets": [{"video": {"url": url}}], "metadata": {service: extra}}
    r = gql("mutation P($input: CreatePostInput!) { createPost(input: $input) { __typename "
            "... on PostActionSuccess { post { id } } ... on MutationError { message } } }", {"input": inp})["createPost"]
    if not r.get("post"):
        raise RuntimeError(r.get("message") or r.get("__typename"))
    return r["post"]["id"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video-url", required=True)
    ap.add_argument("--slot", default="")
    a = ap.parse_args()
    meta = json.load(open(os.path.join(OUT, "social.json")))
    video = glob.glob(os.path.join(OUT, "*.mp4"))
    video = video[0]
    at, scheduled = when(a.slot)
    kids = env("MADE_FOR_KIDS").lower() != "false"
    print("publish time (UTC):", stamp(at))
    failed, done = [], []

    def attempt(label, fn):
        try:
            print(label, "OK", fn())
            done.append(label)
        except Exception as e:
            failed.append(label)
            print(f"::error title={label} post failed::{str(e)[:400]}".replace("\n", " "))

    if env("YOUTUBE_REFRESH_TOKEN"):
        attempt("youtube", lambda: youtube(video, meta, at, scheduled, kids))
    else:
        print("::warning::YouTube skipped: no YOUTUBE_REFRESH_TOKEN secret")
    if env("BUFFER_API_KEY"):
        for service, channel in channels().items():
            attempt(service, lambda s=service, c=channel: buffer_post(s, c, meta, a.video_url, at))
    else:
        print("::warning::TikTok, Instagram and Facebook skipped: no BUFFER_API_KEY secret")
    print("posted:", done or "nothing", "| failed:", failed or "none")
    if failed or not done:
        sys.exit(1)

if __name__ == "__main__":
    main()
