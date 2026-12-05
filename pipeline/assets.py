"""License-aware, clip-first B-roll acquisition. All providers have free access.

Tries video across enabled platforms before falling back to photography. The
renderer must contain-fit assets (never stretch or crop); provenance is logged.
Sources: Pexels/Pixabay (free API keys), Openverse, Wikimedia Commons,
Internet Archive, and NASA. Only usable/licensed matches are returned by default;
generic title cards require an explicit opt-in.
"""
from __future__ import annotations
import hashlib, inspect, json, mimetypes, re, time
from dataclasses import dataclass, asdict
from pathlib import Path
from urllib.parse import urlparse, quote
from .config import CONFIG, ASSET_CACHE_DIR
try:
    import requests  # type: ignore
except ImportError:
    requests = None

# Wikimedia asks for a descriptive User-Agent with contact info; a generic one
# lands in a harsher rate-limit bucket (we were seeing upload.wikimedia.org 429s).
_UA_API = "YouTubeAutomationPipeline/2.0 (https://github.com/johnAzani/YouTube-automation; educational b-roll search)"
_UA_DL = "YouTubeAutomation/2.0 (https://github.com/johnAzani/YouTube-automation; free stock media download)"

@dataclass
class Asset:
    path: Path
    source: str
    origin_url: str
    license_note: str
    kind: str
    query: str = ""
    width: int = 0
    height: int = 0

def _slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "asset"


# --- licence safety -------------------------------------------------------
# Commons reports licences in `imageinfo.extmetadata.LicenseShortName` in
# ABBREVIATED form: "CC BY-SA 4.0", "CC BY-NC 2.0", "CC BY-ND 4.0".
#
# The filter this replaces spelled the disqualifiers out longhand
# ("share alike", "non-commercial", "no derivatives"). None of those strings
# appear in the abbreviated forms, and the accept term "cc by" matches every
# one of them — so the old predicate returned True for share-alike,
# non-commercial AND no-derivatives images. Wikimedia is the provider that
# runs with no API key, i.e. the one CI and every keyless run actually uses,
# so the hole was in the hot path: NC/ND material could be downloaded,
# rendered into a video and uploaded to a channel being built for
# monetization. `_internet_archive` and `_openverse` were already correct.
#
# Tokenise instead of substring-matching so "-nc", "-sa" and "-nd" are caught
# without false positives on words that merely contain those letters.
_LIC_REJECT_TOKENS = {"nc", "sa", "nd"}
_LIC_REJECT_PHRASES = ("noncommercial", "non-commercial", "sharealike",
                       "share alike", "share-alike", "noderivatives",
                       "no derivatives", "no-derivatives")
_LIC_ACCEPT = ("cc0", "public domain", "cc by", "cc-by")


def licence_ok_for_monetized_use(short_name) -> bool:
    """True only if a Commons `LicenseShortName` is safe to publish commercially.

    Anything unrecognised is refused: an absent or unparseable licence is not a
    usable licence. Conservative on purpose — a rejected hit costs a retry, a
    wrongly-accepted one costs a copyright claim on a monetized video.
    """
    lic = str(short_name or "").strip().lower()
    if not lic or lic == "see commons page":
        return False
    if any(phrase in lic for phrase in _LIC_REJECT_PHRASES):
        return False
    tokens = {t for t in re.split(r"[^a-z0-9]+", lic) if t}
    if tokens & _LIC_REJECT_TOKENS:
        return False
    return any(term in lic for term in _LIC_ACCEPT)

# Per-provider attempt detail for the most recent call. Providers set this on
# every early exit ("no API key", "0 results", "10 results, 0 licensed-usable",
# "search request failed: …") so fetch_scene_assets can log *why* a source
# missed instead of only that it returned nothing. Cleared before each call.
_PROBE: dict[str, str] = {}


def _probe(name: str, detail: str) -> None:
    _PROBE[name] = detail

def _cache_path(source, ident, ext):
    key = hashlib.sha1(f"{source}:{ident}".encode()).hexdigest()[:16]
    path = ASSET_CACHE_DIR / f"{source}_{key}.{ext.lstrip('.')}"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path

# Last failure reasons, one line each, so attempt probes can quote them
# ("search request failed: HTTPError('404 …')" beats a bare "request failed"
# when the only readable output is a one-line CI annotation).
_HTTP_ERR = ""
_DL_ERR = ""

def _http_get(url, **kwargs):
    """GET with one retry on transient upstream trouble (429 / 5xx, honouring
    Retry-After). Timeouts and 4xx fail immediately — retrying those just
    burns the CI budget."""
    global _HTTP_ERR
    if requests is None:
        _HTTP_ERR = "requests module not installed"; return None
    kwargs.setdefault("timeout", (6, 16))
    for attempt in (1, 2):
        try:
            resp = requests.get(url, **kwargs)
            resp.raise_for_status()
            _HTTP_ERR = ""; return resp
        except Exception as exc:
            _HTTP_ERR = " ".join(repr(exc).split())[:300]
            resp_obj = getattr(exc, "response", None)
            status = getattr(resp_obj, "status_code", None)
            if attempt == 1 and status and (status == 429 or status >= 500):
                wait = min(float(resp_obj.headers.get("Retry-After") or 0) or 2.0, 8.0)
                print(f"[assets] GET {url} -> HTTP {status}, retrying in {wait:g}s", flush=True)
                time.sleep(wait)
                continue
            print(f"[assets] GET {url} failed: {exc!r}"); return None
    return None

