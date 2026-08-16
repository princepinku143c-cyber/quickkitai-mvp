import urllib.request, json

CMD = "ss -tlnp | grep -E ':5900|:6080|:6081|:8083|:8802'"
req = urllib.request.Request(
    'http://200.97.174.111:9200/',
    data=json.dumps({'cmd': CMD}).encode(),
    headers={'Content-Type': 'application/json'})
try:
    resp = urllib.request.urlopen(req, timeout=30)
    body = resp.read().decode(errors='replace')
    print('HTTP_STATUS=%s' % resp.status)
    print(body)
except Exception as e:
    print('CONN_ERROR: %r' % (e,))