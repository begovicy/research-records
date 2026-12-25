// Restricted offline solver, scalar maximum-SOC recurrence.
// Called only with checked contiguous buffers by the Python adapter.
fn step(v:f64,g:f64,p:f64,eta:f64)->f64 {
    if v>g { -(v-g)/eta } else { eta*(g-v).min(p) }
}
fn feasible(l:&[f64],g:f64,c:f64,p:f64,eta:f64)->bool {
    let mut s=c/2.0;
    for &v in l {
        if v-g>p+1e-10 {return false;}
        s=(s+step(v,g,p,eta)).min(c);
        if s < -1e-10 {return false;}
    }
    s>=c/2.0-1e-10
}
#[no_mangle]
pub unsafe extern "C" fn peak_solve(load:*const f64,n:usize,c:f64,p:f64,out:*mut f64)->f64 {
    let l=std::slice::from_raw_parts(load,n);
    let z=std::slice::from_raw_parts_mut(out,3*n);
    let eta=0.95;
    let max=l.iter().copied().fold(0.0,f64::max);
    let tol=1e-8*max.max(1.0);
    let(mut lo,mut hi)=(0.0,max);
    for _ in 0..64 {
        if hi-lo<=tol {break;}
        let mid=(hi+lo)/2.0;
        if feasible(l,mid,c,p,eta) {hi=mid;} else {lo=mid;}
    }
    let g=(hi+2.0*tol).min(max);
    let mut s=c/2.0;
    for (i,&v) in l.iter().enumerate() {
        let next=(s+step(v,g,p,eta)).min(c);
        let d=next-s;
        z[i]=d.max(0.0)/eta;
        z[n+i]=(-d).max(0.0)*eta;
        z[2*n+i]=next;s=next;
    }
    g
}