def _dl_note(failures):
    return f", last error: {_DL_ERR}" if failures and _DL_ERR else ""

def _req_fail():
    return "search request failed" + (f": {_HTTP_ERR}" if _HTTP_ERR else "")

def _download(url, dest, max_bytes=120*1024*1024):
    """Stream an asset to disk. Retries transient failures (429/5xx with
    Retry-After, connection drops) up to twice; the 120 MB safety cap and
    timeouts are final — re-pulling a giant file would just burn the clock."""
    global _DL_ERR
    if dest.exists() and dest.stat().st_size > 1024: return True
    if requests is None or not url:
        _DL_ERR = "requests module not installed" if requests is None else "no url"; return False
    _DL_ERR = ""
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in (1, 2, 3):
        try:
            total=0
            with requests.get(url, stream=True, timeout=(8,30), headers={"User-Agent":_UA_DL}) as r:
                r.raise_for_status()
                with open(dest,"wb") as f:
                    for chunk in r.iter_content(1<<16):
                        if not chunk: continue
                        total += len(chunk)
                        if total > max_bytes: raise ValueError("asset exceeds 120 MB safety limit")
                        f.write(chunk)
            if dest.stat().st_size > 1024: return True
            _DL_ERR = "downloaded file under 1 KB"; return False
        except Exception as exc:
            _DL_ERR = " ".join(repr(exc).split())[:300]
            try: dest.unlink(missing_ok=True)
            except OSError: pass
            resp_obj = getattr(exc, "response", None)
            status = getattr(resp_obj, "status_code", None)
            retryable = (status and (status == 429 or status >= 500)) or isinstance(
                exc, (requests.exceptions.ConnectionError, requests.exceptions.ChunkedEncodingError))
            if attempt < 3 and retryable:
                wait = min(float((resp_obj.headers.get("Retry-After") if resp_obj is not None else "") or 0) or 1.5 * attempt, 8.0)
                print(f"[assets] download {url} -> {'HTTP ' + str(status) if status else type(exc).__name__}, "
                      f"retrying in {wait:g}s", flush=True)
                time.sleep(wait)
                continue
            print(f"[assets] download failed {url}: {exc!r}"); return False
    return False

# How far an asset's aspect ratio may stray from the render target before it is
# refused. A 9:16 clip centre-cropped into 16:9 throws away ~70% of the frame —
# on 2026-11-01 job 0010 accepted a 2160x3840 Pixabay clip for a 1280x720
# master and produced a narrow crop band instead of the approved full-bleed
# plate. 0.55 tolerates 3:2 and 21:9 sources while refusing portrait.
ASPECT_TOLERANCE = 0.55


def aspect_mismatch(width, height, target_width, target_height):
    """Relative deviation of an asset's aspect ratio from the render target."""
    if not width or not height or not target_width or not target_height:
        return 0.0
    return abs((width / height) / (target_width / target_height) - 1.0)


def _orientation(w,h):
    r=w/max(1,h)
    return "landscape" if r>1.15 else ("portrait" if r<0.87 else "square")

def _aspect_rank(item,w,h):
    iw,ih=int(item.get("width") or 0),int(item.get("height") or 0)
    if not iw or not ih: return (9.0,0)
    return (abs(iw/ih-w/max(1,h)), -min(iw*ih,w*h*4))

_STOCK_PER_PAGE = 24
_STOCK_MAX_PAGES = 3


def _visual_source_id(url):
    return 'url:' + hashlib.sha256(str(url).encode('utf-8')).hexdigest() if url else ''


def file_sha256_id(path) -> str:
    """Return 'sha256:<hex>' for an existing file, or '' if unavailable."""
    if not path:
        return ''
    p = Path(path)
    if not p.is_file():
        return ''
    h = hashlib.sha256()
    try:
        with p.open('rb') as fh:
            for chunk in iter(lambda: fh.read(1 << 16), b''):
                h.update(chunk)
    except OSError:
        return ''
    return 'sha256:' + h.hexdigest()


def asset_fingerprints(asset: Asset) -> set[str]:
    """Return the stable URL and content-hash identifiers for a fetched asset."""
    out: set[str] = set()
    url_id = _visual_source_id(getattr(asset, 'origin_url', ''))
    if url_id:
        out.add(url_id)
    sha_id = file_sha256_id(getattr(asset, 'path', None))
    if sha_id:
        out.add(sha_id)
    return out


def _ordered_candidates(items, seed, key_fn=None):
    if not seed:
        return items
    extract = key_fn or (lambda item: item.get('id', ''))
    return sorted(items, key=lambda item: hashlib.sha256(
        f"{seed}:{extract(item)}".encode('utf-8')).digest())


def _is_file_excluded(dest: Path, exclude_set: set[str], has_sha_exclusions: bool) -> bool:
    if not has_sha_exclusions:
        return False
    sha_id = file_sha256_id(dest)
    return bool(sha_id and sha_id in exclude_set)


