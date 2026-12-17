#!/usr/bin/env python3
"""Prospective FLR-06 calibration and blend geometry; no library access."""
import numpy as np
from benchmark_independent_engines import require
from evaluate_full_library_baselines import center_unit

ALPHAS=(0.25,0.5,0.75)
PRESERVATION_FLOOR=0.70
SCATTER_ARMS=tuple("scatter_"+w+"_r"+str(r) for w in ("track","group") for r in (2,4,8))
AXIS_ARMS=tuple("scatter_"+w+"_axis_r4" for w in ("track","group"))

def matrix(x):
    a=np.asarray(x,dtype=np.float64)
    require(a.ndim==2 and a.shape[0]>0 and a.shape[1]>0 and np.isfinite(a).all(),
            "invalid_blend_matrix")
    return a

def mean_pair_squared_distance(coordinates):
    """Exact algebraic mean over all unordered distinct row pairs, O(nd)."""
    x=matrix(coordinates)
    require(len(x)>=2,"insufficient_calibration_rows")
    delta=x-x.mean(axis=0)
    value=float(2*np.sum(delta*delta)/(len(x)-1))
    require(np.isfinite(value) and value>0,"invalid_calibration_scale")
    return value

def scale(value):
    v=float(value)
    require(np.isfinite(v) and v>0,"invalid_calibration_scale")
    return v

def fraction(alpha):
    a=float(alpha)
    require(np.isfinite(a) and 0<=a<=1,"invalid_blend_fraction")
    return a

def validated_transform(sd,transform):
    sd=np.asarray(sd,dtype=np.float64)
    t=matrix(transform)
    require(sd.shape==(t.shape[0],) and np.isfinite(sd).all() and (sd>0).all()
            and t.shape[1]<=len(sd),"invalid_blend_transform")
    return sd,t

def learned_scales(calibration_standardized,sd,transform):
    """Use only the explicitly supplied calibration rows; no model fitting."""
    sd,t=validated_transform(sd,transform)
    z=matrix(calibration_standardized)
    require(z.shape[1]==len(sd),"blend_dimension")
    return (mean_pair_squared_distance(z*sd),
            mean_pair_squared_distance(z@t))

def learned_blend_transform(sd,transform,raw_scale,learned_scale,alpha):
    """Return factor L of PSD M in standardized Bliss space (23D in FLR).
    For alpha<1, original raw Euclidean geometry has strictly positive mass.
    """
    sd,t=validated_transform(sd,transform)
    s0,s1=scale(raw_scale),scale(learned_scale)
    a=fraction(alpha)
    raw=(sd/np.sqrt(s0))
    if a==0:
        return np.diag(raw)
    if a==1:
        return t/np.sqrt(s1)
    # Mixing metric matrices is equivalent to concatenating scaled embeddings.
    # Cholesky compresses the concatenation to the original feature dimension.
    factor=np.sqrt(a/s1)*t
    m=np.diag((1-a)*raw*raw)+factor@factor.T
    require(np.isfinite(m).all(),"invalid_blend_metric")
    return np.linalg.cholesky((m+m.T)/2)

def teacher_coordinates(genre,mood):
    """Euclidean representation of equal-head affine centered cosine cost."""
    g,m=matrix(genre),matrix(mood)
    require(len(g)==len(m) and ((0<=g)&(g<=1)).all() and ((0<=m)&(m<=1)).all(),
            "invalid_teacher_profiles")
    g,vg=center_unit(g)
    m,vm=center_unit(m)
    require((vg&vm).all(),"degenerate_calibration_teacher")
    return np.concatenate((g,m),axis=1)/np.sqrt(8.)

def direct_blend_coordinates(raw,teacher,raw_scale,teacher_scale,alpha):
    """Direct hybrid (requires teacher vectors at inference), not transfer."""
    x,y=matrix(raw),matrix(teacher)
    require(len(x)==len(y),"blend_row_count")
    s0,s1=scale(raw_scale),scale(teacher_scale)
    a=fraction(alpha)
    if a==0:
        return x/np.sqrt(s0)
    if a==1:
        return y/np.sqrt(s1)
    return np.concatenate((x*np.sqrt((1-a)/s0),y*np.sqrt(a/s1)),axis=1)

def select_pure_arm(report,candidates):
    """Selection on the predeclared FLR-05 validation endpoint only."""
    overlap=report["scopes"]["other_identity_groups"]["overlap"]
    require(report["status"]=="PASS" and
            report["schema"]=="wp3-flr05-local-scatter-v1","qualified_flr05_required")
    require(bool(candidates) and len(set(candidates))==len(candidates),"invalid_arm_set")
    values={}
    for name in candidates:
        require(name in report["methods"] and name in report["models"],"missing_pure_arm")
        value=float(overlap["equal_head_cost__"+name]["20"]["group_macro"])
        require(np.isfinite(value) and 0<=value<=1,"invalid_validation_endpoint")
        values[name]=value
    return min(values,key=lambda name:(-values[name],name))
