#!/usr/bin/env python3
"""Exact two-decision teaching example: no Monte Carlo or fitted study results.

Everyone starts in S1=0. Y2=0 under either first action. The next-state
probability is P(S2=1|A1=a)=1/5+3a/5. Terminal utility is U=Y3=S2*A2.
Both trial action probabilities are 1/2. The future-path direction is
 g_u=1{S_u=0}: only state-0 odds are tilted; state-1 delivery stays at 1/2.
Thus V(eps)=.5*(.2+.6*expit(eps)) and theta=3/40=.075.
The full path is enumerated exactly with rational arithmetic for provenance.
"""
from fractions import Fraction as F
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'talks/figures/research'


def exact_quantities():
    value=F(0); derivative=F(0)
    for a1 in (0,1):
        responsive=F(1,5)+F(3,5)*a1
        for s2 in (0,1):
            state_prob=responsive if s2 else 1-responsive
            for a2 in (0,1):
                path_prob=F(1,2)*state_prob*F(1,2)
                utility=s2*a2
                score=F(a1)-F(1,2)+(1-s2)*(F(a2)-F(1,2))
                value+=path_prob*utility
                derivative+=path_prob*utility*score
    assert value==F(1,4)
    assert derivative==F(3,40)
    return value,derivative


def main():
    value,derivative=exact_quantities()
    OUT.mkdir(parents=True,exist_ok=True)
    svg='''<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="340" viewBox="0 0 1100 340" role="img" aria-labelledby="title desc">
<title id="title">A prompt with no immediate effect can create later benefit</title>
<desc id="desc">Everyone starts in state0. The immediate action effect is zero. A first prompt increases the probability of responsive state1 at the next decision from20 to80 percent. A later prompt is delivered with probability one half in state1 and produces terminal reward1 there. Tilting future prompt odds only in state0 gives derivative positive0.075.</desc>
<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#00274c"/></marker></defs>
<g font-family="Arial, sans-serif" fill="#00274c">
<text x="10" y="25" font-size="17" font-weight="700" letter-spacing="1.2">EXACT ILLUSTRATION · TWO DECISIONS</text>
<rect x="10" y="91" width="185" height="114" rx="6" fill="#f1f5f8"/>
<text x="102" y="129" font-size="25" font-weight="700" text-anchor="middle">Start in state 0</text>
<text x="102" y="164" font-size="22" text-anchor="middle">No immediate</text><text x="102" y="191" font-size="22" text-anchor="middle">reward gain</text>
<rect x="280" y="53" width="180" height="57" rx="5" fill="#ffcb05"/>
<text x="370" y="90" font-size="26" font-weight="700" text-anchor="middle">Send prompt</text>
<rect x="280" y="177" width="180" height="57" rx="5" fill="#f1f5f8"/>
<text x="370" y="214" font-size="26" text-anchor="middle">No prompt</text>
<path d="M197 148L269 82 M197 148L269 206 M462 82H542 M462 206H542" fill="none" stroke="#00274c" stroke-width="2.5" marker-end="url(#arrow)"/>
<text x="560" y="75" font-size="28" font-weight="700">80% reach state 1</text>
<text x="560" y="105" font-size="21" fill="#586b7a">at the next decision</text>
<text x="560" y="199" font-size="28" font-weight="700">20% reach state 1</text>
<text x="560" y="229" font-size="21" fill="#586b7a">at the next decision</text>
<rect x="858" y="60" width="232" height="174" rx="6" fill="#00274c"/>
<text x="974" y="95" font-size="21" text-anchor="middle" fill="#ffcb05" font-weight="700">State 1 is responsive</text>
<text x="974" y="132" font-size="23" text-anchor="middle" fill="white">A later prompt</text><text x="974" y="162" font-size="23" text-anchor="middle" fill="white">produces reward 1.</text>
<text x="974" y="205" font-size="21" text-anchor="middle" fill="white">Delivery stays at 50%.</text>
<path d="M810 82H845 M810 206H845" fill="none" stroke="#00274c" stroke-width="2.5" marker-end="url(#arrow)"/>
<line x1="10" y1="257" x2="1090" y2="257" stroke="#dce3e9" stroke-width="1"/>
<text x="10" y="300" font-size="27">Immediate effect in state 0:</text><text x="355" y="300" font-size="35" font-weight="700">0</text>
<text x="510" y="300" font-size="27">Future-path derivative:</text><text x="840" y="300" font-size="35" font-weight="700">+0.075</text>
</g></svg>'''
    target=OUT/'zero-immediate-future.svg'
    target.write_text(svg)
    manifest={
      'kind':'exact analytic teaching example; no original-study or simulation estimate',
      'model':{'initial_state':0,'immediate_reward':'Y2=0 under either A1','responsive_transition':'P(S2=1|A1=a)=1/5+3a/5','utility':'U=Y3=S2*A2','reference_policy':'p1=p2=1/2','direction':'g_u=1{S_u=0}; state1 policy unchanged'},
      'value_curve':'V(epsilon)=.5*(.2+.6*expit(epsilon))',
      'reference_value':str(value),'derivative':str(derivative),'derivative_decimal':float(derivative),
      'verification':'Exact enumeration of all8 action/state/action paths agrees with analytic derivative .5*.6*.5*(1-.5).',
      'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      'svg_sha256':hashlib.sha256(target.read_bytes()).hexdigest()
    }
    (OUT/'zero-immediate-future.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(f'Exact reference value={value}; future-path derivative={derivative}={float(derivative):.3f}.')

if __name__=='__main__':main()