def _order_by_aspect_then_seed(items, w, h, seed, dims_fn, key_fn):
    """Keep aspect-compatible candidates first, ordering each tier by seed when set."""
    if not seed:
        return sorted(items, key=lambda item: _aspect_rank(dims_fn(item), w, h))
    good = []
    other = []
    for item in items:
        d = dims_fn(item)
        iw, ih = int(d.get('width') or 0), int(d.get('height') or 0)
        if not iw or not ih or aspect_mismatch(iw, ih, w, h) <= ASPECT_TOLERANCE:
            good.append(item)
        else:
            other.append(item)
    return _ordered_candidates(good, seed, key_fn) + _ordered_candidates(other, seed, key_fn)


def _call_provider(fn, q, video, w, h, *, exclude_sources=(), selection_seed=''):
    """Invoke a stock provider function, forwarding selection kwargs only when supported.

    Existing tests monkeypatch `_pexels`/`_wikimedia`/etc. with 4-arg lambdas;
    omitting optional kwargs when empty or unaccepted keeps those mocks intact.
    """
    if not exclude_sources and not selection_seed:
        return fn(q, video, w, h)
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return fn(q, video, w, h)
    params = sig.parameters
    has_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
    kwargs = {}
    if has_var_kw or 'exclude_sources' in params:
        kwargs['exclude_sources'] = exclude_sources
    if has_var_kw or 'selection_seed' in params:
        kwargs['selection_seed'] = selection_seed
    return fn(q, video, w, h, **kwargs)


def _pexels(q,video,w,h, *, exclude_sources=(), selection_seed=''):
    label=f"Pexels {'video' if video else 'photo'}"
    if not CONFIG.pexels_api_key:
        _probe(label,"no API key"); return None
    orient=_orientation(w,h); headers={"Authorization":CONFIG.pexels_api_key}
    exclude_set=set(exclude_sources or ())
    has_sha=any(str(x).startswith('sha256:') for x in exclude_set)
    seen_ids: set[str] = set()
    total_seen=0; skipped_excluded=0
    endpoint="https://api.pexels.com/videos/search" if video else "https://api.pexels.com/v1/search"
    item_key="videos" if video else "photos"
    for page in range(1, _STOCK_MAX_PAGES + 1):
        params={"query":q,"per_page":_STOCK_PER_PAGE,"orientation":orient}
        if page > 1:
            params["page"]=page
        r=_http_get(endpoint,params=params,headers=headers)
        if not r:
            if page == 1:
                _probe(label,_req_fail()); return None
            break
        items=r.json().get(item_key,[])
        if not items:
            if page == 1:
                _probe(label,"0 results")
            break
        fresh_items=[]
        for item in items:
            ident=str(item.get("id") or item.get("url") or "")
            if ident and ident in seen_ids:
                continue
            if ident:
                seen_ids.add(ident)
            fresh_items.append(item)
        if not fresh_items:
            break
        total_seen += len(fresh_items)
        page_seed = f"{selection_seed}:p{page}" if (selection_seed and page > 1) else selection_seed
        for item in _ordered_candidates(fresh_items, page_seed):
            if _visual_source_id(item.get('url')) in exclude_set:
                skipped_excluded += 1; continue
            if video:
                files=sorted((f for f in item.get("video_files",[]) if f.get("link")),key=lambda f:_aspect_rank(f,w,h))
                for f in files[:2]:
                    dest=_cache_path("pexels",str(item["id"]),"mp4")
                    if _download(f["link"],dest):
                        if _is_file_excluded(dest, exclude_set, has_sha):
                            skipped_excluded += 1; break
                        _probe(label,"ok"); return Asset(dest,"pexels",item.get("url",""),"Pexels License — free, including commercial use","video",q,int(f.get("width") or 0),int(f.get("height") or 0))
            else:
                src=item.get("src") or {}; url=src.get("large2x") or src.get("large") or src.get("original")
                dest=_cache_path("pexels",str(item["id"]),"jpg")
                if url and _download(url,dest):
                    if _is_file_excluded(dest, exclude_set, has_sha):
                        skipped_excluded += 1; continue
                    _probe(label,"ok"); return Asset(dest,"pexels",item.get("url",""),"Pexels License — free, including commercial use","image",q,int(item.get("width") or 0),int(item.get("height") or 0))
        if len(items) < _STOCK_PER_PAGE:
            break
    if total_seen:
        if skipped_excluded >= total_seen:
            _probe(label,f"{total_seen} results, all excluded")
        else:
            _probe(label,f"{total_seen} results, none downloadable")
    return None

