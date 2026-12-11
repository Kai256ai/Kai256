"""Kai Telepathy 1.3: portable public strategy, local execution only."""
from dataclasses import dataclass
from collections import deque
import hashlib, hmac, struct
from types import MappingProxyType

__version__ = '1.3.0'
OPS = ('EXPLORE','CONNECT','ANTI_LOOP','EVIDENCE','IMPACT')
OP_BITS = MappingProxyType({op: 1 << i for i, op in enumerate(OPS)})
ALL_OPS_MASK = 31
MAGIC = b'KTP\x01'
WIRE_SIZE = 39
class TelepathyError(ValueError): pass

def integer(v, lo, hi):
    if type(v) is not int or not lo <= v <= hi: raise TelepathyError('integer bounds')

def label(v):
    if type(v) is not str or not 1 <= len(v) <= 256: raise TelepathyError('invalid label')

@dataclass(frozen=True)
class Strategy:
    mask: int = 31
    budget: int = 64
    def __post_init__(self):
        integer(self.mask,1,31); integer(self.budget,1,4096)
    def encode(self):
        body = MAGIC + struct.pack('>BH',self.mask,self.budget)
        return body + hashlib.sha256(body).digest()
    @classmethod
    def decode(cls, packet):
        if type(packet) is not bytes or len(packet)!=39 or packet[:4]!=MAGIC: raise TelepathyError('format')
        if not hmac.compare_digest(hashlib.sha256(packet[:7]).digest(),packet[7:]): raise TelepathyError('checksum')
        return cls(*struct.unpack('>BH',packet[4:7]))
    def negotiate(self,supported):
        integer(supported,0,31)
        if (self.mask & supported)!=self.mask: raise TelepathyError('unsupported: '+','.join(op for op in OPS if self.enabled(op) and not supported & OP_BITS[op]))
        return self
    def enabled(self,op):
        if op not in OP_BITS: raise TelepathyError('unknown operation')
        return bool(self.mask & OP_BITS[op])
    def describe(self):
        return dict(mask=self.mask,budget=self.budget,operations=[op for op in OPS if self.enabled(op)],wire_size=39)
    def to_prompt(self):
        rules = dict(EXPLORE='Trace directed dependencies.',CONNECT='Record observed relations; do not infer causation.',ANTI_LOOP='Avoid duplicate visits within the same unchanged task.',EVIDENCE='Distinguish supported, refuted and unknown claims.',IMPACT='Record participant impacts without inventing them.')
        return 'Optional public strategy; subject to host authorization. Visit budget: '+str(self.budget)+'\n'+'\n'.join(op+': '+rules[op] for op in OPS if self.enabled(op))

@dataclass(frozen=True)
class SignedStrategyPacket:
    sender_id: str
    packet_bytes: bytes
    signature: bytes
    def verify(self, trusted_keys):
        # Host supplies trusted sender-to-key mapping; no key from packet.
        label(self.sender_id)
        strategy=Strategy.decode(self.packet_bytes)
        if type(self.signature) is not bytes or len(self.signature)!=64: raise TelepathyError('signature format')
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            key=trusted_keys[self.sender_id]
            Ed25519PublicKey.from_public_bytes(key).verify(self.signature,self.signing_bytes())
        except Exception as exc: raise TelepathyError('signature verification unavailable or failed') from exc
        return strategy
    def signing_bytes(self):
        label(self.sender_id)
        identity=self.sender_id.encode('utf-8')
        return b'KTP-SIGN-v1\x00'+struct.pack('>H',len(identity))+identity+self.packet_bytes

def analyze(strategy,graph,start,evidence,impacts,*,supported=31,max_edges=100000,max_work=100000):
    if type(strategy) is not Strategy: raise TelepathyError('strategy type')
    strategy.negotiate(supported)
    integer(max_edges,1,100000); integer(max_work,1,100000)
    if any(type(x) is not dict for x in (graph,evidence,impacts)): raise TelepathyError('plain dictionaries required')
    if not 1<=len(graph)<=10000 or len(evidence)>len(graph) or len(impacts)>len(graph): raise TelepathyError('input size')
    label(start)
    if start not in graph: raise TelepathyError('unknown start')
    edges=0; labels=0
    for node,neighbors in graph.items():
        label(node)
        if type(neighbors) not in (list,tuple): raise TelepathyError('ordered neighbors required')
        edges+=len(neighbors)
        if edges>max_edges: raise TelepathyError('edge limit')
        for nxt in neighbors:
            label(nxt)
            if nxt not in graph: raise TelepathyError('dangling edge')
    for node,value in evidence.items():
        label(node)
        if node not in graph or (value is not None and type(value) is not bool): raise TelepathyError('evidence')
    for node,values in impacts.items():
        label(node)
        if node not in graph or type(values) not in (list,tuple): raise TelepathyError('impacts')
        labels+=len(values)
        if labels>100000: raise TelepathyError('impact limit')
        for value in values: label(value)
    q=deque([start]); seen={start}; visited=[]; links=[]; unknown=[]; rejected=[]; affected={}; work=0; peak=1; reasons=set()
    while q and len(visited)<strategy.budget and work<max_work:
        node=q.popleft(); visited.append(node); work+=1
        if strategy.enabled('EVIDENCE'):
            value=evidence.get(node)
            if value is None: unknown.append(node)
            elif value is False: rejected.append(node)
        if strategy.enabled('IMPACT'): affected[node]=tuple(impacts.get(node,()))
        if strategy.enabled('EXPLORE'):
            for nxt in graph[node]:
                if work>=max_work: reasons.add('work_budget'); break
                work+=1
                if strategy.enabled('CONNECT'): links.append((node,nxt))
                if strategy.enabled('ANTI_LOOP') and nxt in seen: continue
                if len(q)>=strategy.budget*4: reasons.add('queue_limit'); continue
                seen.add(nxt); q.append(nxt); peak=max(peak,len(q))
    if q: reasons.add('visit_budget' if len(visited)>=strategy.budget else 'work_budget')
    return dict(strategy=strategy.describe(),visited=visited,links=links,unknown=unknown,rejected=rejected,impacts=affected,truncated=bool(reasons),reasons=sorted(reasons),queue_peak=peak,work=work,validated_edges=edges)

def receive(packet,graph,start,evidence,impacts,*,supported=31,**limits):
    return analyze(Strategy.decode(packet),graph,start,evidence,impacts,supported=supported,**limits)
