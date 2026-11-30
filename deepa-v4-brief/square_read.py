import json,sys,urllib.request
tok=json.load(open('/home/jyot/.hermes/mcp-tokens/square.json'))['access_token']
U='https://mcp.squareup.com/mcp'
sid=None
def rpc(method,params,id=1):
    global sid
    h={'User-Agent':'hermes-mcp/1.0','Authorization':'Bearer '+tok,'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
    if sid:h['Mcp-Session-Id']=sid
    body={'jsonrpc':'2.0','method':method,'params':params}
    if id is not None: body['id']=id
    r=urllib.request.urlopen(urllib.request.Request(U,json.dumps(body).encode(),h),timeout=60)
    sid=r.headers.get('Mcp-Session-Id') or sid
    t=r.read().decode()
    if id is None: return None
    for line in t.splitlines():
        if line.startswith('data:'): return json.loads(line[5:])
    return json.loads(t) if t.strip() else None
rpc('initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'j','version':'1'}})
rpc('notifications/initialized',{},None)
def call(service,method,req={}):
    r=rpc('tools/call',{'name':'make_api_request_read','arguments':{'service':service,'method':method,'request':req}},2)
    return r
if __name__=='__main__':
    print(json.dumps(call(sys.argv[1],sys.argv[2],json.loads(sys.argv[3]) if len(sys.argv)>3 else {}))[:6000])