def _pixabay(q,video,w,h, *, exclude_sources=(), selection_seed=''):
    label=f"Pixabay {'video' if video else 'photo'}"
    if not CONFIG.pixabay_api_key:
        _probe(label,"no API key"); return None
    orient="horizontal" if w>h else "vertical"; base="https://pixabay.com/api/videos/" if video else "https://pixabay.com/api/"
    exclude_set=set(exclude_sources or ())
    has_sha=any(str(x).startswith('sha256:') for x in exclude_set)
    seen_ids: set[str] = set()
    total_seen=0; skipped_excluded=0
    for page in range(1, _STOCK_MAX_PAGES + 1):
        params={"key":CONFIG.pixabay_api_key,"q":q,"per_page":_STOCK_PER_PAGE,"safesearch":"true","orientation":orient}
        if not video:params["image_type"]="photo"
        if page > 1:
            params["page"]=page
        r=_http_get(base,params=params)
        if not r:
            if page == 1:
                _probe(label,_req_fail()); return None
            break
        hits=r.json().get("hits",[])
        if not hits:
            if page == 1:
                _probe(label,"0 results")
            break
        fresh_hits=[]
        for hit in hits:
            ident=str(hit.get("id") or hit.get("pageURL") or "")
            if ident and ident in seen_ids:
                continue
            if ident:
                seen_ids.add(ident)
            fresh_hits.append(hit)
        if not fresh_hits:
            break
        total_seen += len(fresh_hits)
        page_seed = f"{selection_seed}:p{page}" if (selection_seed and page > 1) else selection_seed
        for hit in _ordered_candidates(fresh_hits, page_seed):
            if _visual_source_id(hit.get('pageURL')) in exclude_set:
                skipped_excluded += 1; continue
            if video:
                choices=sorted((hit.get("videos") or {}).values(),key=lambda f:_aspect_rank(f,w,h)); selected=next((x for x in choices if x.get("url")),{})
                url=selected.get("url"); ext="mp4"; sw,sh=selected.get("width",0),selected.get("height",0)
            else:url=hit.get("largeImageURL") or hit.get("webformatURL"); ext="jpg"; sw,sh=hit.get("imageWidth",0),hit.get("imageHeight",0)
            if not url:continue
            dest=_cache_path("pixabay",str(hit["id"]),ext)
            if _download(url,dest):
                if _is_file_excluded(dest, exclude_set, has_sha):
                    skipped_excluded += 1; continue
                _probe(label,"ok"); return Asset(dest,"pixabay",hit.get("pageURL",""),"Pixabay Content License — free; check depicted people/trademarks","video" if video else "image",q,int(sw or 0),int(sh or 0))
        if len(hits) < _STOCK_PER_PAGE:
            break
    if total_seen:
        if skipped_excluded >= total_seen:
            _probe(label,f"{total_seen} results, all excluded")
        else:
            _probe(label,f"{total_seen} results, none downloadable")
    return None

def _openverse(q,video,w,h, *, exclude_sources=(), selection_seed=''):
    label=f"Openverse {'video' if video else 'photo'}"
    endpoint='videos' if video else 'images'
    r=_http_get(f"https://api.openverse.org/v1/{endpoint}/",params={'q':q,'page_size':24,'license_type':'commercial'})
    if not r: _probe(label,_req_fail()); return None
    raw_results=r.json().get('results',[])
    if not raw_results: _probe(label,"0 results")
    results=_order_by_aspect_then_seed(
        raw_results, w, h, selection_seed,
        dims_fn=lambda x: x,
        key_fn=lambda x: x.get('id') or x.get('foreign_landing_url') or x.get('url') or '',
    )
    exclude_set=set(exclude_sources or ())
    has_sha=any(str(x).startswith('sha256:') for x in exclude_set)
    bad_lic=bad_ext=bad_dl=skipped_excluded=0
    for item in results:
        url=item.get('url'); mime=item.get('mimetype') or ''; lic=str(item.get('license') or '').lower().replace('_','-')
        origin=item.get('foreign_landing_url') or url
        if _visual_source_id(origin) in exclude_set or _visual_source_id(url) in exclude_set:
            skipped_excluded+=1; continue
        if not url or lic not in {'cc0','pdm','by','cc-zero','public-domain'}:
            bad_lic+=1; continue
        if video and item.get('duration') is not None and float(item.get('duration') or 0)<3:continue
        if video: ext='mp4' if ('mp4' in mime or url.lower().split('?')[0].endswith('.mp4')) else Path(urlparse(url).path).suffix.lstrip('.')
        else: ext=Path(urlparse(url).path).suffix.lstrip('.') or mimetypes.guess_extension(mime or 'image/jpeg').lstrip('.')
        if ext.lower() not in ({'mp4','webm','ogv','mov'} if video else {'jpg','jpeg','png','webp'}):
            bad_ext+=1; continue
        dest=_cache_path('openverse',item.get('id') or url,ext)
        if _download(url,dest):
            if _is_file_excluded(dest, exclude_set, has_sha):
                skipped_excluded+=1; continue
            creator=item.get('creator') or 'creator not listed'
            note=f"Openverse — CC {item.get('license')} {item.get('license_version') or ''}; creator: {creator}; {item.get('attribution') or ''}; verify landing page"
            _probe(label,"ok")
            return Asset(dest,'openverse',origin,note,'video' if video else 'image',q,int(item.get('width') or 0),int(item.get('height') or 0))
        bad_dl+=1
    if results:
        if skipped_excluded and (bad_lic + bad_ext + bad_dl) == 0:
            _probe(label,f"{len(results)} results, all excluded")
        else:
            _probe(label,f"{len(results)} results, 0 usable (licence={bad_lic}, format={bad_ext}, excluded={skipped_excluded}, download={bad_dl}{_dl_note(bad_dl)})")
    return None

