# A KL-regularized interpretation of future-path incremental excursion effects

This note uses the notation of *Future-Path Incremental Excursion Effects in Sequentially Randomized Trials*. It gives a variational interpretation of the prespecified tilt, solves the corresponding sequential optimization problem for downstream utility, and connects the solution to the paper’s local policy-update metric.

## Setup

Fix the starting time $t$ and a finite intervention window $W=\{t,\ldots,b\}$, where $b=T$ for the full future-path estimand. Write $H_u$ for the full pre-treatment history, $A_u$ for treatment, and $p_u(da\mid h)$ for the trial treatment kernel. The action and history spaces are standard Borel, so actions can be discrete, continuous, or mixed. Given $H_u=h$ and $A_u=a$, the next observation is drawn from a kernel $K_u(dx\mid h,a)$ and appended to the history. Both the trial and candidate trajectory laws use these $K_u$ kernels. The candidate uses treatment kernels $q_u$ on $W$ and $p_u$ outside $W$. Write $P_q$ and $P_p$ for the induced trajectory laws and $U_t$ for the downstream utility.

The kernels may depend on the entire recorded history. The proofs use the longitudinal factorization and iterated expectation directly, with no Markov restriction on a reduced state. A full history can also serve as the state in a dynamic program. Geist, Scherrer and Pietquin give an MDP formulation of regularized optimization. Earlier work on maximum causal entropy already gives an exponential recursion on full histories, and Ziebart’s dissertation treats relative causal entropy with a reference law. Kallus and Uehara use full-history laws for non-Markov policy gradients. The connection here is between those ideas and the trial-relative future-path estimand, its prespecified directions, and its information metric. [Geist et al., 2019](https://proceedings.mlr.press/v97/geist19a.html) · [Ziebart et al., 2013, Theorem 3 and Corollary 2](https://www.ri.cmu.edu/pub_files/2013/2/ziebart2013maximum.pdf) · [Ziebart, 2010, Section 5.3.2](https://www.cs.cmu.edu/~bziebart/publications/thesis.pdf) · [Kallus and Uehara, 2020](https://proceedings.mlr.press/v119/kallus20c.html)

The arguments also apply conditional on a starting-time summary $S_t$ measured before the first perturbed action, for almost every $S_t$ under the trial law. The starting-history distribution within each such stratum is shared by the trial and candidate.

## Lemma 1. A prespecified incremental tilt solves a conditional KL problem

Fix a history $h$ and decision $u$, and let $g_u(h,a)$ be a bounded measurable action score. For $\varepsilon>0$, the unique maximizer over action laws $r$ of

$$
\int g_u(h,a)\,r(da)
-\frac{1}{\varepsilon}D_{\mathrm{KL}}\{r\|p_u(\cdot\mid h)\}
$$

is

$$
q^g_{u,\varepsilon}(da\mid h)
=
\frac{\exp\{\varepsilon g_u(h,a)\}p_u(da\mid h)}
{Z^g_{u,\varepsilon}(h)},
\qquad
Z^g_{u,\varepsilon}(h)=\int \exp\{\varepsilon g_u(h,a)\}p_u(da\mid h).
$$

The tilted and trial kernels are mutually absolutely continuous. This conclusion also holds for a finite score almost surely with a finite normalizer when the requisite expectations in the variational identity exist.

**Proof.** Suppress $u,h$. For any $r$ with finite KL relative to $p$,

$$
\int g\,dr-\varepsilon^{-1}D_{\mathrm{KL}}(r\|p)
=
\varepsilon^{-1}\log Z
-\varepsilon^{-1}D_{\mathrm{KL}}(r\|q^g_\varepsilon).
$$

This follows by substituting $\log(dq^g_\varepsilon/dp)=\varepsilon g-\log Z$. Nonnegativity of KL gives the unique maximizer, and the density is strictly positive $p$-almost surely. The score is measurable, which gives a measurable tilted kernel as a function of history, and boundedness gives a finite, positive normalizer. $\square$

For binary treatment take the action score to be $a\,g_u(h)$, with $g_u(h)$ as in the manuscript. The odds are multiplied by $e^{\varepsilon g_u(h)}$, and deterministic trial assignments remain deterministic. In particular, $g_u(h)\equiv 1$ gives Kennedy’s odds multiplier $\delta=e^\varepsilon$ over the intervention window. The score in this lemma can be chosen for a scientific question, such as uniformly increasing prompt delivery. It represents the linear gain credited to an action in the conditional optimization. [Kennedy, 2019, Section 3](https://arxiv.org/pdf/1704.00211) · [Geist et al., 2019, Sections 3 and 5](https://proceedings.mlr.press/v97/geist19a/geist19a.pdf)

## Lemma 2. The exact sequential optimum uses a regularized continuation score

Assume $U_t$ is bounded for this result. For fixed $\varepsilon>0$ define

$$
J_\varepsilon(q)=\mathbb E_q[U_t]
-\frac{1}{\varepsilon}D_{\mathrm{KL}}(P_q\|P_p).
$$

Set $V_{b+1}^\varepsilon(H_{b+1})=\mathbb E_p[U_t\mid H_{b+1}]$. For the full future path with $U_t$ measurable at $H_{T+1}$, this terminal condition is $U_t$. For $u=b,\ldots,t$, define

$$
\begin{aligned}
Q_u^\varepsilon(h,a)
&=\mathbb E_p[V_{u+1}^\varepsilon(H_{u+1})\mid H_u=h,A_u=a],\\
V_u^\varepsilon(h)
&=\varepsilon^{-1}\log\int e^{\varepsilon Q_u^\varepsilon(h,a)}p_u(da\mid h),\\
q_{\varepsilon,u}^*(da\mid h)
&=p_u(da\mid h)\exp\{\varepsilon[Q_u^\varepsilon(h,a)-V_u^\varepsilon(h)]\}.
\end{aligned}
$$

Then $q_\varepsilon^*$ maximizes $J_\varepsilon$. For any $q$ with finite trajectory KL,

$$
J_\varepsilon(q_\varepsilon^*)-J_\varepsilon(q)
=\frac{1}{\varepsilon}D_{\mathrm{KL}}(P_q\|P_{q_\varepsilon^*}).
\tag{1}
$$

Thus, for fixed $\varepsilon>0$ and a direction class $\mathcal G$, the best policy in $\{q_\varepsilon^g:g\in\mathcal G\}$ minimizes $D_{\mathrm{KL}}(P_{q_\varepsilon^g}\|P_{q_\varepsilon^*})$ over that class, whenever a minimizer exists.

**Proof.** The trajectory likelihood ratio is the product of the treatment-kernel ratios on $W$. In particular, the KL chain rule gives

$$
D_{\mathrm{KL}}(P_q\|P_p)
=\sum_{u=t}^{b}\mathbb E_q\!\left[
D_{\mathrm{KL}}\{q_u(\cdot\mid H_u)\|p_u(\cdot\mid H_u)\}\right].
$$

Lemma 1 gives the displayed conditional update with action score $Q_u^\varepsilon$. To verify the global optimum and its gap, take the expectation under $P_q$ of the sum of the optimal log ratios:

$$
\begin{aligned}
\mathbb E_q\!\left[\log\frac{dP_{q_\varepsilon^*}}{dP_p}\right]
&=\varepsilon\sum_{u=t}^b
\mathbb E_q[Q_u^\varepsilon(H_u,A_u)-V_u^\varepsilon(H_u)]\\
&=\varepsilon\{\mathbb E_q U_t-\mathbb E_p V_t^\varepsilon(H_t)\}.
\end{aligned}
$$

Each $Q_u^\varepsilon$ averages $V_{u+1}^\varepsilon$ under the shared observation kernel, so the sum telescopes. The starting history has its trial distribution, and the terminal continuation follows the trial after $b$. Subtracting the displayed expression from $D_{\mathrm{KL}}(P_q\|P_p)$ gives

$$
D_{\mathrm{KL}}(P_q\|P_{q_\varepsilon^*})
=\varepsilon\{\mathbb E_p V_t^\varepsilon(H_t)-J_\varepsilon(q)\}.
$$

Taking $q=q_\varepsilon^*$ and then using nonnegativity proves (1). An infinite trajectory KL gives objective value $-\infty$ under bounded utility. The maximizing *trajectory law* is unique, which permits different policy versions on histories of probability zero. $\square$

Equation (1) is a finite-window form of the regularized performance-difference identity. Its trajectory KL averages conditional divergences over histories under the candidate. The same structure appears for entropy-regularized discounted MDPs. [Geist et al., 2019, Sections 3 and 5](https://proceedings.mlr.press/v97/geist19a/geist19a.pdf) · [Ying, Ding and Lavaei, 2022, Lemma D.4](https://proceedings.mlr.press/v151/ying22a/ying22a.pdf)

## Lemma 3. The baseline continuation gives the tangent to the exact optimum

Under the bounded-utility and fixed-window conditions of Lemma 2, let

$$
Q_u^0(h,a)=\mathbb E_p[U_t\mid H_u=h,A_u=a],
\qquad
V_u^0(h)=\int Q_u^0(h,a)p_u(da\mid h).
$$

Then, with bounded versions on trial-supported actions,

$$
\log\frac{dq_{\varepsilon,u}^*(\cdot\mid h)}{dp_u(\cdot\mid h)}(a)
=\varepsilon\{Q_u^0(h,a)-V_u^0(h)\}+O(\varepsilon^2)
\qquad (\varepsilon\downarrow0).
\tag{2}
$$

Consequently the fixed-score tilt using $Q_u^0$ has the same first-order log-density change as the exact sequential optimum. In the binary case, its log-odds slope is the paper’s $\delta_{t,u}(h)=m_{t,u}(h,1)-m_{t,u}(h,0)$ on randomized histories. A realized utility prefix that is measurable at $H_u$ drops out of the centered score, so the tail-only continuation yields the same contrast.

**Proof.** For bounded $f$ and any probability law $r$,

$$
\varepsilon^{-1}\log\int e^{\varepsilon f}\,dr
=\int f\,dr+O(\varepsilon),
$$

uniformly when the bound on $f$ is fixed. The map on the left is 1-Lipschitz in $f$ in the sup norm. Starting from the shared terminal condition, backward induction therefore gives $V_u^\varepsilon=V_u^0+O(\varepsilon)$ and $Q_u^\varepsilon=Q_u^0+O(\varepsilon)$ at each stage. Substitute these expansions into the formula in Lemma 2. A fixed tilt of $Q_u^0$ has the same expansion by applying the same log-partition expansion to its normalizer. $\square$

## Lemma 4. The excursion gradient determines the local restricted update

For this result, bounded action scores and $\mathbb E_p|U_t|<\infty$ suffice. Define

$$
\langle g,k\rangle_F
=\sum_{u=t}^b\mathbb E_p\!\left[
\operatorname{Cov}_{p_u(\cdot\mid H_u)}
\{g_u(H_u,A_u),k_u(H_u,A_u)\}\right],
\qquad
\|g\|_F^2=\langle g,g\rangle_F.
$$

These scores are interpreted modulo history-only terms and equality on trial-supported actions almost surely. The following expansions hold for fixed $g$:

$$
\begin{aligned}
\left.\frac{d}{d\varepsilon}\mathbb E_{q_\varepsilon^g}[U_t]\right|_{\varepsilon=0}
&=\theta_t^g=\langle g,Q^0\rangle_F,\\
D_{\mathrm{KL}}(P_{q_\varepsilon^g}\|P_p)
&=\tfrac12\varepsilon^2\|g\|_F^2+O(|\varepsilon|^3),\\
J_\varepsilon(q_\varepsilon^g)-\mathbb E_p[U_t]
&=\varepsilon\{\theta_t^g-\tfrac12\|g\|_F^2\}+O(\varepsilon^2)
\quad (\varepsilon\downarrow0).
\end{aligned}
\tag{3}
$$

When the local quadratic criterion is optimized over a closed linear score space and the centered $Q^0$ is square integrable in the Fisher norm, its solution is the Fisher projection of $Q^0$ onto that space. Over a dictionary of directions with equal Fisher norm, the leading criterion ranks directions by $\theta_t^g$ alone.

**Proof.** At a fixed history, set $\kappa_{u,h}(z)=\log\int e^{zg_u(h,a)}p_u(da\mid h)$. The conditional log ratio is $zg_u-\kappa_{u,h}(z)$, with derivative at zero equal to the centered action score. Multiplying the conditional ratios gives the trajectory ratio. Its derivative is the sum of centered scores because every factor equals one at zero. Bounded scores and fixed window length bound the remainder in the ratio uniformly by a constant times $\varepsilon^2$, allowing the expectation against $U_t$. Conditioning each derivative term on $(H_u,A_u)$ yields the covariance with $Q_u^0$. This is the usual trajectory score argument evaluated at the trial policy. [Kallus and Uehara, 2020, Section 1.1](https://proceedings.mlr.press/v119/kallus20c/kallus20c.pdf)

The conditional divergence is $\varepsilon\kappa'_{u,h}(\varepsilon)-\kappa_{u,h}(\varepsilon)$. Taylor expansion gives $\varepsilon^2\operatorname{Var}_{p_u}(g_u\mid h)/2+O(|\varepsilon|^3)$ uniformly in history. The density ratio of the candidate history law at $u$ relative to the trial history law is $1+O(|\varepsilon|)$ by the product over the preceding decisions. Hence using trial visitation in this second-order coefficient changes the trajectory KL by $O(|\varepsilon|^3)$. This proves (3). Finally, completing the square in $\langle g,Q^0\rangle_F-\|g\|_F^2/2$ yields the projection. $\square$

**Connection to the paper’s policy update.** With binary action scores $g_u(h,a)=aF_u(h)^\top\beta$, the leading criterion in (3) is

$$
\beta^\top\Gamma_t-\tfrac12\beta^\top M_t\beta,
\qquad
M_t=\sum_{u=t}^T\mathbb E_p[p_u(1-p_u)F_uF_u^\top].
$$

When $M_t$ is nonsingular it has optimizer $\beta=M_t^{-1}\Gamma_t$. The paper’s local trust-region update rescales this same direction. Here $\varepsilon$ is the inverse strength of the trajectory-KL penalty. The actual KL movement along a fixed direction is of order $\varepsilon^2$, as in (3). For a uniformly bounded class of scores the expansion is uniform, which permits comparisons among directions as $\varepsilon$ shrinks.

## Two placements for the manuscript

**Motivate the estimand in the setup.**

> The incremental treatment law has a variational interpretation. At each history, it maximizes a linear action score, fixed by the scientific question, minus a KL cost for departing from the trial treatment law. Kennedy’s common odds multiplier is the constant-direction binary case. The same conditional optimization gives an exponential tilt for general action spaces.

This paragraph can follow the odds-tilt definition. The existing general-treatment-spaces remark can refer back to it. The one-decision identity is short enough for the main text, with its proof in the supplement.

**Introduce the interpretation in the policy-update section.**

> Consider improving downstream utility while charging KL for departing from the trial trajectory law. The exact sequential solution is a conditional exponential tilt of the trial law using the regularized continuation value as its score. At the trial policy, this score reduces, up to a history-dependent constant, to the usual continuation value. The future-path incremental gradients and the trial’s Fisher metric therefore determine the locally optimal update within the specified feature class.

This paragraph can precede the existing local trust-region derivation. Lemmas 2–4 can sit together in the supplement. A short setup interpretation and a later policy connection can coexist if each does a distinct job. The former explains the specified perturbation and the latter explains how to choose an outcome-improving direction.

## References

- Kennedy, E. H. (2019). Nonparametric causal effects based on incremental propensity score interventions. *Journal of the American Statistical Association*, 114(526), 645–656. [DOI](https://doi.org/10.1080/01621459.2017.1422737)
- Geist, M., Scherrer, B., and Pietquin, O. (2019). A theory of regularized Markov decision processes. *Proceedings of the 36th International Conference on Machine Learning*, PMLR 97, 2160–2169. [Proceedings](https://proceedings.mlr.press/v97/geist19a.html)
- Kallus, N., and Uehara, M. (2020). Statistically efficient off-policy policy gradients. *Proceedings of the 37th International Conference on Machine Learning*, PMLR 119, 5089–5100. [Proceedings](https://proceedings.mlr.press/v119/kallus20c.html)
- Ziebart, B. D. (2010). *Modeling purposeful adaptive behavior with the principle of maximum causal entropy*. Doctoral dissertation, Carnegie Mellon University. [Dissertation](https://www.cs.cmu.edu/~bziebart/publications/thesis.pdf)
- Ziebart, B. D., Bagnell, J. A., and Dey, A. K. (2013). The principle of maximum causal entropy for estimating interacting processes. *IEEE Transactions on Information Theory*, 59(4), 1966–1980. [Article](https://www.ri.cmu.edu/pub_files/2013/2/ziebart2013maximum.pdf)
- Ying, D., Ding, Y., and Lavaei, J. (2022). A dual approach to constrained Markov decision processes with entropy regularization. *Proceedings of the 25th International Conference on Artificial Intelligence and Statistics*, PMLR 151, 1887–1909. [Proceedings](https://proceedings.mlr.press/v151/ying22a.html)
