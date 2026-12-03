"""F24 güç simülasyonu (sentetik veri; gerçek seri kullanılmaz). ρ = corr(z, y−r), n=150, α=LORD++ sıradaki."""
import numpy as np, sys

from scipy.stats import norm
def nw_t(x,L=6):
    n=len(x); e=x-x.mean(); v=e@e/n
    for l in range(1,L+1): v+=2*(1-l/(L+1))*(e[l:]@e[:-l])/n
    return x.mean()/np.sqrt(v/n)
a=0.000863; zc=norm.ppf(1-a); rng=np.random.default_rng(1)
n=150
for df in (None,4):
  for rho in (0.1,0.2,0.3,0.4):
    hit=0
    for _ in range(4000):
        z=rng.standard_normal(n)
        # z AR(1) 0.5 (örtüşen 2 aylık değişim)
        for i in range(1,n): z[i]=0.5*z[i-1]+np.sqrt(1-.25)*z[i]
        u=rng.standard_t(df,n)/np.sqrt(df/(df-2)) if df else rng.standard_normal(n)
        y=rho*z+np.sqrt(1-rho**2)*u
        hit+= nw_t(z*y)>zc
    print(df,rho,round(hit/4000,3))