def _wikimedia(q,video,w,h, *, exclude_sources=(), selection_seed=''):
    label=f"Wikimedia {'video' if video else 'photo'}"
    typ='video' if video else 'bitmap'
    params={'action':'query','format':'json','generator':'search','gsrsearch':f'filetype:{typ} {q}','gsrnamespace':6,'gsrlimit':20,'prop':'imageinfo','iiprop':'url|mime|size|extmetadata','iiurlwidth':1920}
    # Commons can answer HTTP 200 with an error body (e.g.
    # cirrussearch-too-busy-error) — that is NOT "0 results". One retry for
    # transient ones, then name the error in the probe.
    payload = None
    for attempt in (1, 2):
        r=_http_get('https://commons.wikimedia.org/w/api.php',params=params,headers={'User-Agent':_UA_API})
        if not r: _probe(label,_req_fail()); return None
        try: payload = r.json() or {}
        except Exception as exc:
            _probe(label,f"api error: non-JSON response ({' '.join(str(exc).split())[:120]})"); return None
        err = payload.get('error')
        if not err: break
        code = str(err.get('code') or 'unknown')
        if attempt == 1 and ('too-busy' in code or 'ratelimit' in code or 'timeout' in code):
            time.sleep(2.0); continue
        _probe(label,f"api error: {code}"); return None
    raw_pages=list(((payload.get('query') or {}).get('pages') or {}).values())
    if not raw_pages: _probe(label,"0 results")
    pages=_order_by_aspect_then_seed(
        raw_pages, w, h, selection_seed,
        dims_fn=lambda p: (p.get('imageinfo') or [{}])[0],
        key_fn=lambda p: p.get('pageid') or p.get('title') or '',
    )
    exclude_set=set(exclude_sources or ())
    has_sha=any(str(x).startswith('sha256:') for x in exclude_set)
    bad_media=bad_ext=bad_lic=bad_dl=skipped_excluded=0
    for page in pages:
        info=(page.get('imageinfo') or [{}])[0]; mime=info.get('mime') or ''
        desc_url=info.get('descriptionurl','')
        if desc_url and _visual_source_id(desc_url) in exclude_set:
            skipped_excluded+=1; continue
        if (video and not mime.startswith('video/')) or (not video and not mime.startswith('image/')):
            bad_media+=1; continue
        meta=info.get('extmetadata') or {}; lic=(meta.get('LicenseShortName') or {}).get('value','see Commons page')
        if not licence_ok_for_monetized_use(lic):
            bad_lic+=1; continue
        # Photos: Commons has already rendered a 1920px JPEG for the file
        # (iiurlwidth above) — download THAT. Originals are frequently 100+ MB
        # TIFFs that bust the size cap or the 30s timeout; the only candidate
        # for one scene died exactly there. Videos have no usable thumbnail —
        # their thumburl is a still frame — so they keep the source file.
        src=info.get('url') if video else (info.get('thumburl') or info.get('url'))
        if src and _visual_source_id(src) in exclude_set:
            skipped_excluded+=1; continue
        ext=Path(urlparse(src or '').path).suffix.lstrip('.') or ('webm' if video else 'jpg')
        if not src or ext.lower() not in ({'mp4','webm','ogv','ogg','mov'} if video else {'jpg','jpeg','png','webp','tif','tiff'}):
            bad_ext+=1; continue
        dest=_cache_path('wikimedia',page.get('title',src),ext)
        if _download(src,dest):
            if _is_file_excluded(dest, exclude_set, has_sha):
                skipped_excluded+=1; continue
            creator=(meta.get('Artist') or {}).get('value','creator not listed')
            note=f'Wikimedia Commons — {lic}; creator: {creator}; attribution required, verify file page'
            _probe(label,"ok")
            return Asset(dest,'wikimedia',desc_url,note,'video' if video else 'image',q,int(info.get('width') or 0),int(info.get('height') or 0))
        bad_dl+=1
    if pages:
        if skipped_excluded and (bad_media + bad_ext + bad_lic + bad_dl) == 0:
            _probe(label,f"{len(pages)} results, all excluded")
        else:
            _probe(label,f"{len(pages)} results, 0 usable (media={bad_media}, format={bad_ext}, licence={bad_lic}, excluded={skipped_excluded}, download={bad_dl}{_dl_note(bad_dl)})")
    return None

