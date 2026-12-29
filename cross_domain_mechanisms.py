#!/usr/bin/env python3
"""KAI256 CDMR: conservative cross-domain mathematical structure comparison.
Python 3.10+, standard library only. No eval/exec, network, or writes.
A formal match is not proof of causal or real-world equivalence.
"""
from __future__ import annotations
import ast, hashlib, json, math
from itertools import permutations
from dataclasses import asdict, dataclass
from enum import Enum
from typing import Mapping, Sequence

__version__ = "0.1.0"
REPORT_SCHEMA = "kai256.cdmr.report.v1"

class ComparisonStatus(str, Enum):
    EQUIVALENT = "EQUIVALENT_STRUCTURE_AND_PROBES"
    STRUCTURAL_MISMATCH = "STRUCTURAL_MISMATCH"
    STRUCTURAL_MATCH_CONTRACT_UNRESOLVED = "STRUCTURAL_MATCH_CONTRACT_UNRESOLVED"
    PROBE_MISMATCH = "STRUCTURAL_MATCH_PROBE_MISMATCH"
    INCOMPATIBLE_CONTRACT = "INCOMPATIBLE_CONTRACT"
    INSUFFICIENT_MAPPING = "INSUFFICIENT_MAPPING"
    INCOMPLETE_BUDGET = "INCOMPLETE_BUDGET"
    INVALID_MODEL = "INVALID_MODEL"

class EpistemicStatus(str, Enum):
    FORMAL_RESULT = "FORMAL_RESULT"
    UNKNOWN = "UNKNOWN"

_FUNCS = {"abs": abs, "cos": math.cos, "exp": math.exp, "log": math.log,
          "sin": math.sin, "sqrt": math.sqrt, "tan": math.tan}
_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)
_UNARY = (ast.UAdd, ast.USub)

def _text(name, value, limit=256):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} must be a non-empty string <= {limit} chars")
    return value.strip()

def _strings(name, values):
    if isinstance(values, (str, bytes)): raise TypeError(f"{name} must be a sequence")
    result = tuple(_text(name, x, 1024) for x in values)
    if len(set(result)) != len(result): raise ValueError(f"{name} must be unique")
    return result

@dataclass(frozen=True)
class DomainVariable:
    name: str
    value_kind: str
    unit: str
    semantic_note: str = ""
    def __post_init__(self):
        _text("variable.name", self.name)
        if not self.name.isidentifier() or self.name in _FUNCS:
            raise ValueError("variable.name must be a non-reserved identifier")
        _text("value_kind", self.value_kind); _text("unit", self.unit)
        if not isinstance(self.semantic_note, str) or len(self.semantic_note) > 1024:
            raise ValueError("semantic_note must be a string <= 1024 chars")

@dataclass(frozen=True)
class MathematicalModel:
    model_id: str
    domain: str
    expression: str
    variables: tuple[DomainVariable, ...]
    output_kind: str
    output_unit: str
    source_refs: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    def __post_init__(self):
        for n in ("model_id", "domain", "output_kind", "output_unit"): _text(n, getattr(self, n))
        _text("expression", self.expression, 2048)
        if not isinstance(self.variables, tuple) or not all(isinstance(v, DomainVariable) for v in self.variables):
            raise TypeError("variables must be a tuple of DomainVariable")
        names = [v.name for v in self.variables]
        if len(set(names)) != len(names): raise ValueError("variable names must be unique")
        object.__setattr__(self, "source_refs", _strings("source_ref", self.source_refs))
        object.__setattr__(self, "assumptions", _strings("assumption", self.assumptions))
        _parse(self.expression, set(names))

@dataclass(frozen=True)
class VariableMapping:
    left_name: str
    right_name: str
    def __post_init__(self): _text("left_name", self.left_name); _text("right_name", self.right_name)

@dataclass(frozen=True)
class MappingCandidate:
    mapping: tuple[VariableMapping, ...]
    contract_compatible: bool
    contract_issues: tuple[str, ...] = ()

@dataclass(frozen=True)
class MappingDiscovery:
    left_model_id: str
    right_model_id: str
    candidates: tuple[MappingCandidate, ...]
    mappings_examined: int
    search_complete: bool
    note: str = ""

@dataclass(frozen=True)
class ProbeResult:
    probe_index: int
    left_value: float | None
    right_value: float | None
    absolute_error: float | None
    passed: bool
    note: str = ""

