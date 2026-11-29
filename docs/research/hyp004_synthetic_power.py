"""HYP-004 planning only; standalone optional NumPy 2.3.5.
No repository data, historical prices, or ledger read/write. Run directly.
"""
import datetime as dt
import json
import numpy as np


def synthetic_power(panels=500, reps=1999, seed=431704):
    dates=[dt.date(2015,1,1)+dt.timedelta(days=i) for i in range((dt.date(2022,1,1)-dt.date(2015,1,1)).days)]
    years=np.array([d.year for d in dates if d.weekday()<5])
    n=len(years)
    rng=np.random.default_rng(seed)
    length=5
    full,tail=divmod(n,length)
    starts=rng.integers(n,size=(reps,full+(tail>0)))
    weights=np.zeros((reps,n),dtype=np.float64)
    rows=np.arange(reps)[:,None]
    for j in range(length):
        np.add.at(weights,(rows,(starts[:,:full]+j)%n),1)
    if tail:
        for j in range(tail):
            np.add.at(weights,(np.arange(reps),(starts[:,full]+j)%n),1)
    assert np.all(weights.sum(axis=1)==n)
    weights/=n
    weights-=1/n
    outputs=[]
    for name,activity,rho,sigma,df in [("favorable",.8,0.,25.,None),("moderate",.5,.3,50.,5),("adverse",.3,.6,100.,5)]:
        ready=np.ones((n,panels),dtype=bool)
        for k in range(panels):
            ready[rng.choice(n,27,replace=False),k]=False
        active=ready & (rng.random((n,panels))<activity)
        sign=np.where(rng.random((n,panels))<.5,-1.,1.)
        noise=rng.standard_normal((n,panels)) if df is None else rng.standard_t(df,(n,panels))*np.sqrt((df-2)/df)
        burn=rng.standard_normal((100,panels)) if df is None else rng.standard_t(df,(100,panels))*np.sqrt((df-2)/df)
        prior=np.zeros(panels)
        scale=np.sqrt(1-rho*rho)
        for z in burn:
            prior=rho*prior+scale*z
        for i in range(n):
            prior=rho*prior+scale*noise[i]
            noise[i]=prior
        noise*=sigma
        short=active & (sign==-1)
        long=active & (sign==1)
        q=1800/n*activity
        row={"profile":name,"activity":activity,"rho":rho,"sigma":sigma,"df":df,"mean_trades":float(active.sum(axis=0).mean()),"effects":[]}
        diff_noise=np.where(short,-2*noise,0.)
        diff_unit=2*short.astype(float)/q
        boot_noise=weights@diff_noise
        boot_unit=weights@diff_unit
        for target in (2.5,5.,7.5,10.,15.):
            diff=diff_noise+target*diff_unit
            gross=np.where(active,target/q+sign*noise,0.)
            base=gross-5*active
            stress=gross-10*active
            mean=diff.mean(axis=0)
            draws=boot_noise+target*boot_unit
            p=(1+(draws>=mean[None,:]-2.5).sum(axis=0))/(reps+1)
            rank=(95*reps+99)//100-1
            lower=mean-np.partition(draws,rank,axis=0)[rank]
            stat=(p<=.05)&(lower>2.5)
            totals=diff.sum(axis=0)
            year_totals=np.stack([diff[years==y].sum(axis=0) for y in range(2015,2022)])
            robust=(totals-diff.max(axis=0)>0)&(totals-year_totals.max(axis=0)>0)
            sample=(active.sum(axis=0)>=200)&(short.sum(axis=0)>=50)&(long.sum(axis=0)>=50)
            economic=(base.mean(axis=0)>0)&(stress.mean(axis=0)>0)
            row["effects"].append({"target":target,"stat":float(stat.mean()),"stat_economic_sample_robust":float((stat&economic&sample&robust).mean()),"economic":float(economic.mean())})
        outputs.append(row)
    return outputs


if __name__=="__main__":
    print(json.dumps(synthetic_power(),indent=2))
