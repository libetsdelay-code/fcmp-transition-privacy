import json, urllib.request, time, csv, sys

BASE = 'http://127.0.0.1:28081'

def post_json(method, params=None, timeout=60):
    p = {'jsonrpc': '2.0', 'id': '0', 'method': method}
    if params:
        p['params'] = params
    req = urllib.request.Request(BASE + '/json_rpc', data=json.dumps(p).encode(),
                                 headers={'Content-Type': 'application/json'})
    last = None
    for attempt in range(3):
        try:
            resp = json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode())
            if 'result' in resp:
                return resp
            last = resp
        except Exception as e:
            last = e
        if attempt == 2:
            raise RuntimeError(f'RPC {method} failed: {last}')
        time.sleep(1 + attempt)

def post_rest(path, payload, timeout=120):
    req = urllib.request.Request(BASE + path, data=json.dumps(payload).encode(),
                                 headers={'Content-Type': 'application/json'})
    last = None
    for attempt in range(3):
        try:
            resp = json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode())
            if resp.get('status') == 'OK' or 'txs_as_json' in resp:
                return resp
            last = resp
        except Exception as e:
            last = e
        if attempt == 2:
            raise RuntimeError(f'REST {path} failed: {last}')
        time.sleep(1 + attempt)

START = int(sys.argv[1]) if len(sys.argv) > 1 else 3105500
END = int(sys.argv[2]) if len(sys.argv) > 2 else 3107000
OUT = sys.argv[3] if len(sys.argv) > 3 else '/home/ollama/fcmp/g_dist_large.csv'

# headers for timestamps / tx counts
headers = {}
for a in range(START, END + 1, 1000):
    b = min(a + 999, END)
    r = post_json('get_block_headers_range', {'start_height': a, 'end_height': b})['result']['headers']
    for h in r:
        headers[int(h['height'])] = h
print('headers', len(headers), 'tx blocks', sum(1 for h in headers.values() if h.get('num_txes', 0) > 0),
      'total tx', sum(h.get('num_txes', 0) for h in headers.values()), flush=True)

# collect tx hashes with their block height/timestamp
items = []  # (height, ts, hash)
for idx, height in enumerate(range(START, END + 1)):
    h = headers.get(height)
    if not h or h.get('num_txes', 0) == 0:
        continue
    blk = post_json('get_block', {'height': height})['result']
    ts = int(h.get('timestamp', blk.get('block_header', {}).get('timestamp', 0)))
    for txh in blk.get('tx_hashes', []):
        items.append((height, ts, txh))
    if idx % 200 == 0:
        print('block', height, 'items', len(items), flush=True)
print('collected hashes', len(items), flush=True)

rows = []
batch_size = 100
for i in range(0, len(items), batch_size):
    batch = items[i:i + batch_size]
    hashes = [x[2] for x in batch]
    rr = post_rest('/get_transactions', {'txs_hashes': hashes, 'decode_as_json': True})
    jslist = rr.get('txs_as_json', [])
    if len(jslist) != len(batch):
        print('WARN length mismatch', i, len(jslist), len(batch), flush=True)
    for (T, ts, txh), js in zip(batch, jslist):
        try:
            obj = json.loads(js)
        except Exception:
            continue
        pr = obj.get('rctsig_prunable') or {}
        if 'reference_block' not in pr:
            continue
        R = int(pr['reference_block'])
        rows.append({
            'tx_hash': txh,
            'T': T,
            'block_ts': ts,
            'R': R,
            'G': T - R,
            'layers': int(pr.get('n_tree_layers', -1)),
            'nin': len(obj.get('vin', [])),
            'nout': len(obj.get('vout', [])),
            'fee': int((obj.get('rct_signatures') or {}).get('txnFee', 0)),
            'extra_len': len(obj.get('extra', [])),
            'unlock_time': int(obj.get('unlock_time', 0)),
        })
    if i % 5000 == 0:
        print('tx', i, 'fcmp rows', len(rows), flush=True)

with open(OUT, 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=['tx_hash','T','block_ts','R','G','layers','nin','nout','fee','extra_len','unlock_time'])
    w.writeheader()
    w.writerows(rows)
print('wrote', OUT, 'rows', len(rows), flush=True)