@dataclass(frozen=True)
class ComparisonResult:
    schema: str
    left_model_id: str
    right_model_id: str
    left_domain: str
    right_domain: str
    status: ComparisonStatus
    epistemic_status: EpistemicStatus
    variable_mapping: tuple[VariableMapping, ...]
    structural_match: bool | None
    probes_requested: int
    probes_completed: int
    probes_passed: int
    probes: tuple[ProbeResult, ...]
    limitations: tuple[str, ...]
    explanation: str
    left_source_refs: tuple[str, ...] = ()
    right_source_refs: tuple[str, ...] = ()
    left_assumptions: tuple[str, ...] = ()
    right_assumptions: tuple[str, ...] = ()
    left_variable_contracts: tuple[tuple[str, str, str, str], ...] = ()
    right_variable_contracts: tuple[tuple[str, str, str, str], ...] = ()
    def to_dict(self): return _jsonable(asdict(self))
    def to_json(self, *, indent=2):
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, indent=indent, allow_nan=False)

def _jsonable(x):
    if isinstance(x, Enum): return x.value
    if isinstance(x, dict): return {str(k): _jsonable(v) for k,v in x.items()}
    if isinstance(x, (tuple,list)): return [_jsonable(v) for v in x]
    return x

def _parse(expr, names):
    if len(expr) > 2048: raise ValueError("expression too long")
    try: tree = ast.parse(expr, mode="eval")
    except (SyntaxError, ValueError) as e: raise ValueError("invalid mathematical syntax") from e
    nodes = list(ast.walk(tree))
    if len(nodes) > 128: raise ValueError("expression exceeds AST node budget")
    for n in nodes:
        if isinstance(n, ast.Expression): continue
        if isinstance(n, ast.Constant):
            if isinstance(n.value, bool) or not isinstance(n.value, (int,float)) or not math.isfinite(float(n.value)):
                raise ValueError("only finite numeric constants are supported")
        elif isinstance(n, ast.Name):
            if n.id not in names and n.id not in _FUNCS: raise ValueError(f"unknown variable or function: {n.id}")
        elif isinstance(n, ast.BinOp):
            if not isinstance(n.op, _BINOPS): raise ValueError("unsupported binary operator")
        elif isinstance(n, ast.UnaryOp):
            if not isinstance(n.op, _UNARY): raise ValueError("unsupported unary operator")
        elif isinstance(n, ast.Call):
            if not isinstance(n.func, ast.Name) or n.func.id not in _FUNCS or len(n.args) != 1 or n.keywords:
                raise ValueError("only approved one-argument math functions are supported")
        elif not isinstance(n, (ast.Load, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.UAdd, ast.USub)):
            raise ValueError(f"unsupported expression element: {type(n).__name__}")
    return tree

def _canon(n, aliases):
    if isinstance(n, ast.Expression): return _canon(n.body, aliases)
    if isinstance(n, ast.Constant): return "n:" + repr(float(n.value))
    if isinstance(n, ast.Name): return "fn:"+n.id if n.id in _FUNCS else "var:"+aliases[n.id]
    if isinstance(n, ast.UnaryOp): return ("pos" if isinstance(n.op,ast.UAdd) else "neg")+"("+_canon(n.operand,aliases)+")"
    if isinstance(n, ast.BinOp):
        op={ast.Add:"add",ast.Sub:"sub",ast.Mult:"mul",ast.Div:"div",ast.Pow:"pow"}[type(n.op)]
        a,b=_canon(n.left,aliases),_canon(n.right,aliases)
        if op in ("add","mul") and b<a: a,b=b,a
        return f"({op} {a} {b})"
    if isinstance(n, ast.Call): return f"call:{n.func.id}({_canon(n.args[0],aliases)})"
    raise ValueError("unsupported canonical node")

def _eval(n, values):
    if isinstance(n, ast.Expression): out=_eval(n.body,values)
    elif isinstance(n, ast.Constant): out=float(n.value)
    elif isinstance(n, ast.Name):
        if n.id in _FUNCS: raise ValueError("bare function name")
        out=values[n.id]
    elif isinstance(n, ast.UnaryOp):
        x=_eval(n.operand,values); out=x if isinstance(n.op,ast.UAdd) else -x
    elif isinstance(n, ast.BinOp):
        a,b=_eval(n.left,values),_eval(n.right,values)
        if isinstance(n.op,ast.Add): out=a+b
        elif isinstance(n.op,ast.Sub): out=a-b
        elif isinstance(n.op,ast.Mult): out=a*b
        elif isinstance(n.op,ast.Div): out=a/b
        elif isinstance(n.op,ast.Pow):
            if abs(b)>16: raise ValueError("probe exponent exceeds safety bound")
            out=a**b
        else: raise ValueError("unsupported operator")
    elif isinstance(n,ast.Call): out=_FUNCS[n.func.id](_eval(n.args[0],values))
    else: raise ValueError("unsupported evaluation node")
    out=float(out)
    if not math.isfinite(out): raise ValueError("non-finite expression result")
    return out