def _internet_archive(q,video,w,h, *, exclude_sources=(), selection_seed=''):
    """Internet Archive: use only items with explicit CC or public-domain rights."""
    label=f"Internet Archive {'video' if video else 'photo'}"
    media='movies' if video else 'image'
    r=_http_get('https://archive.org/advancedsearch.php',params={
        'q':f'mediatype:{media} AND ({q})','fl[]':['identifier','title','licenseurl'],
        'rows':16,'page':1,'output':'json'})
    if not r: _probe(label,_req_fail()); return None
    raw_docs=(r.json().get('response') or {}).get('docs',[])
    if not raw_docs: _probe(label,"0 results")
    docs=_ordered_candidates(raw_docs, selection_seed, key_fn=lambda d: d.get('identifier') or '')
    exclude_set=set(exclude_sources or ())
    has_sha=any(str(x).startswith('sha256:') for x in exclude_set)
    bad_lic=bad_files=bad_dl=skipped_excluded=0
    for doc in docs:
        ident=doc.get('identifier')
        if not ident:continue
        origin=f'https://archive.org/details/{ident}'
        if _visual_source_id(origin) in exclude_set:
            skipped_excluded+=1; continue
        m=_http_get('https://archive.org/metadata/'+quote(str(ident),safe=''))
        if not m:continue
        metadata=m.json().get('metadata') or {}; lic=doc.get('licenseurl') or metadata.get('licenseurl') or ''
        lic=str(lic).lower()
        if any(x in lic for x in ('-nc','/by-sa/','-nd','noncommercial')) \
           or not any(x in lic for x in ('creativecommons.org/licenses/by/','creativecommons.org/publicdomain/','creativecommons.org/zero/')):
            bad_lic+=1; continue  # never assume that an Archive item is reusable
        files=m.json().get('files') or []
        if video:
            choices=[f for f in files if 'mpeg4' in str(f.get('format','')).lower() and str(f.get('name','')).lower().endswith('.mp4')]
        else:
            choices=[f for f in files if 'jpeg' in str(f.get('format','')).lower() and str(f.get('name','')).lower().endswith(('.jpg','.jpeg'))]
        choices=[f for f in choices if int(f.get('size') or 0)<=120*1024*1024]
        if not choices:
            bad_files+=1; continue
        choices.sort(key=lambda f:(abs(int(f.get('width') or 0)/max(1,int(f.get('height') or 1))-w/max(1,h)), -int(f.get('size') or 0)))
        file=choices[0]; name=str(file.get('name','')); ident_url=quote(str(ident),safe=''); name_url=quote(name,safe='/')
        url=f'https://archive.org/download/{ident_url}/{name_url}'
        ext=Path(name).suffix.lstrip('.').lower() or ('mp4' if video else 'jpg'); dest=_cache_path('internetarchive',f'{ident}:{name}',ext)
        if _download(url,dest):
            if _is_file_excluded(dest, exclude_set, has_sha):
                skipped_excluded+=1; continue
            kind='video' if video else 'image'; creator=metadata.get('creator','creator not listed')
            _probe(label,"ok")
            return Asset(dest,'internetarchive',origin,f'Internet Archive — explicit license {lic}; creator: {creator}; verify item metadata',kind,q,int(file.get('width') or 0),int(file.get('height') or 0))
        bad_dl+=1
    if docs:
        if skipped_excluded and (bad_lic + bad_files + bad_dl) == 0:
            _probe(label,f"{len(docs)} results, all excluded")
        else:
            _probe(label,f"{len(docs)} results, 0 usable (licence={bad_lic}, no-file={bad_files}, excluded={skipped_excluded}, download={bad_dl}{_dl_note(bad_dl)})")
    return None

def _nasa(q,video,w,h, *, exclude_sources=(), selection_seed=''):
    label=f"NASA {'video' if video else 'photo'}"
    media="video" if video else "image"; r=_http_get("https://images-api.nasa.gov/search",params={"q":q,"media_type":media})
    if not r: _probe(label,_req_fail()); return None
    raw_items=((r.json().get("collection") or {}).get("items") or [])[:20]
    if not raw_items: _probe(label,"0 results")
    items=_ordered_candidates(
        raw_items, selection_seed,
        key_fn=lambda it: ((it.get("data") or [{}])[0].get("nasa_id") or it.get("href") or ""),
    )
    exclude_set=set(exclude_sources or ())
    has_sha=any(str(x).startswith('sha256:') for x in exclude_set)
    bad_url=bad_dl=skipped_excluded=0
    for item in items:
        origin=item.get("href","")
        if origin and _visual_source_id(origin) in exclude_set:
            skipped_excluded+=1; continue
        data=(item.get("data") or [{}])[0]
        if video:
            m=_http_get(origin)
            if not m: bad_url+=1; continue
            urls=m.json() if "json" in m.headers.get("content-type","") else []
            url=next((u for u in urls if str(u).lower().endswith(".mp4")),None)
        else:
            url=next((x.get("href") for x in (item.get("links") or []) if x.get("render")=="image"),None)
        if not url:
            bad_url+=1; continue
        if _visual_source_id(url) in exclude_set:
            skipped_excluded+=1; continue
        ext="mp4" if video else (Path(urlparse(url).path).suffix.lstrip(".") or "jpg"); dest=_cache_path("nasa",data.get("nasa_id",url),ext)
        if _download(url,dest):
            if _is_file_excluded(dest, exclude_set, has_sha):
                skipped_excluded+=1; continue
            _probe(label,"ok")
            return Asset(dest,"nasa",origin,"NASA media — public domain; credit NASA and check for third-party material","video" if video else "image",q,int(data.get("width") or 0),int(data.get("height") or 0))
        bad_dl+=1
    if items:
        if skipped_excluded and (bad_url + bad_dl) == 0:
            _probe(label,f"{len(items)} results, all excluded")
        else:
            _probe(label,f"{len(items)} results, 0 usable (no-media={bad_url}, excluded={skipped_excluded}, download={bad_dl}{_dl_note(bad_dl)})")
    return None

def _title_card(query,scene_no,out_dir,title=""):
    from .textplates import render_text_plate
    out_dir.mkdir(parents=True,exist_ok=True); dest=out_dir/f"card_{scene_no:02d}_{_slugify(query)[:24]}.png"
    palette=[(22,33,62),(15,52,96),(83,52,131),(27,67,50),(61,43,31)]; color=palette[scene_no%len(palette)]
    try:render_text_plate(dest,title=title or query,subtitle=f"Scene {scene_no//10}",bg_color=color,title_size=42)
    except Exception:
        from PIL import Image
        Image.new("RGB",(CONFIG.width,CONFIG.height),color).save(dest)
    return Asset(dest,"generated","n/a (generated placeholder)","generated","image",query,CONFIG.width,CONFIG.height)

