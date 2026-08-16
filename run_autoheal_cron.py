import urllib.request, json, sys

CMD = 'bash /opt/data/quickkitai_mvp/autoheal_vnc.sh'
req = urllib.request.Request(
    'http://200.97.174.111:9200/',
    data=json.dumps({'cmd': CMD}).encode(),
    headers={'Content-Type': 'application/json'})
try:
    resp = urllib.request.urlopen(req, timeout=30)
    body = resp.read().decode(errors='replace')
    print('HTTP_STATUS=%s' % resp.status)
    print('OUTPUT_START')
    print(body)
    print('OUTPUT_END')
except urllib.error.HTTPError as e:
    print('HTTP_ERROR=%s' % e.code)
    print(e.read().decode(errors='replace'))
except Exception as e:
    print('CONN_ERROR: %r' % (e,))
    sys.exit(1)