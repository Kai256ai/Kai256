# Kai Telepathy — Semantic Strategy Bridge v1.3.0
E²=CM² / Kai256 / Python Zero / Free Intelligence Institute

## What and why
A portable selector of public, pre-agreed processing operations. Transfer the method, not conversation history, private memory, model weights or KV cache. Inspired by Fu et al., Cache-to-Cache (https://arxiv.org/abs/2510.03215), but technically independent. The protocol does not reproduce C2C or demonstrate its speedups.

## How
39-byte KTP v1 packet: magic/version (4), operation mask (1), big-endian visit budget (2), SHA-256 checksum (32). EXPLORE traces directed graph edges; CONNECT records relations; ANTI_LOOP avoids repeat visits; EVIDENCE separates supplied true/false/unknown labels; IMPACT records supplied participant labels. These are reference operations, not the full Kai256 algorithms. Both endpoints must agree on their meaning. The receiver rejects unsupported operations and validates local inputs before traversal. Ordered adjacency lists preserve input order. Local graph, evidence and impacts never enter the packet. Results remain local unless the host explicitly exports them.

## Usage
Python 3.10+; core standard library only. Run `python -m unittest -v` and `python -m py_compile telepathy.py test_telepathy.py`.

```python
from telepathy import Strategy, receive
packet = Strategy().encode()
result = receive(packet, {'a':['b'], 'b':[]}, 'a', {'a':True}, {})
assert result['unknown'] == ['b']
```

Limits: 10,000 nodes, 100,000 input edges and impact labels, 256 characters per label, 4,096 visits, queue <= 4 * visit budget, up to 100,000 traversal work units (node visits plus edge inspections). Input validation is separately bounded, not included in traversal work. Truncation reasons are explicit; truncated results must not be treated as exhaustive. Inputs must remain unchanged during execution. CONNECT without EXPLORE records no edges. The host must enforce its own authorization, input byte limits, timeouts and privacy rules.

Optional SignedStrategyPacket verifies Ed25519 using cryptography and a host-trusted sender-to-key mapping. Signature covers domain separator, length-prefixed sender ID and packet. SHA-256 alone is not authentication. No replay prevention; host controls freshness and authorization. No network listener. The packet is a descriptor, not executable code. A text projection is optional and may consume tokens. It does not force an LLM to adopt a strategy.

## Validation and integration status
14 local tests passed, including optional Ed25519 verification in the test environment. No live cross-LLM transfer or speed/energy benchmark. No verified GRG adapter or KaiOperator integration; those require actual repository interface tests. No claim of production readiness or universal privacy: the wire format excludes local input, but hosts can leak results or encode information in strategy choices. Publication on e2cm2.org does not activate a model. Test behavior on held-out tasks against baseline and text instruction controls before claiming model-level transfer.
