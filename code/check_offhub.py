"""T-15: record the host and the link status of the catalog entries hosted outside the Hub.

Input:  data/catalog/catalog_matched.csv (T-14)
Output: data/catalog/catalog_checked.csv   the catalog with off-Hub link status filled in
        data/catalog/offhub_links.csv      one row per unique off-Hub URL: domain, HTTP answer, final URL
Status rules:
  ok             the page answers 2xx (after redirects)
  renamed        it answers 2xx, but only after a redirect to another site or path that is not just http->https
  auth_required  401 or 403 (login wall or a site that refuses automated requests; checked by hand)
  dead           404, 410, any other 4xx/5xx, a DNS failure or a timeout
Run: python code/check_offhub.py
"""
import datetime as dt
import pathlib
from urllib.parse import urlparse

import pandas as pd
import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; research link check)"}


def norm(u):
    p = urlparse(u)
    return (p.netloc.lower().removeprefix("www."), p.path.rstrip("/"))


def check(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=30, allow_redirects=True, stream=True)
        r.close()
    except requests.RequestException as e:
        return {"http": type(e).__name__, "final_url": "", "status": "dead"}
    code, final = r.status_code, r.url
    if 200 <= code < 300:
        start, end = norm(url), norm(final)
        moved = start != end and not (start[0] == end[0] and end[1].startswith(start[1]))
        # hdl.handle.net is a resolver: a redirect away from it is the normal case
        if moved and start[0] not in ("hdl.handle.net", "doi.org"):
            return {"http": code, "final_url": final, "status": "renamed"}
        return {"http": code, "final_url": final, "status": "ok"}
    if code in (401, 403):
        return {"http": code, "final_url": final, "status": "auth_required"}
    return {"http": code, "final_url": final, "status": "dead"}


def main():
    cat = pd.read_csv(ROOT / "data/catalog/catalog_matched.csv", dtype=str, keep_default_na=False)
    off = (cat.host != "huggingface") & (cat.url != "")
    urls = sorted(set(cat.loc[off, "url"]))
    checked_at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    results = {}
    for u in urls:
        res = check(u)
        res.update(url=u, domain=urlparse(u).netloc.lower().removeprefix("www."), checked_at=checked_at)
        results[u] = res
        print(f"{res['status']:14} {str(res['http']):22} {u}")

    links = pd.DataFrame(results.values())[["url", "domain", "http", "status", "final_url", "checked_at"]]
    links.to_csv(ROOT / "data/catalog/offhub_links.csv", index=False)

    for i in cat.index[off]:
        res = results[cat.at[i, "url"]]
        cat.at[i, "host_domain"] = res["domain"]
        cat.at[i, "link_status"] = res["status"]
        if res["status"] == "renamed":
            cat.at[i, "renamed_to"] = res["final_url"]
        if res["status"] in ("dead", "auth_required"):
            note = f"link check {checked_at[:10]}: {res['http']}"
            if res["domain"] == "dumps.wikimedia.org":
                note += " (Wikimedia keeps only recent dumps: this snapshot expired, newer ones exist)"
            elif res["domain"] in ("researchgate.net", "sciencedirect.com"):
                note += " (site blocks automated requests; link is a paper page, not the data)"
            cat.at[i, "cleaning_note"] = "; ".join(filter(None, [cat.at[i, "cleaning_note"], note]))
    hub = cat.host == "huggingface"
    cat.loc[hub, "host_domain"] = "huggingface.co"
    cols = list(cat.columns)
    cols.insert(cols.index("host") + 1, cols.pop(cols.index("host_domain")))
    cat[cols].to_csv(ROOT / "data/catalog/catalog_checked.csv", index=False)

    print(f"\nunique off-Hub URLs: {len(urls)}; rows: {int(off.sum())}")
    print("by status:", links.status.value_counts().to_dict())
    print("by domain:", links.domain.value_counts().head(12).to_dict())


if __name__ == "__main__":
    main()
