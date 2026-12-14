"""Finite-catalogue TTTS allocation adapter. No access to loss matrices.
Inputs are independent-arm posterior finite-target moments and variance
reductions computed by the same model as structured KG.
"""
import numpy as np
from scipy.integrate import quad
from scipy.optimize import minimize_scalar, brentq
from scipy.special import log_ndtr, logsumexp


def _log_win_prob(mu, sd, i):
    """Log probability arm i minimizes independent normal posterior draws.
    Integrate a mode-scaled log-concave density, avoiding rare-event underflow.
    Only used if ordinary conditional rejection sampling is slow.
    """
    others = np.arange(len(mu)) != i
    a = (mu[others] - mu[i]) / sd[others]
    b = sd[i] / sd[others]
    def logf(z):
        return -.5*z*z-.5*np.log(2*np.pi)+np.sum(log_ndtr(a-b*z))
    lo = -max(12., float(np.max(np.abs(mu-mu[i]))/np.min(sd))+12.)
    opt = minimize_scalar(lambda z:-logf(z),bounds=(lo,0.),method='bounded',options={'xatol':1e-10})
    if not opt.success:
        raise ArithmeticError('quadrature mode search failed')
    mode = opt.x; top = logf(mode)
    # Use one-log-unit widths on both sides; log concavity bounds the tails.
    def width(sign):
        return brentq(lambda x:logf(mode+sign*x)-top+1.,0.,4.,xtol=1e-13)
    total=0.
    for sign in (-1,1):
        w=width(sign)
        total += w*quad(lambda t:np.exp(logf(mode+sign*w*t)-top),0.,48.,epsabs=1e-10,epsrel=1e-9,limit=100)[0]
    if not total>0 or not np.isfinite(total):
        raise ArithmeticError('invalid posterior winner integral')
    return top+np.log(total)


def choose_arm(mean, variance, eligible, rng):
    """Russo TTTS (beta=.5) on non-exhausted methods only.
    Rare challenger fallback samples the same conditional winner distribution
    by numerical quadrature; no runner-up or greedy substitution.
    """
    mean=np.asarray(mean,float); variance=np.asarray(variance,float); eligible=np.asarray(eligible,bool)
    if mean.ndim!=1 or variance.shape!=mean.shape or eligible.shape!=mean.shape:
        raise ValueError('incompatible arm arrays')
    ids=np.flatnonzero(eligible)
    if not len(ids): raise ValueError('all methods exhausted')
    if not np.all(np.isfinite(mean[ids])) or not np.all(np.isfinite(variance[ids])) or np.any(variance[ids]<=0):
        raise ValueError('eligible arms require positive finite target variances')
    if len(ids)==1: return int(ids[0])
    mu=mean[ids]; sd=np.sqrt(variance[ids])
    draw=lambda:int(np.argmin(mu+sd*rng.standard_normal(len(ids))))
    first=draw()
    if rng.random()<.5: return int(ids[first])
    if len(ids)==2: return int(ids[1-first])
    for _ in range(128):
        j=draw()
        if j!=first: return int(ids[j])
    alt=np.delete(np.arange(len(ids)),first)
    lp=np.array([_log_win_prob(mu,sd,j) for j in alt]); p=np.exp(lp-logsumexp(lp))
    return int(ids[rng.choice(alt,p=p/p.sum())])


def choose_action(mean, variance, reduction, observed, rng):
    """Select an arm by TTTS, then maximize finite-target variance reduction.
    `reduction[a,c]` is the variance reduction (not its square root).
    """
    observed=np.asarray(observed,bool); reduction=np.asarray(reduction,float)
    if observed.ndim!=2 or reduction.shape!=observed.shape or len(mean)!=observed.shape[0]:
        raise ValueError('incompatible action arrays')
    a=choose_arm(mean,variance,(~observed).any(axis=1),rng)
    cands=np.flatnonzero(~observed[a]); scores=reduction[a,cands]
    if not np.all(np.isfinite(scores)) or np.any(scores < -1e-12):
        raise ValueError('invalid variance reduction')
    best=cands[scores>=scores.max()-1e-12]
    return a,int(rng.choice(best))