class CrossDomainMechanismRecognizer:
    LIMITATIONS = (
        "A structural match proves equivalence only within this expression grammar and explicit variable mapping.",
        "Numerical probes are deterministic regression checks, not proof of real-world validity.",
        "A shared equation does not establish a shared causal mechanism.",
        "Variable meaning, units, assumptions and source provenance are caller-supplied, not authenticated.",
        "The engine does not infer mappings, learn from raw data, or predict individual behaviour.",
        "The engine does not authorize or execute downstream actions.",
    )
    def __init__(self, *, max_models=256, max_pairs=10000, probes=7, relative_tolerance=1e-10):
        for n,v in (("max_models",max_models),("max_pairs",max_pairs),("probes",probes)):
            if isinstance(v,bool) or not isinstance(v,int) or v<1: raise ValueError(f"{n} must be a positive integer")
        if isinstance(relative_tolerance,bool) or not isinstance(relative_tolerance,(int,float)): raise TypeError("tolerance must be numeric")
        if not math.isfinite(float(relative_tolerance)) or not 0<=relative_tolerance<=1e-3: raise ValueError("tolerance outside 0..1e-3")
        self.max_models,self.max_pairs,self.probes=max_models,max_pairs,probes
        self.relative_tolerance=float(relative_tolerance); self._models={}
    def add_model(self, model):
        if not isinstance(model,MathematicalModel): raise TypeError("model must be MathematicalModel")
        if model.model_id in self._models: raise ValueError("duplicate model_id")
        if len(self._models)>=self.max_models: raise ValueError("model budget exceeded")
        self._models[model.model_id]=model
    def compare(self,left_id,right_id,mapping):
        if left_id not in self._models or right_id not in self._models: raise KeyError("both models must be registered")
        mapping=tuple(mapping)
        if not all(isinstance(x,VariableMapping) for x in mapping): raise TypeError("mapping entries must be VariableMapping")
        return self._compare(self._models[left_id],self._models[right_id],mapping)
    def discover_mappings(self,left_id,right_id,*,max_search=720,max_results=32):
        """Enumerate syntactic mappings; preserve ambiguity instead of choosing a winner."""
        if left_id not in self._models or right_id not in self._models: raise KeyError("both models must be registered")
        for name,value in (("max_search",max_search),("max_results",max_results)):
            if isinstance(value,bool) or not isinstance(value,int) or value<1: raise ValueError(f"{name} must be a positive integer")
        left,right=self._models[left_id],self._models[right_id]
        if len(left.variables)!=len(right.variables):
            return MappingDiscovery(left_id,right_id,(),0,True,"Variable counts differ; no bijective mapping is possible.")
        lt,rt=_parse(left.expression,{v.name for v in left.variables}),_parse(right.expression,{v.name for v in right.variables})
        left_names=sorted(v.name for v in left.variables); right_names=sorted(v.name for v in right.variables)
        total=math.factorial(len(left_names)); found=[]; examined=0; truncated=False
        for candidate_names in permutations(right_names):
            if examined>=max_search: break
            examined+=1
            mapping=tuple(VariableMapping(a,b) for a,b in zip(left_names,candidate_names))
            if _canon(lt,{x.left_name:x.left_name for x in mapping}) != _canon(rt,{x.right_name:x.left_name for x in mapping}):
                continue
            lv={v.name:v for v in left.variables}; rv={v.name:v for v in right.variables}; issues=[]
            for item in mapping:
                a,b=lv[item.left_name],rv[item.right_name]
                if (a.value_kind,a.unit)!=(b.value_kind,b.unit):
                    issues.append(f"{a.name} ↔ {b.name}: {a.value_kind}/{a.unit} vs {b.value_kind}/{b.unit}")
            if (left.output_kind,left.output_unit)!=(right.output_kind,right.output_unit):
                issues.append("output kind/unit differs")
            found.append(MappingCandidate(mapping,not issues,tuple(issues)))
            if len(found)>=max_results:
                truncated=True; break
        complete=(examined==total and not truncated)
        note="" if complete else f"Search bounded: examined {examined} of {total} possible bijections; candidate list may be incomplete."
        return MappingDiscovery(left_id,right_id,tuple(found),examined,complete,note)

    def compare_all(self,mappings: Mapping[tuple[str,str],Sequence[VariableMapping]]):
        ids=sorted(self._models); pairs=[(ids[i],ids[j]) for i in range(len(ids)) for j in range(i+1,len(ids))]; out=[]
        for i,(a,b) in enumerate(pairs[:self.max_pairs]):
            m=mappings.get((a,b),mappings.get((b,a)))
            if m is None: out.append(self._incomplete(self._models[a],self._models[b],ComparisonStatus.INSUFFICIENT_MAPPING,"No explicit variable mapping was supplied."))
            else:
                if (a,b) not in mappings: m=tuple(VariableMapping(x.right_name,x.left_name) for x in m)
                out.append(self._compare(self._models[a],self._models[b],tuple(m)))
        if len(pairs)>self.max_pairs:
            a,b=pairs[self.max_pairs]; out.append(self._incomplete(self._models[a],self._models[b],ComparisonStatus.INCOMPLETE_BUDGET,f"Pair budget {self.max_pairs} exhausted."))
        return tuple(out)
    def _meta(self,l,r):
        return dict(left_source_refs=l.source_refs,right_source_refs=r.source_refs,left_assumptions=l.assumptions,right_assumptions=r.assumptions,
            left_variable_contracts=tuple((v.name,v.value_kind,v.unit,v.semantic_note) for v in l.variables),
            right_variable_contracts=tuple((v.name,v.value_kind,v.unit,v.semantic_note) for v in r.variables))
    def _incomplete(self,l,r,status,why,mapping=(),structural=None):
        return ComparisonResult(REPORT_SCHEMA,l.model_id,r.model_id,l.domain,r.domain,status,EpistemicStatus.UNKNOWN,tuple(mapping),structural,
            self.probes,0,0,(),self.LIMITATIONS,why,**self._meta(l,r))
    def _compare(self,l,r,m):
        lv={v.name:v for v in l.variables}; rv={v.name:v for v in r.variables}
        ln=[x.left_name for x in m]; rn=[x.right_name for x in m]
        if len(set(ln))!=len(ln) or len(set(rn))!=len(rn): return self._incomplete(l,r,ComparisonStatus.INCOMPATIBLE_CONTRACT,"Mapping must be one-to-one.",m)
        if set(ln)!=set(lv) or set(rn)!=set(rv): return self._incomplete(l,r,ComparisonStatus.INSUFFICIENT_MAPPING,"Every variable must be mapped exactly once.",m)
        try:
            lt,rt=_parse(l.expression,set(lv)),_parse(r.expression,set(rv))
            lf=_canon(lt,{x.left_name:x.left_name for x in m}); rf=_canon(rt,{x.right_name:x.left_name for x in m})
        except (ValueError,KeyError) as e: return self._incomplete(l,r,ComparisonStatus.INVALID_MODEL,str(e),m)
        if lf!=rf: return self._incomplete(l,r,ComparisonStatus.STRUCTURAL_MISMATCH,"Expressions differ after mapping.",m,False)
        issues=[]
        for x in m:
            a,b=lv[x.left_name],rv[x.right_name]
            if (a.value_kind,a.unit)!=(b.value_kind,b.unit): issues.append(f"{a.name} ↔ {b.name}: {a.value_kind}/{a.unit} vs {b.value_kind}/{b.unit}")
        if (l.output_kind,l.output_unit)!=(r.output_kind,r.output_unit): issues.append(f"output: {l.output_kind}/{l.output_unit} vs {r.output_kind}/{r.output_unit}")
        if issues:
            return ComparisonResult(REPORT_SCHEMA,l.model_id,r.model_id,l.domain,r.domain,ComparisonStatus.STRUCTURAL_MATCH_CONTRACT_UNRESOLVED,
                EpistemicStatus.UNKNOWN,m,True,self.probes,0,0,(),self.LIMITATIONS,
                "Structures match, but variable/output contracts differ; no conversion or semantic equivalence was assumed. Probes skipped. "+"; ".join(issues),**self._meta(l,r))
        probes=[]
        for i in range(self.probes):
            vals={x.left_name:0.35+(i+1)*(j+1)*0.173 for j,x in enumerate(m)}; other={x.right_name:vals[x.left_name] for x in m}
            try:
                a,b=_eval(lt,vals),_eval(rt,other); err=abs(a-b); ok=err<=self.relative_tolerance*max(1.0,abs(a),abs(b))
                probes.append(ProbeResult(i,a,b,err,ok))
            except (ArithmeticError,OverflowError,ValueError,KeyError) as e: probes.append(ProbeResult(i,None,None,None,False,f"{type(e).__name__}: {e}"))
        passed=sum(x.passed for x in probes); ok=passed==self.probes
        return ComparisonResult(REPORT_SCHEMA,l.model_id,r.model_id,l.domain,r.domain,
            ComparisonStatus.EQUIVALENT if ok else ComparisonStatus.PROBE_MISMATCH,
            EpistemicStatus.FORMAL_RESULT if ok else EpistemicStatus.UNKNOWN,m,True,self.probes,len(probes),passed,tuple(probes),self.LIMITATIONS,
            "Same expression structure under the explicit mapping; all deterministic probes passed. This does not validate either real-world model." if ok else "Structural match, but at least one numerical probe failed.",**self._meta(l,r))

def model_fingerprint(model):
    payload={"domain":model.domain,"expression":model.expression,"variables":[asdict(v) for v in model.variables],
             "output_kind":model.output_kind,"output_unit":model.output_unit,"assumptions":list(model.assumptions)}
    raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    return hashlib.sha256(raw.encode()).hexdigest()
