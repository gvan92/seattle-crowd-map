"""Count people and vehicles on a few downtown Seattle street cameras.

Pictures are held in memory only for as long as it takes to count, then dropped.
Nothing is saved except numbers, and nobody is identified.

python3 count.py <weights.pth> <counts.csv> <end time, epoch seconds> [seconds between rounds] [command after each round]
"""
import csv, datetime, email.utils, io, os, shlex, subprocess, sys, time, urllib.request
import torch
from PIL import Image
from rfdetr import RFDETRMedium
from rfdetr.assets.coco_classes import COCO_CLASSES

CAMERAS = ['1_Stewart_NS', '3_Stewart_NS', '2_Pike_NS', '2_Pike_EW', '1_Union_NS', '3_Union_SWC', '5_Pike_NS',
           '5_Pine_NS', 'Alaskan_Union', '1_Yesler_EW', '3_Yesler_NS', '12_E_Madison_1']
URL = 'https://www.seattle.gov/trafficcams/images/%s.jpg'
WANTED = {'person': 'person', 'car': 'vehicle', 'bus': 'vehicle', 'truck': 'vehicle'}
SURE = .4          # how sure the detector must be
STALE = 900        # a picture older than this is not a live reading
REMEMBER = 4       # rounds; a "person" in exactly the same spot again is treated as a mannequin, poster or similar


def tiles(im):
    """The whole picture plus closer overlapping crops, so distant people are not lost."""
    w, h = im.size
    out = [(im, 0, 0)]
    if w >= 1200:
        for x in (0, w // 3, w - w // 2):
            for y in (0, h - int(h * .6)):
                out.append((im.crop((x, y, x + w // 2, y + int(h * .6))), x, y))
    else:
        for x in (0, w - int(w * .6)):
            out.append((im.crop((x, h // 4, x + int(w * .6), h)), x, h // 4))
    return out


def shared(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def area(a):
    return max(1, (a[2] - a[0]) * (a[3] - a[1]))


def detect(model, im):
    """Boxes of people and vehicles, each counted once even when several crops show it."""
    found = []
    for crop, x, y in tiles(im):
        d = model.predict(crop, threshold=SURE)
        for b, c, s in zip(d.xyxy, d.class_id, d.confidence):
            kind = WANTED.get(COCO_CLASSES[int(c)])
            if kind:
                found.append(([float(b[0]) + x, float(b[1]) + y, float(b[2]) + x, float(b[3]) + y], kind, float(s)))
    kept = []
    for f in sorted(found, key=lambda f: -f[2]):
        if all(k[1] != f[1] or shared(k[0], f[0]) / min(area(k[0]), area(f[0])) < .55 for k in kept):
            kept.append(f)
    return kept


def same(a, b):
    s = shared(a, b)
    return s / (area(a) + area(b) - s) > .7


last = {}          # when each camera's previous picture was made


def picture(name):
    """(image, status); the image is None unless the camera is giving a new, live picture."""
    try:
        q = urllib.request.Request(URL % name, headers={'User-Agent': 'public-feed-reader/1.0'})
        with urllib.request.urlopen(q, timeout=20) as r:
            made, data = r.headers.get('Last-Modified'), r.read()
        im = Image.open(io.BytesIO(data)).convert('RGB')
    except Exception:
        return None, 'failed'
    if im.size[0] < 400:
        return None, 'maintenance'
    if made and time.time() - email.utils.parsedate_to_datetime(made).timestamp() > STALE:
        return None, 'stale'
    if made and last.get(name) == made:
        return None, 'unchanged'
    last[name] = made
    return im, 'ok'


def main():
    weights, out, end = sys.argv[1], sys.argv[2], float(sys.argv[3])
    gap = int(sys.argv[4]) if len(sys.argv) > 4 else 300
    after = sys.argv[5] if len(sys.argv) > 5 else None
    torch.set_num_threads(os.cpu_count() or 2)
    model = RFDETRMedium(pretrain_weights=weights)
    seen = {c: [] for c in CAMERAS}
    while time.time() < end:
        began, rows = time.time(), []
        for c in CAMERAS:
            im, status = picture(c)
            if im is None:
                rows.append([int(began), c, status, '', '', ''])
                continue
            boxes = detect(model, im)
            people = [b for b, k, _ in boxes if k == 'person']
            still = sum(any(same(p, q) for past in seen[c] for q in past) for p in people)
            seen[c] = (seen[c] + [people])[-REMEMBER:]
            rows.append([int(began), c, 'ok', len(people) - still, still, sum(k == 'vehicle' for _, k, _ in boxes)])
        new = not os.path.exists(out)
        with open(out, 'a', newline='') as f:
            w = csv.writer(f)
            if new:
                w.writerow(['time', 'camera', 'status', 'people', 'still', 'vehicles'])
            w.writerows(rows)
        ok = [r for r in rows if r[2] == 'ok']
        print(datetime.datetime.fromtimestamp(began, datetime.timezone.utc).strftime('%H:%M'), len(ok), 'cameras,',
              sum(r[3] for r in ok), 'people,', sum(r[4] for r in ok), 'still,', sum(r[5] for r in ok), 'vehicles,',
              round(time.time() - began), 's', flush=True)
        if after:
            subprocess.run(shlex.split(after), check=False)
        time.sleep(max(0, min(began + gap, end) - time.time()))


if __name__ == '__main__':
    main()
