import logging,dns.message,dns.query
from dnslib import DNSRecord,RR,QTYPE,A
from dnslib.server import BaseResolver,DNSServer
from config import DNS_HOST,DNS_PORT,DNS_UPSTREAMS
from core import init_db,domains,log_query
logging.basicConfig(filename='logs/dns.log',level=logging.INFO,format='%(asctime)s %(message)s')
class Resolver(BaseResolver):
 def resolve(self,req,handler):
  name=str(req.q.qname).rstrip('.').lower(); typ=QTYPE.get(req.q.qtype,'UNKNOWN'); client=handler.client_address[0] if handler.client_address else 'unknown'
  match=next((x for x in domains() if x['enabled'] and x['domain']==name),None)
  if match and typ=='A':
   reply=req.reply(); reply.add_answer(RR(name,QTYPE.A,rdata=A(match['redirect_ip']),ttl=60)); log_query(client,name,typ,'custom',match['redirect_ip']); return reply
  if match and typ=='AAAA':
   reply=req.reply(); log_query(client,name,typ,'custom','NODATA: IPv4 rule'); return reply
  error='upstream unavailable'
  for upstream in DNS_UPSTREAMS:
   try:
    response=dns.query.udp(dns.message.make_query(name,typ),upstream,timeout=3); raw=response.to_wire(); parsed=DNSRecord.parse(raw)
    answer=', '.join(str(x.rdata) for x in parsed.rr) or 'NOANSWER'; log_query(client,name,typ,'cloudflare',answer); return parsed
   except Exception as exc: error=str(exc)
  log_query(client,name,typ,'error',error); reply=req.reply(); reply.header.rcode=2; return reply
if __name__=='__main__':
 init_db(); logging.info('Test DNS listening on %s:%s UDP',DNS_HOST,DNS_PORT)
 DNSServer(Resolver(),port=DNS_PORT,address=DNS_HOST,tcp=False).start()