def fetch_scene_assets(
    query,
    scene_no,
    out_dir,
    count=None,
    target_width=None,
    target_height=None,
    allow_generated=False,
    *,
    exclude_sources=(),
    selection_seed="",
):
    """Free platform search, globally video-first then photo; never fabricates a source.

    When `exclude_sources` / `selection_seed` are given, providers skip recently
    used source IDs (`url:<sha256>` / `sha256:<hex>`) and deterministically vary
    pick order so channels repeating a curated query pool don't recycle the same
    clip or photo on consecutive videos. If every provider returns only excluded
    hits, one repeat fallback is allowed so a tiny query pool never halts render.
    """
    count=count or CONFIG.clips_per_scene; w=target_width or CONFIG.width; h=target_height or CONFIG.height
    out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True); q=query.strip() or "cinematic documentary"
    videos=[("Pexels video",_pexels,True),("Pixabay video",_pixabay,True)]
    photos=[("Pexels photo",_pexels,False),("Pixabay photo",_pixabay,False)]
    if CONFIG.enable_keyless_sources:
        # Openverse is photos-only here: its /v1/videos/ endpoint does not
        # exist (permanently 404, verified 2026-10-21), so keyless video is
        # Wikimedia / Internet Archive / NASA only.
        videos += [("Wikimedia video",_wikimedia,True),("Internet Archive video",_internet_archive,True),("NASA video",_nasa,True)]
        photos += [("Openverse photo",_openverse,False),("Wikimedia photo",_wikimedia,False),("Internet Archive photo",_internet_archive,False),("NASA photo",_nasa,False)]
    providers=videos+photos
    active_exclude: set[str] = {str(x) for x in (exclude_sources or ()) if x}
    assets=[]; attempts=[]
    for i in range(count):
        got=None; rejected=None; repeat_fallback=None; had_excluded_miss=False
        slot_seed = f"{selection_seed}:{i}" if (selection_seed and count > 1) else selection_seed
        for name,fn,is_video in providers:
            _PROBE.pop(name,None)  # never inherit a previous iteration's detail
            try:
                got=_call_provider(
                    fn, q, is_video, w, h,
                    exclude_sources=active_exclude,
                    selection_seed=slot_seed,
                )
            except Exception as exc:
                print(f"[assets] source {name} errored: {exc!r}", flush=True); got=None
                detail=f"error: {exc}"
            else:detail="ok" if got else (_PROBE.get(name) or "no match")
            if got:status="ok"
            elif detail=="no API key":status="skipped"
            elif detail.startswith("error:"):status="error"
            else:
                status="miss"
                if "excluded" in detail:
                    had_excluded_miss=True
            if not any(a["provider"]==name and a["status"]==status and a["detail"]==detail for a in attempts):
                attempts.append({"provider":name,"status":status,"detail":detail})
            print(f"[assets] scene {scene_no}: {name} → {status}" + (f" ({detail})" if status!="ok" else ""), flush=True)
            if got:
                mismatch=aspect_mismatch(got.width,got.height,w,h)
                if mismatch > ASPECT_TOLERANCE:
                    # Keep looking for a frame that fills the master; remember the
                    # best rejected candidate so a scene never fails over this.
                    print(f"[assets] scene {scene_no}: rejecting {got.source} {got.width}x{got.height} "
                          f"({mismatch:.0%} off the {w}x{h} target)", flush=True)
                    if rejected is None or mismatch < rejected[0]:rejected=(mismatch,got,name)
                    got=None; continue
                fps = asset_fingerprints(got) if active_exclude else set()
                if active_exclude and (fps & active_exclude):
                    if repeat_fallback is None:
                        repeat_fallback = got
                    print(f"[assets] scene {scene_no}: deferring repeated {got.source} asset", flush=True)
                    got=None; continue
                got.query=q; assets.append(got)
                if count > 1 or active_exclude:
                    active_exclude.update(fps or asset_fingerprints(got))
                print(f"[assets] scene {scene_no}: {got.kind} from {got.source} ({got.width}x{got.height})"); break
        if not got and repeat_fallback is not None:
            repeat_fallback.query=q; assets.append(repeat_fallback)
            print(f"[assets] scene {scene_no}: all fresh hits exhausted; reusing {repeat_fallback.source}", flush=True)
            continue
        if not got and active_exclude and had_excluded_miss and rejected is None:
            # Every result across providers was previously seen; allow one
            # seeded unexcluded pass so a tiny query pool never fails a render.
            for name,fn,is_video in providers:
                try:
                    cand=_call_provider(fn, q, is_video, w, h, selection_seed=slot_seed)
                except Exception:
                    cand=None
                if cand and aspect_mismatch(cand.width,cand.height,w,h) <= ASPECT_TOLERANCE:
                    got=cand; break
            if got:
                got.query=q; assets.append(got)
                print(f"[assets] scene {scene_no}: all fresh hits excluded; reusing {got.source} ({got.width}x{got.height})", flush=True)
                continue
        if not got and rejected is not None:
            _,fallback,_=rejected; rejected=None
            fallback.query=q; assets.append(fallback)
            print(f"[assets] scene {scene_no}: no aspect-compatible source; using "
                  f"{fallback.source} {fallback.width}x{fallback.height}", flush=True)
            continue
        if not got:
            if allow_generated:assets.append(_title_card(q,scene_no*10+i,out_dir,title=q))
            else:break
    _write_attempts(out_dir,scene_no,attempts)
    if assets:_write_credits(out_dir,assets)
    return assets


def _is_flat_white_image(path: Path, threshold: float = 0.40) -> bool:
    """Reject scanned white-paper documents/diagrams for full-bleed thumbnails."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            sample = im.convert("RGB").resize((64, 64))
            white = sum(1 for r, g, b in sample.getdata() if r > 235 and g > 235 and b > 235)
        return (white / 4096.0) > threshold
    except Exception:
        return False


def fetch_thumbnail_backdrop(
    queries,
    out_dir,
    *,
    target_width: int,
    target_height: int,
    exclude_sources=(),
    selection_seed: str = "",
    allow_keyless: bool = False,
) -> Asset | None:
    """Fetch a single fresh, orientation-matched stock photo strictly for thumbnails.

    Never returns an asset whose fingerprint appears in `exclude_sources` (returns
    `None` instead so the caller can rotate to an LRU curated plate). When neither
    Pexels nor Pixabay API key is configured, returns `None` immediately unless
    `allow_keyless=True`, keeping offline/CI runs fast and deterministic.
    """
    has_keyed = bool(CONFIG.pexels_api_key or CONFIG.pixabay_api_key)
    use_keyless = bool(allow_keyless and CONFIG.enable_keyless_sources)
    if not has_keyed and not use_keyless:
        return None

    seen_q: set[str] = set()
    clean_queries: list[str] = []
    for raw in queries or ():
        q = " ".join(str(raw or "").split()).strip()
        if q and q.lower() not in seen_q:
            seen_q.add(q.lower())
            clean_queries.append(q)
    if not clean_queries:
        return None

    if selection_seed and len(clean_queries) > 1:
        clean_queries = sorted(
            clean_queries,
            key=lambda q: hashlib.sha256(f"{selection_seed}:q:{q.lower()}".encode("utf-8")).digest(),
        )

    keyed_providers = []
    if CONFIG.pexels_api_key:
        keyed_providers.append(("Pexels photo", _pexels))
    if CONFIG.pixabay_api_key:
        keyed_providers.append(("Pixabay photo", _pixabay))
    if selection_seed and len(keyed_providers) > 1:
        flip = hashlib.sha256(f"{selection_seed}:provider".encode("utf-8")).digest()[0] % len(keyed_providers)
        keyed_providers = keyed_providers[flip:] + keyed_providers[:flip]

    providers = list(keyed_providers)
    if use_keyless:
        providers.extend([("Openverse photo", _openverse), ("Wikimedia photo", _wikimedia)])

    exclude_set: set[str] = {str(x) for x in (exclude_sources or ()) if x}
    for qi, q in enumerate(clean_queries):
        q_seed = f"{selection_seed}:thumb:{qi}" if selection_seed else ""
        for name, fn in providers:
            try:
                got = _call_provider(
                    fn, q, False, target_width, target_height,
                    exclude_sources=exclude_set,
                    selection_seed=q_seed,
                )
            except Exception as exc:
                print(f"[assets] thumbnail {name} errored for {q!r}: {exc!r}", flush=True)
                continue
            if not got:
                continue
            fps = asset_fingerprints(got)
            if fps & exclude_set:
                continue
            if got.width and got.height:
                if min(got.width, got.height) < 480:
                    exclude_set.update(fps); continue
                if aspect_mismatch(got.width, got.height, target_width, target_height) > ASPECT_TOLERANCE:
                    exclude_set.update(fps); continue
            if _is_flat_white_image(Path(got.path)):
                exclude_set.update(fps); continue
            got.query = q
            if out_dir is not None:
                out_path = Path(out_dir)
                out_path.mkdir(parents=True, exist_ok=True)
                _write_credits(out_path, [got])
            return got
    return None

def _write_attempts(out_dir,scene_no,attempts):
    """Persist per-provider attempt outcomes so a failed scene can explain itself."""
    path=Path(out_dir)/"sourcing-attempts.json"
    try:data=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except Exception:data={}
    data[str(scene_no)]=attempts
    try:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8")
    except Exception as exc:print(f"[assets] could not write attempts report: {exc!r}")

def attempts_summary(scene_no,assets_dir):
    """One-line digest of a failed scene's attempts for the error message (CI annotation)."""
    path=Path(assets_dir)/"sourcing-attempts.json"
    try:rows=json.loads(path.read_text(encoding="utf-8")).get(str(scene_no)) or []
    except Exception:return ""
    bits=[]
    for row in rows:
        if row.get("status")=="ok":continue
        detail=str(row.get("detail") or "")
        if detail in ("no match","ok"):detail=""
        bits.append(f"{row.get('provider')}={row.get('status')}" + (f": {detail}" if detail else ""))
    return (" | attempts: " + "; ".join(bits)) if bits else ""

def _write_credits(out_dir,assets):
    path=Path(out_dir)/"credits.json"
    try:existing=json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    except Exception:existing=[]
    known={(x.get("source"),x.get("origin_url"),x.get("query")) for x in existing}
    for a in assets:
        d=asdict(a); d["path"]=str(a.path); key=(d["source"],d["origin_url"],d["query"])
        if key not in known:existing.append(d); known.add(key)
    path.write_text(json.dumps(existing,indent=2,ensure_ascii=False),encoding="utf-8")
